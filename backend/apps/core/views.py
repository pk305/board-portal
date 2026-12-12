import logging
import time

from django.conf import settings
from django.db import connection, transaction
from django.http import JsonResponse
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_GET
from strawberry.django.views import GraphQLView

logger = logging.getLogger(__name__)

# Each dependency gets this long (seconds) before it counts as down, so a probe
# answers well inside a typical 5-10 s orchestrator timeout.
READY_TIMEOUT = 2


class PortalGraphQLView(GraphQLView):
    """GraphQL endpoint. GraphiQL only in DEBUG (set via schema introspection flags)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("graphql_ide", "graphiql" if settings.DEBUG else None)
        super().__init__(*args, **kwargs)


# --- Health (document 04, "Logging and monitoring": service down alerts) ----
# Both endpoints are unauthenticated and say nothing about the system beyond
# ok / not ok: no versions, hosts, error text or credentials.


@csrf_exempt
@never_cache
@require_GET
def health(_request):
    """Liveness: the process is up and serving. Calls no dependency."""
    return JsonResponse({"status": "ok"})


def check_database():
    with transaction.atomic(), connection.cursor() as cursor:
        if connection.vendor == "postgresql":
            cursor.execute(f"SET LOCAL statement_timeout = {READY_TIMEOUT * 1000}")
        cursor.execute("SELECT 1")
        cursor.fetchone()


def check_redis():
    import redis

    client = redis.Redis.from_url(settings.CELERY_BROKER_URL, socket_connect_timeout=READY_TIMEOUT,
                                  socket_timeout=READY_TIMEOUT)
    try:
        if not client.ping():
            raise ConnectionError("no PONG")
    finally:
        client.close()


def check_storage():
    import boto3
    from botocore.config import Config

    client = boto3.client(
        "s3",
        endpoint_url=settings.STORAGE_ENDPOINT_URL or None,
        aws_access_key_id=settings.STORAGE_ACCESS_KEY,
        aws_secret_access_key=settings.STORAGE_SECRET_KEY,
        region_name=settings.STORAGE_REGION,
        config=Config(signature_version="s3v4", connect_timeout=READY_TIMEOUT, read_timeout=READY_TIMEOUT,
                      retries={"max_attempts": 1, "mode": "standard"}),
    )
    client.head_bucket(Bucket=settings.STORAGE_BUCKET)


READY_CHECKS = {"database": check_database, "redis": check_redis, "storage": check_storage}


@csrf_exempt
@never_cache
@require_GET
def ready(_request):
    """Readiness: the database, Redis and object storage all answer.

    200 {"status": "ok", "checks": {name: "ok"}} or
    503 {"status": "unavailable", "failing": [names]}.
    """
    checks, failing = {}, []
    for name, check in READY_CHECKS.items():
        started = time.monotonic()
        try:
            check()
            checks[name] = "ok"
        except Exception as exc:  # any failure means not ready
            failing.append(name)
            # Type only: exception text can carry hosts or credentials.
            logger.warning("readiness check failed", extra={"check": name, "error_type": type(exc).__name__,
                                                            "elapsed_ms": int((time.monotonic() - started) * 1000)})
    if failing:
        return JsonResponse({"status": "unavailable", "failing": failing}, status=503)
    return JsonResponse({"status": "ok", "checks": checks})
