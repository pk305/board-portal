"""Encrypt existing authenticator secrets (M01-R8).

Runs only when FIELD_ENCRYPTION_KEY is configured; otherwise it is a no-op and
`manage.py encrypt_mfa_secrets` does the same work once a key is set.
"""
from django.db import migrations


def encrypt_existing(apps, schema_editor):
    from apps.accounts.crypto import PREFIX, encrypt, encryption_enabled

    if not encryption_enabled():
        return
    table = apps.get_model("accounts", "User")._meta.db_table
    with schema_editor.connection.cursor() as cur:
        cur.execute(f"SELECT id, mfa_secret FROM {table} WHERE mfa_secret <> ''")
        rows = [(pk, s) for pk, s in cur.fetchall() if not s.startswith(PREFIX)]
        for pk, secret in rows:
            cur.execute(f"UPDATE {table} SET mfa_secret = %s WHERE id = %s", [encrypt(secret), pk])


class Migration(migrations.Migration):
    dependencies = [("accounts", "0002_sessions_and_password_reset")]

    operations = [migrations.RunPython(encrypt_existing, migrations.RunPython.noop)]
