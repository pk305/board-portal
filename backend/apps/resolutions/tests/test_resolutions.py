"""M06 Resolutions & E-voting / W5 rules."""
import datetime
import json
from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User, UserDesignation
from apps.approvals import services as approvals
from apps.audit.models import AuditLog
from apps.core.errors import PermissionDenied
from apps.core.models import SystemSettings
from apps.documents.models import Document
from apps.entities.models import Board, BoardMembership, Entity
from apps.meetings.models import AgendaItem, Meeting
from apps.notifications.models import Notification
from apps.resolutions import services
from apps.resolutions.models import Resolution, Vote
from apps.resolutions.tasks import close_due_resolutions

PW = "S3cure-pass-123"
LOGIN = "mutation($e:String!,$p:String!){ login(email:$e,password:$p){ accessToken } }"
START = datetime.date(2020, 1, 1)


def gql(client, query, variables=None, token=None):
    headers = {"HTTP_AUTHORIZATION": f"Bearer {token}"} if token else {}
    return client.post("/graphql/", json.dumps({"query": query, "variables": variables or {}}),
                       content_type="application/json", **headers).json()


@override_settings(MFA_REQUIRED=False)
class ResolutionTestBase(TestCase):
    def setUp(self):
        self.entity = Entity.objects.create(name="Acentria Brokers Ltd", entity_type="HOLDING")
        self.board = Board.objects.create(entity=self.entity, name="Main Board")
        self.other_board = Board.objects.create(entity=self.entity, name="Audit Committee")
        self.sec = self.user("sec", "COMPANY_SECRETARY")
        self.chair = self.user("chair")
        self.d1 = self.user("d1")
        self.d2 = self.user("d2")
        self.observer = self.user("obs")
        self.seat(self.sec, "SECRETARY", voting=False)
        self.seat(self.chair, "CHAIR")
        self.seat(self.d1, "MEMBER")
        self.seat(self.d2, "MEMBER")
        self.seat(self.observer, "INVITEE", voting=False)
        self._tokens = {}

    def user(self, name, role="DIRECTOR"):
        return User.objects.create_user(f"{name}@example.com", PW, first_name=name.title(), last_name="X", role=role)

    def seat(self, user, position, voting=True, board=None):
        return BoardMembership.objects.create(board=board or self.board, user=user, position=position,
                                              is_voting=voting, start_date=START)

    def token(self, user):
        if user.pk not in self._tokens:
            r = gql(self.client, LOGIN, {"e": user.email, "p": PW})
            self._tokens[user.pk] = r["data"]["login"]["accessToken"]
        return self._tokens[user.pk]

    def q(self, user, query, **variables):
        return gql(self.client, query, variables, self.token(user))

    def draft(self, **kw):
        kw.setdefault("board", self.board)
        kw.setdefault("reference", f"RES/{Resolution.objects.count() + 1}")
        kw.setdefault("title", "Approve something")
        kw.setdefault("body", "THAT the Board approves...")
        kw.setdefault("created_by", self.sec)
        return Resolution.objects.create(**kw)

    def vote(self, r, user, choice):
        v = Vote.objects.create(resolution=r, voter=user, choice=choice)
        v.receipt_hash = v.make_receipt()
        v.save(update_fields=["receipt_hash"])
        return v


OPEN = "mutation($id:ID!,$c:DateTime){ openVoting(id:$id, closesAt:$c){ status closesAt } }"
CLOSE = "mutation($id:ID!){ closeVoting(id:$id){ status outcomeNote tally{ passed quorumBlocked } } }"
WITHDRAW = "mutation($id:ID!,$r:String!){ withdrawResolution(id:$id, reason:$r){ status outcomeNote } }"
CAST = "mutation($r:ID!,$c:String!,$m:String! = \"\"){ castVote(resolutionId:$r, choice:$c, comment:$m){ receiptHash } }"


OPEN_R = "mutation($id:ID!,$c:DateTime,$r:String!){ openVoting(id:$id, closesAt:$c, reason:$r){ status pendingApproval{ id rule action } } }"


class MakerCheckerTest(ResolutionTestBase):
    """MC9 / M06-R10: the drafter submits opening or withdrawal; another manager approves.
    A chair or secretary who did not draft it acts directly."""

    def test_drafter_submits_opening_and_other_manager_approves(self):
        r = self.draft()
        res = self.q(self.sec, OPEN, id=str(r.id))
        self.assertIn("reason", res["errors"][0]["message"])  # the drafter must give the checker a reason
        d = self.q(self.sec, OPEN_R, id=str(r.id), r="Ready for the board")["data"]["openVoting"]
        self.assertEqual((d["status"], d["pendingApproval"]["action"]), ("DRAFT", "MC9_OPEN_VOTING"))
        req = approvals.pending_request_for(r)
        self.assertEqual(list(approvals.checkers_for(req)), [self.chair])
        with self.assertRaises(PermissionDenied):
            approvals.approve(self.sec, req.pk)
        with self.assertRaises(PermissionDenied):
            approvals.approve(self.d1, req.pk)  # a member who does not manage the board
        # While the request waits, nobody opens around it.
        self.assertIn("awaiting approval", self.q(self.chair, OPEN, id=str(r.id))["errors"][0]["message"])
        req, result = approvals.approve(self.chair, req.pk)
        self.assertEqual(req.status, "APPROVED")
        r.refresh_from_db()
        self.assertEqual(r.status, "OPEN")
        self.assertEqual(set(r.eligible_voters.all()), {self.chair, self.d1, self.d2})
        log = AuditLog.objects.get(action="VOTING_OPENED")
        self.assertEqual((log.actor, log.metadata["maker"], log.metadata["rule"]), (self.chair, "sec@example.com", "MC9"))

    def test_voter_snapshot_taken_at_approval(self):
        r = self.draft()
        self.q(self.sec, OPEN_R, id=str(r.id), r="Ready")
        d3 = self.user("d3")
        self.seat(d3, "MEMBER")  # appointed after submission, before approval
        approvals.approve(self.chair, approvals.pending_request_for(r).pk)
        r.refresh_from_db()
        self.assertIn(d3, r.eligible_voters.all())

    def test_apply_time_revalidation(self):
        r = self.draft(method=Resolution.Method.CIRCULAR)
        self.q(self.sec, OPEN_R, id=str(r.id), r="Ready")
        cfg = SystemSettings.load()
        cfg.circular_resolutions_allowed = False  # D3 switched off meanwhile
        cfg.save()
        req, _ = approvals.approve(self.chair, approvals.pending_request_for(r).pk)
        self.assertEqual(req.status, "FAILED")
        self.assertIn("switched off", req.decision_reason)
        r.refresh_from_db()
        self.assertEqual(r.status, "DRAFT")

    def test_past_closing_time_fails_at_approval(self):
        r = self.draft()
        soon = timezone.now() + timedelta(minutes=5)
        self.q(self.sec, OPEN_R, id=str(r.id), c=soon.isoformat(), r="Quick vote")
        req = approvals.pending_request_for(r)
        req.payload = {"closes_at": (timezone.now() - timedelta(minutes=1)).isoformat()}
        req.save()
        req, _ = approvals.approve(self.chair, req.pk)
        self.assertEqual(req.status, "FAILED")
        self.assertIn("future", req.decision_reason)

    def test_non_drafter_manager_opens_directly(self):
        r = self.draft()
        res = self.q(self.chair, OPEN, id=str(r.id))
        self.assertEqual(res["data"]["openVoting"]["status"], "OPEN", res)
        self.assertIsNone(approvals.pending_request_for(r))

    def test_chair_drafter_with_dual_seat_cannot_check_own(self):
        # The chair drafted it and also holds a secretary seat on the board: still the maker.
        self.seat(self.chair, "SECRETARY", voting=False, board=self.other_board)
        r = self.draft(created_by=self.chair)
        self.q(self.chair, OPEN_R, id=str(r.id), r="Ready")
        req = approvals.pending_request_for(r)
        self.assertEqual(list(approvals.checkers_for(req)), [self.sec])
        with self.assertRaises(PermissionDenied):
            approvals.approve(self.chair, req.pk)
        approvals.approve(self.sec, req.pk)
        r.refresh_from_db()
        self.assertEqual(r.status, "OPEN")

    def test_only_manager_is_drafter_routes_to_gcs(self):
        BoardMembership.objects.filter(user=self.chair).delete()
        gcs = self.user("gcs", "COMPANY_SECRETARY")
        UserDesignation.objects.create(user=gcs, code="GROUP_COMPANY_SECRETARY")
        r = self.draft()
        self.q(self.sec, OPEN_R, id=str(r.id), r="Ready")
        req = approvals.pending_request_for(r)
        self.assertTrue(approvals.is_fallback_routed(req))
        self.assertEqual(list(approvals.checkers_for(req)), [gcs])

    def test_drafter_submits_withdrawal(self):
        r = self.draft()
        d = self.q(self.sec, WITHDRAW, id=str(r.id), r="No longer needed")["data"]["withdrawResolution"]
        self.assertEqual(d["status"], "DRAFT")
        req = approvals.pending_request_for(r)
        self.assertEqual(req.action, "MC9_WITHDRAW")
        self.assertIn("awaiting approval", self.q(self.chair, WITHDRAW, id=str(r.id), r="x")["errors"][0]["message"])
        approvals.approve(self.chair, req.pk)
        r.refresh_from_db()
        self.assertEqual((r.status, r.outcome_note), ("WITHDRAWN", "No longer needed"))

    def test_non_drafter_withdraws_directly(self):
        r = self.draft()
        res = self.q(self.chair, WITHDRAW, id=str(r.id), r="No longer needed")
        self.assertEqual(res["data"]["withdrawResolution"]["status"], "WITHDRAWN", res)

    def test_withdraw_needs_reason_and_closed_cannot_be_withdrawn(self):
        r = self.draft()
        self.assertIn("errors", self.q(self.chair, WITHDRAW, id=str(r.id), r="  "))
        self.assertIn("errors", self.q(self.sec, WITHDRAW, id=str(r.id), r="  "))
        r.status = Resolution.Status.PASSED
        r.save()
        self.assertIn("errors", self.q(self.chair, WITHDRAW, id=str(r.id), r="Reason"))
        self.assertIn("errors", self.q(self.sec, WITHDRAW, id=str(r.id), r="Reason"))

    def test_direct_service_still_refuses_drafter(self):
        r = self.draft()
        with self.assertRaises(PermissionDenied):
            services.open_voting(r, self.sec)
        with self.assertRaises(PermissionDenied):
            services.withdraw(r, self.sec, "x")

    def test_blocked_reasons_exposed(self):
        r = self.draft()
        query = ("query($id:ID!){ resolution(id:$id){ canManage draftedByMe needsApproval openBlockedReason "
                 "withdrawBlockedReason closeBlockedReason pendingApproval{ id } } }")
        mine = self.q(self.sec, query, id=str(r.id))["data"]["resolution"]
        self.assertTrue(mine["draftedByMe"] and mine["needsApproval"])
        self.assertIsNone(mine["openBlockedReason"])  # may submit for approval
        self.assertIsNone(mine["withdrawBlockedReason"])
        theirs = self.q(self.chair, query, id=str(r.id))["data"]["resolution"]
        self.assertFalse(theirs["needsApproval"])
        self.assertIsNone(theirs["openBlockedReason"])
        self.assertEqual(theirs["closeBlockedReason"], "Voting is not open.")


class SettingsGuardsTest(ResolutionTestBase):
    def test_d3_electronic_and_circular_switches(self):
        cfg = SystemSettings.load()
        cfg.electronic_votes_allowed = False
        cfg.circular_resolutions_allowed = False
        cfg.save()
        for method in ("ELECTRONIC", "CIRCULAR"):
            r = self.draft(method=method)
            res = self.q(self.chair, OPEN, id=str(r.id))
            self.assertIn("D3", res["errors"][0]["message"])
        res = self.q(self.chair, '''mutation($b:ID!){ createResolution(data:{boardId:$b, reference:"R-X", title:"T",
                     body:"B", method:"CIRCULAR"}){ id } }''', b=str(self.board.id))
        self.assertIn("errors", res)

    def test_duplicate_reference_gets_a_clear_message(self):
        self.draft(reference="RES/BRD/2026/001")
        res = self.q(self.chair, '''mutation($b:ID!){ createResolution(data:{boardId:$b, reference:" res/brd/2026/001 ",
                     title:"T", body:"B"}){ id } }''', b=str(self.board.id))
        self.assertIn("already used", res["errors"][0]["message"])

    def test_wd3_circular_closing_time_limit(self):
        cfg = SystemSettings.load()
        cfg.circular_resolution_max_days = 7
        cfg.save()
        r = self.draft(method="CIRCULAR")
        too_late = (timezone.now() + timedelta(days=8)).isoformat()
        res = self.q(self.chair, OPEN, id=str(r.id), c=too_late)
        self.assertIn("WD3", res["errors"][0]["message"])
        res = self.q(self.chair, OPEN, id=str(r.id))  # no closing time: defaults to the limit
        self.assertNotIn("errors", res, res)
        r.refresh_from_db()
        self.assertAlmostEqual((r.closes_at - r.opens_at).total_seconds(), 7 * 86400, delta=5)

    def test_closing_time_must_be_future(self):
        r = self.draft()
        res = self.q(self.chair, OPEN, id=str(r.id), c=(timezone.now() - timedelta(hours=1)).isoformat())
        self.assertIn("errors", res)

    def test_in_meeting_requires_meeting_on_create(self):
        res = self.q(self.chair, '''mutation($b:ID!){ createResolution(data:{boardId:$b, reference:"R-M", title:"T",
                     body:"B", method:"IN_MEETING"}){ id } }''', b=str(self.board.id))
        self.assertIn("errors", res)


class QuorumTest(ResolutionTestBase):
    """WD1: an in-meeting resolution passes only when quorum is confirmed."""

    def setUp(self):
        super().setUp()
        now = timezone.now()
        self.meeting = Meeting.objects.create(board=self.board, title="Q4", starts_at=now, ends_at=now + timedelta(hours=2))

    def run_vote(self):
        r = self.draft(method="IN_MEETING", meeting=self.meeting)
        services.open_voting(r, self.chair)
        for u in (self.chair, self.d1, self.d2):
            self.vote(r, u, "FOR")
        return r

    def test_not_passed_without_quorum(self):
        r = self.run_vote()
        res = self.q(self.chair, CLOSE, id=str(r.id))["data"]["closeVoting"]
        self.assertEqual(res["status"], "FAILED")
        self.assertTrue(res["tally"]["quorumBlocked"])
        self.assertIn("WD1", res["outcomeNote"])

    def test_passes_with_quorum(self):
        self.meeting.quorum_confirmed = True
        self.meeting.save()
        r = self.run_vote()
        self.assertEqual(self.q(self.chair, CLOSE, id=str(r.id))["data"]["closeVoting"]["status"], "PASSED")

    def test_setting_off_allows_pass(self):
        cfg = SystemSettings.load()
        cfg.in_meeting_vote_requires_quorum = False
        cfg.save()
        r = self.run_vote()
        self.assertEqual(self.q(self.chair, CLOSE, id=str(r.id))["data"]["closeVoting"]["status"], "PASSED")


class EligibilitySnapshotTest(ResolutionTestBase):
    """M06-R1 / W5 step 4: voters fixed when voting opens; recused excluded."""

    def test_snapshot_and_recusal(self):
        now = timezone.now()
        meeting = Meeting.objects.create(board=self.board, title="Q4", starts_at=now, ends_at=now + timedelta(hours=2))
        item = AgendaItem.objects.create(meeting=meeting, title="Contract", order=1)
        item.recused_users.add(self.d2)
        r = self.draft(meeting=meeting, agenda_item=item)
        services.open_voting(r, self.chair)
        self.assertEqual(set(r.eligible_voters.all()), {self.chair, self.d1})
        # Joining mid-vote does not shift the base; leaving does not remove a voter.
        newcomer = self.user("new")
        self.seat(newcomer, "MEMBER")
        BoardMembership.objects.filter(user=self.d1).update(end_date=START)
        self.assertEqual(services.tally(r).eligible, 2)
        self.assertFalse(services.is_eligible(r, newcomer))
        self.assertTrue(services.is_eligible(r, self.d1))
        res = self.q(newcomer, CAST, r=str(r.id), c="FOR")
        self.assertIn("errors", res)
        res = self.q(self.d2, CAST, r=str(r.id), c="FOR")  # recused
        self.assertIn("errors", res)

    def test_open_notifies_eligible_and_close_notifies_all_members(self):
        r = self.draft()
        services.open_voting(r, self.chair)
        asked = set(Notification.objects.filter(title__startswith="Your vote is requested").values_list("user__email", flat=True))
        self.assertEqual(asked, {"chair@example.com", "d1@example.com", "d2@example.com"})
        services.close(r, actor=self.chair)
        told = set(Notification.objects.filter(title__startswith="Resolution ").values_list("user__email", flat=True))
        self.assertEqual(told, {"sec@example.com", "chair@example.com", "d1@example.com", "d2@example.com", "obs@example.com"})


class AutoCloseTest(ResolutionTestBase):
    """W5: OPEN resolutions past closes_at are closed by the scheduled task; WD3 lapse."""

    def test_task_closes_due_resolution(self):
        r = self.draft()
        services.open_voting(r, self.chair, closes_at=timezone.now() + timedelta(hours=1))
        for u in (self.chair, self.d1):
            self.vote(r, u, "FOR")
        self.assertEqual(close_due_resolutions(), 0)
        Resolution.objects.filter(pk=r.pk).update(closes_at=timezone.now() - timedelta(minutes=1))
        self.assertEqual(close_due_resolutions(), 1)
        r.refresh_from_db()
        self.assertEqual(r.status, "PASSED")
        self.assertIsNotNone(r.closed_at)
        entry = AuditLog.objects.filter(action="VOTING_CLOSED").get()
        self.assertIsNone(entry.actor)
        self.assertTrue(entry.metadata["automatic"])
        self.assertTrue(Notification.objects.filter(title=f"Resolution passed: {r.reference}").exists())

    def test_circular_lapses_after_max_days(self):
        r = self.draft(method="CIRCULAR")
        services.open_voting(r, self.chair)
        for u in (self.chair, self.d1, self.d2):
            self.vote(r, u, "FOR")
        # Legacy/edge case: no closing time and opened beyond the WD3 limit.
        Resolution.objects.filter(pk=r.pk).update(closes_at=None, opens_at=timezone.now() - timedelta(days=15))
        self.assertEqual(close_due_resolutions(), 1)
        r.refresh_from_db()
        self.assertEqual(r.status, "FAILED")
        self.assertTrue(r.outcome_note.startswith("Lapsed"))

    def test_manual_close_shares_logic(self):
        r = self.draft()
        services.open_voting(r, self.chair)
        self.vote(r, self.d1, "AGAINST")
        res = self.q(self.sec, CLOSE, id=str(r.id))
        self.assertEqual(res["data"]["closeVoting"]["status"], "FAILED", res)
        self.assertIn("errors", self.q(self.sec, CLOSE, id=str(r.id)))  # already closed


class SecretBallotTest(ResolutionTestBase):
    """M06-R8: nobody can see how an individual member voted."""

    def test_secret_ballot_hides_voter_comment_time_and_audit_actor(self):
        r = self.draft(secret_ballot=True)
        services.open_voting(r, self.chair)
        res = self.q(self.d1, CAST, r=str(r.id), c="AGAINST", m="My reasons")
        self.assertNotIn("errors", res, res)
        receipt = res["data"]["castVote"]["receiptHash"]
        entry = AuditLog.objects.get(action="VOTE_CAST")
        self.assertIsNone(entry.actor)
        self.assertEqual(entry.actor_email, "")
        self.assertEqual(entry.metadata, {"receipt": receipt, "secret_ballot": True})
        data = self.q(self.chair, "query($id:ID!){ resolution(id:$id){ votes{ voter{ id } comment castAt choice } myVote{ castAt } } }",
                      id=str(r.id))["data"]["resolution"]
        self.assertEqual(data["votes"], [{"voter": None, "comment": None, "castAt": None, "choice": "AGAINST"}])

    def test_open_ballot_records_voter(self):
        r = self.draft()
        services.open_voting(r, self.chair)
        self.q(self.d1, CAST, r=str(r.id), c="FOR", m="Fine")
        entry = AuditLog.objects.get(action="VOTE_CAST")
        self.assertEqual(entry.actor, self.d1)
        self.assertEqual(entry.metadata["choice"], "FOR")


class VisibilityAndPapersTest(ResolutionTestBase):
    def test_draft_visible_only_to_managers(self):
        r = self.draft()
        query = "query($id:ID!){ resolution(id:$id){ id } }"
        self.assertIn("errors", self.q(self.d1, query, id=str(r.id)))
        self.assertNotIn("errors", self.q(self.chair, query, id=str(r.id)))
        services.open_voting(r, self.chair)
        self.assertNotIn("errors", self.q(self.d1, query, id=str(r.id)))

    def test_supporting_papers_same_board_and_exposed(self):
        own = Document.objects.create(board=self.board, title="Paper")
        library = Document.objects.create(board=None, title="Group policy")
        foreign = Document.objects.create(board=self.other_board, title="Other board paper")
        create = '''mutation($b:ID!,$ref:String!,$d:[ID!]){ createResolution(data:{boardId:$b, reference:$ref, title:"T",
                    body:"B", supportingDocumentIds:$d}){ id supportingDocuments{ title } } }'''
        res = self.q(self.chair, create, b=str(self.board.id), ref="R-1", d=[str(foreign.id)])
        self.assertIn("errors", res)
        res = self.q(self.chair, create, b=str(self.board.id), ref="R-2", d=[str(own.id), str(library.id)])
        self.assertNotIn("errors", res, res)
        titles = {d["title"] for d in res["data"]["createResolution"]["supportingDocuments"]}
        self.assertEqual(titles, {"Paper", "Group policy"})

    def test_meeting_must_belong_to_board(self):
        now = timezone.now()
        meeting = Meeting.objects.create(board=self.other_board, title="ARC", starts_at=now, ends_at=now)
        res = self.q(self.chair, '''mutation($b:ID!,$m:ID!){ createResolution(data:{boardId:$b, reference:"R-9", title:"T",
                     body:"B", meetingId:$m}){ id } }''', b=str(self.board.id), m=str(meeting.id))
        self.assertIn("errors", res)
