import strawberry
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone
from strawberry.types import Info

from apps.audit.services import log_event
from apps.core import tokens
from apps.core.errors import NotAuthenticated, ValidationFailed
from apps.core.models import SystemSettings
from apps.core.permissions import IsAdmin, IsAuditReader, IsAuthenticated, Role, get_user
from apps.core.types import OperationResult

from . import services, sessions
from .models import LoginEvent
from apps.approvals.types import ApprovalRequestType, to_type

from .designations import Designation
from .types import (
    AuthPayload,
    CreateUserInput,
    DesignationOption,
    LoginEventType,
    MfaEnrolment,
    UpdateProfileInput,
    UserType,
)

User = get_user_model()

PASSWORD_CHANGE = "pwchange"


def _full_session(info: Info, user, metadata: dict | None = None) -> AuthPayload:
    request = info.context.request
    services.record_login(request, user.email, LoginEvent.Outcome.SUCCESS, user)
    log_event("LOGIN", actor=user, obj=user, metadata=metadata or {})
    user.last_login = timezone.now()
    user.save(update_fields=["last_login"])
    issued = sessions.start_session(user, request)
    return AuthPayload(access_token=issued.access_token, refresh_token=issued.refresh_token, user=user)


def _after_password(info: Info, user) -> AuthPayload:
    """Password accepted: MFA first (if set up), then a forced password change, then the session."""
    if user.mfa_enabled:
        return AuthPayload(mfa_required=True, mfa_token=tokens.issue_mfa_challenge(user))
    if SystemSettings.load().effective_mfa_required:
        # Allow a restricted session only to enrol MFA.
        return AuthPayload(mfa_enrolment_required=True, mfa_token=tokens.issue_mfa_challenge(user))
    return _after_mfa(info, user, mfa=False)


def _after_mfa(info: Info, user, mfa: bool) -> AuthPayload:
    if user.must_change_password:
        return AuthPayload(password_change_required=True,
                           password_change_token=tokens.issue_challenge(user, PASSWORD_CHANGE))
    return _full_session(info, user, {"mfa": True} if mfa else None)


def _challenge_user(token: str, typ: str):
    payload = tokens.decode(token, typ)
    user = User.objects.filter(pk=payload["sub"], is_active=True).first()
    if user is None or ("ver" in payload and payload["ver"] != user.token_version):
        raise NotAuthenticated("Session expired. Please sign in again.")
    return user


def _submit(info: Info, code: str, target, payload: dict, reason: str) -> ApprovalRequestType:
    from apps.approvals import services as approvals

    return to_type(approvals.submit(get_user(info), code, target, payload, reason))


def _target(user_id) -> "User":
    user = User.objects.filter(pk=user_id).first()
    if user is None:
        raise ValidationFailed("User not found.")
    return user


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def me(self, info: Info) -> UserType:
        return get_user(info)

    @strawberry.field(permission_classes=[IsAuthenticated],
                      description="Administrators: every user. Others: people who share a current board seat with them.")
    def users(self, info: Info, search: str | None = None, role: str | None = None, active_only: bool = True) -> list[UserType]:
        viewer = get_user(info)
        qs = User.objects.all()
        if viewer.role not in Role.ADMINS:
            # S1 need-to-know: only people holding a current seat on a board the viewer can see.
            from apps.entities.access import visible_board_ids
            from apps.entities.models import BoardMembership

            today = timezone.localdate()
            colleagues = BoardMembership.objects.filter(board_id__in=visible_board_ids(viewer), start_date__lte=today).filter(
                Q(end_date__isnull=True) | Q(end_date__gte=today)
            ).values("user_id")
            qs = qs.filter(Q(pk__in=colleagues) | Q(pk=viewer.pk))
        if active_only:
            qs = qs.filter(is_active=True)
        if role:
            qs = qs.filter(role=role)
        if search:
            qs = qs.filter(Q(email__icontains=search) | Q(last_name__icontains=search) | Q(first_name__icontains=search))
        return list(qs[:500])

    @strawberry.field(permission_classes=[IsAuthenticated], description="Maker-checker designations (codes and labels).")
    def designation_options(self) -> list[DesignationOption]:
        return [DesignationOption(value=c.value, label=c.label) for c in Designation]

    @strawberry.field(permission_classes=[IsAuditReader])
    def login_events(self, info: Info, limit: int = 100) -> list[LoginEventType]:
        return list(LoginEvent.objects.all()[: min(limit, 1000)])


@strawberry.type
class Mutation:
    @strawberry.mutation
    def login(self, info: Info, email: str, password: str) -> AuthPayload:
        user = services.password_login(info.context.request, email, password)
        return _after_password(info, user)

    @strawberry.mutation
    def verify_mfa(self, info: Info, mfa_token: str, code: str) -> AuthPayload:
        user = _challenge_user(mfa_token, "mfa")
        request = info.context.request
        if not services.verify_totp(user, code):
            services.record_login(request, user.email, LoginEvent.Outcome.BAD_MFA, user)
            raise NotAuthenticated("Invalid verification code.")
        if not user.mfa_enabled:  # completing first-time enrolment
            services.confirm_mfa_enrolment(user, code)
        return _after_mfa(info, user, mfa=True)

    @strawberry.mutation
    def begin_mfa_enrolment_with_challenge(self, info: Info, mfa_token: str) -> MfaEnrolment:
        """Used straight after password login when MFA is mandatory but not set up."""
        user = _challenge_user(mfa_token, "mfa")
        if user.mfa_enabled:
            raise ValidationFailed("MFA is already enabled.")
        uri = services.begin_mfa_enrolment(user)
        return MfaEnrolment(otpauth_uri=uri, secret=user.mfa_secret)

    @strawberry.mutation(description="Set a new password after signing in with a one-time password (M01-R7).")
    def complete_password_change(self, info: Info, password_change_token: str, new_password: str) -> AuthPayload:
        user = _challenge_user(password_change_token, PASSWORD_CHANGE)
        if not user.must_change_password:
            raise ValidationFailed("No password change is pending.")
        services.set_new_password(user, new_password)
        return _full_session(info, user, {"mfa": user.mfa_enabled, "password_changed": True})

    @strawberry.mutation
    def refresh_token(self, info: Info, refresh_token: str) -> AuthPayload:
        user, issued = sessions.rotate(refresh_token)
        return AuthPayload(access_token=issued.access_token, refresh_token=issued.refresh_token, user=user)

    @strawberry.mutation(description="Sign out this device: revokes the session the refresh token belongs to.")
    def logout(self, info: Info, refresh_token: str) -> OperationResult:
        sessions.revoke_by_refresh_token(refresh_token)
        return OperationResult(ok=True)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def logout_everywhere(self, info: Info) -> OperationResult:
        user = get_user(info)
        user.revoke_tokens()
        sessions.revoke_all(user, "LOGOUT_ALL")
        log_event("LOGOUT_ALL", actor=user, obj=user)
        return OperationResult(ok=True)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def change_password(self, info: Info, current_password: str, new_password: str) -> OperationResult:
        user = get_user(info)
        if not user.check_password(current_password):
            raise ValidationFailed("Current password is incorrect.")
        services.set_new_password(user, new_password)
        return OperationResult(ok=True, message="Password changed. Please sign in again.")

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def update_profile(self, info: Info, data: UpdateProfileInput) -> UserType:
        user = get_user(info)
        changed = []
        for field, value in strawberry.asdict(data).items():
            if value is not None and getattr(user, field) != value:
                changed.append(field)
                setattr(user, field, value)
        if changed:
            user.save(update_fields=changed)
            # Field names only: the trail need not hold another copy of personal data.
            log_event("PROFILE_UPDATED", actor=user, obj=user, metadata={"fields": changed})
        return user

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def accept_privacy_notice(self, info: Info) -> UserType:
        user = get_user(info)
        user.privacy_notice_accepted_at = timezone.now()
        user.save(update_fields=["privacy_notice_accepted_at"])
        log_event("PRIVACY_NOTICE_ACCEPTED", actor=user, obj=user)
        return user

    # ---- Administration (system administrator, company secretary) ----------
    # M01-R9 / MC1-MC2: every change below is held for a second administrator's
    # approval (apps.approvals; handlers in approval_actions.py). The mutations
    # return the pending request; nothing changes until a checker approves.
    # Deactivation is the exception: removing access is immediate (A.5.18).
    @strawberry.mutation(permission_classes=[IsAdmin], description="Submit a new user for approval (MC1).")
    def create_user(self, info: Info, data: CreateUserInput, reason: str) -> ApprovalRequestType:
        return _submit(info, "MC1_CREATE_USER", None, strawberry.asdict(data), reason)

    @strawberry.mutation(permission_classes=[IsAdmin],
                         description="Submit a password reset for approval (MC2). The one-time password is shown to the checker on approval.")
    def reset_user_password(self, info: Info, user_id: strawberry.ID, reason: str) -> ApprovalRequestType:
        return _submit(info, "MC2_RESET_PASSWORD", _target(user_id), {}, reason)

    @strawberry.mutation(permission_classes=[IsAdmin], description="Submit a role change for approval (MC1).")
    def change_user_role(self, info: Info, user_id: strawberry.ID, role: str, reason: str) -> ApprovalRequestType:
        return _submit(info, "MC1_CHANGE_ROLE", _target(user_id), {"role": role}, reason)

    @strawberry.mutation(permission_classes=[IsAdmin], description="Submit clearing a sign-in lockout for approval (MC2, M01-R2).")
    def unlock_user(self, info: Info, user_id: strawberry.ID, reason: str) -> ApprovalRequestType:
        return _submit(info, "MC2_UNLOCK", _target(user_id), {}, reason)

    @strawberry.mutation(permission_classes=[IsAdmin], description="Submit reactivating an account for approval (MC2).")
    def reactivate_user(self, info: Info, user_id: strawberry.ID, reason: str) -> ApprovalRequestType:
        return _submit(info, "MC2_REACTIVATE", _target(user_id), {}, reason)

    @strawberry.mutation(permission_classes=[IsAdmin], description="Submit an MFA reset for approval (MC2).")
    def reset_user_mfa(self, info: Info, user_id: strawberry.ID, reason: str) -> ApprovalRequestType:
        return _submit(info, "MC2_RESET_MFA", _target(user_id), {}, reason)

    @strawberry.mutation(permission_classes=[IsAdmin], description="Submit granting a checker designation for approval.")
    def grant_designation(self, info: Info, user_id: strawberry.ID, code: str, reason: str) -> ApprovalRequestType:
        return _submit(info, "MC1_GRANT_DESIGNATION", _target(user_id), {"code": code}, reason)

    @strawberry.mutation(permission_classes=[IsAdmin], description="Submit ending a checker designation for approval.")
    def end_designation(self, info: Info, user_id: strawberry.ID, code: str, reason: str) -> ApprovalRequestType:
        return _submit(info, "MC1_END_DESIGNATION", _target(user_id), {"code": code}, reason)

    @strawberry.mutation(permission_classes=[IsAdmin],
                         description="Deactivate an account immediately (removing access is not held for approval, A.5.18). Reactivation is MC2.")
    def deactivate_user(self, info: Info, user_id: strawberry.ID, reason: str) -> UserType:
        actor = get_user(info)
        user = _target(user_id)
        services.assert_may_administer(actor, user)
        if not reason.strip():
            raise ValidationFailed("Give a reason for deactivating the account.")
        if not user.is_active:
            return user
        user.is_active = False
        user.token_version += 1  # revoke sessions immediately (A.5.18 access rights)
        user.save(update_fields=["is_active", "token_version"])
        sessions.revoke_all(user, "DEACTIVATED")
        log_event("USER_DEACTIVATED", actor=actor, obj=user, metadata={"reason": reason.strip()})
        return user
