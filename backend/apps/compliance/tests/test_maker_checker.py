"""MC12 (training verification) and MC14 (policy approval) - document 02 M08-R7, W8."""
import datetime

from apps.accounts.designations import Designation
from apps.accounts.models import UserDesignation
from apps.audit.models import AuditLog
from apps.compliance.models import Policy, TrainingRecord
from apps.compliance.services import pending_checks_for
from apps.resolutions.models import Resolution

from .test_compliance_rules import ComplianceTestBase

RECORD = """mutation{ recordTraining(data:{title:"IFRS 17", hours:"4", completedOn:"2026-10-01"}){
  id verified verificationStatus } }"""
UPDATE = """mutation($id:ID!,$h:Decimal!){ updateTraining(id:$id, data:{title:"IFRS 17", hours:$h, completedOn:"2026-10-01"}){
  id verified verificationStatus } }"""
VERIFY = "mutation($id:ID!){ verifyTraining(id:$id){ id verified verifiedBy{ id } verifiedAt } }"
REJECT = "mutation($id:ID!,$r:String!){ rejectTraining(id:$id, reason:$r){ id verificationStatus rejectionReason } }"
TO_VERIFY = "query{ trainingToVerify{ id canVerify } }"
PROPOSE = """mutation($id:ID!,$r:String!){ proposePolicyApproval(id:$id, resolutionReference:$r){
  id boardApprovalStatus approvingResolutionReference } }"""
APPROVE = "mutation($id:ID!){ approvePolicy(id:$id){ id status approvedOn boardApprovedBy{ id } } }"
REJECT_POLICY = "mutation($id:ID!,$r:String!){ rejectPolicyApproval(id:$id, reason:$r){ id status boardApprovalStatus } }"


class TrainingVerificationTest(ComplianceTestBase):
    def record(self, user):
        r = self.gql(user, RECORD)
        self.assertNotIn("errors", r, r)
        return r["data"]["recordTraining"]["id"]

    def test_recorded_unverified_and_company_secretary_verifies(self):
        tid = self.record(self.director)
        self.assertFalse(TrainingRecord.objects.get(pk=tid).verified)
        for u in (self.director, self.chair, self.exec, self.admin):
            self.assertIn("errors", self.gql(u, VERIFY, {"id": tid}), u.email)
        r = self.gql(self.cosec, VERIFY, {"id": tid})["data"]["verifyTraining"]
        self.assertTrue(r["verified"])
        self.assertEqual(r["verifiedBy"]["id"], str(self.cosec.id))
        log = AuditLog.objects.get(action="TRAINING_VERIFIED")
        self.assertEqual(log.metadata["director"], str(self.director.id))
        self.assertTrue(log.metadata["submitted_at"] and log.metadata["checked_at"])

    def test_company_secretary_cannot_verify_own_even_with_designation(self):
        """MC-R1: a company secretary who also holds the Group Company Secretary designation."""
        UserDesignation.objects.create(user=self.cosec, code=Designation.GROUP_COMPANY_SECRETARY)
        tid = self.record(self.cosec)
        self.assertIn("errors", self.gql(self.cosec, VERIFY, {"id": tid}))
        self.assertIn("errors", self.gql(self.cosec, REJECT, {"id": tid, "r": "x"}))
        self.assertEqual(self.gql(self.cosec, TO_VERIFY)["data"]["trainingToVerify"], [])
        self.assertEqual(len(self.gql(self.cosec2, TO_VERIFY)["data"]["trainingToVerify"]), 1)
        self.assertNotIn("errors", self.gql(self.cosec2, VERIFY, {"id": tid}))

    def test_group_company_secretary_designation_verifies(self):
        gcs = self.vice
        UserDesignation.objects.create(user=gcs, code=Designation.GROUP_COMPANY_SECRETARY)
        tid = self.record(self.director)
        self.assertNotIn("errors", self.gql(gcs, VERIFY, {"id": tid}))

    def test_edit_after_verification_or_while_pending_restarts(self):
        tid = self.record(self.director)
        before = TrainingRecord.objects.get(pk=tid).submitted_at
        r = self.gql(self.director, UPDATE, {"id": tid, "h": "5"})["data"]["updateTraining"]
        self.assertEqual(r["verificationStatus"], "PENDING")
        self.assertGreater(TrainingRecord.objects.get(pk=tid).submitted_at, before)
        self.gql(self.cosec, VERIFY, {"id": tid})
        r = self.gql(self.director, UPDATE, {"id": tid, "h": "6"})["data"]["updateTraining"]
        self.assertFalse(r["verified"])
        t = TrainingRecord.objects.get(pk=tid)
        self.assertIsNone(t.verified_by)
        self.assertIn("errors", self.gql(self.cosec, UPDATE, {"id": tid, "h": "7"}))  # only the director edits

    def test_reject_needs_reason_and_returns_to_director(self):
        tid = self.record(self.director)
        self.assertIn("errors", self.gql(self.cosec, REJECT, {"id": tid, "r": " "}))
        r = self.gql(self.cosec, REJECT, {"id": tid, "r": "Attach the certificate"})["data"]["rejectTraining"]
        self.assertEqual(r["verificationStatus"], "REJECTED")
        self.assertIn("errors", self.gql(self.cosec2, VERIFY, {"id": tid}))
        self.gql(self.director, UPDATE, {"id": tid, "h": "4"})  # resubmitted unchanged
        self.assertNotIn("errors", self.gql(self.cosec2, VERIFY, {"id": tid}))
        self.assertEqual(AuditLog.objects.get(action="TRAINING_REJECTED").metadata["reason"], "Attach the certificate")

    def test_group_ceo_is_the_fallback_when_no_other_company_secretary(self):
        """MC-R7: the only company secretary trained; the Group CEO verifies."""
        self.cosec2.delete()
        ceo = self.exec
        UserDesignation.objects.create(user=ceo, code=Designation.GROUP_CEO)
        tid = self.record(self.cosec)
        self.assertNotIn("errors", self.gql(ceo, VERIFY, {"id": tid}))


class PolicyApprovalTest(ComplianceTestBase):
    def setUp(self):
        super().setUp()
        self.policy = Policy.objects.create(entity=self.entity, title="ICT policy", owner=self.exec,
                                            approving_board=self.board, version="2.0")

    def res(self, ref, status="PASSED", board=None):
        return Resolution.objects.create(board=board or self.board, reference=ref, title="Approve ICT policy",
                                         body="THAT", status=status, category="POLICY")

    def test_only_with_passed_resolution_of_the_approving_board(self):
        self.res("RES/D", status="OPEN")
        self.res("RES/X", board=self.other_board)
        self.assertIn("errors", self.gql(self.exec, PROPOSE, {"id": str(self.policy.id), "r": "RES/D"}))
        self.assertIn("errors", self.gql(self.exec, PROPOSE, {"id": str(self.policy.id), "r": "RES/X"}))
        self.assertIn("errors", self.gql(self.exec, APPROVE, {"id": str(self.policy.id)}))  # nothing proposed
        self.res("RES/P")
        r = self.gql(self.exec, PROPOSE, {"id": str(self.policy.id), "r": "RES/P"})["data"]["proposePolicyApproval"]
        self.assertEqual((r["boardApprovalStatus"], r["approvingResolutionReference"]), ("AWAITING_APPROVAL", "RES/P"))
        self.assertIn("errors", self.gql(self.director, PROPOSE, {"id": str(self.policy.id), "r": "RES/P"}))

    def test_company_secretary_sets_never_the_owner(self):
        self.res("RES/P")
        self.gql(self.exec, PROPOSE, {"id": str(self.policy.id), "r": "RES/P"})
        for u in (self.exec, self.chair, self.cosec2):  # cosec2 does not hold this board's secretary seat
            self.assertIn("errors", self.gql(u, APPROVE, {"id": str(self.policy.id)}), u.email)
        r = self.gql(self.cosec, APPROVE, {"id": str(self.policy.id)})["data"]["approvePolicy"]
        self.assertEqual(r["status"], "APPROVED")
        self.assertEqual(r["approvedOn"], str(datetime.date.today()))
        self.assertTrue(AuditLog.objects.filter(action="POLICY_BOARD_APPROVED", actor=self.cosec).exists())

    def test_owner_who_is_company_secretary_cannot_set(self):
        self.policy.owner = self.cosec
        self.policy.save()
        self.res("RES/P")
        self.assertNotIn("errors", self.gql(self.cosec, PROPOSE, {"id": str(self.policy.id), "r": "RES/P"}))
        self.assertIn("errors", self.gql(self.cosec, APPROVE, {"id": str(self.policy.id)}))
        UserDesignation.objects.create(user=self.cosec2, code=Designation.GROUP_COMPANY_SECRETARY)
        self.assertNotIn("errors", self.gql(self.cosec2, APPROVE, {"id": str(self.policy.id)}))

    def test_reject_returns_to_owner(self):
        self.res("RES/P")
        self.gql(self.exec, PROPOSE, {"id": str(self.policy.id), "r": "RES/P"})
        r = self.gql(self.cosec, REJECT_POLICY, {"id": str(self.policy.id), "r": "Wrong version"})["data"]
        self.assertEqual(r["rejectPolicyApproval"]["boardApprovalStatus"], "RETURNED")
        self.assertEqual(r["rejectPolicyApproval"]["status"], "DRAFT")
        self.assertNotIn("errors", self.gql(self.exec, PROPOSE, {"id": str(self.policy.id), "r": "RES/P"}))


class CompliancePendingChecksTest(ComplianceTestBase):
    def test_pending_checks_for(self):
        TrainingRecord.objects.create(user=self.director, title="AML", hours=2, completed_on=datetime.date(2026, 5, 1))
        policy = Policy.objects.create(entity=self.entity, title="AML policy", owner=self.exec, approving_board=self.board)
        Resolution.objects.create(board=self.board, reference="RES/A", title="t", body="b", status="PASSED")
        self.gql(self.exec, PROPOSE, {"id": str(policy.id), "r": "RES/A"})
        items = pending_checks_for(self.cosec)
        self.assertEqual(sorted(i["kind"] for i in items), ["POLICY_BOARD_APPROVAL", "TRAINING_VERIFICATION"])
        for i in items:
            self.assertEqual(set(i), {"kind", "title", "link", "waiting_since", "board_id", "entity_id", "id", "maker_id"})
        self.assertEqual([i["kind"] for i in pending_checks_for(self.cosec2)], ["TRAINING_VERIFICATION"])
        self.assertEqual(pending_checks_for(self.director), [])
        self.assertEqual(pending_checks_for(self.exec), [])
