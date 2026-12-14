from datetime import date

import strawberry
import strawberry_django
from strawberry import auto

from apps.accounts.types import UserType
from apps.approvals.pending import PendingApproval, pending_approval_for

from .models import Annotation, Document, DocumentAccessLog, DocumentVersion, Folder


@strawberry_django.type(DocumentVersion)
class DocumentVersionType:
    id: auto
    version_number: auto
    file_name: auto
    mime_type: auto
    size_bytes: auto
    sha256: auto
    change_note: auto
    page_count: auto
    created_at: auto
    created_by: UserType | None


@strawberry_django.type(Document)
class DocumentType:
    id: auto
    title: auto
    description: auto
    doc_type: auto
    classification: auto
    allow_download: auto
    watermark: auto
    retention_until: auto
    legal_hold: auto
    disposal_approved_at: auto
    created_at: auto
    updated_at: auto
    author: UserType | None
    current_version: DocumentVersionType | None
    versions: list[DocumentVersionType]

    @strawberry_django.field(only=["meeting_id"])
    def meeting_id(self, root: Document) -> strawberry.ID | None:
        return strawberry.ID(str(root.meeting_id)) if root.meeting_id else None

    @strawberry_django.field(only=["board_id"])
    def board_id(self, root: Document) -> strawberry.ID | None:
        return strawberry.ID(str(root.board_id)) if root.board_id else None

    @strawberry_django.field(only=["agenda_item_id"])
    def agenda_item_id(self, root: Document) -> strawberry.ID | None:
        return strawberry.ID(str(root.agenda_item_id)) if root.agenda_item_id else None

    @strawberry_django.field
    def can_download(self, root: Document, info: strawberry.Info) -> bool:
        """M04-R6: the paper allows it, or the user is the chair/secretary of its board."""
        from apps.entities.access import can_manage_board

        return root.allow_download or bool(root.board_id and can_manage_board(info.context.request.user, root.board_id))

    @strawberry_django.field
    def read_by_me(self, root: Document, info: strawberry.Info) -> bool:
        from apps.core.request_cache import memo, memo_active

        user = info.context.request.user
        if memo_active():  # one query per request for a list of papers, not one per paper
            return root.pk in memo(("documents_read_by", user.pk), lambda: set(
                DocumentAccessLog.objects.filter(user=user).order_by().values_list("document_id", flat=True).distinct()))
        return root.access_logs.filter(user=user).exists()

    @strawberry_django.field(only=["board_id"])
    def board_name(self, root: Document) -> str | None:
        return root.board.name if root.board_id else None

    @strawberry_django.field(description="Records controls (archive, place a legal hold, request its removal).")
    def can_manage_record(self, root: Document, info: strawberry.Info) -> bool:
        from .services import can_manage_record

        return can_manage_record(info.context.request.user, root)

    @strawberry_django.field(description="M04-R7: may the viewer archive this record (manager, not under legal hold).")
    def can_archive(self, root: Document, info: strawberry.Info) -> bool:
        from .services import can_archive

        return can_archive(info.context.request.user, root)

    @strawberry_django.field(description="May the viewer upload a new version of this document.")
    def can_add_version(self, root: Document, info: strawberry.Info) -> bool:
        from .services import can_add_version

        return can_add_version(info.context.request.user, root)

    @strawberry_django.field(description="M04: read receipts and access log (board chair/secretary; auditors).")
    def can_view_read_receipts(self, root: Document, info: strawberry.Info) -> bool:
        from .services import can_view_read_receipts

        return can_view_read_receipts(info.context.request.user, root)

    @strawberry_django.field(only=["folder_id"])
    def folder_id(self, root: Document) -> strawberry.ID | None:
        return strawberry.ID(str(root.folder_id)) if root.folder_id else None

    @strawberry_django.field(description="MC6 maker: may the viewer put this record forward for disposal.")
    def can_submit_disposal(self, root: Document, info: strawberry.Info) -> bool:
        from .services import can_submit_disposal

        return can_submit_disposal(info.context.request.user, root)

    @strawberry_django.field(description="MC6 request awaiting Group Legal, shown to the record's managers.")
    def disposal_approval(self, root: Document, info: strawberry.Info) -> PendingApproval | None:
        return _pending_for_managers(root, info, "MC6_DISPOSE_RECORD")

    @strawberry_django.field(description="MC7 request awaiting Group Legal, shown to the record's managers.")
    def legal_hold_removal_approval(self, root: Document, info: strawberry.Info) -> PendingApproval | None:
        return _pending_for_managers(root, info, "MC7_REMOVE_LEGAL_HOLD")


def _pending_for_managers(doc: Document, info: strawberry.Info, code: str) -> PendingApproval | None:
    from .services import can_manage_record, can_submit_disposal

    user = info.context.request.user
    if not (can_manage_record(user, doc) or can_submit_disposal(user, doc)):
        return None
    return pending_approval_for(doc, code)


@strawberry_django.type(Folder)
class FolderType:
    id: auto
    name: auto
    classification: auto
    children: list["FolderType"]

    @strawberry_django.field(only=["board_id"])
    def board_id(self, root: Folder) -> strawberry.ID | None:
        return strawberry.ID(str(root.board_id)) if root.board_id else None

    @strawberry_django.field(only=["board_id"])
    def board_name(self, root: Folder) -> str | None:
        return root.board.name if root.board_id else None


@strawberry_django.type(Annotation)
class AnnotationType:
    id: auto
    page: auto
    x: auto
    y: auto
    highlighted_text: auto
    note: auto
    shared_with_board: auto
    created_at: auto
    user: UserType

    @strawberry_django.field(only=["user_id"], description="Only the author may delete a note.")
    def can_delete(self, root: Annotation, info: strawberry.Info) -> bool:
        return root.user_id == info.context.request.user.id


@strawberry_django.type(DocumentAccessLog)
class DocumentAccessLogType:
    id: auto
    user: UserType
    action: auto
    at: auto


@strawberry.type
class UploadTicket:
    upload_url: str
    file_key: str
    headers: strawberry.scalars.JSON
    expires_in_seconds: int


@strawberry.type
class DownloadLink:
    url: str
    expires_in_seconds: int
    watermarked: bool


@strawberry.type
class ReadStatus:
    user: UserType
    position: str
    opened: bool
    last_opened_at: str | None
    times_opened: int


@strawberry.input
class FileInput:
    file_key: str
    file_name: str
    mime_type: str
    size_bytes: int
    sha256: str


@strawberry.input
class DocumentInput:
    title: str
    file: FileInput
    doc_type: str = "BOARD_PAPER"
    classification: str = "CONFIDENTIAL"
    description: str = ""
    board_id: strawberry.ID | None = None
    folder_id: strawberry.ID | None = None
    meeting_id: strawberry.ID | None = None
    agenda_item_id: strawberry.ID | None = None
    allow_download: bool = False
    watermark: bool = True
    retention_until: date | None = None
