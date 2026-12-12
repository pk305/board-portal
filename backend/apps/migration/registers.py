"""One class per migration template (CSV file).

Each register knows its columns, how to clean a row into values plus a natural key,
how to find an existing record by that key (so a re-run never duplicates), and how
to create the record. Registers are processed in REGISTERS order, which is the
dependency order: a row may only refer to rows of earlier registers (or to records
already in the portal).
"""
import hashlib
from collections import Counter
from datetime import datetime, time
from decimal import Decimal

from django.conf import settings
from django.db.models import Max
from django.utils import timezone

from apps.accounts.models import User
from apps.compliance.models import ConflictDeclaration, GiftRegisterEntry, Policy, RegulatoryObligation
from apps.core.models import Classification, ListOption
from apps.documents.integrity import mime_matches
from apps.documents.models import Document, DocumentVersion, Folder
from apps.entities.models import Board, BoardMembership, Entity
from apps.meetings.models import AgendaItem, Meeting, Minutes, MinutesVersion
from apps.resolutions.models import Resolution

from .fields import Column, Row, RowError

CREATED = "CREATED"
VERSION_ADDED = "VERSION_ADDED"
PRESENT = "ALREADY_PRESENT"
REJECTED = "REJECTED"

MIGRATION_CHANGE_NOTE = "Migrated from legacy records"

EXTENSION_MIME = {
    ".pdf": "application/pdf",
    ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    ".pptx": "application/vnd.openxmlformats-officedocument.presentationml.presentation",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
}

# Meeting statuses a migrated meeting may have. PACK_PUBLISHED and IN_PROGRESS are
# reached only through the portal's own workflow (W3, W4), never by loading data.
MEETING_STATUSES = ["DRAFT", "SCHEDULED", "CONCLUDED", "MINUTES_APPROVED", "CANCELLED"]
# Roles that may be loaded. System administrators are created by hand (A.8.2 privileged access).
IMPORT_ROLES = [r for r in User.UserRole.values if r != "SUPER_ADMIN"]


def ml(model, field: str) -> int:
    return model._meta.get_field(field).max_length


def noon(d):
    return timezone.make_aware(datetime.combine(d, time(12, 0)))


def counter_text(values) -> str:
    c = Counter(values)
    return "; ".join(f"{k}={c[k]}" for k in sorted(c))


def board_key_of(board: Board) -> tuple:
    return (board.entity.name.lower(), board.name.lower())


class Register:
    name = ""
    file = ""
    title = ""
    purpose = ""
    columns: list[Column] = []

    @property
    def column_names(self) -> list[str]:
        return [c.name for c in self.columns]

    def order(self, rows: list[Row]) -> list[Row]:
        return rows

    def clean(self, r: Row, ctx) -> tuple[tuple, str, dict]:
        """Return (natural key, key as shown in the report, cleaned values). Raise RowError."""
        raise NotImplementedError

    def find(self, key: tuple, ctx):
        """The record already in the portal with this natural key, or None."""
        raise NotImplementedError

    def plan(self, existing, data: dict, ctx) -> str:
        return PRESENT if existing is not None else CREATED

    def create(self, data: dict, ctx):
        raise NotImplementedError

    def add_version(self, existing, data: dict, ctx):  # papers only
        raise NotImplementedError

    def control_total(self, rows) -> str:
        return ""


# --------------------------------------------------------------------------- users


class Users(Register):
    name, file, title = "users", "users.csv", "Users"
    purpose = "Everyone who will sign in: directors, company secretaries, executives, auditors, observers."
    columns = [
        Column("email", True, "Work email; it is the sign-in name and the key used by every other file", "jane.wanjiku@acentria.example"),
        Column("first_name", True, "Given name", "Jane"),
        Column("last_name", True, "Family name", "Wanjiku"),
        Column("role", True, "Portal role: " + ", ".join(IMPORT_ROLES)
               + ". System administrators are not loaded from a file", "DIRECTOR"),
        Column("director_type", False, "INED (independent non-executive), NED (non-executive), ED (executive) or NA "
               "(not a director). Blank = NA", "INED"),
        Column("title", False, "Job title or honorific", "Group CEO"),
        Column("phone", False, "Mobile in international format", "+254700000001"),
        Column("nationality", False, "Two-letter country code", "KE"),
        Column("active", False, "N for former directors kept only for history. Blank = Y", "Y"),
    ]

    def clean(self, r, ctx):
        email = r.email("email", required=True)
        data = dict(
            email=email,
            first_name=r.text("first_name", True, ml(User, "first_name")),
            last_name=r.text("last_name", True, ml(User, "last_name")),
            role=r.choice("role", IMPORT_ROLES, required=True),
            director_type=r.choice("director_type", User.DirectorType, default="NA"),
            title=r.text("title", max_len=ml(User, "title")),
            phone=r.phone("phone"),
            nationality=r.text("nationality", max_len=2).upper(),
            is_active=r.boolean("active", True),
        )
        if r.raw("role").upper() == "SUPER_ADMIN":
            r.errors = [e for e in r.errors if not e.startswith("role")]
            r.error("role SUPER_ADMIN cannot be loaded from a file; create system administrators by hand")
        if data["nationality"] and not data["nationality"].isalpha():
            r.error("nationality must be a two-letter country code")
        r.check()
        return (email,), email, data

    def find(self, key, ctx):
        return User.objects.filter(email__iexact=key[0]).first()

    def create(self, data, ctx):
        # No password is ever loaded: the account has an unusable password until an
        # administrator issues a one-time password (M01-R7) when accounts are activated.
        user = User.objects.create_user(password=None, **data)
        user.must_change_password = True
        user.save(update_fields=["must_change_password"])
        return user

    def control_total(self, rows):
        return counter_text(r.data["role"] for r in rows)


# --------------------------------------------------------------------------- entities


class Entities(Register):
    name, file, title = "entities", "entities.csv", "Legal entities"
    purpose = "The holding company and each subsidiary."
    columns = [
        Column("name", True, "Registered name; the key for this entity", "Acentria Insurance Brokers Limited"),
        Column("short_name", False, "Short name; other files may use either name", "Acentria Brokers"),
        Column("entity_type", True, "Code from the Entity type list (Administration > Lists)", "INSURANCE_BROKER"),
        Column("parent", False, "Name or short name of the parent entity. Blank for the holding company", "Acentria Group"),
        Column("ownership_percent", False, "Parent's shareholding, 0 to 100", "100"),
        Column("registration_number", False, "Company registration number", "PVT-ABC123"),
        Column("tax_pin", False, "KRA PIN or local tax id", "P051234567X"),
        Column("country", False, "Two-letter country code. Blank = KE", "KE"),
        Column("reporting_currency", False, "Three-letter currency code. Blank = KES", "KES"),
        Column("regulator", False, "Main regulator", "IRA Kenya"),
        Column("licence_number", False, "Regulator licence number", "IRA/BRK/001"),
        Column("licence_expiry", False, "Licence expiry date", "2026-12-31"),
        Column("financial_year_end", False, "MM-DD. Blank = 12-31", "12-31"),
    ]

    def order(self, rows):
        # Parents before their subsidiaries, however deep the group goes.
        by_name = {}
        for r in rows:
            for n in (r.raw("name"), r.raw("short_name")):
                if n:
                    by_name.setdefault(n.lower(), r)

        def depth(r, seen=()):
            p = r.raw("parent").lower()
            if not p or p not in by_name or by_name[p] is r or id(r) in seen:
                return 0
            return 1 + depth(by_name[p], (*seen, id(r)))

        return sorted(rows, key=lambda r: (depth(r), r.line))

    def clean(self, r, ctx):
        name = r.text("name", True, ml(Entity, "name"))
        codes = ctx.list_codes(ListOption.ListName.ENTITY_TYPE)
        etype = r.choice("entity_type", codes, required=True) if codes else None
        if not codes:
            r.error("the Entity type list is empty; load the default lists first")
        parent_key = ctx.entity_ref(r, "parent") if r.raw("parent") else None
        if parent_key and parent_key == (name.lower(),):
            r.error("an entity cannot be its own parent")
        fye = r.text("financial_year_end", default="12-31")
        try:
            datetime.strptime(f"2024-{fye}", "%Y-%m-%d")
        except ValueError:
            r.error(f"financial_year_end '{fye}' must be MM-DD, e.g. 12-31")
        data = dict(
            name=name, short_name=r.text("short_name", max_len=ml(Entity, "short_name")), entity_type=etype,
            parent_key=parent_key, ownership_percent=r.decimal("ownership_percent", min_value=Decimal(0), max_value=Decimal(100)),
            registration_number=r.text("registration_number", max_len=ml(Entity, "registration_number")),
            tax_pin=r.text("tax_pin", max_len=ml(Entity, "tax_pin")),
            country=r.text("country", default="KE", max_len=2).upper(),
            reporting_currency=r.text("reporting_currency", default="KES", max_len=3).upper(),
            regulator=r.text("regulator", max_len=ml(Entity, "regulator")),
            licence_number=r.text("licence_number", max_len=ml(Entity, "licence_number")),
            licence_expiry=r.date("licence_expiry"), financial_year_end=fye,
        )
        r.check()
        return (name.lower(),), name, data

    def find(self, key, ctx):
        return Entity.objects.filter(name__iexact=key[0]).first()

    def plan(self, existing, data, ctx):
        ctx.add_entity_alias(data["name"], data["short_name"])
        return super().plan(existing, data, ctx)

    def create(self, data, ctx):
        data = dict(data)
        pk = data.pop("parent_key")
        return Entity.objects.create(parent=ctx.get("entities", pk) if pk else None, created_by=ctx.actor, **data)

    def control_total(self, rows):
        return counter_text(r.data["entity_type"] for r in rows)


# --------------------------------------------------------------------------- boards


class Boards(Register):
    name, file, title = "boards", "boards.csv", "Boards and committees"
    purpose = "Each entity's main board and its committees."
    columns = [
        Column("entity", True, "Name or short name of the entity (entities.csv or already in the portal)", "Acentria Group"),
        Column("name", True, "Board or committee name; unique within the entity", "Board Audit Committee"),
        Column("kind", True, "Code from the Board or committee kind list", "AUDIT"),
        Column("parent_board", False, "For a committee: the name of the board it reports to, in the same entity", "Group Board"),
        Column("mandate", False, "Summary of the terms of reference", "Oversees financial reporting and audit."),
        Column("quorum_percent", False, "1 to 100. Blank = 50", "50"),
        Column("min_meetings_per_year", False, "Blank = 4", "4"),
    ]

    def order(self, rows):
        return sorted(rows, key=lambda r: (bool(r.raw("parent_board")), r.line))

    def clean(self, r, ctx):
        ek = ctx.entity_ref(r, "entity", required=True)
        name = r.text("name", True, ml(Board, "name"))
        codes = ctx.list_codes(ListOption.ListName.COMMITTEE_KIND)
        kind = r.choice("kind", codes, required=True) if codes else None
        if not codes:
            r.error("the Board or committee kind list is empty; load the default lists first")
        parent_key = None
        if r.raw("parent_board") and ek:
            parent_key = (ek[0], r.raw("parent_board").lower())
            if parent_key == (ek[0], name.lower()):
                r.error("a board cannot report to itself")
            elif not ctx.exists("boards", parent_key):
                r.error(f"parent_board '{r.raw('parent_board')}' is not a board of this entity")
        data = dict(entity_key=ek, name=name, kind=kind, parent_key=parent_key, mandate=r.text("mandate"),
                    quorum_percent=r.integer("quorum_percent", default=50, min_value=1, max_value=100),
                    min_meetings_per_year=r.integer("min_meetings_per_year", default=4, min_value=0, max_value=52))
        r.check()
        return (ek[0], name.lower()), f"{r.raw('entity')} / {name}", data

    def find(self, key, ctx):
        return Board.objects.select_related("entity").filter(entity__name__iexact=key[0], name__iexact=key[1]).first()

    def create(self, data, ctx):
        data = dict(data)
        ek, pk = data.pop("entity_key"), data.pop("parent_key")
        return Board.objects.create(entity=ctx.get("entities", ek), parent_board=ctx.get("boards", pk) if pk else None,
                                    created_by=ctx.actor, **data)

    def control_total(self, rows):
        return counter_text(r.data["kind"] for r in rows)


# --------------------------------------------------------------------------- memberships


class Memberships(Register):
    name, file, title = "board_memberships", "board_memberships.csv", "Board memberships"
    purpose = "Who sits on which board or committee, in what position, and for which term."
    columns = [
        Column("entity", True, "Entity of the board", "Acentria Group"),
        Column("board", True, "Board or committee name", "Group Board"),
        Column("email", True, "Member's email (users.csv or already in the portal)", "jane.wanjiku@acentria.example"),
        Column("position", True, "CHAIR, VICE_CHAIR, MEMBER, SECRETARY or INVITEE", "MEMBER"),
        Column("voting", False, "Y or N. Blank = Y for chair, vice chair and members; N for secretary and invitees", "Y"),
        Column("start_date", True, "First day of the term", "2024-07-01"),
        Column("end_date", False, "Last day of the term. Blank = still serving", ""),
        Column("appointment_reference", False, "Resolution or regulator approval reference", "RES/BRD/2024/011"),
        Column("regulator_approved_on", False, "Date the regulator approved the appointment", "2024-08-15"),
    ]

    def clean(self, r, ctx):
        bk = ctx.board_ref(r, "entity", "board", required=True)
        uk = ctx.user_ref(r, "email", required=True)
        position = r.choice("position", BoardMembership.Position, required=True)
        start, end = r.date("start_date", True), r.date("end_date")
        if start and end and end < start:
            r.error("end_date is before start_date")
        data = dict(board_key=bk, user_key=uk, position=position,
                    is_voting=r.boolean("voting", position not in ("SECRETARY", "INVITEE")),
                    start_date=start, end_date=end,
                    appointment_reference=r.text("appointment_reference", max_len=ml(BoardMembership, "appointment_reference")),
                    regulator_approved_on=r.date("regulator_approved_on"))
        r.check()
        return (bk, uk, start), f"{r.raw('board')} / {uk[0]} / {start}", data

    def find(self, key, ctx):
        board, user = ctx.lookup("boards", key[0]), ctx.lookup("users", key[1])
        if board is None or user is None:
            return None
        return BoardMembership.objects.filter(board=board, user=user, start_date=key[2]).first()

    def create(self, data, ctx):
        data = dict(data)
        board, user = ctx.get("boards", data.pop("board_key")), ctx.get("users", data.pop("user_key"))
        return BoardMembership.objects.create(board=board, user=user, created_by=ctx.actor, **data)

    def control_total(self, rows):
        return counter_text(r.data["position"] for r in rows)


# --------------------------------------------------------------------------- meetings


class Meetings(Register):
    name, file, title = "meetings", "meetings.csv", "Meetings"
    purpose = "Meetings of the current financial year: held, cancelled and scheduled."
    columns = [
        Column("reference", True, "Unique meeting reference; papers and resolutions refer to it", "BRD/2026/01"),
        Column("entity", True, "Entity of the board", "Acentria Group"),
        Column("board", True, "Board or committee name", "Group Board"),
        Column("title", True, "Meeting title", "Group Board - Q1 2026"),
        Column("meeting_type", True, ", ".join(Meeting.MeetingType.values), "ORDINARY"),
        Column("status", True, ", ".join(MEETING_STATUSES) + ". Past meetings: CONCLUDED, MINUTES_APPROVED or "
               "CANCELLED", "MINUTES_APPROVED"),
        Column("starts_at", True, "Start, YYYY-MM-DD HH:MM, Nairobi time", "2026-03-12 09:00"),
        Column("ends_at", True, "End, YYYY-MM-DD HH:MM", "2026-03-12 13:00"),
        Column("location", False, "Venue", "Board Room, Acentria House"),
        Column("virtual_link", False, "Video meeting link", ""),
        Column("classification", False, ", ".join(Classification.values) + ". Blank = RESTRICTED", "RESTRICTED"),
        Column("notes", False, "Secretariat notes", ""),
    ]

    def clean(self, r, ctx):
        ref = r.text("reference", True, ml(Meeting, "reference"))
        bk = ctx.board_ref(r, "entity", "board", required=True)
        status = r.choice("status", MEETING_STATUSES, required=True)
        if r.raw("status").upper() in ("PACK_PUBLISHED", "IN_PROGRESS"):
            r.errors = [e for e in r.errors if not e.startswith("status")]
            r.error(f"status {r.raw('status').upper()} cannot be loaded; load the meeting as SCHEDULED and publish "
                    "the pack in the portal")
        starts, ends = r.datetime("starts_at", True), r.datetime("ends_at", True)
        if starts and ends and ends <= starts:
            r.error("ends_at must be after starts_at")
        if starts and starts.date() < ctx.since:
            r.error(f"starts_at is before the migration cut-off {ctx.since} (older records are archived separately)")
        if starts and status in ("CONCLUDED", "MINUTES_APPROVED") and starts > ctx.now:
            r.error(f"a meeting in the future cannot be {status}")
        if starts and status in ("DRAFT", "SCHEDULED") and starts < ctx.now:
            r.error(f"a meeting in the past cannot be {status}; use CONCLUDED, MINUTES_APPROVED or CANCELLED")
        data = dict(reference=ref, board_key=bk, title=r.text("title", True, ml(Meeting, "title")),
                    meeting_type=r.choice("meeting_type", Meeting.MeetingType, required=True), status=status,
                    starts_at=starts, ends_at=ends, location=r.text("location", max_len=ml(Meeting, "location")),
                    virtual_link=r.url("virtual_link"),
                    classification=r.choice("classification", Classification, default="RESTRICTED"),
                    notes=r.text("notes"))
        r.check()
        return (ref.upper(),), ref, data

    def find(self, key, ctx):
        return Meeting.objects.select_related("board__entity").filter(reference__iexact=key[0]).first()

    def plan(self, existing, data, ctx):
        if existing is not None and board_key_of(existing.board) != data["board_key"]:
            raise RowError(f"reference {data['reference']} is already used by a meeting of {existing.board}")
        return super().plan(existing, data, ctx)

    def create(self, data, ctx):
        data = dict(data)
        return Meeting.objects.create(board=ctx.get("boards", data.pop("board_key")), quorum_confirmed=False,
                                      created_by=ctx.actor, **data)

    def control_total(self, rows):
        return counter_text(r.data["status"] for r in rows)


# --------------------------------------------------------------------------- papers


class Papers(Register):
    name, file, title = "papers", "papers.csv", "Papers and signed records"
    purpose = ("Board papers, packs, signed minutes and resolutions, charters and policies. Each row points at a file "
               "in the import folder.")
    columns = [
        Column("file", True, "Path of the file inside the import folder, with forward slashes", "files/BRD-2026-01/finance-report.pdf"),
        Column("title", True, "Title shown in the portal", "Management accounts to 28 February 2026"),
        Column("doc_type", True, ", ".join(Document.DocType.values), "BOARD_PAPER"),
        Column("classification", True, ", ".join(Classification.values), "CONFIDENTIAL"),
        Column("meeting_reference", False, "Meeting the paper belongs to (meetings.csv or already in the portal)", "BRD/2026/01"),
        Column("agenda_item", False, "Agenda item title within that meeting; created if it does not exist", "Financial performance"),
        Column("agenda_number", False, "Agenda item number, used only when the item is created", "4.1"),
        Column("entity", False, "Entity, for papers not tied to a meeting (e.g. charters)", ""),
        Column("board", False, "Board, for papers not tied to a meeting. With a meeting it must match the meeting's board", ""),
        Column("folder", False, "Library folder name, for papers not tied to a meeting; created if needed", ""),
        Column("description", False, "Short description", ""),
        Column("author_email", False, "Author (a user)", "cfo@acentria.example"),
        Column("allow_download", False, "Y lets readers download; N = view only. Blank = N", "N"),
        Column("retention_until", False, "Keep until this date. Blank = the portal's retention rule for the document type", ""),
    ]

    def clean(self, r, ctx):
        rel = r.text("file", True).replace("\\", "/")
        path, blob = None, None
        if rel:
            path = ctx.resolve_file(r, rel)
        if path is not None:
            size = path.stat().st_size
            mime = EXTENSION_MIME.get(path.suffix.lower())
            if mime is None or mime not in settings.ALLOWED_UPLOAD_MIME_TYPES:
                r.error(f"file type {path.suffix or '(none)'} is not allowed (PDF, Word, Excel, PowerPoint, PNG, JPEG)")
            elif size == 0:
                r.error("file is empty")
            elif size > settings.MAX_UPLOAD_BYTES:
                r.error(f"file is larger than {settings.MAX_UPLOAD_BYTES // (1024 * 1024)} MB")
            else:
                blob = path.read_bytes()
                if not mime_matches(mime, blob[:16], path.name):
                    r.error(f"file content does not match its extension {path.suffix}")
        mk = ctx.meeting_ref(r, "meeting_reference") if r.raw("meeting_reference") else None
        bk = ctx.board_ref(r, "entity", "board") if r.raw("board") else None
        if r.raw("entity") and not r.raw("board"):
            r.error("board is required when entity is given")
        if mk and bk and ctx.meeting_boards.get(mk) not in (None, bk):
            r.error("board does not match the meeting's board")
        agenda = r.text("agenda_item", max_len=ml(AgendaItem, "title"))
        if agenda and not r.raw("meeting_reference"):
            r.error("agenda_item needs a meeting_reference")
        folder = r.text("folder", max_len=ml(Folder, "name"))
        if folder and r.raw("meeting_reference"):
            r.error("folder is for library papers; leave it blank for meeting papers")
        if not (r.raw("meeting_reference") or r.raw("board") or folder):
            r.error("give a meeting_reference, a board, or a library folder")
        title = r.text("title", True, ml(Document, "title"))
        data = dict(
            rel=rel, path=path, file_name=path.name if path else "", mime=EXTENSION_MIME.get(path.suffix.lower()) if path else "",
            size=len(blob) if blob is not None else 0, sha256=hashlib.sha256(blob).hexdigest() if blob is not None else "",
            title=title, doc_type=r.choice("doc_type", Document.DocType, required=True),
            classification=r.choice("classification", Classification, required=True),
            meeting_key=mk, board_key=None if mk else bk, agenda=agenda,
            agenda_number=r.text("agenda_number", max_len=ml(AgendaItem, "number")), folder=folder,
            description=r.text("description"), author_key=ctx.user_ref(r, "author_email") if r.raw("author_email") else None,
            allow_download=r.boolean("allow_download", False), retention_until=r.date("retention_until"),
        )
        r.check()
        key = (mk, data["board_key"], folder.lower(), agenda.lower(), title.lower())
        where = r.raw("meeting_reference") or r.raw("board") or folder
        return key, f"{where} / {(agenda + ' / ') if agenda else ''}{title}", data

    def find(self, key, ctx):
        mk, bk, folder, agenda, title = key
        qs = Document.objects.alive().filter(title__iexact=title)
        if mk:
            meeting = ctx.lookup("meetings", mk)
            if meeting is None:
                return None
            qs = qs.filter(meeting=meeting)
            qs = qs.filter(agenda_item__title__iexact=agenda) if agenda else qs.filter(agenda_item__isnull=True)
        else:
            qs = qs.filter(meeting__isnull=True)
            if bk:
                board = ctx.lookup("boards", bk)
                if board is None:
                    return None
                qs = qs.filter(board=board)
            else:
                qs = qs.filter(board__isnull=True)
            qs = qs.filter(folder__name__iexact=folder) if folder else qs.filter(folder__isnull=True)
        return qs.select_related("current_version").first()

    def plan(self, existing, data, ctx):
        if existing is None:
            return CREATED
        if existing.versions.filter(sha256=data["sha256"]).exists():
            return PRESENT
        return VERSION_ADDED

    def _store(self, data, ctx) -> dict:
        blob = data["path"].read_bytes()
        if hashlib.sha256(blob).hexdigest() != data["sha256"]:
            raise RowError(f"{data['rel']} changed after it was checked; run the import again")
        key = ctx.upload(data["file_name"], blob, data["mime"])
        return dict(file_key=key, file_name=data["file_name"][-ml(DocumentVersion, "file_name"):], mime_type=data["mime"],
                    size_bytes=len(blob), sha256=data["sha256"])

    def create(self, data, ctx):
        from apps.documents.schema import _default_retention  # the app's own retention rule

        meeting = ctx.get("meetings", data["meeting_key"]) if data["meeting_key"] else None
        board = meeting.board if meeting else (ctx.get("boards", data["board_key"]) if data["board_key"] else None)
        item = ctx.agenda_item(meeting, data["agenda"], data["agenda_number"]) if data["agenda"] else None
        folder = ctx.library_folder(board, data["folder"]) if data["folder"] else None
        stored = self._store(data, ctx)
        doc = Document.objects.create(
            title=data["title"], description=data["description"], doc_type=data["doc_type"],
            classification=data["classification"], board=board, folder=folder, meeting=meeting, agenda_item=item,
            author=ctx.get("users", data["author_key"]) if data["author_key"] else None,
            allow_download=data["allow_download"],
            retention_until=data["retention_until"] or _default_retention(data["doc_type"]), created_by=ctx.actor)
        v = DocumentVersion.objects.create(document=doc, version_number=1, change_note=MIGRATION_CHANGE_NOTE,
                                           created_by=ctx.actor, **stored)
        doc.current_version = v
        doc.save(update_fields=["current_version"])
        if data["doc_type"] == Document.DocType.MINUTES and meeting is not None:
            ctx.signed_minutes(meeting, doc, v)
        return doc

    def add_version(self, existing, data, ctx):
        stored = self._store(data, ctx)
        n = (existing.versions.aggregate(n=Max("version_number"))["n"] or 0) + 1
        v = DocumentVersion.objects.create(document=existing, version_number=n, change_note=MIGRATION_CHANGE_NOTE,
                                           created_by=ctx.actor, **stored)
        existing.current_version = v
        existing.save(update_fields=["current_version"])
        return existing

    def control_total(self, rows):
        return f"files={len(rows)}; bytes={sum(r.data['size'] for r in rows)}"


# --------------------------------------------------------------------------- resolutions


class Resolutions(Register):
    name, file, title = "resolutions", "resolutions.csv", "Resolutions"
    purpose = "Decided resolutions of the current financial year with their outcome. Individual votes are not loaded."
    columns = [
        Column("reference", True, "Unique resolution reference", "RES/BRD/2026/004"),
        Column("entity", True, "Entity of the board", "Acentria Group"),
        Column("board", True, "Board or committee that decided", "Group Board"),
        Column("title", True, "Short title", "Approval of the 2025 audited financial statements"),
        Column("body", True, "Resolution wording, 'THAT the Board ...'", "THAT the Board approves the audited financial statements for 2025."),
        Column("outcome", True, "PASSED, FAILED or WITHDRAWN", "PASSED"),
        Column("decided_on", True, "Date of the decision", "2026-03-12"),
        Column("method", True, ", ".join(Resolution.Method.values), "IN_MEETING"),
        Column("resolution_type", False, ", ".join(Resolution.ResolutionType.values) + ". Blank = ORDINARY", "ORDINARY"),
        Column("category", False, ", ".join(Resolution.Category.values) + ". Blank = GENERAL", "FINANCIAL"),
        Column("meeting_reference", False, "Meeting where it was decided; required for IN_MEETING", "BRD/2026/01"),
        Column("agenda_item", False, "Agenda item title within that meeting", "Financial performance"),
        Column("outcome_note", False, "Vote tally or note as recorded in the minutes", "Carried unanimously"),
        Column("supporting_paper", False, "file of a paper listed in papers.csv, e.g. the signed resolution", ""),
    ]

    def clean(self, r, ctx):
        ref = r.text("reference", True, ml(Resolution, "reference"))
        bk = ctx.board_ref(r, "entity", "board", required=True)
        method = r.choice("method", Resolution.Method, required=True)
        mk = ctx.meeting_ref(r, "meeting_reference") if r.raw("meeting_reference") else None
        if method == "IN_MEETING" and not r.raw("meeting_reference"):
            r.error("meeting_reference is required for an IN_MEETING resolution")
        if mk and bk and ctx.meeting_boards.get(mk) not in (None, bk):
            r.error("the meeting belongs to a different board")
        agenda = r.text("agenda_item", max_len=ml(AgendaItem, "title"))
        if agenda and not r.raw("meeting_reference"):
            r.error("agenda_item needs a meeting_reference")
        decided = r.date("decided_on", True)
        if decided and decided < ctx.since:
            r.error(f"decided_on is before the migration cut-off {ctx.since} (older records are archived separately)")
        if decided and decided > ctx.now.date():
            r.error("decided_on is in the future; open resolutions are created in the portal")
        if r.raw("outcome").upper() in ("DRAFT", "OPEN"):
            r.error("only decided resolutions (PASSED, FAILED, WITHDRAWN) are loaded; create open ones in the portal")
        data = dict(reference=ref, board_key=bk, meeting_key=mk, agenda=agenda,
                    title=r.text("title", True, ml(Resolution, "title")), body=r.text("body", True),
                    status=r.choice("outcome", ["PASSED", "FAILED", "WITHDRAWN"], required=True), closed_at=noon(decided) if decided else None,
                    method=method, resolution_type=r.choice("resolution_type", Resolution.ResolutionType, default="ORDINARY"),
                    category=r.choice("category", Resolution.Category, default="GENERAL"),
                    outcome_note=r.text("outcome_note"), paper_key=ctx.paper_ref(r, "supporting_paper"))
        r.check()
        return (ref.upper(),), ref, data

    def find(self, key, ctx):
        return Resolution.objects.select_related("board__entity").filter(reference__iexact=key[0]).first()

    def plan(self, existing, data, ctx):
        if existing is not None and board_key_of(existing.board) != data["board_key"]:
            raise RowError(f"reference {data['reference']} is already used by a resolution of {existing.board}")
        return super().plan(existing, data, ctx)

    def create(self, data, ctx):
        meeting = ctx.get("meetings", data["meeting_key"]) if data["meeting_key"] else None
        res = Resolution.objects.create(
            board=ctx.get("boards", data["board_key"]), meeting=meeting,
            agenda_item=ctx.agenda_item(meeting, data["agenda"]) if data["agenda"] else None,
            reference=data["reference"], title=data["title"], body=data["body"], category=data["category"],
            resolution_type=data["resolution_type"], method=data["method"], status=data["status"],
            closes_at=data["closed_at"], closed_at=data["closed_at"], outcome_note=data["outcome_note"],
            created_by=ctx.actor)
        if data["paper_key"]:
            res.supporting_documents.add(ctx.get("papers", data["paper_key"]))
        return res

    def control_total(self, rows):
        return counter_text(r.data["status"] for r in rows)


# --------------------------------------------------------------------------- obligations


class Obligations(Register):
    name, file, title = "regulatory_obligations", "regulatory_obligations.csv", "Regulatory calendar"
    purpose = "Open and current-year regulatory filings and obligations."
    columns = [
        Column("entity", True, "Entity that must comply", "Acentria Insurance Brokers Limited"),
        Column("regulator", True, "IRA, CMA, CBK, RBA, ODPC, KRA ...", "IRA"),
        Column("title", True, "What must be filed or done", "Quarterly return Q1 2026"),
        Column("due_date", True, "Due date", "2026-04-30"),
        Column("frequency", False, ", ".join(RegulatoryObligation.Frequency.values) + ". Blank = QUARTERLY", "QUARTERLY"),
        Column("status", False, ", ".join(RegulatoryObligation.Status.values) + ". Blank = UPCOMING", "SUBMITTED"),
        Column("submitted_on", False, "Required when status is SUBMITTED", "2026-04-28"),
        Column("legal_reference", False, "Act, regulation or guideline section", "Insurance Act s.55"),
        Column("owner_email", False, "Responsible person (a user)", "compliance@acentria.example"),
        Column("oversight_board", False, "Board or committee of the same entity that oversees it", "Board Audit Committee"),
        Column("evidence_note", False, "e.g. regulator portal acknowledgement number", "IRA-ACK-2026-0412"),
        Column("penalty_note", False, "Penalty for late filing", ""),
    ]

    def clean(self, r, ctx):
        ek = ctx.entity_ref(r, "entity", required=True)
        status = r.choice("status", RegulatoryObligation.Status, default="UPCOMING")
        submitted = r.date("submitted_on")
        if status == "SUBMITTED" and not submitted:
            r.error("submitted_on is required when status is SUBMITTED")
        ob_key = None
        if r.raw("oversight_board") and ek:
            ob_key = (ek[0], r.raw("oversight_board").lower())
            if not ctx.exists("boards", ob_key):
                r.error(f"oversight_board '{r.raw('oversight_board')}' is not a board of this entity")
        due = r.date("due_date", True)
        data = dict(entity_key=ek, regulator=r.text("regulator", True, ml(RegulatoryObligation, "regulator")),
                    title=r.text("title", True, ml(RegulatoryObligation, "title")), due_date=due,
                    frequency=r.choice("frequency", RegulatoryObligation.Frequency, default="QUARTERLY"), status=status,
                    submitted_on=submitted,
                    legal_reference=r.text("legal_reference", max_len=ml(RegulatoryObligation, "legal_reference")),
                    owner_key=ctx.user_ref(r, "owner_email") if r.raw("owner_email") else None, oversight_key=ob_key,
                    evidence_note=r.text("evidence_note", max_len=ml(RegulatoryObligation, "evidence_note")),
                    penalty_note=r.text("penalty_note", max_len=ml(RegulatoryObligation, "penalty_note")))
        r.check()
        key = (ek[0], data["regulator"].lower(), data["title"].lower(), due)
        return key, f"{r.raw('entity')} / {data['regulator']} / {data['title']} / {due}", data

    def find(self, key, ctx):
        return RegulatoryObligation.objects.filter(entity__name__iexact=key[0], regulator__iexact=key[1],
                                                   title__iexact=key[2], due_date=key[3]).first()

    def create(self, data, ctx):
        data = dict(data)
        ek, ok, bk = data.pop("entity_key"), data.pop("owner_key"), data.pop("oversight_key")
        return RegulatoryObligation.objects.create(
            entity=ctx.get("entities", ek), owner=ctx.get("users", ok) if ok else None,
            oversight_board=ctx.get("boards", bk) if bk else None, created_by=ctx.actor, **data)

    def control_total(self, rows):
        return counter_text(r.data["status"] for r in rows)


# --------------------------------------------------------------------------- conflicts


class Conflicts(Register):
    name, file, title = "conflict_declarations", "conflict_declarations.csv", "Conflicts of interest"
    purpose = "Current declarations of interest: annual declarations and item-specific ones."
    columns = [
        Column("email", True, "Person declaring (a user)", "jane.wanjiku@acentria.example"),
        Column("kind", True, ", ".join(ConflictDeclaration.Kind.values), "ANNUAL"),
        Column("nature", True, ", ".join(ConflictDeclaration.Nature.values), "DIRECTORSHIP"),
        Column("description", True, "What the interest is", "Non-executive director of Example Re Ltd"),
        Column("counterparty", False, "Company or person concerned", "Example Re Ltd"),
        Column("declared_on", True, "Date declared", "2026-01-15"),
        Column("period_year", False, "Year an ANNUAL declaration covers", "2026"),
        Column("status", False, ", ".join(ConflictDeclaration.Status.values) + ". Blank = DECLARED", "NOTED"),
        Column("entity", False, "Entity of the board it was declared to", "Acentria Group"),
        Column("board", False, "Board it was declared to", "Group Board"),
        Column("meeting_reference", False, "For AGENDA_ITEM declarations: the meeting", ""),
        Column("agenda_item", False, "For AGENDA_ITEM declarations: the agenda item title", ""),
    ]

    def clean(self, r, ctx):
        uk = ctx.user_ref(r, "email", required=True)
        kind = r.choice("kind", ConflictDeclaration.Kind, required=True)
        mk = ctx.meeting_ref(r, "meeting_reference") if r.raw("meeting_reference") else None
        agenda = r.text("agenda_item", max_len=ml(AgendaItem, "title"))
        if kind == "AGENDA_ITEM" and not (r.raw("meeting_reference") and agenda):
            r.error("AGENDA_ITEM declarations need meeting_reference and agenda_item")
        if agenda and not r.raw("meeting_reference"):
            r.error("agenda_item needs a meeting_reference")
        bk = ctx.board_ref(r, "entity", "board") if r.raw("board") else None
        if r.raw("entity") and not r.raw("board"):
            r.error("board is required when entity is given")
        if mk and bk and ctx.meeting_boards.get(mk) not in (None, bk):
            r.error("board does not match the meeting's board")
        if mk and not bk:
            bk = ctx.meeting_boards.get(mk)
        year = r.integer("period_year", min_value=2000, max_value=2100)
        if kind == "ANNUAL" and year is None and not r.raw("period_year"):
            r.error("period_year is required for an ANNUAL declaration")
        data = dict(user_key=uk, kind=kind, nature=r.choice("nature", ConflictDeclaration.Nature, required=True),
                    description=r.text("description", True),
                    counterparty=r.text("counterparty", max_len=ml(ConflictDeclaration, "counterparty")),
                    declared_on=r.date("declared_on", True), period_year=year,
                    status=r.choice("status", ConflictDeclaration.Status, default="DECLARED"),
                    board_key=bk, meeting_key=mk, agenda=agenda)
        r.check()
        key = (uk, kind, data["nature"], data["counterparty"].lower(), year, bk, mk, agenda.lower(),
               data["description"].lower())
        return key, f"{uk[0]} / {kind} / {data['counterparty'] or data['description'][:40]}", data

    def find(self, key, ctx):
        uk, kind, nature, counterparty, year, bk, mk, agenda, description = key
        user = ctx.lookup("users", uk)
        if user is None:
            return None
        qs = ConflictDeclaration.objects.filter(user=user, kind=kind, nature=nature, counterparty__iexact=counterparty,
                                                period_year=year, description__iexact=description)
        if bk:
            board = ctx.lookup("boards", bk)
            if board is None:
                return None
            qs = qs.filter(board=board)
        else:
            qs = qs.filter(board__isnull=True)
        if mk:
            meeting = ctx.lookup("meetings", mk)
            if meeting is None:
                return None
            qs = qs.filter(agenda_item__meeting=meeting, agenda_item__title__iexact=agenda)
        else:
            qs = qs.filter(agenda_item__isnull=True)
        return qs.first()

    def create(self, data, ctx):
        meeting = ctx.get("meetings", data["meeting_key"]) if data["meeting_key"] else None
        item = ctx.agenda_item(meeting, data["agenda"]) if meeting and data["agenda"] else None
        user = ctx.get("users", data["user_key"])
        c = ConflictDeclaration.objects.create(
            user=user, board=ctx.get("boards", data["board_key"]) if data["board_key"] else None, agenda_item=item,
            kind=data["kind"], nature=data["nature"], counterparty=data["counterparty"], description=data["description"],
            status=data["status"], period_year=data["period_year"], created_by=ctx.actor)
        # keep the legacy declaration date (created_at is set automatically on insert)
        ConflictDeclaration.objects.filter(pk=c.pk).update(created_at=noon(data["declared_on"]))
        if item is not None and data["status"] == ConflictDeclaration.Status.RECUSED:
            item.recused_users.add(user)  # same effect as the chair's RECUSED decision (compliance.review_conflict)
        return c

    def control_total(self, rows):
        return counter_text(r.data["status"] for r in rows)


# --------------------------------------------------------------------------- gifts


class Gifts(Register):
    name, file, title = "gifts", "gifts.csv", "Gifts and hospitality"
    purpose = "Current gifts and hospitality register."
    columns = [
        Column("email", True, "Person who received or gave the gift (a user)", "jane.wanjiku@acentria.example"),
        Column("direction", False, "RECEIVED or GIVEN. Blank = RECEIVED", "RECEIVED"),
        Column("counterparty", True, "Giver or recipient", "Example Re Ltd"),
        Column("description", True, "What it was", "Dinner at reinsurance renewal meeting"),
        Column("value", True, "Estimated value, digits only, up to 2 decimals", "15000.00"),
        Column("currency", False, "Three-letter code. Blank = KES", "KES"),
        Column("date", True, "Date given or received", "2026-02-10"),
        Column("decision", False, "ACCEPTED, DECLINED or PENDING. Blank = PENDING", "ACCEPTED"),
        Column("decided_by_email", False, "Company secretary who decided; required unless PENDING; never the recipient", "cosec@acentria.example"),
        Column("decided_on", False, "Date of the decision; required unless PENDING", "2026-02-12"),
    ]

    def clean(self, r, ctx):
        uk = ctx.user_ref(r, "email", required=True)
        decision = r.choice("decision", ["ACCEPTED", "DECLINED", "PENDING"], default="PENDING")
        dk, decided_on = None, r.date("decided_on")
        if decision in ("ACCEPTED", "DECLINED"):
            if not r.raw("decided_by_email") or not decided_on:
                r.error("decided_by_email and decided_on are required for an ACCEPTED or DECLINED gift")
            if r.raw("decided_by_email"):
                dk = ctx.user_ref(r, "decided_by_email")
                if dk and dk == uk:
                    r.error("the recipient cannot decide on their own gift (rule MC11)")
        currency = r.text("currency", default="KES", max_len=3).upper()
        if len(currency) != 3 or not currency.isalpha():
            r.error("currency must be a three-letter code such as KES")
        data = dict(user_key=uk, direction=r.choice("direction", GiftRegisterEntry.Direction, default="RECEIVED"),
                    counterparty=r.text("counterparty", True, ml(GiftRegisterEntry, "counterparty")),
                    description=r.text("description", True, ml(GiftRegisterEntry, "description")),
                    value=r.decimal("value", True, min_value=Decimal(0), max_value=Decimal("999999999999.99")),
                    currency=currency, date=r.date("date", True),
                    accepted={"ACCEPTED": True, "DECLINED": False}.get(decision), decided_key=dk,
                    decided_at=noon(decided_on) if decided_on and decision != "PENDING" else None)
        r.check()
        key = (uk, data["date"], data["counterparty"].lower(), data["description"].lower())
        return key, f"{uk[0]} / {data['date']} / {data['counterparty']}", data

    def find(self, key, ctx):
        user = ctx.lookup("users", key[0])
        if user is None:
            return None
        return GiftRegisterEntry.objects.filter(user=user, date=key[1], counterparty__iexact=key[2],
                                                description__iexact=key[3]).first()

    def create(self, data, ctx):
        data = dict(data)
        uk, dk = data.pop("user_key"), data.pop("decided_key")
        return GiftRegisterEntry.objects.create(user=ctx.get("users", uk), approved_by=ctx.get("users", dk) if dk else None,
                                                created_by=ctx.actor, **data)

    def control_total(self, rows):
        totals: dict[str, Decimal] = {}
        for r in rows:
            totals[r.data["currency"]] = totals.get(r.data["currency"], Decimal(0)) + r.data["value"]
        return "; ".join(f"{c} {totals[c]:.2f}" for c in sorted(totals))


# --------------------------------------------------------------------------- policies


class Policies(Register):
    name, file, title = "policies", "policies.csv", "Policy register"
    purpose = "Board-approved policies with their review dates."
    columns = [
        Column("entity", True, "Entity the policy belongs to", "Acentria Group"),
        Column("title", True, "Policy title", "Information Security Policy"),
        Column("code", False, "Policy code; the key when given (otherwise the title is)", "POL-ICT-001"),
        Column("status", True, ", ".join(Policy.Status.values), "APPROVED"),
        Column("version", False, "Blank = 1.0", "2.1"),
        Column("approved_on", False, "Required when status is APPROVED", "2026-03-12"),
        Column("next_review_on", False, "Next review date", "2027-03-12"),
        Column("approving_board", False, "Board or committee of the same entity that approved it", "Group Board"),
        Column("owner_email", False, "Policy owner (a user)", "cio@acentria.example"),
        Column("requires_attestation", False, "Y if directors and staff must attest to it. Blank = N", "Y"),
        Column("file", False, "file of the policy document as listed in papers.csv", "files/policies/information-security-policy.pdf"),
    ]

    def clean(self, r, ctx):
        ek = ctx.entity_ref(r, "entity", required=True)
        status = r.choice("status", Policy.Status, required=True)
        approved_on = r.date("approved_on")
        if status == "APPROVED" and not approved_on:
            r.error("approved_on is required when status is APPROVED")
        bk = None
        if r.raw("approving_board") and ek:
            bk = (ek[0], r.raw("approving_board").lower())
            if not ctx.exists("boards", bk):
                r.error(f"approving_board '{r.raw('approving_board')}' is not a board of this entity")
        code = r.text("code", max_len=ml(Policy, "code"))
        data = dict(entity_key=ek, title=r.text("title", True, ml(Policy, "title")), code=code,
                    status=status, version=r.text("version", default="1.0", max_len=ml(Policy, "version")),
                    approved_on=approved_on, next_review_on=r.date("next_review_on"), board_key=bk,
                    owner_key=ctx.user_ref(r, "owner_email") if r.raw("owner_email") else None,
                    requires_attestation=r.boolean("requires_attestation", False), paper_key=ctx.paper_ref(r, "file"))
        r.check()
        key = (ek[0], "code", code.upper()) if code else (ek[0], "title", data["title"].lower())
        return key, f"{r.raw('entity')} / {code or data['title']}", data

    def find(self, key, ctx):
        qs = Policy.objects.filter(entity__name__iexact=key[0])
        return (qs.filter(code__iexact=key[2]) if key[1] == "code" else qs.filter(code="", title__iexact=key[2])).first()

    def create(self, data, ctx):
        data = dict(data)
        ek, bk, ok, pk = data.pop("entity_key"), data.pop("board_key"), data.pop("owner_key"), data.pop("paper_key")
        return Policy.objects.create(entity=ctx.get("entities", ek), approving_board=ctx.get("boards", bk) if bk else None,
                                     owner=ctx.get("users", ok) if ok else None,
                                     document=ctx.get("papers", pk) if pk else None, created_by=ctx.actor, **data)

    def control_total(self, rows):
        return counter_text(r.data["status"] for r in rows)


REGISTERS: list[Register] = [Users(), Entities(), Boards(), Memberships(), Meetings(), Papers(), Resolutions(),
                             Obligations(), Conflicts(), Gifts(), Policies()]
BY_NAME = {reg.name: reg for reg in REGISTERS}


def derive_signed_minutes(meeting: Meeting, doc: Document, version: DocumentVersion, actor) -> bool:
    """A meeting loaded as MINUTES_APPROVED gets an approved Minutes record pointing at the signed copy."""
    if meeting.status != Meeting.Status.MINUTES_APPROVED or Minutes.objects.filter(meeting=meeting).exists():
        return False
    content = (f"<p>Signed minutes migrated from the legacy records. The signed copy is the document "
               f"“{doc.title}” (SHA-256 {version.sha256}).</p>")
    m = Minutes.objects.create(meeting=meeting, content=content, status=Minutes.Status.APPROVED, version=1,
                               approved_at=meeting.ends_at, content_sha256=hashlib.sha256(content.encode()).hexdigest(),
                               created_by=actor)
    MinutesVersion.objects.create(minutes=m, version=1, content=content, saved_by=actor)
    return True



__all__ = ["REGISTERS", "BY_NAME", "CREATED", "VERSION_ADDED", "PRESENT", "REJECTED"]
