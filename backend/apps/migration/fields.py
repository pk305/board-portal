"""Parsing one CSV row: every problem in the row is collected, then reported together."""
import re
from datetime import date, datetime, time
from decimal import Decimal, InvalidOperation

from django.core.exceptions import ValidationError
from django.core.validators import URLValidator, validate_email
from django.utils import timezone

DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
DATETIME_RE = re.compile(r"^(\d{4}-\d{2}-\d{2})[ T](\d{2}):(\d{2})$")
PHONE_RE = re.compile(r"^\+[1-9]\d{6,14}$")
TRUE = {"Y", "YES", "TRUE", "1"}
FALSE = {"N", "NO", "FALSE", "0"}


class RowError(Exception):
    """The row cannot be imported; the message says why."""


class Column:
    def __init__(self, name: str, required: bool = False, help: str = "", example: str = ""):
        self.name, self.required, self.help, self.example = name, required, help, example


class Row:
    """Values of one data row, keyed by column name. Getters record errors and return None."""

    def __init__(self, values: dict[str, str], line: int):
        self.values = values
        self.line = line
        self.errors: list[str] = []

    def error(self, msg: str):
        self.errors.append(msg)

    def check(self):
        if self.errors:
            raise RowError("; ".join(dict.fromkeys(self.errors)))

    def raw(self, col: str) -> str:
        return (self.values.get(col) or "").strip()

    def text(self, col: str, required: bool = False, max_len: int | None = None, default: str = "") -> str:
        v = self.raw(col)
        if not v:
            if required:
                self.error(f"{col} is required")
            return default
        if max_len and len(v) > max_len:
            self.error(f"{col} is longer than {max_len} characters")
            return v[:max_len]
        return v

    def choice(self, col: str, allowed, required: bool = False, default: str | None = None) -> str | None:
        """`allowed` is a Django TextChoices class or an iterable of codes. Input is case-insensitive."""
        codes = list(allowed.values) if hasattr(allowed, "values") else list(allowed)
        v = self.raw(col).upper().replace(" ", "_")
        if not v:
            if required:
                self.error(f"{col} is required")
            return default
        if v not in codes:
            self.error(f"{col} '{self.raw(col)}' is not an allowed code ({', '.join(codes)})")
            return None
        return v

    def date(self, col: str, required: bool = False) -> date | None:
        v = self.raw(col)
        if not v:
            if required:
                self.error(f"{col} is required")
            return None
        if not DATE_RE.match(v):
            self.error(f"{col} '{v}' is not a date in YYYY-MM-DD format")
            return None
        try:
            return date.fromisoformat(v)
        except ValueError:
            self.error(f"{col} '{v}' is not a real date")
            return None

    def datetime(self, col: str, required: bool = False) -> datetime | None:
        """'YYYY-MM-DD HH:MM' in the portal's time zone (Africa/Nairobi)."""
        v = self.raw(col)
        if not v:
            if required:
                self.error(f"{col} is required")
            return None
        m = DATETIME_RE.match(v)
        if not m:
            self.error(f"{col} '{v}' is not a date and time in YYYY-MM-DD HH:MM format")
            return None
        try:
            naive = datetime.combine(date.fromisoformat(m[1]), time(int(m[2]), int(m[3])))
        except ValueError:
            self.error(f"{col} '{v}' is not a real date and time")
            return None
        return timezone.make_aware(naive)

    def decimal(self, col: str, required: bool = False, min_value: Decimal | None = None,
                max_value: Decimal | None = None, places: int = 2) -> Decimal | None:
        v = self.raw(col).replace(",", "")
        if not v:
            if required:
                self.error(f"{col} is required")
            return None
        try:
            d = Decimal(v)
        except InvalidOperation:
            self.error(f"{col} '{self.raw(col)}' is not a number")
            return None
        if not d.is_finite() or (min_value is not None and d < min_value) or (max_value is not None and d > max_value):
            self.error(f"{col} '{v}' is out of range")
            return None
        if d != d.quantize(Decimal(1).scaleb(-places)):
            self.error(f"{col} '{v}' has more than {places} decimal places")
            return None
        return d

    def integer(self, col: str, required: bool = False, default: int | None = None,
                min_value: int | None = None, max_value: int | None = None) -> int | None:
        v = self.raw(col)
        if not v:
            if required:
                self.error(f"{col} is required")
            return default
        if not re.fullmatch(r"-?\d+", v):
            self.error(f"{col} '{v}' is not a whole number")
            return default
        n = int(v)
        if (min_value is not None and n < min_value) or (max_value is not None and n > max_value):
            self.error(f"{col} '{v}' is out of range")
            return default
        return n

    def boolean(self, col: str, default: bool) -> bool:
        v = self.raw(col).upper()
        if not v:
            return default
        if v in TRUE:
            return True
        if v in FALSE:
            return False
        self.error(f"{col} '{self.raw(col)}' must be Y or N")
        return default

    def email(self, col: str, required: bool = False) -> str:
        v = self.raw(col).lower()
        if not v:
            if required:
                self.error(f"{col} is required")
            return ""
        try:
            validate_email(v)
        except ValidationError:
            self.error(f"{col} '{v}' is not a valid email address")
            return ""
        return v

    def phone(self, col: str) -> str:
        v = self.raw(col).replace(" ", "").replace("-", "")
        if v and not PHONE_RE.match(v):
            self.error(f"{col} '{self.raw(col)}' must be in international format, e.g. +254700000000")
            return ""
        return v

    def url(self, col: str, max_len: int = 200) -> str:
        v = self.raw(col)
        if not v:
            return ""
        try:
            URLValidator(schemes=["https", "http"])(v)
        except ValidationError:
            self.error(f"{col} '{v}' is not a valid web address")
            return ""
        if len(v) > max_len:
            self.error(f"{col} is longer than {max_len} characters")
            return ""
        return v
