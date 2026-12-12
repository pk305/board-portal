#!/usr/bin/env bash
# Board portal backup: PostgreSQL (pg_dump custom format) + papers bucket, with a
# checksum manifest. See ops/backup/RUNBOOK.md.
#
#   ENV_FILE=backend/.env BACKUP_DIR=/srv/backups/board-portal ops/backup/backup.sh
#
# Settings (environment, or whitelisted keys from ENV_FILE):
#   DATABASE_URL          postgres://user:pass@host:port/db  (required; the password is never printed)
#   BACKUP_DIR            where timestamped backups go (default /var/backups/board-portal)
#   BACKUP_OBJECTS        1 = also sync the papers bucket (default 1); 0 = database only
#   BACKUP_GPG_RECIPIENT  if set, the database dump is encrypted to this GPG key
#   STORAGE_ENDPOINT_URL, STORAGE_ACCESS_KEY, STORAGE_SECRET_KEY, STORAGE_BUCKET, STORAGE_REGION
#
# Output: $BACKUP_DIR/<UTC timestamp>/ containing db.dump (or db.dump.gpg), counts.tsv
# (exact row count of every table, taken from the same snapshot as the dump),
# backup.json, objects-manifest.tsv and SHA256SUMS; $BACKUP_DIR/latest points at it.
# Papers are kept in the incremental mirror $BACKUP_DIR/objects/.
set -euo pipefail
umask 077

. "$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/lib.sh"
load_env_file
need psql pg_dump sha256sum python3
use_database_url

BACKUP_DIR=${BACKUP_DIR:-/var/backups/board-portal}
BACKUP_OBJECTS=${BACKUP_OBJECTS:-1}
started=$(date +%s)
ts=$(date -u +%Y%m%dT%H%M%SZ)
dest="$BACKUP_DIR/$ts"
work="$dest.partial"
mkdir -p "$BACKUP_DIR"
[ ! -e "$dest" ] || die "$dest already exists"
mkdir "$work"
scratch=$(mktemp -d)
cleanup() {
    [ -d "$work" ] && rm -rf "$work"
    rm -rf "$scratch"
    [ -n "${PSQL_PID:-}" ] && kill "$PSQL_PID" 2>/dev/null
    true
}
trap cleanup EXIT

log "backup $ts of database $PGDATABASE on $PGHOST:$PGPORT -> $dest"

# One REPEATABLE READ transaction exports a snapshot. The row counts and the audit
# chain head are read in it, and pg_dump dumps exactly that snapshot, so the counts
# describe the dump even while the portal is in use.
coproc PSQL { psql -X -q -At -v ON_ERROR_STOP=1 -F $'\t' 2>&1; }
PSQL_PID=$PSQL_PID
sql() {  # run SQL in the open transaction; print its output (call without $(...): subshells lose the coproc)
    printf '%s\n\\echo __END__\n' "$1" >&"${PSQL[1]}"
    local line
    while IFS= read -r -t 600 line <&"${PSQL[0]}"; do
        [ "$line" = "__END__" ] && return 0
        case "$line" in ERROR:*|FATAL:*|psql:*) die "psql: $line" ;; esac
        printf '%s\n' "$line"
    done
    die "psql did not answer"
}
sql "BEGIN ISOLATION LEVEL REPEATABLE READ, READ ONLY; SELECT pg_export_snapshot();" > "$scratch/snapshot"
snapshot=$(<"$scratch/snapshot")
[ -n "$snapshot" ] || die "could not export a snapshot"

sql "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename;" > "$scratch/tables"
tables=$(<"$scratch/tables")
[ -n "$tables" ] || die "database $PGDATABASE has no tables"
query=""
while IFS= read -r t; do
    [[ "$t" =~ ^[a-z0-9_]+$ ]] || die "unexpected table name"
    query+="${query:+ UNION ALL }SELECT '$t', count(*) FROM public.\"$t\""
done <<< "$tables"
sql "$query ORDER BY 1;" > "$work/counts.tsv"
audit_head=""
if grep -q '^audit_auditlog	' "$work/counts.tsv"; then
    sql "SELECT coalesce(max(id), 0) || '	' || coalesce((SELECT hash FROM audit_auditlog ORDER BY id DESC LIMIT 1), '') FROM audit_auditlog;" > "$scratch/audit"
    audit_head=$(<"$scratch/audit")
fi

log "dumping (snapshot $snapshot)"
pg_dump --snapshot="$snapshot" --format=custom --compress=6 --no-password --file="$work/db.dump"
sql "COMMIT;" >/dev/null
printf '\\q\n' >&"${PSQL[1]}"
wait "$PSQL_PID" 2>/dev/null || true
PSQL_PID=""
dumped=$(date +%s)

objects_line="skipped"
if [ "$BACKUP_OBJECTS" = "1" ]; then
    log "syncing bucket ${STORAGE_BUCKET:-board-portal} to $BACKUP_DIR/objects"
    objects_line=$("$(python_bin)" "$OPS_BACKUP_DIR/bucket_sync.py" pull --mirror "$BACKUP_DIR/objects" \
        --manifest "$work/objects-manifest.tsv") || die "object storage sync failed (BACKUP_OBJECTS=0 to back up the database only)"
    log "objects: $objects_line"
fi

if [ -n "${BACKUP_GPG_RECIPIENT:-}" ]; then
    need gpg
    gpg --batch --yes --quiet --trust-model always --recipient "$BACKUP_GPG_RECIPIENT" \
        --output "$work/db.dump.gpg" --encrypt "$work/db.dump"
    rm -f "$work/db.dump"
fi

rows_total=$(awk -F'\t' '{s += $2} END {print s + 0}' "$work/counts.tsv")
BK_TS="$ts" BK_DB="$PGDATABASE" BK_HOST="$PGHOST" BK_SNAPSHOT="$snapshot" BK_AUDIT="$audit_head" \
BK_OBJECTS="$objects_line" BK_ROWS="$rows_total" BK_TABLES="$(wc -l < "$work/counts.tsv")" \
BK_PGDUMP="$(pg_dump --version)" BK_SERVER="$(psql -X -At -c 'SHOW server_version')" \
BK_SECONDS="$((dumped - started))" BK_TOOL="$TOOL_VERSION" python3 - > "$work/backup.json" <<'PY'
import json, os, socket
e = os.environ
last_id, _, last_hash = e["BK_AUDIT"].partition("\t")
print(json.dumps({
    "backup": e["BK_TS"], "database": e["BK_DB"], "db_host": e["BK_HOST"], "snapshot": e["BK_SNAPSHOT"],
    "tables": int(e["BK_TABLES"]), "rows": int(e["BK_ROWS"]),
    "audit_last_id": int(last_id or 0), "audit_last_hash": last_hash,
    "objects": e["BK_OBJECTS"], "pg_dump": e["BK_PGDUMP"], "server_version": e["BK_SERVER"],
    "dump_seconds": int(e["BK_SECONDS"]), "taken_on": socket.gethostname(), "tool_version": e["BK_TOOL"],
}, indent=2))
PY

(cd "$work" && sha256sum -- * > SHA256SUMS)
mv "$work" "$dest"
ln -sfn "$ts" "$BACKUP_DIR/latest"
trap - EXIT
rm -rf "$scratch"

size=$(du -sb "$dest" | cut -f1)
log "done in $(( $(date +%s) - started ))s: $dest ($(human_bytes "$size"), $rows_total rows in $(wc -l < "$dest/counts.tsv") tables)"
printf '%s\n' "$dest"
