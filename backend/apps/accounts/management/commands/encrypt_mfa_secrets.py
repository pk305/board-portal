"""Encrypt authenticator secrets stored before FIELD_ENCRYPTION_KEY was configured (M01-R8).

Also re-encrypts with the first (newest) key after a key rotation when --rotate is given.
"""
from django.core.management.base import BaseCommand, CommandError

from apps.accounts.crypto import PREFIX, encryption_enabled
from apps.accounts.models import User


class Command(BaseCommand):
    help = "Encrypt plaintext MFA secrets at rest (and optionally re-encrypt with the newest key)."

    def add_arguments(self, parser):
        parser.add_argument("--rotate", action="store_true", help="Re-encrypt every secret with the first key")

    def handle(self, *args, rotate=False, **opts):
        if not encryption_enabled():
            raise CommandError("FIELD_ENCRYPTION_KEY is not set.")
        done = encrypt_all(rotate=rotate)
        self.stdout.write(self.style.SUCCESS(f"Encrypted {done} MFA secret(s)."))


def encrypt_all(rotate=False) -> int:
    from django.db import connection

    done = 0
    # Read the stored column directly: the model field would decrypt it.
    with connection.cursor() as cur:
        cur.execute(f"SELECT id, mfa_secret FROM {User._meta.db_table} WHERE mfa_secret <> ''")
        raw = cur.fetchall()
    for pk, stored in raw:
        if stored.startswith(PREFIX) and not rotate:
            continue
        user = User.objects.get(pk=pk)  # decrypts (or reads legacy plaintext)
        user.save(update_fields=["mfa_secret"])  # get_prep_value encrypts with the first key
        done += 1
    return done
