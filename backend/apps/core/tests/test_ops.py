"""Operations: health and readiness endpoints, JSON logs with redaction,
request ids and the production start-up checks."""
import io
import json
import logging
from unittest import mock

from django.test import SimpleTestCase, TestCase

from apps.core import views
from apps.core.logging import JsonFormatter, RedactingFilter, RequestIdFilter, redact
from config.settings import security

JWT = ("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIxMjM0NTY3ODkwIiwidmVyIjoxfQ"
       ".SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c")
GOOD_KEY = "Zq8!rT2vW9xY4bN6mK1pL7sD3fG5hJ0cV-aQeRuIoPzXyTnMb_wE"
GOOD_JWT_KEY = "Pm4Vn6Ls8Jd3Fg5HkXq7Zt2Bw9Rc1Ya0Ue_iOoPpAaSsDdFfGgHhJj"


def ok():
    return None


def boom(message="connection to 10.0.0.5:6379 refused, password=hunter2"):
    def check():
        raise ConnectionError(message)
    return check


class HealthTests(TestCase):
    def test_liveness_calls_no_dependency(self):
        with mock.patch.dict(views.READY_CHECKS, {k: boom() for k in views.READY_CHECKS}):
            resp = self.client.get("/health/")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "ok"})
        self.assertIn("no-cache", resp["Cache-Control"])

    def test_ready_all_ok(self):
        with mock.patch.dict(views.READY_CHECKS, {"database": views.check_database, "redis": ok, "storage": ok}):
            resp = self.client.get("/ready/")  # real SELECT 1 against the test database
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.json(), {"status": "ok", "checks": {"database": "ok", "redis": "ok", "storage": "ok"}})

    def test_ready_failure_names_checks_only(self):
        with mock.patch.dict(views.READY_CHECKS, {"database": ok, "redis": boom(), "storage": boom()}), \
                self.assertLogs("apps.core.views", "WARNING"), self.assertLogs("django.request", "ERROR"):
            resp = self.client.get("/ready/")
        self.assertEqual(resp.status_code, 503)
        self.assertEqual(resp.json(), {"status": "unavailable", "failing": ["redis", "storage"]})
        body = resp.content.decode()
        for leak in ("10.0.0.5", "hunter2", "refused", "ConnectionError"):
            self.assertNotIn(leak, body)

    def test_ready_needs_no_auth_or_csrf_and_writes_no_audit(self):
        from apps.audit.models import AuditLog

        client = self.client_class(enforce_csrf_checks=True)
        before = AuditLog.objects.count()
        with mock.patch.dict(views.READY_CHECKS, {k: ok for k in views.READY_CHECKS}):
            self.assertEqual(client.get("/ready/").status_code, 200)
            with self.assertLogs("django.request", "WARNING"):
                self.assertEqual(client.post("/ready/").status_code, 405)
        self.assertEqual(AuditLog.objects.count(), before)

    def test_redis_check_uses_broker_url_with_timeouts(self):
        with mock.patch("redis.Redis.from_url") as from_url, \
                self.settings(CELERY_BROKER_URL="redis://broker.internal:6379/0"):
            from_url.return_value.ping.return_value = True
            views.check_redis()
        args, kwargs = from_url.call_args
        self.assertEqual(args[0], "redis://broker.internal:6379/0")
        self.assertEqual(kwargs["socket_timeout"], views.READY_TIMEOUT)
        from_url.return_value.close.assert_called_once()

    def test_storage_check_heads_configured_bucket(self):
        with mock.patch("boto3.client") as client, self.settings(STORAGE_BUCKET="papers-ke"):
            views.check_storage()
        client.return_value.head_bucket.assert_called_once_with(Bucket="papers-ke")
        self.assertEqual(client.call_args.kwargs["config"].connect_timeout, views.READY_TIMEOUT)

    def test_request_id_round_trip(self):
        resp = self.client.get("/health/", HTTP_X_REQUEST_ID="abc12345-trace")
        self.assertEqual(resp["X-Request-ID"], "abc12345-trace")
        resp = self.client.get("/health/", HTTP_X_REQUEST_ID="bad id\nwith newline")
        self.assertRegex(resp["X-Request-ID"], r"^[0-9a-f]{32}$")


class RedactionTests(SimpleTestCase):
    def test_bearer_and_authorization_header(self):
        self.assertNotIn("abc.def", redact("Authorization: Bearer abc.def"))
        self.assertNotIn("dXNlcjpwYXNz", redact("{'HTTP_AUTHORIZATION': 'Basic dXNlcjpwYXNz'}"))
        self.assertNotIn("s3cr3tTok", redact("sent bearer s3cr3tTok to upstream"))

    def test_jwt_shaped_strings(self):
        out = redact(f"refresh failed for {JWT} at login")
        self.assertNotIn("SflKxwRJ", out)
        self.assertIn("refresh failed for", out)

    def test_sensitive_keys(self):
        for text, secret in (('{"password": "hunter2", "email": "a@b.ke"}', "hunter2"),
                             ("refresh_token=xyz789&next=/", "xyz789"),
                             ("mfa_code=123456", "123456"),
                             ("client_secret: 'sh-h'", "sh-h"),
                             ("STORAGE_SECRET_KEY=abcd1234", "abcd1234")):
            out = redact(text)
            self.assertNotIn(secret, out, text)
            self.assertIn("[REDACTED]", out)
        self.assertIn("a@b.ke", redact('{"password": "hunter2", "email": "a@b.ke"}'))
        # A company secretary is not a secret.
        self.assertEqual(redact("role=COMPANY_SECRETARY"), "role=COMPANY_SECRETARY")

    def test_presigned_url_signature(self):
        url = ("https://objects.example.co.ke/board-portal/papers/x.pdf?X-Amz-Algorithm=AWS4-HMAC-SHA256"
               "&X-Amz-Credential=AKIAEXAMPLE%2F20261212%2Fke%2Fs3%2Faws4_request&X-Amz-Date=20261212T000000Z"
               "&X-Amz-Expires=120&X-Amz-SignedHeaders=host&X-Amz-Signature=0123456789abcdef0123")
        out = redact(url)
        self.assertNotIn("0123456789abcdef0123", out)
        self.assertNotIn("AKIAEXAMPLE", out)
        self.assertIn("X-Amz-Expires=120", out)


class JsonLogTests(SimpleTestCase):
    def emit(self, *args, **kwargs):
        stream = io.StringIO()
        handler = logging.StreamHandler(stream)
        handler.setFormatter(JsonFormatter())
        handler.addFilter(RequestIdFilter())
        handler.addFilter(RedactingFilter())
        log = logging.getLogger("test.ops.json")
        log.addHandler(handler)
        log.propagate = False
        try:
            log.warning(*args, **kwargs)
        finally:
            log.removeHandler(handler)
            log.propagate = True
        lines = stream.getvalue().splitlines()
        self.assertEqual(len(lines), 1)
        return json.loads(lines[0])

    def test_line_is_valid_json_with_fields(self):
        entry = self.emit('user "%s" said %s', "Ann", 'a "quoted"\nline')
        self.assertEqual(entry["message"], 'user "Ann" said a "quoted"\nline')
        self.assertEqual(entry["level"], "WARNING")
        self.assertEqual(entry["logger"], "test.ops.json")
        self.assertRegex(entry["timestamp"], r"^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\d\.\d{3}\+00:00$")

    def test_message_args_extras_and_traceback_redacted(self):
        try:
            raise ValueError(f"bad token {JWT}")
        except ValueError:
            entry = self.emit("login with password=%s", "hunter2", exc_info=True,
                              extra={"access_token": "tok-123", "url": "/x?X-Amz-Signature=deadbeef42"})
        dumped = json.dumps(entry)
        for leak in ("hunter2", "SflKxwRJ", "tok-123", "deadbeef42"):
            self.assertNotIn(leak, dumped)
        self.assertIn("ValueError", entry["exc"])
        self.assertEqual(entry["access_token"], "[REDACTED]")

    def test_request_id_included_during_request(self):
        from apps.core.logging import _request_id

        token = _request_id.set("req-12345678")
        try:
            entry = self.emit("inside a request")
        finally:
            _request_id.reset(token)
        self.assertEqual(entry["request_id"], "req-12345678")


class ProductionStartupChecksTests(SimpleTestCase):
    def test_secret_keys(self):
        self.assertEqual(security.secret_problems(GOOD_KEY, GOOD_JWT_KEY), [])
        for weak in ("", "insecure-dev-key-change-me", "change-me-to-a-64-char-random-string",
                     "django-insecure-" + "x" * 50, "a" * 60):
            self.assertTrue(security.secret_problems(weak, GOOD_JWT_KEY), weak)
            self.assertTrue(security.secret_problems(GOOD_KEY, weak), weak)
        self.assertTrue(security.secret_problems(GOOD_KEY, GOOD_KEY))  # JWT key must differ
        # Problems never contain the value.
        self.assertNotIn("insecure-dev", " ".join(security.secret_problems("insecure-dev-key-change-me", "")))

    def test_storage(self):
        good = ("https://objects.dc1.example.co.ke", "board-portal", "AKPORTAL01", "s3cr3t-issued-key")
        self.assertEqual(security.storage_problems(*good), [])
        self.assertEqual(len(security.storage_problems("", "", "", "")), 4)
        self.assertTrue(security.storage_problems(good[0], good[1], "minioadmin", good[3]))
        self.assertTrue(security.storage_problems(good[0], good[1], good[2], "minioadmin"))
        self.assertTrue(security.storage_problems("https://s3.af-south-1.amazonaws.com", *good[1:]))
        self.assertEqual(security.storage_problems("https://s3.af-south-1.amazonaws.com", *good[1:],
                                                   allow_outside_kenya=True), [])

    def test_email(self):
        smtp = "django.core.mail.backends.smtp.EmailBackend"
        sender = "Board Portal <no-reply@acentria.co.ke>"
        self.assertEqual(security.email_problems(smtp, "relay.acentria.co.ke", True, False, sender), [])
        self.assertTrue(security.email_problems(smtp, "", True, False, sender))  # no host
        self.assertTrue(security.email_problems(smtp, "relay", False, False, sender))  # no TLS
        self.assertTrue(security.email_problems(smtp, "relay", True, True, sender))  # both
        self.assertTrue(security.email_problems(smtp, "relay", True, False, "Board Portal <no-reply@example.com>"))
        console = "django.core.mail.backends.console.EmailBackend"
        self.assertTrue(security.email_problems(console, "", True, False, sender))
        self.assertEqual(security.email_problems(console, "", True, False, sender, allow_non_smtp=True), [])
