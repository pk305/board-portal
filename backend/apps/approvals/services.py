"""The shared maker-checker service (doc 02 "Maker-checker rules", W8).

Public API (other apps use these, never the model directly):

    submit(maker, code, target, payload, reason, documents=()) -> ApprovalRequest
    resubmit(maker, request_id, payload=None, reason=None, documents=None) -> ApprovalRequest
    approve(checker, request_id, comment="") -> (ApprovalRequest, dict)   # dict: one-time values for the checker
    reject(checker, request_id, reason) -> ApprovalRequest
    withdraw(maker, request_id, reason="") -> ApprovalRequest
    checkers_for(req) -> QuerySet[User]
    can_approve(user, req) -> (bool, str)
    pending_request_for(target, code=None) -> ApprovalRequest | None
    pending_requests_for(target) -> list[ApprovalRequest]
    inbox_for(user) -> list[InboxItem]
    escalate_overdue(now=None) -> int
"""
import json
import logging

from django.contrib.auth import get_user_model
from django.contrib.contenttypes.models import ContentType
from django.core.serializers.json import DjangoJSONEncoder
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.utils import timezone

from apps.accounts.designations import Designation, users_with_designation
from apps.audit.services import log_event
from apps.core.errors import PermissionDenied, PortalError, ValidationFailed
from apps.core.permissions import Role

from . import registry
from .models import ApprovalRequest, InboxEscalation
from .registry import InboxItem
from .workdays import working_days_between

log = logging.getLogger(__name__)
User = get_user_model()
S = ApprovalRequest.Status

STALE_MESSAGE = ("The record changed after this request was submitted, so it was not applied. "
                 "The maker must submit the change again.")


def _json(value) -> dict:
    """Normalise to what a JSONField stores, so snapshots compare reliably."""
    return json.loads(json.dumps(value or {}, cls=DjangoJSONEncoder))


def _notify(user, title, link, body=""):
    from apps.notifications.models import Notification
    from apps.notifications.services import notify

    # In-app title may name the action; the email is generic (S4, M11-R1).
    notify(user, Notification.Kind.APPROVAL, title, body, link)


def _link(req) -> str:
    return f"/approvals/{req.pk}"


# ---- Routing (MC-R1, MC-R7) ---------------------------------------------------

def _excluded_ids(req) -> set:
    action = registry.get(req.action)
    return {req.maker_id, *action.conflicted_user_ids(req)}


def escalation_contacts(excluded_ids) -> list:
    """Group Company Secretary, or the Group CEO when the GCS is excluded (the maker). Never an excluded person."""
    excluded_ids = set(excluded_ids)
    for code in (Designation.GROUP_COMPANY_SECRETARY, Designation.GROUP_CEO):
        people = [u for u in users_with_designation(code) if u.pk not in excluded_ids]
        if people:
            return people
    return []


def checkers_for(req):
    """Everyone who may check `req` now. Never the maker or a conflicted person (MC-R1).
    If the action names nobody, the request goes to the GCS, else the Group CEO (MC-R7)."""
    action = registry.get(req.action)
    excluded = _excluded_ids(req)
    qs = action.eligible_checkers(req).filter(is_active=True).exclude(pk__in=excluded).distinct()
    if qs.exists():
        return qs
    return User.objects.filter(pk__in=[u.pk for u in escalation_contacts(excluded)])


def is_fallback_routed(req) -> bool:
    action = registry.get(req.action)
    return not action.eligible_checkers(req).filter(is_active=True).exclude(pk__in=_excluded_ids(req)).exists()


def can_approve(user, req) -> tuple[bool, str]:
    """(allowed, reason shown when not). Checked server-side on every decision."""
    if req.status != S.PENDING:
        return False, "This request has already been decided."
    if user.pk == req.maker_id:
        return False, "You submitted this request; a different person must check it."
    if user.pk in _excluded_ids(req):
        return False, "This change concerns you, so you cannot check it."
    if not checkers_for(req).filter(pk=user.pk).exists():
        return False, "You are not an eligible checker for this request."
    return True, ""


def can_view(user, req) -> bool:
    if user.pk in {req.maker_id, req.checker_id, req.escalated_to_id} or user.role == Role.AUDITOR:
        return True
    if req.status == S.PENDING and checkers_for(req).filter(pk=user.pk).exists():
        return True
    # Escalation contacts follow every pending item (MC-R8).
    return req.status == S.PENDING and user.pk in {u.pk for u in escalation_contacts({req.maker_id})}


def get_request_for(user, request_id) -> ApprovalRequest:
    req = ApprovalRequest.objects.filter(pk=request_id).select_related("maker", "checker").first()
    if req is None or not can_view(user, req):
        raise PermissionDenied("Approval request not found or access restricted.")
    return req


# ---- Lookups for records (MC-R2 "Awaiting approval") ---------------------------

def _target_filter(target) -> Q:
    ct = ContentType.objects.get_for_model(target.__class__)
    return Q(content_type=ct, object_id=str(target.pk))


def pending_requests_for(target) -> list[ApprovalRequest]:
    if target is None or target.pk is None:
        return []
    return list(ApprovalRequest.objects.filter(_target_filter(target), status=S.PENDING).select_related("maker"))


def pending_request_for(target, code: str | None = None) -> ApprovalRequest | None:
    reqs = [r for r in pending_requests_for(target) if code is None or r.action == code]
    return reqs[0] if reqs else None


# ---- Maker ---------------------------------------------------------------------

def _clean_documents(maker, documents):
    if not documents:
        return []
    from apps.documents.access import visible_documents

    ids = [str(d.pk if hasattr(d, "pk") else d) for d in documents]
    docs = list(visible_documents(maker).filter(pk__in=ids))
    if len(docs) != len(set(ids)):
        raise ValidationFailed("One or more supporting papers were not found.")
    return docs


def submit(maker, code: str, target, payload: dict, reason: str, documents=(), _previous=None) -> ApprovalRequest:
    """Hold a change for approval (MC-R2). Returns the pending request; the target is not touched.

    A maker submitting again for the same (action, target) replaces their own
    pending request: the old one is SUPERSEDED and approval starts again (MC-R5).
    """
    action = registry.get(code)
    reason = (reason or "").strip()
    if not reason:
        raise ValidationFailed("Give a reason for the change; the checker sees it.")
    if not action.can_submit(maker, target):
        raise PermissionDenied("You cannot submit this change.")
    payload = _json(action.validate(maker, target, dict(payload or {})))
    docs = _clean_documents(maker, documents)
    key = action.target_key(target, payload)

    with transaction.atomic():
        existing = ApprovalRequest.objects.select_for_update().filter(action=code, target_key=key, status=S.PENDING).first()
        previous = _previous
        if existing is not None:
            if existing.maker_id != maker.pk:
                raise ValidationFailed("This change is already awaiting approval. "
                                       "Ask the person who submitted it to withdraw it first.")
            _supersede(existing, maker, "Replaced by a new version from the maker.")
            previous = existing
        req = ApprovalRequest(
            action=code, rule=action.rule, target_key=key,
            target_label=action.target_label(target, payload)[:255],
            payload=payload, before=_json(action.snapshot(target)) if target is not None else {},
            reason=reason, maker=maker, board=action.board_for(target, payload),
            version=(previous.version + 1) if previous else 1, previous=previous,
        )
        if target is not None:
            req.content_type = ContentType.objects.get_for_model(target.__class__)
            req.object_id = str(target.pk)
        try:
            with transaction.atomic():
                req.save()
        except IntegrityError:
            raise ValidationFailed("This change is already awaiting approval.") from None
        if docs:
            req.supporting_documents.set(docs)
        log_event("APPROVAL_SUBMITTED", actor=maker, obj=req, metadata={
            "action": code, "rule": action.rule, "version": req.version,
            "target_type": req.content_type.model if req.content_type_id else "",
            "target_id": req.object_id, "previous": str(previous.pk) if previous else None,
        })
        checkers = list(checkers_for(req))
        if not checkers:
            log.warning("approval %s has no checker: no Group Company Secretary or Group CEO designated", req.pk)
        for u in checkers:
            _notify(u, f"Approval needed: {action.title}", _link(req))
    return req


def _supersede(req, actor, message):
    req.status = S.SUPERSEDED
    req.decided_at = timezone.now()
    req.decision_reason = message
    req.save(update_fields=["status", "decided_at", "decision_reason"])
    log_event("APPROVAL_SUPERSEDED", actor=actor, obj=req, metadata={"action": req.action, "reason": message})


def resubmit(maker, request_id, payload: dict | None = None, reason: str | None = None, documents=None) -> ApprovalRequest:
    """Maker edits a pending, rejected or failed request: a new version, approval starts again (MC-R5)."""
    old = ApprovalRequest.objects.filter(pk=request_id).first()
    if old is None or old.maker_id != maker.pk:
        raise PermissionDenied("Only the person who submitted this request can edit it.")
    if old.status not in (S.PENDING, S.REJECTED, S.FAILED, S.SUPERSEDED):
        raise ValidationFailed("This request can no longer be edited.")
    if getattr(old, "next", None) is not None:
        raise ValidationFailed("A newer version of this request exists.")
    target = old.target if old.content_type_id else None
    if old.content_type_id and target is None:
        raise ValidationFailed("The record no longer exists.")
    docs = documents if documents is not None else list(old.supporting_documents.all())
    return submit(maker, old.action, target, payload if payload is not None else old.payload,
                  reason if reason is not None else old.reason, docs, _previous=old)


def withdraw(maker, request_id, reason: str = "") -> ApprovalRequest:
    with transaction.atomic():
        req = ApprovalRequest.objects.select_for_update().filter(pk=request_id).first()
        if req is None or req.maker_id != maker.pk:
            raise PermissionDenied("Only the person who submitted this request can withdraw it.")
        if req.status != S.PENDING:
            raise ValidationFailed("Only a request awaiting approval can be withdrawn.")
        req.status = S.WITHDRAWN
        req.decided_at = timezone.now()
        req.decision_reason = (reason or "").strip()
        req.save(update_fields=["status", "decided_at", "decision_reason"])
        log_event("APPROVAL_WITHDRAWN", actor=maker, obj=req, metadata={"action": req.action, "reason": req.decision_reason})
    return req


# ---- Checker -------------------------------------------------------------------

def _decision_audit(event, req, extra=None):
    meta = {
        "action": req.action, "rule": req.rule, "version": req.version,
        "maker": str(req.maker_id), "maker_email": req.maker.email, "submitted_at": req.submitted_at.isoformat(),
        "checker": str(req.checker_id) if req.checker_id else None,
        "checker_email": req.checker.email if req.checker_id else None,
        "decided_at": req.decided_at.isoformat() if req.decided_at else None,
        "decision": req.status, "reason": req.decision_reason,
        "target_type": req.content_type.model if req.content_type_id else "", "target_id": req.object_id,
    }
    meta.update(extra or {})
    log_event(event, actor=req.checker, obj=req, metadata=meta)


def _locked_pending(request_id) -> ApprovalRequest:
    req = ApprovalRequest.objects.select_for_update().filter(pk=request_id).first()
    if req is None:
        raise PermissionDenied("Approval request not found or access restricted.")
    return req


def approve(checker, request_id, comment: str = "") -> tuple[ApprovalRequest, dict]:
    """Apply the change if `checker` may (MC-R1) and the record is unchanged since submission.

    Returns (request, result). `result` holds values to show the checker once
    (e.g. a one-time password); it is never stored. If the target changed the
    request is SUPERSEDED; if applying fails validation it is FAILED. In both
    cases the maker is told and nothing changes.
    """
    result: dict = {}
    with transaction.atomic():
        req = _locked_pending(request_id)
        ok, why = can_approve(checker, req)
        if not ok:
            raise PermissionDenied(why)
        action = registry.get(req.action)
        now = timezone.now()
        req.checker, req.decided_at = checker, now
        target = req.target if req.content_type_id else None
        if req.content_type_id and (target is None or _json(action.snapshot(target)) != req.before):
            req.status, req.decision_reason = S.SUPERSEDED, STALE_MESSAGE
            req.save(update_fields=["status", "checker", "decided_at", "decision_reason"])
            _decision_audit("APPROVAL_STALE", req)
            _notify(req.maker, f"Not applied, record changed: {action.title}", _link(req))
            return req, result
        try:
            with transaction.atomic():
                result = action.apply(req, checker) or {}
        except PortalError as exc:
            req.status, req.decision_reason = S.FAILED, str(exc)
            req.save(update_fields=["status", "checker", "decided_at", "decision_reason"])
            _decision_audit("APPROVAL_FAILED", req)
            _notify(req.maker, f"Could not be applied: {action.title}", _link(req))
            return req, {}
        new_target = result.pop("target", None)
        if new_target is not None and not req.content_type_id:
            req.content_type = ContentType.objects.get_for_model(new_target.__class__)
            req.object_id = str(new_target.pk)
        req.status, req.decision_reason = S.APPROVED, (comment or "").strip()
        req.save(update_fields=["status", "checker", "decided_at", "decision_reason", "content_type", "object_id"])
        _decision_audit("APPROVAL_APPROVED", req)
        _notify(req.maker, f"Approved: {action.title}", _link(req))
    return req, result


def reject(checker, request_id, reason: str) -> ApprovalRequest:
    """Reject with a reason (required, MC-R4); the request returns to the maker."""
    reason = (reason or "").strip()
    if not reason:
        raise ValidationFailed("Give a reason for the rejection; it is sent back to the maker.")
    with transaction.atomic():
        req = _locked_pending(request_id)
        ok, why = can_approve(checker, req)
        if not ok:
            raise PermissionDenied(why)
        req.status, req.checker, req.decided_at, req.decision_reason = S.REJECTED, checker, timezone.now(), reason
        req.save(update_fields=["status", "checker", "decided_at", "decision_reason"])
        _decision_audit("APPROVAL_REJECTED", req)
        _notify(req.maker, f"Returned to you: {registry.get(req.action).title}", _link(req))
    return req


# ---- Inbox ---------------------------------------------------------------------

def _request_item(req) -> InboxItem:
    action = registry.get(req.action)
    return InboxItem(
        key=f"approval:{req.pk}", kind=req.rule or req.action, title=f"{action.title}: {req.target_label}".rstrip(": "),
        link=_link(req), waiting_since=req.submitted_at, board=req.board, maker=req.maker,
        extra={"request": req, "escalated_at": req.escalated_at},
    )


def pending_for_checker(user) -> list[ApprovalRequest]:
    pending = ApprovalRequest.objects.filter(status=S.PENDING).exclude(maker=user).select_related("maker", "board")
    return [r for r in pending if checkers_for(r).filter(pk=user.pk).exists()]


def inbox_for(user) -> list[InboxItem]:
    """Everything waiting for `user`'s decision: approval requests plus registered native workflows."""
    items = [_request_item(r) for r in pending_for_checker(user)]
    for source in registry.inbox_sources():
        try:
            items.extend(i for i in source(user) if getattr(i.maker, "pk", None) != user.pk)
        except Exception:  # noqa: BLE001 - one broken source must not empty the inbox
            log.exception("inbox source %s failed", getattr(source, "__name__", source))
    marks = dict(InboxEscalation.objects.filter(key__in=[i.key for i in items]).values_list("key", "escalated_at"))
    for i in items:
        i.extra.setdefault("escalated_at", marks.get(i.key))
    return sorted(items, key=lambda i: i.waiting_since)


# ---- Escalation (MC-R8) --------------------------------------------------------

def is_overdue(waiting_since, now=None, threshold: int | None = None) -> bool:
    """True when more than `threshold` working days have passed since `waiting_since`."""
    from apps.core.models import SystemSettings

    now = now or timezone.now()
    threshold = SystemSettings.load().checker_escalation_working_days if threshold is None else threshold
    return working_days_between(timezone.localtime(waiting_since).date(), timezone.localtime(now).date()) > threshold


def escalate_overdue(now=None) -> int:
    """Flag each item waiting longer than D4 working days to the GCS (Group CEO when the GCS is the maker), once."""
    from apps.core.models import SystemSettings

    now = now or timezone.now()
    threshold = SystemSettings.load().checker_escalation_working_days
    count = 0
    for req in ApprovalRequest.objects.filter(status=S.PENDING, escalated_at__isnull=True).select_related("maker"):
        if not is_overdue(req.submitted_at, now, threshold):
            continue
        contacts = escalation_contacts({req.maker_id})
        with transaction.atomic():
            updated = ApprovalRequest.objects.filter(pk=req.pk, escalated_at__isnull=True).update(
                escalated_at=now, escalated_to=contacts[0] if contacts else None)
            if not updated:
                continue
            req.refresh_from_db()
            log_event("APPROVAL_ESCALATED", actor=None, obj=req, metadata={
                "action": req.action, "rule": req.rule, "submitted_at": req.submitted_at.isoformat(),
                "working_days": threshold, "escalated_to": [str(u.pk) for u in contacts],
            })
            for u in contacts:
                _notify(u, f"Waiting more than {threshold} working days: {registry.get(req.action).title}", _link(req))
        count += 1
    for source in registry.inbox_sources():
        try:
            items = list(source(None))
        except Exception:  # noqa: BLE001
            log.exception("inbox source %s failed during escalation", getattr(source, "__name__", source))
            continue
        done = set(InboxEscalation.objects.filter(key__in=[i.key for i in items]).values_list("key", flat=True))
        for item in items:
            if item.key in done or not is_overdue(item.waiting_since, now, threshold):
                continue
            contacts = escalation_contacts({getattr(item.maker, "pk", None)} - {None})
            _, created = InboxEscalation.objects.get_or_create(
                key=item.key, defaults={"escalated_at": now, "escalated_to": contacts[0] if contacts else None})
            if not created:
                continue
            log_event("APPROVAL_ESCALATED", actor=None, metadata={
                "key": item.key, "kind": item.kind, "waiting_since": item.waiting_since.isoformat(),
                "working_days": threshold, "escalated_to": [str(u.pk) for u in contacts],
            })
            for u in contacts:
                _notify(u, f"Waiting more than {threshold} working days: {item.title}", item.link)
            count += 1
    return count
