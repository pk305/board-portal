"""Production settings - ISO/IEC 27001 A.8.20-A.8.24 network & crypto controls."""
from .base import *  # noqa: F401,F403

DEBUG = False
GRAPHQL_INTROSPECTION = False

# Transport security (A.8.24)
# HTTPS is assumed: the proxy terminates TLS and sends X-Forwarded-Proto, so
# the redirect works behind it. DJANGO_SECURE_SSL_REDIRECT=false exists only
# for a local plain-HTTP stack (docker compose on 127.0.0.1); it also drops
# HSTS and secure cookies, which cannot work without TLS, and makes
# `check --deploy` warn. Never set it in staging or production.
HTTPS_ONLY = env.bool("DJANGO_SECURE_SSL_REDIRECT", default=True)  # noqa: F405
SECURE_SSL_REDIRECT = HTTPS_ONLY
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
SECURE_HSTS_SECONDS = 31536000 if HTTPS_ONLY else 0
SECURE_HSTS_INCLUDE_SUBDOMAINS = HTTPS_ONLY
SECURE_HSTS_PRELOAD = HTTPS_ONLY
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SESSION_COOKIE_SECURE = HTTPS_ONLY
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Strict"
CSRF_COOKIE_SECURE = HTTPS_ONLY
X_FRAME_OPTIONS = "DENY"
# Orchestrator probes call the container directly over HTTP; redirecting them
# to HTTPS would make every probe fail.
SECURE_REDIRECT_EXEMPT = [r"^health/$", r"^ready/$"]

CONN_MAX_AGE = 60

# Production sends real mail through the corporate relay unless told otherwise.
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.smtp.EmailBackend")  # noqa: F405

# --- Refuse to start on unsafe configuration (gap analysis section 2) ------
# Problems name the variable only, never its value.
from django.core.exceptions import ImproperlyConfigured  # noqa: E402

from .security import email_problems, secret_problems, storage_problems  # noqa: E402

_problems = [
    *secret_problems(SECRET_KEY, env("JWT_SIGNING_KEY", default="")),  # noqa: F405
    *storage_problems(STORAGE_ENDPOINT_URL, STORAGE_BUCKET, STORAGE_ACCESS_KEY, STORAGE_SECRET_KEY,  # noqa: F405
                      allow_outside_kenya=env.bool("STORAGE_ALLOW_OUTSIDE_KENYA", default=False)),  # noqa: F405
    *email_problems(EMAIL_BACKEND, env("EMAIL_HOST", default=""), EMAIL_USE_TLS, EMAIL_USE_SSL,  # noqa: F405
                    env("DEFAULT_FROM_EMAIL", default=""),  # noqa: F405
                    allow_non_smtp=env.bool("EMAIL_ALLOW_NON_SMTP", default=False)),  # noqa: F405
]
if _problems:
    raise ImproperlyConfigured("Production configuration is not safe to start:\n  - " + "\n  - ".join(_problems))

# M01-R8: authenticator secrets must be encrypted at rest in production.
if not FIELD_ENCRYPTION_KEYS:  # noqa: F405
    raise ImproperlyConfigured("FIELD_ENCRYPTION_KEY must be set in production (M01-R8).")
try:
    import cryptography.fernet  # noqa: E402,F401
except ImportError as exc:  # pragma: no cover
    raise ImproperlyConfigured("The 'cryptography' package is required in production (M01-R8).") from exc
