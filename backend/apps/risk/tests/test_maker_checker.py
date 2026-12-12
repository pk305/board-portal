"""MC13 (capital positions, KRI readings) and MC14 (placement board approval) - document 02, W8."""
import datetime
import json
from decimal import Decimal

from django.test import TestCase, override_settings

from apps.accounts.designations import Designation
from apps.accounts.models import User, UserDesignation
from apps.audit.models import AuditLog
from apps.entities.models import Board, BoardMembership, Entity
from apps.resolutions.models import Resolution
from apps.risk.models import CapitalPosition, KeyRiskIndicator, KriReading, ReinsurancePlacement, Risk
from apps.risk.services import pending_checks_for

PW = "S3cure-pass-123"
LOGIN = "mutation($e:String!,$p:String!){ login(email:$e,password:$p){ accessToken } }"
RECORD_CAP = """mutation($e:ID!,$a:Decimal!){ recordCapitalPosition(data:{entityId:$e, periodEnd:"2026-09-30",
  availableCapital:$a, requiredCapital:"100"}){ id confirmed confirmationStatus recordedBy{ id } } }"""
CONFIRM_CAP = "mutation($id:ID!){ confirmCapitalPosition(id:$id){ id confirmed confirmedBy{ id } } }"
REJECT_CAP = "mutation($id:ID!,$r:String!){ rejectCapitalPosition(id:$id, reason:$r){ id confirmationStatus rejectionReason } }"
RECORD_KRI = """mutation($k:ID!,$v:Decimal!){ recordKri(kriId:$k, periodEnd:"2026-09-30", value:$v){
  id latestConfirmed readings{ id confirmationStatus } } }"""
CONFIRM_KRI = "mutation($id:ID!){ confirmKriReading(id:$id){ id confirmed } }"
REJECT_KRI = "mutation($id:ID!,$r:String!){ rejectKriReading(id:$id, reason:$r){ id confirmationStatus } }"
CAPS = "query{ capitalPositions{ id confirmed canConfirm canReject } }"
PROPOSE = """mutation($id:ID!,$r:String!){ proposePlacementApproval(id:$id, resolutionReference:$r){
  id boardApprovalStatus approvingResolutionReference } }"""
APPROVE = "mutation($id:ID!){ approvePlacement(id:$id){ id status boardApprovalStatus boardApprovedBy{ id } } }"
REJECT_APPROVAL = "mutation($id:ID!,$r:String!){ rejectPlacementApproval(id:$id, reason:$r){ id boardApprovalStatus } }"


@override_settings(MFA_REQUIRED=False)
class RiskMakerCheckerBase(TestCase):
    def setUp(self):
        self.group = Entity.objects.create(name="Acentria Group Holdings", entity_type="HOLDING")
        self.entity = Entity.objects.create(name="Acentria Reinsurance Brokers", entity_type="REINSURANCE_BROKER",
                                            parent=self.group)
        self.other = Entity.objects.create(name="Acentria Investments", entity_type="INVESTMENT")
        self.board = Board.objects.create(entity=self.entity, name="Re Board")
        self.group_board = Board.objects.create(entity=self.group, name="Group Board")
        self.other_board = Board.objects.create(entity=self.other, name="Investments Board")
        mk = lambda email, role: User.objects.create_user(email, PW, first_name=email.split("@")[0], last_name="X", role=role)  # noqa: E731
        self.finance = mk("finance@example.com", "EXECUTIVE")
        self.cfo = mk("cfo@example.com", "EXECUTIVE")
        self.cro = mk("cro@example.com", "EXECUTIVE")
        self.hrc = mk("hrc@example.com", "EXECUTIVE")
        self.director = mk("dir@example.com", "DIRECTOR")
        self.cosec = mk("cosec@example.com", "COMPANY_SECRETARY")
        self.other_cosec = mk("cosec2@example.com", "COMPANY_SECRETARY")
        self.gcs = mk("gcs@example.com", "DIRECTOR")
        self.ceo = mk("ceo@example.com", "EXECUTIVE")
        self.designate(self.cfo, Designation.CFO)
        self.designate(self.cro, Designation.CRO)
        self.designate(self.hrc, Designation.HEAD_RISK_COMPLIANCE)
        self.designate(self.gcs, Designation.GROUP_COMPANY_SECRETARY)
        self.designate(self.ceo, Designation.GROUP_CEO)
        start = datetime.date(2020, 1, 1)
        BoardMembership.objects.create(board=self.board, user=self.cosec, position="SECRETARY", start_date=start)
        BoardMembership.objects.create(board=self.other_board, user=self.other_cosec, position="SECRETARY", start_date=start)
        BoardMembership.objects.create(board=self.board, user=self.director, position="MEMBER", start_date=start)
        risk = Risk.objects.create(entity=self.entity, code="R1", title="Capital", category="STRATEGIC")
        self.kri = KeyRiskIndicator.objects.create(risk=risk, name="Headroom", amber_threshold=Decimal("10"),
                                                   red_threshold=Decimal("20"))
        self._tokens = {}

    def designate(self, user, code):
        UserDesignation.objects.create(user=user, code=code)

    def gql(self, user, query, variables=None):
        if user.email not in self._tokens:
            r = self.client.post("/graphql/", json.dumps({"query": LOGIN, "variables": {"e": user.email, "p": PW}}),
                                 content_type="application/json").json()
            assert r.get("data"), r
            self._tokens[user.email] = r["data"]["login"]["accessToken"]
        return self.client.post("/graphql/", json.dumps({"query": query, "variables": variables or {}}),
                                content_type="application/json",
                                HTTP_AUTHORIZATION=f"Bearer {self._tokens[user.email]}").json()

    def ok(self, r):
        self.assertNotIn("errors", r, r)
        return r["data"]

    def record_cap(self, user, available="150"):
        return self.ok(self.gql(user, RECORD_CAP, {"e": str(self.entity.id), "a": available}))["recordCapitalPosition"]


class CapitalPositionTest(RiskMakerCheckerBase):
    def test_recorded_as_draft_with_recorder(self):
        cap = self.record_cap(self.finance)
        self.assertFalse(cap["confirmed"])
        self.assertEqual(cap["confirmationStatus"], "DRAFT")
        self.assertEqual(cap["recordedBy"]["id"], str(self.finance.id))

    def test_cfo_confirms_and_both_people_and_times_are_audited(self):
        cap = self.record_cap(self.finance)
        r = self.ok(self.gql(self.cfo, CONFIRM_CAP, {"id": cap["id"]}))["confirmCapitalPosition"]
        self.assertTrue(r["confirmed"])
        self.assertEqual(r["confirmedBy"]["id"], str(self.cfo.id))
        log = AuditLog.objects.get(action="CAPITAL_POSITION_CONFIRMED")
        self.assertEqual(log.actor, self.cfo)
        self.assertEqual(log.metadata["recorded_by"], str(self.finance.id))
        self.assertTrue(log.metadata["recorded_at"] and log.metadata["checked_at"])

    def test_recorder_cannot_confirm_even_holding_both_designations(self):
        """MC-R1: a CFO who is also CRO and company secretary still cannot check their own figure."""
        self.designate(self.cfo, Designation.CRO)
        self.cfo.role = "COMPANY_SECRETARY"
        self.cfo.save()
        cap = self.record_cap(self.cfo)
        self.assertIn("errors", self.gql(self.cfo, CONFIRM_CAP, {"id": cap["id"]}))
        self.assertIn("errors", self.gql(self.cfo, REJECT_CAP, {"id": cap["id"], "r": "x"}))
        caps = self.ok(self.gql(self.cfo, CAPS))["capitalPositions"]
        self.assertFalse(caps[0]["canConfirm"] or caps[0]["canReject"])
        self.assertTrue(self.ok(self.gql(self.cro, CAPS))["capitalPositions"][0]["canConfirm"])
        self.assertFalse(CapitalPosition.objects.get().confirmed)

    def test_non_designated_executives_cannot_confirm(self):
        cap = self.record_cap(self.finance)
        for u in (self.hrc, self.director, self.cosec):  # Head of R&C is not an MC13 checker
            self.assertIn("errors", self.gql(u, CONFIRM_CAP, {"id": cap["id"]}), u.email)
        self.assertFalse(CapitalPosition.objects.get().confirmed)

    def test_reject_needs_reason_and_maker_corrects(self):
        cap = self.record_cap(self.finance)
        self.assertIn("errors", self.gql(self.cro, REJECT_CAP, {"id": cap["id"], "r": "  "}))
        r = self.ok(self.gql(self.cro, REJECT_CAP, {"id": cap["id"], "r": "Wrong period"}))["rejectCapitalPosition"]
        self.assertEqual(r["confirmationStatus"], "REJECTED")
        self.assertIn("errors", self.gql(self.cfo, CONFIRM_CAP, {"id": cap["id"]}))  # returned, not confirmable
        again = self.record_cap(self.finance, "160")
        self.assertEqual(again["confirmationStatus"], "DRAFT")
        self.ok(self.gql(self.cfo, CONFIRM_CAP, {"id": cap["id"]}))
        log = AuditLog.objects.get(action="CAPITAL_POSITION_REJECTED")
        self.assertEqual(log.metadata["reason"], "Wrong period")

    def test_new_values_reset_confirmation(self):
        cap = self.record_cap(self.finance)
        self.ok(self.gql(self.cfo, CONFIRM_CAP, {"id": cap["id"]}))
        self.record_cap(self.finance, "150")  # unchanged: stays confirmed
        self.assertTrue(CapitalPosition.objects.get().confirmed)
        again = self.record_cap(self.cfo, "90")  # the CFO re-records: now the maker
        self.assertFalse(again["confirmed"])
        self.assertEqual(again["recordedBy"]["id"], str(self.cfo.id))
        self.assertIn("errors", self.gql(self.cfo, CONFIRM_CAP, {"id": cap["id"]}))
        self.ok(self.gql(self.cro, CONFIRM_CAP, {"id": cap["id"]}))

    def test_fallback_to_group_company_secretary_then_ceo(self):
        """MC-R7: the only CFO/CRO is the maker -> the Group Company Secretary; if they made it -> the Group CEO."""
        UserDesignation.objects.filter(user=self.cro).delete()
        cap = self.record_cap(self.cfo)
        self.assertIn("errors", self.gql(self.ceo, CONFIRM_CAP, {"id": cap["id"]}))
        self.ok(self.gql(self.gcs, CONFIRM_CAP, {"id": cap["id"]}))
        UserDesignation.objects.filter(user=self.cfo).delete()
        self.gcs.role = "EXECUTIVE"
        self.gcs.save()
        cap2 = self.ok(self.gql(self.gcs, RECORD_CAP.replace("2026-09-30", "2026-12-31"),
                                {"e": str(self.entity.id), "a": "1"}))["recordCapitalPosition"]
        self.assertIn("errors", self.gql(self.gcs, CONFIRM_CAP, {"id": cap2["id"]}))
        self.ok(self.gql(self.ceo, CONFIRM_CAP, {"id": cap2["id"]}))


class KriReadingTest(RiskMakerCheckerBase):
    def test_reading_draft_confirm_reject_and_reset(self):
        k = self.ok(self.gql(self.finance, RECORD_KRI, {"k": str(self.kri.id), "v": "25"}))["recordKri"]
        self.assertFalse(k["latestConfirmed"])
        rid = k["readings"][0]["id"]
        self.assertIn("errors", self.gql(self.finance, CONFIRM_KRI, {"id": rid}))
        self.ok(self.gql(self.cro, REJECT_KRI, {"id": rid, "r": "Source unclear"}))
        self.ok(self.gql(self.finance, RECORD_KRI, {"k": str(self.kri.id), "v": "24"}))
        self.ok(self.gql(self.cro, CONFIRM_KRI, {"id": rid}))
        reading = KriReading.objects.get()
        self.assertTrue(reading.confirmed)
        self.assertEqual(reading.recorded_by, self.finance)
        self.ok(self.gql(self.finance, RECORD_KRI, {"k": str(self.kri.id), "v": "30"}))
        self.assertFalse(KriReading.objects.get().confirmed)
        self.assertTrue(AuditLog.objects.filter(action="KRI_READING_CONFIRMED", actor=self.cro).exists())


class PlacementApprovalTest(RiskMakerCheckerBase):
    def setUp(self):
        super().setUp()
        self.placement = ReinsurancePlacement.objects.create(
            entity=self.entity, client="Client Insurer", name="Property QS 2027", placement_type="QUOTA_SHARE",
            line_of_business="Fire", inception_date=datetime.date(2027, 1, 1),
            expiry_date=datetime.date(2027, 12, 31), created_by=self.finance)

    def resolution(self, ref, status="PASSED", board=None):
        return Resolution.objects.create(board=board or self.board, reference=ref, title="Approve placement",
                                         body="THAT", status=status, category="REINSURANCE")

    def propose(self, user, ref):
        return self.gql(user, PROPOSE, {"id": str(self.placement.id), "r": ref})

    def test_requires_passed_resolution_of_the_right_board(self):
        self.resolution("RES/OPEN", status="OPEN")
        self.resolution("RES/OTHER", board=self.other_board)
        self.assertIn("errors", self.propose(self.finance, "RES/OPEN"))
        self.assertIn("errors", self.propose(self.finance, "RES/OTHER"))
        self.assertIn("errors", self.propose(self.finance, "RES/MISSING"))
        self.resolution("RES/GROUP", board=self.group_board)  # parent company's board may approve
        r = self.ok(self.propose(self.finance, "RES/GROUP"))["proposePlacementApproval"]
        self.assertEqual(r["approvingResolutionReference"], "RES/GROUP")

    def test_company_secretary_sets_never_the_owner(self):
        self.resolution("RES/1")
        r = self.ok(self.propose(self.finance, "RES/1"))["proposePlacementApproval"]
        self.assertEqual(r["boardApprovalStatus"], "AWAITING_APPROVAL")
        for u in (self.finance, self.cfo, self.director, self.other_cosec):  # other_cosec: not this board's secretary
            self.assertIn("errors", self.gql(u, APPROVE, {"id": str(self.placement.id)}), u.email)
        r = self.ok(self.gql(self.cosec, APPROVE, {"id": str(self.placement.id)}))["approvePlacement"]
        self.assertEqual((r["status"], r["boardApprovalStatus"]), ("BOARD_APPROVED", "APPROVED"))
        log = AuditLog.objects.get(action="PLACEMENT_BOARD_APPROVED")
        self.assertEqual(log.metadata["proposed_by"], str(self.finance.id))

    def test_company_secretary_cannot_approve_own_proposal(self):
        """MC-R1 with two hats: the board's company secretary who also holds the GCS designation proposes."""
        self.designate(self.cosec, Designation.GROUP_COMPANY_SECRETARY)
        self.resolution("RES/2")
        self.ok(self.propose(self.cosec, "RES/2"))
        self.assertIn("errors", self.gql(self.cosec, APPROVE, {"id": str(self.placement.id)}))
        self.ok(self.gql(self.gcs, APPROVE, {"id": str(self.placement.id)}))

    def test_resolution_rechecked_at_approval_and_reject_returns(self):
        res = self.resolution("RES/3")
        self.ok(self.propose(self.finance, "RES/3"))
        Resolution.objects.filter(pk=res.pk).update(status="WITHDRAWN")
        self.assertIn("errors", self.gql(self.cosec, APPROVE, {"id": str(self.placement.id)}))
        self.assertIn("errors", self.gql(self.cosec, REJECT_APPROVAL, {"id": str(self.placement.id), "r": ""}))
        r = self.ok(self.gql(self.cosec, REJECT_APPROVAL, {"id": str(self.placement.id), "r": "Withdrawn"}))
        self.assertEqual(r["rejectPlacementApproval"]["boardApprovalStatus"], "RETURNED")
        self.placement.refresh_from_db()
        self.assertEqual(self.placement.status, "PROPOSED")

    def test_editing_terms_after_approval_restarts_it(self):
        self.resolution("RES/4")
        self.ok(self.propose(self.finance, "RES/4"))
        self.ok(self.gql(self.cosec, APPROVE, {"id": str(self.placement.id)}))
        upsert = """mutation($id:ID!,$e:ID!){ upsertPlacement(id:$id, data:{entityId:$e, client:"Client Insurer",
          name:"Property QS 2027", placementType:"QUOTA_SHARE", lineOfBusiness:"Fire", inceptionDate:"2027-01-01",
          expiryDate:"2027-12-31", placedPercent:"60"}){ status boardApprovalStatus } }"""
        r = self.ok(self.gql(self.cfo, upsert, {"id": str(self.placement.id), "e": str(self.entity.id)}))["upsertPlacement"]
        self.assertEqual((r["status"], r["boardApprovalStatus"]), ("PROPOSED", "AWAITING_APPROVAL"))
        self.ok(self.gql(self.cosec, APPROVE, {"id": str(self.placement.id)}))


class PendingChecksTest(RiskMakerCheckerBase):
    def test_pending_checks_for(self):
        self.record_cap(self.finance)
        self.ok(self.gql(self.finance, RECORD_KRI, {"k": str(self.kri.id), "v": "5"}))
        Resolution.objects.create(board=self.board, reference="RES/9", title="t", body="b", status="PASSED")
        p = ReinsurancePlacement.objects.create(
            entity=self.entity, client="C", name="XL", placement_type="CAT_XOL", line_of_business="Fire",
            inception_date=datetime.date(2027, 1, 1), expiry_date=datetime.date(2027, 12, 31), created_by=self.finance)
        self.ok(self.gql(self.finance, PROPOSE, {"id": str(p.id), "r": "RES/9"}))
        kinds = sorted(i["kind"] for i in pending_checks_for(self.cfo))
        self.assertEqual(kinds, ["CAPITAL_POSITION", "KRI_READING"])
        self.assertEqual(pending_checks_for(self.finance), [])
        cs = pending_checks_for(self.cosec)
        self.assertEqual([i["kind"] for i in cs], ["PLACEMENT_BOARD_APPROVAL"])
        self.assertEqual(cs[0]["board_id"], self.board.id)
        self.assertEqual(set(cs[0]), {"kind", "title", "link", "waiting_since", "board_id", "entity_id", "id", "maker_id"})
        self.assertEqual(pending_checks_for(self.director), [])
