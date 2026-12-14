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
    effect_note: str = ""

    def can_submit(self, user, target) -> bool:
        return False

    def eligible_checkers(self, req):
        from django.contrib.auth import get_user_model

        return get_user_model().objects.none()

    def conflicted_user_ids(self, req) -> set:
        return set()

    def target_key(self, target, payload: dict) -> str:
        if target is None:
            raise NotImplementedError(f"{self.code}: creates must define target_key()")
        return f"{target._meta.label_lower}:{target.pk}"

    def target_label(self, target, payload: dict) -> str:
        return str(target) if target is not None else ""

    def board_for(self, target, payload: dict):
        return None

    def snapshot(self, target) -> dict:
        return {}

    def validate(self, maker, target, payload: dict) -> dict:
        return payload

    def apply(self, req, checker) -> dict | None:
        raise NotImplementedError

    def describe(self, req) -> list[tuple[str, Any, Any]]:
        rows = []
        for key, new in req.payload.items():
            rows.append((key.replace("_", " ").capitalize(), req.before.get(key), new))
        return rows


_ACTIONS: dict[str, ApprovalAction] = {}


def register(action):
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



@dataclass
class InboxItem:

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
    if fn not in _SOURCES:
        _SOURCES.append(fn)
    return fn


def inbox_sources() -> list[InboxSource]:
    return list(_SOURCES)
