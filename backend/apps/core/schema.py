"""Portal-wide settings (administrators edit; every signed-in user reads the policy)."""
from datetime import datetime

import strawberry
from strawberry.types import Info

from apps.audit.services import log_event
from apps.core.errors import ValidationFailed
from apps.core.permissions import IsAdmin, IsAuthenticated, get_user

from .models import ListOption, SystemSettings

# (min, max) for each numeric policy value.
LIMITS = {
    "session_idle_timeout_minutes": (5, 240),
    "login_max_failed_attempts": (3, 20),
    "login_lockout_minutes": (5, 1440),
    "pack_notice_days": (1, 30),
    "circular_resolution_max_days": (1, 90),
    "checker_escalation_working_days": (1, 30),
}
CHOICES = {"late_pack_policy": SystemSettings.LatePackPolicy}


@strawberry.type
class SystemSettingsType:
    session_idle_timeout_minutes: int
    login_max_failed_attempts: int
    login_lockout_minutes: int
    mfa_required: bool
    mfa_enforced_by_server: bool
    effective_mfa_required: bool
    pack_notice_days: int
    late_pack_policy: str
    in_meeting_vote_requires_quorum: bool
    circular_resolution_max_days: int
    electronic_votes_allowed: bool
    circular_resolutions_allowed: bool
    checker_escalation_working_days: int
    updated_at: datetime
    updated_by_name: str | None

    @classmethod
    def from_model(cls, s: SystemSettings) -> "SystemSettingsType":
        return cls(
            session_idle_timeout_minutes=s.session_idle_timeout_minutes,
            login_max_failed_attempts=s.login_max_failed_attempts,
            login_lockout_minutes=s.login_lockout_minutes,
            mfa_required=s.mfa_required,
            mfa_enforced_by_server=s.mfa_enforced_by_server,
            effective_mfa_required=s.effective_mfa_required,
            pack_notice_days=s.pack_notice_days,
            late_pack_policy=s.late_pack_policy,
            in_meeting_vote_requires_quorum=s.in_meeting_vote_requires_quorum,
            circular_resolution_max_days=s.circular_resolution_max_days,
            electronic_votes_allowed=s.electronic_votes_allowed,
            circular_resolutions_allowed=s.circular_resolutions_allowed,
            checker_escalation_working_days=s.checker_escalation_working_days,
            updated_at=s.updated_at,
            updated_by_name=s.updated_by.get_full_name() if s.updated_by else None,
        )


@strawberry.input
class UpdateSystemSettingsInput:
    session_idle_timeout_minutes: int | None = None
    login_max_failed_attempts: int | None = None
    login_lockout_minutes: int | None = None
    mfa_required: bool | None = None
    pack_notice_days: int | None = None
    late_pack_policy: str | None = None
    in_meeting_vote_requires_quorum: bool | None = None
    circular_resolution_max_days: int | None = None
    electronic_votes_allowed: bool | None = None
    circular_resolutions_allowed: bool | None = None
    checker_escalation_working_days: int | None = None


@strawberry.type
class ListOptionType:
    list_name: str
    code: str
    label: str
    sort_order: int
    is_active: bool


@strawberry.input
class ListOptionInput:
    list_name: str
    code: str
    label: str
    sort_order: int = 0
    is_active: bool = True


def _option(o: ListOption) -> ListOptionType:
    return ListOptionType(list_name=o.list_name, code=o.code, label=o.label, sort_order=o.sort_order, is_active=o.is_active)


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[IsAuthenticated])
    def system_settings(self, info: Info) -> SystemSettingsType:
        return SystemSettingsType.from_model(SystemSettings.load())

    @strawberry.field(permission_classes=[IsAuthenticated])
    def list_options(self, info: Info, list_name: str, include_inactive: bool = False) -> list[ListOptionType]:
        qs = ListOption.objects.filter(list_name=list_name)
        if not include_inactive:
            qs = qs.filter(is_active=True)
        return [_option(o) for o in qs]


@strawberry.type
class Mutation:
    @strawberry.mutation(permission_classes=[IsAdmin])
    def save_list_option(self, info: Info, data: ListOptionInput) -> ListOptionType:
        """Add or edit an entity type or committee kind (document 02, M02-R5). Codes cannot be deleted, only deactivated."""
        import re

        actor = get_user(info)
        if data.list_name not in ListOption.ListName.values:
            raise ValidationFailed(f"Unknown list: {data.list_name}.")
        code = data.code.strip().upper()
        if not re.fullmatch(r"[A-Z][A-Z0-9_]{1,31}", code):
            raise ValidationFailed("Code must be 2-32 capital letters, digits or underscores, starting with a letter.")
        if not data.label.strip():
            raise ValidationFailed("Label is required.")
        opt, created = ListOption.objects.update_or_create(
            list_name=data.list_name, code=code,
            defaults={"label": data.label.strip(), "sort_order": data.sort_order, "is_active": data.is_active})
        log_event("LIST_OPTION_SAVED", actor=actor, obj=opt,
                  metadata={"list": data.list_name, "code": code, "created": created, "active": data.is_active})
        return _option(opt)

    @strawberry.mutation(permission_classes=[IsAdmin])
    def update_system_settings(self, info: Info, data: UpdateSystemSettingsInput) -> SystemSettingsType:
        actor = get_user(info)
        s = SystemSettings.load()
        changes = {}
        for field, value in strawberry.asdict(data).items():
            if value is None:
                continue
            if field in LIMITS:
                lo, hi = LIMITS[field]
                if not lo <= value <= hi:
                    raise ValidationFailed(f"{field.replace('_', ' ').capitalize()} must be between {lo} and {hi}.")
            if field in CHOICES and value not in CHOICES[field].values:
                raise ValidationFailed(f"Invalid {field}: {value}.")
            old = getattr(s, field)
            if old != value:
                changes[field] = {"from": old, "to": value}
                setattr(s, field, value)
        if changes:
            s.updated_by = actor
            s.save()
            log_event("SETTINGS_UPDATED", actor=actor, obj=s, metadata=changes)
        return SystemSettingsType.from_model(s)
