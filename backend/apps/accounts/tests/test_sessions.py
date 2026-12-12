"""M01-R4/R5, document 04 "Session": idle timeout, absolute limit, single-use refresh tokens."""
from datetime import timedelta
from unittest import mock

import jwt
from django.conf import settings
from django.utils import timezone

from apps.accounts.models import AuthSession
from apps.audit.models import AuditLog
from apps.core.models import SystemSettings

from .helpers import REFRESH, GqlTestCase

ME = "{ me { email } }"


class SessionTest(GqlTestCase):
    def setUp(self):
        self.user = self.make_user("d1@example.com")

    def test_access_token_works_and_records_activity(self):
        tok = self.login("d1@example.com")
        self.assertEqual(self.gql(ME, token=tok["accessToken"])["data"]["me"]["email"], "d1@example.com")
        s = AuthSession.objects.get(user=self.user)
        self.assertIsNone(s.revoked_at)

    def test_idle_session_rejected_by_server(self):
        tok = self.login("d1@example.com")
        idle = SystemSettings.load().session_idle_timeout_minutes
        AuthSession.objects.update(last_activity_at=timezone.now() - timedelta(minutes=idle + 1))
        self.assertIn("errors", self.gql(ME, token=tok["accessToken"]))
        self.assertIn("errors", self.gql(REFRESH, {"t": tok["refreshToken"]}))
        self.assertEqual(AuthSession.objects.get().revoked_reason, "IDLE")

    def test_passive_requests_do_not_count_as_activity(self):
        tok = self.login("d1@example.com")
        old = timezone.now() - timedelta(minutes=5)
        AuthSession.objects.update(last_activity_at=old)
        self.gql(ME, token=tok["accessToken"], HTTP_X_PORTAL_PASSIVE="1")
        self.assertEqual(AuthSession.objects.get().last_activity_at, old)
        self.gql(ME, token=tok["accessToken"])
        self.assertGreater(AuthSession.objects.get().last_activity_at, old)

    def test_refresh_rotates_and_old_token_reuse_revokes_family(self):
        tok = self.login("d1@example.com")
        r1 = self.gql(REFRESH, {"t": tok["refreshToken"]})["data"]["refreshToken"]
        r2 = self.gql(REFRESH, {"t": r1["refreshToken"]})["data"]["refreshToken"]
        # The first token is now two rotations old: reuse => theft => session revoked.
        self.assertIn("errors", self.gql(REFRESH, {"t": tok["refreshToken"]}))
        self.assertEqual(AuthSession.objects.get().revoked_reason, "REUSE")
        self.assertIn("errors", self.gql(REFRESH, {"t": r2["refreshToken"]}))
        self.assertIn("errors", self.gql(ME, token=r2["accessToken"]))
        self.assertTrue(AuditLog.objects.filter(action="REFRESH_TOKEN_REUSE").exists())

    def test_concurrent_refresh_within_grace_is_tolerated(self):
        tok = self.login("d1@example.com")
        self.assertNotIn("errors", self.gql(REFRESH, {"t": tok["refreshToken"]}))
        r = self.gql(REFRESH, {"t": tok["refreshToken"]})  # second tab, same cookie value
        self.assertNotIn("errors", r, r)
        self.assertIsNone(AuthSession.objects.get().revoked_at)

    def test_absolute_limit_not_extended_by_refresh(self):
        tok = self.login("d1@example.com")
        claims = jwt.decode(tok["refreshToken"], options={"verify_signature": False})
        new = self.gql(REFRESH, {"t": tok["refreshToken"]})["data"]["refreshToken"]["refreshToken"]
        new_claims = jwt.decode(new, options={"verify_signature": False})
        self.assertEqual(new_claims["auth_time"], claims["auth_time"])
        self.assertLessEqual(new_claims["exp"], claims["auth_time"] + int(settings.JWT["REFRESH_TTL"].total_seconds()))
        # After 12 h the session is over even if refreshed constantly.
        AuthSession.objects.update(auth_time=timezone.now() - settings.JWT["REFRESH_TTL"] - timedelta(seconds=1))
        self.assertIn("errors", self.gql(REFRESH, {"t": new}))

    def test_logout_revokes_this_session_only(self):
        a = self.login("d1@example.com")
        b = self.login("d1@example.com")
        self.gql("mutation($t:String!){ logout(refreshToken:$t){ ok } }", {"t": a["refreshToken"]})
        self.assertIn("errors", self.gql(ME, token=a["accessToken"]))
        self.assertNotIn("errors", self.gql(ME, token=b["accessToken"]))

    def test_logout_everywhere_revokes_all(self):
        a = self.login("d1@example.com")
        self.gql("mutation{ logoutEverywhere{ ok } }", token=a["accessToken"])
        self.assertIn("errors", self.gql(REFRESH, {"t": a["refreshToken"]}))

    def test_activity_write_is_throttled(self):
        tok = self.login("d1@example.com")
        with mock.patch("apps.accounts.sessions.AuthSession.objects.filter") as f:
            self.gql(ME, token=tok["accessToken"])
            f.assert_not_called()  # session just created: no write needed
