"""M09 Board Evaluation rules."""
import datetime
import json
from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.entities.models import Board, BoardMembership, Entity
from apps.evaluations.models import EvaluationAnswer, EvaluationCycle, EvaluationQuestion
from apps.evaluations.tasks import close_lapsed_evaluations, send_evaluation_reminders
from apps.notifications.models import Notification

PW = "S3cure-pass-123"
LOGIN = "mutation($e:String!,$p:String!){ login(email:$e,password:$p){ accessToken } }"
START = datetime.date(2020, 1, 1)
STATUS = "mutation($c:ID!,$s:String!){ setEvaluationStatus(cycleId:$c, status:$s){ status } }"
RESULTS = "query($c:ID!){ evaluationResults(cycleId:$c){ average responses comments } }"
SUBMIT = "mutation($c:ID!,$a:[AnswerInput!]!){ submitEvaluation(cycleId:$c, answers:$a){ submittedByMe } }"


def gql(client, query, variables=None, token=None):
    headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
    return client.post("/graphql/", json.dumps({"query": query, "variables": variables or {}}),
                       content_type="application/json", **headers).json()


@override_settings(MFA_REQUIRED=False)
class EvaluationTest(TestCase):
    def setUp(self):
        entity = Entity.objects.create(name="Acentria Brokers Ltd", entity_type="HOLDING")
        self.board = Board.objects.create(entity=entity, name="Main Board")
        self.sec = self.user("sec", "COMPANY_SECRETARY")
        self.admin = self.user("admin", "SUPER_ADMIN")
        self.members = [self.user(f"d{i}") for i in range(4)]
        BoardMembership.objects.create(board=self.board, user=self.sec, position="SECRETARY", is_voting=False, start_date=START)
        BoardMembership.objects.create(board=self.board, user=self.admin, position="MEMBER", start_date=START)
        for u in self.members:
            BoardMembership.objects.create(board=self.board, user=u, position="MEMBER", start_date=START)
        self._tokens = {}

    def user(self, name, role="DIRECTOR"):
        return User.objects.create_user(f"{name}@example.com", PW, first_name=name, last_name="X", role=role)

    def q(self, user, query, **variables):
        if user.pk not in self._tokens:
            self._tokens[user.pk] = gql(self.client, LOGIN, {"e": user.email, "p": PW})["data"]["login"]["accessToken"]
        return gql(self.client, query, variables, self._tokens[user.pk])

    def create(self, **extra):
        res = self.q(self.sec, '''mutation($b:ID!,$k:String!,$qs:[QuestionInput!]!){ createEvaluation(boardId:$b, title:"Review",
                     year:2026, kind:$k, questions:$qs){ id status } }''',
                     b=str(self.board.id), k=extra.get("kind", "BOARD"),
                     qs=extra.get("questions", [{"section": "Strategy", "text": "Enough time on strategy?"},
                                                {"section": "Overall", "text": "Improvements?", "kind": "TEXT"}]))
        return res

    def test_kind_validation(self):
        self.assertIn("errors", self.create(kind="NOPE"))
        self.assertIn("errors", self.create(questions=[{"section": "S", "text": "T", "kind": "ESSAY"}]))

    def test_transitions_one_way_and_drafts_listed_for_managers(self):
        cid = self.create()["data"]["createEvaluation"]["id"]
        listing = "{ evaluationCycles{ id status } }"
        self.assertEqual(len(self.q(self.sec, listing)["data"]["evaluationCycles"]), 1)
        self.assertEqual(self.q(self.members[0], listing)["data"]["evaluationCycles"], [])
        self.assertIn("errors", self.q(self.sec, STATUS, c=cid, s="CLOSED"))  # draft -> closed
        self.assertNotIn("errors", self.q(self.sec, STATUS, c=cid, s="OPEN"))
        self.assertIn("errors", self.q(self.sec, STATUS, c=cid, s="DRAFT"))
        self.assertNotIn("errors", self.q(self.sec, STATUS, c=cid, s="CLOSED"))
        self.assertIn("errors", self.q(self.sec, STATUS, c=cid, s="OPEN"))  # no reopening

    def test_questions_editable_only_while_draft(self):
        cid = self.create()["data"]["createEvaluation"]["id"]
        upd = '''mutation($c:ID!){ updateEvaluation(cycleId:$c, questions:[{section:"A", text:"New?"}]){ questions{ text } } }'''
        res = self.q(self.sec, upd, c=cid)
        self.assertEqual(res["data"]["updateEvaluation"]["questions"], [{"text": "New?"}])
        self.q(self.sec, STATUS, c=cid, s="OPEN")
        self.assertIn("errors", self.q(self.sec, upd, c=cid))

    def _run_cycle(self, responders):
        cid = self.create()["data"]["createEvaluation"]["id"]
        self.q(self.sec, STATUS, c=cid, s="OPEN")
        qs = list(EvaluationQuestion.objects.filter(cycle_id=cid).order_by("order"))
        for i, u in enumerate(responders):
            res = self.q(u, SUBMIT, c=cid, a=[{"questionId": str(qs[0].id), "rating": 3 + (i % 2)},
                                              {"questionId": str(qs[1].id), "text": f"comment {i}"}])
            self.assertNotIn("errors", res, res)
        return cid, qs

    def test_results_only_after_close_and_for_managers(self):
        cid, _ = self._run_cycle(self.members[:3])
        self.assertIn("errors", self.q(self.sec, RESULTS, c=cid))  # still open
        self.q(self.sec, STATUS, c=cid, s="CLOSED")
        res = self.q(self.sec, RESULTS, c=cid)
        self.assertNotIn("errors", res, res)
        self.assertEqual(res["data"]["evaluationResults"][0]["responses"], 3)
        # A system administrator sitting as an ordinary member gets no automatic rights.
        self.assertIn("errors", self.q(self.admin, RESULTS, c=cid))
        self.assertIn("errors", self.q(self.members[0], RESULTS, c=cid))

    def test_anonymous_minimum_three(self):
        cid, _ = self._run_cycle(self.members[:2])
        self.q(self.sec, STATUS, c=cid, s="CLOSED")
        self.assertIn("errors", self.q(self.sec, RESULTS, c=cid))

    def test_anonymous_answers_unlinkable(self):
        cid, qs = self._run_cycle(self.members[:3])
        answers = EvaluationAnswer.objects.filter(question__cycle_id=cid)
        self.assertEqual(answers.count(), 6)
        self.assertFalse(answers.filter(respondent__isnull=False).exists())
        self.assertIsInstance(answers.first().pk, __import__("uuid").UUID)

    def test_rating_rules(self):
        cid = self.create()["data"]["createEvaluation"]["id"]
        self.q(self.sec, STATUS, c=cid, s="OPEN")
        qs = list(EvaluationQuestion.objects.filter(cycle_id=cid).order_by("order"))
        self.assertIn("errors", self.q(self.members[0], SUBMIT, c=cid, a=[{"questionId": str(qs[0].id), "rating": 6}]))
        self.assertIn("errors", self.q(self.members[0], SUBMIT, c=cid, a=[{"questionId": str(qs[1].id), "rating": 3}]))
        self.assertNotIn("errors", self.q(self.members[0], SUBMIT, c=cid, a=[{"questionId": str(qs[0].id), "rating": 5}]))
        self.assertIn("errors", self.q(self.members[0], SUBMIT, c=cid, a=[{"questionId": str(qs[0].id), "rating": 5}]))

    def test_reminders_three_days_before_close(self):
        cycle = EvaluationCycle.objects.create(board=self.board, title="Review", year=2026, status="OPEN",
                                               opens_at=timezone.now(), closes_at=timezone.now() + timedelta(days=3))
        EvaluationQuestion.objects.create(cycle=cycle, section="S", text="T")
        cycle.submissions.create(user=self.members[0])
        sent = send_evaluation_reminders()
        self.assertEqual(sent, 4)  # admin + three members who have not submitted; secretary not a voting member
        self.assertFalse(Notification.objects.filter(user=self.members[0]).exists())
        cycle.closes_at = timezone.now() + timedelta(days=5)
        cycle.save()
        self.assertEqual(send_evaluation_reminders(), 0)

    def test_open_cycle_closes_itself_at_the_closing_date(self):
        from apps.audit.models import AuditLog

        now = timezone.now()
        lapsed = EvaluationCycle.objects.create(board=self.board, title="Lapsed", year=2026, status="OPEN",
                                                opens_at=now - timedelta(days=10), closes_at=now - timedelta(minutes=5))
        running = EvaluationCycle.objects.create(board=self.board, title="Running", year=2026, status="OPEN",
                                                 opens_at=now, closes_at=now + timedelta(days=3))
        undated = EvaluationCycle.objects.create(board=self.board, title="Undated", year=2026, status="OPEN", opens_at=now)
        self.assertEqual(close_lapsed_evaluations(), 1)
        statuses = dict(EvaluationCycle.objects.values_list("title", "status"))
        self.assertEqual(statuses, {"Lapsed": "CLOSED", "Running": "OPEN", "Undated": "OPEN"})
        self.assertTrue(AuditLog.objects.filter(action="EVALUATION_CLOSED", object_id=str(lapsed.pk)).exists())
        # Only the secretary (managing seat) is told results are ready; members are not.
        notified = set(Notification.objects.filter(title="Evaluation closed: Lapsed").values_list("user__email", flat=True))
        self.assertEqual(notified, {"sec@example.com"})
        self.assertEqual(close_lapsed_evaluations(), 0)  # idempotent
        self.assertEqual({running.pk, undated.pk}, set(EvaluationCycle.objects.filter(status="OPEN").values_list("pk", flat=True)))
