"""MC4 conflicts, MC10 filing evidence, MC11 gifts: checkers, MC-R1/MC-R7 and the shared inbox (doc 02, W4, W7, W8)."""
import datetime
from decimal import Decimal

from django.utils import timezone

from apps.accounts.designations import Designation
from apps.accounts.models import UserDesignation
from apps.approvals import services as approvals
from apps.approvals.models import InboxEscalation
from apps.audit.models import AuditLog
from apps.compliance import services
from apps.compliance.models import ConflictDeclaration, GiftRegisterEntry
from apps.entities.models import BoardMembership

from .test_compliance_rules import CONFIRM, DECIDE_GIFT, REVIEW, SUBMIT, ComplianceTestBase


class MCBase(ComplianceTestBase):
    def setUp(self):
        super().setUp()
        self.gcs = self.mk("gcs@example.com", "COMPANY_SECRETARY")
        self.ceo = self.mk("ceo@example.com", "EXECUTIVE")
        self.hrc = self.mk("hrc@example.com", "EXECUTIVE")
        self.designate(self.gcs, Designation.GROUP_COMPANY_SECRETARY)
        self.designate(self.ceo, Designation.GROUP_CEO)
        self.designate(self.hrc, Designation.HEAD_RISK_COMPLIANCE)

    def mk(self, email, role):
        from apps.accounts.models import User

        from .test_compliance_rules import PW
        return User.objects.create_user(email, PW, first_name=email.split("@")[0], last_name="X", role=role)

    def designate(self, user, code):
        return UserDesignation.objects.create(user=user, code=code)

    def kinds(self, user):
        return sorted(i.kind for i in approvals.inbox_for(user))


class ConflictMC4Test(MCBase):
    def declare(self, user, board=None):
        return ConflictDeclaration.objects.create(user=user, board=board, kind="AD_HOC", description="Interest",
                                                  period_year=2026)

    def test_board_declaration_chair_or_secretary_never_declarer(self):
        c = self.declare(self.director, self.board)
        self.assertTrue(services.can_decide_conflict(self.chair, c))
        self.assertTrue(services.can_decide_conflict(self.cosec, c))
        for u in (self.director, self.vice, self.gcs, self.cosec2, self.ceo):
            self.assertFalse(services.can_decide_conflict(u, c), u.email)

    def test_secretary_declares_chair_decides(self):
        c = self.declare(self.cosec, self.board)
        self.assertFalse(services.can_decide_conflict(self.cosec, c))
        self.assertTrue(services.can_decide_conflict(self.chair, c))

    def test_chair_declares_vice_chair_or_gcs(self):
        c = self.declare(self.chair, self.board)
        self.assertTrue(services.can_decide_conflict(self.vice, c))
        self.assertTrue(services.can_decide_conflict(self.gcs, c))
        self.assertFalse(services.can_decide_conflict(self.cosec, c))
        self.assertFalse(services.can_decide_conflict(self.chair, c))
        # The GCS sees it to decide it, without a seat on the board.
        r = self.gql(self.gcs, "{ conflictDeclarations(mineOnly:false){ id canDecide } }")
        self.assertIn({"id": str(c.id), "canDecide": True}, r["data"]["conflictDeclarations"])
        self.assertNotIn("errors", self.gql(self.gcs, REVIEW, {"id": str(c.id), "s": "NOTED"}))

    def test_chair_who_is_also_gcs_cannot_decide_own(self):
        self.designate(self.chair, Designation.GROUP_COMPANY_SECRETARY)
        c = self.declare(self.chair, self.board)
        self.assertFalse(services.can_decide_conflict(self.chair, c))
        self.assertIn("errors", self.gql(self.chair, REVIEW, {"id": str(c.id), "s": "NOTED"}))

    def test_no_eligible_checker_falls_back_to_gcs_then_ceo(self):
        # Chair declares; no vice chair and the GCS designation lapses -> nobody; the Group CEO decides.
        BoardMembership.objects.filter(user=self.vice).delete()
        UserDesignation.objects.filter(user=self.gcs).update(ended_at=timezone.now())
        c = self.declare(self.chair, self.board)
        self.assertTrue(services.can_decide_conflict(self.ceo, c))
        self.assertFalse(services.can_decide_conflict(self.cosec, c))

    def test_no_board_goes_to_gcs_or_ceo_when_gcs_declared(self):
        c = self.declare(self.director)
        self.assertTrue(services.can_decide_conflict(self.gcs, c))
        for u in (self.cosec, self.chair, self.ceo):
            self.assertFalse(services.can_decide_conflict(u, c), u.email)
        own = self.declare(self.gcs)
        self.assertFalse(services.can_decide_conflict(self.gcs, own))
        self.assertTrue(services.can_decide_conflict(self.ceo, own))
        self.assertNotIn("errors", self.gql(self.ceo, REVIEW, {"id": str(own.id), "s": "NOTED"}))

    def test_inbox_items_and_escalation(self):
        c = self.declare(self.director, self.board)
        self.assertEqual(self.kinds(self.chair), ["CONFLICT_DECISION"])
        self.assertEqual(self.kinds(self.director), [])
        item = [i for i in services.pending_checks_for(self.cosec) if i["kind"] == "CONFLICT_DECISION"][0]
        self.assertEqual((item["id"], item["maker_id"], item["board_id"]), (c.pk, self.director.id, self.board.id))
        ConflictDeclaration.objects.filter(pk=c.pk).update(created_at=timezone.now() - datetime.timedelta(days=14))
        self.assertGreaterEqual(approvals.escalate_overdue(), 1)
        self.assertTrue(InboxEscalation.objects.filter(key=f"CONFLICT_DECISION:{c.pk}").exists())
        # Decided declarations leave the inbox.
        self.gql(self.chair, REVIEW, {"id": str(c.id), "s": "RECUSED"})
        self.assertEqual(self.kinds(self.chair), [])
        self.assertTrue(AuditLog.objects.filter(action="CONFLICT_RECUSED", metadata__declarer=str(self.director.id)).exists())

    def test_gcs_declaration_escalates_to_group_ceo(self):
        c = self.declare(self.gcs)
        ConflictDeclaration.objects.filter(pk=c.pk).update(created_at=timezone.now() - datetime.timedelta(days=14))
        approvals.escalate_overdue()
        self.assertEqual(InboxEscalation.objects.get(key=f"CONFLICT_DECISION:{c.pk}").escalated_to, self.ceo)


class FilingMC10Test(MCBase):
    def submitted(self, owner, by=None):
        ob = self.obligation(owner=owner)
        r = self.gql(by or owner, SUBMIT, {"id": str(ob.id), "n": "ACK-1"})
        self.assertNotIn("errors", r, r)
        ob.refresh_from_db()
        return ob

    def test_company_secretary_or_head_of_risk_and_compliance(self):
        ob = self.submitted(self.exec)
        self.assertIsNotNone(ob.submitted_at)
        for u in (self.cosec, self.cosec2, self.hrc, self.gcs):
            self.assertTrue(services.can_confirm_evidence(u, ob), u.email)
        for u in (self.exec, self.admin, self.chair, self.ceo):
            self.assertFalse(services.can_confirm_evidence(u, ob), u.email)
        r = self.gql(self.hrc, CONFIRM, {"id": str(ob.id)})
        self.assertNotIn("errors", r, r)
        self.assertEqual(r["data"]["confirmObligationEvidence"]["evidenceConfirmedBy"]["id"], str(self.hrc.id))

    def test_dual_role_submitter_never_confirms(self):
        # Head of Risk & Compliance who also owns and submitted the filing.
        ob = self.submitted(self.hrc)
        self.assertFalse(services.can_confirm_evidence(self.hrc, ob))
        self.assertIn("errors", self.gql(self.hrc, CONFIRM, {"id": str(ob.id)}))
        # A company secretary submitting on the owner's behalf: neither of them confirms.
        ob2 = self.submitted(self.hrc, by=self.cosec)
        self.assertFalse(services.can_confirm_evidence(self.cosec, ob2))
        self.assertFalse(services.can_confirm_evidence(self.hrc, ob2))
        self.assertTrue(services.can_confirm_evidence(self.cosec2, ob2))

    def test_inbox_items(self):
        ob = self.submitted(self.exec)
        self.assertEqual(self.kinds(self.hrc), ["FILING_EVIDENCE"])
        self.assertEqual(self.kinds(self.exec), [])
        item = [i for i in services.pending_checks_for(self.cosec) if i["kind"] == "FILING_EVIDENCE"][0]
        self.assertEqual((item["id"], item["maker_id"], item["waiting_since"]), (ob.pk, self.exec.id, ob.submitted_at))
        self.gql(self.cosec, CONFIRM, {"id": str(ob.id)})
        self.assertEqual(self.kinds(self.hrc), [])

    def test_filings_to_confirm_query(self):
        ob = self.submitted(self.exec)
        r = self.gql(self.hrc, "{ filingsToConfirm{ id canConfirm } }")
        self.assertEqual(r["data"]["filingsToConfirm"], [{"id": str(ob.id), "canConfirm": True}])
        self.assertEqual(self.gql(self.exec, "{ filingsToConfirm{ id } }")["data"]["filingsToConfirm"], [])


class GiftMC11Test(MCBase):
    def gift(self, user):
        return GiftRegisterEntry.objects.create(user=user, counterparty="Bank", description="Hamper",
                                                value=Decimal("5000"), date=datetime.date(2026, 11, 1))

    def test_company_secretary_role_or_gcs_never_recipient(self):
        g = self.gift(self.director)
        for u in (self.cosec, self.cosec2, self.gcs):
            self.assertTrue(services.can_decide_gift(u, g), u.email)
        for u in (self.director, self.chair, self.admin, self.ceo, self.hrc):
            self.assertFalse(services.can_decide_gift(u, g), u.email)

    def test_gcs_designee_without_company_secretary_role_decides(self):
        self.designate(self.exec, Designation.GROUP_COMPANY_SECRETARY)
        g = self.gift(self.director)
        r = self.gql(self.exec, DECIDE_GIFT, {"id": str(g.id), "a": True})
        self.assertNotIn("errors", r, r)
        self.assertEqual(r["data"]["decideGift"]["approvedBy"]["id"], str(self.exec.id))

    def test_dual_role_recipient_cannot_decide_own(self):
        g = self.gift(self.gcs)  # company secretary role and GCS designation
        self.assertFalse(services.can_decide_gift(self.gcs, g))
        self.assertIn("errors", self.gql(self.gcs, DECIDE_GIFT, {"id": str(g.id), "a": True}))

    def test_only_company_secretary_left_is_recipient_falls_back_to_ceo(self):
        from apps.accounts.models import User

        User.objects.filter(role="COMPANY_SECRETARY").exclude(pk=self.gcs.pk).update(role="DIRECTOR")
        g = self.gift(self.gcs)
        self.assertTrue(services.can_decide_gift(self.ceo, g))
        self.assertNotIn("errors", self.gql(self.ceo, DECIDE_GIFT, {"id": str(g.id), "a": False}))

    def test_inbox_items_and_query(self):
        g = self.gift(self.director)
        self.assertEqual(self.kinds(self.cosec2), ["GIFT_DECISION"])
        self.assertEqual(self.kinds(self.director), [])
        item = [i for i in services.pending_checks_for(self.cosec) if i["kind"] == "GIFT_DECISION"][0]
        self.assertEqual((item["id"], item["maker_id"]), (g.pk, self.director.id))
        r = self.gql(self.gcs, "{ giftsToDecide{ id canDecide } }")
        self.assertEqual(r["data"]["giftsToDecide"], [{"id": str(g.id), "canDecide": True}])
        self.assertEqual(self.gql(self.director, "{ giftsToDecide{ id } }")["data"]["giftsToDecide"], [])
