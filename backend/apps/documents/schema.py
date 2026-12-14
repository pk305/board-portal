import logging
from datetime import timedelta

import strawberry
from django.conf import settings
from django.db import transaction
from django.db.models import Count, Max, Q
from django.utils import timezone
from strawberry.types import Info

from apps.approvals import services as approvals
from apps.audit.services import log_event
from apps.core.errors import PermissionDenied, ValidationFailed
from apps.core.models import Classification
from apps.core.permissions import IsAuthenticated, get_user
from apps.core.types import check_choice
from apps.entities.access import assert_can_manage_board, can_manage_board, visible_board_ids
from apps.entities.models import BoardMembership

from . import services, storage
from .integrity import verify_upload
from .access import get_document_for, visible_documents
from .models import Annotation, Document, DocumentAccessLog, DocumentVersion, Folder
from .types import (
    AnnotationType,
    DocumentAccessLogType,
    DocumentInput,
    DocumentType,
    DocumentVersionType,
    DownloadLink,
    FileInput,
    FolderType,
    ReadStatus,
    UploadTicket,
)
from .watermark import watermark_pdf

logger = logging.getLogger(__name__)


def _default_retention(doc_type: str):
    years = settings.DEFAULT_RETENTION_YEARS.get(doc_type, settings.DEFAULT_RETENTION_YEARS["OTHER"])
    return None if years == 0 else timezone.localdate() + timedelta(days=365 * years)


def _validate_file(f: FileInput):
    if f.mime_type not in settings.ALLOWED_UPLOAD_MIME_TYPES:
        raise ValidationFailed("File type not allowed.")
    if f.size_bytes <= 0 or f.size_bytes > settings.MAX_UPLOAD_BYTES:
        raise ValidationFailed("File is too large.")
    if len(f.sha256) != 64 or any(c not in "0123456789abcdefABCDEF" for c in f.sha256):
        raise ValidationFailed("A SHA-256 checksum is required.")
    # M04-R1: check the stored object itself - existence, size, checksum and content type.
    verify_upload(f.file_key, f.size_bytes, f.sha256, f.mime_type, f.file_name)


def _can_upload(user, board_id, agenda_item=None) -> bool:
    return services.can_upload(user, board_id, agenda_item)


def _can_manage_record(user, doc) -> bool:
    return services.can_manage_record(user, doc)


def _clean_name(value: str, label: str, max_length: int) -> str:
    value = (value or "").strip()
    if not value:
        raise ValidationFailed(f"{label} is required.")
    if len(value) > max_length:
        raise ValidationFailed(f"{label} must be {max_length} characters or fewer.")
    return value


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def documents(
        self,
        info: Info,
        board_id: strawberry.ID | None = None,
        meeting_id: strawberry.ID | None = None,
        folder_id: strawberry.ID | None = None,
        doc_type: str | None = None,
        search: str | None = None,
    ) -> list[DocumentType]:
        qs = visible_documents(get_user(info)).select_related("current_version", "author", "board", "agenda_item")
        if board_id:
            qs = qs.filter(board_id=board_id)
        if meeting_id:
            qs = qs.filter(meeting_id=meeting_id)
        if folder_id:
            qs = qs.filter(folder_id=folder_id)
        if doc_type:
            qs = qs.filter(doc_type=doc_type)
        if search:
            qs = qs.filter(title__icontains=search)
        return list(qs[:300])

    @strawberry.field(permission_classes=[IsAuthenticated])
    def document(self, info: Info, id: strawberry.ID) -> DocumentType:
        return get_document_for(get_user(info), id)

    @strawberry.field(permission_classes=[IsAuthenticated])
    def folders(self, info: Info, board_id: strawberry.ID | None = None) -> list[FolderType]:
        user = get_user(info)
        qs = Folder.objects.filter(parent__isnull=True)
        qs = qs.filter(board__isnull=True) | qs.filter(board_id__in=visible_board_ids(user))
        if board_id:
            qs = qs.filter(board_id=board_id)
        return list(qs)

    @strawberry.field(permission_classes=[IsAuthenticated])
    def annotations(self, info: Info, version_id: strawberry.ID) -> list[AnnotationType]:
        user = get_user(info)
        version = DocumentVersion.objects.select_related("document").get(pk=version_id)
        get_document_for(user, version.document_id)
        qs = version.annotations.filter(user=user) | version.annotations.filter(shared_with_board=True)
        return list(qs.select_related("user").distinct())

    @strawberry.field(permission_classes=[IsAuthenticated])
    def document_read_status(self, info: Info, document_id: strawberry.ID) -> list[ReadStatus]:
        """Read receipts: which current board members have opened a paper (M04: chair and secretary;
        auditors read-only)."""
        user = get_user(info)
        doc = get_document_for(user, document_id)
        if not services.can_view_read_receipts(user, doc):
            raise PermissionDenied("Only the chair or secretary of this board can see read receipts.")
        today = timezone.localdate()
        seats = (BoardMembership.objects.filter(board_id=doc.board_id, start_date__lte=today)
                 .filter(Q(end_date__isnull=True) | Q(end_date__gte=today)).select_related("user")
                 .order_by("user__last_name", "user__first_name"))
        if doc.agenda_item_id:  # M04-R4: recused members cannot see the paper, so are not expected to read it
            seats = seats.exclude(user__in=doc.agenda_item.recused_users.all())
        opens = {r["user_id"]: r for r in DocumentAccessLog.objects.filter(document=doc).values("user_id")
                 .annotate(last=Max("at"), n=Count("id"))}
        result, seen = [], set()
        for m in seats:
            if m.user_id in seen:
                continue
            seen.add(m.user_id)
            o = opens.get(m.user_id)
            result.append(ReadStatus(user=m.user, position=m.get_position_display(), opened=bool(o),
                                     last_opened_at=o["last"].isoformat() if o else None, times_opened=o["n"] if o else 0))
        return result

    @strawberry.field(permission_classes=[IsAuthenticated],
                      description="May the viewer create folders and upload to the group-wide library.")
    def can_manage_group_library(self, info: Info) -> bool:
        return services.can_manage_group_library(get_user(info))

    @strawberry.field(permission_classes=[IsAuthenticated])
    def document_access_log(self, info: Info, document_id: strawberry.ID) -> list[DocumentAccessLogType]:
        user = get_user(info)
        doc = get_document_for(user, document_id)
        if not services.can_view_read_receipts(user, doc):  # board chair/secretary (M04) and auditors
            raise PermissionDenied()
        return list(DocumentAccessLog.objects.filter(document_id=document_id).select_related("user")[:500])

    @strawberry.field(permission_classes=[IsAuthenticated])
    def documents_due_for_disposal(self, info: Info) -> list[DocumentType]:
        """M04-R9: records past their retention date, not on legal hold and not yet disposed of, that the
        viewer (the company secretary) may put forward for disposal. Includes records already awaiting
        Group Legal (see disposalApproval)."""
        user = get_user(info)
        qs = services.due_for_disposal(visible_documents(user)).filter(services.disposal_scope_q(user))
        return list(qs.select_related("current_version", "author", "board").order_by("retention_until")[:500])


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def request_upload_url(self, info: Info, file_name: str, mime_type: str, size_bytes: int) -> UploadTicket:
        get_user(info)
        if mime_type not in settings.ALLOWED_UPLOAD_MIME_TYPES:
            raise ValidationFailed("File type not allowed.")
        if size_bytes > settings.MAX_UPLOAD_BYTES:
            raise ValidationFailed("File is too large.")
        key = storage.new_key("documents", file_name)
        url, headers = storage.presign_upload(key, mime_type)
        return UploadTicket(upload_url=url, file_key=key, headers=headers,
                            expires_in_seconds=settings.PRESIGNED_URL_TTL_SECONDS * 5)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def create_document(self, info: Info, data: DocumentInput) -> DocumentType:
        user = get_user(info)
        from apps.meetings.models import AgendaItem, Meeting

        board_id, meeting_id, item = data.board_id, data.meeting_id, None
        if data.agenda_item_id:
            item = AgendaItem.objects.select_related("meeting").filter(pk=data.agenda_item_id).first()
            if item is None or (meeting_id and str(item.meeting_id) != str(meeting_id)):
                raise ValidationFailed("The agenda item does not belong to this meeting.")
            meeting_id = item.meeting_id
        if meeting_id:
            meeting_board = Meeting.objects.filter(pk=meeting_id).values_list("board_id", flat=True).first()
            if meeting_board is None or (board_id and str(board_id) != str(meeting_board)):
                raise ValidationFailed("The meeting does not belong to this board.")
            board_id = meeting_board
        if not _can_upload(user, board_id, item):
            raise PermissionDenied("You cannot upload papers here. Executives upload only to agenda items they present.")
        check_choice(data.doc_type, Document.DocType, "doc_type")
        check_choice(data.classification, Classification, "classification")
        title = _clean_name(data.title, "A title", 255)
        if data.folder_id:
            folder = Folder.objects.filter(pk=data.folder_id).first()
            if folder is None or str(folder.board_id or "") != str(board_id or ""):
                raise ValidationFailed("The folder belongs to a different library.")
        _validate_file(data.file)
        with transaction.atomic():
            doc = Document.objects.create(
                title=title, description=data.description, doc_type=data.doc_type,
                classification=data.classification, board_id=board_id, folder_id=data.folder_id,
                meeting_id=meeting_id, agenda_item_id=item.id if item else None, author=user,
                allow_download=data.allow_download, watermark=data.watermark,
                retention_until=data.retention_until or _default_retention(data.doc_type), created_by=user,
            )
            v = DocumentVersion.objects.create(document=doc, version_number=1, created_by=user, **strawberry.asdict(data.file))
            doc.current_version = v
            doc.save(update_fields=["current_version"])
        log_event("DOCUMENT_UPLOADED", actor=user, obj=doc, metadata={"sha256": v.sha256})
        return doc

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def add_document_version(self, info: Info, document_id: strawberry.ID, file: FileInput, change_note: str) -> DocumentType:
        user = get_user(info)
        doc = get_document_for(user, document_id)
        if doc.legal_hold:
            raise ValidationFailed("This record is under legal hold, so no new version can be added until the hold is lifted.")
        if not services.can_add_version(user, doc):
            raise PermissionDenied("You cannot upload a new version of this document.")
        change_note = _clean_name(change_note, "A change note", 500)  # M04: a change note per version
        _validate_file(file)
        with transaction.atomic():
            Document.objects.select_for_update().get(pk=doc.pk)  # serialise version numbering
            n = (doc.versions.order_by("-version_number").values_list("version_number", flat=True).first() or 0) + 1
            v = DocumentVersion.objects.create(document=doc, version_number=n, change_note=change_note,
                                               created_by=user, **strawberry.asdict(file))
            doc.current_version = v
            doc.save(update_fields=["current_version", "updated_at"])
        log_event("DOCUMENT_VERSION_ADDED", actor=user, obj=doc, metadata={"version": n, "sha256": v.sha256})
        return doc

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def document_link(self, info: Info, document_id: strawberry.ID, download: bool = False,
                      version_id: strawberry.ID | None = None) -> DownloadLink:
        """Short-lived link for the secure viewer (or download if permitted). Watermarks PDFs per user."""
        user = get_user(info)
        doc = get_document_for(user, document_id)
        if download and not (doc.allow_download or (doc.board_id and can_manage_board(user, doc.board_id))):
            raise PermissionDenied("This paper is view-only.")
        version = doc.versions.get(pk=version_id) if version_id else doc.current_version
        if version is None:
            raise ValidationFailed("No file attached.")
        key, watermarked = version.file_key, False
        if doc.watermark and version.mime_type == "application/pdf":
            try:
                stamp = f"{user.get_full_name() or user.email} | {timezone.localtime():%d %b %Y %H:%M} | {doc.get_classification_display()}"
                key = storage.new_key(f"watermarked/{user.id}", version.file_name)
                storage.put_bytes(key, watermark_pdf(storage.get_bytes(version.file_key), stamp), version.mime_type)
                watermarked = True
            except Exception:  # noqa: BLE001 - fail closed: no un-watermarked copy
                logger.exception("Watermarking failed for %s", version.id)
                raise ValidationFailed("The document could not be prepared. Please try again.") from None
        action = DocumentAccessLog.Action.DOWNLOAD if download else DocumentAccessLog.Action.VIEW
        DocumentAccessLog.objects.create(document=doc, version=version, user=user, action=action)
        log_event(f"DOCUMENT_{action}", actor=user, obj=doc, metadata={"version": version.version_number})
        return DownloadLink(url=storage.presign_download(key, version.file_name, inline=not download),
                            expires_in_seconds=settings.PRESIGNED_URL_TTL_SECONDS, watermarked=watermarked)

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def add_annotation(self, info: Info, version_id: strawberry.ID, note: str, page: int = 1,
                       x: float | None = None, y: float | None = None, highlighted_text: str = "",
                       shared_with_board: bool = False) -> AnnotationType:
        user = get_user(info)
        version = DocumentVersion.objects.get(pk=version_id)
        doc = get_document_for(user, version.document_id)
        note = _clean_name(note, "A note", 5000)
        if page < 1:
            raise ValidationFailed("Page must be 1 or more.")
        a = Annotation.objects.create(version=version, user=user, note=note, page=page, x=x, y=y,
                                      highlighted_text=highlighted_text, shared_with_board=shared_with_board,
                                      created_by=user)
        # S2: logged without the note text (annotations are private, M04-R10).
        log_event("ANNOTATION_CREATED", actor=user, obj=doc, metadata={
            "annotation": str(a.id), "version": version.version_number, "page": page, "shared": shared_with_board})
        return a

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def delete_annotation(self, info: Info, id: strawberry.ID) -> bool:
        user = get_user(info)
        a = Annotation.objects.select_related("version__document").filter(pk=id, user=user).first()
        if a is None:
            return False
        doc, meta = a.version.document, {"annotation": str(a.id), "version": a.version.version_number, "page": a.page}
        a.delete()
        log_event("ANNOTATION_DELETED", actor=user, obj=doc, metadata=meta)
        return True

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def archive_document(self, info: Info, id: strawberry.ID) -> bool:
        user = get_user(info)
        doc = get_document_for(user, id)
        if not _can_manage_record(user, doc):
            raise PermissionDenied()
        if doc.legal_hold:  # M04-R7
            raise ValidationFailed("This document is under legal hold, so it cannot be archived.")
        doc.deleted_at = timezone.now()
        doc.save(update_fields=["deleted_at", "updated_at"])
        log_event("DOCUMENT_ARCHIVED", actor=user, obj=doc)
        return True

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def set_legal_hold(self, info: Info, id: strawberry.ID, on: bool) -> DocumentType:
        """Placing a legal hold is immediate (it protects the record). Removing one needs Group Legal's
        approval (MC7): use requestLegalHoldRemoval."""
        user = get_user(info)
        doc = get_document_for(user, id)
        if not _can_manage_record(user, doc):
            raise PermissionDenied()
        if doc.legal_hold == on:
            return doc
        if not on:
            raise ValidationFailed("Removing a legal hold needs Group Legal's approval. Submit the removal with a reason.")
        doc.legal_hold = True
        doc.save(update_fields=["legal_hold", "updated_at"])
        log_event("LEGAL_HOLD_ON", actor=user, obj=doc)
        return doc

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def request_legal_hold_removal(self, info: Info, id: strawberry.ID, reason: str) -> DocumentType:
        """MC7 maker step: the hold stays on until Group Legal approves (see legalHoldRemovalApproval)."""
        user = get_user(info)
        doc = get_document_for(user, id)
        approvals.submit(user, "MC7_REMOVE_LEGAL_HOLD", doc, {}, reason)
        return doc

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def create_folder(self, info: Info, name: str, board_id: strawberry.ID | None = None,
                      parent_id: strawberry.ID | None = None, classification: str = "INTERNAL") -> FolderType:
        user = get_user(info)
        if board_id:
            assert_can_manage_board(user, board_id)
        elif not services.can_manage_group_library(user):
            raise PermissionDenied()
        name = _clean_name(name, "A folder name", 200)
        check_choice(classification, Classification, "classification")
        if parent_id:
            parent = Folder.objects.filter(pk=parent_id).first()
            if parent is None or str(parent.board_id or "") != str(board_id or ""):
                raise ValidationFailed("The parent folder belongs to a different library.")
        folder = Folder.objects.create(name=name, board_id=board_id, parent_id=parent_id,
                                       classification=classification, created_by=user)
        log_event("FOLDER_CREATED", actor=user, obj=folder, metadata={"board": str(board_id) if board_id else None})
        return folder

    @strawberry.mutation(permission_classes=[IsAuthenticated])
    def submit_document_disposal(self, info: Info, id: strawberry.ID, reason: str) -> DocumentType:
        """MC6 maker step (M04-R9, M04-R11): the company secretary puts a record past its retention date
        forward for disposal. Nothing changes until Group Legal approves (see disposalApproval); approval
        archives the record, never a hard delete (S5)."""
        user = get_user(info)
        doc = get_document_for(user, id)
        approvals.submit(user, "MC6_DISPOSE_RECORD", doc, {}, reason)
        return doc


__all__ = ["Query", "Mutation", "DocumentVersionType"]
