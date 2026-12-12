"""Structured, redacted application logs (document 04, "Logging and monitoring").

Application logs go to the central log platform as one JSON object per line
and must carry no passwords, tokens or paper content. Three pieces, wired up in
settings.LOGGING and MIDDLEWARE:

- RequestIdMiddleware gives every request an id (the caller's X-Request-ID if
  it is sane, else a new one), returns it in the response header and makes it
  available to log records, so one request's lines can be followed.
- RedactingFilter masks secrets in the message, the traceback and any extra
  fields before the record is formatted.
- JsonFormatter writes the record with json.dumps.
"""
import contextvars
import json
import logging
import re
import uuid
from datetime import UTC, datetime

_request_id: contextvars.ContextVar[str | None] = contextvars.ContextVar("request_id", default=None)
_REQUEST_ID_RE = re.compile(r"^[A-Za-z0-9._-]{8,64}$")


def current_request_id() -> str | None:
    return _request_id.get()


class RequestIdMiddleware:
    header = "X-Request-ID"

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        incoming = request.META.get("HTTP_X_REQUEST_ID", "")
        request_id = incoming if _REQUEST_ID_RE.match(incoming) else uuid.uuid4().hex
        request.request_id = request_id
        token = _request_id.set(request_id)
        try:
            response = self.get_response(request)
        finally:
            _request_id.reset(token)
        response[self.header] = request_id
        return response


class RequestIdFilter(logging.Filter):
    def filter(self, record):
        if not getattr(record, "request_id", None):
            record.request_id = _request_id.get()
        return True


# --- Redaction --------------------------------------------------------------

MASK = "[REDACTED]"
_SENSITIVE_KEY = r"[\w-]*(?:password|passwd|token|secret(?!ar)|mfa|api[_-]?key|private[_-]?key)[\w-]*"
_SENSITIVE_KEY_RE = re.compile(rf"^{_SENSITIVE_KEY}$", re.IGNORECASE)

_PATTERNS: list[tuple[re.Pattern, str]] = [
    # Authorization / Proxy-Authorization header values, any scheme.
    (re.compile(r"""((?:proxy-)?authorization["']?\s*[:=]\s*["']?)(?:(?:bearer|basic|token|jwt)\s+)?[^\s"',;}]+""",
                re.IGNORECASE), rf"\1{MASK}"),
    # Bearer/Basic credentials wherever they appear.
    (re.compile(r"\b(bearer|basic)\s+[A-Za-z0-9\-._~+/]+=*", re.IGNORECASE), rf"\1 {MASK}"),
    # JWT-shaped strings (header.payload.signature, base64url, header starts eyJ).
    (re.compile(r"\beyJ[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]{5,}\.[A-Za-z0-9_-]*"), MASK),
    # Pre-signed URL signatures and credentials (S3 v4/v2, GCS, Azure SAS).
    (re.compile(r"((?:[?&]|\b)(?:X-Amz-Signature|X-Amz-Credential|X-Amz-Security-Token|X-Goog-Signature|"
                r"X-Goog-Credential|AWSAccessKeyId|Signature|sig)=)[^&\s\"'#]+", re.IGNORECASE), rf"\1{MASK}"),
    # key=value / "key": "value" pairs whose key names a secret.
    (re.compile(rf"""(["']?\b{_SENSITIVE_KEY}["']?\s*[:=]\s*)("[^"]*"|'[^']*'|[^\s,;&}}\]]+)""", re.IGNORECASE),
     rf"\1{MASK}"),
]


def redact(text: str) -> str:
    """Mask credentials in free text. Safe to call on any string."""
    if not text:
        return text
    for pattern, replacement in _PATTERNS:
        text = pattern.sub(replacement, text)
    return text


def _redact_value(key: str, value):
    if _SENSITIVE_KEY_RE.match(key):
        return MASK
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, dict):
        return {k: _redact_value(str(k), v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_redact_value(key, v) for v in value]
    return value


# Attributes every LogRecord has; anything else came from `extra=`.
_STANDARD_ATTRS = set(vars(logging.LogRecord("", 0, "", 0, "", (), None))) | {"message", "asctime", "request_id"}


class RedactingFilter(logging.Filter):
    """Rewrites the record in place so every later handler sees masked text."""

    def filter(self, record):
        try:
            message = record.getMessage()
        except Exception:  # a broken format string must not lose the line
            message = f"{record.msg!r} {record.args!r}"
        record.msg, record.args = redact(message), ()
        if record.exc_info and not record.exc_text:
            record.exc_text = logging.Formatter().formatException(record.exc_info)
        if record.exc_text:
            record.exc_text = redact(record.exc_text)
        if record.stack_info:
            record.stack_info = redact(record.stack_info)
        for key in set(vars(record)) - _STANDARD_ATTRS:
            setattr(record, key, _redact_value(key, getattr(record, key)))
        return True


_JSON_NATIVE = (str, int, float, bool, type(None), dict, list)


class JsonFormatter(logging.Formatter):
    """One JSON object per line: timestamp, level, logger, message, request_id, extras, exc."""

    def format(self, record):
        entry = {
            "timestamp": datetime.fromtimestamp(record.created, UTC).isoformat(timespec="milliseconds"),
            "level": record.levelname,
            "logger": record.name,
            "message": record.getMessage(),
        }
        request_id = getattr(record, "request_id", None)
        if request_id:
            entry["request_id"] = request_id
        for key in sorted(set(vars(record)) - _STANDARD_ATTRS):
            value = getattr(record, key)
            if not isinstance(value, _JSON_NATIVE):
                # e.g. Django's `request` extra: its repr carries the URL and query string.
                value = redact(str(value))
            entry.setdefault(key, value)
        if record.exc_info and not record.exc_text:
            record.exc_text = self.formatException(record.exc_info)
        if record.exc_text:
            entry["exc"] = record.exc_text
        if record.stack_info:
            entry["stack"] = record.stack_info
        return json.dumps(entry, default=lambda o: redact(str(o)), ensure_ascii=False)
