from .base import *  # noqa: F401,F403

DEBUG = True
GRAPHQL_INTROSPECTION = True
MFA_REQUIRED = env.bool("MFA_REQUIRED", default=False)  # noqa: F405
PASSWORD_HASHERS = ["django.contrib.auth.hashers.PBKDF2PasswordHasher"]

# Run Celery tasks inline in development/tests (no Redis needed)
CELERY_TASK_ALWAYS_EAGER = env.bool("CELERY_TASK_ALWAYS_EAGER", default=True)  # noqa: F405
CELERY_TASK_EAGER_PROPAGATES = False

# Local MinIO from docker-compose (`make storage`). Synthetic data only, so its
# well-known keys are acceptable here and only here; prod.py refuses them.
STORAGE_BUCKET = STORAGE_BUCKET or "board-portal"  # noqa: F405
STORAGE_ENDPOINT_URL = STORAGE_ENDPOINT_URL or "http://localhost:9000"  # noqa: F405
STORAGE_PUBLIC_ENDPOINT_URL = env("STORAGE_PUBLIC_ENDPOINT_URL", default="") or STORAGE_ENDPOINT_URL  # noqa: F405
STORAGE_ACCESS_KEY = STORAGE_ACCESS_KEY or "minioadmin"  # noqa: F405
STORAGE_SECRET_KEY = STORAGE_SECRET_KEY or "minioadmin"  # noqa: F405
