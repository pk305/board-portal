"""M01-R2/R6/R7, M01 roles, S2 logging of profile and privacy actions."""
from django.test import override_settings

from apps.accounts.models import LoginEvent, User
from apps.accounts.services import SIGN_IN_FAILED
from apps.audit.models import AuditLog
from apps.core.models import SystemSettings
from apps.entities.models import Board, BoardMembership, Entity

from .helpers import PW, GqlTestCase

RESET = "mutation($u:ID!){ resetUserPassword(userId:$u, reason:\"Lost password\"){ id status } }"
COMPLETE = """mutation($t:String!,$p:String!){ completePasswordChange(passwordChangeToken:$t,newPassword:$p){
  accessToken refreshToken } }"""
ROLE = "mutation($u:ID!,$r:String!){ changeUserRole(userId:$u, role:$r, reason:\"New duties\"){ id status } }"
APPROVE = "mutation($id:ID!){ approveRequest(id:$id){ oneTimePassword message request{ status } } }"


class AdminAccountTest(GqlTestCase):
    """M01-R7 with MC1/MC2: the admin (maker) submits, a second admin (checker) approves."""

    def setUp(self):
        self.admin = self.make_user("admin@example.com", "SUPER_ADMIN")
        self.cosec = self.make_user("cosec@example.com", "COMPANY_SECRETARY")
        self.d1 = self.make_user("d1@example.com")
        self.cosec_tok = self.login("cosec@example.com")["accessToken"]
        self.admin_tok = self.login("admin@example.com")["accessToken"]

    def submit_and_approve(self, query, variables=None, maker_tok=None, checker_tok=None):
        r = self.gql(query, variables, maker_tok or self.cosec_tok)
        self.assertNotIn("errors", r, r)
        req = next(iter(r["data"].values()))
        self.assertEqual(req["status"], "PENDING")
        a = self.gql(APPROVE, {"id": req["id"]}, checker_tok or self.admin_tok)
        self.assertNotIn("errors", a, a)
        return a["data"]["approveRequest"]

    def test_create_user_one_time_password_shown_to_checker_once(self):
        res = self.submit_and_approve("""mutation{ createUser(data:{email:"New@example.com", firstName:"N", lastName:"U",
                     role:"DIRECTOR"}, reason:"Joins the board"){ id status } }""")
        otp = res["oneTimePassword"]
        self.assertTrue(otp)
        self.assertTrue(User.objects.get(email="new@example.com").must_change_password)
        login = self.login("new@example.com", otp)
        self.assertTrue(login["passwordChangeRequired"])
        self.assertIsNone(login["accessToken"])

    def test_reset_password_forces_change_before_full_session(self):
        otp = self.submit_and_approve(RESET, {"u": str(self.d1.id)})["oneTimePassword"]
        self.assertTrue(AuditLog.objects.filter(action="PASSWORD_RESET_BY_ADMIN").exists())
        self.assertIn("errors", self.login_raw("d1@example.com", PW))  # old password gone
        step = self.login("d1@example.com", otp)
        self.assertTrue(step["passwordChangeRequired"])
        # Re-using the one-time password as the new one is refused.
        self.assertIn("errors", self.gql(COMPLETE, {"t": step["passwordChangeToken"], "p": otp}))
        done = self.gql(COMPLETE, {"t": step["passwordChangeToken"], "p": "Another-g00d-pass!"})
        self.assertNotIn("errors", done, done)
        self.assertTrue(done["data"]["completePasswordChange"]["accessToken"])
        self.assertFalse(User.objects.get(pk=self.d1.pk).must_change_password)
        # The change token is single use (token_version bumped).
        self.assertIn("errors", self.gql(COMPLETE, {"t": step["passwordChangeToken"], "p": "Yet-an0ther-pass!"}))

    @override_settings(MFA_REQUIRED=True)
    def test_mfa_comes_before_password_change(self):
        otp = self.submit_and_approve(RESET, {"u": str(self.d1.id)})["oneTimePassword"]
        step = self.login("d1@example.com", otp)
        self.assertTrue(step["mfaEnrolmentRequired"])
        self.assertFalse(step["passwordChangeRequired"])

    def test_admin_cannot_act_on_own_account_or_escalate(self):
        self.assertIn("errors", self.gql(RESET, {"u": str(self.cosec.id)}, self.cosec_tok))
        self.assertIn("errors", self.gql(RESET, {"u": str(self.admin.id)}, self.cosec_tok))
        self.assertIn("errors", self.gql(ROLE, {"u": str(self.d1.id), "r": "SUPER_ADMIN"}, self.cosec_tok))
        d1 = self.login("d1@example.com")["accessToken"]
        self.assertIn("errors", self.gql(RESET, {"u": str(self.cosec.id)}, d1))

    def test_change_role_audited_and_privileged_grant_distinct(self):
        self.submit_and_approve(ROLE, {"u": str(self.d1.id), "r": "CHAIR"})
        self.assertEqual(User.objects.get(pk=self.d1.pk).role, "CHAIR")
        self.assertTrue(AuditLog.objects.filter(action="USER_ROLE_CHANGED").exists())
        self.submit_and_approve(ROLE, {"u": str(self.d1.id), "r": "COMPANY_SECRETARY"})
        log = AuditLog.objects.get(action="PRIVILEGED_ROLE_GRANTED")
        self.assertEqual(log.metadata["from"], "CHAIR")
        self.assertEqual(log.metadata["to"], "COMPANY_SECRETARY")
        self.assertEqual(log.actor, self.admin)  # the checker applies it
        self.assertEqual(log.metadata["maker"], "cosec@example.com")

    def test_unlock_user(self):
        s = SystemSettings.load()
        s.login_max_failed_attempts = 2
        s.save()
        for _ in range(2):
            self.login_raw("d1@example.com", "wrong")
        self.assertTrue(User.objects.get(pk=self.d1.pk).is_locked)
        self.submit_and_approve('mutation($u:ID!){ unlockUser(userId:$u, reason:"Called in"){ id status } }',
                                {"u": str(self.d1.id)})
        self.assertFalse(User.objects.get(pk=self.d1.pk).is_locked)
        self.assertTrue(AuditLog.objects.filter(action="ACCOUNT_UNLOCKED").exists())
        self.login("d1@example.com")

    def test_deactivation_is_immediate_reactivation_needs_approval(self):
        r = self.gql('mutation($u:ID!){ deactivateUser(userId:$u, reason:"Left the board"){ isActive } }',
                     {"u": str(self.d1.id)}, self.cosec_tok)
        self.assertFalse(r["data"]["deactivateUser"]["isActive"])
        self.assertTrue(AuditLog.objects.filter(action="USER_DEACTIVATED").exists())
        q = 'mutation($u:ID!){ reactivateUser(userId:$u, reason:"Rejoined"){ id status } }'
        r = self.gql(q, {"u": str(self.d1.id)}, self.cosec_tok)
        self.assertFalse(User.objects.get(pk=self.d1.pk).is_active)  # MC-R2: not yet
        self.gql(APPROVE, {"id": r["data"]["reactivateUser"]["id"]}, self.admin_tok)
        self.assertTrue(User.objects.get(pk=self.d1.pk).is_active)


class SignInMessageTest(GqlTestCase):
    def test_unknown_locked_and_wrong_password_look_identical(self):
        self.make_user("d1@example.com")
        s = SystemSettings.load()
        s.login_max_failed_attempts = 1
        s.save()
        wrong = self.login_raw("d1@example.com", "wrong")["errors"][0]["message"]
        locked = self.login_raw("d1@example.com", PW)["errors"][0]["message"]  # correct password, but locked
        unknown = self.login_raw("nobody@example.com", PW)["errors"][0]["message"]
        self.assertEqual({wrong, locked, unknown}, {SIGN_IN_FAILED})
        self.assertIn("company secretary", SIGN_IN_FAILED)
        self.assertEqual(LoginEvent.objects.filter(outcome="LOCKED").count(), 1)

    def test_unknown_email_spends_hash_time(self):
        from unittest import mock

        with mock.patch("apps.accounts.services.make_password") as mp:
            self.login_raw("nobody@example.com", PW)
            mp.assert_called_once()


class ProfileAndPrivacyTest(GqlTestCase):
    def setUp(self):
        self.d1 = self.make_user("d1@example.com", phone="+254700000001")
        self.tok = self.login("d1@example.com")["accessToken"]

    def test_update_profile_and_privacy_notice_audited(self):
        self.gql('mutation{ updateProfile(data:{title:"Chair of audit"}){ title } }', token=self.tok)
        self.assertEqual(AuditLog.objects.get(action="PROFILE_UPDATED").metadata, {"fields": ["title"]})
        r = self.gql("{ me { privacyNoticeAcceptedAt } }", token=self.tok)
        self.assertIsNone(r["data"]["me"]["privacyNoticeAcceptedAt"])
        r = self.gql("mutation{ acceptPrivacyNotice{ privacyNoticeAcceptedAt } }", token=self.tok)
        self.assertIsNotNone(r["data"]["acceptPrivacyNotice"]["privacyNoticeAcceptedAt"])
        self.assertTrue(AuditLog.objects.filter(action="PRIVACY_NOTICE_ACCEPTED").exists())


class UsersQueryScopeTest(GqlTestCase):
    def setUp(self):
        import datetime

        self.cosec = self.make_user("cosec@example.com", "COMPANY_SECRETARY", phone="+254700000009")
        self.d1 = self.make_user("d1@example.com", phone="+254700000001")
        self.d2 = self.make_user("d2@example.com", phone="+254700000002")
        self.stranger = self.make_user("x@example.com", phone="+254700000003")
        board = Board.objects.create(entity=Entity.objects.create(name="E Ltd", entity_type="HOLDING"), name="Main")
        for u in (self.d1, self.d2):
            BoardMembership.objects.create(board=board, user=u, position="MEMBER", start_date=datetime.date(2020, 1, 1))

    def test_admin_sees_all_with_contact_details(self):
        tok = self.login("cosec@example.com")["accessToken"]
        users = self.gql("{ users { email phone } }", token=tok)["data"]["users"]
        self.assertEqual(len(users), 4)
        self.assertIn("+254700000003", {u["phone"] for u in users})

    def test_director_sees_only_board_colleagues_without_phone(self):
        tok = self.login("d1@example.com")["accessToken"]
        users = self.gql("{ users { email phone } }", token=tok)["data"]["users"]
        self.assertEqual({u["email"] for u in users}, {"d1@example.com", "d2@example.com"})
        phones = {u["email"]: u["phone"] for u in users}
        self.assertEqual(phones["d2@example.com"], "")
        self.assertEqual(phones["d1@example.com"], "+254700000001")
