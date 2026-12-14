"""Meetings (M03, W2) and minutes (M05, W6) business rules, exercised through the GraphQL API."""
import datetime
import json
from datetime import timedelta

from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User, UserDesignation
from apps.accounts.sessions import start_session
from apps.approvals import registry
from apps.approvals import services as approvals
from apps.audit.models import AuditLog
from apps.core.errors import PermissionDenied
from apps.documents.models import Document
from apps.core.models import SystemSettings
from apps.entities.models import Board, BoardMembership, Entity
from apps.meetings.models import AgendaItem, Attendance, Meeting, Minutes, MinutesVersion
from apps.notifications.models import Notification

PW = "S3cure-pass-123"
LONG_AGO = datetime.date(2020, 1, 1)

UPDATE = "mutation($id:ID!,$d:MeetingUpdateInput!){ updateMeeting(id:$id,data:$d){ status startsAt endsAt } }"
PUBLISH = "mutation($id:ID!,$r:String){ publishBoardPack(meetingId:$id, reason:$r){ status latePublicationReason } }"
SAVE_MIN = "mutation($id:ID!,$c:String!){ saveMinutes(meetingId:$id, content:$c){ version status } }"
SET_MIN = "mutation($id:ID!,$s:String!){ setMinutesStatus(meetingId:$id, status:$s){ status approvedAt contentSha256 } }"
DETAIL = """query($id:ID!){ meeting(id:$id){ status canManage nextStatuses
    agenda{ title children{ title } } minutes{ status nextStatuses canEdit versions{ version } } } }"""


@override_settings(MFA_REQUIRED=False)
class MeetingTestBase(TestCase):
    def setUp(self):
        self.entity = Entity.objects.create(name="Acentria Insurance Brokers Ltd", entity_type="HOLDING")
        self.board = Board.objects.create(entity=self.entity, name="Main Board", quorum_percent=50)
        mk = lambda key, role="DIRECTOR": User.objects.create_user(  # noqa: E731
            f"{key}@example.com", PW, first_name=key.title(), last_name="Test", role=role)
        self.sec = mk("sec", "COMPANY_SECRETARY")
        self.chair = mk("chair")
        self.d1 = mk("dirone")
        self.d2 = mk("dirtwo")
        self.observer = mk("observer")
        self.former = mk("former")
        self.future = mk("future")
        seat = lambda u, pos, voting=True, start=LONG_AGO, end=None: BoardMembership.objects.create(  # noqa: E731
            board=self.board, user=u, position=pos, is_voting=voting, start_date=start, end_date=end)
        seat(self.sec, "SECRETARY", voting=False)
        seat(self.chair, "CHAIR")
        seat(self.d1, "MEMBER")
        seat(self.d2, "MEMBER")
        seat(self.observer, "INVITEE", voting=False)
        today = timezone.localdate()
        seat(self.former, "MEMBER", end=today - timedelta(days=1))
        seat(self.future, "MEMBER", start=today + timedelta(days=10))
        self._tokens = {}

    def token(self, user):
        if user.pk not in self._tokens:
            self._tokens[user.pk] = start_session(user).access_token
        return self._tokens[user.pk]

    def gql(self, query, variables=None, user=None):
        headers = {"HTTP_AUTHORIZATION": f"Bearer {self.token(user)}"} if user else {}
        return self.client.post("/graphql/", json.dumps({"query": query, "variables": variables or {}}),
                                content_type="application/json", **headers).json()

    def ok(self, query, variables=None, user=None):
        r = self.gql(query, variables, user)
        self.assertNotIn("errors", r, r)
        return r["data"]

    def err(self, query, variables=None, user=None) -> str:
        r = self.gql(query, variables, user)
        self.assertIn("errors", r, r)
        return r["errors"][0]["message"]

    def meeting(self, status=Meeting.Status.SCHEDULED, days_ahead=30, **kw):
        start = timezone.now() + timedelta(days=days_ahead)
        return Meeting.objects.create(board=self.board, title="Q4 Board", status=status, starts_at=start,
                                      ends_at=start + timedelta(hours=3), created_by=self.sec, **kw)


class MeetingLifecycleTest(MeetingTestBase):
    def test_create_invites_current_seats_only(self):
        start = timezone.now() + timedelta(days=30)
        d = self.ok("""mutation($b:ID!,$s:DateTime!,$e:DateTime!){ createMeeting(data:{boardId:$b,title:"Q1",
                startsAt:$s, endsAt:$e}){ attendance{ user{ email } } } }""",
                    {"b": str(self.board.id), "s": start.isoformat(), "e": (start + timedelta(hours=2)).isoformat()}, self.sec)
        emails = {a["user"]["email"] for a in d["createMeeting"]["attendance"]}
        self.assertEqual(emails, {f"{k}@example.com" for k in ("sec", "chair", "dirone", "dirtwo", "observer")})

    def test_status_follows_w2(self):
        m = self.meeting(status=Meeting.Status.DRAFT)
        # Draft cannot jump to in progress, nor be "published" by an edit.
        self.assertIn("cannot move", self.err(UPDATE, {"id": str(m.id), "d": {"status": "IN_PROGRESS"}}, self.sec))
        self.assertIn("Publish the board pack", self.err(UPDATE, {"id": str(m.id), "d": {"status": "PACK_PUBLISHED"}}, self.sec))
        self.assertIn("approves its minutes", self.err(UPDATE, {"id": str(m.id), "d": {"status": "MINUTES_APPROVED"}}, self.sec))
        self.assertEqual(self.ok(UPDATE, {"id": str(m.id), "d": {"status": "SCHEDULED"}}, self.sec)["updateMeeting"]["status"], "SCHEDULED")
        self.assertEqual(self.ok(DETAIL, {"id": str(m.id)}, self.sec)["meeting"]["nextStatuses"], ["CANCELLED"])
        m.status = Meeting.Status.PACK_PUBLISHED
        m.save()
        self.ok(UPDATE, {"id": str(m.id), "d": {"status": "IN_PROGRESS"}}, self.sec)
        self.assertIn("cannot move", self.err(UPDATE, {"id": str(m.id), "d": {"status": "CANCELLED"}}, self.sec))
        self.ok(UPDATE, {"id": str(m.id), "d": {"status": "CONCLUDED"}}, self.sec)
        self.assertIn("cannot move", self.err(UPDATE, {"id": str(m.id), "d": {"status": "SCHEDULED"}}, self.sec))

    def test_cancelled_meeting_is_frozen(self):
        m = self.meeting()
        self.ok(UPDATE, {"id": str(m.id), "d": {"status": "CANCELLED"}}, self.sec)
        self.assertIn("can no longer be changed", self.err(UPDATE, {"id": str(m.id), "d": {"title": "X"}}, self.sec))

    def test_only_managers_update(self):
        m = self.meeting()
        self.err(UPDATE, {"id": str(m.id), "d": {"status": "CANCELLED"}}, self.d1)

    def test_update_end_after_start(self):
        m = self.meeting()
        msg = self.err(UPDATE, {"id": str(m.id), "d": {"endsAt": (m.starts_at - timedelta(minutes=1)).isoformat()}}, self.sec)
        self.assertIn("end after it starts", msg)
        msg = self.err(UPDATE, {"id": str(m.id), "d": {"startsAt": (m.ends_at + timedelta(hours=1)).isoformat()}}, self.sec)
        self.assertIn("end after it starts", msg)

    def test_date_time_or_status_change_notifies_voting_members_and_secretary(self):
        m = self.meeting()
        self.ok(UPDATE, {"id": str(m.id), "d": {"endsAt": (m.ends_at + timedelta(hours=1)).isoformat()}}, self.sec)
        notified = set(Notification.objects.filter(kind="MEETING").values_list("user__email", flat=True))
        self.assertEqual(notified, {f"{k}@example.com" for k in ("sec", "chair", "dirone", "dirtwo")})
        Notification.objects.all().delete()
        self.ok(UPDATE, {"id": str(m.id), "d": {"location": "Boardroom 2"}}, self.sec)
        self.assertFalse(Notification.objects.exists())
        self.ok(UPDATE, {"id": str(m.id), "d": {"status": "CANCELLED"}}, self.sec)
        self.assertEqual(Notification.objects.filter(kind="MEETING").count(), 4)
        log = AuditLog.objects.filter(action="MEETING_UPDATED").order_by("-id").first()
        self.assertEqual(log.metadata["old_status"], "SCHEDULED")


class PackBase(MeetingTestBase):
    def setUp(self):
        super().setUp()
        self.settings = SystemSettings.load()

    def with_item(self, m):
        AgendaItem.objects.create(meeting=m, title="Opening", order=0)
        return m

    def submit(self, m, reason=None, user=None):
        return self.ok(PUBLISH, {"id": str(m.id), "r": reason}, user or self.sec)["publishBoardPack"]

    def approve(self, m, checker=None):
        req = approvals.pending_request_for(m, "MC8_PUBLISH_PACK")
        self.assertIsNotNone(req)
        return approvals.approve(checker or self.chair, req.pk)


class PackPublicationTest(PackBase):
    """W3 / MC8: the secretary submits the pack; it is published when the chair approves."""

    def test_only_from_scheduled(self):
        for status in ("DRAFT", "CANCELLED", "CONCLUDED", "MINUTES_APPROVED", "IN_PROGRESS", "PACK_PUBLISHED"):
            m = self.with_item(self.meeting(status=status))
            self.err(PUBLISH, {"id": str(m.id)}, self.sec)
        m = self.with_item(self.meeting())
        self.assertEqual(self.submit(m)["status"], "SCHEDULED")
        self.approve(m)
        m.refresh_from_db()
        self.assertEqual(m.status, "PACK_PUBLISHED")

    def test_needs_agenda(self):
        self.assertIn("agenda item", self.err(PUBLISH, {"id": str(self.meeting().id)}, self.sec))

    def test_late_blocked(self):
        self.settings.late_pack_policy = "BLOCK"
        self.settings.save()
        m = self.with_item(self.meeting(days_ahead=3))
        self.assertIn("at least 7 days", self.err(PUBLISH, {"id": str(m.id), "r": "Urgent"}, self.sec))
        self.assertIsNone(approvals.pending_request_for(m))

    def test_late_allowed_with_reason(self):
        self.settings.late_pack_policy = "ALLOW_WITH_REASON"
        self.settings.save()
        m = self.with_item(self.meeting(days_ahead=3))
        self.assertIn("reason", self.err(PUBLISH, {"id": str(m.id), "r": "  "}, self.sec))
        self.submit(m, "Regulator letter arrived late")
        req, _ = self.approve(m)
        self.assertEqual(req.status, "APPROVED")
        m.refresh_from_db()
        self.assertEqual(m.late_publication_reason, "Regulator letter arrived late")
        log = AuditLog.objects.get(action="BOARD_PACK_PUBLISHED")
        self.assertEqual(log.metadata["reason"], "Regulator letter arrived late")
        self.assertTrue(log.metadata["late"])
        self.assertEqual((log.actor, log.metadata["maker"], log.metadata["rule"]), (self.chair, "sec@example.com", "MC8"))

    def test_on_time_needs_no_reason(self):
        self.settings.late_pack_policy = "BLOCK"
        self.settings.pack_notice_days = 10
        self.settings.save()
        m = self.with_item(self.meeting(days_ahead=11))
        self.submit(m, "ignored")
        self.approve(m)
        m.refresh_from_db()
        self.assertEqual((m.status, m.late_publication_reason), ("PACK_PUBLISHED", ""))


class PackMakerCheckerTest(PackBase):
    """MC8 rules: maker != checker, apply-time checks, fallback routing, the meeting page state."""

    STATE = "query($id:ID!){ meeting(id:$id){ status canPublishPack packApproval{ id rule actionTitle } } }"

    def test_nothing_published_until_chair_approves(self):
        m = self.with_item(self.meeting())
        Document.objects.create(board=self.board, meeting=m, agenda_item=m.agenda_items.first(), title="Q4 accounts")
        self.submit(m, "Pack ready")
        m.refresh_from_db()
        self.assertIsNone(m.pack_published_at)
        self.assertFalse(Notification.objects.filter(kind="BOARD_PACK").exists())
        state = self.ok(self.STATE, {"id": str(m.id)}, self.sec)["meeting"]
        self.assertEqual((state["canPublishPack"], state["packApproval"]["rule"]), (False, "MC8"))
        self.assertIsNone(self.ok(self.STATE, {"id": str(m.id)}, self.d1)["meeting"]["packApproval"])
        req = approvals.pending_request_for(m)
        # The papers go with the request; the checker sees the agenda.
        self.assertEqual([d.title for d in req.supporting_documents.all()], ["Q4 accounts"])
        rows = dict((label, new) for label, _old, new in registry.get(req.action).describe(req))
        self.assertIn("Opening", rows["Agenda item 1"])
        self.assertIn("1 paper", rows["Agenda item 1"])
        # Only the chair checks; a member cannot, and the maker cannot.
        self.assertEqual(list(approvals.checkers_for(req)), [self.chair])
        with self.assertRaises(PermissionDenied):
            approvals.approve(self.d1, req.pk)
        with self.assertRaises(PermissionDenied):
            approvals.approve(self.sec, req.pk)
        approvals.approve(self.chair, req.pk)
        m.refresh_from_db()
        self.assertEqual(m.status, "PACK_PUBLISHED")
        self.assertTrue(Notification.objects.filter(kind="BOARD_PACK", user=self.d1).exists())

    def test_agenda_change_after_submission_needs_resubmission(self):
        m = self.with_item(self.meeting())
        self.submit(m)
        AgendaItem.objects.create(meeting=m, title="Late item", order=1)
        req, _ = self.approve(m)
        self.assertEqual(req.status, "SUPERSEDED")
        m.refresh_from_db()
        self.assertEqual(m.status, "SCHEDULED")

    def test_late_at_approval_under_block_fails(self):
        self.settings.late_pack_policy = "BLOCK"
        self.settings.save()
        m = self.with_item(self.meeting(days_ahead=10))
        self.submit(m)
        self.settings.pack_notice_days = 14  # the meeting is now inside the notice period
        self.settings.save()
        req, _ = self.approve(m)
        self.assertEqual(req.status, "FAILED")
        self.assertIn("at least 14 days", req.decision_reason)
        m.refresh_from_db()
        self.assertEqual(m.status, "SCHEDULED")

    def test_late_at_approval_without_reason_fails_under_allow(self):
        self.settings.late_pack_policy = "ALLOW_WITH_REASON"
        self.settings.save()
        m = self.with_item(self.meeting(days_ahead=10))
        self.submit(m)
        self.settings.pack_notice_days = 14
        self.settings.save()
        req, _ = self.approve(m)
        self.assertEqual(req.status, "FAILED")
        self.assertIn("reason", req.decision_reason)

    def test_chair_as_maker_routes_to_group_company_secretary(self):
        gcs = User.objects.create_user("gcs@example.com", PW, first_name="Group", last_name="Cosec", role="COMPANY_SECRETARY")
        ceo = User.objects.create_user("ceo@example.com", PW, first_name="Group", last_name="Ceo", role="EXECUTIVE")
        UserDesignation.objects.create(user=gcs, code="GROUP_COMPANY_SECRETARY")
        UserDesignation.objects.create(user=ceo, code="GROUP_CEO")
        m = self.with_item(self.meeting())
        self.submit(m, "Chair assembled it", user=self.chair)
        req = approvals.pending_request_for(m)
        self.assertTrue(approvals.is_fallback_routed(req))
        self.assertEqual(list(approvals.checkers_for(req)), [gcs])
        with self.assertRaises(PermissionDenied):
            approvals.approve(self.chair, req.pk)
        approvals.approve(gcs, req.pk)
        m.refresh_from_db()
        self.assertEqual(m.status, "PACK_PUBLISHED")

    def test_no_chair_routes_to_fallback(self):
        BoardMembership.objects.filter(user=self.chair).update(end_date=LONG_AGO)
        ceo = User.objects.create_user("ceo@example.com", PW, role="EXECUTIVE")
        UserDesignation.objects.create(user=ceo, code="GROUP_CEO")
        m = self.with_item(self.meeting())
        self.submit(m)
        self.assertEqual(list(approvals.checkers_for(approvals.pending_request_for(m))), [ceo])


class AgendaTest(MeetingTestBase):
    def setUp(self):
        super().setUp()
        self.m = self.meeting(status=Meeting.Status.PACK_PUBLISHED, pack_published_at=timezone.now())
        self.open = AgendaItem.objects.create(meeting=self.m, title="Open item", order=0)
        self.secret = AgendaItem.objects.create(meeting=self.m, title="Secret item", order=1, is_confidential=True)
        self.conflicted = AgendaItem.objects.create(meeting=self.m, title="Conflicted item", order=2)
        self.conflicted.recused_users.add(self.d1)
        AgendaItem.objects.create(meeting=self.m, parent=self.open, title="Secret child", is_confidential=True)
        AgendaItem.objects.create(meeting=self.m, parent=self.open, title="Open child")

    def titles(self, user):
        d = self.ok(DETAIL, {"id": str(self.m.id)}, user)["meeting"]["agenda"]
        return [i["title"] for i in d], [c["title"] for i in d for c in i["children"]]

    def test_manager_sees_everything(self):
        top, children = self.titles(self.sec)
        self.assertEqual(top, ["Open item", "Secret item", "Conflicted item"])
        self.assertEqual(sorted(children), ["Open child", "Secret child"])

    def test_recused_member_does_not_see_item(self):
        top, _ = self.titles(self.d1)
        self.assertEqual(top, ["Open item", "Secret item"])
        top, _ = self.titles(self.d2)
        self.assertEqual(top, ["Open item", "Secret item", "Conflicted item"])

    def test_non_voting_attendee_does_not_see_confidential(self):
        top, children = self.titles(self.observer)
        self.assertEqual(top, ["Open item", "Conflicted item"])
        self.assertEqual(children, ["Open child"])

    def test_reorder_is_audited(self):
        # Before publication (afterwards the agenda is fixed, see test_agenda_fixed_after_publication).
        self.m.status, self.m.pack_published_at = Meeting.Status.SCHEDULED, None
        self.m.save(update_fields=["status", "pack_published_at"])
        ids = [str(self.conflicted.id), str(self.secret.id), str(self.open.id)]
        self.ok("mutation($m:ID!,$ids:[ID!]!){ reorderAgenda(meetingId:$m, orderedIds:$ids){ id } }",
                {"m": str(self.m.id), "ids": ids}, self.sec)
        self.assertEqual(AuditLog.objects.get(action="AGENDA_REORDERED").metadata["order"], ids)

    def test_no_deletion_after_publication(self):
        q = "mutation($id:ID!){ deleteAgendaItem(id:$id) }"
        self.assertIn("kept on record", self.err(q, {"id": str(self.conflicted.id)}, self.sec))
        self.assertTrue(AgendaItem.objects.filter(pk=self.conflicted.pk).exists())
        draft = self.meeting(status=Meeting.Status.SCHEDULED)
        parent = AgendaItem.objects.create(meeting=draft, title="Parent")
        AgendaItem.objects.create(meeting=draft, parent=parent, title="Child")
        self.assertIn("sub-items", self.err(q, {"id": str(parent.id)}, self.sec))
        lone = AgendaItem.objects.create(meeting=draft, title="Unused")
        self.assertTrue(self.ok(q, {"id": str(lone.id)}, self.sec)["deleteAgendaItem"])
        self.assertTrue(AuditLog.objects.filter(action="AGENDA_ITEM_DELETED").exists())


    def test_agenda_fixed_after_publication(self):
        """MC8: the chair approved the agenda with the pack, so nobody may change it afterwards."""
        upsert = 'mutation($m:ID!,$id:ID){ upsertAgendaItem(id:$id, data:{meetingId:$m, title:"Changed"}){ id } }'
        self.assertIn("before the board pack is published", self.err(upsert, {"m": str(self.m.id), "id": str(self.open.id)}, self.sec))
        self.assertIn("before the board pack is published", self.err(upsert, {"m": str(self.m.id)}, self.sec))
        reorder = "mutation($m:ID!,$ids:[ID!]!){ reorderAgenda(meetingId:$m, orderedIds:$ids){ id } }"
        self.assertIn("before the board pack is published",
                      self.err(reorder, {"m": str(self.m.id), "ids": [str(self.conflicted.id), str(self.open.id)]}, self.sec))
        self.open.refresh_from_db()
        self.assertEqual((self.open.title, self.open.order), ("Open item", 0))
        flags = "query($id:ID!){ meeting(id:$id){ canEditAgenda } }"
        self.assertFalse(self.ok(flags, {"id": str(self.m.id)}, self.sec)["meeting"]["canEditAgenda"])
        draft = self.meeting(status=Meeting.Status.SCHEDULED)
        self.assertTrue(self.ok(flags, {"id": str(draft.id)}, self.sec)["meeting"]["canEditAgenda"])
        self.assertFalse(self.ok(flags, {"id": str(draft.id)}, self.d1)["meeting"]["canEditAgenda"])

    def test_sub_item_parent_must_be_in_same_meeting(self):
        draft = self.meeting(status=Meeting.Status.SCHEDULED)
        q = 'mutation($m:ID!,$p:ID){ upsertAgendaItem(data:{meetingId:$m, title:"Child", parentId:$p}){ id } }'
        self.assertIn("same meeting", self.err(q, {"m": str(draft.id), "p": str(self.open.id)}, self.sec))
        top = AgendaItem.objects.create(meeting=draft, title="Top")
        self.ok(q, {"m": str(draft.id), "p": str(top.id)}, self.sec)

class AttendanceTest(MeetingTestBase):
    def test_missing_rows_created_and_quorum_counts_voters(self):
        m = self.meeting(status=Meeting.Status.IN_PROGRESS)  # created directly: no invitation rows
        outsider = User.objects.create_user("guest@example.com", PW, first_name="G", last_name="Uest", role="EXECUTIVE")
        q = "mutation($m:ID!,$p:[ID!]!){ recordAttendance(meetingId:$m, presentUserIds:$p){ quorumConfirmed } }"
        d = self.ok(q, {"m": str(m.id), "p": [str(self.chair.id), str(self.sec.id), str(outsider.id)]}, self.sec)
        self.assertFalse(d["recordAttendance"]["quorumConfirmed"])  # 1 of 3 voting members
        self.assertEqual(Attendance.objects.filter(meeting=m, attended=True).count(), 3)
        self.assertTrue(Attendance.objects.get(meeting=m, user=outsider).is_guest)
        d = self.ok(q, {"m": str(m.id), "p": [str(self.chair.id), str(self.d1.id)]}, self.sec)
        self.assertTrue(d["recordAttendance"]["quorumConfirmed"])  # 2 of 3
        self.assertFalse(Attendance.objects.get(meeting=m, user=outsider).attended)
        self.assertEqual(Attendance.objects.filter(meeting=m, user=self.chair).count(), 1)

    def test_recorded_only_at_or_after_the_meeting(self):
        q = "mutation($m:ID!,$p:[ID!]!){ recordAttendance(meetingId:$m, presentUserIds:$p){ quorumConfirmed } }"
        for status in (Meeting.Status.SCHEDULED, Meeting.Status.PACK_PUBLISHED, Meeting.Status.MINUTES_APPROVED, Meeting.Status.CANCELLED):
            m = self.meeting(status=status)
            self.assertIn("in progress", self.err(q, {"m": str(m.id), "p": [str(self.chair.id)]}, self.sec))
            self.assertFalse(Attendance.objects.filter(meeting=m, attended=True).exists())
        m = self.meeting(status=Meeting.Status.CONCLUDED, days_ahead=-1)
        self.ok(q, {"m": str(m.id), "p": [str(self.chair.id)]}, self.sec)


class ActionItemTest(MeetingTestBase):
    Q = """mutation($m:ID!,$o:ID!,$a:ID){ createActionItem(data:{meetingId:$m, title:"Send the IRA return",
           ownerId:$o, dueDate:"2030-02-01", agendaItemId:$a}){ id owner{ email } } }"""

    def setUp(self):
        super().setUp()
        self.m = self.meeting(status=Meeting.Status.CONCLUDED, days_ahead=-1)
        self.item = AgendaItem.objects.create(meeting=self.m, title="Regulatory returns")

    def test_owner_must_be_seated_or_on_the_attendance_list(self):
        d = self.ok(self.Q, {"m": str(self.m.id), "o": str(self.d1.id), "a": str(self.item.id)}, self.sec)
        self.assertEqual(d["createActionItem"]["owner"]["email"], "dirone@example.com")
        self.assertTrue(Notification.objects.filter(user=self.d1, kind="ACTION_ITEM").exists())
        outsider = User.objects.create_user("cfo@example.com", PW, first_name="C", last_name="Fo", role="EXECUTIVE")
        for owner in (outsider, self.former):
            self.assertIn("seat on this board", self.err(self.Q, {"m": str(self.m.id), "o": str(owner.id)}, self.sec))
        # A guest who attended may own an action.
        Attendance.objects.create(meeting=self.m, user=outsider, is_guest=True, attended=True)
        self.ok(self.Q, {"m": str(self.m.id), "o": str(outsider.id)}, self.sec)

    def test_agenda_item_from_another_meeting_or_cancelled_meeting_refused(self):
        other = AgendaItem.objects.create(meeting=self.meeting(), title="Elsewhere")
        self.assertIn("belong to this meeting",
                      self.err(self.Q, {"m": str(self.m.id), "o": str(self.d1.id), "a": str(other.id)}, self.sec))
        cancelled = self.meeting(status=Meeting.Status.CANCELLED)
        self.assertIn("cancelled", self.err(self.Q, {"m": str(cancelled.id), "o": str(self.d1.id)}, self.sec))

    def test_only_board_managers_create(self):
        self.assertIn("errors", self.gql(self.Q, {"m": str(self.m.id), "o": str(self.d2.id)}, self.d1))

class MinutesTest(MeetingTestBase):
    def setUp(self):
        super().setUp()
        self.m = self.meeting(status=Meeting.Status.CONCLUDED, days_ahead=-2)
        self.mid = str(self.m.id)

    def route(self, *statuses, user=None):
        for s in statuses:
            self.ok(SET_MIN, {"id": self.mid, "s": s}, user or self.sec)

    def test_graph_enforced(self):
        self.ok(SAVE_MIN, {"id": self.mid, "c": "v1"}, self.sec)
        self.assertIn("cannot move", self.err(SET_MIN, {"id": self.mid, "s": "CIRCULATED"}, self.sec))
        self.route("CHAIR_REVIEW", "DRAFT", "CHAIR_REVIEW", "CIRCULATED", "DRAFT", "CHAIR_REVIEW", "CIRCULATED")
        self.assertIn("cannot move", self.err(SET_MIN, {"id": self.mid, "s": "CHAIR_REVIEW"}, self.sec))

    def test_text_changes_only_in_draft_and_versions_kept(self):
        self.ok(SAVE_MIN, {"id": self.mid, "c": "v1"}, self.sec)
        self.ok(SAVE_MIN, {"id": self.mid, "c": "v2"}, self.sec)
        self.route("CHAIR_REVIEW")
        self.assertIn("Return the minutes to draft", self.err(SAVE_MIN, {"id": self.mid, "c": "v3"}, self.sec))
        mins = Minutes.objects.get(meeting=self.m)
        self.assertEqual(list(mins.versions.order_by("version").values_list("version", "content")), [(1, "v1"), (2, "v2")])
        self.assertEqual(mins.drafted_by, self.sec)

    def test_legacy_minutes_keep_previous_text(self):
        mins = Minutes.objects.create(meeting=self.m, content="seeded", version=2, created_by=self.sec, drafted_by=self.sec)
        self.ok(SAVE_MIN, {"id": self.mid, "c": "edited"}, self.sec)
        self.assertEqual(list(mins.versions.order_by("version").values_list("version", "content")),
                         [(2, "seeded"), (3, "edited")])

    def test_chair_approves_not_the_drafter(self):
        self.ok(SAVE_MIN, {"id": self.mid, "c": "minutes"}, self.sec)
        self.route("CHAIR_REVIEW", "CIRCULATED")
        self.assertIn("Only the chair", self.err(SET_MIN, {"id": self.mid, "s": "APPROVED"}, self.sec))
        self.err(SET_MIN, {"id": self.mid, "s": "APPROVED"}, self.d1)
        self.assertEqual(self.ok(DETAIL, {"id": self.mid}, self.chair)["meeting"]["minutes"]["nextStatuses"], ["DRAFT", "APPROVED"])
        d = self.ok(SET_MIN, {"id": self.mid, "s": "APPROVED"}, self.chair)["setMinutesStatus"]
        self.assertEqual(d["status"], "APPROVED")
        self.assertEqual(len(d["contentSha256"]), 64)
        self.m.refresh_from_db()
        self.assertEqual(self.m.status, "MINUTES_APPROVED")
        self.assertIn("locked", self.err(SET_MIN, {"id": self.mid, "s": "DRAFT"}, self.sec))
        self.assertIn("locked", self.err(SAVE_MIN, {"id": self.mid, "c": "x"}, self.sec))

    def test_chair_who_drafted_cannot_approve(self):
        self.ok(SAVE_MIN, {"id": self.mid, "c": "secretary draft"}, self.sec)
        self.ok(SAVE_MIN, {"id": self.mid, "c": "chair rewrite"}, self.chair)
        self.route("CHAIR_REVIEW", "CIRCULATED")
        self.assertIn("MC5", self.err(SET_MIN, {"id": self.mid, "s": "APPROVED"}, self.chair))
        self.assertNotIn("APPROVED", self.ok(DETAIL, {"id": self.mid}, self.chair)["meeting"]["minutes"]["nextStatuses"])

    def test_approval_needs_concluded_meeting(self):
        self.m.status = Meeting.Status.IN_PROGRESS
        self.m.save()
        self.ok(SAVE_MIN, {"id": self.mid, "c": "minutes"}, self.sec)
        self.route("CHAIR_REVIEW", "CIRCULATED")
        self.assertIn("concluded", self.err(SET_MIN, {"id": self.mid, "s": "APPROVED"}, self.chair))

    def test_send_to_chair_notifies_chair(self):
        self.ok(SAVE_MIN, {"id": self.mid, "c": "minutes"}, self.sec)
        self.route("CHAIR_REVIEW")
        self.assertEqual(list(Notification.objects.filter(kind="MINUTES").values_list("user__email", flat=True)),
                         ["chair@example.com"])
        self.assertEqual(AuditLog.objects.get(action="MINUTES_CHAIR_REVIEW").metadata["from"], "DRAFT")

    def test_visibility_drafts_for_managers_only(self):
        self.ok(SAVE_MIN, {"id": self.mid, "c": "minutes"}, self.sec)
        self.assertIsNone(self.ok(DETAIL, {"id": self.mid}, self.d1)["meeting"]["minutes"])
        self.route("CHAIR_REVIEW")
        self.assertIsNone(self.ok(DETAIL, {"id": self.mid}, self.d1)["meeting"]["minutes"])
        self.assertEqual(self.ok(DETAIL, {"id": self.mid}, self.chair)["meeting"]["minutes"]["status"], "CHAIR_REVIEW")
        self.route("CIRCULATED")
        mins = self.ok(DETAIL, {"id": self.mid}, self.d1)["meeting"]["minutes"]
        self.assertEqual(mins["status"], "CIRCULATED")
        self.assertEqual(mins["nextStatuses"], [])
        self.assertEqual(mins["versions"], [])
        self.assertFalse(mins["canEdit"])
        self.assertEqual(len(self.ok(DETAIL, {"id": self.mid}, self.sec)["meeting"]["minutes"]["versions"]), 1)
        self.assertEqual(MinutesVersion.objects.count(), 1)


SUBMIT_MIN = "mutation($id:ID!,$r:String!){ submitMinutesForApproval(meetingId:$id, reason:$r){ status pendingApproval{ id rule } } }"
MIN_STATE = "query($id:ID!){ meeting(id:$id){ minutes{ status nextStatuses needsEscalatedApproval pendingApproval{ id } } } }"


class MinutesEscalationTest(MeetingTestBase):
    """MC5 with MC-R7: minutes the only chair wrote go to the Group Company Secretary (or Group CEO)."""

    def setUp(self):
        super().setUp()
        self.m = self.meeting(status=Meeting.Status.CONCLUDED, days_ahead=-2)
        self.mid = str(self.m.id)
        self.gcs = User.objects.create_user("gcs@example.com", PW, first_name="Group", last_name="Cosec",
                                            role="COMPANY_SECRETARY")
        self.ceo = User.objects.create_user("ceo@example.com", PW, first_name="Group", last_name="Ceo", role="EXECUTIVE")
        UserDesignation.objects.create(user=self.gcs, code="GROUP_COMPANY_SECRETARY")
        UserDesignation.objects.create(user=self.ceo, code="GROUP_CEO")

    def circulate(self, *writers):
        for i, w in enumerate(writers or (self.sec,)):
            self.ok(SAVE_MIN, {"id": self.mid, "c": f"text {i}"}, w)
        for s in ("CHAIR_REVIEW", "CIRCULATED"):
            self.ok(SET_MIN, {"id": self.mid, "s": s}, self.sec)
        return Minutes.objects.get(meeting=self.m)

    def test_chair_can_approve_directly_so_no_escalation(self):
        self.circulate()
        state = self.ok(MIN_STATE, {"id": self.mid}, self.sec)["meeting"]["minutes"]
        self.assertFalse(state["needsEscalatedApproval"])
        self.assertIn("directly", self.err(SUBMIT_MIN, {"id": self.mid, "r": "x"}, self.sec))

    def test_chair_who_edited_routes_to_gcs(self):
        minutes = self.circulate(self.sec, self.chair)
        self.assertTrue(self.ok(MIN_STATE, {"id": self.mid}, self.sec)["meeting"]["minutes"]["needsEscalatedApproval"])
        d = self.ok(SUBMIT_MIN, {"id": self.mid, "r": "Chair rewrote section 4"}, self.sec)["submitMinutesForApproval"]
        self.assertEqual((d["status"], d["pendingApproval"]["rule"]), ("CIRCULATED", "MC5"))
        req = approvals.pending_request_for(minutes)
        self.assertEqual(list(approvals.checkers_for(req)), [self.gcs])
        for person in (self.chair, self.sec):  # writers and the maker never check (MC-R1)
            with self.assertRaises(PermissionDenied):
                approvals.approve(person, req.pk)
        approvals.approve(self.gcs, req.pk, "Adopted at the March meeting")
        minutes.refresh_from_db()
        self.m.refresh_from_db()
        self.assertEqual((minutes.status, minutes.approved_by, self.m.status), ("APPROVED", self.gcs, "MINUTES_APPROVED"))
        self.assertEqual(len(minutes.content_sha256), 64)
        log = AuditLog.objects.get(action="MINUTES_APPROVED")
        self.assertEqual((log.actor, log.metadata["rule"], log.metadata["escalated"]), (self.gcs, "MC5", True))

    def test_gcs_who_wrote_routes_to_group_ceo(self):
        BoardMembership.objects.create(board=self.board, user=self.gcs, position="SECRETARY", is_voting=False,
                                       start_date=LONG_AGO)
        minutes = self.circulate(self.gcs, self.chair)
        self.ok(SUBMIT_MIN, {"id": self.mid, "r": "Chair edited"}, self.gcs)
        req = approvals.pending_request_for(minutes)
        self.assertEqual(list(approvals.checkers_for(req)), [self.ceo])

    def test_returned_to_draft_makes_request_stale(self):
        minutes = self.circulate(self.sec, self.chair)
        self.ok(SUBMIT_MIN, {"id": self.mid, "r": "Chair edited"}, self.sec)
        self.ok(SET_MIN, {"id": self.mid, "s": "DRAFT"}, self.sec)
        req, _ = approvals.approve(self.gcs, approvals.pending_request_for(minutes).pk)
        self.assertEqual(req.status, "SUPERSEDED")
        minutes.refresh_from_db()
        self.assertEqual(minutes.status, "DRAFT")

    def test_inbox_lists_minutes_for_the_chair(self):
        from apps.meetings.inbox import minutes_inbox

        self.ok(SAVE_MIN, {"id": self.mid, "c": "text"}, self.sec)
        self.ok(SET_MIN, {"id": self.mid, "s": "CHAIR_REVIEW"}, self.sec)
        self.assertEqual([i.kind for i in minutes_inbox(self.chair)], ["MINUTES_REVIEW"])
        self.assertEqual(minutes_inbox(self.d1), [])
        self.ok(SET_MIN, {"id": self.mid, "s": "CIRCULATED"}, self.sec)
        items = minutes_inbox(self.chair)
        self.assertEqual([(i.kind, i.link) for i in items], [("MC5", f"/meetings/{self.mid}")])
        self.assertIn("MC5", [i.kind for i in approvals.inbox_for(self.chair)])
        self.assertEqual([i.kind for i in minutes_inbox(None)], ["MC5"])
        # MC-R8: waiting too long is flagged once to the Group Company Secretary.
        later = timezone.now() + timedelta(days=30)
        self.assertGreaterEqual(approvals.escalate_overdue(now=later), 1)
        self.assertTrue(Notification.objects.filter(user=self.gcs, title__contains="Approve minutes").exists())

    def test_inbox_skips_minutes_the_chair_wrote(self):
        from apps.meetings.inbox import minutes_inbox

        self.circulate(self.sec, self.chair)
        self.assertEqual(minutes_inbox(self.chair), [])
        self.assertEqual(len(minutes_inbox(None)), 1)  # still escalated if nobody acts
        self.ok(SUBMIT_MIN, {"id": self.mid, "r": "Chair edited"}, self.sec)
        self.assertEqual(minutes_inbox(None), [])  # now an approval request, listed by the engine
