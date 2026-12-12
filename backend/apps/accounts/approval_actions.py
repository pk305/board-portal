"""MC1 / MC2 maker-checker actions (doc 02 "Maker-checker rules", M01-R9).

Reference implementations for the approvals registry. Makers are
administrators (system administrator or company secretary). Checkers:

- MC1 create user / change role: a second administrator. A system administrator
  account (granting the role, or changing an existing one) is checked by another
  system administrator only.
- MC2 reset password or MFA, unlock, reactivate: a second administrator or the
  company secretary; for a system administrator's account, another system
  administrator. Nobody acts on or checks their own account.
- Designations (who may check what, so MC1-style): a second system
  administrator; the Group Company Secretary designation may also be checked by
  the Group CEO.

One-time passwords are created only when the checker approves and are returned
once, to the checker, in the approveRequest response (never stored, never
emailed). The checker passes them to the user out of band.

Deactivation is NOT held for approval: removing access must be immediate
(ISO/IEC 27001 A.5.18). It is audited; reactivation is MC2.
"""
from django.db.models import Q
from django.utils import timezone

from apps.approvals.registry import ApprovalAction, register
from apps.audit.services import log_event
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.permissions import Role

from . import services, sessions
from .designations import Designation, current_designations, users_with_designation
from .models import User, UserDesignation

CREATE_FIELDS = ("email", "first_name", "last_name", "role", "director_type", "title", "phone")
LABELS = {
    "email": "Email", "first_name": "First name", "last_name": "Last name", "role": "Role",
    "director_type": "Director type", "title": "Title", "phone": "Phone", "is_active": "Active",
}


def _role_label(code):
    try:
        return User.UserRole(code).label
    except ValueError:
        return code


def _admins(super_admin_only=False):
    roles = [Role.SUPER_ADMIN] if super_admin_only else list(Role.ADMINS)
    return User.objects.filter(is_active=True, role__in=roles)


def _is_admin(user) -> bool:
    return user.is_active and user.role in Role.ADMINS


def _user_label(u: User) -> str:
    name = u.get_full_name()
    return f"{name} <{u.email}>" if name else u.email


class _UserAction(ApprovalAction):
    """Actions on an existing user account."""

    model = User

    def can_submit(self, user, target) -> bool:
        if not _is_admin(user) or target is None:
            return False
        services.assert_may_administer(user, target)  # raises with a specific message
        return True

    def target_label(self, target, payload):
        return _user_label(target)

    def conflicted_user_ids(self, req) -> set:
        return {req.target.pk} if req.target is not None else set()

    def snapshot(self, target) -> dict:
        return {"role": target.role, "is_active": target.is_active}

    def eligible_checkers(self, req):
        target = req.target
        return _admins(super_admin_only=target is not None and target.role == Role.SUPER_ADMIN)

    def _audit(self, event, req, checker, target, extra=None):
        log_event(event, actor=checker, obj=target,
                  metadata={"maker": req.maker.email, "approval_request": str(req.pk), **(extra or {})})


@register
class CreateUser(ApprovalAction):
    code = "MC1_CREATE_USER"
    rule = "MC1"
    title = "Create a user"
    model = User
    effect_note = "On approval the account is created and a one-time password is shown to you once. Give it to the user in person or by phone, never by email."

    def can_submit(self, user, target) -> bool:
        return _is_admin(user)

    def validate(self, maker, target, payload):
        data = {k: (payload.get(k) or "").strip() for k in CREATE_FIELDS}
        data["email"] = data["email"].lower()
        data["director_type"] = data["director_type"] or User.DirectorType.NOT_APPLICABLE
        if not data["email"] or "@" not in data["email"]:
            raise ValidationFailed("Enter a valid email address.")
        if not data["first_name"] or not data["last_name"]:
            raise ValidationFailed("First and last name are required.")
        if data["role"] not in User.UserRole.values:
            raise ValidationFailed(f"Invalid role: {data['role']}.")
        if data["director_type"] not in User.DirectorType.values:
            raise ValidationFailed(f"Invalid director type: {data['director_type']}.")
        if data["role"] == Role.SUPER_ADMIN and maker.role != Role.SUPER_ADMIN:
            raise PermissionDenied("Only a system administrator can create a system administrator.")
        if User.objects.filter(email__iexact=data["email"]).exists():
            raise ValidationFailed("A user with this email already exists.")
        return data

    def target_key(self, target, payload):
        return f"accounts.user:new:{payload['email']}"

    def target_label(self, target, payload):
        return f"{payload['first_name']} {payload['last_name']} <{payload['email']}>"

    def eligible_checkers(self, req):
        return _admins(super_admin_only=req.payload.get("role") == Role.SUPER_ADMIN)

    def describe(self, req):
        rows = []
        for k in CREATE_FIELDS:
            v = req.payload.get(k, "")
            if k == "role":
                v = _role_label(v)
            elif k == "director_type":
                v = User.DirectorType(v).label if v in User.DirectorType.values else v
            rows.append((LABELS[k], None, v or ""))
        return rows

    def apply(self, req, checker):
        data = dict(req.payload)
        self.validate(req.maker, None, data)  # email may have been taken meanwhile; raises -> FAILED
        user = User.objects.create_user(password=None, **data)
        otp = services.issue_one_time_password(user)
        log_event("USER_CREATED", actor=checker, obj=user, metadata={
            "role": data["role"], "privileged_role": data["role"] in services.PRIVILEGED_ROLES,
            "maker": req.maker.email, "approval_request": str(req.pk)})
        return {"target": user, "one_time_password": otp,
                "message": f"Account created for {user.email}. Give the one-time password to the user directly."}


@register
class ChangeUserRole(_UserAction):
    code = "MC1_CHANGE_ROLE"
    rule = "MC1"
    title = "Change a user's role"
    effect_note = "The user is signed out everywhere and signs in again with the new role."

    def validate(self, maker, target, payload):
        role = payload.get("role")
        if role not in User.UserRole.values:
            raise ValidationFailed(f"Invalid role: {role}.")
        if role == target.role:
            raise ValidationFailed("The user already has this role.")
        if role == Role.SUPER_ADMIN and maker.role != Role.SUPER_ADMIN:
            raise PermissionDenied("Only a system administrator can grant the system administrator role.")
        return {"role": role}

    def eligible_checkers(self, req):
        target = req.target
        sa_only = req.payload.get("role") == Role.SUPER_ADMIN or (target is not None and target.role == Role.SUPER_ADMIN)
        return _admins(super_admin_only=sa_only)

    def describe(self, req):
        return [("Role", _role_label(req.before.get("role")), _role_label(req.payload.get("role")))]

    def apply(self, req, checker):
        user = User.objects.select_for_update().get(pk=req.target.pk)
        old, role = user.role, req.payload["role"]
        user.role = role
        user.token_version += 1  # privileges change: re-authenticate (A.5.18)
        user.save(update_fields=["role", "token_version"])
        sessions.revoke_all(user, "ROLE_CHANGED")
        event = "PRIVILEGED_ROLE_GRANTED" if role in services.PRIVILEGED_ROLES else "USER_ROLE_CHANGED"
        self._audit(event, req, checker, user, {"from": old, "to": role})
        return {"message": f"Role changed to {_role_label(role)}."}


@register
class ResetUserPassword(_UserAction):
    code = "MC2_RESET_PASSWORD"
    rule = "MC2"
    title = "Reset a user's password"
    effect_note = "On approval a one-time password is shown to you once and the user's sessions end. Give it to the user in person or by phone, never by email."

    def describe(self, req):
        return [("Password", "Current password", "One-time password, must be changed at next sign-in")]

    def apply(self, req, checker):
        user = User.objects.select_for_update().get(pk=req.target.pk)
        otp = services.issue_one_time_password(user)
        self._audit("PASSWORD_RESET_BY_ADMIN", req, checker, user)
        return {"one_time_password": otp, "message": "Password reset. Give the one-time password to the user directly."}


@register
class ResetUserMfa(_UserAction):
    code = "MC2_RESET_MFA"
    rule = "MC2"
    title = "Reset a user's MFA"
    effect_note = "The user's authenticator is removed and they enrol again at next sign-in."

    def snapshot(self, target):
        return {**super().snapshot(target), "mfa_enabled": target.mfa_enabled}

    def describe(self, req):
        return [("Authenticator (MFA)", "Enrolled" if req.before.get("mfa_enabled") else "Not enrolled",
                 "Removed; enrol again at next sign-in")]

    def apply(self, req, checker):
        user = User.objects.select_for_update().get(pk=req.target.pk)
        user.mfa_enabled = False
        user.mfa_secret = ""
        user.token_version += 1
        user.save(update_fields=["mfa_enabled", "mfa_secret", "token_version"])
        sessions.revoke_all(user, "MFA_RESET")
        self._audit("MFA_RESET", req, checker, user)
        return {"message": "MFA reset."}


@register
class UnlockUser(_UserAction):
    code = "MC2_UNLOCK"
    rule = "MC2"
    title = "Unlock a user's account"

    def validate(self, maker, target, payload):
        if not target.is_locked:
            raise ValidationFailed("This account is not locked.")
        return {}

    def describe(self, req):
        return [("Sign-in lockout", "Locked", "Cleared")]

    def apply(self, req, checker):
        user = User.objects.select_for_update().get(pk=req.target.pk)
        was_locked = user.is_locked
        user.locked_until = None
        user.failed_login_count = 0
        user.save(update_fields=["locked_until", "failed_login_count"])
        self._audit("ACCOUNT_UNLOCKED", req, checker, user, {"was_locked": was_locked})
        return {"message": "Account unlocked." if was_locked else "The lockout had already expired."}


@register
class ReactivateUser(_UserAction):
    code = "MC2_REACTIVATE"
    rule = "MC2"
    title = "Reactivate a user's account"

    def validate(self, maker, target, payload):
        if target.is_active:
            raise ValidationFailed("This account is already active.")
        return {}

    def describe(self, req):
        return [(LABELS["is_active"], "No", "Yes")]

    def apply(self, req, checker):
        user = User.objects.select_for_update().get(pk=req.target.pk)
        user.is_active = True
        user.token_version += 1
        user.save(update_fields=["is_active", "token_version"])
        sessions.revoke_all(user, "REACTIVATED")
        self._audit("USER_ACTIVATED", req, checker, user)
        return {"message": "Account reactivated."}


class _DesignationAction(_UserAction):
    rule = "MC1"

    def can_submit(self, user, target) -> bool:
        # The holder may not propose their own designation; the target's role does not matter.
        if not _is_admin(user) or target is None:
            return False
        if user.pk == target.pk:
            raise PermissionDenied("You cannot change your own designations; ask another administrator.")
        return True

    def target_key(self, target, payload):
        return f"accounts.user:{target.pk}:designation:{payload['code']}"

    def snapshot(self, target):
        return {"is_active": target.is_active, "designations": sorted(current_designations(target))}

    def _code(self, payload):
        code = payload.get("code")
        if code not in Designation.values:
            raise ValidationFailed(f"Invalid designation: {code}.")
        return code

    def eligible_checkers(self, req):
        qs = _admins(super_admin_only=True)
        if req.payload.get("code") == Designation.GROUP_COMPANY_SECRETARY:
            qs = User.objects.filter(Q(pk__in=qs.values("pk")) | Q(pk__in=users_with_designation(Designation.GROUP_CEO).values("pk")))
        return qs

    def describe(self, req):
        label = Designation(req.payload["code"]).label
        before = [Designation(c).label for c in req.before.get("designations", []) if c in Designation.values]
        after = [b for b in before if b != label] + ([label] if self.code == GrantDesignation.code else [])
        return [("Designations", ", ".join(before) or "None", ", ".join(after) or "None")]


@register
class GrantDesignation(_DesignationAction):
    code = "MC1_GRANT_DESIGNATION"
    title = "Grant a checker designation"
    effect_note = "Designated people check and receive escalations for maker-checker actions."

    def validate(self, maker, target, payload):
        code = self._code(payload)
        if not target.is_active:
            raise ValidationFailed("Designations can only be given to active users.")
        if code in current_designations(target):
            raise ValidationFailed("The user already holds this designation.")
        return {"code": code}

    def apply(self, req, checker):
        code = req.payload["code"]
        UserDesignation.objects.create(user=req.target, code=code, granted_by=req.maker)
        self._audit("DESIGNATION_GRANTED", req, checker, req.target, {"code": code})
        return {"message": f"{Designation(code).label} granted."}


@register
class EndDesignation(_DesignationAction):
    code = "MC1_END_DESIGNATION"
    title = "End a checker designation"

    def validate(self, maker, target, payload):
        code = self._code(payload)
        if code not in current_designations(target):
            raise ValidationFailed("The user does not hold this designation.")
        return {"code": code}

    def apply(self, req, checker):
        code = req.payload["code"]
        UserDesignation.objects.filter(user=req.target, code=code, ended_at__isnull=True).update(
            ended_at=timezone.now(), ended_by=req.maker)
        self._audit("DESIGNATION_ENDED", req, checker, req.target, {"code": code})
        return {"message": f"{Designation(code).label} ended."}
