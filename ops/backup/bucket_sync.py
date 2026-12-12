"""Copy the papers bucket to a local mirror (pull) or from the mirror to a bucket (push).

Called by backup.sh and restore.sh; uses the same STORAGE_* settings as the API.
Never prints credentials.

  pull --mirror DIR --manifest FILE         download new or changed objects; write key/size/sha256 manifest
  push --mirror DIR --manifest FILE --bucket NAME   upload every manifest object after checking its sha256

The mirror only grows: an object deleted from the bucket stays in the mirror, so a
ransomware deletion cannot propagate into the backups.
"""
import argparse
import hashlib
import os
import sys
from pathlib import Path

import boto3
from botocore.config import Config


def client():
    return boto3.client(
        "s3",
        endpoint_url=os.environ.get("STORAGE_ENDPOINT_URL", "http://localhost:9000"),
        aws_access_key_id=os.environ.get("STORAGE_ACCESS_KEY", "minioadmin"),
        aws_secret_access_key=os.environ.get("STORAGE_SECRET_KEY", "minioadmin"),
        region_name=os.environ.get("STORAGE_REGION", "af-south-1"),
        config=Config(signature_version="s3v4", connect_timeout=5, read_timeout=60, retries={"max_attempts": 3}),
    )


def safe_path(mirror: Path, key: str) -> Path:
    p = (mirror / "data" / key).resolve()
    p.relative_to((mirror / "data").resolve())  # raises on '..' or absolute keys
    return p


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_index(path: Path) -> dict[str, tuple[str, int, str]]:
    idx = {}
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            key, etag, size, sha = line.split("\t")
            idx[key] = (etag, int(size), sha)
    return idx


def pull(mirror: Path, manifest: Path, bucket: str) -> int:
    s3 = client()
    mirror.mkdir(parents=True, exist_ok=True)
    index_path = mirror / "index.tsv"
    index = read_index(index_path)
    fetched = total = nbytes = 0
    lines = []
    for page in s3.get_paginator("list_objects_v2").paginate(Bucket=bucket):
        for obj in page.get("Contents", []):
            key, etag, size = obj["Key"], obj["ETag"].strip('"'), int(obj["Size"])
            dest = safe_path(mirror, key)
            cached = index.get(key)
            if not (cached and cached[0] == etag and cached[1] == size and dest.exists() and dest.stat().st_size == size):
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_name(dest.name + ".part")
                s3.download_file(bucket, key, str(tmp))
                os.replace(tmp, dest)
                index[key] = (etag, size, sha256_file(dest))
                fetched += 1
            total += 1
            nbytes += size
            lines.append(f"{key}\t{size}\t{index[key][2]}")
    tmp = index_path.with_suffix(".tmp")
    tmp.write_text("".join(f"{k}\t{e}\t{s}\t{h}\n" for k, (e, s, h) in sorted(index.items())), encoding="utf-8")
    os.replace(tmp, index_path)
    manifest.write_text("".join(f"{line}\n" for line in sorted(lines)), encoding="utf-8")
    print(f"objects={total} bytes={nbytes} downloaded={fetched}")
    return 0


def push(mirror: Path, manifest: Path, bucket: str) -> int:
    s3 = client()
    sse = os.environ.get("STORAGE_SSE", "AES256")
    try:
        s3.head_bucket(Bucket=bucket)
    except Exception:  # noqa: BLE001
        s3.create_bucket(Bucket=bucket)
    bad = uploaded = 0
    for line in manifest.read_text(encoding="utf-8").splitlines():
        key, size, sha = line.split("\t")
        src = safe_path(mirror, key)
        if not src.exists() or src.stat().st_size != int(size) or sha256_file(src) != sha:
            print(f"MISSING_OR_CHANGED\t{key}", file=sys.stderr)
            bad += 1
            continue
        extra = {"ServerSideEncryption": sse} if sse else {}
        s3.upload_file(str(src), bucket, key, ExtraArgs=extra)
        uploaded += 1
    print(f"uploaded={uploaded} failed={bad}")
    return 1 if bad else 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("action", choices=["pull", "push"])
    ap.add_argument("--mirror", required=True, type=Path)
    ap.add_argument("--manifest", required=True, type=Path)
    ap.add_argument("--bucket", default=os.environ.get("STORAGE_BUCKET", "board-portal"))
    a = ap.parse_args()
    try:
        return (pull if a.action == "pull" else push)(a.mirror, a.manifest, a.bucket)
    except Exception as exc:  # noqa: BLE001 - report the class only; messages may carry endpoint details
        print(f"object storage error: {exc.__class__.__name__}", file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
