"""Integrity checks on a restored database (document 04: "Integrity after restore").

Run by restore.sh with DATABASE_URL pointing at the restored database:

  python ops/backup/verify_restore.py BACKUP_DIR

1. Audit chain: the audit app's own full verification (apps.audit.services.run_chain_check,
   the same check the nightly verify_audit_chain task runs); the result is stored in the
   restored database's AuditChainCheck table like any other check.
2. Audit head: the last audit record id and hash equal those recorded at backup time.
3. Record counts: every table has exactly the row count recorded in the backup's
   counts.tsv (taken from the same snapshot as the dump).
4. Papers: when the backup has an objects manifest, every document version's file is
   in it with the same SHA-256 that the portal stored at upload.

Prints one line per check and exits 1 if any check fails.
"""
import json
import os
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[2] / "backend"
sys.path.insert(0, str(BACKEND))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")


def main(backup_dir: Path) -> int:
    import django

    django.setup()
    from django.db import connection

    from apps.audit.models import AuditLog
    from apps.audit.services import run_chain_check
    from apps.documents.models import DocumentVersion

    expect = os.environ.get("RESTORE_TARGET_DB")
    if not expect or connection.settings_dict["NAME"] != expect:
        # This script writes an AuditChainCheck row: never let it touch any database but the restore target.
        sys.exit(f"connected to '{connection.settings_dict['NAME']}', expected RESTORE_TARGET_DB '{expect}'; aborting")

    meta = json.loads((backup_dir / "backup.json").read_text())
    failures = []

    def report(name, ok, detail):
        print(f"{'PASS' if ok else 'FAIL'}\t{name}\t{detail}")
        if not ok:
            failures.append(name)

    expected = {}
    for line in (backup_dir / "counts.tsv").read_text().splitlines():
        table, n = line.split("\t")
        expected[table] = int(n)

    # Read the counts before the chain check adds its own AuditChainCheck row.
    actual = {}
    with connection.cursor() as cur:
        cur.execute("SELECT tablename FROM pg_tables WHERE schemaname = 'public'")
        for (table,) in cur.fetchall():
            cur.execute(f'SELECT count(*) FROM public."{table}"')  # names come from the catalogue
            actual[table] = cur.fetchone()[0]
    diffs = [f"{t}: backup {expected.get(t, 'absent')}, restored {actual.get(t, 'absent')}"
             for t in sorted(set(expected) | set(actual)) if expected.get(t) != actual.get(t)]
    report("record_counts", not diffs,
           f"{len(expected)} tables, {sum(expected.values())} rows match" if not diffs else "; ".join(diffs[:10]))

    check = run_chain_check()
    report("audit_chain", check.ok, f"{check.records_checked} records verified"
           if check.ok else f"chain broken at record {check.first_broken_id}")

    last = AuditLog.objects.order_by("-id").only("id", "hash").first()
    head_ok = (last.id if last else 0) == meta.get("audit_last_id", 0) and (last.hash if last else "") == meta.get("audit_last_hash", "")
    report("audit_head", head_ok, f"last record {last.id if last else 0} matches the backup"
           if head_ok else f"restored last record {last.id if last else 0}, backup recorded {meta.get('audit_last_id')}")

    manifest = backup_dir / "objects-manifest.tsv"
    if manifest.exists():
        objects = {}
        for line in manifest.read_text().splitlines():
            key, size, sha = line.split("\t")
            objects[key] = sha
        missing = mismatched = 0
        for key, sha in DocumentVersion.objects.values_list("file_key", "sha256").iterator():
            if key not in objects:
                missing += 1
            elif objects[key] != sha:
                mismatched += 1
        n = DocumentVersion.objects.count()
        report("papers", missing == 0 and mismatched == 0,
               f"{n} paper versions: {missing} missing from the bucket copy, {mismatched} with a different SHA-256")
    else:
        print("SKIP\tpapers\tthis backup has no objects manifest (database-only backup)")

    return 1 if failures else 0


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: verify_restore.py BACKUP_DIR")
    sys.exit(main(Path(sys.argv[1]).resolve()))
