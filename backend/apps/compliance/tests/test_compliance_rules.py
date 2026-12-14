"""M08 compliance rules, W4 conflicts and W7 filings (documents 02 and 03)."""
import datetime
import json
from decimal import Decimal
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.compliance.models import ConflictDeclaration, GiftRegisterEntry, Policy, RegulatoryObligation
from apps.compliance.services import add_months, flag_overdue_and_remind
from apps.entities.models import Board, BoardMembership, Entity
from apps.meetings.models import AgendaItem, Meeting

PW = "S3cure-pass-123"
LOGIN = "mutation($e:String!,$p:String!){ login(email:$e,password:$p){ accessToken } }"
SUBMIT = """mutation($id:ID!,$n:String!,$d:ID){ markObligationSubmitted(id:$id, evidenceNote:$n, evidenceDocumentId:$d){
  id status submittedBy{ id } evidenceNote } }"""
CONFIRM = "mutation($id:ID!){ confirmObligationEvidence(id:$id){ id evidenceConfirmedAt evidenceConfirmedBy{ id } } }"
REVIEW = "mutation($id:ID!,$s:String!){ reviewConflict(id:$id, status:$s){ id status } }"
DECIDE_GIFT = "mutation($id:ID!,$a:Boolean!){ decideGift(id:$id, accepted:$a){ id accepted approvedBy{ id } } }"


@override_settings(MFA_REQUIRED=False)
class ComplianceTestBase(TestCase):
    def setUp(self):
        self.entity = Entity.objects.create(name="Acentria Insurance Brokers Ltd", entity_type="HOLDING")
        self.board = Board.objects.create(entity=self.entity, name="Main Board")
        self.other_board = Board.objects.create(entity=self.entity, name="Audit Committee")
        mk = lambda email, role: User.objects.create_user(email, PW, first_name=email.split("@")[0], last_name="X", role=role)  # noqa: E731
        self.cosec = mk("cosec@example.com", "COMPANY_SECRETARY")
        self.cosec2 = mk("cosec2@example.com", "COMPANY_SECRETARY")
        self.admin = mk("admin@example.com", "SUPER_ADMIN")
        self.chair = mk("chair@example.com", "CHAIR")
        self.vice = mk("vice@example.com", "DIRECTOR")
        self.director = mk("dir@example.com", "DIRECTOR")
        self.outsider = mk("out@example.com", "DIRECTOR")
        self.observer = mk("obs@example.com", "OBSERVER")
        self.auditor = mk("aud@example.com", "AUDITOR")
        self.exec = mk("exec@example.com", "EXECUTIVE")
        start = datetime.date(2020, 1, 1)
        for u, pos in ((self.cosec, "SECRETARY"), (self.chair, "CHAIR"), (self.vice, "VICE_CHAIR"),
                       (self.director, "MEMBER"), (self.observer, "INVITEE")):
            BoardMembership.objects.create(board=self.board, user=u, position=pos, start_date=start)
        self._tokens = {}

    def gql(self, user, query, variables=None):
        if user.email not in self._tokens:
            r = self.client.post("/graphql/", json.dumps({"query": LOGIN, "variables": {"e": user.email, "p": PW}}),
                                 content_type="application/json").json()
            assert r.get("data"), r
            self._tokens[user.email] = r["data"]["login"]["accessToken"]
        return self.client.post("/graphql/", json.dumps({"query": query, "variables": variables or {}}),
                                content_type="application/json",
                                HTTP_AUTHORIZATION=f"Bearer {self._tokens[user.email]}").json()

    def obligation(self, **kw):
        defaults = dict(entity=self.entity, regulator="IRA", title="Quarterly return", frequency="QUARTERLY",
                        due_date=datetime.date(2026, 3, 31), owner=self.exec)
        defaults.update(kw)
        return RegulatoryObligation.objects.create(**defaults)


class FilingTest(ComplianceTestBase):
    def test_add_months_clamps_month_end(self):
        self.assertEqual(add_months(datetime.date(2026, 1, 31), 1), datetime.date(2026, 2, 28))
        self.assertEqual(add_months(datetime.date(2026, 11, 30), 3), datetime.date(2027, 2, 28))
        self.assertEqual(add_months(datetime.date(2024, 2, 29), 12), datetime.date(2025, 2, 28))

    def test_submission_requires_evidence(self):
        ob = self.obligation()
        r = self.gql(self.exec, SUBMIT, {"id": str(ob.id), "n": "  "})
        self.assertIn("errors", r)
        ob.refresh_from_db()
        self.assertEqual(ob.status, "UPCOMING")

    def test_only_owner_or_company_secretary_submits(self):
        ob = self.obligation()
        self.assertIn("errors", self.gql(self.director, SUBMIT, {"id": str(ob.id), "n": "ACK-1"}))
        r = self.gql(self.exec, SUBMIT, {"id": str(ob.id), "n": "IRA portal ACK-1"})
        self.assertNotIn("errors", r, r)
        self.assertEqual(r["data"]["markObligationSubmitted"]["submittedBy"]["id"], str(self.exec.id))

    def test_recurring_submission_creates_next_once(self):
        ob = self.obligation(oversight_board=self.board, penalty_note="KES 10,000 per day")
        self.assertNotIn("errors", self.gql(self.exec, SUBMIT, {"id": str(ob.id), "n": "ACK-1"}))
        self.assertNotIn("errors", self.gql(self.exec, SUBMIT, {"id": str(ob.id), "n": "ACK-1 corrected"}))
        nxt = RegulatoryObligation.objects.filter(previous=ob)
        self.assertEqual(nxt.count(), 1)
        n = nxt.get()
        self.assertEqual(n.due_date, datetime.date(2026, 6, 30))
        self.assertEqual((n.status, n.owner, n.oversight_board, n.penalty_note),
                         ("UPCOMING", self.exec, self.board, "KES 10,000 per day"))

    def test_one_off_creates_nothing(self):
        ob = self.obligation(frequency="ONE_OFF")
        self.gql(self.exec, SUBMIT, {"id": str(ob.id), "n": "ACK"})
        self.assertEqual(RegulatoryObligation.objects.count(), 1)

    def test_evidence_confirmed_by_a_different_company_secretary(self):
        ob = self.obligation(owner=self.cosec)
        self.gql(self.cosec, SUBMIT, {"id": str(ob.id), "n": "ACK"})
        self.assertIn("errors", self.gql(self.cosec, CONFIRM, {"id": str(ob.id)}))  # submitter
        self.assertIn("errors", self.gql(self.admin, CONFIRM, {"id": str(ob.id)}))  # not company secretary
        r = self.gql(self.cosec2, CONFIRM, {"id": str(ob.id)})
        self.assertNotIn("errors", r, r)
        ob.refresh_from_db()
        self.assertEqual((ob.status, ob.evidence_confirmed_by), ("SUBMITTED", self.cosec2))
        self.assertIn("errors", self.gql(self.cosec, SUBMIT, {"id": str(ob.id), "n": "changed"}))  # locked
        self.assertTrue(AuditLog.objects.filter(action="OBLIGATION_EVIDENCE_CONFIRMED").exists())

    def test_create_obligation_with_oversight_board_and_penalty(self):
        r = self.gql(self.cosec, """mutation($d:ObligationInput!){ createObligation(data:$d){ id oversightBoardId penaltyNote } }""",
                     {"d": {"entityId": str(self.entity.id), "regulator": "ODPC", "title": "Registration renewal",
                            "dueDate": "2027-01-31", "frequency": "ANNUAL", "oversightBoardId": str(self.board.id),
                            "penaltyNote": "Fine up to KES 5m"}})
        self.assertNotIn("errors", r, r)
        self.assertEqual(r["data"]["createObligation"]["oversightBoardId"], str(self.board.id))
        self.assertEqual(r["data"]["createObligation"]["penaltyNote"], "Fine up to KES 5m")

    @mock.patch("apps.notifications.services.notify")
    def test_overdue_notifies_owner_once(self, notify):
        today = timezone.localdate()
        ob = self.obligation(due_date=today - datetime.timedelta(days=1))
        done = self.obligation(due_date=today - datetime.timedelta(days=1), status="SUBMITTED")
        self.assertEqual(flag_overdue_and_remind(today), 1)
        self.assertEqual(flag_overdue_and_remind(today), 0)
        ob.refresh_from_db(); done.refresh_from_db()  # noqa: E702
        self.assertEqual((ob.status, done.status), ("OVERDUE", "SUBMITTED"))
        self.assertEqual(notify.call_count, 1)
        self.assertEqual(notify.call_args[0][0], self.exec)


class RegisterVisibilityTest(ComplianceTestBase):
    Q = "{ regulatoryObligations{ id } complianceSummary{ obligationsOverdue } }"

    def test_registers_scoped_by_role(self):
        mine = self.obligation(owner=self.exec)
        overseen = self.obligation(owner=self.cosec, oversight_board=self.board)
        elsewhere = self.obligation(owner=self.cosec, oversight_board=self.other_board)
        ids = lambda u: {o["id"] for o in self.gql(u, self.Q)["data"]["regulatoryObligations"]}  # noqa: E731
        every = {str(mine.id), str(overseen.id), str(elsewhere.id)}
        for u in (self.cosec, self.admin, self.chair, self.auditor):
            self.assertEqual(ids(u), every, u.role)
        self.assertEqual(ids(self.director), {str(overseen.id)})
        self.assertEqual(ids(self.exec), {str(mine.id)})
        self.assertEqual(ids(self.observer), set())
        self.assertEqual(ids(self.outsider), set())

    def test_draft_policies_only_for_admins_and_owner(self):
        Policy.objects.create(entity=self.entity, title="Draft cyber policy", owner=self.exec, status="DRAFT")
        Policy.objects.create(entity=self.entity, title="AML policy", status="APPROVED")
        titles = lambda u: {p["title"] for p in self.gql(u, "{ policies{ title } }")["data"]["policies"]}  # noqa: E731
        self.assertEqual(titles(self.director), {"AML policy"})
        self.assertEqual(titles(self.exec), {"AML policy", "Draft cyber policy"})
        self.assertEqual(titles(self.cosec), {"AML policy", "Draft cyber policy"})


class ConflictTest(ComplianceTestBase):
    def setUp(self):
        super().setUp()
        meeting = Meeting.objects.create(board=self.board, title="Q1", starts_at=timezone.now(),
                                         ends_at=timezone.now() + datetime.timedelta(hours=2))
        self.item = AgendaItem.objects.create(meeting=meeting, title="Broker panel appointment")

    def declare(self, user):
        return ConflictDeclaration.objects.create(user=user, agenda_item=self.item, kind="AGENDA_ITEM",
                                                  description="Related party", period_year=2026)

    def test_declarer_cannot_decide_own(self):
        c = self.declare(self.cosec)
        self.assertIn("errors", self.gql(self.cosec, REVIEW, {"id": str(c.id), "s": "NOTED"}))

    def test_declared_is_not_an_outcome(self):
        c = self.declare(self.director)
        self.assertIn("errors", self.gql(self.chair, REVIEW, {"id": str(c.id), "s": "DECLARED"}))

    def test_only_board_managers_decide(self):
        c = self.declare(self.director)
        self.assertIn("errors", self.gql(self.cosec2, REVIEW, {"id": str(c.id), "s": "RECUSED"}))  # CS without seat
        self.assertIn("errors", self.gql(self.admin, REVIEW, {"id": str(c.id), "s": "RECUSED"}))
        self.assertIn("errors", self.gql(self.vice, REVIEW, {"id": str(c.id), "s": "RECUSED"}))  # chair not conflicted
        r = self.gql(self.chair, REVIEW, {"id": str(c.id), "s": "RECUSED"})
        self.assertNotIn("errors", r, r)
        self.assertIn(self.director, self.item.recused_users.all())

    def test_chair_declaration_goes_to_vice_chair(self):
        # MC4: the vice chair or the Group Company Secretary (see test_conflicts_filings_gifts_mc).
        c = self.declare(self.chair)
        self.assertIn("errors", self.gql(self.chair, REVIEW, {"id": str(c.id), "s": "NOTED"}))
        self.assertIn("errors", self.gql(self.cosec, REVIEW, {"id": str(c.id), "s": "NOTED"}))  # board secretary
        self.assertNotIn("errors", self.gql(self.vice, REVIEW, {"id": str(c.id), "s": "NOTED"}))

    def test_managers_see_declarations_they_decide(self):
        c = self.declare(self.director)
        r = self.gql(self.vice, "{ conflictDeclarations(mineOnly:false){ id canDecide } }")
        self.assertEqual(r["data"]["conflictDeclarations"], [{"id": str(c.id), "canDecide": False}])
        r = self.gql(self.outsider, "{ conflictDeclarations(mineOnly:false){ id } }")
        self.assertEqual(r["data"]["conflictDeclarations"], [])


class GiftTest(ComplianceTestBase):
    def test_recipient_cannot_set_accepted(self):
        r = self.gql(self.director, """mutation{ recordGift(data:{counterparty:"Reinsurer Ltd", description:"Dinner",
                     value:"15000", date:"2026-11-01"}){ id accepted currency } }""")
        self.assertNotIn("errors", r, r)
        self.assertIsNone(r["data"]["recordGift"]["accepted"])
        self.assertEqual(r["data"]["recordGift"]["currency"], "KES")
        r = self.gql(self.director, """mutation{ recordGift(data:{counterparty:"X", description:"Y", value:"1",
                     date:"2026-11-01", accepted:true}){ id } }""")
        self.assertIn("errors", r)  # field no longer exists

    def test_company_secretary_decides_not_recipient(self):
        g = GiftRegisterEntry.objects.create(user=self.cosec, counterparty="Bank", description="Hamper",
                                             value=Decimal("5000"), date=datetime.date(2026, 11, 1))
        self.assertIsNone(g.accepted)
        self.assertIn("errors", self.gql(self.cosec, DECIDE_GIFT, {"id": str(g.id), "a": True}))  # own gift
        self.assertIn("errors", self.gql(self.chair, DECIDE_GIFT, {"id": str(g.id), "a": True}))  # not CS
        r = self.gql(self.cosec2, DECIDE_GIFT, {"id": str(g.id), "a": False})
        self.assertNotIn("errors", r, r)
        g.refresh_from_db()
        self.assertEqual((g.accepted, g.approved_by), (False, self.cosec2))
        self.assertIn("errors", self.gql(self.cosec2, DECIDE_GIFT, {"id": str(g.id), "a": True}))  # already decided
        self.assertTrue(AuditLog.objects.filter(action="GIFT_DECLINED").exists())


class FitAndProperAndObligationAdminTest(ComplianceTestBase):
    RECORD = """mutation($d:FitAndProperInput!){ recordFitAndProper(data:$d){ id status notes user{ email } } }"""
    LIST = "{ fitAndProper { id status notes user{ email } } }"

    def data(self, **kw):
        d = {"userId": str(self.director.id), "entityId": str(self.entity.id), "regulator": "IRA", "status": "SUBMITTED",
             "submittedOn": "2026-10-01", "notes": "Police clearance pending"}
        d.update(kw)
        return d

    def test_admin_records_and_updates_with_audit(self):
        r = self.gql(self.cosec, self.RECORD, {"d": self.data()})
        self.assertNotIn("errors", r, r)
        fid = r["data"]["recordFitAndProper"]["id"]
        upd = self.gql(self.cosec, """mutation($id:ID!,$d:FitAndProperInput!){ updateFitAndProper(id:$id, data:$d){ status approvedOn } }""",
                       {"id": fid, "d": self.data(status="APPROVED", approvedOn="2026-11-15", nextDueOn="2027-11-15")})
        self.assertEqual(upd["data"]["updateFitAndProper"], {"status": "APPROVED", "approvedOn": "2026-11-15"})
        self.assertTrue(AuditLog.objects.filter(action="FIT_AND_PROPER_UPDATED").exists())
        # The person sees their own record and its notes; another director sees nothing.
        mine = self.gql(self.director, self.LIST)["data"]["fitAndProper"]
        self.assertEqual([(m["user"]["email"], m["notes"]) for m in mine], [("dir@example.com", "Police clearance pending")])
        self.assertEqual(self.gql(self.outsider, self.LIST)["data"]["fitAndProper"], [])
        # A chair reads the register but not the notes.
        self.assertEqual(self.gql(self.chair, self.LIST)["data"]["fitAndProper"][0]["notes"], "")

    def test_validation_and_permissions(self):
        self.assertIn("errors", self.gql(self.director, self.RECORD, {"d": self.data()}))
        r = self.gql(self.cosec, self.RECORD, {"d": self.data(status="APPROVED")})
        self.assertIn("approved", r["errors"][0]["message"])
        r = self.gql(self.cosec, self.RECORD, {"d": self.data(submittedOn="2026-10-01", approvedOn="2026-09-01", status="APPROVED")})
        self.assertIn("before the submission", r["errors"][0]["message"])
        self.outsider.is_active = False
        self.outsider.save()
        r = self.gql(self.cosec, self.RECORD, {"d": self.data(userId=str(self.outsider.id))})
        self.assertIn("active user", r["errors"][0]["message"])

    def test_obligation_owner_must_be_active(self):
        q = """mutation($e:ID!,$o:ID){ createObligation(data:{entityId:$e, regulator:"IRA", title:"Q1 return",
               dueDate:"2027-04-30", ownerId:$o}){ id owner{ email } } }"""
        self.outsider.is_active = False
        self.outsider.save()
        r = self.gql(self.cosec, q, {"e": str(self.entity.id), "o": str(self.outsider.id)})
        self.assertIn("active user", r["errors"][0]["message"])
        r = self.gql(self.cosec, q, {"e": str(self.entity.id), "o": str(self.director.id)})
        self.assertEqual(r["data"]["createObligation"]["owner"]["email"], "dir@example.com")
