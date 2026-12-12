"""S3-compatible object storage (AWS S3, MinIO, Azure via gateway).

Files never pass through the API: clients upload/download with short-lived
pre-signed URLs; objects are encrypted at rest with SSE (A.8.24).
"""
import uuid
from functools import lru_cache

import boto3
from botocore.config import Config
from django.conf import settings


@lru_cache
def _client(public: bool = False):
    return boto3.client(
        "s3",
        endpoint_url=settings.STORAGE_PUBLIC_ENDPOINT_URL if public else settings.STORAGE_ENDPOINT_URL,
        aws_access_key_id=settings.STORAGE_ACCESS_KEY,
        aws_secret_access_key=settings.STORAGE_SECRET_KEY,
        region_name=settings.STORAGE_REGION,
        config=Config(signature_version="s3v4"),
    )


def new_key(prefix: str, file_name: str) -> str:
    safe = "".join(c for c in file_name if c.isalnum() or c in "._-")[-120:] or "file"
    return f"{prefix}/{uuid.uuid4().hex}/{safe}"


def presign_upload(key: str, mime_type: str) -> tuple[str, dict]:
    headers = {"Content-Type": mime_type, "x-amz-server-side-encryption": settings.STORAGE_SSE}
    url = _client(public=True).generate_presigned_url(
        "put_object",
        Params={"Bucket": settings.STORAGE_BUCKET, "Key": key, "ContentType": mime_type,
                "ServerSideEncryption": settings.STORAGE_SSE},
        ExpiresIn=settings.PRESIGNED_URL_TTL_SECONDS * 5,
    )
    return url, headers


def presign_download(key: str, file_name: str, inline: bool = True) -> str:
    disposition = "inline" if inline else "attachment"
    return _client(public=True).generate_presigned_url(
        "get_object",
        Params={"Bucket": settings.STORAGE_BUCKET, "Key": key,
                "ResponseContentDisposition": f'{disposition}; filename="{file_name}"'},
        ExpiresIn=settings.PRESIGNED_URL_TTL_SECONDS,
    )


def head(key: str) -> dict:
    return _client().head_object(Bucket=settings.STORAGE_BUCKET, Key=key)


def get_bytes(key: str) -> bytes:
    return _client().get_object(Bucket=settings.STORAGE_BUCKET, Key=key)["Body"].read()


def put_bytes(key: str, data: bytes, mime_type: str):
    _client().put_object(Bucket=settings.STORAGE_BUCKET, Key=key, Body=data, ContentType=mime_type,
                         ServerSideEncryption=settings.STORAGE_SSE)


def open_stream(key: str):
    """Streaming body of an object (botocore StreamingBody: .iter_chunks(), .close())."""
    return _client().get_object(Bucket=settings.STORAGE_BUCKET, Key=key)["Body"]
