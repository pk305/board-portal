"""Server-side checks of uploaded files (M04-R1, W3 step 1; ISO/IEC 27001 A.8.24).

The browser uploads straight to object storage, so nothing it declares is trusted:
the object must exist under the upload prefix, its size must match, its SHA-256
(streamed from storage) must equal the declared checksum, and its first bytes
must match the declared type.
"""
import hashlib
import logging

from django.conf import settings

from apps.core.errors import ValidationFailed

from . import storage

logger = logging.getLogger(__name__)

UPLOAD_PREFIX = "documents/"

OOXML_TYPES = {
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document": ".docx",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet": ".xlsx",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation": ".pptx",
}


def sniff_mime(head: bytes) -> str | None:
    """Family of the file from its magic bytes: application/pdf, image/png, image/jpeg or 'ooxml'."""
    if head.startswith(b"%PDF-"):
        return "application/pdf"
    if head.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if head.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if head.startswith(b"PK\x03\x04"):
        return "ooxml"
    return None


def mime_matches(declared: str, head: bytes, file_name: str = "") -> bool:
    sniffed = sniff_mime(head)
    if declared in OOXML_TYPES:
        return sniffed == "ooxml" and (not file_name or file_name.lower().endswith(OOXML_TYPES[declared]))
    return sniffed == declared


def verify_upload(file_key: str, size_bytes: int, sha256: str, mime_type: str, file_name: str = "") -> None:
    """Raise ValidationFailed unless the stored object matches what the client declared."""
    if not file_key.startswith(UPLOAD_PREFIX) or ".." in file_key:
        raise ValidationFailed("Invalid upload reference.")
    if mime_type not in settings.ALLOWED_UPLOAD_MIME_TYPES:
        raise ValidationFailed("File type not allowed.")
    try:
        meta = storage.head(file_key)
    except Exception:  # noqa: BLE001 - missing object or storage error: refuse
        logger.warning("Upload %s not found in storage", file_key)
        raise ValidationFailed("The uploaded file was not found. Please upload it again.") from None
    if int(meta.get("ContentLength", -1)) != size_bytes:
        raise ValidationFailed("The uploaded file size does not match.")
    digest, first = hashlib.sha256(), b""
    try:
        body = storage.open_stream(file_key)
        try:
            for chunk in body.iter_chunks(chunk_size=1024 * 1024):
                if len(first) < 16:
                    first += chunk[: 16 - len(first)]
                digest.update(chunk)
        finally:
            body.close()
    except Exception:  # noqa: BLE001
        logger.exception("Could not read upload %s", file_key)
        raise ValidationFailed("The uploaded file could not be verified. Please try again.") from None
    if digest.hexdigest() != sha256.lower():
        raise ValidationFailed("The file checksum does not match; the upload may be corrupted.")
    if not mime_matches(mime_type, first, file_name):
        raise ValidationFailed("The file content does not match its declared type.")
