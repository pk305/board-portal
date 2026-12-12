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
