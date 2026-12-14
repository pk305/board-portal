"""Board and paper access follows seats (document 02 "User roles", M04)."""
import datetime

from django.test import TestCase

from apps.accounts.models import User
from apps.documents.access import visible_documents
from apps.documents.models import Document
from apps.entities.access import can_manage_board, visible_boards
from apps.entities.models import Board, BoardMembership, Entity

PW = "S3cure-pass-123"


class SeatBasedAccessTest(TestCase):
    def setUp(self):
        self.entity = Entity.objects.create(name="Acentria Insurance Brokers Ltd", entity_type="HOLDING")
        self.served = Board.objects.create(entity=self.entity, name="Main Board")
        self.other = Board.objects.create(entity=self.entity, name="Audit Committee")
        self.admin = User.objects.create_user("admin@example.com", PW, first_name="A", last_name="Admin", role="SUPER_ADMIN")
        self.cosec = User.objects.create_user("cosec@example.com", PW, first_name="C", last_name="Sec", role="COMPANY_SECRETARY")
        self.auditor = User.objects.create_user("aud@example.com", PW, first_name="I", last_name="Audit", role="AUDITOR")
        BoardMembership.objects.create(board=self.served, user=self.cosec, position="SECRETARY",
                                       start_date=datetime.date(2020, 1, 1), is_voting=False)
        self.paper = Document.objects.create(board=self.other, title="Audit committee paper")

    def test_admin_without_seat_sees_no_boards_or_papers(self):
        self.assertFalse(visible_boards(self.admin).exists())
        self.assertFalse(visible_documents(self.admin).exists())
        self.assertFalse(can_manage_board(self.admin, self.served.id))

    def test_company_secretary_limited_to_boards_served(self):
        self.assertEqual(list(visible_boards(self.cosec)), [self.served])
        self.assertTrue(can_manage_board(self.cosec, self.served.id))
        self.assertFalse(can_manage_board(self.cosec, self.other.id))
        self.assertNotIn(self.paper, visible_documents(self.cosec))

    def test_auditor_reads_every_board_but_manages_none(self):
        self.assertEqual(visible_boards(self.auditor).count(), 2)
        self.assertIn(self.paper, visible_documents(self.auditor))
        self.assertFalse(can_manage_board(self.auditor, self.other.id))


class BoardDirectoryGraphqlTest(TestCase):
    """The entities query must not list boards or members the viewer has no seat on (S1)."""

    QUERY = "{ entities { name boards { name members { user { email } } committees { name } } } }"

    def setUp(self):
        import json

        from apps.accounts.models import UserDesignation

        self.json = json
        entity = Entity.objects.create(name="Demo Holdings", entity_type="HOLDING")
        self.main = Board.objects.create(entity=entity, name="Main Board")
        self.audit = Board.objects.create(entity=entity, name="Audit Committee", parent_board=self.main)
        mk = lambda email, role: User.objects.create_user(email, PW, first_name="X", last_name="Y", role=role)  # noqa: E731
        self.director = mk("dir@example.com", "DIRECTOR")
        self.other = mk("other@example.com", "DIRECTOR")
        self.auditor = mk("aud@example.com", "AUDITOR")
        self.gcs = mk("gcs@example.com", "COMPANY_SECRETARY")
        UserDesignation.objects.create(user=self.gcs, code="GROUP_COMPANY_SECRETARY")
        start = datetime.date(2020, 1, 1)
        BoardMembership.objects.create(board=self.main, user=self.director, position="MEMBER", start_date=start)
        BoardMembership.objects.create(board=self.audit, user=self.other, position="MEMBER", start_date=start)

    def boards_seen(self, user):
        self.client.force_login(user)
        login = self.client.post("/graphql/", self.json.dumps({"query": 'mutation($e:String!,$p:String!){ login(email:$e, password:$p){ accessToken } }',
                                                                 "variables": {"e": user.email, "p": PW}}),
                                 content_type="application/json").json()
        token = login["data"]["login"]["accessToken"]
        r = self.client.post("/graphql/", self.json.dumps({"query": self.QUERY}), content_type="application/json",
                             HTTP_AUTHORIZATION=f"Bearer {token}").json()
        self.assertNotIn("errors", r)
        seen = {}
        for e in r["data"]["entities"]:
            for b in e["boards"]:
                seen[b["name"]] = sorted(m["user"]["email"] for m in b["members"])
                seen[b["name"] + " committees"] = [c["name"] for c in b["committees"]]
        return seen

    def test_director_sees_only_their_board_and_its_members(self):
        seen = self.boards_seen(self.director)
        self.assertEqual(seen, {"Main Board": ["dir@example.com"], "Main Board committees": []})

    def test_auditor_and_group_company_secretary_see_every_board(self):
        for user in (self.auditor, self.gcs):
            seen = self.boards_seen(user)
            self.assertEqual(seen["Audit Committee"], ["other@example.com"])
            self.assertEqual(seen["Main Board committees"], ["Audit Committee"])
