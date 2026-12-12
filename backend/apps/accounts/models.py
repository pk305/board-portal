import uuid

from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models
from django.utils import timezone

from apps.core.permissions import Role

from .crypto import EncryptedCharField
from .designations import Designation


class UserManager(BaseUserManager):
    use_in_migrations = True

    def _create(self, email, password, **extra):
        if not email:
            raise ValueError("Email is required")
        user = self.model(email=self.normalize_email(email), **extra)
        user.set_password(password)
        user.save(using=self._db)
        return user

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._create(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra.update(is_staff=True, is_superuser=True, role=Role.SUPER_ADMIN)
        return self._create(email, password, **extra)


class User(AbstractUser):
    """Portal user: directors, company secretariat, executives, auditors."""

    class UserRole(models.TextChoices):
        SUPER_ADMIN = Role.SUPER_ADMIN, "System administrator"
        COMPANY_SECRETARY = Role.COMPANY_SECRETARY, "Company secretary"
        CHAIR = Role.CHAIR, "Board chair"
        DIRECTOR = Role.DIRECTOR, "Director"
        EXECUTIVE = Role.EXECUTIVE, "Executive / management"
        AUDITOR = Role.AUDITOR, "Auditor"
        OBSERVER = Role.OBSERVER, "Observer"

    class DirectorType(models.TextChoices):
        INDEPENDENT_NON_EXECUTIVE = "INED", "Independent non-executive"
        NON_EXECUTIVE = "NED", "Non-executive"
        EXECUTIVE = "ED", "Executive"
        NOT_APPLICABLE = "NA", "Not a director"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    username = None
    email = models.EmailField(unique=True)
    role = models.CharField(max_length=32, choices=UserRole.choices, default=UserRole.DIRECTOR)
    director_type = models.CharField(max_length=8, choices=DirectorType.choices, default=DirectorType.NOT_APPLICABLE)
    title = models.CharField(max_length=120, blank=True, help_text="Job title or honorific, e.g. 'Group CEO'")
    phone = models.CharField(max_length=32, blank=True, help_text="E.164 format")
    nationality = models.CharField(max_length=2, blank=True, help_text="ISO 3166-1 alpha-2")
    timezone = models.CharField(max_length=64, default="Africa/Nairobi", help_text="IANA zone")
    avatar_key = models.CharField(max_length=512, blank=True)

    # MFA (A.8.5). Secret encrypted at field level (M01-R8); see crypto.py.
    mfa_enabled = models.BooleanField(default=False)
    mfa_secret = EncryptedCharField(max_length=255, blank=True)

    # Lockout & session revocation
    failed_login_count = models.PositiveSmallIntegerField(default=0)
    locked_until = models.DateTimeField(null=True, blank=True)
    token_version = models.PositiveIntegerField(default=1)
    password_changed_at = models.DateTimeField(null=True, blank=True)
    # Set when an administrator issues a one-time password (M01-R7); sign-in then
    # only allows a password change until it is cleared.
    must_change_password = models.BooleanField(default=False)
    last_activity_at = models.DateTimeField(null=True, blank=True)

    # Privacy (ISO/IEC 27701, Kenya Data Protection Act 2019)
    privacy_notice_accepted_at = models.DateTimeField(null=True, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name", "last_name"]

    objects = UserManager()

    class Meta:
        ordering = ["last_name", "first_name"]

    def __str__(self):
        return self.get_full_name() or self.email

    @property
    def is_locked(self) -> bool:
        return bool(self.locked_until and self.locked_until > timezone.now())

    def revoke_tokens(self):
        self.token_version += 1
        self.save(update_fields=["token_version"])


class LoginEvent(models.Model):
    """Authentication events (A.8.15 logging, A.8.16 monitoring)."""

    class Outcome(models.TextChoices):
        SUCCESS = "SUCCESS"
        BAD_PASSWORD = "BAD_PASSWORD"
        BAD_MFA = "BAD_MFA"
        LOCKED = "LOCKED"
        INACTIVE = "INACTIVE"

    user = models.ForeignKey(User, null=True, on_delete=models.SET_NULL, related_name="login_events")
    email_attempted = models.EmailField()
    outcome = models.CharField(max_length=16, choices=Outcome.choices)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)
    at = models.DateTimeField(auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-at"]


class AuthSession(models.Model):
    """One signed-in device: a refresh-token family (M01-R4/R5, document 04 "Session").

    Refresh tokens are single use. Each carries this session's id (`sid`) and a
    `jti`; only `current_jti` may be exchanged. Presenting an older jti (outside a
    short multi-tab grace window) is treated as token theft and revokes the
    session. `auth_time` fixes the absolute limit; `last_activity_at` drives the
    server-side idle timeout.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="auth_sessions")
    auth_time = models.DateTimeField()
    last_activity_at = models.DateTimeField()
    current_jti = models.CharField(max_length=64)
    previous_jti = models.CharField(max_length=64, blank=True)
    rotated_at = models.DateTimeField(null=True, blank=True)
    revoked_at = models.DateTimeField(null=True, blank=True)
    revoked_reason = models.CharField(max_length=32, blank=True)
    ip_address = models.GenericIPAddressField(null=True, blank=True)
    user_agent = models.CharField(max_length=512, blank=True)

    class Meta:
        ordering = ["-auth_time"]
        indexes = [models.Index(fields=["user", "revoked_at"])]

    def revoke(self, reason: str):
        if self.revoked_at is None:
            self.revoked_at = timezone.now()
            self.revoked_reason = reason
            self.save(update_fields=["revoked_at", "revoked_reason"])


class UserDesignation(models.Model):
    """A maker-checker designation held by a user (see designations.py). History is kept: ending sets ended_at."""



    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="designations")
    code = models.CharField(max_length=32, choices=Designation.choices)
    granted_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    granted_at = models.DateTimeField(default=timezone.now)
    ended_by = models.ForeignKey(User, null=True, blank=True, on_delete=models.SET_NULL, related_name="+")
    ended_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["code", "-granted_at"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "code"], condition=models.Q(ended_at__isnull=True), name="uniq_current_designation"
            )
        ]

    def __str__(self):
        return f"{self.user} - {self.get_code_display()}"
