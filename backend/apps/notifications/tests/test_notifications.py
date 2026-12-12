"""M11: generic emails (S4), email preference (M11-R3), current secretary (M11-R2), overdue alerts."""
import datetime
import json

from django.core import mail
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.compliance.models import RegulatoryObligation
from apps.entities.models import Board, BoardMembership, Entity
from apps.notifications.models import Notification
from apps.notifications.services import deliver_email, email_enabled, notify, notify_board, render_email
from apps.notifications.tasks import compliance_due_alerts

PW = "S3cure-pass-123"


def mk(email, **kw):
    return User.objects.create_user(email, PW, first_name=email[:2], last_name="T", **kw)


class EmailContentTest(TestCase):
    def test_subject_and_body_carry_no_board_content(self):
        u = mk("d@example.com")
        n = notify(u, "VOTE", "Resolution passed: RES/2030/001 Acquire Acme Re", "Passed 5-2", "/resolutions/1", email=False)
        subject, body = render_email(n)
        self.assertEqual(subject, "Board Portal: you have a new notification about a resolution")
        for leak in ("RES/2030", "Acme", "Passed 5-2"):
            self.assertNotIn(leak, subject + body)
        deliver_email(n)
        self.assertEqual(mail.outbox[0].subject, subject)
        self.assertEqual(Notification.objects.get(pk=n.pk).title, "Resolution passed: RES/2030/001 Acquire Acme Re")


@override_settings(MFA_REQUIRED=False)
class PreferenceTest(TestCase):
    def gql(self, q, tok=None):
        h = {"HTTP_AUTHORIZATION": f"Bearer {tok}"} if tok else {}
        return self.client.post("/graphql/", json.dumps({"query": q}), content_type="application/json", **h).json()

    def test_toggle_email_keeps_in_app(self):
        u = mk("d@example.com")
        tok = self.gql('mutation{ login(email:"d@example.com", password:"%s"){ accessToken } }' % PW)["data"]["login"]["accessToken"]
        self.assertTrue(self.gql("{ notificationPreferences{ emailEnabled } }", tok)["data"]["notificationPreferences"]["emailEnabled"])
        r = self.gql("mutation{ setEmailNotifications(enabled:false){ emailEnabled } }", tok)
        self.assertFalse(r["data"]["setEmailNotifications"]["emailEnabled"])
        self.assertFalse(email_enabled(u))
        with self.captureOnCommitCallbacks(execute=True) as callbacks:
            notify(u, "GENERAL", "Hello")
        self.assertEqual(callbacks, [])
        self.assertEqual(Notification.objects.filter(user=u).count(), 1)


class NotifyBoardTest(TestCase):
    def test_only_current_secretary_notified(self):
        board = Board.objects.create(entity=Entity.objects.create(name="E", entity_type="HOLDING"), name="Main")
        today = timezone.localdate()
        cur, past, future = mk("cur@example.com"), mk("past@example.com"), mk("future@example.com")
        BoardMembership.objects.create(board=board, user=cur, position="SECRETARY", is_voting=False,
                                       start_date=today - datetime.timedelta(days=10), end_date=today + datetime.timedelta(days=5))
        BoardMembership.objects.create(board=board, user=future, position="SECRETARY", is_voting=False,
                                       start_date=today + datetime.timedelta(days=3))
        BoardMembership.objects.create(board=board, user=past, position="SECRETARY", is_voting=False,
                                       start_date=today - datetime.timedelta(days=100), end_date=today - datetime.timedelta(days=1))
        notify_board(board, "GENERAL", "Hi")
        self.assertEqual(set(Notification.objects.values_list("user__email", flat=True)), {"cur@example.com"})


class OverdueTest(TestCase):
    def test_obligation_owner_notified_once_when_overdue_and_null_owner_safe(self):
        ent = Entity.objects.create(name="E", entity_type="HOLDING")
        owner = mk("own@example.com")
        due = timezone.localdate() - datetime.timedelta(days=1)
        RegulatoryObligation.objects.create(entity=ent, regulator="IRA", title="Q3 return", due_date=due, owner=owner)
        RegulatoryObligation.objects.create(entity=ent, regulator="IRA", title="Orphan", due_date=due, owner=None)
        compliance_due_alerts()
        compliance_due_alerts()
        self.assertEqual(Notification.objects.filter(user=owner, title__startswith="Overdue").count(), 1)
        self.assertEqual(RegulatoryObligation.objects.filter(status="OVERDUE").count(), 2)
