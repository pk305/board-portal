"""import_portal_data: validation, dry run, idempotency, papers and the audit chain."""
import csv
import hashlib
import shutil
import tempfile
from datetime import timedelta
from pathlib import Path
from unittest import mock

from django.core.management import CommandError, call_command
from django.test import TestCase
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.audit.services import verify_chain
from apps.compliance.models import ConflictDeclaration, GiftRegisterEntry, Policy, RegulatoryObligation
from apps.documents.models import Document, DocumentVersion
from apps.entities.models import Board, BoardMembership, Entity
from apps.meetings.models import AgendaItem, Meeting, Minutes
from apps.migration.importer import AUDIT_ACTION, MIGRATION_ACTOR_EMAIL, Importer
from apps.migration.registers import REGISTERS
from apps.resolutions.models import Resolution, Vote

PDF = b"%PDF-1.4\n1 0 obj<<>>endobj\ntrailer<<>>\n%%EOF\n"

MODELS = [User, Entity, Board, BoardMembership, Meeting, AgendaItem, Minutes, Document, DocumentVersion, Resolution,
          Vote, RegulatoryObligation, ConflictDeclaration, GiftRegisterEntry, Policy, AuditLog]


def write_csv(folder: Path, name: str, rows: list[dict]):
    reg = next(r for r in REGISTERS if r.file == name)
    with (folder / name).open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=reg.column_names)
        w.writeheader()
        for row in rows:
            w.writerow(row)


class FakeStorage:
    def __init__(self):
        self.objects: dict[str, bytes] = {}

    def put_bytes(self, key, data, mime):
        self.objects[key] = data


class MigrationTestBase(TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp(prefix="portal-migration-test-"))
        self.addCleanup(shutil.rmtree, self.dir, ignore_errors=True)
        self.fs = FakeStorage()
        for target, value in [("apps.documents.storage.put_bytes", self.fs.put_bytes),
                              ("apps.migration.importer.check_storage", lambda: None)]:
            p = mock.patch(target, value)
            p.start()
            self.addCleanup(p.stop)
        now = timezone.localtime()
        self.past = now - timedelta(days=30)
        self.future = now + timedelta(days=30)
        (self.dir / "files").mkdir()
        (self.dir / "files" / "accounts.pdf").write_bytes(PDF + b"accounts")
        (self.dir / "files" / "minutes.pdf").write_bytes(PDF + b"signed minutes")
        (self.dir / "files" / "policy.pdf").write_bytes(PDF + b"policy")
        self.write_all()

    def dt(self, d, hour):
        return d.replace(hour=hour, minute=0).strftime("%Y-%m-%d %H:%M")

    def write_all(self):
        d = self.dir
        write_csv(d, "users.csv", [
            dict(email="Chair@Example.com", first_name="Ada", last_name="Chair", role="chair", director_type="INED",
                 phone="+254700000001"),
            dict(email="dir@example.com", first_name="Ben", last_name="Director", role="DIRECTOR"),
            dict(email="sec@example.com", first_name="Cy", last_name="Secretary", role="COMPANY_SECRETARY"),
        ])
        write_csv(d, "entities.csv", [
            dict(name="Sub Brokers Ltd", short_name="Sub", entity_type="INSURANCE_BROKER", parent="Group",
                 ownership_percent="100"),
            dict(name="Group Holdings Ltd", short_name="Group", entity_type="HOLDING"),
        ])
        write_csv(d, "boards.csv", [
            dict(entity="Group", name="Audit Committee", kind="AUDIT", parent_board="Main Board"),
            dict(entity="Group Holdings Ltd", name="Main Board", kind="MAIN_BOARD"),
        ])
        write_csv(d, "board_memberships.csv", [
            dict(entity="Group", board="Main Board", email="chair@example.com", position="CHAIR", start_date="2024-01-01"),
            dict(entity="Group", board="Main Board", email="dir@example.com", position="MEMBER", start_date="2024-01-01"),
            dict(entity="Group", board="Main Board", email="sec@example.com", position="SECRETARY", start_date="2024-01-01"),
        ])
        write_csv(d, "meetings.csv", [
            dict(reference="BRD/1", entity="Group", board="Main Board", title="Past meeting", meeting_type="ORDINARY",
                 status="MINUTES_APPROVED", starts_at=self.dt(self.past, 9), ends_at=self.dt(self.past, 12)),
            dict(reference="BRD/2", entity="Group", board="Main Board", title="Next meeting", meeting_type="ORDINARY",
                 status="SCHEDULED", starts_at=self.dt(self.future, 9), ends_at=self.dt(self.future, 12)),
        ])
        write_csv(d, "papers.csv", [
            dict(file="files/accounts.pdf", title="Management accounts", doc_type="BOARD_PAPER",
                 classification="CONFIDENTIAL", meeting_reference="BRD/1", agenda_item="Finance", agenda_number="4"),
            dict(file="files/minutes.pdf", title="Signed minutes", doc_type="MINUTES", classification="RESTRICTED",
                 meeting_reference="brd/1"),
            dict(file="files/policy.pdf", title="ICT policy", doc_type="POLICY", classification="INTERNAL",
                 entity="Group", board="Main Board", folder="Policies"),
        ])
        write_csv(d, "resolutions.csv", [
            dict(reference="RES/1", entity="Group", board="Main Board", title="Approve accounts", body="THAT ...",
                 outcome="PASSED", decided_on=self.past.date().isoformat(), method="IN_MEETING", meeting_reference="BRD/1",
                 agenda_item="Finance", outcome_note="Carried unanimously", supporting_paper="files/accounts.pdf"),
        ])
        write_csv(d, "regulatory_obligations.csv", [
            dict(entity="Sub", regulator="IRA", title="Q1 return", due_date="2026-04-30", status="SUBMITTED",
                 submitted_on="2026-04-28", oversight_board=""),
        ])
        write_csv(d, "conflict_declarations.csv", [
            dict(email="dir@example.com", kind="AGENDA_ITEM", nature="FINANCIAL", description="Shareholder in supplier",
                 counterparty="Supplier Ltd", declared_on=self.past.date().isoformat(), status="RECUSED",
                 meeting_reference="BRD/1", agenda_item="Finance"),
        ])
        write_csv(d, "gifts.csv", [
            dict(email="dir@example.com", counterparty="Supplier Ltd", description="Dinner", value="12,500.50",
                 date="2026-02-10", decision="ACCEPTED", decided_by_email="sec@example.com", decided_on="2026-02-12"),
        ])
        write_csv(d, "policies.csv", [
            dict(entity="Group", title="ICT policy", code="POL-ICT-001", status="APPROVED", approved_on="2026-03-12",
                 approving_board="Main Board", requires_attestation="Y", file="files/policy.pdf"),
        ])

    def counts(self):
        return {m.__name__: m.objects.count() for m in MODELS}

    def run_import(self, **kw):
        report = self.dir / "out" / "report.csv"
        call_command("import_portal_data", str(self.dir), report=str(report), stdout=_Null(), **kw)
        return report

    def read_report(self, path):
        with open(path, newline="", encoding="utf-8") as fh:
            return list(csv.DictReader(fh))


class _Null:
    def write(self, *a, **k):
        pass

    def flush(self):
        pass


class DryRunTests(MigrationTestBase):
    def test_dry_run_makes_no_changes(self):
        before = self.counts()
        report = self.run_import(dry_run=True)
        self.assertEqual(self.counts(), before)
        self.assertEqual(self.fs.objects, {})
        rows = self.read_report(report)
        total = next(r for r in rows if r["section"] == "TOTAL")
        self.assertEqual(total["outcome"], "DRY_RUN")
        self.assertEqual(total["rejected"], "0")
        self.assertEqual(int(total["created"]), int(total["rows_in_source"]))
        self.assertTrue(all(r["outcome"] == "WOULD_CREATE" for r in rows if r["section"] == "ROW"))


class ValidationTests(MigrationTestBase):
    def test_errors_are_reported_per_row_and_nothing_is_imported(self):
        write_csv(self.dir, "users.csv", [
            dict(email="ok@example.com", first_name="Ok", last_name="User", role="DIRECTOR"),
            dict(email="not-an-email", first_name="", last_name="X", role="WIZARD"),
            dict(email="ok@example.com", first_name="Dup", last_name="User", role="DIRECTOR"),
            dict(email="root@example.com", first_name="R", last_name="Oot", role="SUPER_ADMIN"),
        ])
        write_csv(self.dir, "board_memberships.csv", [
            dict(entity="Group", board="Main Board", email="ghost@example.com", position="MEMBER", start_date="01/02/2024"),
            dict(entity="Group", board="No Such Board", email="ok@example.com", position="MEMBER", start_date="2024-01-01",
                 end_date="2023-01-01"),
        ])
        write_csv(self.dir, "papers.csv", [
            dict(file="files/missing.pdf", title="Gone", doc_type="BOARD_PAPER", classification="CONFIDENTIAL",
                 meeting_reference="BRD/1"),
            dict(file="../outside.pdf", title="Escape", doc_type="BOARD_PAPER", classification="CONFIDENTIAL",
                 meeting_reference="BRD/1"),
            dict(file="files/accounts.pdf", title="Bad codes", doc_type="MEMO", classification="SECRET",
                 meeting_reference="BRD/404"),
            dict(file="files/fake.png", title="Fake", doc_type="OTHER", classification="INTERNAL", meeting_reference="BRD/1"),
        ])
        (self.dir / "files" / "fake.png").write_bytes(PDF)
        before = self.counts()
        report = self.dir / "out" / "report.csv"
        with self.assertRaises(CommandError):
            call_command("import_portal_data", str(self.dir), report=str(report), stdout=_Null())
        self.assertEqual(self.counts(), before)
        self.assertEqual(self.fs.objects, {})

        rows = {(r["source_file"], r["row"]): r for r in self.read_report(report) if r["section"] == "ROW"}
        self.assertEqual(rows[("users.csv", "2")]["outcome"], "WOULD_CREATE")
        bad = rows[("users.csv", "3")]["reason"]
        for fragment in ("email 'not-an-email' is not a valid email address", "first_name is required",
                         "role 'WIZARD' is not an allowed code"):
            self.assertIn(fragment, bad)
        self.assertIn("duplicate of row 2", rows[("users.csv", "4")]["reason"])
        self.assertIn("SUPER_ADMIN cannot be loaded", rows[("users.csv", "5")]["reason"])
        m1 = rows[("board_memberships.csv", "2")]["reason"]
        self.assertIn("'ghost@example.com' is not in users.csv", m1)
        self.assertIn("start_date '01/02/2024' is not a date in YYYY-MM-DD format", m1)
        m2 = rows[("board_memberships.csv", "3")]["reason"]
        self.assertIn("board 'No Such Board' is not a board", m2)
        self.assertIn("end_date is before start_date", m2)
        self.assertIn("was not found in the import folder", rows[("papers.csv", "2")]["reason"])
        self.assertIn("must be inside the import folder", rows[("papers.csv", "3")]["reason"])
        p3 = rows[("papers.csv", "4")]["reason"]
        self.assertIn("doc_type 'MEMO'", p3)
        self.assertIn("classification 'SECRET'", p3)
        self.assertIn("meeting_reference 'BRD/404' is not in meetings.csv", p3)
        self.assertIn("does not match its extension", rows[("papers.csv", "5")]["reason"])
        # dependants of a rejected row are rejected too, with the reason
        res = rows[("resolutions.csv", "2")]
        self.assertEqual(res["outcome"], "REJECTED")
        self.assertIn("supporting_paper 'files/accounts.pdf' is not a file listed in papers.csv", res["reason"])

    def test_file_level_problems(self):
        (self.dir / "gifts.csv").write_text("email;counterparty;description\nx;y;z\n", encoding="utf-8")
        (self.dir / "policies.csv").write_text("entity,title,status,colour\nGroup,P,DRAFT,red\n", encoding="utf-8")
        (self.dir / "board_membership.csv").write_text("x\n", encoding="utf-8")
        imp = Importer(self.dir, dry_run=True).run()
        by = {r.register.name: r for r in imp.results}
        self.assertIn("separated by ';'", by["gifts"].file_error)
        self.assertIn("unknown column(s): colour", by["policies"].file_error)
        self.assertEqual(by["policies"].rows[0].outcome, "REJECTED")
        self.assertTrue(any("board_membership.csv" in w for w in imp.warnings))

    def test_cut_off_and_meeting_rules(self):
        old = (timezone.localtime() - timedelta(days=800)).replace(hour=9, minute=0)
        write_csv(self.dir, "meetings.csv", [
            dict(reference="OLD/1", entity="Group", board="Main Board", title="Old", meeting_type="ORDINARY",
                 status="CONCLUDED", starts_at=self.dt(old, 9), ends_at=self.dt(old, 12)),
            dict(reference="BRD/3", entity="Group", board="Main Board", title="x", meeting_type="ORDINARY",
                 status="PACK_PUBLISHED", starts_at=self.dt(self.future, 9), ends_at=self.dt(self.future, 8)),
        ])
        imp = Importer(self.dir, dry_run=True).run()
        meetings = next(r for r in imp.results if r.register.name == "meetings")
        reasons = {r.line: r.reason for r in meetings.rows}
        self.assertIn("before the migration cut-off", reasons[2])
        self.assertIn("PACK_PUBLISHED cannot be loaded", reasons[3])
        self.assertIn("ends_at must be after starts_at", reasons[3])


class ImportTests(MigrationTestBase):
    def test_import_is_idempotent(self):
        self.run_import()
        after_first = self.counts()
        self.assertEqual(after_first["Entity"], 2)
        self.assertEqual(after_first["Board"], 2)
        self.assertEqual(after_first["Meeting"], 2)
        self.assertEqual(after_first["Document"], 3)
        self.assertEqual(after_first["Vote"], 0)  # individual votes are never migrated
        uploads = len(self.fs.objects)

        report = self.run_import()
        after_second = self.counts()
        audit_delta = after_second.pop("AuditLog") - after_first.pop("AuditLog")
        self.assertEqual(after_second, after_first)
        self.assertEqual(len(self.fs.objects), uploads)
        self.assertEqual(audit_delta, len(REGISTERS))  # one summary record per register file, nothing else
        rows = [r for r in self.read_report(report) if r["section"] == "ROW"]
        self.assertTrue(rows)
        self.assertTrue(all(r["outcome"] == "ALREADY_PRESENT" for r in rows), {r["outcome"] for r in rows})

    def test_records_are_linked_and_attributed(self):
        self.run_import()
        actor = User.objects.get(email=MIGRATION_ACTOR_EMAIL)
        self.assertFalse(actor.is_active)
        self.assertFalse(actor.has_usable_password())
        sub = Entity.objects.get(name="Sub Brokers Ltd")
        self.assertEqual(sub.parent.name, "Group Holdings Ltd")
        self.assertEqual(sub.created_by, actor)
        audit = Board.objects.get(name="Audit Committee")
        self.assertEqual(audit.parent_board.name, "Main Board")
        sec = BoardMembership.objects.get(user__email="sec@example.com")
        self.assertFalse(sec.is_voting)
        res = Resolution.objects.get(reference="RES/1")
        self.assertEqual(res.status, "PASSED")
        self.assertEqual(res.agenda_item.title, "Finance")
        self.assertEqual(list(res.supporting_documents.values_list("title", flat=True)), ["Management accounts"])
        item = AgendaItem.objects.get(title="Finance")
        self.assertEqual(AgendaItem.objects.filter(meeting=item.meeting).count(), 1)  # reused, not duplicated
        self.assertTrue(item.recused_users.filter(email="dir@example.com").exists())
        gift = GiftRegisterEntry.objects.get()
        self.assertEqual(str(gift.value), "12500.50")
        self.assertTrue(gift.accepted)
        self.assertEqual(gift.approved_by.email, "sec@example.com")
        policy = Policy.objects.get(code="POL-ICT-001")
        self.assertEqual(policy.document.title, "ICT policy")
        self.assertEqual(policy.document.folder.name, "Policies")
        minutes = Minutes.objects.get(meeting__reference="BRD/1")
        self.assertEqual(minutes.status, "APPROVED")

    def test_users_get_no_password(self):
        self.run_import()
        for email in ("chair@example.com", "dir@example.com", "sec@example.com"):
            u = User.objects.get(email=email)
            self.assertFalse(u.has_usable_password())
            self.assertTrue(u.must_change_password)
            self.assertFalse(u.mfa_enabled)
            self.assertEqual(u.mfa_secret, "")
        self.assertEqual(User.objects.get(email="chair@example.com").role, "CHAIR")

    def test_paper_checksums_are_stored_and_uploaded(self):
        self.run_import()
        for name, title in [("accounts.pdf", "Management accounts"), ("minutes.pdf", "Signed minutes"),
                            ("policy.pdf", "ICT policy")]:
            blob = (self.dir / "files" / name).read_bytes()
            doc = Document.objects.get(title=title)
            v = doc.current_version
            self.assertEqual(v.version_number, 1)
            self.assertEqual(v.sha256, hashlib.sha256(blob).hexdigest())
            self.assertEqual(v.size_bytes, len(blob))
            self.assertEqual(v.mime_type, "application/pdf")
            self.assertTrue(v.file_key.startswith("documents/"))
            self.assertEqual(self.fs.objects[v.file_key], blob)
        self.assertEqual(Document.objects.get(title="Signed minutes").retention_until, None)  # minutes kept permanently

    def test_changed_paper_becomes_a_new_version(self):
        self.run_import()
        (self.dir / "files" / "accounts.pdf").write_bytes(PDF + b"accounts, corrected")
        self.run_import()
        doc = Document.objects.get(title="Management accounts")
        self.assertEqual(doc.versions.count(), 2)
        self.assertEqual(doc.current_version.version_number, 2)
        self.assertEqual(doc.current_version.sha256,
                         hashlib.sha256((self.dir / "files" / "accounts.pdf").read_bytes()).hexdigest())

    def test_audit_chain_still_verifies(self):
        from apps.audit.services import log_event

        log_event("BEFORE_MIGRATION")
        self.run_import()
        ok, broken = verify_chain()
        self.assertTrue(ok, f"chain broken at {broken}")
        entries = AuditLog.objects.filter(action=AUDIT_ACTION)
        self.assertEqual(entries.count(), len(REGISTERS))
        papers = entries.get(metadata__register="papers")
        self.assertEqual(papers.metadata["created"], 3)
        self.assertEqual(papers.actor_email, MIGRATION_ACTOR_EMAIL)
        self.assertEqual(len(papers.metadata["content_sha256"]), 64)

    def test_accept_rejections_loads_valid_rows_only(self):
        write_csv(self.dir, "gifts.csv", [
            dict(email="dir@example.com", counterparty="A", description="Pen", value="10", date="2026-02-10"),
            dict(email="dir@example.com", counterparty="B", description="Self-approved", value="10", date="2026-02-10",
                 decision="ACCEPTED", decided_by_email="dir@example.com", decided_on="2026-02-11"),
        ])
        with self.assertRaises(CommandError):
            self.run_import()
        self.assertEqual(GiftRegisterEntry.objects.count(), 0)
        report = self.run_import(accept_rejections=True)
        self.assertEqual(list(GiftRegisterEntry.objects.values_list("counterparty", flat=True)), ["A"])
        gifts = next(r for r in self.read_report(report) if r["section"] == "SUMMARY" and r["register"] == "gifts")
        self.assertEqual((gifts["rows_in_source"], gifts["created"], gifts["rejected"]), ("2", "1", "1"))
        self.assertTrue(verify_chain()[0])

    def test_failure_during_import_rolls_everything_back(self):
        before = self.counts()

        def boom(*a, **k):
            raise RuntimeError("storage write failed")

        with mock.patch("apps.documents.storage.put_bytes", boom), \
                mock.patch("apps.migration.importer.Importer._remove_uploads"):
            with self.assertRaises(CommandError):
                self.run_import()
        self.assertEqual(self.counts(), before)

    def test_existing_records_are_matched_not_duplicated(self):
        group = Entity.objects.create(name="Group Holdings Ltd", short_name="Group", entity_type="HOLDING")
        Board.objects.create(entity=group, name="Main Board", kind="MAIN_BOARD")
        User.objects.create_user("dir@example.com", "x" * 16, first_name="Ben", last_name="D", role="DIRECTOR")
        self.run_import()
        self.assertEqual(Entity.objects.filter(name__iexact="group holdings ltd").count(), 1)
        self.assertEqual(Board.objects.filter(name="Main Board").count(), 1)
        self.assertTrue(User.objects.get(email="dir@example.com").has_usable_password())  # existing user untouched


class TemplateTests(TestCase):
    def test_templates_match_the_registers(self):
        folder = Path(__file__).resolve().parents[4] / "docs" / "migration" / "templates"
        for reg in REGISTERS:
            with (folder / reg.file).open(encoding="utf-8", newline="") as fh:
                self.assertEqual(next(csv.reader(fh)), reg.column_names, reg.file)
