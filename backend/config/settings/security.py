"""Start-up checks for production settings (gap analysis 2026-12-11, section 2).

Pure functions, so they can be tested without importing prod.py. Each returns
a list of problems that name the setting only, never its value, so the error
that stops the process cannot leak a secret into logs.
"""
from urllib.parse import urlparse

# Values that ship in this repository, its examples or MinIO's documentation.
KNOWN_STORAGE_KEYS = {"minioadmin", "minio", "minio123", "admin", "password", "changeme", "change-me"}
WEAK_KEY_MARKERS = ("insecure", "change-me", "changeme", "change_me", "placeholder-secret", "secret-key")
MIN_KEY_LENGTH = 50

NON_SMTP_EMAIL_BACKENDS = {
    "django.core.mail.backends.console.EmailBackend",
    "django.core.mail.backends.locmem.EmailBackend",
    "django.core.mail.backends.dummy.EmailBackend",
    "django.core.mail.backends.filebased.EmailBackend",
}

# Object storage endpoints of public clouds with no Kenyan region (P3: data
# stays in Kenya). Using one needs a documented cross-border transfer.
FOREIGN_STORAGE_HOST_SUFFIXES = (".amazonaws.com", ".blob.core.windows.net", ".storage.googleapis.com",
                                 "storage.googleapis.com", ".digitaloceanspaces.com", ".backblazeb2.com",
                                 ".r2.cloudflarestorage.com", ".wasabisys.com")


def weak_key(value: str) -> bool:
    """True for empty, short, low-variety or well-known placeholder keys."""
    if not value or len(value) < MIN_KEY_LENGTH or len(set(value)) < 8:
        return True
    lowered = value.lower()
    return lowered.startswith("django-insecure") or any(m in lowered for m in WEAK_KEY_MARKERS)


def secret_problems(secret_key: str, jwt_key: str) -> list[str]:
    problems = []
    if weak_key(secret_key):
        problems.append(f"DJANGO_SECRET_KEY must be a random value of at least {MIN_KEY_LENGTH} characters "
                        "(not a default or placeholder)")
    if weak_key(jwt_key):
        problems.append(f"JWT_SIGNING_KEY must be a random value of at least {MIN_KEY_LENGTH} characters "
                        "(not a default or placeholder)")
    elif jwt_key == secret_key:
        problems.append("JWT_SIGNING_KEY must differ from DJANGO_SECRET_KEY")
    return problems


def storage_problems(endpoint: str, bucket: str, access_key: str, secret_key: str,
                     allow_outside_kenya: bool = False) -> list[str]:
    problems = []
    for name, value in (("STORAGE_ENDPOINT_URL", endpoint), ("STORAGE_BUCKET", bucket),
                        ("STORAGE_ACCESS_KEY", access_key), ("STORAGE_SECRET_KEY", secret_key)):
        if not value:
            problems.append(f"{name} must be set")
    for name, value in (("STORAGE_ACCESS_KEY", access_key), ("STORAGE_SECRET_KEY", secret_key)):
        if value and value.lower() in KNOWN_STORAGE_KEYS:
            problems.append(f"{name} is a well-known default; use the credentials issued for the portal")
    if endpoint:
        host = (urlparse(endpoint).hostname or "").lower()
        if not host:
            problems.append("STORAGE_ENDPOINT_URL must be a full URL, e.g. https://objects.example.co.ke")
        elif not allow_outside_kenya and host.endswith(FOREIGN_STORAGE_HOST_SUFFIXES):
            problems.append("STORAGE_ENDPOINT_URL points at a public cloud with no Kenyan region; board papers "
                            "must stay in Kenya (document 04, P3). Set STORAGE_ALLOW_OUTSIDE_KENYA=true only "
                            "for a transfer the Data Protection Officer has approved and documented")
    return problems


def email_problems(backend: str, host_from_env: str, use_tls: bool, use_ssl: bool, from_email_from_env: str,
                   allow_non_smtp: bool = False) -> list[str]:
    problems = []
    if use_tls and use_ssl:
        problems.append("EMAIL_USE_TLS and EMAIL_USE_SSL cannot both be true")
    if backend in NON_SMTP_EMAIL_BACKENDS:
        if not allow_non_smtp:
            problems.append("EMAIL_BACKEND does not send email; use the SMTP backend, or set "
                            "EMAIL_ALLOW_NON_SMTP=true for an environment that must not send mail")
    elif backend == "django.core.mail.backends.smtp.EmailBackend":
        if not host_from_env:
            problems.append("EMAIL_HOST must be set to the corporate SMTP relay")
        if not (use_tls or use_ssl):
            problems.append("SMTP must use TLS (EMAIL_USE_TLS or EMAIL_USE_SSL), document 04 'Integrations'")
    if not from_email_from_env or from_email_from_env.lower().rstrip(">").endswith("@example.com"):
        problems.append("DEFAULT_FROM_EMAIL must be set to the portal's sender address")
    return problems
