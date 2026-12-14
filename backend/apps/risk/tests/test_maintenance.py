"""M07 maintenance: risks, KRI definitions and reinsurance placements (document 02 M07, MC14, S1)."""
import datetime
from decimal import Decimal

from apps.audit.models import AuditLog
from apps.resolutions.models import Resolution
from apps.risk.models import KeyRiskIndicator, ReinsurancePlacement, Risk

from .test_maker_checker import RiskMakerCheckerBase

UPSERT_RISK = """mutation($d:RiskInput!,$id:ID){ upsertRisk(data:$d, id:$id){
  id code status residualScore rating owner{ id } entity{ id } } }"""
UPSERT_KRI = """mutation($d:KriInput!,$r:ID,$id:ID){ upsertKri(data:$d, riskId:$r, id:$id){
  id name unit amberThreshold redThreshold direction } }"""
UPSERT_PLACEMENT = """mutation($d:PlacementInput!,$id:ID){ upsertPlacement(data:$d, id:$id){
  id status boardApprovalStatus placedPercent currency } }"""
OWNERS = "query{ riskOwnerOptions{ id } }"


class MaintenanceBase(RiskMakerCheckerBase):
    def risk_data(self, **kw):
        d = {"entityId": str(self.entity.id), "code": "R2", "title": "Cyber attack", "category": "CYBER",
             "ownerId": str(self.cro.id), "inherentLikelihood": 4, "inherentImpact": 5,
             "residualLikelihood": 3, "residualImpact": 4}
        d.update(kw)
        return d

    def errors(self, r):
        self.assertIn("errors", r, r)
        return r["errors"][0]["message"]


class RiskMaintenanceTest(MaintenanceBase):
    def test_executive_creates_and_edits_risk_with_audit(self):
        r = self.ok(self.gql(self.finance, UPSERT_RISK, {"d": self.risk_data()}))["upsertRisk"]
        self.assertEqual((r["code"], r["status"], r["residualScore"], r["rating"]), ("R2", "OPEN", 12, "HIGH"))
        r2 = self.ok(self.gql(self.cosec, UPSERT_RISK, {"id": r["id"], "d": self.risk_data(status="MONITORING", residualImpact=1)}))
        self.assertEqual(r2["upsertRisk"]["status"], "MONITORING")
        log = AuditLog.objects.filter(action="RISK_SAVED").order_by("-id").first()
        self.assertFalse(log.metadata["created"])
        self.assertEqual(log.metadata["changed"], ["residual_impact", "status"])

    def test_omitted_status_keeps_current(self):
        risk = Risk.objects.get(code="R1")
        risk.status = Risk.Status.CLOSED
        risk.save()
        self.ok(self.gql(self.finance, UPSERT_RISK, {"id": str(risk.id), "d": self.risk_data(code="R1")}))
        risk.refresh_from_db()
        self.assertEqual(risk.status, "CLOSED")

    def test_readers_cannot_maintain(self):
        for u in (self.director,):
            self.errors(self.gql(u, UPSERT_RISK, {"d": self.risk_data()}))
            self.errors(self.gql(u, OWNERS))
        self.assertFalse(Risk.objects.filter(code="R2").exists())

    def test_scores_outside_1_to_5_rejected(self):  # M07-R1
        for field, val in (("inherentLikelihood", 6), ("residualImpact", 0)):
            self.errors(self.gql(self.finance, UPSERT_RISK, {"d": self.risk_data(**{field: val})}))
        self.assertFalse(Risk.objects.filter(code="R2").exists())

    def test_code_unique_within_entity_only(self):  # M07-R5
        self.errors(self.gql(self.finance, UPSERT_RISK, {"d": self.risk_data(code="R1")}))
        self.ok(self.gql(self.finance, UPSERT_RISK, {"d": self.risk_data(code="R1", entityId=str(self.other.id))}))

    def test_invalid_choices_and_foreign_keys_rejected(self):
        self.other.is_active = False
        self.other.save()
        cases = [{"status": "DONE"}, {"category": "UNDERWRITING"}, {"entityId": str(self.other.id)},
                 {"entityId": "not-a-uuid"}, {"ownerId": "00000000-0000-0000-0000-000000000000"},
                 {"ownerId": None}, {"code": "  "}]
        for kw in cases:
            self.errors(self.gql(self.finance, UPSERT_RISK, {"d": self.risk_data(**kw)}))
        self.assertIn("No risk", self.errors(self.gql(self.finance, UPSERT_RISK, {
            "id": "00000000-0000-0000-0000-000000000000", "d": self.risk_data()})))

    def test_owner_must_be_active_and_may_own_risk(self):
        auditor = type(self.cro).objects.create_user("aud@example.com", "x-Pass-12345", role="AUDITOR")
        self.errors(self.gql(self.finance, UPSERT_RISK, {"d": self.risk_data(ownerId=str(auditor.id))}))
        self.cro.is_active = False
        self.cro.save()
        self.errors(self.gql(self.finance, UPSERT_RISK, {"d": self.risk_data()}))
        owners = {o["id"] for o in self.ok(self.gql(self.finance, OWNERS))["riskOwnerOptions"]}
        self.assertIn(str(self.director.id), owners)
        self.assertNotIn(str(auditor.id), owners)
        self.assertNotIn(str(self.cro.id), owners)


class KriDefinitionTest(MaintenanceBase):
    def kri_data(self, **kw):
        d = {"name": "Phishing click rate", "unit": "%", "amberThreshold": "5", "redThreshold": "10",
             "direction": "HIGHER_IS_WORSE"}
        d.update(kw)
        return d

    def test_define_and_edit_kri_with_audit(self):
        risk = Risk.objects.get(code="R1")
        k = self.ok(self.gql(self.finance, UPSERT_KRI, {"r": str(risk.id), "d": self.kri_data()}))["upsertKri"]
        self.assertEqual(KeyRiskIndicator.objects.get(pk=k["id"]).risk, risk)
        k2 = self.ok(self.gql(self.finance, UPSERT_KRI, {"id": k["id"], "d": self.kri_data(
            direction="LOWER_IS_WORSE", amberThreshold="90", redThreshold="80", unit="days")}))["upsertKri"]
        self.assertEqual((k2["direction"], k2["unit"]), ("LOWER_IS_WORSE", "days"))
        log = AuditLog.objects.filter(action="KRI_SAVED").order_by("-id").first()
        self.assertEqual(log.metadata["previous"]["direction"], "HIGHER_IS_WORSE")
        self.assertEqual(log.metadata["new"]["red_threshold"], "80")

    def test_thresholds_must_follow_direction(self):  # M07-R3
        risk = Risk.objects.get(code="R1")
        self.errors(self.gql(self.finance, UPSERT_KRI, {"r": str(risk.id), "d": self.kri_data(amberThreshold="10", redThreshold="5")}))
        self.errors(self.gql(self.finance, UPSERT_KRI, {"r": str(risk.id), "d": self.kri_data(
            direction="LOWER_IS_WORSE", amberThreshold="5", redThreshold="10")}))
        self.errors(self.gql(self.finance, UPSERT_KRI, {"r": str(risk.id), "d": self.kri_data(direction="SIDEWAYS")}))
        self.errors(self.gql(self.finance, UPSERT_KRI, {"r": str(risk.id), "d": self.kri_data(name=" ")}))
        self.assertEqual(KeyRiskIndicator.objects.count(), 1)

    def test_readers_cannot_define_and_risk_must_exist(self):
        risk = Risk.objects.get(code="R1")
        self.errors(self.gql(self.director, UPSERT_KRI, {"r": str(risk.id), "d": self.kri_data()}))
        self.errors(self.gql(self.finance, UPSERT_KRI, {"r": "00000000-0000-0000-0000-000000000000", "d": self.kri_data()}))
        self.errors(self.gql(self.finance, UPSERT_KRI, {"d": self.kri_data()}))
        self.assertEqual(KeyRiskIndicator.objects.count(), 1)


class PlacementMaintenanceTest(MaintenanceBase):
    def placement(self, **kw):
        d = {"entityId": str(self.entity.id), "client": "Jubilee", "name": "Fire QS 2027", "placementType": "QUOTA_SHARE",
             "lineOfBusiness": "Fire", "inceptionDate": "2027-01-01", "expiryDate": "2027-12-31", "currency": "kes"}
        d.update(kw)
        return d

    def test_create_and_edit_placement(self):
        p = self.ok(self.gql(self.finance, UPSERT_PLACEMENT, {"d": self.placement()}))["upsertPlacement"]
        self.assertEqual((p["status"], p["currency"]), ("PROPOSED", "KES"))
        p2 = self.ok(self.gql(self.finance, UPSERT_PLACEMENT, {"id": p["id"], "d": self.placement(status="BOUND")}))
        self.assertEqual(p2["upsertPlacement"]["status"], "BOUND")
        self.assertTrue(AuditLog.objects.filter(action="PLACEMENT_SAVED", metadata__status="BOUND").exists())

    def test_invalid_values_rejected(self):
        cases = [{"placedPercent": "120"}, {"placedPercent": "0"}, {"limit": "-1"}, {"currency": "KSHS"},
                 {"entityId": "00000000-0000-0000-0000-000000000000"}, {"client": " "}, {"status": "CANCELLED"},
                 {"placementType": "TREATY"}]
        for kw in cases:
            self.errors(self.gql(self.finance, UPSERT_PLACEMENT, {"d": self.placement(**kw)}))
        self.assertFalse(ReinsurancePlacement.objects.exists())

    def test_board_approved_status_only_through_mc14(self):
        self.errors(self.gql(self.finance, UPSERT_PLACEMENT, {"d": self.placement(status="BOARD_APPROVED")}))
        p = self.ok(self.gql(self.finance, UPSERT_PLACEMENT, {"d": self.placement()}))["upsertPlacement"]
        self.errors(self.gql(self.cosec, UPSERT_PLACEMENT, {"id": p["id"], "d": self.placement(status="BOARD_APPROVED")}))
        self.assertEqual(ReinsurancePlacement.objects.get().status, "PROPOSED")

    def test_binding_an_approved_placement_keeps_approval_but_term_change_restarts_it(self):
        res = Resolution.objects.create(board=self.board, title="Approve QS", reference="RES-2026-001", body="THAT",
                                        status=Resolution.Status.PASSED)
        p = ReinsurancePlacement.objects.create(
            entity=self.entity, client="Jubilee", name="Fire QS 2027", placement_type="QUOTA_SHARE",
            line_of_business="Fire", inception_date=datetime.date(2027, 1, 1), expiry_date=datetime.date(2027, 12, 31),
            currency="KES", placed_percent=Decimal("100"), status="BOARD_APPROVED", approving_resolution=res,
            approval_proposed_by=self.finance, approval_proposed_at=datetime.datetime(2026, 12, 1, tzinfo=datetime.UTC),
            board_approved_by=self.cosec, board_approved_at=datetime.datetime(2026, 12, 2, tzinfo=datetime.UTC),
            created_by=self.finance)
        r = self.ok(self.gql(self.finance, UPSERT_PLACEMENT, {"id": str(p.id), "d": self.placement(status="BOUND")}))
        self.assertEqual((r["upsertPlacement"]["status"], r["upsertPlacement"]["boardApprovalStatus"]), ("BOUND", "APPROVED"))
        r = self.ok(self.gql(self.finance, UPSERT_PLACEMENT, {"id": str(p.id), "d": self.placement(placedPercent="80")}))
        self.assertEqual(r["upsertPlacement"]["boardApprovalStatus"], "AWAITING_APPROVAL")  # MC-R5

    def test_readers_cannot_maintain(self):
        self.errors(self.gql(self.director, UPSERT_PLACEMENT, {"d": self.placement()}))
        self.assertFalse(ReinsurancePlacement.objects.exists())


class CapitalValidationTest(MaintenanceBase):
    CAP = """mutation($d:CapitalInput!){ recordCapitalPosition(data:$d){ id } }"""

    def test_required_capital_and_entity_validated(self):
        base = {"entityId": str(self.entity.id), "periodEnd": "2026-12-31", "availableCapital": "100", "requiredCapital": "50"}
        for kw in ({"requiredCapital": "0"}, {"minimumRatioPercent": "0"}, {"entityId": "00000000-0000-0000-0000-000000000000"}):
            self.errors(self.gql(self.finance, self.CAP, {"d": {**base, **kw}}))
        self.ok(self.gql(self.finance, self.CAP, {"d": base}))


class KriRatingFrozenTest(MaintenanceBase):
    """Decision 14 Dec 2026: each reading keeps the rating it got when recorded."""

    RECORD = """mutation($k:ID!,$p:Date!,$v:Decimal!){ recordKri(kriId:$k, periodEnd:$p, value:$v){ latestRag readings{ periodEnd rag } } }"""

    def test_threshold_edit_does_not_rerate_past_readings(self):
        risk = Risk.objects.get(code="R1")
        k = self.ok(self.gql(self.finance, UPSERT_KRI, {"r": str(risk.id), "d": KriDefinitionTest.kri_data(self)}))["upsertKri"]
        r = self.ok(self.gql(self.finance, self.RECORD, {"k": k["id"], "p": "2026-09-30", "v": "7"}))["recordKri"]
        self.assertEqual(r["latestRag"], "AMBER")
        self.ok(self.gql(self.finance, UPSERT_KRI, {"id": k["id"], "d": KriDefinitionTest.kri_data(self, amberThreshold="2", redThreshold="6")}))
        r = self.ok(self.gql(self.finance, self.RECORD, {"k": k["id"], "p": "2026-12-31", "v": "7"}))["recordKri"]
        self.assertEqual([(x["periodEnd"], x["rag"]) for x in r["readings"]], [("2026-12-31", "RED"), ("2026-09-30", "AMBER")])
        self.assertEqual(r["latestRag"], "RED")
