"""MC6 disposal and MC7 legal hold removal (doc 02 M04-R9, M04-R11, MC-R1/R2/R7)."""
import datetime

from django.utils import timezone

from apps.accounts.designations import Designation
from apps.accounts.models import User, UserDesignation
from apps.approvals import services as approvals
from apps.approvals.models import ApprovalRequest
from apps.audit.models import AuditLog
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.documents.models import Document
from apps.entities.models import BoardMembership

from .test_documents_rules import PW, DocumentTestBase

S = ApprovalRequest.Status
DUE = "{ documentsDueForDisposal{ id canSubmitDisposal disposalApproval{ id rule } } }"
SUBMIT = "mutation($id:ID!,$r:String!){ submitDocumentDisposal(id:$id, reason:$r){ id disposalApproval{ id } } }"
HOLD = "mutation($id:ID!,$on:Boolean!){ setLegalHold(id:$id, on:$on){ legalHold } }"
REMOVE = "mutation($id:ID!,$r:String!){ requestLegalHoldRemoval(id:$id, reason:$r){ legalHold legalHoldRemovalApproval{ id rule } } }"


class RecordsMakerCheckerBase(DocumentTestBase):
    def setUp(self):
        super().setUp()
        self.chair = User.objects.create_user("chair@example.com", PW, first_name="C", last_name="X", role="CHAIR")
        BoardMembership.objects.create(board=self.board, user=self.chair, position="CHAIR", start_date=datetime.date(2020, 1, 1))
        self.legal = User.objects.create_user("legal@example.com", PW, first_name="L", last_name="X", role="EXECUTIVE")
        self.gcs = User.objects.create_user("gcs@example.com", PW, first_name="G", last_name="X", role="COMPANY_SECRETARY")
        self.ceo = User.objects.create_user("ceo@example.com", PW, first_name="E", last_name="X", role="EXECUTIVE")
        self.designate(self.legal, Designation.GROUP_LEGAL)
        self.designate(self.gcs, Designation.GROUP_COMPANY_SECRETARY)
        self.designate(self.ceo, Designation.GROUP_CEO)
        past = timezone.localdate() - datetime.timedelta(days=1)
        self.old = Document.objects.create(board=self.board, title="Old pack", retention_until=past)
        self.keep = Document.objects.create(board=self.board, title="Current",
                                            retention_until=timezone.localdate() + datetime.timedelta(days=30))
        self.held = Document.objects.create(board=self.board, title="Held", legal_hold=True, retention_until=past)

    def designate(self, user, code):
        return UserDesignation.objects.create(user=user, code=code)


class DisposalTest(RecordsMakerCheckerBase):
    def test_secretary_submits_and_nothing_changes_until_group_legal_approves(self):
        r = self.gql(self.sec, DUE)
        self.assertEqual(r["data"]["documentsDueForDisposal"], [{"id": str(self.old.id), "canSubmitDisposal": True,
                                                                 "disposalApproval": None}])
        self.assertEqual(self.gql(self.director, DUE)["data"]["documentsDueForDisposal"], [])
        r = self.gql(self.sec, SUBMIT, {"id": str(self.old.id), "r": "Seven-year retention passed; no open matters."})
        self.assertNotIn("errors", r, r)
        req = ApprovalRequest.objects.get(action="MC6_DISPOSE_RECORD")
        self.assertEqual(r["data"]["submitDocumentDisposal"]["disposalApproval"]["id"], str(req.pk))
        self.old.refresh_from_db()
        self.assertIsNone(self.old.disposal_approved_at)  # MC-R2
        self.assertIsNone(self.old.deleted_at)
        # Still listed, now awaiting Group Legal.
        row = self.gql(self.sec, DUE)["data"]["documentsDueForDisposal"][0]
        self.assertEqual(row["disposalApproval"]["rule"], "MC6")
        # Only Group Legal checks: not the board chair, not another company secretary.
        self.assertEqual(list(approvals.checkers_for(req)), [self.legal])
        for u in (self.sec, self.chair, self.gcs):
            with self.assertRaises(PermissionDenied):
                approvals.approve(u, req.pk)
        req, _ = approvals.approve(self.legal, req.pk, "Retention confirmed")
        self.assertEqual(req.status, S.APPROVED)
        self.old.refresh_from_db()
        self.assertEqual(self.old.disposal_approved_by, self.legal)
        self.assertIsNotNone(self.old.disposal_approved_at)
        self.assertIsNotNone(self.old.deleted_at)  # archived, not destroyed
        self.assertTrue(Document.objects.filter(pk=self.old.pk).exists())
        log = AuditLog.objects.get(action="DOCUMENT_DISPOSAL_APPROVED")
        self.assertEqual(log.metadata["maker"], str(self.sec.id))

    def test_only_the_company_secretary_submits(self):
        self.assertIn("errors", self.gql(self.chair, SUBMIT, {"id": str(self.old.id), "r": "Past retention"}))
        self.assertIn("errors", self.gql(self.director, SUBMIT, {"id": str(self.old.id), "r": "Past retention"}))
        self.assertIn("errors", self.gql(self.cosec_unseated, SUBMIT, {"id": str(self.old.id), "r": "Past retention"}))
        self.assertIn("errors", self.gql(self.sec, SUBMIT, {"id": str(self.old.id), "r": " "}))  # reason required
        self.assertFalse(ApprovalRequest.objects.exists())

    def test_refused_for_held_or_current_records(self):
        self.assertIn("errors", self.gql(self.sec, SUBMIT, {"id": str(self.keep.id), "r": "Tidy up"}))
        self.assertIn("errors", self.gql(self.sec, SUBMIT, {"id": str(self.held.id), "r": "Tidy up"}))
        self.assertFalse(ApprovalRequest.objects.exists())

    def test_direct_approval_mutation_is_gone(self):
        r = self.gql(self.sec, "mutation($id:ID!){ approveDocumentDisposal(id:$id) }", {"id": str(self.old.id)})
        self.assertIn("errors", r)

    def test_legal_hold_placed_meanwhile_blocks_approval(self):
        req = approvals.submit(self.sec, "MC6_DISPOSE_RECORD", self.old, {}, "Past retention")
        self.assertNotIn("errors", self.gql(self.sec, HOLD, {"id": str(self.old.id), "on": True}))  # immediate
        req, _ = approvals.approve(self.legal, req.pk)
        self.assertEqual(req.status, S.FAILED)
        self.assertIn("legal hold", req.decision_reason)
        self.old.refresh_from_db()
        self.assertIsNone(self.old.disposal_approved_at)
        self.assertIsNone(self.old.deleted_at)

    def test_retention_extended_meanwhile_is_stale(self):
        req = approvals.submit(self.sec, "MC6_DISPOSE_RECORD", self.old, {}, "Past retention")
        Document.objects.filter(pk=self.old.pk).update(retention_until=timezone.localdate() + datetime.timedelta(days=365))
        req, _ = approvals.approve(self.legal, req.pk)
        self.assertEqual(req.status, S.SUPERSEDED)
        self.assertIsNone(Document.objects.get(pk=self.old.pk).disposal_approved_at)

    def test_maker_holding_group_legal_cannot_approve_own(self):
        self.designate(self.sec, Designation.GROUP_LEGAL)
        req = approvals.submit(self.sec, "MC6_DISPOSE_RECORD", self.old, {}, "Past retention")
        with self.assertRaises(PermissionDenied):
            approvals.approve(self.sec, req.pk)
        self.assertEqual(list(approvals.checkers_for(req)), [self.legal])

    def test_no_group_legal_routes_to_gcs_then_group_ceo(self):
        UserDesignation.objects.filter(code=Designation.GROUP_LEGAL).update(ended_at=timezone.now())
        req = approvals.submit(self.sec, "MC6_DISPOSE_RECORD", self.old, {}, "Past retention")
        self.assertEqual(list(approvals.checkers_for(req)), [self.gcs])
        # The GCS as maker: the Group CEO checks (MC-R7).
        BoardMembership.objects.create(board=self.board, user=self.gcs, position="SECRETARY", start_date=datetime.date(2020, 1, 1))
        approvals.withdraw(self.sec, req.pk)
        req = approvals.submit(self.gcs, "MC6_DISPOSE_RECORD", self.old, {}, "Past retention")
        self.assertEqual(list(approvals.checkers_for(req)), [self.ceo])

    def test_request_shows_in_group_legal_inbox(self):
        approvals.submit(self.sec, "MC6_DISPOSE_RECORD", self.old, {}, "Past retention")
        self.assertEqual([i.kind for i in approvals.inbox_for(self.legal)], ["MC6"])
        self.assertEqual(approvals.inbox_for(self.sec), [])


class LegalHoldRemovalTest(RecordsMakerCheckerBase):
    def test_placing_is_immediate_removal_needs_group_legal(self):
        self.assertNotIn("errors", self.gql(self.sec, HOLD, {"id": str(self.old.id), "on": True}))
        self.assertTrue(Document.objects.get(pk=self.old.pk).legal_hold)
        self.assertIn("errors", self.gql(self.sec, HOLD, {"id": str(self.old.id), "on": False}))  # no direct removal
        r = self.gql(self.sec, REMOVE, {"id": str(self.old.id), "r": "Dispute settled on 1 December."})
        self.assertNotIn("errors", r, r)
        self.assertTrue(r["data"]["requestLegalHoldRemoval"]["legalHold"])  # MC-R2
        self.assertEqual(r["data"]["requestLegalHoldRemoval"]["legalHoldRemovalApproval"]["rule"], "MC7")
        req = ApprovalRequest.objects.get(action="MC7_REMOVE_LEGAL_HOLD")
        for u in (self.sec, self.chair, self.gcs):
            with self.assertRaises(PermissionDenied):
                approvals.approve(u, req.pk)
        req, _ = approvals.approve(self.legal, req.pk)
        self.assertEqual(req.status, S.APPROVED)
        self.assertFalse(Document.objects.get(pk=self.old.pk).legal_hold)
        self.assertTrue(AuditLog.objects.filter(action="LEGAL_HOLD_OFF", actor=self.legal).exists())

    def test_who_may_submit(self):
        self.assertIn("errors", self.gql(self.director, REMOVE, {"id": str(self.held.id), "r": "Settled"}))
        self.assertIn("errors", self.gql(self.cosec_unseated, REMOVE, {"id": str(self.held.id), "r": "Settled"}))
        self.assertIn("errors", self.gql(self.sec, REMOVE, {"id": str(self.keep.id), "r": "Not held"}))
        self.assertNotIn("errors", self.gql(self.chair, REMOVE, {"id": str(self.held.id), "r": "Settled"}))
        # One awaiting request per record; another manager cannot stack a second one.
        self.assertIn("errors", self.gql(self.sec, REMOVE, {"id": str(self.held.id), "r": "Settled"}))

    def test_dual_role_maker_cannot_approve_own(self):
        self.designate(self.chair, Designation.GROUP_LEGAL)
        req = approvals.submit(self.chair, "MC7_REMOVE_LEGAL_HOLD", self.held, {}, "Settled")
        with self.assertRaises(PermissionDenied):
            approvals.approve(self.chair, req.pk)
        approvals.approve(self.legal, req.pk)
        self.assertFalse(Document.objects.get(pk=self.held.pk).legal_hold)

    def test_apply_revalidates(self):
        req = approvals.submit(self.sec, "MC7_REMOVE_LEGAL_HOLD", self.held, {}, "Settled")
        Document.objects.filter(pk=self.held.pk).update(legal_hold=False)
        req, _ = approvals.approve(self.legal, req.pk)
        self.assertNotEqual(req.status, S.APPROVED)
        with self.assertRaises(ValidationFailed):
            from apps.documents.services import assert_hold_removable

            assert_hold_removable(Document.objects.get(pk=self.held.pk))

    def test_disposal_refused_while_held(self):
        with self.assertRaises(ValidationFailed):
            approvals.submit(self.sec, "MC6_DISPOSE_RECORD", self.held, {}, "Past retention")
