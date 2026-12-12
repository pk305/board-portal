"""Maker-checker action registry and inbox sources.

Every controlled action (doc 02 MC1-MC14) is an `ApprovalAction` subclass
registered once at import time:

    from apps.approvals.registry import ApprovalAction, register

    @register
    class VerifyTraining(ApprovalAction):
        code = "MC12_VERIFY_TRAINING"   # unique key stored on ApprovalRequest.action
        rule = "MC12"
        title = "Verify a training record"
        model = TrainingRecord          # target model (None for creates)
        ...

The services (services.py) enforce the general rules centrally: the maker and
anyone in `conflicted_user_ids` can never check (MC-R1), MC-R7 routing when
nobody is eligible, staleness, audit and notifications.

Native workflows that already have their own decision step (gift decisions,
conflict decisions, filing evidence ...) plug into the shared inbox and the
MC-R8 escalation with `register_inbox_source`.
"""
from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from django.db.models import Model


class ApprovalAction:
    code: str = ""
    rule: str = ""
    title: str = ""
    model: type[Model] | None = None
    # Shown to the checker under the field list, e.g. "The user receives a one-time password."
    effect_note: str = ""

    # --- who --------------------------------------------------------------
    def can_submit(self, user, target) -> bool:
        """May `user` make this change on `target` (None for creates)?"""
        return False

    def eligible_checkers(self, req):
        """QuerySet[User] who may check `req`. Need not exclude the maker: services do (MC-R1)."""
        from django.contrib.auth import get_user_model

        return get_user_model().objects.none()

    def conflicted_user_ids(self, req) -> set:
        """People who must never check this request besides the maker, e.g. the user whose role changes."""
        return set()

    # --- what -------------------------------------------------------------
    def target_key(self, target, payload: dict) -> str:
        """Identity for "one awaiting request per (action, target)". Override for creates."""
        if target is None:
            raise NotImplementedError(f"{self.code}: creates must define target_key()")
        return f"{target._meta.label_lower}:{target.pk}"

    def target_label(self, target, payload: dict) -> str:
        return str(target) if target is not None else ""

    def board_for(self, target, payload: dict):
        """Board used for scoping and notifications (optional)."""
        return None

    def snapshot(self, target) -> dict:
        """JSON-serialisable values of `target` that the change depends on; compared again at approval."""
        return {}

    def validate(self, maker, target, payload: dict) -> dict:
        """Check and normalise the payload; raise ValidationFailed/PermissionDenied. Returns the payload to store."""
        return payload

    def apply(self, req, checker) -> dict | None:
        """Make the change (inside a transaction). May return {"one_time_password": ..., "message": ...};
        values returned here are shown to the checker once and never stored."""
        raise NotImplementedError

    def describe(self, req) -> list[tuple[str, Any, Any]]:
        """(label, old, new) rows for the side-by-side view (MC-R3)."""
        rows = []
        for key, new in req.payload.items():
            rows.append((key.replace("_", " ").capitalize(), req.before.get(key), new))
        return rows


_ACTIONS: dict[str, ApprovalAction] = {}


def register(action):
    """Register an action class or instance. Usable as a class decorator."""
    instance = action() if isinstance(action, type) else action
    if not instance.code:
        raise ValueError("ApprovalAction.code is required")
    _ACTIONS[instance.code] = instance
    return action


def get(code: str) -> ApprovalAction:
    try:
        return _ACTIONS[code]
    except KeyError:
        from apps.core.errors import ValidationFailed

        raise ValidationFailed(f"Unknown approval action: {code}") from None


def all_actions() -> list[ApprovalAction]:
    return list(_ACTIONS.values())


# ---- Inbox sources (native workflows) --------------------------------------

@dataclass
class InboxItem:
    """One thing waiting for a decision, from a native workflow.

    key           stable unique string, e.g. f"gift:{gift.pk}" (used to escalate once)
    kind          short code shown as a label, e.g. "MC11" or "GIFT_DECISION"
    title         plain-language title for the in-app inbox (not emailed)
    link          portal path, e.g. "/compliance/gifts/<id>"
    waiting_since when the item started waiting (aware datetime)
    board         entities.Board or None
    maker         the user who made it (never notified as escalation target) or None
    """

    key: str
    kind: str
    title: str
    link: str
    waiting_since: datetime
    board: Any = None
    maker: Any = None
    extra: dict = field(default_factory=dict)


InboxSource = Callable[[Any], Iterable[InboxItem]]
_SOURCES: list[InboxSource] = []


def register_inbox_source(fn: InboxSource) -> InboxSource:
    """`fn(user)` returns the InboxItems `user` can decide; `fn(None)` returns every pending item
    (used by the MC-R8 escalation job). Usable as a decorator."""
    if fn not in _SOURCES:
        _SOURCES.append(fn)
    return fn


def inbox_sources() -> list[InboxSource]:
    return list(_SOURCES)
