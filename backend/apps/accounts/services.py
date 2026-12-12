import secrets
from datetime import timedelta

import pyotp
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.utils import timezone

from apps.audit.services import log_event
from apps.core.errors import NotAuthenticated, PermissionDenied, ValidationFailed
from apps.core.models import SystemSettings
from apps.core.permissions import Role

from .models import LoginEvent

User = get_user_model()

# M01-R6: one message for every sign-in failure - unknown email, wrong password,
# locked or inactive account - so the response never confirms that an account
# exists. M01-R2's "contact the company secretary" advice is folded into it.
SIGN_IN_FAILED = (
    "Invalid email or password. After repeated failed attempts the account is locked for a while; "
    "if you cannot sign in, contact the company secretary."
)


def _client(request):
    ip = request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", "")).split(",")[0].strip()
    return ip or None, request.META.get("HTTP_USER_AGENT", "")[:512]


def record_login(request, email, outcome, user=None):
    ip, ua = _client(request)
    LoginEvent.objects.create(user=user, email_attempted=email, outcome=outcome, ip_address=ip, user_agent=ua)


def _burn_hash_time(password: str):
    """Spend the time a real password check takes, so failures are indistinguishable by timing."""
    make_password(password)


def password_login(request, email: str, password: str):
    """Validate credentials with lockout. Returns user or raises NotAuthenticated(SIGN_IN_FAILED)."""
    email = email.strip().lower()
    user = User.objects.filter(email__iexact=email).first()
    if user is None:
        _burn_hash_time(password)
        record_login(request, email, LoginEvent.Outcome.BAD_PASSWORD, None)
        raise NotAuthenticated(SIGN_IN_FAILED)
    if user.is_locked:
        _burn_hash_time(password)
        record_login(request, email, LoginEvent.Outcome.LOCKED, user)
        raise NotAuthenticated(SIGN_IN_FAILED)
    if not user.is_active:
        _burn_hash_time(password)
        record_login(request, email, LoginEvent.Outcome.INACTIVE, user)
        raise NotAuthenticated(SIGN_IN_FAILED)

    if not user.check_password(password):
        policy = SystemSettings.load()
        user.failed_login_count += 1
        if user.failed_login_count >= policy.login_max_failed_attempts:
            user.locked_until = timezone.now() + timedelta(minutes=policy.login_lockout_minutes)
            user.failed_login_count = 0
            log_event("ACCOUNT_LOCKED", actor=None, obj=user)
        user.save(update_fields=["failed_login_count", "locked_until"])
        record_login(request, email, LoginEvent.Outcome.BAD_PASSWORD, user)
        raise NotAuthenticated(SIGN_IN_FAILED)

    if user.failed_login_count or user.locked_until:
        user.failed_login_count = 0
        user.locked_until = None
        user.save(update_fields=["failed_login_count", "locked_until"])
    return user


def verify_totp(user, code: str) -> bool:
    if not user.mfa_secret:
        return False
    return pyotp.TOTP(user.mfa_secret).verify(code.strip(), valid_window=1)


def begin_mfa_enrolment(user) -> str:
    user.mfa_secret = pyotp.random_base32()
    user.mfa_enabled = False
    user.save(update_fields=["mfa_secret", "mfa_enabled"])
    return pyotp.TOTP(user.mfa_secret).provisioning_uri(name=user.email, issuer_name="Board Portal")


def confirm_mfa_enrolment(user, code: str):
    if not verify_totp(user, code):
        raise ValidationFailed("The code is not valid. Check your authenticator app's time.")
    user.mfa_enabled = True
    user.save(update_fields=["mfa_enabled"])
    log_event("MFA_ENABLED", actor=user, obj=user)


def check_new_password(user, password: str):
    try:
        validate_password(password, user)
    except ValidationError as exc:
        raise ValidationFailed(" ".join(exc.messages)) from exc


def set_new_password(user, password: str):
    """User-chosen password: validates, clears a forced change and revokes every token."""
    from .sessions import revoke_all

    check_new_password(user, password)
    if user.must_change_password and user.check_password(password):
        raise ValidationFailed("Choose a new password, not the one-time password.")
    user.set_password(password)
    user.password_changed_at = timezone.now()
    user.must_change_password = False
    user.token_version += 1
    user.save(update_fields=["password", "password_changed_at", "must_change_password", "token_version"])
    revoke_all(user, "PASSWORD_CHANGED")
    log_event("PASSWORD_CHANGED", actor=user, obj=user)


# ---- Administration (M01-R7, MC2 "no one may do this for their own account") ----

PRIVILEGED_ROLES = {Role.SUPER_ADMIN, Role.COMPANY_SECRETARY}


def generate_one_time_password() -> str:
    # 20 url-safe chars (~120 bits); meets the 12-character minimum (M01-R1).
    return secrets.token_urlsafe(15)


def assert_may_administer(actor, target):
    """Admins act on other accounts only; only a system administrator acts on a system administrator."""
    if actor.pk == target.pk:
        raise PermissionDenied("You cannot do this for your own account; ask another administrator.")
    if target.role == Role.SUPER_ADMIN and actor.role != Role.SUPER_ADMIN:
        raise PermissionDenied("Only a system administrator can change a system administrator's account.")


def issue_one_time_password(user) -> str:
    """Set a random one-time password that must be changed at the next sign-in; revoke sessions."""
    from .sessions import revoke_all

    otp = generate_one_time_password()
    user.set_password(otp)
    user.must_change_password = True
    user.password_changed_at = timezone.now()
    user.failed_login_count = 0
    user.locked_until = None
    user.token_version += 1
    user.save(update_fields=["password", "must_change_password", "password_changed_at", "failed_login_count",
                             "locked_until", "token_version"])
    revoke_all(user, "PASSWORD_RESET")
    return otp
