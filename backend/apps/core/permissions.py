"""Role-based access control (ISO/IEC 27001 A.5.15 access control, A.8.2 privileged access)."""
from typing import Any

from strawberry.permission import BasePermission
from strawberry.types import Info

from .errors import NotAuthenticated, PermissionDenied


class Role:
    SUPER_ADMIN = "SUPER_ADMIN"
    COMPANY_SECRETARY = "COMPANY_SECRETARY"
    CHAIR = "CHAIR"
    DIRECTOR = "DIRECTOR"
    EXECUTIVE = "EXECUTIVE"
    AUDITOR = "AUDITOR"  # internal/external audit - read-only + audit log
    OBSERVER = "OBSERVER"  # regulator observer / invitee

    ADMINS = {SUPER_ADMIN, COMPANY_SECRETARY}
    GOVERNANCE_ADMINS = {SUPER_ADMIN, COMPANY_SECRETARY, CHAIR}
    AUDIT_READERS = {SUPER_ADMIN, AUDITOR, COMPANY_SECRETARY}


def get_user(info: Info):
    user = info.context.request.user
    if not user or not user.is_authenticated:
        raise NotAuthenticated()
    return user


def require_roles(info: Info, roles: set[str]):
    user = get_user(info)
    if user.role not in roles:
        raise PermissionDenied()
    return user


class IsAuthenticated(BasePermission):
    message = "Authentication required."

    def has_permission(self, source: Any, info: Info, **kwargs) -> bool:
        user = info.context.request.user
        return bool(user and user.is_authenticated)


def HasRole(*roles: str):  # noqa: N802 - reads like a class at call sites
    allowed = set(roles)

    class _HasRole(BasePermission):
        message = "You do not have permission to perform this action."

        def has_permission(self, source: Any, info: Info, **kwargs) -> bool:
            user = info.context.request.user
            return bool(user and user.is_authenticated and user.role in allowed)

    _HasRole.__name__ = f"HasRole_{'_'.join(sorted(allowed))}"
    return _HasRole


IsAdmin = HasRole(*Role.ADMINS)
IsGovernanceAdmin = HasRole(*Role.GOVERNANCE_ADMINS)
IsAuditReader = HasRole(*Role.AUDIT_READERS)
