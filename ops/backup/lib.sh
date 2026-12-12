# Shared helpers for backup.sh and restore.sh. Sourced, not executed.
# Nothing here prints a password: connection details travel in PG* environment
# variables (never on a command line, where `ps` would show them).

OPS_BACKUP_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
REPO_ROOT=$(cd "$OPS_BACKUP_DIR/../.." && pwd)
BACKEND_DIR="$REPO_ROOT/backend"
TOOL_VERSION=1

log() { printf '%s  %s\n' "$(date -u +%H:%M:%SZ)" "$*" >&2; }
die() { log "ERROR: $*"; exit 1; }

need() {
    local c
    for c in "$@"; do command -v "$c" >/dev/null 2>&1 || die "'$c' is required but not installed"; done
}

# ENV_FILE=path/to/.env loads the settings these scripts use, without overriding
# anything already exported. Only whitelisted keys are read; nothing is executed.
load_env_file() {
    [ -n "${ENV_FILE:-}" ] || return 0
    [ -r "$ENV_FILE" ] || die "ENV_FILE $ENV_FILE is not readable"
    local line key value
    while IFS= read -r line || [ -n "$line" ]; do
        line=${line#"${line%%[![:space:]]*}"}
        case "$line" in ''|'#'*) continue ;; esac
        line=${line#export }
        key=${line%%=*}
        value=${line#*=}
        case "$key" in
            DATABASE_URL|DJANGO_SETTINGS_MODULE|STORAGE_*|BACKUP_*|RESTORE_*|PYTHON) ;;
            *) continue ;;
        esac
        [[ "$key" =~ ^[A-Z_][A-Z0-9_]*$ ]] || continue
        [ -z "${!key+x}" ] || continue
        value=${value%\"}; value=${value#\"}; value=${value%\'}; value=${value#\'}
        export "$key=$value"
    done < "$ENV_FILE"
}

python_bin() {
    if [ -n "${PYTHON:-}" ]; then printf '%s' "$PYTHON"
    elif [ -x "$BACKEND_DIR/.venv/bin/python" ]; then printf '%s' "$BACKEND_DIR/.venv/bin/python"
    else printf '%s' python3
    fi
}

# Export PGHOST, PGPORT, PGUSER, PGPASSWORD, PGDATABASE from DATABASE_URL.
use_database_url() {
    [ -n "${DATABASE_URL:-}" ] || die "DATABASE_URL is not set (export it or set ENV_FILE=backend/.env)"
    local out
    out=$(python3 - <<'PY'
import os, shlex, sys
from urllib.parse import unquote, urlsplit
u = urlsplit(os.environ["DATABASE_URL"])
if u.scheme not in ("postgres", "postgresql", "pgsql", "postgis"):
    sys.exit("DATABASE_URL must be a postgres:// URL")
vals = dict(PGHOST=u.hostname or "localhost", PGPORT=str(u.port or 5432), PGUSER=unquote(u.username or ""),
            PGPASSWORD=unquote(u.password or ""), PGDATABASE=unquote(u.path.lstrip("/")))
for k, v in vals.items():
    print(f"export {k}={shlex.quote(v)}")
PY
) || die "could not read DATABASE_URL"
    eval "$out"
    [ -n "$PGDATABASE" ] || die "DATABASE_URL has no database name"
}

# DATABASE_URL with the database name replaced by $1.
database_url_for() {
    TARGET_DB_NAME="$1" python3 - <<'PY'
import os
from urllib.parse import urlsplit, urlunsplit
u = urlsplit(os.environ["DATABASE_URL"])
print(urlunsplit((u.scheme, u.netloc, "/" + os.environ["TARGET_DB_NAME"], u.query, u.fragment)))
PY
}

valid_db_name() { [[ "$1" =~ ^[A-Za-z_][A-Za-z0-9_]{0,62}$ ]]; }

# psql against the maintenance database, for CREATE/DROP DATABASE.
psql_admin() { PGDATABASE="${PG_MAINTENANCE_DB:-postgres}" psql -X -q -At -v ON_ERROR_STOP=1 "$@"; }

human_bytes() { numfmt --to=iec --suffix=B "$1" 2>/dev/null || printf '%sB' "$1"; }
