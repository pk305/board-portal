"""Validate, then load, a folder of migration templates (document 06: DL9, DL16; risk R4).

Two phases:

1. Validation reads every file and checks every row - codes, dates, references to
   other rows or to records already in the portal, duplicate keys, paper files and
   their SHA-256 - without writing anything.
2. Import (skipped for a dry run, and when any row was rejected unless rejections
   are explicitly accepted) creates the records in one database transaction, in
   dependency order, uploads paper files to object storage, and writes one audit
   record per register through the hash-chained audit log.

Rows whose natural key already exists are left alone (ALREADY_PRESENT), so the
same folder can be loaded again without creating duplicates.
"""
import csv
import hashlib
import io
import logging
import re
import uuid
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from datetime import date, timedelta
from pathlib import Path

from django.conf import settings
from django.db import transaction
from django.db.models import Max, Q
from django.utils import timezone

from apps.accounts.models import User
from apps.audit.services import log_event
from apps.core.models import ListOption
from apps.documents import storage
from apps.documents.models import Folder
from apps.entities.models import Entity
from apps.meetings.models import AgendaItem

from .fields import Row, RowError
from .registers import (BY_NAME, CREATED, PRESENT, REGISTERS, REJECTED, VERSION_ADDED, Register, board_key_of,
                        derive_signed_minutes)

logger = logging.getLogger(__name__)

MIGRATION_ACTOR_EMAIL = "data-migration@system.invalid"
AUDIT_ACTION = "DATA_MIGRATION_REGISTER_LOADED"
TOOL_VERSION = "1"


class ImportFailed(Exception):
    """The import was rolled back; nothing was saved."""


def default_since(today: date | None = None) -> date:
    """1 January of the year that began at most twelve months ago: the current financial year
    (calendar-year entities) plus, early in a year, the year just closed."""
    today = today or timezone.localdate()
    return (today - timedelta(days=365)).replace(month=1, day=1)


def check_storage():
    """Fail fast, before the transaction, when object storage is unreachable."""
    storage._client().head_bucket(Bucket=settings.STORAGE_BUCKET)


@dataclass
class RowResult:
    line: int
    key: tuple | None = None
    display: str = ""
    outcome: str = ""
    reason: str = ""
    data: dict | None = None


@dataclass
class RegisterResult:
    register: Register
    path: Path
    supplied: bool = False
    file_sha256: str = ""
    file_error: str = ""
    rows: list[RowResult] = field(default_factory=list)  # in processing (dependency) order

    @property
    def rows_in_source(self) -> int:
        return len(self.rows)

    def count(self, outcome: str) -> int:
        return sum(1 for r in self.rows if r.outcome == outcome)

    @property
    def accepted(self) -> list[RowResult]:
        return [r for r in self.rows if r.outcome != REJECTED]

    @property
    def has_errors(self) -> bool:
        return bool(self.file_error) or self.count(REJECTED) > 0

    def content_sha256(self) -> str:
        """Papers: one digest over the sorted SHA-256 of every accepted file."""
        if self.register.name != "papers":
            return ""
        shas = sorted(r.data["sha256"] for r in self.accepted)
        return hashlib.sha256("\n".join(shas).encode()).hexdigest() if shas else ""


class Importer:
    def __init__(self, folder, *, dry_run: bool = False, since: date | None = None, operator: str = "",
                 allow_rejections: bool = False):
        self.folder = Path(folder).resolve()
        self.dry_run = dry_run
        self.since = since or default_since()
        self.operator = operator
        self.allow_rejections = allow_rejections
        self.now = timezone.now()
        self.run_id = uuid.uuid4().hex[:12]
        self.started_at = timezone.now()
        self.finished_at = None
        self.applied = False
        self.results: list[RegisterResult] = []
        self.warnings: list[str] = []
        self.accepted: dict[str, set] = defaultdict(set)
        self.cache: dict[tuple, object] = {}
        self.entity_alias: dict[str, tuple | None] = {}
        self.meeting_boards: dict[tuple, tuple] = {}
        self.paper_files: dict[str, tuple] = {}
        self.uploaded: list[str] = []
        self.derived: Counter = Counter()
        self.actor = None
        self._lists: dict[str, list[str]] = {}

    # ------------------------------------------------------------------ public

    def run(self):
        if not self.folder.is_dir():
            raise ImportFailed(f"{self.folder} is not a folder")
        self.validate()
        if not self.dry_run and (not self.has_errors or self.allow_rejections) and self.rows_to_load:
            self.apply()
        self.finished_at = timezone.now()
        return self

    @property
    def has_errors(self) -> bool:
        return any(r.has_errors for r in self.results)

    @property
    def rows_to_load(self) -> int:
        return sum(len(r.accepted) for r in self.results)

    @property
    def mode(self) -> str:
        if self.dry_run:
            return "DRY_RUN"
        return "IMPORTED" if self.applied else "NOT_IMPORTED"

    # ------------------------------------------------------------------ validation

    def validate(self):
        known = {reg.file for reg in REGISTERS}
        for p in sorted(self.folder.glob("*.csv")):
            if p.name not in known and not p.name.startswith("reconciliation"):
                self.warnings.append(f"{p.name} is not a template file name and was ignored")
        for reg in REGISTERS:
            res = RegisterResult(reg, self.folder / reg.file)
            self.results.append(res)
            if res.path.is_file():
                res.supplied = True
                self._validate_file(res)

    def _read(self, res: RegisterResult) -> list[Row] | None:
        raw = res.path.read_bytes()
        res.file_sha256 = hashlib.sha256(raw).hexdigest()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            res.file_error = "the file is not UTF-8; in Excel use Save As > 'CSV UTF-8 (Comma delimited)'"
            return None
        records = list(csv.reader(io.StringIO(text, newline="")))
        if not records or not any(c.strip() for c in records[0]):
            res.file_error = "the file has no header row"
            return None
        header = [c.strip().lower() for c in records[0]]
        if len(header) == 1 and ";" in header[0]:
            res.file_error = "columns are separated by ';' - save the file as comma separated CSV"
        expected = res.register.column_names
        missing = [c.name for c in res.register.columns if c.required and c.name not in header]
        unknown = [c for c in header if c and c not in expected]
        dupes = [c for c, n in Counter(header).items() if c and n > 1]
        problems = []
        if missing:
            problems.append(f"missing column(s): {', '.join(missing)}")
        if unknown:
            problems.append(f"unknown column(s): {', '.join(unknown)} (check the spelling against the template)")
        if dupes:
            problems.append(f"repeated column(s): {', '.join(dupes)}")
        if problems and not res.file_error:
            res.file_error = "; ".join(problems)
        rows = []
        for line, rec in enumerate(records[1:], start=2):
            if not any(c.strip() for c in rec):
                continue  # blank line, e.g. at the end of an Excel export
            r = Row({h: (rec[i] if i < len(rec) else "") for i, h in enumerate(header) if h}, line)
            if len(rec) > len(header) and any(c.strip() for c in rec[len(header):]):
                r.error("the row has more values than there are columns (check for unquoted commas)")
            rows.append(r)
        return rows

    def _validate_file(self, res: RegisterResult):
        reg = res.register
        rows = self._read(res)
        if rows is None:
            return
        seen: dict[tuple, int] = {}
        for r in reg.order(rows):
            out = RowResult(line=r.line)
            res.rows.append(out)
            if res.file_error:
                out.outcome, out.reason = REJECTED, f"file not loaded: {res.file_error}"
                continue
            try:
                r.check()
                key, display, data = reg.clean(r, self)
                out.key, out.display, out.data = key, display, data
                if key in seen:
                    raise RowError(f"duplicate of row {seen[key]} (same {self._key_words(reg)})")
                seen[key] = r.line
                out.outcome = reg.plan(self.lookup(reg.name, key), data, self)
            except RowError as exc:
                out.outcome, out.reason = REJECTED, str(exc)
                out.display = out.display or self._raw_display(r, reg)
                continue
            self._accept(reg, out)

    def _accept(self, reg: Register, out: RowResult):
        self.accepted[reg.name].add(out.key)
        if reg.name == "meetings":
            self.meeting_boards[out.key] = out.data["board_key"]
        elif reg.name == "papers":
            self.paper_files.setdefault(out.data["rel"].lower(), out.key)

    @staticmethod
    def _key_words(reg: Register) -> str:
        return {
            "users": "email", "entities": "name", "boards": "entity and name",
            "board_memberships": "board, email and start_date", "meetings": "reference",
            "papers": "meeting or board, agenda item and title", "resolutions": "reference",
            "regulatory_obligations": "entity, regulator, title and due_date",
            "conflict_declarations": "person, kind, nature, counterparty, year, board, item and description",
            "gifts": "person, date, counterparty and description", "policies": "entity and code (or title)",
        }.get(reg.name, "key")

    @staticmethod
    def _raw_display(r: Row, reg: Register) -> str:
        parts = [r.raw(c.name) for c in reg.columns if c.required][:3]
        return " / ".join(p for p in parts if p)

    # ------------------------------------------------------------------ helpers used by registers

    def list_codes(self, list_name: str) -> list[str]:
        if list_name not in self._lists:
            self._lists[list_name] = list(ListOption.objects.filter(list_name=list_name, is_active=True)
                                          .order_by("sort_order").values_list("code", flat=True))
        return self._lists[list_name]

    def lookup(self, name: str, key):
        """The portal record with this natural key (cached), or None."""
        if key is None:
            return None
        ck = (name, key)
        if ck not in self.cache:
            obj = BY_NAME[name].find(key, self)
            if obj is None:
                return None
            self.cache[ck] = obj
        return self.cache[ck]

    def exists(self, name: str, key) -> bool:
        return key in self.accepted[name] or self.lookup(name, key) is not None

    def get(self, name: str, key):
        obj = self.lookup(name, key)
        if obj is None:
            raise ImportFailed(f"internal error: {name} {key} was validated but cannot be found")
        return obj

    def add_entity_alias(self, name: str, short_name: str):
        key = (name.lower(),)
        for alias in filter(None, (name.lower(), (short_name or "").lower())):
            if self.entity_alias.get(alias, key) != key:
                self.entity_alias[alias] = None  # two entities share this name: must use the full name
            else:
                self.entity_alias[alias] = key

    def entity_ref(self, r: Row, col: str, required: bool = False):
        t = r.raw(col)
        if not t:
            if required:
                r.error(f"{col} is required")
            return None
        tl = t.lower()
        if tl in self.entity_alias:
            if self.entity_alias[tl] is None:
                r.error(f"{col} '{t}' matches more than one entity; use the full registered name")
            return self.entity_alias[tl]
        found = list(Entity.objects.filter(Q(name__iexact=t) | Q(short_name__iexact=t))[:2])
        if len(found) == 1:
            key = (found[0].name.lower(),)
            self.cache[("entities", key)] = found[0]
            return key
        if found:
            r.error(f"{col} '{t}' matches more than one entity; use the full registered name")
        else:
            r.error(f"{col} '{t}' is not in entities.csv or in the portal (or its row was rejected)")
        return None

    def board_ref(self, r: Row, entity_col: str, board_col: str, required: bool = False):
        b = r.raw(board_col)
        ek = self.entity_ref(r, entity_col, required=required or bool(b))
        if not b:
            if required:
                r.error(f"{board_col} is required")
            return None
        if ek is None:
            return None
        key = (ek[0], b.lower())
        if not self.exists("boards", key):
            r.error(f"{board_col} '{b}' is not a board of '{r.raw(entity_col)}' in boards.csv or in the portal "
                    "(or its row was rejected)")
            return None
        return key

    def user_ref(self, r: Row, col: str, required: bool = False):
        email = r.email(col, required=required)
        if not email:
            return None
        key = (email,)
        if not self.exists("users", key):
            r.error(f"{col} '{email}' is not in users.csv or in the portal (or its row was rejected)")
            return None
        return key

    def meeting_ref(self, r: Row, col: str):
        ref = r.raw(col)
        key = (ref.upper(),)
        if key in self.accepted["meetings"]:
            return key
        m = self.lookup("meetings", key)
        if m is None:
            r.error(f"{col} '{ref}' is not in meetings.csv or in the portal (or its row was rejected)")
            return None
        self.meeting_boards[key] = board_key_of(m.board)
        return key

    def paper_ref(self, r: Row, col: str):
        rel = r.raw(col).replace("\\", "/")
        if not rel:
            return None
        key = self.paper_files.get(rel.lower())
        if key is None or key not in self.accepted["papers"]:
            r.error(f"{col} '{rel}' is not a file listed in papers.csv (or its row was rejected)")
            return None
        return key

    def resolve_file(self, r: Row, rel: str) -> Path | None:
        if rel.startswith("/") or re.match(r"^[A-Za-z]:", rel):
            r.error("file must be a path inside the import folder, e.g. files/BRD-2026-01/paper.pdf")
            return None
        p = (self.folder / rel).resolve()
        try:
            p.relative_to(self.folder)
        except ValueError:
            r.error("file must be inside the import folder")
            return None
        if not p.is_file():
            r.error(f"file '{rel}' was not found in the import folder")
            return None
        return p

    # ------------------------------------------------------------------ import

    def apply(self):
        if any(row.outcome in (CREATED, VERSION_ADDED) for res in self.results if res.register.name == "papers"
               for row in res.rows):
            try:
                check_storage()
            except Exception as exc:  # noqa: BLE001
                raise ImportFailed(f"object storage is not reachable ({exc.__class__.__name__}); nothing was imported") from None
        try:
            with transaction.atomic():
                self.actor = self._migration_actor()
                for res in self.results:
                    if res.supplied:
                        self._apply_register(res)
                self.applied = True
        except Exception as exc:
            self.applied = False
            self._remove_uploads()
            if isinstance(exc, ImportFailed):
                raise
            raise ImportFailed(f"the import was rolled back, nothing was saved: {exc}") from exc

    def _apply_register(self, res: RegisterResult):
        reg = res.register
        for row in res.rows:
            if row.outcome == REJECTED:
                continue
            try:
                if row.outcome == CREATED:
                    self.cache[(reg.name, row.key)] = reg.create(row.data, self)
                elif row.outcome == VERSION_ADDED:
                    reg.add_version(self.get(reg.name, row.key), row.data, self)
            except RowError as exc:
                raise ImportFailed(f"{reg.file} row {row.line}: {exc}; nothing was saved") from exc
        log_event(AUDIT_ACTION, actor=self.actor, metadata={
            "run_id": self.run_id, "register": reg.name, "file": reg.file, "file_sha256": res.file_sha256,
            "rows_in_source": res.rows_in_source, "created": res.count(CREATED),
            "versions_added": res.count(VERSION_ADDED), "already_present": res.count(PRESENT),
            "rejected": res.count(REJECTED), "control_total": reg.control_total(res.accepted),
            "content_sha256": res.content_sha256(), "since": self.since.isoformat(), "operator": self.operator,
        })

    def _migration_actor(self):
        actor, created = User.objects.get_or_create(email=MIGRATION_ACTOR_EMAIL, defaults=dict(
            first_name="Data", last_name="Migration", role=User.UserRole.OBSERVER, is_active=False,
            title="System account for the go-live data migration"))
        if created:
            actor.set_unusable_password()
            actor.save(update_fields=["password"])
        return actor

    def upload(self, file_name: str, blob: bytes, mime: str) -> str:
        key = storage.new_key("documents", file_name)
        storage.put_bytes(key, blob, mime)
        self.uploaded.append(key)
        return key

    def _remove_uploads(self):
        for key in self.uploaded:
            try:
                storage._client().delete_object(Bucket=settings.STORAGE_BUCKET, Key=key)
            except Exception:  # noqa: BLE001 - an orphaned object is harmless; it has a random key
                logger.warning("could not remove uploaded object %s after rollback", key)
        self.uploaded = []

    def agenda_item(self, meeting, title: str, number: str = ""):
        item = AgendaItem.objects.filter(meeting=meeting, title__iexact=title).order_by("order").first()
        if item is None:
            order = (AgendaItem.objects.filter(meeting=meeting).aggregate(n=Max("order"))["n"] or 0) + 1
            item = AgendaItem.objects.create(meeting=meeting, title=title, number=number, order=order,
                                             created_by=self.actor)
            self.derived["agenda_items"] += 1
        return item

    def library_folder(self, board, name: str):
        f = Folder.objects.filter(board=board, parent__isnull=True, name__iexact=name).first()
        if f is None:
            f = Folder.objects.create(board=board, name=name, created_by=self.actor)
            self.derived["folders"] += 1
        return f

    def signed_minutes(self, meeting, doc, version):
        if derive_signed_minutes(meeting, doc, version, self.actor):
            self.derived["minutes"] += 1
