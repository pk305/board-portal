"""Field-level encryption for authenticator secrets (M01-R8, document 04 "Data at rest").

Values are stored as ``fernet:<token>`` using the `cryptography` package's Fernet
(AES-128-CBC + HMAC-SHA256). Keys come from settings.FIELD_ENCRYPTION_KEYS (env
FIELD_ENCRYPTION_KEY, comma-separated; the first key encrypts, all keys decrypt,
so keys can be rotated). Production settings refuse to start without a key.

Without a key (local development only) values are stored as entered. Values
without the prefix are read as legacy plaintext, so a database encrypted later
(`manage.py encrypt_mfa_secrets`) keeps working throughout.
"""
from functools import lru_cache

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.db import models

PREFIX = "fernet:"


def _keys() -> tuple[str, ...]:
    return tuple(k for k in getattr(settings, "FIELD_ENCRYPTION_KEYS", ()) if k)


def encryption_available() -> bool:
    try:
        import cryptography.fernet  # noqa: F401
    except ImportError:
        return False
    return True


@lru_cache(maxsize=4)
def _fernet(keys: tuple[str, ...]):
    try:
        from cryptography.fernet import Fernet, MultiFernet
    except ImportError as exc:  # pragma: no cover - depends on the environment
        raise ImproperlyConfigured(
            "FIELD_ENCRYPTION_KEY is set but the 'cryptography' package is not installed."
        ) from exc
    return MultiFernet([Fernet(k.encode()) for k in keys])


def encryption_enabled() -> bool:
    return bool(_keys())


def encrypt(value: str) -> str:
    if not value or value.startswith(PREFIX) or not encryption_enabled():
        return value
    return PREFIX + _fernet(_keys()).encrypt(value.encode()).decode()


def decrypt(value: str) -> str:
    if not value or not value.startswith(PREFIX):
        return value  # empty, or legacy plaintext written before a key was configured
    keys = _keys()
    if not keys:
        raise ImproperlyConfigured("An encrypted value was read but FIELD_ENCRYPTION_KEY is not set.")
    return _fernet(keys).decrypt(value[len(PREFIX):].encode()).decode()


class EncryptedCharField(models.CharField):
    """CharField whose value is encrypted in the database and plain in Python."""

    def from_db_value(self, value, expression, connection):
        return decrypt(value) if value else value

    def to_python(self, value):
        if isinstance(value, str) and value.startswith(PREFIX):
            return decrypt(value)
        return super().to_python(value)

    def get_prep_value(self, value):
        value = super().get_prep_value(value)
        return encrypt(value) if value else value
