import json

from django.test import TestCase, override_settings

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.core.models import SystemSettings

PASSWORD = "S3cure-pass-123"
LOGIN = "mutation($e:String!,$p:String!){ login(email:$e,password:$p){ accessToken mfaEnrolmentRequired } }"
UPDATE = "mutation($d:UpdateSystemSettingsInput!){ updateSystemSettings(data:$d){ loginMaxFailedAttempts sessionIdleTimeoutMinutes mfaRequired } }"


@override_settings(MFA_REQUIRED=False)
class SystemSettingsTest(TestCase):
    def setUp(self):
        User.objects.create_user("sec@example.com", PASSWORD, first_name="Grace", last_name="Sec", role="COMPANY_SECRETARY")
        User.objects.create_user("d1@example.com", PASSWORD, first_name="Ann", last_name="One", role="DIRECTOR")

    def gql(self, query, variables=None, token=None):
        headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
        return self.client.post("/graphql/", json.dumps({"query": query, "variables": variables or {}}),
                                content_type="application/json", **headers).json()

    def login(self, email, password=PASSWORD):
        return self.gql(LOGIN, {"e": email, "p": password})

    def test_admin_updates_and_change_is_audited(self):
        token = self.login("sec@example.com")["data"]["login"]["accessToken"]
        r = self.gql(UPDATE, {"d": {"loginMaxFailedAttempts": 3, "sessionIdleTimeoutMinutes": 15}}, token)
        self.assertNotIn("errors", r, r)
        self.assertEqual(r["data"]["updateSystemSettings"]["loginMaxFailedAttempts"], 3)
        self.assertTrue(AuditLog.objects.filter(action="SETTINGS_UPDATED").exists())

    def test_out_of_range_rejected(self):
        token = self.login("sec@example.com")["data"]["login"]["accessToken"]
        r = self.gql(UPDATE, {"d": {"sessionIdleTimeoutMinutes": 1}}, token)
        self.assertIn("errors", r)
        self.assertEqual(SystemSettings.load().session_idle_timeout_minutes, 30)

    def test_director_cannot_update_but_can_read(self):
        token = self.login("d1@example.com")["data"]["login"]["accessToken"]
        self.assertIn("errors", self.gql(UPDATE, {"d": {"mfaRequired": True}}, token))
        r = self.gql("{ systemSettings{ sessionIdleTimeoutMinutes } }", token=token)
        self.assertEqual(r["data"]["systemSettings"]["sessionIdleTimeoutMinutes"], 30)

    def test_lockout_follows_stored_policy(self):
        s = SystemSettings.load()
        s.login_max_failed_attempts = 3
        s.save()
        for _ in range(3):
            self.login("d1@example.com", "wrong")
        self.assertTrue(User.objects.get(email="d1@example.com").is_locked)

    def test_stored_mfa_requirement_applies(self):
        s = SystemSettings.load()
        s.mfa_required = True
        s.save()
        self.assertTrue(self.login("d1@example.com")["data"]["login"]["mfaEnrolmentRequired"])
