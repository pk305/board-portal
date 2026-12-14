"""Phase 6 screens: read receipts, versions, archive, folders (doc 02 M04, M04-R4, M04-R7, S2)."""
import datetime

from django.utils import timezone

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.documents.models import Document, DocumentAccessLog, DocumentVersion, Folder
from apps.entities.models import Board, BoardMembership
from apps.meetings.models import Meeting

from .test_documents_rules import PW, DocumentTestBase

RECEIPTS = "query($id:ID!){ documentReadStatus(documentId:$id){ user{ id } position opened timesOpened } }"
FLAGS = "query($id:ID!){ document(id:$id){ canArchive canAddVersion canViewReadReceipts canManageRecord } }"
VERSION = ("mutation($id:ID!,$f:FileInput!,$n:String!){ addDocumentVersion(documentId:$id, file:$f, changeNote:$n)"
           "{ currentVersion{ versionNumber changeNote } versions{ versionNumber } } }")
ARCHIVE = "mutation($id:ID!){ archiveDocument(id:$id) }"


class PapersScreensBase(DocumentTestBase):
    def setUp(self):
        super().setUp()
        Meeting.objects.filter(pk=self.meeting.pk).update(pack_published_at=timezone.now())
        start = datetime.date(2020, 1, 1)
        self.chair = User.objects.create_user("chair@example.com", PW, first_name="C", last_name="X", role="CHAIR")
        BoardMembership.objects.create(board=self.board, user=self.chair, position="CHAIR", start_date=start)
        self.recused = User.objects.create_user("rec@example.com", PW, first_name="R", last_name="X", role="DIRECTOR")
        BoardMembership.objects.create(board=self.board, user=self.recused, position="MEMBER", start_date=start)
        self.auditor = User.objects.create_user("aud@example.com", PW, first_name="A", last_name="X", role="AUDITOR")
        self.admin = User.objects.create_user("adm@example.com", PW, first_name="S", last_name="X", role="SUPER_ADMIN")
        self.item.recused_users.add(self.recused)
        self.doc = Document.objects.create(board=self.board, meeting=self.meeting, agenda_item=self.item, title="Accounts",
                                           author=self.presenter)
        v = DocumentVersion.objects.create(document=self.doc, version_number=1, file_key="documents/k/a.pdf",
                                           file_name="a.pdf", mime_type="application/pdf", size_bytes=1, sha256="0" * 64)
        self.doc.current_version = v
        self.doc.save(update_fields=["current_version"])

    def ok(self, r):
        self.assertNotIn("errors", r, r)
        return r["data"]


class ReadReceiptsTest(PapersScreensBase):
    def test_chair_secretary_and_auditor_only(self):
        DocumentAccessLog.objects.create(document=self.doc, user=self.director, action="VIEW")
        DocumentAccessLog.objects.create(document=self.doc, user=self.director, action="VIEW")
        for u in (self.sec, self.chair, self.auditor):
            rows = {r["user"]["id"]: r for r in self.ok(self.gql(u, RECEIPTS, {"id": str(self.doc.id)}))["documentReadStatus"]}
            self.assertTrue(rows[str(self.director.id)]["opened"])
            self.assertEqual(rows[str(self.director.id)]["timesOpened"], 2)
            self.assertFalse(rows[str(self.chair.id)]["opened"])
            self.assertEqual(rows[str(self.chair.id)]["position"], "Chair")
            self.assertNotIn(str(self.recused.id), rows)  # M04-R4: recused members cannot see the paper
            self.assertTrue(self.ok(self.gql(u, FLAGS, {"id": str(self.doc.id)}))["document"]["canViewReadReceipts"])
        self.assertFalse(self.ok(self.gql(self.director, FLAGS, {"id": str(self.doc.id)}))["document"]["canViewReadReceipts"])
        # Directors, unseated company secretaries and system administrators get nothing (S1; no admin paper access).
        for u in (self.director, self.cosec_unseated, self.admin):
            self.assertIn("errors", self.gql(u, RECEIPTS, {"id": str(self.doc.id)}))


class VersionsTest(PapersScreensBase):
    def test_new_version_needs_change_note_and_upload_right(self):
        f = self.stored(data=b"%PDF-1.7\nv2" + b"y" * 100, key="documents/v2/a.pdf")
        self.assertIn("errors", self.gql(self.sec, VERSION, {"id": str(self.doc.id), "f": f, "n": "  "}))
        self.assertIn("errors", self.gql(self.director, VERSION, {"id": str(self.doc.id), "f": f, "n": "Typo"}))
        self.assertIn("errors", self.gql(self.other_exec, VERSION, {"id": str(self.doc.id), "f": f, "n": "Typo"}))
        self.assertFalse(self.ok(self.gql(self.director, FLAGS, {"id": str(self.doc.id)}))["document"]["canAddVersion"])
        self.assertTrue(self.ok(self.gql(self.presenter, FLAGS, {"id": str(self.doc.id)}))["document"]["canAddVersion"])
        d = self.ok(self.gql(self.presenter, VERSION, {"id": str(self.doc.id), "f": f, "n": "Restated note 4"}))
        self.assertEqual(d["addDocumentVersion"]["currentVersion"], {"versionNumber": 2, "changeNote": "Restated note 4"})
        self.assertEqual([v["versionNumber"] for v in d["addDocumentVersion"]["versions"]], [2, 1])
        log = AuditLog.objects.get(action="DOCUMENT_VERSION_ADDED")
        self.assertEqual(log.metadata["version"], 2)
        self.assertIn("sha256", log.metadata)


    def test_no_new_version_under_legal_hold(self):
        """Decision 14 Dec 2026: a held record is frozen until Group Legal lifts the hold."""
        Document.objects.filter(pk=self.doc.pk).update(legal_hold=True)
        f = self.stored(data=b"%PDF-1.7\nv2" + b"y" * 100, key="documents/v2/held.pdf")
        r = self.gql(self.sec, VERSION, {"id": str(self.doc.id), "f": f, "n": "Restated"})
        self.assertIn("legal hold", r["errors"][0]["message"])
        self.assertFalse(self.ok(self.gql(self.sec, FLAGS, {"id": str(self.doc.id)}))["document"]["canAddVersion"])
        self.assertEqual(self.doc.versions.count(), 1)

class ArchiveTest(PapersScreensBase):
    def test_archive_blocked_by_legal_hold_and_limited_to_managers(self):
        self.assertTrue(self.ok(self.gql(self.sec, FLAGS, {"id": str(self.doc.id)}))["document"]["canArchive"])
        self.assertFalse(self.ok(self.gql(self.director, FLAGS, {"id": str(self.doc.id)}))["document"]["canArchive"])
        self.assertFalse(self.ok(self.gql(self.auditor, FLAGS, {"id": str(self.doc.id)}))["document"]["canArchive"])
        self.assertIn("errors", self.gql(self.director, ARCHIVE, {"id": str(self.doc.id)}))
        self.assertIn("errors", self.gql(self.auditor, ARCHIVE, {"id": str(self.doc.id)}))
        Document.objects.filter(pk=self.doc.pk).update(legal_hold=True)
        flags = self.ok(self.gql(self.sec, FLAGS, {"id": str(self.doc.id)}))["document"]
        self.assertFalse(flags["canArchive"])
        self.assertTrue(flags["canManageRecord"])
        r = self.gql(self.sec, ARCHIVE, {"id": str(self.doc.id)})
        self.assertIn("legal hold", r["errors"][0]["message"])
        Document.objects.filter(pk=self.doc.pk).update(legal_hold=False)
        self.assertTrue(self.ok(self.gql(self.chair, ARCHIVE, {"id": str(self.doc.id)}))["archiveDocument"])
        self.doc.refresh_from_db()
        self.assertIsNotNone(self.doc.deleted_at)  # archived, never deleted (S5)
        self.assertTrue(AuditLog.objects.filter(action="DOCUMENT_ARCHIVED").exists())
        self.assertEqual(self.ok(self.gql(self.sec, "{ documents{ id } }"))["documents"], [])


class FoldersAndNotesTest(PapersScreensBase):
    def test_folder_name_required_and_folder_must_match_library(self):
        q = 'mutation($b:ID!,$n:String!){ createFolder(name:$n, boardId:$b){ id boardId boardName } }'
        self.assertIn("errors", self.gql(self.sec, q, {"b": str(self.board.id), "n": "   "}))
        self.assertIn("errors", self.gql(self.director, q, {"b": str(self.board.id), "n": "Policies"}))
        d = self.ok(self.gql(self.sec, q, {"b": str(self.board.id), "n": " Policies "}))["createFolder"]
        self.assertEqual(d["boardName"], "Main Board")
        self.assertEqual(Folder.objects.get(pk=d["id"]).name, "Policies")
        other = Folder.objects.create(board=Board.objects.create(entity=self.entity, name="Audit Committee"), name="Other")
        r = self.upload(self.sec, self.item, folderId=str(other.id))
        self.assertIn("different library", r["errors"][0]["message"])
        self.ok(self.upload(self.sec, self.item, folderId=d["id"]))

    def test_group_library_flag(self):
        q = "{ canManageGroupLibrary }"
        self.assertTrue(self.ok(self.gql(self.sec, q))["canManageGroupLibrary"])
        self.assertFalse(self.ok(self.gql(self.director, q))["canManageGroupLibrary"])
        self.assertFalse(self.ok(self.gql(self.auditor, q))["canManageGroupLibrary"])

    def test_empty_annotation_rejected(self):
        q = 'mutation($v:ID!){ addAnnotation(versionId:$v, note:"  "){ id } }'
        self.assertIn("errors", self.gql(self.chair, q, {"v": str(self.doc.current_version_id)}))

    def test_only_author_may_delete_note(self):
        v = str(self.doc.current_version_id)
        aid = self.ok(self.gql(self.chair, 'mutation($v:ID!){ addAnnotation(versionId:$v, note:"Shared", sharedWithBoard:true){ id } }',
                               {"v": v}))["addAnnotation"]["id"]
        q = "query($v:ID!){ annotations(versionId:$v){ id canDelete } }"
        self.assertEqual(self.ok(self.gql(self.chair, q, {"v": v}))["annotations"], [{"id": aid, "canDelete": True}])
        self.assertEqual(self.ok(self.gql(self.director, q, {"v": v}))["annotations"], [{"id": aid, "canDelete": False}])
        self.assertFalse(self.ok(self.gql(self.director, "mutation($id:ID!){ deleteAnnotation(id:$id) }", {"id": aid}))["deleteAnnotation"])
