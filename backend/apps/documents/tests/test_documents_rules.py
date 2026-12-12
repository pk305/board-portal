"""M04 board packs and documents: upload rights, integrity checks, visibility, records controls."""
import datetime
import hashlib
import io
import json
from unittest import mock

from django.test import TestCase, override_settings
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.models import AuditLog
from apps.documents.access import visible_documents
from apps.documents.integrity import sniff_mime
from apps.documents.models import Annotation, Document, DocumentVersion, Folder
from apps.entities.models import Board, BoardMembership, Entity
from apps.meetings.models import AgendaItem, Meeting

PW = "S3cure-pass-123"
LOGIN = "mutation($e:String!,$p:String!){ login(email:$e,password:$p){ accessToken } }"
PDF = b"%PDF-1.7\n" + b"x" * 2000
DOCX_MIME = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
CREATE = "mutation($d:DocumentInput!){ createDocument(data:$d){ id agendaItemId } }"


class FakeBody:
    def __init__(self, data):
        self.buf = io.BytesIO(data)

    def iter_chunks(self, chunk_size=1024):
        while chunk := self.buf.read(chunk_size):
            yield chunk

    def close(self):
        pass


class FakeStorage:
    """In-memory stand-in for the S3 helpers in apps.documents.storage."""

    def __init__(self):
        self.objects = {}

    def head(self, key):
        if key not in self.objects:
            raise KeyError(key)
        return {"ContentLength": len(self.objects[key])}

    def open_stream(self, key):
        return FakeBody(self.objects[key])


@override_settings(MFA_REQUIRED=False)
class DocumentTestBase(TestCase):
    def setUp(self):
        self.fs = FakeStorage()
        for name in ("head", "open_stream"):
            p = mock.patch(f"apps.documents.storage.{name}", getattr(self.fs, name))
            p.start()
            self.addCleanup(p.stop)
        self.entity = Entity.objects.create(name="Acentria Group", entity_type="HOLDING")
        self.board = Board.objects.create(entity=self.entity, name="Main Board")
        mk = lambda email, role: User.objects.create_user(email, PW, first_name=email.split("@")[0], last_name="X", role=role)  # noqa: E731
        self.sec = mk("sec@example.com", "COMPANY_SECRETARY")
        self.cosec_unseated = mk("cs2@example.com", "COMPANY_SECRETARY")
        self.director = mk("dir@example.com", "DIRECTOR")
        self.presenter = mk("cfo@example.com", "EXECUTIVE")
        self.other_exec = mk("cro@example.com", "EXECUTIVE")
        start = datetime.date(2020, 1, 1)
        BoardMembership.objects.create(board=self.board, user=self.sec, position="SECRETARY", start_date=start, is_voting=False)
        BoardMembership.objects.create(board=self.board, user=self.director, position="MEMBER", start_date=start)
        self.meeting = Meeting.objects.create(board=self.board, title="Q1", starts_at=timezone.now() + datetime.timedelta(days=20),
                                              ends_at=timezone.now() + datetime.timedelta(days=20, hours=2))
        self.item = AgendaItem.objects.create(meeting=self.meeting, title="Financials", presenter=self.presenter)
        self.other_item = AgendaItem.objects.create(meeting=self.meeting, title="Risk", presenter=self.other_exec, order=2)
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

    def stored(self, data=PDF, key="documents/abc/paper.pdf", mime="application/pdf", name="paper.pdf", **over):
        self.fs.objects[key] = data
        f = {"fileKey": key, "fileName": name, "mimeType": mime, "sizeBytes": len(data),
             "sha256": hashlib.sha256(data).hexdigest()}
        f.update(over)
        return f

    def upload(self, user, item=None, file=None, **extra):
        d = {"title": "Paper", "meetingId": str(self.meeting.id), "file": file or self.stored()}
        if item:
            d["agendaItemId"] = str(item.id)
        d.update(extra)
        return self.gql(user, CREATE, {"d": d})


class UploadRightsTest(DocumentTestBase):
    def test_executive_uploads_only_to_items_they_present(self):
        self.assertIn("errors", self.upload(self.presenter))  # no agenda item
        self.assertIn("errors", self.upload(self.presenter, self.other_item))
        r = self.upload(self.presenter, self.item)
        self.assertNotIn("errors", r, r)
        self.assertEqual(r["data"]["createDocument"]["agendaItemId"], str(self.item.id))

    def test_agenda_item_must_belong_to_meeting(self):
        other = Meeting.objects.create(board=self.board, title="Q2", starts_at=timezone.now(), ends_at=timezone.now())
        r = self.upload(self.sec, self.item, meetingId=str(other.id))
        self.assertIn("errors", r)

    def test_presenter_sees_own_paper_before_publication_but_members_do_not(self):
        doc_id = self.upload(self.presenter, self.item)["data"]["createDocument"]["id"]
        self.assertTrue(visible_documents(self.presenter).filter(pk=doc_id).exists())
        self.assertFalse(visible_documents(self.director).filter(pk=doc_id).exists())
        self.assertFalse(visible_documents(self.other_exec).filter(pk=doc_id).exists())
        self.assertTrue(visible_documents(self.sec).filter(pk=doc_id).exists())
        # Recusal still wins.
        self.item.recused_users.add(self.presenter)
        self.assertFalse(visible_documents(self.presenter).filter(pk=doc_id).exists())

    def test_existing_rules_kept_after_publication(self):
        doc_id = self.upload(self.sec, self.item)["data"]["createDocument"]["id"]
        self.assertFalse(visible_documents(self.director).filter(pk=doc_id).exists())
        Meeting.objects.filter(pk=self.meeting.pk).update(pack_published_at=timezone.now())
        self.assertTrue(visible_documents(self.director).filter(pk=doc_id).exists())
        self.assertFalse(visible_documents(self.cosec_unseated).filter(pk=doc_id).exists())


class ConfidentialItemTest(DocumentTestBase):
    def test_confidential_item_papers_only_for_voting_members_managers_and_auditors(self):
        invitee = User.objects.create_user("inv@example.com", PW, first_name="I", last_name="X", role="OBSERVER")
        nonvoting = User.objects.create_user("nv@example.com", PW, first_name="N", last_name="X", role="DIRECTOR")
        auditor = User.objects.create_user("aud@example.com", PW, first_name="A", last_name="X", role="AUDITOR")
        BoardMembership.objects.create(board=self.board, user=invitee, position="INVITEE", start_date=datetime.date(2020, 1, 1))
        BoardMembership.objects.create(board=self.board, user=nonvoting, position="MEMBER", is_voting=False,
                                       start_date=datetime.date(2020, 1, 1))
        Meeting.objects.filter(pk=self.meeting.pk).update(pack_published_at=timezone.now())
        AgendaItem.objects.filter(pk=self.item.pk).update(is_confidential=True)
        doc = Document.objects.create(board=self.board, meeting=self.meeting, agenda_item=self.item, title="Confidential")
        open_doc = Document.objects.create(board=self.board, meeting=self.meeting, agenda_item=self.other_item, title="Open")
        sees = lambda u, d: visible_documents(u).filter(pk=d.pk).exists()  # noqa: E731
        for u in (self.director, self.sec, auditor):
            self.assertTrue(sees(u, doc), u.email)
        for u in (invitee, nonvoting):
            self.assertFalse(sees(u, doc), u.email)
            self.assertTrue(sees(u, open_doc), u.email)
        self.item.recused_users.add(self.director)
        self.assertFalse(sees(self.director, doc))


class IntegrityTest(DocumentTestBase):
    def test_sniffing(self):
        self.assertEqual(sniff_mime(b"%PDF-1.4"), "application/pdf")
        self.assertEqual(sniff_mime(b"\x89PNG\r\n\x1a\n...."), "image/png")
        self.assertEqual(sniff_mime(b"\xff\xd8\xff\xe0"), "image/jpeg")
        self.assertEqual(sniff_mime(b"PK\x03\x04"), "ooxml")
        self.assertIsNone(sniff_mime(b"MZ\x90\x00"))

    def assertRejected(self, file):
        r = self.upload(self.sec, self.item, file=file)
        self.assertIn("errors", r)
        self.assertFalse(Document.objects.exists())

    def test_missing_object_rejected(self):
        f = self.stored()
        del self.fs.objects[f["fileKey"]]
        self.assertRejected(f)

    def test_size_mismatch_rejected(self):
        self.assertRejected(self.stored(sizeBytes=len(PDF) + 1))

    def test_checksum_mismatch_rejected(self):
        self.assertRejected(self.stored(sha256="0" * 64))

    def test_mime_spoof_rejected(self):
        exe = b"MZ\x90\x00" + b"\x00" * 100
        self.assertRejected(self.stored(data=exe, name="paper.pdf"))
        self.assertRejected(self.stored(data=PDF, mime=DOCX_MIME, name="paper.docx"))

    def test_key_outside_upload_prefix_rejected(self):
        self.assertRejected(self.stored(key="watermarked/123/paper.pdf"))

    def test_ooxml_accepted(self):
        data = b"PK\x03\x04" + b"\x00" * 500
        r = self.upload(self.sec, self.item, file=self.stored(data=data, key="documents/x/p.docx", mime=DOCX_MIME, name="p.docx"))
        self.assertNotIn("errors", r, r)

    def test_new_version_is_verified(self):
        doc_id = self.upload(self.sec, self.item)["data"]["createDocument"]["id"]
        q = "mutation($id:ID!,$f:FileInput!){ addDocumentVersion(documentId:$id, file:$f){ id } }"
        bad = self.stored(key="documents/v2/paper.pdf", sha256="f" * 64)
        self.assertIn("errors", self.gql(self.sec, q, {"id": doc_id, "f": bad}))
        good = self.stored(data=PDF + b"v2", key="documents/v2/paper.pdf")
        self.assertNotIn("errors", self.gql(self.sec, q, {"id": doc_id, "f": good}))
        self.assertEqual(DocumentVersion.objects.filter(document_id=doc_id).count(), 2)


class RecordsControlsTest(DocumentTestBase):
    def setUp(self):
        super().setUp()
        Meeting.objects.filter(pk=self.meeting.pk).update(pack_published_at=timezone.now())
        self.doc = Document.objects.create(board=self.board, meeting=self.meeting, title="Old pack",
                                           retention_until=timezone.localdate() - datetime.timedelta(days=1))
        self.version = DocumentVersion.objects.create(document=self.doc, version_number=1, file_key="documents/k/a.pdf",
                                                      file_name="a.pdf", mime_type="application/pdf", size_bytes=1, sha256="0" * 64)
        self.keep = Document.objects.create(board=self.board, title="Current", retention_until=timezone.localdate() + datetime.timedelta(days=30))
        self.held = Document.objects.create(board=self.board, title="Held", legal_hold=True,
                                            retention_until=timezone.localdate() - datetime.timedelta(days=1))

    DUE = "{ documentsDueForDisposal{ id } }"
    APPROVE = "mutation($id:ID!){ approveDocumentDisposal(id:$id) }"

    def test_disposal_list_and_approval(self):
        r = self.gql(self.sec, self.DUE)
        self.assertEqual([d["id"] for d in r["data"]["documentsDueForDisposal"]], [str(self.doc.id)])
        self.assertEqual(self.gql(self.director, self.DUE)["data"]["documentsDueForDisposal"], [])
        self.assertIn("errors", self.gql(self.director, self.APPROVE, {"id": str(self.doc.id)}))
        self.assertIn("errors", self.gql(self.sec, self.APPROVE, {"id": str(self.keep.id)}))  # not past retention
        self.assertIn("errors", self.gql(self.sec, self.APPROVE, {"id": str(self.held.id)}))  # legal hold
        r = self.gql(self.sec, self.APPROVE, {"id": str(self.doc.id)})
        self.assertNotIn("errors", r, r)
        self.doc.refresh_from_db()
        self.assertIsNotNone(self.doc.disposal_approved_at)
        self.assertEqual(self.doc.disposal_approved_by, self.sec)
        self.assertIsNotNone(self.doc.deleted_at)  # soft delete only
        self.assertTrue(Document.objects.filter(pk=self.doc.pk).exists())
        self.assertTrue(AuditLog.objects.filter(action="DOCUMENT_DISPOSAL_APPROVED").exists())

    def test_annotation_create_delete_audited(self):
        r = self.gql(self.director, 'mutation($v:ID!){ addAnnotation(versionId:$v, note:"Query on reserves", page:2){ id } }',
                     {"v": str(self.version.id)})
        self.assertNotIn("errors", r, r)
        aid = r["data"]["addAnnotation"]["id"]
        log = AuditLog.objects.get(action="ANNOTATION_CREATED")
        self.assertNotIn("reserves", json.dumps(log.metadata))  # note text stays private
        self.assertTrue(self.gql(self.director, "mutation($id:ID!){ deleteAnnotation(id:$id) }", {"id": aid})["data"]["deleteAnnotation"])
        self.assertFalse(Annotation.objects.exists())
        self.assertTrue(AuditLog.objects.filter(action="ANNOTATION_DELETED").exists())

    def test_folder_creation_audited(self):
        r = self.gql(self.sec, 'mutation($b:ID!){ createFolder(name:"Charters", boardId:$b){ id } }', {"b": str(self.board.id)})
        self.assertNotIn("errors", r, r)
        self.assertTrue(Folder.objects.filter(name="Charters").exists())
        self.assertTrue(AuditLog.objects.filter(action="FOLDER_CREATED").exists())

    def test_legal_hold_limited_to_board_managers_and_audited(self):
        q = "mutation($id:ID!,$on:Boolean!){ setLegalHold(id:$id, on:$on){ legalHold } }"
        self.assertIn("errors", self.gql(self.cosec_unseated, q, {"id": str(self.doc.id), "on": True}))
        self.assertNotIn("errors", self.gql(self.sec, q, {"id": str(self.doc.id), "on": True}))
        self.assertNotIn("errors", self.gql(self.sec, q, {"id": str(self.doc.id), "on": False}))
        self.assertEqual(AuditLog.objects.filter(action__in=["LEGAL_HOLD_ON", "LEGAL_HOLD_OFF"]).count(), 2)

    def test_download_only_for_board_managers_when_view_only(self):
        self.assertFalse(self.doc.allow_download)
        q = "query($id:ID!){ document(id:$id){ canDownload } }"
        self.assertFalse(self.gql(self.director, q, {"id": str(self.doc.id)})["data"]["document"]["canDownload"])
        self.assertTrue(self.gql(self.sec, q, {"id": str(self.doc.id)})["data"]["document"]["canDownload"])
        r = self.gql(self.director, "mutation($id:ID!){ documentLink(documentId:$id, download:true){ url } }", {"id": str(self.doc.id)})
        self.assertIn("errors", r)
