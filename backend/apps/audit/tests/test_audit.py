"""M10 audit trail: redaction (S2, M09-R1), chain integrity, stored chain status, filters."""
import json
from datetime import timedelta

from django.db import DatabaseError, connection, transaction
from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.extensions import REDACTED, redact
from apps.audit.models import AuditChainCheck, AuditLog
from apps.audit.services import log_event, run_chain_check, verify_chain
from apps.audit.tasks import verify_audit_chain

PW = "S3cure-pass-123"


class RedactionTest(TestCase):
    def test_nested_secrets_redacted_at_any_depth(self):
        out = redact({"email": "a@b.c", "data": {"newPassword": "x", "items": [{"mfaToken": "t", "otp_code": "1"},
                                                                               {"name": "ok"}]},
                      "refreshToken": "r", "clientSecret": "s"})
        self.assertEqual(out["email"], "a@b.c")
        self.assertEqual(out["data"]["newPassword"], REDACTED)
        self.assertEqual(out["data"]["items"][0], {"mfaToken": REDACTED, "otp_code": REDACTED})
        self.assertEqual(out["data"]["items"][1], {"name": "ok"})
        self.assertEqual(out["refreshToken"], REDACTED)
        self.assertEqual(out["clientSecret"], REDACTED)


@override_settings(MFA_REQUIRED=False)
class MutationLoggingTest(TestCase):
    def gql(self, query, variables=None, op=None):
        body = {"query": query, "variables": variables or {}}
        if op:
            body["operationName"] = op
        return self.client.post("/graphql/", json.dumps(body), content_type="application/json").json()

    def test_password_never_logged(self):
        User.objects.create_user("d@example.com", PW, first_name="D", last_name="X")
        self.gql("mutation L($e:String!,$p:String!){ login(email:$e,password:$p){ accessToken } }",
                 {"e": "d@example.com", "p": PW}, "L")
        entry = AuditLog.objects.filter(action="GRAPHQL_MUTATION").latest("id")
        self.assertNotIn(PW, json.dumps(entry.metadata))
        self.assertEqual(entry.metadata["fields"], ["login"])

    def test_secret_ballot_and_anonymous_evaluation_not_logged_by_extension(self):
        before = AuditLog.objects.filter(action="GRAPHQL_MUTATION").count()
        self.gql('mutation Harmless($c:ID!,$a:[AnswerInput!]!){ submitEvaluation(cycleId:$c, answers:$a){ id } }',
                 {"c": "1", "a": [{"questionId": "1", "rating": 1, "text": "very secret opinion"}]}, "Harmless")
        self.gql('mutation X($r:ID!,$c:String!){ castVote(resolutionId:$r, choice:$c){ receiptHash } }',
                 {"r": "1", "c": "AGAINST"}, "X")
        # Hidden alongside another field, the whole operation is still skipped.
        self.gql('mutation Y($r:ID!){ markNotificationsRead castVote(resolutionId:$r, choice:"FOR"){ receiptHash } }',
                 {"r": "1"}, "Y")
        self.assertEqual(AuditLog.objects.filter(action="GRAPHQL_MUTATION").count(), before)
        dump = json.dumps(list(AuditLog.objects.values_list("metadata", flat=True)))
        for leak in ("very secret opinion", "AGAINST"):
            self.assertNotIn(leak, dump)


class ChainTest(TestCase):
    def test_new_records_use_v2_and_chain_verifies_with_v1_rows(self):
        a = log_event("A")
        # Simulate a legacy v1 record by writing it before the guard (insert is allowed).
        legacy = AuditLog(action="LEGACY", prev_hash=a.hash, hash_version=1, at=timezone.now(), object_repr="x")
        legacy.hash = legacy.compute_hash()
        legacy.save()
        b = log_event("B")
        self.assertEqual(b.hash_version, 2)
        self.assertEqual(b.prev_hash, legacy.hash)
        self.assertEqual(verify_chain(), (True, None))

    def test_v2_hash_covers_object_repr_and_user_agent(self):
        e = log_event("A")
        h = e.hash
        e.user_agent = "tampered"
        self.assertNotEqual(e.compute_hash(), h)

    def test_database_blocks_update_and_delete(self):
        if connection.vendor != "postgresql":
            self.skipTest("trigger is PostgreSQL only")
        e = log_event("A")
        for sql in ("UPDATE audit_auditlog SET action='X' WHERE id=%s", "DELETE FROM audit_auditlog WHERE id=%s"):
            with self.assertRaises(DatabaseError), transaction.atomic():
                with connection.cursor() as cur:
                    cur.execute(sql, [e.id])

    def test_deleting_a_user_still_allowed(self):
        u = User.objects.create_user("gone@example.com", PW, first_name="G", last_name="O")
        log_event("X", actor=u)
        u.delete()
        self.assertEqual(verify_chain(), (True, None))

    def test_chain_status_is_stored_not_recomputed(self):
        log_event("A")
        self.assertTrue(verify_audit_chain())
        check = AuditChainCheck.objects.get()
        self.assertTrue(check.ok)
        self.assertEqual(check.records_checked, 1)
        manual = run_chain_check()
        self.assertEqual(AuditChainCheck.objects.count(), 2)
        self.assertTrue(manual.ok)


@override_settings(MFA_REQUIRED=False)
class AuditQueryTest(TestCase):
    def setUp(self):
        User.objects.create_user("aud@example.com", PW, first_name="A", last_name="U", role="AUDITOR")
        r = self.client.post("/graphql/", json.dumps({"query": 'mutation{ login(email:"aud@example.com", password:"%s"){ accessToken } }' % PW}),
                             content_type="application/json").json()
        self.tok = r["data"]["login"]["accessToken"]

    def q(self, query, variables=None):
        return self.client.post("/graphql/", json.dumps({"query": query, "variables": variables or {}}),
                                content_type="application/json", HTTP_AUTHORIZATION=f"Bearer {self.tok}").json()

    def test_filters_by_object_id_and_dates(self):
        u = User.objects.create_user("o@example.com", PW, first_name="O", last_name="B")
        log_event("TARGETED", obj=u)
        now = timezone.now()
        r = self.q("""query($o:String,$f:DateTime,$t:DateTime){ auditLogs(objectId:$o, dateFrom:$f, dateTo:$t){ items{ action } } }""",
                   {"o": str(u.pk), "f": (now - timedelta(minutes=1)).isoformat(), "t": (now + timedelta(minutes=1)).isoformat()})
        self.assertEqual([i["action"] for i in r["data"]["auditLogs"]["items"]], ["TARGETED"])
        r = self.q("query($t:DateTime){ auditLogs(dateTo:$t){ items{ action } } }", {"t": (now - timedelta(days=1)).isoformat()})
        self.assertEqual(r["data"]["auditLogs"]["items"], [])

    def test_chain_status_reads_stored_result(self):
        r1 = self.q("{ auditChainStatus{ ok checkedAt recordsChecked scheduled } }")["data"]["auditChainStatus"]
        r2 = self.q("{ auditChainStatus{ ok checkedAt } }")["data"]["auditChainStatus"]
        self.assertTrue(r1["ok"])
        self.assertEqual(r1["checkedAt"], r2["checkedAt"])  # not re-verified per request
