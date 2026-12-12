import strawberry
from django.contrib.auth import get_user_model
from django.db.models import Q
from django.utils import timezone
from strawberry.types import Info

from apps.audit.services import log_event
from apps.core import tokens
from apps.core.errors import NotAuthenticated, PermissionDenied, ValidationFailed
from apps.core.models import SystemSettings
from apps.core.permissions import IsAdmin, IsAuditReader, IsAuthenticated, Role, get_user
from apps.core.types import OperationResult, check_choice

from . import services, sessions
from .models import LoginEvent
from .types import (
    AuthPayload,
    CreateUserInput,
    LoginEventType,
    MfaEnrolment,
    UpdateProfileInput,
    UserCredentialResult,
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
    # M01-R9 / MC1-MC2 maker-checker approval is a later phase; these act directly
    # and are audited.
    @strawberry.mutation(permission_classes=[IsAdmin])
    def create_user(self, info: Info, data: CreateUserInput) -> UserCredentialResult:
        actor = get_user(info)
        check_choice(data.role, User.UserRole, "role")
        check_choice(data.director_type, User.DirectorType, "director_type")
        if data.role == Role.SUPER_ADMIN and actor.role != Role.SUPER_ADMIN:
            raise PermissionDenied("Only a system administrator can create a system administrator.")
        if User.objects.filter(email__iexact=data.email).exists():
            raise ValidationFailed("A user with this email already exists.")
        user = User.objects.create_user(password=None, **strawberry.asdict(data))
        otp = services.issue_one_time_password(user)
        log_event("USER_CREATED", actor=actor, obj=user,
                  metadata={"role": data.role, "privileged_role": data.role in services.PRIVILEGED_ROLES})
        return UserCredentialResult(user=user, one_time_password=otp)

    @strawberry.mutation(permission_classes=[IsAdmin],
                         description="Issue a one-time password (shown once) that must be changed at next sign-in (M01-R7).")
    def reset_user_password(self, info: Info, user_id: strawberry.ID) -> UserCredentialResult:
        actor = get_user(info)
        user = _target(user_id)
        services.assert_may_administer(actor, user)
        otp = services.issue_one_time_password(user)
        log_event("PASSWORD_RESET_BY_ADMIN", actor=actor, obj=user)
        return UserCredentialResult(user=user, one_time_password=otp)

    @strawberry.mutation(permission_classes=[IsAdmin])
    def change_user_role(self, info: Info, user_id: strawberry.ID, role: str) -> UserType:
        actor = get_user(info)
        check_choice(role, User.UserRole, "role")
        user = _target(user_id)
        services.assert_may_administer(actor, user)
        if role == Role.SUPER_ADMIN and actor.role != Role.SUPER_ADMIN:
            raise PermissionDenied("Only a system administrator can grant the system administrator role.")
        old = user.role
        if old == role:
            return user
        user.role = role
        user.token_version += 1  # privileges change: re-authenticate (A.5.18)
        user.save(update_fields=["role", "token_version"])
        sessions.revoke_all(user, "ROLE_CHANGED")
        action = "PRIVILEGED_ROLE_GRANTED" if role in services.PRIVILEGED_ROLES else "USER_ROLE_CHANGED"
        log_event(action, actor=actor, obj=user, metadata={"from": old, "to": role})
        return user

    @strawberry.mutation(permission_classes=[IsAdmin], description="Clear a sign-in lockout (M01-R2).")
    def unlock_user(self, info: Info, user_id: strawberry.ID) -> UserType:
        actor = get_user(info)
        user = _target(user_id)
        services.assert_may_administer(actor, user)
        was_locked = user.is_locked
        user.locked_until = None
        user.failed_login_count = 0
        user.save(update_fields=["locked_until", "failed_login_count"])
        log_event("ACCOUNT_UNLOCKED", actor=actor, obj=user, metadata={"was_locked": was_locked})
        return user

    @strawberry.mutation(permission_classes=[IsAdmin])
    def set_user_active(self, info: Info, user_id: strawberry.ID, active: bool) -> UserType:
        actor = get_user(info)
        user = _target(user_id)
        services.assert_may_administer(actor, user)
        user.is_active = active
        user.token_version += 1  # revoke sessions immediately (A.5.18 access rights)
        user.save(update_fields=["is_active", "token_version"])
        sessions.revoke_all(user, "DEACTIVATED" if not active else "REACTIVATED")
        log_event("USER_ACTIVATED" if active else "USER_DEACTIVATED", actor=actor, obj=user)
        return user

    @strawberry.mutation(permission_classes=[IsAdmin])
    def reset_user_mfa(self, info: Info, user_id: strawberry.ID) -> OperationResult:
        actor = get_user(info)
        user = _target(user_id)
        services.assert_may_administer(actor, user)
        user.mfa_enabled = False
        user.mfa_secret = ""
        user.token_version += 1
        user.save(update_fields=["mfa_enabled", "mfa_secret", "token_version"])
        sessions.revoke_all(user, "MFA_RESET")
        log_event("MFA_RESET", actor=actor, obj=user)
        return OperationResult(ok=True)
