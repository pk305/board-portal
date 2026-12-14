"""
Base settings for the Board Portal.

Security-relevant settings are annotated with the ISO/IEC 27001:2022 Annex A
control they support, so auditors can trace configuration to controls.
"""
from datetime import timedelta
from pathlib import Path

import environ
from celery.schedules import crontab

BASE_DIR = Path(__file__).resolve().parent.parent.parent
env = environ.Env()
environ.Env.read_env(BASE_DIR / ".env")

SECRET_KEY = env("DJANGO_SECRET_KEY", default="insecure-dev-key-change-me")
DEBUG = env.bool("DJANGO_DEBUG", default=False)
ALLOWED_HOSTS = env.list("DJANGO_ALLOWED_HOSTS", default=["localhost", "127.0.0.1"])

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "strawberry_django",
    # Domain apps
    "apps.core",
    "apps.accounts",
    "apps.entities",
    "apps.meetings",
    "apps.documents",
    "apps.resolutions",
    "apps.compliance",
    "apps.risk",
    "apps.evaluations",
    "apps.audit",
    "apps.notifications",
    "apps.approvals",  # maker-checker engine (doc 02 MC-R1..R8)
    "apps.migration",  # import_portal_data (document 06, DL9); no models
]

MIDDLEWARE = [
    "apps.core.logging.RequestIdMiddleware",  # A.8.15: request id on every log line
    "django.middleware.security.SecurityMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "apps.core.middleware.JWTAuthenticationMiddleware",  # A.8.5 secure authentication
    "apps.audit.middleware.RequestContextMiddleware",  # A.8.15 logging
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ]
        },
    }
]

DATABASES = {
    "default": env.db("DATABASE_URL")  # PostgreSQL, e.g. postgres://portal:***@localhost:5432/portal
}
# Lets parallel test runs use separate databases: TEST_DB_NAME=test_portal_a make test
if env("TEST_DB_NAME", default=""):
    DATABASES["default"]["TEST"] = {"NAME": env("TEST_DB_NAME")}
# Fail fast rather than hang when the database is unreachable (also bounds the
# /ready/ check). ?connect_timeout= in DATABASE_URL overrides it.
DATABASES["default"].setdefault("OPTIONS", {}).setdefault("connect_timeout", 5)
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
AUTH_USER_MODEL = "accounts.User"

# A.5.17 Authentication information - strong password policy
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

# ISO 8601 / time: store UTC, present in user's zone (default East Africa Time)
LANGUAGE_CODE = "en-gb"
TIME_ZONE = "Africa/Nairobi"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

# --- CORS / CSRF -----------------------------------------------------------
CORS_ALLOWED_ORIGINS = env.list("CORS_ALLOWED_ORIGINS", default=["http://localhost:3000"])
CORS_ALLOW_CREDENTIALS = True
CSRF_TRUSTED_ORIGINS = CORS_ALLOWED_ORIGINS
# Background polls send X-Portal-Passive so they do not count as user activity
# for the server-side idle timeout (M01-R5).
CORS_ALLOW_HEADERS = ("accept", "authorization", "content-type", "user-agent", "x-csrftoken", "x-requested-with",
                      "x-portal-passive")

# --- JWT (A.8.5) -----------------------------------------------------------
JWT = {
    "SIGNING_KEY": env("JWT_SIGNING_KEY", default=SECRET_KEY),
    "ALGORITHM": "HS256",
    "ACCESS_TTL": timedelta(minutes=env.int("JWT_ACCESS_MINUTES", default=15)),
    "REFRESH_TTL": timedelta(hours=env.int("JWT_REFRESH_HOURS", default=12)),
    "MFA_TTL": timedelta(minutes=5),
    "ISSUER": "board-portal",
}

# Enforce MFA for every board user (A.8.5). This is a floor: when on, admins
# cannot switch MFA off. Lockout and idle timeout live in core.SystemSettings,
# edited at /admin/settings.
MFA_REQUIRED = env.bool("MFA_REQUIRED", default=True)

# Field-level encryption of authenticator secrets (M01-R8, document 04 "Data at
# rest"). Comma-separated Fernet keys; the first encrypts, all decrypt (rotation).
# Generate: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
FIELD_ENCRYPTION_KEYS = env.list("FIELD_ENCRYPTION_KEY", default=[])

# --- Object storage for board papers (A.8.24 encryption, A.5.33 records) ---
# S3-compatible storage in a Kenyan data centre (document 04, P3 and AD1).
# Nothing here defaults to a provider or region: production must set the
# endpoint, bucket and credentials (prod.py refuses to start otherwise); the
# local MinIO defaults live in dev.py. STORAGE_REGION is whatever the Kenyan
# provider uses for request signing; leave it empty if it has none.
STORAGE_BUCKET = env("STORAGE_BUCKET", default="")
STORAGE_ENDPOINT_URL = env("STORAGE_ENDPOINT_URL", default="")
STORAGE_PUBLIC_ENDPOINT_URL = env("STORAGE_PUBLIC_ENDPOINT_URL", default="") or STORAGE_ENDPOINT_URL
STORAGE_ACCESS_KEY = env("STORAGE_ACCESS_KEY", default="")
STORAGE_SECRET_KEY = env("STORAGE_SECRET_KEY", default="")
STORAGE_REGION = env("STORAGE_REGION", default="") or None
STORAGE_SSE = env("STORAGE_SSE", default="AES256")  # server-side encryption at rest
PRESIGNED_URL_TTL_SECONDS = 120
MAX_UPLOAD_BYTES = 200 * 1024 * 1024
ALLOWED_UPLOAD_MIME_TYPES = [
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    "image/png",
    "image/jpeg",
]

# --- Records retention (ISO 15489) ----------------------------------------
# Kenyan Companies Act / Insurance Act records: keep board records >= 7 years
DEFAULT_RETENTION_YEARS = {
    "MINUTES": 0,  # 0 = permanent
    "RESOLUTION": 0,
    "BOARD_PACK": 7,
    "FINANCIAL_STATEMENT": 7,
    "REGULATORY_RETURN": 7,
    "ACTUARIAL_REPORT": 7,
    "REINSURANCE_TREATY": 10,
    "OTHER": 7,
}

# --- Domain defaults ---------------------------------------------------
DEFAULT_REPORTING_CURRENCY = "KES"  # ISO 4217

# --- Celery ---------------------------------------------------------------
CELERY_BROKER_URL = env("REDIS_URL", default="redis://localhost:6379/0")
CELERY_RESULT_BACKEND = CELERY_BROKER_URL
CELERY_TIMEZONE = TIME_ZONE
# Let Django's LOGGING (JSON + redaction) format worker and beat logs too.
CELERY_WORKER_HIJACK_ROOT_LOGGER = False
CELERY_BEAT_SCHEDULE = {
    "meeting-reminders": {"task": "apps.notifications.tasks.send_meeting_reminders", "schedule": crontab(minute=0)},
    "overdue-actions": {"task": "apps.notifications.tasks.flag_overdue_action_items", "schedule": crontab(hour=6, minute=0)},
    "compliance-due": {"task": "apps.notifications.tasks.compliance_due_alerts", "schedule": crontab(hour=7, minute=0)},
    "licence-expiry": {"task": "apps.notifications.tasks.licence_expiry_alerts", "schedule": crontab(hour=7, minute=15, day_of_week=1)},
    "verify-audit-chain": {"task": "apps.audit.tasks.verify_audit_chain", "schedule": crontab(hour=2, minute=0)},
    "retention-review": {"task": "apps.documents.tasks.flag_records_due_for_disposal", "schedule": crontab(hour=3, minute=0, day_of_month=1)},
    "close-due-resolutions": {"task": "apps.resolutions.tasks.close_due_resolutions", "schedule": crontab(minute="*/15")},
    "evaluation-reminders": {"task": "apps.evaluations.tasks.send_evaluation_reminders", "schedule": crontab(hour=8, minute=0)},
    "close-lapsed-evaluations": {"task": "apps.evaluations.tasks.close_lapsed_evaluations", "schedule": crontab(minute="*/15")},
    "approval-escalation": {"task": "apps.approvals.tasks.escalate_overdue_approvals", "schedule": crontab(hour=7, minute=30)},
}

# --- Email ----------------------------------------------------------------
# Corporate SMTP relay (document 04, "Integrations": TLS, SPF/DKIM/DMARC).
# Development prints mail to the console; prod.py defaults to SMTP.
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_SSL = env.bool("EMAIL_USE_SSL", default=False)  # implicit TLS, usually port 465
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=not EMAIL_USE_SSL)  # STARTTLS, usually port 587
EMAIL_TIMEOUT = env.int("EMAIL_TIMEOUT", default=10)  # seconds; a stuck relay must not hang workers
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="Board Portal <no-reply@example.com>")
SERVER_EMAIL = DEFAULT_FROM_EMAIL
FRONTEND_URL = env("FRONTEND_URL", default="http://localhost:3000")

# --- GraphQL hardening ----------------------------------------------------
GRAPHQL_MAX_DEPTH = 10
GRAPHQL_MAX_TOKENS = 2000
GRAPHQL_INTROSPECTION = env.bool("GRAPHQL_INTROSPECTION", default=DEBUG)

STRAWBERRY_DJANGO = {
    "FIELD_DESCRIPTION_FROM_HELP_TEXT": True,
    "TYPE_DESCRIPTION_FROM_MODEL_DOCSTRING": True,
    "GENERATE_ENUMS_FROM_CHOICES": True,
}

# --- Logging (document 04, "Logging and monitoring"; A.8.15) --------------
# One JSON object per line on stdout for the central log platform. The
# redaction filter sits on the handler, so it covers every logger, including
# Django's, Celery's and third-party ones that propagate to root.
LOG_LEVEL = env("LOG_LEVEL", default="INFO")
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "request_id": {"()": "apps.core.logging.RequestIdFilter"},
        "redact": {"()": "apps.core.logging.RedactingFilter"},
    },
    "formatters": {"json": {"()": "apps.core.logging.JsonFormatter"}},
    "handlers": {
        "console": {"class": "logging.StreamHandler", "formatter": "json", "filters": ["request_id", "redact"]},
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
    # Replace Django's default handlers for "django" (plain-text console and
    # mail_admins), so its records are JSON and redacted like the rest.
    "loggers": {"django": {"handlers": ["console"], "level": LOG_LEVEL, "propagate": False}},
}
