"""Adapters that plug native maker-checker workflows into the shared inbox and MC-R8 escalation.

Wave 2 apps expose `pending_checks_for(user) -> list[dict]` with keys
{kind, title, link, waiting_since, board_id, entity_id} and optionally {id, maker_id}.
Items the user made are already excluded by the source.

For escalation (`source(None)`) the item list is the union over every active user,
so an item is found as long as someone can check it.
"""
import hashlib

from django.contrib.auth import get_user_model

from .registry import InboxItem, register_inbox_source


def _key(d: dict) -> str:
    if d.get("id"):
        return f"{d['kind']}:{d['id']}"
    raw = f"{d['kind']}|{d['link']}|{d['title']}|{d['waiting_since'].isoformat() if d.get('waiting_since') else ''}"
    return f"{d['kind']}:{hashlib.sha256(raw.encode()).hexdigest()[:32]}"


def _items(dicts) -> list[InboxItem]:
    from apps.entities.models import Board

    User = get_user_model()
    board_ids = {d.get("board_id") for d in dicts if d.get("board_id")}
    boards = Board.objects.in_bulk(board_ids) if board_ids else {}
    maker_ids = {d.get("maker_id") for d in dicts if d.get("maker_id")}
    makers = User.objects.in_bulk(maker_ids) if maker_ids else {}
    out = []
    for d in dicts:
        if not d.get("waiting_since"):
            continue
        out.append(InboxItem(
            key=_key(d), kind=d["kind"], title=d["title"], link=d["link"], waiting_since=d["waiting_since"],
            board=boards.get(d.get("board_id")), maker=makers.get(d.get("maker_id")),
            extra={"entity_id": d.get("entity_id")},
        ))
    return out


def adapt(pending_checks_for):
    """Wrap a dict-returning `pending_checks_for(user)` as an inbox source."""

    def source(user):
        if user is not None:
            return _items(pending_checks_for(user))
        seen: dict[str, dict] = {}
        for u in get_user_model().objects.filter(is_active=True):
            for d in pending_checks_for(u):
                seen.setdefault(_key(d), d)
        return _items(list(seen.values()))

    source.__name__ = f"adapted_{pending_checks_for.__module__}"
    return source


def register_builtin_sources():
    try:
        from apps.risk.services import pending_checks_for as risk_checks
    except ImportError:
        risk_checks = None
    try:
        from apps.compliance.services import pending_checks_for as compliance_checks
    except ImportError:
        compliance_checks = None
    for fn in (risk_checks, compliance_checks):
        if fn is not None:
            register_inbox_source(adapt(fn))
