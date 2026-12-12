"""M01-R8: authenticator secrets encrypted at rest."""
import unittest

from django.db import connection
from django.test import TestCase, override_settings

from apps.accounts import crypto
from apps.accounts.models import User


class PlaintextFallbackTest(TestCase):
    @override_settings(FIELD_ENCRYPTION_KEYS=[])
    def test_without_key_values_round_trip_and_legacy_plaintext_reads(self):
        self.assertEqual(crypto.encrypt("ABC"), "ABC")
        self.assertEqual(crypto.decrypt("ABC"), "ABC")


@unittest.skipUnless(crypto.encryption_available(), "cryptography package not installed")
class EncryptionTest(TestCase):
    def setUp(self):
        from cryptography.fernet import Fernet

        self.key = Fernet.generate_key().decode()

    def test_secret_is_ciphertext_in_database(self):
        with override_settings(FIELD_ENCRYPTION_KEYS=[self.key]):
            u = User.objects.create_user("m@example.com", "S3cure-pass-123", first_name="M", last_name="F")
            u.mfa_secret = "JBSWY3DPEHPK3PXP"
            u.save()
            with connection.cursor() as cur:
                cur.execute("SELECT mfa_secret FROM accounts_user WHERE id=%s", [u.pk])
                stored = cur.fetchone()[0]
            self.assertTrue(stored.startswith(crypto.PREFIX))
            self.assertNotIn("JBSWY3DPEHPK3PXP", stored)
            self.assertEqual(User.objects.get(pk=u.pk).mfa_secret, "JBSWY3DPEHPK3PXP")
