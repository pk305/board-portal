from datetime import datetime

import strawberry
from strawberry.types import Info

from apps.accounts.types import UserType
from apps.documents.types import DocumentType

from . import registry, services
from .models import ApprovalRequest
from .workdays import working_days_between


def _viewer(info: Info):
    return info.context.request.user


def _fmt(value) -> str | None:
    if value is None:
        return None
    if isinstance(value, bool):
        return "Yes" if value else "No"
    return str(value)


@strawberry.type
class ApprovalChange:
    label: str
    old: str | None
    new: str | None


def _age_working_days(since: datetime) -> int:
    from django.utils import timezone

    return working_days_between(timezone.localtime(since).date(), timezone.localdate())


@strawberry.type
class ApprovalRequestType:
    _req: strawberry.Private[ApprovalRequest]

    @strawberry.field
    def id(self) -> strawberry.ID:
        return strawberry.ID(str(self._req.pk))

    @strawberry.field
    def action(self) -> str:
        return self._req.action

    @strawberry.field
    def rule(self) -> str:
        return self._req.rule

    @strawberry.field
    def action_title(self) -> str:
        return registry.get(self._req.action).title

    @strawberry.field(description="What happens on approval, in plain language.")
    def effect_note(self) -> str:
        return registry.get(self._req.action).effect_note

    @strawberry.field
    def status(self) -> str:
        return self._req.status

    @strawberry.field
    def status_label(self) -> str:
        return self._req.get_status_display()

    @strawberry.field
    def target_label(self) -> str:
        return self._req.target_label

    @strawberry.field
    def target_type(self) -> str:
        return self._req.content_type.model if self._req.content_type_id else ""

    @strawberry.field
    def target_id(self) -> str | None:
        return self._req.object_id or None

    @strawberry.field
    def reason(self) -> str:
        return self._req.reason

    @strawberry.field
    def maker(self) -> UserType:
        return self._req.maker

    @strawberry.field
    def submitted_at(self) -> datetime:
        return self._req.submitted_at

    @strawberry.field
    def checker(self) -> UserType | None:
        return self._req.checker

    @strawberry.field
    def decided_at(self) -> datetime | None:
        return self._req.decided_at

    @strawberry.field
    def decision_reason(self) -> str:
        return self._req.decision_reason

    @strawberry.field
    def escalated_at(self) -> datetime | None:
        return self._req.escalated_at

    @strawberry.field
    def escalated_to(self) -> UserType | None:
        return self._req.escalated_to

    @strawberry.field
    def version(self) -> int:
        return self._req.version

    @strawberry.field
    def previous_id(self) -> strawberry.ID | None:
        return strawberry.ID(str(self._req.previous_id)) if self._req.previous_id else None

    @strawberry.field
    def board_name(self) -> str | None:
        return self._req.board.name if self._req.board_id else None

    @strawberry.field(description="Working days since submission (MC-R8).")
    def age_working_days(self) -> int:
        return _age_working_days(self._req.submitted_at)

    @strawberry.field(description="Old and new values side by side (MC-R3).")
    def changes(self) -> list[ApprovalChange]:
        return [ApprovalChange(label=label, old=_fmt(old), new=_fmt(new))
                for label, old, new in registry.get(self._req.action).describe(self._req)]

    @strawberry.field(description="Supporting papers the viewer may open (need-to-know filter applies).")
    def supporting_documents(self, info: Info) -> list[DocumentType]:
        from apps.documents.access import visible_documents

        ids = self._req.supporting_documents.values("pk")
        return list(visible_documents(_viewer(info)).filter(pk__in=ids))

    @strawberry.field(description="True when no one is named for this action and it went to the GCS / Group CEO (MC-R7).")
    def routed_to_fallback(self) -> bool:
        return self._req.status == ApprovalRequest.Status.PENDING and services.is_fallback_routed(self._req)

    @strawberry.field(description="People who may check this request now (never the maker).")
    def checkers(self) -> list[UserType]:
        if self._req.status != ApprovalRequest.Status.PENDING:
            return []
        return list(services.checkers_for(self._req)[:20])

    @strawberry.field
    def can_approve(self, info: Info) -> bool:
        return services.can_approve(_viewer(info), self._req)[0]

    @strawberry.field(description="Why the viewer cannot approve, if they cannot.")
    def cannot_approve_reason(self, info: Info) -> str | None:
        ok, why = services.can_approve(_viewer(info), self._req)
        return None if ok else why

    @strawberry.field
    def can_withdraw(self, info: Info) -> bool:
        return self._req.status == ApprovalRequest.Status.PENDING and _viewer(info).pk == self._req.maker_id

    @strawberry.field(description="Maker may submit a new version (MC-R5).")
    def can_resubmit(self, info: Info) -> bool:
        S = ApprovalRequest.Status
        return (_viewer(info).pk == self._req.maker_id
                and self._req.status in (S.PENDING, S.REJECTED, S.FAILED, S.SUPERSEDED)
                and not ApprovalRequest.objects.filter(previous=self._req).exists())


def to_type(req: ApprovalRequest) -> ApprovalRequestType:
    return ApprovalRequestType(_req=req)


@strawberry.type
class ApprovalInboxItem:
    key: str
    kind: str
    title: str
    link: str
    waiting_since: datetime
    age_working_days: int
    board_name: str | None
    maker_name: str | None
    escalated: bool
    request_id: strawberry.ID | None


def inbox_item(item) -> ApprovalInboxItem:
    req = item.extra.get("request")
    return ApprovalInboxItem(
        key=item.key, kind=item.kind, title=item.title, link=item.link, waiting_since=item.waiting_since,
        age_working_days=_age_working_days(item.waiting_since),
        board_name=getattr(item.board, "name", None),
        maker_name=(item.maker.get_full_name() or item.maker.email) if item.maker else None,
        escalated=bool(item.extra.get("escalated_at")),
        request_id=strawberry.ID(str(req.pk)) if req else None,
    )


@strawberry.type
class ApprovalDecisionResult:
    request: ApprovalRequestType
    message: str | None = None
    one_time_password: str | None = strawberry.field(
        default=None, description="Shown once to the approving checker (MC1 create user, MC2 password reset); never stored.")
