"""JWT issuing/verification. Short-lived access tokens + single-use rotating refresh tokens.

Claims (M01-R4/R5, document 04 "Session"):
  sub        user id
  ver        user.token_version - bumping it revokes every token of the user
  sid        sign-in session (refresh-token family) id; access + refresh
  jti        unique id; for refresh tokens it must equal the session's current_jti
  auth_time  when the user signed in; never extended, so the session ends
             REFRESH_TTL (12 h) after sign-in however often it is refreshed
"""
import uuid
from datetime import datetime, timezone

import jwt
from django.conf import settings

from .errors import NotAuthenticated


def _now():
    return datetime.now(tz=timezone.utc)


def _encode(payload: dict, ttl, not_after: datetime | None = None) -> tuple[str, str]:
    cfg = settings.JWT
    now = _now()
    exp = now + ttl
    if not_after is not None and not_after < exp:
        exp = not_after
    jti = payload.pop("jti", None) or uuid.uuid4().hex
    payload = {
        **payload,
        "iss": cfg["ISSUER"],
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
        "jti": jti,
    }
    return jwt.encode(payload, cfg["SIGNING_KEY"], algorithm=cfg["ALGORITHM"]), jti


def session_deadline(auth_time: datetime) -> datetime:
    """Absolute end of a sign-in session."""
    return auth_time + settings.JWT["REFRESH_TTL"]


def issue_access_token(user, sid: str, auth_time: datetime) -> str:
    token, _ = _encode(
        {"sub": str(user.pk), "typ": "access", "ver": user.token_version, "sid": str(sid)},
        settings.JWT["ACCESS_TTL"],
        not_after=session_deadline(auth_time),
    )
    return token


def issue_refresh_token(user, sid: str, auth_time: datetime, jti: str) -> str:
    token, _ = _encode(
        {
            "sub": str(user.pk),
            "typ": "refresh",
            "ver": user.token_version,
            "sid": str(sid),
            "auth_time": int(auth_time.timestamp()),
            "jti": jti,
        },
        settings.JWT["REFRESH_TTL"],
        not_after=session_deadline(auth_time),
    )
    return token


def issue_challenge(user, typ: str, ttl=None) -> str:
    """Short-lived token for a restricted step (MFA, forced password change)."""
    token, _ = _encode(
        {"sub": str(user.pk), "typ": typ, "ver": user.token_version}, ttl or settings.JWT["MFA_TTL"]
    )
    return token


def issue_mfa_challenge(user) -> str:
    return issue_challenge(user, "mfa")


def decode(token: str, expected_type: str) -> dict:
    cfg = settings.JWT
    try:
        payload = jwt.decode(
            token, cfg["SIGNING_KEY"], algorithms=[cfg["ALGORITHM"]], issuer=cfg["ISSUER"]
        )
    except jwt.ExpiredSignatureError as exc:
        raise NotAuthenticated("Session expired. Please sign in again.") from exc
    except jwt.InvalidTokenError as exc:
        raise NotAuthenticated("Invalid token.") from exc
    if payload.get("typ") != expected_type:
        raise NotAuthenticated("Invalid token type.")
    return payload
