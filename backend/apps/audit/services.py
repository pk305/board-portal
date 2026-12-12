import threading

from django.db import connection, transaction
from django.utils import timezone

# Key for pg_advisory_xact_lock: every audit write takes it, so records are
# appended strictly one at a time and the chain cannot fork (M10-R2).
AUDIT_CHAIN_LOCK_KEY = 0x41554449  # "AUDI"

_local = threading.local()


def set_request_context(ip: str | None, user_agent: str):
    _local.ip = ip
    _local.ua = user_agent


def log_event(action: str, actor=None, obj=None, metadata: dict | None = None):
    """Write one tamper-evident audit record."""
    from .models import AuditLog

    with transaction.atomic():
        _lock_chain()
        last = AuditLog.objects.order_by("-id").only("hash").first()
        entry = AuditLog(
            actor=actor if getattr(actor, "is_authenticated", False) else None,
            actor_email=getattr(actor, "email", "") or "",
            action=action,
            object_type=obj.__class__.__name__ if obj is not None else "",
            object_id=str(getattr(obj, "pk", "")) if obj is not None else "",
            object_repr=str(obj)[:255] if obj is not None else "",
            metadata=metadata or {},
            ip_address=getattr(_local, "ip", None),
            user_agent=getattr(_local, "ua", "")[:512],
            prev_hash=last.hash if last else "",
        )
        entry.at = timezone.now()
        entry.hash = entry.compute_hash()
        entry.save()
    return entry


def _lock_chain():
    if connection.vendor == "postgresql":
        with connection.cursor() as cur:
            cur.execute("SELECT pg_advisory_xact_lock(%s)", [AUDIT_CHAIN_LOCK_KEY])


def verify_chain() -> tuple[bool, int | None]:
    """Return (ok, first_broken_id)."""
    ok, broken, _ = verify_chain_counted()
    return ok, broken


def verify_chain_counted() -> tuple[bool, int | None, int]:
    """Return (ok, first_broken_id, records_checked)."""
    from .models import AuditLog

    prev, n = "", 0
    for entry in AuditLog.objects.order_by("id").iterator(chunk_size=2000):
        n += 1
        if entry.prev_hash != prev or entry.compute_hash() != entry.hash:
            return False, entry.id, n
        prev = entry.hash
    return True, None, n


def run_chain_check(triggered_by=None):
    """Verify the whole chain and store the result for auditChainStatus (M10-R3)."""
    from .models import AuditChainCheck

    ok, broken, n = verify_chain_counted()
    return AuditChainCheck.objects.create(
        ok=ok, first_broken_id=broken, records_checked=n,
        triggered_by=triggered_by if getattr(triggered_by, "is_authenticated", False) else None,
    )


def latest_chain_check():
    from .models import AuditChainCheck

    return AuditChainCheck.objects.order_by("-checked_at", "-id").first()
