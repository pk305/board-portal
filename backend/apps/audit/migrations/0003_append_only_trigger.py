"""Database-level guard: audit records cannot be updated or deleted (M10-R1, S5).

The only UPDATE allowed is the one Django issues when a user account is deleted
(actor -> NULL via on_delete=SET_NULL); actor_id is not part of the hash and
every other column must stay identical. TRUNCATE (test teardown, `flush`) is a
deliberate administrative operation outside the application and is not blocked.
PostgreSQL only; other databases skip it.
"""
from django.db import migrations

COLUMNS = ["id", "actor_email", "action", "object_type", "object_id", "object_repr", "metadata", "ip_address",
           "user_agent", "at", "prev_hash", "hash", "hash_version"]

_same = " AND ".join(f"NEW.{c} IS NOT DISTINCT FROM OLD.{c}" for c in COLUMNS)

CREATE = f"""
CREATE OR REPLACE FUNCTION audit_auditlog_append_only() RETURNS trigger AS $$
BEGIN
    IF TG_OP = 'UPDATE' AND NEW.actor_id IS NULL AND {_same} THEN
        RETURN NEW;
    END IF;
    RAISE EXCEPTION 'audit_auditlog is append-only: % is not allowed', TG_OP
        USING ERRCODE = 'insufficient_privilege';
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS audit_auditlog_append_only ON audit_auditlog;
CREATE TRIGGER audit_auditlog_append_only
    BEFORE UPDATE OR DELETE ON audit_auditlog
    FOR EACH ROW EXECUTE FUNCTION audit_auditlog_append_only();
"""

DROP = """
DROP TRIGGER IF EXISTS audit_auditlog_append_only ON audit_auditlog;
DROP FUNCTION IF EXISTS audit_auditlog_append_only();
"""


def forwards(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        with schema_editor.connection.cursor() as cur:
            cur.execute(CREATE)  # no params: the "%" in RAISE is literal


def backwards(apps, schema_editor):
    if schema_editor.connection.vendor == "postgresql":
        with schema_editor.connection.cursor() as cur:
            cur.execute(DROP)


class Migration(migrations.Migration):
    dependencies = [("audit", "0002_chain_hardening")]

    operations = [migrations.RunPython(forwards, backwards)]
