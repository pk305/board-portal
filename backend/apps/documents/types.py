from datetime import date

import strawberry
import strawberry_django
from strawberry import auto

from apps.accounts.types import UserType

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
        return root.access_logs.filter(user=info.context.request.user).exists()


@strawberry_django.type(Folder)
class FolderType:
    id: auto
    name: auto
    classification: auto
    children: list["FolderType"]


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
    opened: bool
    last_opened_at: str | None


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
