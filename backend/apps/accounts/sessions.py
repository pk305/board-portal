"""Sign-in sessions: idle timeout, absolute limit and single-use refresh tokens.

M01-R4, M01-R5 and document 04 "Security architecture - Session".
"""
import uuid
from dataclasses import dataclass
from datetime import timedelta

from django.db import transaction
from django.utils import timezone

from apps.audit.services import log_event
from apps.core import tokens
from apps.core.errors import NotAuthenticated
from apps.core.models import SystemSettings

from .models import AuthSession

# Two browser tabs share one refresh cookie and may refresh at the same moment.
# The token rotated away less than this long ago is accepted once more (it is
# answered with the *current* jti, so no second branch is created).
ROTATION_GRACE = timedelta(seconds=30)
# last_activity_at is written at most this often per session, keeping the
# per-request cost to a read.
ACTIVITY_WRITE_INTERVAL = timedelta(seconds=60)

SESSION_EXPIRED = "Session expired. Please sign in again."


@dataclass
class IssuedTokens:
    access_token: str
    refresh_token: str


def _client(request):
    if request is None:
        return None, ""
    ip = request.META.get("HTTP_X_FORWARDED_FOR", request.META.get("REMOTE_ADDR", "")).split(",")[0].strip()
    return ip or None, request.META.get("HTTP_USER_AGENT", "")[:512]


def idle_limit() -> timedelta:
    return timedelta(minutes=SystemSettings.load().session_idle_timeout_minutes)


def is_idle(session: AuthSession, now=None, limit: timedelta | None = None) -> bool:
    now = now or timezone.now()
    return now - session.last_activity_at > (limit or idle_limit())


def is_past_deadline(session: AuthSession, now=None) -> bool:
    return (now or timezone.now()) >= tokens.session_deadline(session.auth_time)


def _issue(user, session: AuthSession) -> IssuedTokens:
    return IssuedTokens(
        access_token=tokens.issue_access_token(user, session.pk, session.auth_time),
        refresh_token=tokens.issue_refresh_token(user, session.pk, session.auth_time, session.current_jti),
    )


def start_session(user, request=None) -> IssuedTokens:
    now = timezone.now()
    ip, ua = _client(request)
    session = AuthSession.objects.create(
        user=user, auth_time=now, last_activity_at=now, current_jti=uuid.uuid4().hex, ip_address=ip, user_agent=ua
    )
    return _issue(user, session)


def rotate(refresh_token: str):
    """Exchange a refresh token for a new pair. Returns (user, IssuedTokens)."""
    payload = tokens.decode(refresh_token, "refresh")
    sid, jti = payload.get("sid"), payload.get("jti")
    if not sid or not jti:
        raise NotAuthenticated("Session revoked.")
    now = timezone.now()
    # Revocations must commit, so failures are decided inside the transaction
    # and raised after it.
    failure = None
    with transaction.atomic():
        session = (
            AuthSession.objects.select_for_update().select_related("user").filter(pk=sid, user_id=payload["sub"]).first()
        )
        if session is None or session.revoked_at is not None:
            raise NotAuthenticated("Session revoked.")
        user = session.user
        if not user.is_active or payload.get("ver") != user.token_version:
            failure = ("REVOKED", "Session revoked.")
        elif is_past_deadline(session, now):
            failure = ("EXPIRED", SESSION_EXPIRED)
        elif is_idle(session, now):
            failure = ("IDLE", SESSION_EXPIRED)
        elif jti == session.current_jti:
            session.previous_jti = session.current_jti
            session.current_jti = uuid.uuid4().hex
            session.rotated_at = now
            session.save(update_fields=["previous_jti", "current_jti", "rotated_at"])
        elif jti == session.previous_jti and session.rotated_at and now - session.rotated_at <= ROTATION_GRACE:
            pass  # concurrent refresh from another tab: answer with the current jti
        else:
            failure = ("REUSE", "Session revoked.")
        if failure:
            session.revoke(failure[0])
            if failure[0] == "REUSE":
                log_event("REFRESH_TOKEN_REUSE", actor=None, obj=user, metadata={"session": str(session.pk)})
        else:
            issued = _issue(user, session)
    if failure:
        raise NotAuthenticated(failure[1])
    return user, issued


def revoke_by_refresh_token(refresh_token: str) -> bool:
    """Sign out this device. Invalid or expired tokens are ignored (nothing left to revoke)."""
    try:
        payload = tokens.decode(refresh_token, "refresh")
    except NotAuthenticated:
        return False
    session = AuthSession.objects.filter(pk=payload.get("sid"), user_id=payload.get("sub")).first()
    if session is None:
        return False
    session.revoke("LOGOUT")
    return True


def revoke_all(user, reason: str):
    AuthSession.objects.filter(user=user, revoked_at__isnull=True).update(revoked_at=timezone.now(), revoked_reason=reason)


def touch(session: AuthSession, now=None):
    """Record activity, throttled so most requests cost no write."""
    now = now or timezone.now()
    if now - session.last_activity_at >= ACTIVITY_WRITE_INTERVAL:
        AuthSession.objects.filter(pk=session.pk).update(last_activity_at=now)
        type(session.user).objects.filter(pk=session.user_id).update(last_activity_at=now)
        session.last_activity_at = now
