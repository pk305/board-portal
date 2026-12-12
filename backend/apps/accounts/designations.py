"""Maker-checker designations (doc 02 "Maker-checker rules").

Checkers such as the Group Company Secretary or the CFO are *designations* held
by ordinary users, not roles. A user may hold several. Grants and ends are kept
as history (`UserDesignation.ended_at`); only rows with no end are current.

Public API used by other apps:
    Designation                      - the codes
    has_designation(user, *codes)    - does an active user currently hold any code
    users_with_designation(*codes)   - active users currently holding any code
"""
from django.db import models


class Designation(models.TextChoices):
    GROUP_COMPANY_SECRETARY = "GROUP_COMPANY_SECRETARY", "Group Company Secretary"
    GROUP_CEO = "GROUP_CEO", "Group CEO"
    GROUP_LEGAL = "GROUP_LEGAL", "Group Legal"
    HEAD_RISK_COMPLIANCE = "HEAD_RISK_COMPLIANCE", "Head of Risk & Compliance"
    CFO = "CFO", "Chief Financial Officer"
    CRO = "CRO", "Chief Risk Officer"


def _codes(codes) -> list[str]:
    return [str(c) for c in codes]


def has_designation(user, *codes) -> bool:
    """True if `user` is active and currently holds any of `codes`."""
    if user is None or not getattr(user, "is_authenticated", False) or not user.is_active or not codes:
        return False
    from .models import UserDesignation

    return UserDesignation.objects.filter(user=user, code__in=_codes(codes), ended_at__isnull=True).exists()


def users_with_designation(*codes):
    """Active users currently holding any of `codes` (QuerySet[User], distinct)."""
    from .models import User

    if not codes:
        return User.objects.none()
    return User.objects.filter(
        is_active=True, designations__code__in=_codes(codes), designations__ended_at__isnull=True
    ).distinct()


def current_designations(user) -> list[str]:
    from .models import UserDesignation

    return list(UserDesignation.objects.filter(user=user, ended_at__isnull=True).values_list("code", flat=True))
