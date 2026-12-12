"""Maker-checker engine: doc 02 MC-R1..MC-R8, W8, MC1/MC2 end to end."""
from datetime import date, datetime
from unittest import mock
from zoneinfo import ZoneInfo

from django.utils import timezone

from apps.accounts.designations import Designation, has_designation, users_with_designation
from apps.accounts.models import User, UserDesignation
from apps.accounts.tests.helpers import GqlTestCase
from apps.approvals import registry, services
from apps.approvals.models import ApprovalRequest, InboxEscalation
from apps.approvals.registry import InboxItem
from apps.approvals.workdays import is_working_day, kenyan_public_holidays, working_days_between
from apps.audit.models import AuditLog
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.models import SystemSettings
from apps.notifications.models import Notification

S = ApprovalRequest.Status
NBO = ZoneInfo("Africa/Nairobi")


class Base(GqlTestCase):
    def setUp(self):
        self.admin = self.make_user("admin@example.com", "SUPER_ADMIN")
        self.admin2 = self.make_user("admin2@example.com", "SUPER_ADMIN")
        self.cosec = self.make_user("cosec@example.com", "COMPANY_SECRETARY")
        self.d1 = self.make_user("d1@example.com")
        self.ceo = self.make_user("ceo@example.com", "EXECUTIVE")

    def designate(self, user, code):
        return UserDesignation.objects.create(user=user, code=code)


class DesignationApiTest(Base):
    def test_has_and_users_with_designation(self):
        self.designate(self.cosec, Designation.GROUP_COMPANY_SECRETARY)
        ended = self.designate(self.d1, Designation.CFO)
        ended.ended_at = timezone.now()
        ended.save()
        self.assertTrue(has_designation(self.cosec, Designation.GROUP_COMPANY_SECRETARY, Designation.CFO))
        self.assertFalse(has_designation(self.d1, Designation.CFO))
        self.assertEqual(list(users_with_designation("GROUP_COMPANY_SECRETARY")), [self.cosec])
        self.cosec.is_active = False
        self.cosec.save()
        self.assertFalse(has_designation(self.cosec, Designation.GROUP_COMPANY_SECRETARY))
        self.assertEqual(users_with_designation(Designation.GROUP_COMPANY_SECRETARY).count(), 0)


class RulesTest(Base):
    def test_mc_r1_maker_cannot_approve_even_with_two_roles(self):
        # The maker is a system administrator and also the Group Company Secretary (fallback route).
        self.designate(self.admin, Designation.GROUP_COMPANY_SECRETARY)
        req = services.submit(self.admin, "MC1_CHANGE_ROLE", self.d1, {"role": "CHAIR"}, "Chairs now")
        with self.assertRaises(PermissionDenied):
            services.approve(self.admin, req.pk)
        ok, why = services.can_approve(self.admin, req)
        self.assertFalse(ok)
        self.assertIn("different person", why)
        # The person whose role changes cannot check it either.
        self.d1.role = "COMPANY_SECRETARY"
        self.d1.save()
        req2 = services.submit(self.admin, "MC2_RESET_MFA", self.cosec, {}, "Lost phone")
        with self.assertRaises(PermissionDenied):
            services.approve(self.cosec, req2.pk)

    def test_mc_r2_target_unchanged_until_approved(self):
        req = services.submit(self.cosec, "MC1_CHANGE_ROLE", self.d1, {"role": "CHAIR"}, "Elected chair")
        self.assertEqual(User.objects.get(pk=self.d1.pk).role, "DIRECTOR")
        self.assertEqual(services.pending_request_for(self.d1).pk, req.pk)
        services.approve(self.admin, req.pk)
        self.assertEqual(User.objects.get(pk=self.d1.pk).role, "CHAIR")
        self.assertIsNone(services.pending_request_for(self.d1))

    def test_reason_required_on_submit_and_reject(self):
        with self.assertRaises(ValidationFailed):
            services.submit(self.cosec, "MC2_RESET_MFA", self.d1, {}, "  ")
        req = services.submit(self.cosec, "MC2_RESET_MFA", self.d1, {}, "Lost phone")
        with self.assertRaises(ValidationFailed):
            services.reject(self.admin, req.pk, "")
        services.reject(self.admin, req.pk, "Call the director first")
        req.refresh_from_db()
        self.assertEqual(req.status, S.REJECTED)
        self.assertTrue(Notification.objects.filter(user=self.cosec, title__startswith="Returned to you").exists())

    def test_mc_r5_resubmit_supersedes_and_restarts(self):
        req = services.submit(self.cosec, "MC1_CHANGE_ROLE", self.d1, {"role": "CHAIR"}, "v1")
        again = services.submit(self.cosec, "MC1_CHANGE_ROLE", self.d1, {"role": "OBSERVER"}, "v2")
        req.refresh_from_db()
        self.assertEqual(req.status, S.SUPERSEDED)
        self.assertEqual((again.version, again.previous_id), (2, req.pk))
        with self.assertRaises(PermissionDenied):
            services.approve(self.admin, req.pk)  # the old version can no longer be approved
        services.reject(self.admin, again.pk, "Wrong role")
        v3 = services.resubmit(self.cosec, again.pk, payload={"role": "EXECUTIVE"}, reason="Fixed")
        self.assertEqual((v3.version, v3.status), (3, S.PENDING))
        # Another maker cannot pile a second request on the same target.
        with self.assertRaises(ValidationFailed):
            services.submit(self.admin2, "MC1_CHANGE_ROLE", self.d1, {"role": "CHAIR"}, "mine")

    def test_mc_r6_audit_records_both_people_and_times(self):
        req = services.submit(self.cosec, "MC2_RESET_MFA", self.d1, {}, "Lost phone")
        services.approve(self.admin, req.pk, "Checked by phone")
        self.assertTrue(AuditLog.objects.filter(action="APPROVAL_SUBMITTED", actor=self.cosec).exists())
        log = AuditLog.objects.get(action="APPROVAL_APPROVED")
        self.assertEqual(log.actor, self.admin)
        m = log.metadata
        self.assertEqual((m["maker_email"], m["checker_email"], m["decision"]),
                         ("cosec@example.com", "admin@example.com", "APPROVED"))
        self.assertTrue(m["submitted_at"] and m["decided_at"])
        self.assertEqual(m["reason"], "Checked by phone")

    def test_mc_r7_routing_without_eligible_checker(self):
        # Only one system administrator: the SA-only check has nobody -> GCS, or the Group CEO if the GCS is the maker.
        self.admin2.delete()
        self.designate(self.ceo, Designation.GROUP_CEO)
        req = services.submit(self.admin, "MC1_CHANGE_ROLE", self.d1, {"role": "SUPER_ADMIN"}, "Second admin")
        self.assertEqual(list(services.checkers_for(req)), [self.ceo])  # no GCS designated yet
        req.status = S.WITHDRAWN
        req.save()
        self.designate(self.cosec, Designation.GROUP_COMPANY_SECRETARY)
        req = services.submit(self.admin, "MC1_CHANGE_ROLE", self.d1, {"role": "SUPER_ADMIN"}, "Second admin")
        self.assertTrue(services.is_fallback_routed(req))
        self.assertEqual(list(services.checkers_for(req)), [self.cosec])
        services.withdraw(self.admin, req.pk)
        # The GCS is the maker -> Group CEO; never the maker.
        self.designate(self.admin, Designation.GROUP_COMPANY_SECRETARY)
        UserDesignation.objects.filter(user=self.cosec).delete()
        req = services.submit(self.admin, "MC1_CHANGE_ROLE", self.d1, {"role": "SUPER_ADMIN"}, "Second admin")
        self.assertEqual(list(services.checkers_for(req)), [self.ceo])
        services.approve(self.ceo, req.pk)
        self.assertEqual(User.objects.get(pk=self.d1.pk).role, "SUPER_ADMIN")

    def test_stale_snapshot_is_refused(self):
        req = services.submit(self.cosec, "MC1_CHANGE_ROLE", self.d1, {"role": "CHAIR"}, "Elected")
        User.objects.filter(pk=self.d1.pk).update(role="OBSERVER")  # changed by another route meanwhile
        req, result = services.approve(self.admin, req.pk)
        self.assertEqual(req.status, S.SUPERSEDED)
        self.assertEqual(result, {})
        self.assertEqual(User.objects.get(pk=self.d1.pk).role, "OBSERVER")
        self.assertTrue(AuditLog.objects.filter(action="APPROVAL_STALE").exists())

    def test_failed_apply_changes_nothing(self):
        req = services.submit(self.cosec, "MC1_CREATE_USER", None,
                              {"email": "n@example.com", "first_name": "N", "last_name": "U", "role": "DIRECTOR"}, "New")
        self.make_user("n@example.com")  # someone else created it meanwhile
        req, result = services.approve(self.admin, req.pk)
        self.assertEqual(req.status, S.FAILED)
        self.assertNotIn("one_time_password", result)

    def test_withdraw_only_by_maker(self):
        req = services.submit(self.cosec, "MC2_RESET_MFA", self.d1, {}, "Lost phone")
        with self.assertRaises(PermissionDenied):
            services.withdraw(self.admin, req.pk)
        services.withdraw(self.cosec, req.pk)
        req.refresh_from_db()
        self.assertEqual(req.status, S.WITHDRAWN)


class WorkingDaysTest(Base):
    def test_calendar(self):
        self.assertIn(date(2026, 12, 12), kenyan_public_holidays(2026))  # Jamhuri Day
        self.assertIn(date(2026, 4, 3), kenyan_public_holidays(2026))  # Good Friday
        self.assertIn(date(2022, 12, 27), kenyan_public_holidays(2022))  # Christmas on Sunday -> Tuesday
        self.assertFalse(is_working_day(date(2026, 12, 13)))  # Sunday
        # Mon 7 Dec 2026 -> Mon 14 Dec: Tue, Wed, Thu, Fri(11), Mon(14) = 5 (Sat 12 is Jamhuri anyway)
        self.assertEqual(working_days_between(date(2026, 12, 7), date(2026, 12, 14)), 5)
        self.assertEqual(working_days_between(date(2026, 12, 21), date(2026, 12, 28)), 4)  # Fri 25th off

    def test_mc_r8_escalates_once_after_threshold(self):
        self.designate(self.cosec, Designation.GROUP_COMPANY_SECRETARY)
        self.designate(self.ceo, Designation.GROUP_CEO)
        settings = SystemSettings.load()
        settings.checker_escalation_working_days = 5
        settings.save()
        submitted = datetime(2026, 11, 2, 9, 0, tzinfo=NBO)  # Monday
        req = services.submit(self.admin, "MC2_RESET_MFA", self.d1, {}, "Lost phone")
        ApprovalRequest.objects.filter(pk=req.pk).update(submitted_at=submitted)
        by_cosec = services.submit(self.cosec, "MC2_RESET_MFA", self.ceo, {}, "Lost phone")
        ApprovalRequest.objects.filter(pk=by_cosec.pk).update(submitted_at=submitted)

        self.assertEqual(services.escalate_overdue(datetime(2026, 11, 9, 7, 30, tzinfo=NBO)), 0)  # 5 days: not more
        self.assertEqual(services.escalate_overdue(datetime(2026, 11, 10, 7, 30, tzinfo=NBO)), 2)
        req.refresh_from_db()
        by_cosec.refresh_from_db()
        self.assertEqual(req.escalated_to, self.cosec)
        self.assertEqual(by_cosec.escalated_to, self.ceo)  # the GCS made it -> Group CEO
        self.assertEqual(AuditLog.objects.filter(action="APPROVAL_ESCALATED").count(), 2)
        self.assertEqual(services.escalate_overdue(datetime(2026, 11, 11, 7, 30, tzinfo=NBO)), 0)  # once

    def test_inbox_source_items_join_inbox_and_escalation(self):
        self.designate(self.cosec, Designation.GROUP_COMPANY_SECRETARY)
        since = datetime(2026, 11, 2, 9, 0, tzinfo=NBO)

        def source(user):
            item = InboxItem(key="gift:1", kind="MC11", title="Gift from a supplier", link="/compliance/gifts/1",
                             waiting_since=since, maker=self.d1)
            return [item] if user is None or user.pk == self.cosec.pk else []

        with mock.patch.object(registry, "_SOURCES", [source]):
            self.assertEqual([i.key for i in services.inbox_for(self.cosec)], ["gift:1"])
            self.assertEqual(services.inbox_for(self.admin), [])
            self.assertEqual(services.escalate_overdue(datetime(2026, 11, 20, 8, 0, tzinfo=NBO)), 1)
            self.assertEqual(services.escalate_overdue(datetime(2026, 11, 21, 8, 0, tzinfo=NBO)), 0)
            self.assertEqual(InboxEscalation.objects.get(key="gift:1").escalated_to, self.cosec)
            self.assertTrue(services.inbox_for(self.cosec)[0].extra["escalated_at"])


class SourceAdapterTest(Base):
    def test_dict_sources_adapted_for_inbox_and_escalation(self):
        from apps.approvals.sources import adapt

        self.designate(self.ceo, Designation.GROUP_COMPANY_SECRETARY)
        since = datetime(2026, 11, 2, 9, 0, tzinfo=NBO)

        def pending_checks_for(user):
            if user.pk not in (self.cosec.pk, self.admin.pk):
                return []
            return [{"kind": "KRI_READING", "title": "Confirm KRI reading: X", "link": "/risk#register",
                     "waiting_since": since, "board_id": None, "entity_id": None}]

        source = adapt(pending_checks_for)
        mine = source(self.cosec)
        self.assertEqual(len(mine), 1)
        everyone = source(None)  # de-duplicated across checkers, same key as the inbox
        self.assertEqual([i.key for i in everyone], [mine[0].key])
        with mock.patch.object(registry, "_SOURCES", [source]):
            self.assertEqual(services.escalate_overdue(datetime(2026, 11, 20, 8, 0, tzinfo=NBO)), 1)
            self.assertTrue(services.inbox_for(self.cosec)[0].extra["escalated_at"])
        self.assertTrue(Notification.objects.filter(user=self.ceo, kind="APPROVAL").exists())


APPROVE = "mutation($id:ID!){ approveRequest(id:$id){ oneTimePassword message request{ status } } }"
REJECT = "mutation($id:ID!,$r:String!){ rejectRequest(id:$id, reason:$r){ status decisionReason } }"
DETAIL = """query($id:ID!){ approvalRequest(id:$id){ actionTitle status reason canApprove cannotApproveReason canWithdraw
  changes{ label old new } maker{ email } supportingDocuments{ id } } }"""


class GraphqlTest(Base):
    def setUp(self):
        super().setUp()
        self.cosec_tok = self.login("cosec@example.com")["accessToken"]
        self.admin_tok = self.login("admin@example.com")["accessToken"]

    def test_inbox_detail_and_decisions(self):
        r = self.gql('mutation($u:ID!){ changeUserRole(userId:$u, role:"CHAIR", reason:"Elected"){ id status } }',
                     {"u": str(self.d1.id)}, self.cosec_tok)
        rid = r["data"]["changeUserRole"]["id"]
        inbox = self.gql("{ approvalInbox { requestId title escalated ageWorkingDays } approvalInboxCount }",
                         token=self.admin_tok)["data"]
        self.assertEqual([i["requestId"] for i in inbox["approvalInbox"]], [rid])
        self.assertEqual(inbox["approvalInboxCount"], 1)
        self.assertEqual(self.gql("{ approvalInbox { key } }", token=self.cosec_tok)["data"]["approvalInbox"], [])

        mine = self.gql(DETAIL, {"id": rid}, self.cosec_tok)["data"]["approvalRequest"]
        self.assertFalse(mine["canApprove"])
        self.assertTrue(mine["canWithdraw"])
        self.assertEqual(mine["changes"], [{"label": "Role", "old": "Director", "new": "Board chair"}])
        theirs = self.gql(DETAIL, {"id": rid}, self.admin_tok)["data"]["approvalRequest"]
        self.assertTrue(theirs["canApprove"])
        # Someone not involved cannot even read it.
        d1_tok = self.login("d1@example.com")["accessToken"]
        self.assertIn("errors", self.gql(DETAIL, {"id": rid}, d1_tok))
        # Maker cannot approve through the API (MC-R1).
        self.assertIn("errors", self.gql(APPROVE, {"id": rid}, self.cosec_tok))
        r = self.gql(REJECT, {"id": rid, "r": "Not yet elected"}, self.admin_tok)
        self.assertEqual(r["data"]["rejectRequest"]["status"], "REJECTED")
        mine = self.gql("{ myApprovalRequests { status decisionReason } }", token=self.cosec_tok)["data"]
        self.assertEqual(mine["myApprovalRequests"][0]["decisionReason"], "Not yet elected")

    def test_users_show_pending_approvals_and_designations(self):
        self.gql('mutation($u:ID!){ grantDesignation(userId:$u, code:"CFO", reason:"Appointed CFO"){ id } }',
                 {"u": str(self.ceo.id)}, self.cosec_tok)
        users = self.gql("{ users { email designations pendingApprovals { actionTitle } } }", token=self.cosec_tok)
        row = next(u for u in users["data"]["users"] if u["email"] == "ceo@example.com")
        self.assertEqual(row["designations"], [])
        self.assertEqual(row["pendingApprovals"], [{"actionTitle": "Grant a checker designation"}])
        rid = ApprovalRequest.objects.get(action="MC1_GRANT_DESIGNATION").pk
        # Designations are checked by a second system administrator, not the company secretary.
        self.assertIn("errors", self.gql(APPROVE, {"id": str(rid)}, self.cosec_tok))
        self.gql(APPROVE, {"id": str(rid)}, self.admin_tok)
        self.assertTrue(has_designation(self.ceo, Designation.CFO))
        # Ending it is also held for approval.
        r = self.gql('mutation($u:ID!){ endDesignation(userId:$u, code:"CFO", reason:"Left"){ id } }',
                     {"u": str(self.ceo.id)}, self.cosec_tok)
        self.gql(APPROVE, {"id": r["data"]["endDesignation"]["id"]}, self.admin2 and self.login("admin2@example.com")["accessToken"])
        self.assertFalse(has_designation(self.ceo, Designation.CFO))

    def test_gcs_designation_may_be_checked_by_group_ceo(self):
        self.designate(self.ceo, Designation.GROUP_CEO)
        req = services.submit(self.admin, "MC1_GRANT_DESIGNATION", self.cosec,
                              {"code": "GROUP_COMPANY_SECRETARY"}, "Appointed")
        self.assertIn(self.ceo, services.checkers_for(req))
        self.assertNotIn(self.cosec, services.checkers_for(req))  # never for themselves
        services.approve(self.ceo, req.pk)
        self.assertTrue(has_designation(self.cosec, Designation.GROUP_COMPANY_SECRETARY))

    def test_super_admin_account_checked_by_super_admin_only(self):
        req = services.submit(self.admin, "MC2_RESET_PASSWORD", self.admin2, {}, "Locked out")
        self.assertEqual(set(services.checkers_for(req)), set())  # admin2 is the target, admin the maker
        # MC-R7: falls to the GCS designation
        self.designate(self.cosec, Designation.GROUP_COMPANY_SECRETARY)
        self.assertEqual(list(services.checkers_for(req)), [self.cosec])
        req2 = services.submit(self.cosec, "MC2_RESET_PASSWORD", self.d1, {}, "Forgot")
        self.assertEqual(set(services.checkers_for(req2)), {self.admin, self.admin2})

    def test_reset_mfa_end_to_end(self):
        User.objects.filter(pk=self.d1.pk).update(mfa_enabled=True, mfa_secret="JBSWY3DPEHPK3PXP")
        r = self.gql('mutation($u:ID!){ resetUserMfa(userId:$u, reason:"Lost phone"){ id } }',
                     {"u": str(self.d1.id)}, self.cosec_tok)
        self.assertTrue(User.objects.get(pk=self.d1.pk).mfa_enabled)
        a = self.gql(APPROVE, {"id": r["data"]["resetUserMfa"]["id"]}, self.admin_tok)
        self.assertIsNone(a["data"]["approveRequest"]["oneTimePassword"])
        self.assertFalse(User.objects.get(pk=self.d1.pk).mfa_enabled)
        self.assertTrue(AuditLog.objects.filter(action="MFA_RESET", actor=self.admin).exists())

    def test_unlock_refused_when_not_locked(self):
        r = self.gql('mutation($u:ID!){ unlockUser(userId:$u, reason:"x"){ id } }', {"u": str(self.d1.id)}, self.cosec_tok)
        self.assertIn("not locked", r["errors"][0]["message"])

    def test_one_time_password_never_stored(self):
        r = self.gql('mutation($u:ID!){ resetUserPassword(userId:$u, reason:"Forgot"){ id } }',
                     {"u": str(self.d1.id)}, self.cosec_tok)
        rid = r["data"]["resetUserPassword"]["id"]
        otp = self.gql(APPROVE, {"id": rid}, self.admin_tok)["data"]["approveRequest"]["oneTimePassword"]
        self.assertTrue(otp)
        req = ApprovalRequest.objects.get(pk=rid)
        self.assertNotIn(otp, str(req.payload) + req.decision_reason)
        self.assertFalse(AuditLog.objects.filter(metadata__icontains=otp).exists())
        self.assertFalse(Notification.objects.filter(body__contains=otp).exists())
