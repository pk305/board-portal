from datetime import datetime

import strawberry
import strawberry_django
from strawberry import auto
from strawberry.types import Info

from apps.core.permissions import Role

from apps.approvals.pending import PendingApproval, pending_approvals_for

from .designations import Designation
from .models import LoginEvent, User


def _sees_private(info: Info, root: User) -> bool:
    """Contact and account-state details: the user themself and administrators only."""
    viewer = getattr(info.context.request, "user", None)
    if not viewer or not viewer.is_authenticated:
        return False
    return viewer.pk == root.pk or viewer.role in Role.ADMINS


@strawberry_django.type(User)
class UserType:
    id: auto
    email: auto
    first_name: auto
    last_name: auto
    role: auto
    director_type: auto
    title: auto
    nationality: auto
    timezone: auto
    is_active: auto
    mfa_enabled: auto
    last_login: auto
    date_joined: auto

    @strawberry_django.field
    def full_name(self, root: User) -> str:
        return root.get_full_name() or root.email

    @strawberry_django.field
    def initials(self, root: User) -> str:
        return ((root.first_name[:1] + root.last_name[:1]) or root.email[:2]).upper()

    @strawberry_django.field(only=["phone"], description="Visible to the user and administrators; empty for others.")
    def phone(self, root: User, info: Info) -> str:
        return root.phone if _sees_private(info, root) else ""

    @strawberry_django.field(only=["privacy_notice_accepted_at"], description="Visible to the user and administrators.")
    def privacy_notice_accepted_at(self, root: User, info: Info) -> datetime | None:
        return root.privacy_notice_accepted_at if _sees_private(info, root) else None

    @strawberry_django.field(only=["locked_until"], description="Visible to the user and administrators.")
    def is_locked(self, root: User, info: Info) -> bool:
        return root.is_locked if _sees_private(info, root) else False

    @strawberry_django.field(only=["must_change_password"], description="Visible to the user and administrators.")
    def must_change_password(self, root: User, info: Info) -> bool:
        return root.must_change_password if _sees_private(info, root) else False

    @strawberry_django.field(prefetch_related=["designations"], description="Current maker-checker designations (codes, see designationOptions).")
    def designations(self, root: User) -> list[str]:
        # Uses the prefetch cache when the resolver prefetched "designations".
        return sorted(d.code for d in root.designations.all() if d.ended_at is None)

    @strawberry_django.field(prefetch_related=["designations"], description="Designation labels, e.g. 'Group CEO'.")
    def designation_labels(self, root: User) -> list[str]:
        codes = sorted(d.code for d in root.designations.all() if d.ended_at is None)
        return [Designation(c).label for c in codes if c in Designation.values]

    @strawberry_django.field(description="Changes to this account awaiting approval (MC-R2). Administrators only.")
    def pending_approvals(self, root: User, info: Info) -> list[PendingApproval]:
        viewer = getattr(info.context.request, "user", None)
        if not viewer or not viewer.is_authenticated or viewer.role not in Role.ADMINS:
            return []
        return pending_approvals_for(root)


@strawberry_django.type(LoginEvent)
class LoginEventType:
    id: auto
    email_attempted: auto
    outcome: auto
    ip_address: auto
    user_agent: auto
    at: auto


@strawberry.type
class AuthPayload:
    access_token: str | None = None
    refresh_token: str | None = None
    mfa_required: bool = False
    mfa_enrolment_required: bool = False
    mfa_token: str | None = None
    # M01-R7: signed in with a one-time password; call completePasswordChange
    # with this token before a full session is issued.
    password_change_required: bool = False
    password_change_token: str | None = None
    user: UserType | None = None


@strawberry.type
class MfaEnrolment:
    otpauth_uri: str
    secret: str


@strawberry.type
class DesignationOption:
    value: str
    label: str


@strawberry.input
class CreateUserInput:
    email: str
    first_name: str
    last_name: str
    role: str
    director_type: str = "NA"
    title: str = ""
    phone: str = ""


@strawberry.input
class UpdateProfileInput:
    first_name: str | None = None
    last_name: str | None = None
    title: str | None = None
    phone: str | None = None
    timezone: str | None = None
