from django.contrib.auth.models import AnonymousUser
from django.utils import timezone

from .errors import NotAuthenticated
from .tokens import decode

PASSIVE_HEADER = "X-Portal-Passive"


class JWTAuthenticationMiddleware:
    """Resolves `Authorization: Bearer <access token>` to request.user.

    Tokens carry `ver` (token_version); bumping it on the user revokes every
    outstanding token (logout everywhere, password change, deactivation).
    Tokens also carry `sid`, the sign-in session: a revoked session, or one idle
    for longer than SystemSettings.session_idle_timeout_minutes, is rejected here
    (M01-R5, enforced on the server). Requests flagged with the X-Portal-Passive
    header (background polling) are served but do not count as activity.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        header = request.headers.get("Authorization", "")
        if header.startswith("Bearer "):
            passive = request.headers.get(PASSIVE_HEADER) == "1"
            request.user = self._resolve(header[7:].strip(), passive)
        return self.get_response(request)

    @staticmethod
    def _resolve(token, passive=False):
        from apps.accounts import sessions
        from apps.accounts.models import AuthSession

        try:
            payload = decode(token, "access")
            session = AuthSession.objects.select_related("user").get(pk=payload["sid"], user_id=payload["sub"])
        except (NotAuthenticated, AuthSession.DoesNotExist, KeyError, ValueError):
            return AnonymousUser()
        user = session.user
        if not user.is_active or payload.get("ver") != user.token_version or session.revoked_at is not None:
            return AnonymousUser()
        now = timezone.now()
        if sessions.is_idle(session, now):
            session.revoke("IDLE")
            return AnonymousUser()
        if not passive:
            sessions.touch(session, now)
        return user
