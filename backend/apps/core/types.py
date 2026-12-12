"""Shared GraphQL types/enums."""
import strawberry

from .errors import ValidationFailed


def check_choice(value: str | None, choices, field: str) -> str | None:
    """Validate a string input against a Django TextChoices class."""
    if value is None:
        return None
    if value not in choices.values:
        raise ValidationFailed(f"Invalid {field}: {value}. Allowed: {', '.join(choices.values)}")
    return value


@strawberry.type
class OperationResult:
    ok: bool
    message: str | None = None


@strawberry.type
class PageInfo:
    total: int
    offset: int
    limit: int


def paginate(qs, offset: int = 0, limit: int = 50):
    limit = max(1, min(limit, 200))
    return qs[offset : offset + limit], PageInfo(total=qs.count(), offset=offset, limit=limit)


def check_list_option(value: str | None, list_name: str, field: str) -> str | None:
    """Validate a code against an active administrator-maintained list (core.ListOption)."""
    from .models import ListOption

    if value is None:
        return None
    if not ListOption.objects.filter(list_name=list_name, code=value, is_active=True).exists():
        allowed = ListOption.objects.filter(list_name=list_name, is_active=True).values_list("code", flat=True)
        raise ValidationFailed(f"Invalid {field}: {value}. Allowed: {', '.join(allowed)}")
    return value
