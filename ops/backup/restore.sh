#!/usr/bin/env bash
# Restore a backup made by backup.sh into a named database, then prove it is complete
# and unchanged: checksums, migrations check, audit chain, record counts, papers.
# See ops/backup/RUNBOOK.md.
#
#   ENV_FILE=backend/.env ops/backup/restore.sh --target-db portal_restore_test /srv/backups/board-portal/latest
#
# Options:
#   --target-db NAME     database to restore into (required). Created fresh.
#   --replace            drop NAME first if it exists (otherwise an existing NAME is refused)
#   --force              allow NAME to be the live database named in DATABASE_URL (disaster recovery only)
#   --apply-migrations   if the backup is older than the code, apply the missing migrations
#   --objects-bucket B   also upload the backed-up papers to bucket B (refused for the live
#                        bucket STORAGE_BUCKET unless --force)
#   --drop-after         drop the target database after the checks (restore tests)
#
# Settings: DATABASE_URL (server, credentials and the live database name),
# DJANGO_SETTINGS_MODULE (default config.settings.prod), RESTORE_JOBS (default 2),
# RESTORE_REPORT_DIR (default: restore-reports next to the backup folder), STORAGE_*.
# The report file is the evidence for the restore test (DL13).
set -euo pipefail
umask 077

. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"
load_env_file
need psql pg_restore sha256sum python3

target="" force=0 replace=0 apply_migrations=0 objects_bucket="" drop_after=0 backup=""
while [ $# -gt 0 ]; do
    case "$1" in
        --target-db) target=${2:-}; shift 2 ;;
        --target-db=*) target=${1#*=}; shift ;;
        --force) force=1; shift ;;
        --replace) replace=1; shift ;;
        --apply-migrations) apply_migrations=1; shift ;;
        --objects-bucket) objects_bucket=${2:-}; shift 2 ;;
        --drop-after) drop_after=1; shift ;;
        -h|--help) sed -n '2,22p' "$0"; exit 0 ;;
        -*) die "unknown option $1" ;;
        *) [ -z "$backup" ] || die "only one backup folder"; backup=$1; shift ;;
    esac
done
[ -n "$backup" ] || die "give the backup folder, e.g. /var/backups/board-portal/latest"
[ -n "$target" ] || die "--target-db is required"
valid_db_name "$target" || die "target database name must be letters, digits and underscores"
backup=$(cd "$backup" && pwd -P) || die "backup folder not found"
[ -f "$backup/SHA256SUMS" ] && [ -f "$backup/backup.json" ] || die "$backup is not a backup made by backup.sh"

use_database_url
live_db=$PGDATABASE
if [ "$target" = "$live_db" ] && [ "$force" != 1 ]; then
    die "refusing to restore over the live database '$live_db' named in DATABASE_URL; use another --target-db, or --force for disaster recovery"
fi
if [ -n "$objects_bucket" ] && [ "$objects_bucket" = "${STORAGE_BUCKET:-board-portal}" ] && [ "$force" != 1 ]; then
    die "refusing to upload into the live bucket '$objects_bucket'; use another bucket, or --force"
fi
export DJANGO_SETTINGS_MODULE=${DJANGO_SETTINGS_MODULE:-config.settings.prod}
PY=$(python_bin)

t0=$(date +%s)
started_iso=$(date -u +%Y-%m-%dT%H:%M:%SZ)
backup_ts=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["backup"])' "$backup/backup.json")
report_dir=${RESTORE_REPORT_DIR:-$(dirname "$backup")/restore-reports}
mkdir -p "$report_dir"
report="$report_dir/restore-$(date -u +%Y%m%dT%H%M%SZ)-$target.txt"
scratch=$(mktemp -d)
trap 'rm -rf "$scratch"' EXIT
status=PASS
note() { printf '%s\n' "$*" | tee -a "$report" >&2; }
fail() { status=FAIL; note "FAIL  $*"; }

note "Board portal restore test"
note "backup         $backup (taken $backup_ts)"
note "target         $target on $PGHOST:$PGPORT (live database is $live_db)"
note "started        $started_iso"

# 1. Checksums
log "verifying checksums"
if (cd "$backup" && sha256sum --quiet --strict -c SHA256SUMS); then note "PASS  checksums: every file matches SHA256SUMS"
else die "backup files do not match SHA256SUMS; do not use this backup"; fi
t_verify=$(date +%s)

dump="$backup/db.dump"
if [ -f "$backup/db.dump.gpg" ]; then
    need gpg
    gpg --batch --quiet --decrypt --output "$scratch/db.dump" "$backup/db.dump.gpg"
    dump="$scratch/db.dump"
fi

# 2. Database
exists=$(psql_admin -c "SELECT 1 FROM pg_database WHERE datname = '$target'")
if [ "$exists" = "1" ]; then
    [ "$replace" = 1 ] || die "database '$target' already exists; use --replace to drop and recreate it"
    log "dropping existing database $target"
    psql_admin -c "DROP DATABASE \"$target\" WITH (FORCE)"
fi
psql_admin -c "CREATE DATABASE \"$target\""
log "restoring into $target"
PGDATABASE="$target" pg_restore --no-owner --no-privileges --exit-on-error --jobs="${RESTORE_JOBS:-2}" \
    --dbname="$target" "$dump"
t_db=$(date +%s)
note "PASS  database restored in $((t_db - t_verify))s"

# 3. Papers
if [ -n "$objects_bucket" ]; then
    [ -f "$backup/objects-manifest.tsv" ] || die "this backup has no objects manifest"
    log "uploading papers to bucket $objects_bucket"
    if out=$("$PY" "$OPS_BACKUP_DIR/bucket_sync.py" push --mirror "$(dirname "$backup")/objects" \
            --manifest "$backup/objects-manifest.tsv" --bucket "$objects_bucket"); then
        note "PASS  papers restored to $objects_bucket: $out"
    else fail "papers restore to $objects_bucket: $out"; fi
fi
t_obj=$(date +%s)

# 4. Application checks against the restored database
DATABASE_URL=$(database_url_for "$target")
export DATABASE_URL
cd "$BACKEND_DIR"
if "$PY" manage.py migrate --check >"$scratch/migrate.txt" 2>&1; then
    note "PASS  migrations: the restored schema matches the code"
elif [ "$apply_migrations" = 1 ]; then
    "$PY" manage.py migrate --noinput >"$scratch/migrate.txt" 2>&1 || { cat "$scratch/migrate.txt" >&2; die "migrate failed"; }
    note "PASS  migrations: backup was older than the code; missing migrations applied"
else
    fail "migrations: the restored schema is behind the code (rerun with --apply-migrations)"
    grep -E '^\s*\[ \]|^  [a-z_]+' "$scratch/migrate.txt" | head -20 | tee -a "$report" >&2 || true
fi
while IFS=$'\t' read -r result name detail; do
    case "$result" in
        PASS|SKIP) note "$result  $name: $detail" ;;
        *) fail "$name: $detail" ;;
    esac
done < <(RESTORE_TARGET_DB="$target" "$PY" "$OPS_BACKUP_DIR/verify_restore.py" "$backup" 2>"$scratch/verify.err" || true)
grep -q 'audit_chain' "$report" || { sed -n '1,20p' "$scratch/verify.err" >&2; fail "integrity checks did not run"; }
t_end=$(date +%s)

backup_epoch=$(date -u -d "$(sed -E 's/^(....)(..)(..)T(..)(..)(..)Z$/\1-\2-\3 \4:\5:\6/' <<< "$backup_ts")" +%s)
note "timings        verify $((t_verify - t0))s, database $((t_db - t_verify))s, papers $((t_obj - t_db))s, checks $((t_end - t_obj))s"
note "recovery time  $((t_end - t0))s for this restore (target: 8 hours or less)"
note "recovery point $backup_ts; backup age at restore $(( (t0 - backup_epoch) / 3600 ))h (target: 24 hours or less between backups)"

if [ "$drop_after" = 1 ]; then
    [ "$target" != "$live_db" ] || die "--drop-after cannot be used on the live database"
    cd /
    psql_admin -c "DROP DATABASE \"$target\" WITH (FORCE)"
    note "target database $target dropped after the checks"
fi
note "result         $status"
note "report         $report"
[ "$status" = PASS ]
