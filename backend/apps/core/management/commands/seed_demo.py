"""python manage.py seed_demo - demo users and a year of mock governance data.

Builds a fictional group shaped like Acentria Group (document 01): a holding
company with insurance broking, reinsurance broking, actuarial, investment and
technology subsidiaries. Every name and figure is invented. It fills every
module of the portal so each screen has something realistic on it:

  users        a login for every role (all share one password, MFA off)
  entities     holding, insurance broker, reinsurance broker, actuarial, investments, technology
  boards       group board and five committees, a board for each subsidiary, placement and
               actuarial audit committees
  meetings     a year of past meetings with approved minutes, one awaiting chair
               review, a published pack next week, scheduled and draft meetings
  papers       PDFs for every paper (uploaded to object storage when it is up),
               resource library, version history, read receipts, annotations
  decisions    passed, failed, withdrawn, draft and open resolutions with votes
  compliance   filings calendar, policies + attestations, conflicts, gifts,
               CPD hours, fit-and-proper
  risk         register across entities, KRIs with readings, capital positions,
               reinsurance placements arranged for clients
  evaluations  closed (with anonymous answers), open and draft cycles
  inbox        notifications, preferences, login history and audit trail

Re-running is safe: users are get-or-create, and the mock layer is skipped once
it exists. `make reseed` flushes the database and seeds again.

Never run this in production.
"""
import hashlib
import io
import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from apps.accounts.models import LoginEvent, User, UserDesignation
from apps.audit.services import log_event
from apps.compliance.models import (
    ConflictDeclaration,
    FitAndProperAssessment,
    GiftRegisterEntry,
    Policy,
    PolicyAttestation,
    RegulatoryObligation,
    TrainingRecord,
)
from apps.documents.models import Annotation, Document, DocumentAccessLog, DocumentVersion, Folder
from apps.entities.models import Board, BoardMembership, Entity
from apps.evaluations.models import EvaluationAnswer, EvaluationCycle, EvaluationQuestion, EvaluationSubmission
from apps.meetings.models import ActionItem, AgendaItem, Attendance, Meeting, Minutes, MinutesVersion
from apps.notifications.models import Notification, NotificationPreference
from apps.resolutions.models import Resolution, Vote
from apps.resolutions.services import snapshot_eligible_voters
from apps.risk.models import CapitalPosition, KeyRiskIndicator, KriReading, ReinsurancePlacement, Risk

PASSWORD = "Demo-Board-2026!"
MARKER_REFERENCE = "BRD/DEMO/Q4"  # the upcoming board meeting; its presence means the mock layer exists

# email, first, last, role, director type, title, phone
USERS = [
    ("admin@demo.local", "System", "Administrator", "SUPER_ADMIN", "NA", "Systems Administrator", "+254700000001"),
    # A second system administrator, so MC1 checks on administrator accounts have a checker.
    ("secadmin@demo.local", "Ian", "Waweru", "SUPER_ADMIN", "NA", "Information Security Officer", "+254700000020"),
    ("cosec@demo.local", "Wanjiku", "Mwangi", "COMPANY_SECRETARY", "NA", "Group Company Secretary", "+254700000002"),
    ("asst.cosec@demo.local", "Brian", "Ochieng", "COMPANY_SECRETARY", "NA", "Assistant Company Secretary", "+254700000003"),
    ("chair@demo.local", "Daniel", "Otieno", "CHAIR", "INED", "Board Chair", "+254700000004"),
    ("vicechair@demo.local", "Fatuma", "Abdi", "DIRECTOR", "INED", "Vice Chair", "+254700000005"),
    ("director1@demo.local", "Amina", "Hassan", "DIRECTOR", "INED", "Independent Director", "+254700000006"),
    ("director2@demo.local", "Peter", "Kamau", "DIRECTOR", "NED", "Non-Executive Director", "+254700000007"),
    ("director3@demo.local", "Catherine", "Wambui", "DIRECTOR", "INED", "Independent Director", "+254700000008"),
    ("director4@demo.local", "Samuel", "Kiprono", "DIRECTOR", "INED", "Independent Director", "+254700000009"),
    ("director5@demo.local", "Joseph", "Mutua", "DIRECTOR", "NED", "Non-Executive Director", "+254700000010"),
    ("director6@demo.local", "Esther", "Achieng", "DIRECTOR", "INED", "Independent Director", "+256700000011"),
    ("ceo@demo.local", "Grace", "Njeri", "EXECUTIVE", "ED", "Group CEO", "+254700000012"),
    ("cfo@demo.local", "Michael", "Odhiambo", "EXECUTIVE", "ED", "Group CFO", "+254700000013"),
    ("cro@demo.local", "Lucy", "Chebet", "EXECUTIVE", "NA", "Chief Risk Officer", "+254700000014"),
    ("actuary@demo.local", "Kevin", "Mbugua", "EXECUTIVE", "NA", "Chief Actuary", "+254700000015"),
    ("compliance@demo.local", "Ruth", "Nyambura", "EXECUTIVE", "NA", "Head of Compliance", "+254700000016"),
    ("legal@demo.local", "Mercy", "Atieno", "EXECUTIVE", "NA", "Group Legal Counsel", "+254700000021"),
    ("cio@demo.local", "Dennis", "Kiplagat", "EXECUTIVE", "NA", "Chief Information Officer", "+254700000017"),
    ("auditor@demo.local", "Hellen", "Wairimu", "AUDITOR", "NA", "Head of Internal Audit", "+254700000018"),
    ("external.auditor@demo.local", "Janet", "Muthoni", "AUDITOR", "NA", "External Audit Partner", "+254700000019"),
    ("observer@demo.local", "Regulator", "Observer", "OBSERVER", "NA", "IRA Observer", ""),
    # A retired director: inactive login, past board term - shows history without granting access.
    ("former.director@demo.local", "George", "Maina", "DIRECTOR", "INED", "Former Director", ""),
]


# Maker-checker designations (doc 02 "Maker-checker rules"): user key -> codes.
DESIGNATIONS = {
    "cosec": ["GROUP_COMPANY_SECRETARY"],
    "ceo": ["GROUP_CEO"],
    "legal": ["GROUP_LEGAL"],
    "cfo": ["CFO"],
    "cro": ["CRO"],
}


class Command(BaseCommand):
    help = "Seed demo users and mock data (do NOT run in production)."

    def add_arguments(self, parser):
        parser.add_argument("--users-only", action="store_true", help="Create the demo logins and nothing else")
        parser.add_argument("--no-files", action="store_true",
                            help="Do not upload PDFs to object storage (records are still created)")
        parser.add_argument("--force", action="store_true", help="Run even when DEBUG is off")

    # ------------------------------------------------------------------ entry

    def handle(self, *args, **opts):
        if not settings.DEBUG and not opts["force"]:
            raise CommandError("DEBUG is off - this looks like production. Pass --force if you really mean it.")

        random.seed(2026)  # stable mock data between runs
        self.today = timezone.localdate()
        self.now = timezone.now()
        self.upload = not opts["no_files"]
        self.upload_failed = False

        with transaction.atomic():
            self.seed_users()
        if opts["users_only"]:
            self.report(users_only=True)
            return
        if Meeting.objects.filter(reference=MARKER_REFERENCE).exists():
            self.stdout.write(self.style.WARNING("Mock data already present - users checked, nothing else changed. "
                                                 "Use `make reseed` to start over."))
            self.report()
            return
        with transaction.atomic():
            self.seed_mock_layer()
        self.report()

    def seed_mock_layer(self):
        steps = [
            ("entities & boards", self.seed_structure),
            ("meetings, agendas, minutes & actions", self.seed_meetings),
            ("papers & resource library", self.seed_documents),
            ("resolutions & votes", self.seed_resolutions),
            ("compliance registers", self.seed_compliance),
            ("risk & capital", self.seed_risk),
            ("evaluations", self.seed_evaluations),
            ("maker-checker approvals", self.seed_approvals),
            ("notifications, logins & audit trail", self.seed_activity),
        ]
        for label, fn in steps:
            self.stdout.write(f"  - {label}")
            fn()

    # ------------------------------------------------------------------ helpers

    def at(self, days: int, hour: int = 9, minute: int = 0) -> datetime:
        d = self.today + timedelta(days=days)
        return timezone.make_aware(datetime.combine(d, time(hour, minute)))

    def quarter_ends(self, n: int) -> list[date]:
        """The last n completed quarter ends, oldest first."""
        y, q = self.today.year, (self.today.month - 1) // 3  # q = number of the last completed quarter (0 = Q4 last year)
        out = []
        for _ in range(n):
            if q == 0:
                y, q = y - 1, 4
            month = q * 3
            out.append(date(y, month, 30 if month in (6, 9) else 31))
            q -= 1
        return list(reversed(out))

    def u(self, key: str) -> User:
        return self.users[key]

    # ------------------------------------------------------------------ users

    def seed_users(self):
        from apps.core.list_defaults import ensure_default_list_options
        from apps.core.models import ListOption

        ensure_default_list_options(ListOption)  # `flush` empties the configurable lists too
        self.users = {}
        self.created_users = 0
        for email, first, last, role, dtype, title, phone in USERS:
            user, created = User.objects.get_or_create(email=email, defaults=dict(
                first_name=first, last_name=last, role=role, director_type=dtype, title=title, phone=phone,
                nationality="UG" if phone.startswith("+256") else "KE",
                privacy_notice_accepted_at=timezone.now(),
            ))
            if created:
                user.set_password(PASSWORD)
                user.password_changed_at = timezone.now()
                if role == "SUPER_ADMIN":
                    user.is_staff = user.is_superuser = True
                if email.startswith("former."):
                    user.is_active = False
                user.save()
                self.created_users += 1
            NotificationPreference.objects.get_or_create(user=user)
            self.users[email.split("@")[0]] = user
        for key, codes in DESIGNATIONS.items():
            for code in codes:
                UserDesignation.objects.get_or_create(user=self.users[key], code=code, ended_at=None,
                                                      defaults={"granted_by": self.users["admin"]})

    # ------------------------------------------------------------------ structure

    def seed_structure(self):
        sec = self.u("cosec")

        def entity(key, name, etype, **kw):
            e, _ = Entity.objects.get_or_create(name=name, defaults=dict(entity_type=etype, created_by=sec, **kw))
            setattr(self, key, e)
            return e

        hold = entity("hold", "Demo Group Holdings Ltd", "HOLDING", short_name="Demo Group",
                      registration_number="PVT-2001/0001", tax_pin="P051000001A")
        entity("ib", "Demo Insurance Brokers Ltd", "INSURANCE_BROKER", short_name="Demo Brokers", parent=hold,
               ownership_percent=Decimal("100"), regulator="IRA Kenya", licence_number="IRA/IB/0310",
               licence_expiry=self.today + timedelta(days=60), registration_number="C.10001", tax_pin="P051000002B")
        entity("rb", "Demo Reinsurance Brokers Ltd", "REINSURANCE_BROKER", short_name="Demo Re Brokers", parent=hold,
               ownership_percent=Decimal("100"), regulator="IRA Kenya", licence_number="IRA/RB/0042",
               licence_expiry=self.today + timedelta(days=200), registration_number="C.10003")
        entity("act_co", "Demo Actuarial Services Ltd", "ACTUARIAL", short_name="Demo Actuarial", parent=hold,
               ownership_percent=Decimal("100"), registration_number="C.10002")
        entity("inv_co", "Demo Investments Ltd", "INVESTMENT", short_name="Demo Investments", parent=hold,
               ownership_percent=Decimal("100"), regulator="CMA Kenya", licence_number="CMA/IA/0088",
               licence_expiry=self.today + timedelta(days=300))
        entity("tech", "Demo Technology Ltd", "TECHNOLOGY", short_name="Demo Tech", parent=hold,
               ownership_percent=Decimal("100"), registration_number="C.10005")

        def board(key, ent, name, kind, parent=None, mandate="", quorum=50, per_year=4):
            b, _ = Board.objects.get_or_create(entity=ent, name=name, defaults=dict(
                kind=kind, parent_board=parent, mandate=mandate, quorum_percent=quorum,
                min_meetings_per_year=per_year, created_by=sec))
            setattr(self, key, b)
            return b

        main = board("main", hold, "Group Board of Directors", "MAIN_BOARD", quorum=50,
                     mandate="Sets group strategy, risk appetite and capital policy; oversees subsidiaries; "
                             "approves financial statements, dividends and key appointments.")
        board("arc", hold, "Audit, Risk & Compliance Committee", "AUDIT", main, quorum=67,
              mandate="Oversees financial reporting, internal and external audit, ERM and compliance.")
        board("inv", hold, "Investment Committee", "INVESTMENT", main,
              mandate="Recommends the group investment policy; monitors treasury, mandates and concentration limits.")
        board("nom", hold, "Nominations & Governance Committee", "NOMINATIONS", main, per_year=2,
              mandate="Board composition, succession, director induction, evaluations and fit-and-proper.")
        board("rem", hold, "Remuneration & HR Committee", "REMUNERATION", main, per_year=2,
              mandate="Executive remuneration, incentive schemes, HR policies and the people strategy.")
        board("ict", hold, "ICT & Digital Committee", "ICT", main,
              mandate="Technology strategy, cyber resilience, data protection and major IT investments.")
        board("ib_board", self.ib, "Board of Directors - Demo Insurance Brokers", "MAIN_BOARD",
              mandate="Statutory board of the insurance broking subsidiary.")
        board("act_board", self.act_co, "Board of Directors - Demo Actuarial", "MAIN_BOARD",
              mandate="Statutory board of the actuarial services subsidiary.")
        board("act", self.act_co, "Audit & Quality Committee - Demo Actuarial", "AUDIT", self.act_board,
              mandate="Reviews the quality of actuarial work, peer reviews, professional indemnity and audit findings.")
        board("rb_board", self.rb, "Board of Directors - Demo Reinsurance Brokers", "MAIN_BOARD",
              mandate="Statutory board of the reinsurance broking subsidiary.")
        board("plc", self.rb, "Placement Approvals Committee", "OTHER", self.rb_board,
              mandate="Approves placements that need board approval, the reinsurer security standard and panel changes.")
        board("invco_board", self.inv_co, "Board of Directors - Demo Investments", "MAIN_BOARD",
              mandate="Statutory board of the CMA-licensed investment subsidiary.")
        board("tech_board", self.tech, "Board of Directors - Demo Technology", "MAIN_BOARD",
              mandate="Statutory board of the technology subsidiary.")

        start = self.today - timedelta(days=1100)
        u = self.u
        layout = {
            main: [("chair", "CHAIR"), ("vicechair", "VICE_CHAIR"), ("director1", "MEMBER"), ("director2", "MEMBER"),
                   ("director3", "MEMBER"), ("director4", "MEMBER"), ("director5", "MEMBER"), ("ceo", "MEMBER"),
                   ("cfo", "INVITEE"), ("cosec", "SECRETARY"), ("observer", "INVITEE")],
            self.arc: [("director1", "CHAIR"), ("director2", "MEMBER"), ("director4", "MEMBER"),
                       ("cro", "INVITEE"), ("auditor", "INVITEE"), ("external.auditor", "INVITEE"), ("cosec", "SECRETARY")],
            self.inv: [("director2", "CHAIR"), ("director5", "MEMBER"), ("vicechair", "MEMBER"), ("cfo", "INVITEE"),
                       ("asst.cosec", "SECRETARY")],
            self.nom: [("vicechair", "CHAIR"), ("chair", "MEMBER"), ("director3", "MEMBER"), ("cosec", "SECRETARY")],
            self.rem: [("director3", "CHAIR"), ("vicechair", "MEMBER"), ("director4", "MEMBER"), ("asst.cosec", "SECRETARY")],
            self.ict: [("director4", "CHAIR"), ("director1", "MEMBER"), ("cio", "INVITEE"), ("asst.cosec", "SECRETARY")],
            self.ib_board: [("director4", "CHAIR"), ("director2", "MEMBER"), ("director6", "MEMBER"), ("ceo", "MEMBER"),
                            ("asst.cosec", "SECRETARY")],
            self.act_board: [("director3", "CHAIR"), ("director5", "MEMBER"), ("director6", "MEMBER"),
                             ("actuary", "INVITEE"), ("asst.cosec", "SECRETARY")],
            self.act: [("director6", "CHAIR"), ("director3", "MEMBER"), ("actuary", "INVITEE"), ("asst.cosec", "SECRETARY")],
            self.rb_board: [("chair", "CHAIR"), ("director2", "MEMBER"), ("director5", "MEMBER"), ("cosec", "SECRETARY")],
            self.plc: [("director2", "CHAIR"), ("chair", "MEMBER"), ("director5", "MEMBER"), ("cro", "INVITEE"),
                       ("cosec", "SECRETARY")],
            self.invco_board: [("director2", "CHAIR"), ("director5", "MEMBER"), ("cfo", "INVITEE"), ("asst.cosec", "SECRETARY")],
            self.tech_board: [("director4", "CHAIR"), ("director1", "MEMBER"), ("cio", "INVITEE"), ("asst.cosec", "SECRETARY")],
        }
        for b, members in layout.items():
            for i, (key, pos) in enumerate(members):
                voting = pos not in {"SECRETARY", "INVITEE"}
                s = start + timedelta(days=30 * (i % 4))
                if key == "director3" and b == main:
                    s = self.today - timedelta(days=120)  # appointed at the special meeting this year
                BoardMembership.objects.get_or_create(board=b, user=u(key), start_date=s, defaults=dict(
                    position=pos, is_voting=voting, created_by=sec,
                    appointment_reference=f"RES/{b.entity.short_name[:4].upper()}/{s.year}/APPT" if voting else "",
                    regulator_approved_on=s + timedelta(days=45) if voting else None))
        # retired director: a finished term on the group board and ARC
        for b in (main, self.arc):
            BoardMembership.objects.get_or_create(board=b, user=u("former.director"), start_date=start - timedelta(days=1500),
                                                  defaults=dict(position="MEMBER", end_date=self.today - timedelta(days=130),
                                                                created_by=sec))

    # ------------------------------------------------------------------ meetings

    AGENDAS = {
        "MAIN_BOARD": [
            ("Group CEO report", "DISCUSSION", "ceo", 30),
            ("Management accounts & capital position", "DISCUSSION", "cfo", 30),
            ("Risk report and risk appetite dashboard", "DISCUSSION", "cro", 20),
            ("Reinsurance placements requiring board approval", "DECISION", "ceo", 40),
            ("Licence conditions and regulatory capital report", "DECISION", "cro", 30),
            ("Committee reports (ARC, Investment, Nominations)", "NOTING", None, 20),
            ("Compliance & regulatory update", "NOTING", "compliance", 15),
        ],
        "AUDIT": [
            ("Internal audit progress report", "DISCUSSION", "auditor", 30),
            ("External auditor's management letter", "DISCUSSION", "external.auditor", 25),
            ("ERM report and KRI dashboard", "DISCUSSION", "cro", 25),
            ("Compliance and regulatory returns status", "NOTING", "compliance", 15),
            ("Internal audit plan", "DECISION", "auditor", 20),
        ],
        "INVESTMENT": [
            ("Portfolio performance vs benchmark", "DISCUSSION", "cfo", 30),
            ("Client mandates and assets under management", "DISCUSSION", "cfo", 25),
            ("Counterparty and concentration limits", "DECISION", "cfo", 20),
        ],
        "NOMINATIONS": [
            ("Board skills matrix and succession", "DISCUSSION", None, 30),
            ("Board evaluation results", "DISCUSSION", None, 30),
            ("Director induction programme", "NOTING", "cosec", 15),
        ],
        "REMUNERATION": [
            ("Executive scorecards", "DISCUSSION", "ceo", 30),
            ("Annual salary review proposal", "DECISION", "ceo", 30),
        ],
        "ICT": [
            ("Core system replacement programme", "DISCUSSION", "cio", 40),
            ("Cyber security posture and incidents", "DISCUSSION", "cio", 30),
            ("Data protection (ODPC) compliance", "NOTING", "compliance", 15),
        ],
        "OTHER": [
            ("Placements requiring approval", "DECISION", "ceo", 40),
            ("Reinsurer security standard and panel review", "DISCUSSION", "cro", 30),
            ("Client concentration report", "DISCUSSION", "cfo", 20),
        ],
    }

    def seed_meetings(self):
        sec = self.u("cosec")
        self.meetings = {}
        plan = [
            # key, board, reference, title, days from today, status, type
            ("brd_q1", self.main, "BRD/DEMO/Q1", "Q1 Board Meeting", -265, "MINUTES_APPROVED", "ORDINARY"),
            ("brd_q2", self.main, "BRD/DEMO/Q2", "Q2 Board Meeting", -175, "MINUTES_APPROVED", "ORDINARY"),
            ("brd_sp", self.main, "BRD/DEMO/SP1", "Special Board Meeting - Director appointment", -125,
             "MINUTES_APPROVED", "SPECIAL"),
            ("brd_q3", self.main, "BRD/DEMO/Q3", "Q3 Board Meeting", -80, "MINUTES_APPROVED", "ORDINARY"),
            ("brd_strat", self.main, "BRD/DEMO/STRAT", "Board Strategy Retreat 2027-2029", -21, "CONCLUDED", "STRATEGY"),
            ("brd_q4", self.main, MARKER_REFERENCE, "Q4 Board Meeting", 7, "PACK_PUBLISHED", "ORDINARY"),
            ("brd_next", self.main, "BRD/DEMO/Q1-NEXT", "Q1 Board Meeting (next year)", 95, "SCHEDULED", "ORDINARY"),
            ("agm", self.main, "AGM/DEMO", "Annual General Meeting", 150, "DRAFT", "AGM"),
            ("arc_q3", self.arc, "ARC/DEMO/Q3", "ARC Q3 Meeting", -90, "MINUTES_APPROVED", "COMMITTEE"),
            ("arc_q4", self.arc, "ARC/DEMO/Q4", "ARC Q4 Meeting", -4, "CONCLUDED", "COMMITTEE"),
            ("arc_next", self.arc, "ARC/DEMO/Q1-NEXT", "ARC Q1 Meeting (next year)", 80, "SCHEDULED", "COMMITTEE"),
            ("inv_q4", self.inv, "INV/DEMO/Q4", "Investment Committee Q4", 3, "PACK_PUBLISHED", "COMMITTEE"),
            ("nom_2", self.nom, "NOM/DEMO/02", "Nominations & Governance Committee", -45, "MINUTES_APPROVED", "COMMITTEE"),
            ("rem_2", self.rem, "REM/DEMO/02", "Remuneration Committee - salary review", 21, "SCHEDULED", "COMMITTEE"),
            ("ict_q4", self.ict, "ICT/DEMO/Q4", "ICT & Digital Committee Q4", -30, "CANCELLED", "COMMITTEE"),
            ("ib_q3", self.ib_board, "IB/DEMO/Q3", "Demo Insurance Brokers Q3 Board", -85, "MINUTES_APPROVED", "ORDINARY"),
            ("ib_q4", self.ib_board, "IB/DEMO/Q4", "Demo Insurance Brokers Q4 Board", 12, "SCHEDULED", "ORDINARY"),
            ("actco_q4", self.act_board, "ACT/DEMO/Q4", "Demo Actuarial Q4 Board", 16, "SCHEDULED", "ORDINARY"),
            ("act_q4", self.act, "AQC/DEMO/Q4", "Audit & Quality Committee - year-end review", 10, "PACK_PUBLISHED", "COMMITTEE"),
            ("rb_q3", self.rb_board, "RB/DEMO/Q3", "Demo Reinsurance Brokers Q3 Board", -70, "MINUTES_APPROVED", "ORDINARY"),
            ("plc_q4", self.plc, "PLC/DEMO/Q4", "Placement Approvals - renewal season", -10, "CONCLUDED", "COMMITTEE"),
            ("plc_next", self.plc, "PLC/DEMO/01", "Placement Approvals - Q1 placements", 30, "SCHEDULED", "COMMITTEE"),
            ("invco_q4", self.invco_board, "INVCO/DEMO/Q4", "Demo Investments Q4 Board", 18, "SCHEDULED", "ORDINARY"),
            ("tech_q4", self.tech_board, "TECH/DEMO/Q4", "Demo Technology Q4 Board", 24, "SCHEDULED", "ORDINARY"),
        ]
        for key, board, ref, title, days, status, mtype in plan:
            past = days < 0
            hours = 6 if mtype == "STRATEGY" else 4 if board.kind == "MAIN_BOARD" else 3
            start = self.at(days, 9)
            m = Meeting.objects.create(
                board=board, reference=ref, title=title, meeting_type=mtype, status=status,
                starts_at=start, ends_at=start + timedelta(hours=hours),
                location="Lake Naivasha Resort" if mtype == "STRATEGY" else "Board Room, 12th Floor, Head Office",
                virtual_link="https://meet.example.com/board-demo" if status != "DRAFT" else "",
                pack_published_at=(start - timedelta(days=7)) if (past or status == "PACK_PUBLISHED") and status != "CANCELLED" else None,
                quorum_confirmed=past and status != "CANCELLED",
                notes="Cancelled - insufficient quorum; items deferred to next meeting." if status == "CANCELLED" else "",
                created_by=sec,
            )
            self.meetings[key] = m
            self._agenda(m)
            self._attendance(m, past)
            if past and status != "CANCELLED":
                self._minutes(m)
                self._actions(m)

    def _agenda(self, m: Meeting):
        kind = m.board.kind
        body = self.AGENDAS.get(kind, self.AGENDAS["MAIN_BOARD"])
        if m.meeting_type == "STRATEGY":
            body = [("Macro & market outlook (East Africa)", "DISCUSSION", "ceo", 60),
                    ("Group strategy 2027-2029: options", "DISCUSSION", "ceo", 120),
                    ("Digital distribution and analytics growth", "DISCUSSION", "cio", 60),
                    ("Capital plan and dividend policy", "DISCUSSION", "cfo", 60)]
        elif m.meeting_type == "SPECIAL":
            body = [("Appointment of Independent Non-Executive Director", "DECISION", None, 45)]
        elif m.meeting_type == "AGM":
            body = [("Notice convening the meeting", "PROCEDURAL", None, 5),
                    ("Annual report and audited financial statements", "DECISION", "cfo", 30),
                    ("Final dividend", "DECISION", "cfo", 10),
                    ("Re-election of directors retiring by rotation", "DECISION", None, 15),
                    ("Appointment of auditors and their remuneration", "DECISION", None, 10)]
        items = [("Opening, quorum & declarations of interest", "PROCEDURAL", None, 10)]
        if m.meeting_type not in {"SPECIAL", "AGM"}:
            items.append(("Minutes of the previous meeting and matters arising", "DECISION", None, 10))
        items += body + [("Any other business & close", "PROCEDURAL", None, 10)]
        chair = m.board.memberships.filter(position="CHAIR").first()
        for i, (title, itype, presenter, mins) in enumerate(items):
            AgendaItem.objects.create(
                meeting=m, order=i, number=str(i + 1), title=title, item_type=itype, duration_minutes=mins,
                presenter=self.u(presenter) if presenter else (chair.user if chair else None),
                description=f"Paper presented for {AgendaItem.ItemType(itype).label.lower()}." if itype != "PROCEDURAL" else "",
                is_confidential="appointment" in title.lower() or "salary" in title.lower(),
                created_by=self.u("cosec"),
            )

    def _attendance(self, m: Meeting, past: bool):
        today = self.today
        members = m.board.memberships.filter(start_date__lte=m.starts_at.date()).exclude(
            end_date__lt=m.starts_at.date()).select_related("user")
        for i, mem in enumerate(members):
            if m.status == "CANCELLED":
                rsvp, attended, note = ("DECLINED" if i % 2 else "ACCEPTED"), None, ""
            elif past:
                apologised = i == 4 and m.board.kind == "MAIN_BOARD"
                rsvp = "DECLINED" if apologised else "ACCEPTED"
                attended = not apologised
                note = "Travelling - apologies sent to the chair." if apologised else ""
            elif m.status == "DRAFT":
                rsvp, attended, note = "PENDING", None, ""
            else:
                rsvp = ["ACCEPTED", "ACCEPTED", "TENTATIVE", "ACCEPTED", "PENDING", "DECLINED", "ACCEPTED"][i % 7]
                attended = None
                note = "Conflicting regulator meeting in Kampala." if rsvp == "DECLINED" else ""
            Attendance.objects.create(meeting=m, user=mem.user, rsvp=rsvp, attended=attended, apology_note=note,
                                      mode="VIRTUAL" if i % 3 == 2 else "IN_PERSON", created_by=self.u("cosec"))
        if m.board == self.main and m.starts_at.date() < today:
            # the external auditor attends the accounts meeting as a guest
            Attendance.objects.get_or_create(meeting=m, user=self.u("external.auditor"),
                                             defaults=dict(rsvp="ACCEPTED", attended=True, is_guest=True))

    def _minutes(self, m: Meeting):
        chair = m.board.memberships.filter(position="CHAIR").first()
        present = ", ".join(str(a.user) for a in m.attendance.filter(attended=True).select_related("user"))
        apologies = ", ".join(str(a.user) for a in m.attendance.filter(rsvp="DECLINED").select_related("user")) or "None"
        lines = [f"# Minutes - {m.title}", "",
                 f"**Date:** {m.starts_at:%A %d %B %Y}, {m.starts_at:%H:%M}  ",
                 f"**Venue:** {m.location}  ", f"**Present:** {present}  ", f"**Apologies:** {apologies}", ""]
        for item in m.agenda_items.order_by("order"):
            lines += [f"## {item.number}. {item.title}", ""]
            if item.item_type == "PROCEDURAL" and item.order == 0:
                lines.append("The Chair called the meeting to order, confirmed quorum and invited declarations of interest. "
                             "Declarations were noted as recorded in the register.")
            elif item.item_type == "DECISION":
                lines.append("The paper was taken as read. After discussion the meeting RESOLVED to approve the "
                             "recommendation as set out in the paper.")
            elif item.item_type == "DISCUSSION":
                lines.append("Management presented the paper. Members discussed the key risks and asked management "
                             "to report back on the matters recorded in the action log.")
            elif item.item_type == "NOTING":
                lines.append("The meeting noted the report.")
            else:
                lines.append("There being no other business, the Chair closed the meeting.")
            lines.append("")
        content = "\n".join(lines)
        if m.status == "MINUTES_APPROVED":
            approved_at = min(m.starts_at + timedelta(days=28), self.now - timedelta(days=1))
            minutes = Minutes.objects.create(
                meeting=m, content=content, status="APPROVED", version=3, approved_at=approved_at,
                approved_by=chair.user if chair else None, drafted_by=self.u("cosec"),
                content_sha256=hashlib.sha256(content.encode()).hexdigest(), created_by=self.u("cosec"))
        else:
            status = {"arc_q4": "CIRCULATED", "plc_q4": "DRAFT"}.get(self._key(m), "CHAIR_REVIEW")
            minutes = Minutes.objects.create(meeting=m, content=content, status=status,
                                             version=1 if status == "DRAFT" else 2,
                                             drafted_by=self.u("cosec"), created_by=self.u("cosec"))
        # One saved text per version (W6 step 1); earlier drafts carry the same text in the demo.
        MinutesVersion.objects.bulk_create(
            MinutesVersion(minutes=minutes, version=v, content=content, saved_by=self.u("cosec"))
            for v in range(1, minutes.version + 1))

    def _key(self, m: Meeting) -> str:
        return next(k for k, v in self.meetings.items() if v.pk == m.pk)

    ACTIONS = [
        ("Circulate revised capital management plan", "cfo"),
        ("Report back on renewal retention rates", "ceo"),
        ("Present cyber incident root-cause analysis", "cio"),
        ("Update the risk appetite statement for new KRIs", "cro"),
        ("Present actuarial peer-review findings", "actuary"),
        ("Close out prior-year audit findings", "auditor"),
        ("Benchmark director fees against peers", "cosec"),
        ("Submit revised AML/CFT policy for approval", "compliance"),
        ("Complete the IRA Uganda accreditation renewal", "compliance"),
        ("Propose reinsurer security panel changes", "ceo"),
    ]

    def _actions(self, m: Meeting):
        days_ago = (self.today - m.starts_at.date()).days
        items = list(m.agenda_items.exclude(item_type="PROCEDURAL"))
        n = 3 if m.board.kind == "MAIN_BOARD" else 2
        for i in range(n):
            title, owner = self.ACTIONS[(len(self.meetings) * 3 + i) % len(self.ACTIONS)]
            due = m.starts_at.date() + timedelta(days=30 + 15 * i)
            if days_ago > 150:
                status = "DONE" if i != 2 else "CANCELLED"
            elif due < self.today:
                status = ["DONE", "OVERDUE", "IN_PROGRESS"][i % 3]
            else:
                status = ["OPEN", "IN_PROGRESS", "OPEN"][i % 3]
            ActionItem.objects.create(
                meeting=m, agenda_item=items[i % len(items)] if items else None, title=title, owner=self.u(owner),
                due_date=due, status=status, created_by=self.u("cosec"),
                description=f"Arising from {m.reference}. Owner to report to the next meeting.",
                completed_at=self.at(min(-1, (due - self.today).days)) if status == "DONE" else None,
                update_note={"DONE": "Completed and reported.", "IN_PROGRESS": "Draft prepared; under management review.",
                             "OVERDUE": "Awaiting third-party input.", "CANCELLED": "Superseded by board decision."}.get(status, ""),
            )

    # ------------------------------------------------------------------ documents

    def _pdf(self, title: str, subtitle: str, pages: int = 2) -> bytes:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas

        buf = io.BytesIO()
        c = canvas.Canvas(buf, pagesize=A4)
        w, h = A4
        for p in range(pages):
            c.setFont("Helvetica-Bold", 18)
            c.drawString(60, h - 80, title[:70])
            c.setFont("Helvetica", 11)
            c.drawString(60, h - 102, subtitle[:95])
            c.drawString(60, h - 118, "Demo Group Holdings Ltd - DEMO DATA, NOT A REAL BOARD PAPER")
            c.line(60, h - 128, w - 60, h - 128)
            y = h - 160
            for para in range(12):
                c.drawString(60, y, f"{p + 1}.{para + 1}  Lorem ipsum dolor sit amet, consectetur adipiscing elit, "
                                    f"sed do eiusmod tempor.")
                y -= 22
            c.setFont("Helvetica-Oblique", 9)
            c.drawString(60, 40, f"Page {p + 1} of {pages}")
            c.showPage()
        c.save()
        return buf.getvalue()

    def _put(self, key: str, data: bytes):
        if not self.upload or self.upload_failed:
            return
        try:
            from apps.documents import storage

            if not getattr(self, "_bucket_ok", False):
                import boto3
                from botocore.config import Config

                # fail in seconds, not minutes, when MinIO is not running
                client = boto3.client(
                    "s3", endpoint_url=settings.STORAGE_ENDPOINT_URL, region_name=settings.STORAGE_REGION,
                    aws_access_key_id=settings.STORAGE_ACCESS_KEY, aws_secret_access_key=settings.STORAGE_SECRET_KEY,
                    config=Config(signature_version="s3v4", connect_timeout=2, read_timeout=5,
                                  retries={"max_attempts": 1}))
                try:
                    client.head_bucket(Bucket=settings.STORAGE_BUCKET)
                except Exception:  # noqa: BLE001
                    client.create_bucket(Bucket=settings.STORAGE_BUCKET)
                self._bucket_ok = True
            storage.put_bytes(key, data, "application/pdf")
        except Exception as exc:  # noqa: BLE001 - storage is optional for a demo
            self.upload_failed = True
            self.stdout.write(self.style.WARNING(
                f"    object storage unreachable ({exc.__class__.__name__}); papers are recorded but their PDFs "
                f"were not uploaded. Start MinIO and run `make reseed` to get viewable papers."))

    def doc(self, title, doc_type, board=None, folder=None, meeting=None, agenda_item=None, author="cosec",
            classification="CONFIDENTIAL", versions=1, **kw) -> Document:
        from apps.documents.storage import new_key

        d = Document.objects.create(title=title, doc_type=doc_type, board=board, folder=folder, meeting=meeting,
                                    agenda_item=agenda_item, classification=classification, author=self.u(author),
                                    created_by=self.u("cosec"), **kw)
        v = None
        for n in range(1, versions + 1):
            pages = random.randint(2, 6)
            data = self._pdf(title, f"Version {n} - {Document.DocType(doc_type).label}", pages)
            name = "".join(c if c.isalnum() else "-" for c in title).strip("-")[:80] + ".pdf"
            key = new_key("documents", name)
            self._put(key, data)
            v = DocumentVersion.objects.create(
                document=d, version_number=n, file_key=key, file_name=name, mime_type="application/pdf",
                size_bytes=len(data), sha256=hashlib.sha256(data).hexdigest(), page_count=pages,
                change_note="Initial upload" if n == 1 else "Updated after committee comments", created_by=self.u(author))
        d.current_version = v
        d.save(update_fields=["current_version"])
        return d

    def seed_documents(self):
        lib = Folder.objects.create(name="Governance library", classification="INTERNAL", created_by=self.u("cosec"))
        charters = Folder.objects.create(name="Charters & terms of reference", parent=lib, classification="INTERNAL")
        policies = Folder.objects.create(name="Policies", parent=lib, classification="INTERNAL")
        induction = Folder.objects.create(name="Director induction", parent=lib, classification="INTERNAL")
        fin = Folder.objects.create(name="Financial reports", board=self.main, classification="CONFIDENTIAL")
        act = Folder.objects.create(name="Risk & capital reports", board=self.main, classification="CONFIDENTIAL")
        treaties = Folder.objects.create(name="Reinsurance placements", board=self.plc, classification="CONFIDENTIAL")
        Folder.objects.create(name="Audit reports", board=self.arc, classification="RESTRICTED")

        year = self.today.year
        self.library = {
            "charter": self.doc("Group Board Charter", "CHARTER", folder=charters, classification="INTERNAL",
                                allow_download=True, watermark=False),
            "arc_tor": self.doc("ARC Terms of Reference", "CHARTER", folder=charters, classification="INTERNAL",
                                allow_download=True),
            "code": self.doc("Code of Conduct & Ethics", "POLICY", folder=policies, classification="INTERNAL",
                             allow_download=True, versions=2),
            "aml": self.doc("AML/CFT Policy (draft revision)", "POLICY", folder=policies, author="compliance", versions=2),
            "invest_pol": self.doc("Investment Policy Statement", "POLICY", folder=policies, author="cfo"),
            "induction": self.doc("Director Induction Pack", "INDUCTION", folder=induction, classification="INTERNAL",
                                  allow_download=True),
            "annual": self.doc(f"Annual Report & Audited Financial Statements {year - 1}", "FINANCIAL_STATEMENT",
                               board=self.main, folder=fin, author="cfo", legal_hold=True),
            "mgmt_q3": self.doc(f"Q3 {year} Management Accounts", "FINANCIAL_STATEMENT", board=self.main, folder=fin,
                                author="cfo", retention_until=self.today + timedelta(days=365 * 7)),
            "valuation": self.doc(f"Actuarial services quality review {year - 1}", "ACTUARIAL_REPORT", board=self.main,
                                  folder=act, author="actuary"),
            "capital_rpt": self.doc(f"Licence conditions and regulatory capital report {year}", "RISK_REPORT",
                                    board=self.main, folder=act, author="cro", versions=3, classification="RESTRICTED"),
            "cat_slip": self.doc(f"Demo Client Insurance property cat XoL {year} - placement slip", "REINSURANCE_TREATY",
                                 board=self.plc, folder=treaties, author="ceo"),
            "ri_2027": self.doc(f"Placements {year + 1} - renewal season proposal", "REINSURANCE_TREATY",
                                board=self.main, author="ceo", classification="RESTRICTED"),
            "ia_report": self.doc("Internal audit report - client money handling", "AUDIT_REPORT", board=self.arc,
                                  author="auditor", classification="RESTRICTED"),
        }

        # papers for every meeting whose pack exists (published or past)
        for key, m in self.meetings.items():
            # ib_q4 has papers but no published pack: only its chair and secretary can see them yet
            if not m.pack_published_at and key != "ib_q4":
                continue
            papers = []
            for item in m.agenda_items.exclude(item_type="PROCEDURAL").order_by("order"):
                dtype = "RISK_REPORT" if "risk" in item.title.lower() or "capital" in item.title.lower() else \
                    "FINANCIAL_STATEMENT" if "accounts" in item.title.lower() else \
                    "AUDIT_REPORT" if "audit" in item.title.lower() else "BOARD_PAPER"
                papers.append(self.doc(f"{m.reference} {item.number} - {item.title}", dtype, board=m.board, meeting=m,
                                       agenda_item=item, author=self._presenter_key(item),
                                       classification="RESTRICTED" if item.is_confidential else "CONFIDENTIAL"))
            if m.pack_published_at:
                self.doc(f"{m.reference} - Consolidated board pack", "BOARD_PACK", board=m.board, meeting=m)
            if m.status == "MINUTES_APPROVED" and m.board == self.main:
                self.doc(f"{m.reference} - Signed minutes", "MINUTES", board=m.board, meeting=m,
                         classification="RESTRICTED", retention_until=None)
            if key == "brd_q4":
                self.q4_papers = papers

        # read receipts on the upcoming board pack, and a couple of annotations
        readers = ["chair", "vicechair", "director1", "director3", "ceo"]
        for i, d in enumerate(getattr(self, "q4_papers", [])):
            for r in readers[: max(1, len(readers) - i)]:
                DocumentAccessLog.objects.create(document=d, version=d.current_version, user=self.u(r), action="VIEW")
        if getattr(self, "q4_papers", None):
            v = self.q4_papers[2].current_version
            Annotation.objects.create(version=v, user=self.u("director1"), page=1, note="Ask CFO about the debtor ageing trend.",
                                      highlighted_text="commission debtors over 90 days")
            Annotation.objects.create(version=v, user=self.u("chair"), page=2, shared_with_board=True,
                                      note="Please come prepared to discuss capital headroom over the IRA minimum.")
        DocumentAccessLog.objects.create(document=self.library["annual"], version=self.library["annual"].current_version,
                                         user=self.u("director2"), action="DOWNLOAD")

    def _presenter_key(self, item: AgendaItem) -> str:
        if item.presenter:
            return item.presenter.email.split("@")[0]
        return "cosec"

    # ------------------------------------------------------------------ resolutions

    def _vote(self, r: Resolution, key: str, choice: str, when: datetime, comment: str = ""):
        v = Vote.objects.create(resolution=r, voter=self.u(key), choice=choice, comment=comment, receipt_hash="pending")
        Vote.objects.filter(pk=v.pk).update(cast_at=when)
        v.refresh_from_db()
        v.receipt_hash = v.make_receipt()
        v.save(update_fields=["receipt_hash"])

    def seed_resolutions(self):
        M, year = self.meetings, self.today.year
        sec = self.u("cosec")
        voters = ["chair", "vicechair", "director1", "director2", "director3", "director4", "director5", "ceo"]

        def res(ref, title, body, board, category, rtype="ORDINARY", method="ELECTRONIC", status="PASSED",
                meeting=None, item_kw=None, votes=(), opens=-10, closes=0, secret=False, docs=(), note=""):
            item = meeting.agenda_items.filter(title__icontains=item_kw).first() if meeting and item_kw else None
            opens_at = meeting.starts_at if meeting and method == "IN_MEETING" else self.at(opens, 8)
            closes_at = opens_at + timedelta(hours=3) if method == "IN_MEETING" else self.at(closes, 17)
            r = Resolution.objects.create(
                board=board, meeting=meeting, agenda_item=item, reference=ref, title=title, body=body,
                category=category, resolution_type=rtype, method=method, status=status, secret_ballot=secret,
                opens_at=None if status == "DRAFT" else opens_at, closes_at=None if status == "DRAFT" else closes_at,
                closed_at=closes_at if status in {"PASSED", "FAILED", "WITHDRAWN"} else None,
                outcome_note=note, created_by=sec)
            r.supporting_documents.set(docs)
            if status == "OPEN":
                snapshot_eligible_voters(r)  # taken at opening (M06): the tally uses this list
            for i, (key, choice) in enumerate(votes):
                self._vote(r, key, choice, opens_at + timedelta(hours=1 + i), "See my note in the paper." if choice == "AGAINST" else "")
            return r

        all_for = [(k, "FOR") for k in voters]
        L = self.library
        res(f"RES/BRD/{year}/001", f"Approval of {year - 1} audited financial statements and final dividend",
            f"THAT the audited financial statements for the year ended 31 December {year - 1} be approved and a final "
            f"dividend of KES 1.20 per share be recommended to shareholders.", self.main, "FINANCIAL",
            method="IN_MEETING", meeting=M["brd_q1"], item_kw="accounts", votes=[v for v in all_for if v[0] != "director3"],
            docs=[L["annual"]], note="Carried unanimously by members present.")
        res(f"RES/BRD/{year}/004", f"Risk appetite statement {year}",
            "THAT the Board approves the revised risk appetite statement, including the new cyber and climate KRIs.",
            self.main, "RISK", method="IN_MEETING", meeting=M["brd_q2"], item_kw="Risk report",
            votes=[v for v in all_for if v[0] != "director3"])
        res(f"RES/BRD/{year}/007", "Appointment of Catherine Wambui as Independent Non-Executive Director",
            "THAT Catherine Wambui be appointed as an Independent Non-Executive Director with effect from the date of "
            "regulatory approval.", self.main, "APPOINTMENT", rtype="SPECIAL", method="IN_MEETING", meeting=M["brd_sp"],
            item_kw="Appointment", votes=[v for v in all_for if v[0] != "director3"])
        self.ips_resolution = res(f"RES/BRD/{year}/009", "Revised Investment Policy Statement",
            "THAT the revised Investment Policy Statement, raising the offshore allocation limit to 15%, be approved.",
            self.main, "INVESTMENT", method="CIRCULAR", opens=-60, closes=-50, votes=all_for, docs=[L["invest_pol"]])
        res(f"RES/BRD/{year}/010", "Disposal of Westlands property",
            "THAT the Board approves the sale of the Westlands investment property.", self.main, "INVESTMENT",
            status="WITHDRAWN", opens=-40, closes=-33, note="Withdrawn by management pending a fresh valuation.")
        res(f"RES/BRD/{year}/011", "Acquisition of a 20% stake in an insurtech start-up",
            "THAT the Group acquires a 20% minority stake in InsureTech Demo Ltd for KES 450 million.",
            self.main, "GENERAL", rtype="SPECIAL", status="FAILED", opens=-30, closes=-23,
            votes=[("chair", "FOR"), ("vicechair", "AGAINST"), ("director1", "AGAINST"), ("director2", "FOR"),
                   ("director3", "ABSTAIN"), ("director4", "AGAINST"), ("director5", "FOR"), ("ceo", "FOR")],
            note="Did not reach the 75% special-resolution threshold.")
        self.ri_resolution = res(
            f"RES/BRD/{year}/012", f"{year + 1} catastrophe placement for Demo Client Insurance",
            f"THAT the Board approves the placement of the {year + 1} property catastrophe programme for Demo Client "
            f"Insurance Ltd on the terms set out in the proposal, subject to the reinsurer security standard.",
            self.main, "REINSURANCE",
            status="OPEN", opens=-2, closes=5, docs=[L["ri_2027"], L["cat_slip"]],
            votes=[("chair", "FOR"), ("director1", "FOR"), ("director4", "FOR"), ("ceo", "FOR")])
        res(f"RES/BRD/{year}/013", "Revised AML/CFT policy",
            "THAT the revised AML/CFT policy, aligned to the latest FRC guidance, be approved.",
            self.main, "POLICY", rtype="UNANIMOUS", method="CIRCULAR", status="OPEN", opens=-1, closes=9,
            docs=[L["aml"]], votes=[("vicechair", "FOR"), ("director3", "FOR")])
        res(f"RES/BRD/{year}/014", "Appointment of an external board evaluation facilitator",
            "THAT the firm recommended by the Nominations Committee be appointed to facilitate the next board evaluation.",
            self.main, "APPOINTMENT", status="OPEN", secret=True, opens=-3, closes=4,
            votes=[("chair", "FOR"), ("director2", "AGAINST"), ("director5", "FOR")])
        res(f"RES/BRD/{year}/015", f"Submission of the {year} broker annual returns to IRA",
            f"THAT the {year} annual returns of the insurance and reinsurance brokers be approved for submission to "
            f"the Insurance Regulatory Authority.",
            self.main, "REGULATORY", status="DRAFT", meeting=M["brd_q4"], item_kw="Licence", docs=[L["capital_rpt"]])
        res(f"RES/ARC/{year}/003", f"Internal audit plan {year + 1}",
            f"THAT the risk-based internal audit plan for {year + 1} be approved.", self.arc, "GENERAL",
            method="IN_MEETING", meeting=M["arc_q4"], item_kw="audit plan",
            votes=[("director1", "FOR"), ("director2", "FOR"), ("director4", "FOR")])
        res(f"RES/PLC/{year}/002", "Placement with a reinsurer below the security standard - marine cargo",
            "THAT 10% of Demo Client Insurance's marine cargo treaty may be placed with a reinsurer rated below A- "
            "as an exception to the reinsurer security standard.",
            self.plc, "REINSURANCE", status="OPEN", opens=-1, closes=6, votes=[("director2", "FOR")])

    # ------------------------------------------------------------------ compliance

    def seed_compliance(self):
        t, sec = self.today, self.u("cosec")
        obligations = [
            (self.ib, "IRA", "Quarterly broker returns (Q3)", "QUARTERLY", -40, "SUBMITTED", "compliance"),
            (self.ib, "IRA", "Quarterly broker returns (Q4)", "QUARTERLY", 20, "IN_PROGRESS", "compliance"),
            (self.ib, "IRA", "Audited accounts and annual broker return", "ANNUAL", 45, "UPCOMING", "cfo"),
            (self.ib, "IRA", "Broker licence renewal", "ANNUAL", -120, "SUBMITTED", "compliance"),
            (self.rb, "IRA", "Reinsurance broker annual return", "ANNUAL", 30, "UPCOMING", "ceo"),
            (self.rb, "IRA Uganda", "Annual accreditation as a foreign reinsurance broker", "ANNUAL", 10, "IN_PROGRESS", "compliance"),
            (self.act_co, "KRA", "Corporation tax instalment", "QUARTERLY", -5, "OVERDUE", "cfo"),
            (self.inv_co, "CMA", "Annual corporate governance compliance report", "ANNUAL", 75, "UPCOMING", "cosec"),
            (self.inv_co, "CMA", "Monthly returns", "MONTHLY", 6, "UPCOMING", "cfo"),
            (self.hold, "KRA", "Corporation tax instalment", "QUARTERLY", 14, "UPCOMING", "cfo"),
            (self.hold, "ODPC", "Data controller registration renewal", "ANNUAL", -2, "OVERDUE", "cio"),
            (self.tech, "ODPC", "Data processor registration", "ANNUAL", -200, "WAIVED", "cio"),
            (self.hold, "FRC", "Annual AML/CFT compliance report", "ANNUAL", -60, "SUBMITTED", "compliance"),
        ]
        for ent, reg, title, freq, days, status, owner in obligations:
            RegulatoryObligation.objects.create(
                entity=ent, regulator=reg, title=title, frequency=freq, due_date=t + timedelta(days=days),
                status=status, owner=self.u(owner), oversight_board=self.arc,
                submitted_on=t + timedelta(days=days - 3) if status == "SUBMITTED" else None,
                # Submitted, awaiting a company secretary's evidence check (MC10).
                submitted_by=self.u(owner) if status == "SUBMITTED" else None,
                evidence_note=f"{reg} portal acknowledgement ACK-{abs(days):04d}" if status == "SUBMITTED" else "",
                legal_reference={"IRA": "Insurance Act (Cap. 487)", "CMA": "Capital Markets Act (Cap. 485A)"}.get(reg, ""),
                penalty_note="Late filing penalty applies after the due date." if status == "OVERDUE" else "",
                created_by=sec)

        L = self.library
        policies = [
            ("GOV-001", "Board Charter", "APPROVED", -200, 165, True, "cosec", L["charter"], "3.1"),
            ("GOV-002", "Code of Conduct & Ethics", "APPROVED", -330, 30, True, "cosec", L["code"], "2.0"),
            ("GOV-003", "Conflicts of Interest Policy", "APPROVED", -150, 215, True, "cosec", None, "1.4"),
            ("RSK-001", "Enterprise Risk Management Framework", "APPROVED", -175, 190, False, "cro", None, "4.0"),
            ("RSK-002", "Reinsurer Security Standard", "UNDER_REVIEW", -380, -15, False, "ceo", None, "2.2"),
            ("CMP-001", "AML/CFT Policy", "UNDER_REVIEW", -400, -35, True, "compliance", L["aml"], "3.0"),
            ("FIN-001", "Investment Policy Statement", "APPROVED", -55, 310, False, "cfo", L["invest_pol"], "5.0"),
            ("ICT-001", "Information Security Policy", "APPROVED", -90, 275, True, "cio", None, "2.3"),
            ("ICT-002", "Data Protection & Privacy Policy", "DRAFT", None, None, False, "cio", None, "1.0"),
            ("HR-001", "Whistleblowing Policy", "APPROVED", -500, -135, True, "cosec", None, "1.1"),
            ("FIN-002", "Dividend Policy (2019)", "RETIRED", -1500, None, False, "cfo", None, "1.0"),
        ]
        directors = ["chair", "vicechair", "director1", "director2", "director3", "director4", "director5", "director6", "ceo"]
        for code, title, status, appr, review, attest, owner, doc, ver in policies:
            p = Policy.objects.create(
                entity=self.hold, code=code, title=title, status=status, version=ver, owner=self.u(owner),
                approving_board=self.main, requires_attestation=attest, document=doc,
                approved_on=t + timedelta(days=appr) if appr is not None else None,
                next_review_on=t + timedelta(days=review) if review is not None else None, created_by=sec)
            if code == "FIN-001":
                # MC14: board approval linked to the passed circular resolution, recorded by the company secretary.
                Policy.objects.filter(pk=p.pk).update(
                    approving_resolution=self.ips_resolution, approval_proposed_by=self.u("cfo"),
                    approval_proposed_at=self.at(appr - 3), board_approved_by=sec, board_approved_at=self.at(appr))
            if attest and status == "APPROVED":
                for k in directors[: 4 + len(code) % 5]:
                    PolicyAttestation.objects.create(policy=p, user=self.u(k), policy_version=ver)

        # conflicts: annual declarations plus an item-specific recusal on the reinsurance renewal
        year = t.year
        annual = {
            "chair": ("DIRECTORSHIP", "Kenya Manufacturers Association", "Board member (unpaid)."),
            "vicechair": ("OTHER", "", "Nothing to declare."),
            "director1": ("DIRECTORSHIP", "Demo Bank PLC", "Independent director; the bank is a client of the insurance broker."),
            "director2": ("FINANCIAL", "Equity holdings", "Holds 0.4% of the listed holding company."),
            "director3": ("OTHER", "", "Nothing to declare."),
            "director4": ("RELATED_PARTY", "Kiprono & Associates Advocates", "Spouse is a partner at a panel law firm."),
            "director5": ("CLIENT_OR_INTERMEDIARY", "East Africa Re Brokers Ltd", "Shareholder and former director of a competing reinsurance broker."),
            "director6": ("OTHER", "", "Nothing to declare."),
        }
        for k, (nature, cp, desc) in annual.items():
            ConflictDeclaration.objects.create(
                user=self.u(k), board=self.main, kind="ANNUAL", nature=nature, counterparty=cp, description=desc,
                period_year=year, status="NOTED" if cp else "CLEARED", reviewed_by=self.u("chair") if k != "chair" else self.u("vicechair"),
                reviewed_at=self.at(-300), created_by=self.u(k))
        ri_item = self.meetings["brd_q4"].agenda_items.filter(title__icontains="Reinsurance").first()
        if ri_item:
            ConflictDeclaration.objects.create(
                user=self.u("director5"), board=self.main, agenda_item=ri_item, kind="AGENDA_ITEM",
                nature="CLIENT_OR_INTERMEDIARY", counterparty="East Africa Re Brokers Ltd", status="RECUSED",
                description="The broker is proposed as co-placing broker on the renewal.",
                reviewed_by=self.u("chair"), reviewed_at=self.at(-1), created_by=self.u("director5"))
            ri_item.recused_users.add(self.u("director5"))
        ConflictDeclaration.objects.create(
            user=self.u("director1"), board=self.arc, kind="AD_HOC", nature="DIRECTORSHIP", counterparty="Demo Bank PLC",
            description="Demo Bank is tendering for the group's custody mandate.", status="DECLARED", created_by=self.u("director1"))

        gifts = [
            ("chair", "RECEIVED", "Lead Reinsurer (demo)", "Dinner at renewal meetings, Nairobi", "18500", -40, True),
            ("ceo", "RECEIVED", "Global Re Brokers", "Conference ticket - Monte Carlo Rendez-Vous", "420000", -90, False),
            ("director2", "RECEIVED", "Demo Bank PLC", "Hamper", "7500", -15, None),  # awaiting decision (MC11)
            ("ceo", "GIVEN", "IRA delegation", "Branded notebooks", "3000", -60, True),
            ("cfo", "RECEIVED", "Asset manager pitch", "Golf day", "25000", -120, True),
        ]
        for k, direction, cp, desc, val, days, accepted in gifts:
            GiftRegisterEntry.objects.create(user=self.u(k), direction=direction, counterparty=cp, description=desc,
                                             value=Decimal(val), date=t + timedelta(days=days), accepted=accepted,
                                             approved_by=None if accepted is None else self.u("cosec"),
                                             decided_at=None if accepted is None else self.at(days + 2),
                                             created_by=self.u(k))

        courses = [
            ("Insurance intermediaries regulation", "College of Insurance", "Regulation", "6"), ("Cyber risk oversight", "Kenya Bankers Association", "Cyber", "4"),
            ("AML/CFT for board members", "FRC Kenya", "AML/CFT", "3"), ("Climate risk in insurance", "UNEP FI", "ESG", "5"),
            ("Corporate governance (CGP)", "Institute of Directors Kenya", "Governance", "16"),
            ("Reinsurance broking fundamentals", "College of Insurance", "Reinsurance", "8"),
        ]
        for i, k in enumerate(directors):
            for j in range(1 + i % 3):
                title, prov, topic, hrs = courses[(i + j) % len(courses)]
                # MC12: the director records it; the company secretary verifies (only the first is verified).
                done_on = t - timedelta(days=30 + 70 * j + 11 * i)
                TrainingRecord.objects.create(user=self.u(k), title=title, provider=prov, topic=topic, hours=Decimal(hrs),
                                              completed_on=done_on, verified=j == 0, created_by=self.u(k),
                                              submitted_at=self.at(-(t - done_on).days + 2),
                                              verified_by=self.u("cosec") if j == 0 else None,
                                              verified_at=self.at(-20) if j == 0 else None)

        fp = [
            ("chair", self.hold, "APPROVED"), ("vicechair", self.hold, "APPROVED"), ("director1", self.hold, "APPROVED"),
            ("director2", self.rb, "APPROVED"), ("director3", self.hold, "SUBMITTED"), ("director4", self.ib, "APPROVED"),
            ("director5", self.inv_co, "EXPIRED"), ("director6", self.rb, "PENDING"), ("ceo", self.ib, "APPROVED"),
            ("cro", self.ib, "APPROVED"),
        ]
        for k, ent, status in fp:
            FitAndProperAssessment.objects.create(
                user=self.u(k), entity=ent, regulator=ent.regulator.replace(" Kenya", "") or "IRA", status=status,
                submitted_on=t - timedelta(days=60 if status == "SUBMITTED" else 400) if status != "PENDING" else None,
                approved_on=t - timedelta(days=360) if status == "APPROVED" else None,
                next_due_on=t + timedelta(days=-20 if status == "EXPIRED" else 20 if k == "director4" else 5 * 73),
                notes={"SUBMITTED": "Awaiting IRA approval.", "EXPIRED": "Renewal documents requested from director.",
                       "PENDING": "Police clearance outstanding."}.get(status, ""), created_by=self.u("cosec"))

    # ------------------------------------------------------------------ risk

    def seed_risk(self):
        t = self.today
        risks = [
            (self.ib, "PI-01", "Professional indemnity claim from a placement error", "PROFESSIONAL_LIABILITY", 3, 4, 2, 3, "ceo", "OPEN"),
            (self.ib, "CM-01", "Late premium remittance breaching client-money rules", "CLIENT_MONEY", 4, 4, 3, 3, "cfo", "OPEN"),
            (self.ib, "CR-01", "Premium and commission debtor build-up", "CREDIT", 4, 3, 3, 3, "cfo", "OPEN"),
            (self.ib, "FR-01", "Fraudulent policy documents and premium diversion", "AML_CFT", 3, 4, 2, 3, "compliance", "OPEN"),
            (self.rb, "SEC-01", "Reinsurer default or downgrade on placed programmes", "COUNTERPARTY", 2, 5, 2, 3, "ceo", "MONITORING"),
            (self.rb, "PI-02", "Contract wording gap on a catastrophe programme", "PROFESSIONAL_LIABILITY", 3, 5, 2, 4, "ceo", "OPEN"),
            (self.rb, "MK-02", "Reinsurance capacity shortfall at 1 January renewals", "MARKET", 4, 4, 3, 4, "ceo", "OPEN"),
            (self.rb, "CMP-02", "IRA Uganda accreditation lapse", "COMPLIANCE", 3, 4, 2, 4, "compliance", "OPEN"),
            (self.act_co, "OP-02", "Key-person dependency on qualified actuaries", "OPERATIONAL", 3, 4, 2, 3, "actuary", "OPEN"),
            (self.act_co, "PI-03", "Error in a client actuarial report", "PROFESSIONAL_LIABILITY", 2, 4, 2, 3, "actuary", "MONITORING"),
            (self.inv_co, "MK-01", "Fall in assets under management after a market correction", "MARKET", 3, 4, 3, 3, "cfo", "OPEN"),
            (self.inv_co, "LQ-01", "Liquid capital below the CMA requirement", "LIQUIDITY", 2, 4, 1, 3, "cfo", "MONITORING"),
            (self.tech, "CY-03", "Outage of the group platform hosting client data", "CYBER", 3, 4, 2, 3, "cio", "OPEN"),
            (self.hold, "CY-01", "Ransomware on the core broking system", "CYBER", 4, 5, 3, 4, "cio", "OPEN"),
            (self.hold, "CY-02", "Personal data breach (ODPC)", "CYBER", 3, 4, 2, 3, "cio", "OPEN"),
            (self.hold, "CMP-01", "Late regulatory returns", "COMPLIANCE", 3, 3, 1, 3, "compliance", "MONITORING"),
            (self.hold, "ST-01", "Disruption by digital insurance distribution platforms", "STRATEGIC", 3, 4, 3, 3, "ceo", "OPEN"),
            (self.hold, "RP-01", "Reputational damage from claims-advocacy complaints", "REPUTATIONAL", 3, 3, 2, 2, "ceo", "OPEN"),
            (self.hold, "ESG-01", "Transition risk in client and investment portfolios", "CLIMATE_ESG", 2, 4, 2, 3, "cfo", "OPEN"),
            (self.hold, "OP-01", "Key-person dependency in the placement team", "OPERATIONAL", 3, 3, 2, 2, "ceo", "CLOSED"),
        ]
        by_code = {}
        for ent, code, title, cat, il, ii, rl, ri, owner, status in risks:
            by_code[code] = Risk.objects.create(
                entity=ent, code=code, title=title, category=cat, owner=self.u(owner),
                inherent_likelihood=il, inherent_impact=ii, residual_likelihood=rl, residual_impact=ri,
                appetite="AVERSE" if cat in {"COMPLIANCE", "AML_CFT"} else "OPEN" if cat == "STRATEGIC" else "CAUTIOUS",
                treatment="TRANSFER" if cat == "PROFESSIONAL_LIABILITY" else "REDUCE",
                controls="Documented controls tested by internal audit; monitored monthly by the risk committee.",
                description=f"{title}. Assessed under the group risk management framework.",
                status=status, last_reviewed_on=t - timedelta(days=random.randint(10, 80)),
                next_review_on=t + timedelta(days=random.randint(-10, 90)), created_by=self.u("cro"))

        quarters = self.quarter_ends(6)
        kris = [
            ("CM-01", "Premiums remitted late to insurers", "%", "5", "10", "HIGHER_IS_WORSE", [3, 4, 6, 7, 8, 11]),
            ("CR-01", "Commission debtors > 90 days", "KES m", "120", "200", "HIGHER_IS_WORSE", [80, 95, 130, 150, 170, 210]),
            ("SEC-01", "Share placed with reinsurers rated below A-", "%", "10", "20", "HIGHER_IS_WORSE", [6, 7, 9, 12, 14, 16]),
            ("CY-01", "Critical patches overdue", "count", "5", "10", "HIGHER_IS_WORSE", [12, 9, 7, 4, 3, 2]),
            ("LQ-01", "Liquid capital as % of the CMA requirement", "%", "130", "110", "LOWER_IS_WORSE", [165, 158, 149, 140, 132, 126]),
            ("MK-02", "Renewal capacity secured", "%", "90", "75", "LOWER_IS_WORSE", [100, 100, 100, 95, 88, 82]),
            ("CMP-01", "Returns filed late (rolling 12m)", "count", "1", "3", "HIGHER_IS_WORSE", [0, 0, 1, 1, 2, 2]),
            ("FR-01", "Suspected fraudulent documents referred", "count", "15", "25", "HIGHER_IS_WORSE", [6, 8, 11, 14, 13, 12]),
        ]
        for code, name, unit, amber, red, direction, values in kris:
            k = KeyRiskIndicator.objects.create(risk=by_code[code], name=name, unit=unit, amber_threshold=Decimal(amber),
                                                red_threshold=Decimal(red), direction=direction, created_by=self.u("cro"))
            for q, v in zip(quarters, values):
                # MC13: recorded by the CRO, confirmed by the CFO; the latest quarter stays draft.
                recorded = self._recorded_at(q)
                latest = q == quarters[-1]
                KriReading.objects.create(kri=k, period_end=q, value=Decimal(v),
                                          commentary="Breach escalated to ARC." if k.rag(Decimal(v)) == "RED" else "",
                                          recorded_by=self.u("cro"), recorded_at=recorded,
                                          confirmed_by=None if latest else self.u("cfo"),
                                          confirmed_at=None if latest else recorded + timedelta(days=3))

        quarters = self.quarter_ends(8)
        # Demo figures only. The real measure and minimum for each entity are set under decision D1.
        capital = {  # entity: (measure, [(available, required) in KES m])
            self.ib: ("IRA minimum capital (insurance broker)",
                      [(140, 50), (146, 50), (151, 50), (149, 50), (155, 50), (160, 50), (158, 50), (165, 50)]),
            self.rb: ("IRA minimum capital (reinsurance broker)",
                      [(210, 100), (205, 100), (198, 100), (190, 100), (182, 100), (176, 100), (171, 100), (168, 100)]),
            self.inv_co: ("CMA liquid capital requirement",
                          [(62, 40), (60, 40), (58, 40), (56, 40), (53, 40), (52, 40), (51, 40), (50, 40)]),
        }
        for ent, (measure, series) in capital.items():
            for q, (avail, req) in zip(quarters, series):
                # MC13: recorded by the CFO, confirmed by the CRO; one draft (latest quarter, investments).
                recorded = self._recorded_at(q)
                draft = ent == self.inv_co and q == quarters[-1]
                CapitalPosition.objects.create(
                    recorded_by=self.u("cfo"), recorded_at=recorded,
                    confirmed_by=None if draft else self.u("cro"),
                    confirmed_at=None if draft else recorded + timedelta(days=3),
                    entity=ent, period_end=q, measure=measure, currency=ent.reporting_currency,
                    available_capital=Decimal(avail) * 10**6, required_capital=Decimal(req) * 10**6,
                    commentary="Headroom below the board's internal trigger of 130%." if avail / req < 1.3 else "",
                    created_by=self.u("cfo"))

        y = t.year
        jan1, dec31 = date(y, 1, 1), date(y, 12, 31)
        clients = ["Demo Client Insurance Ltd", "Demo Mutual Assurance Ltd", "Demo Health Insurer Ltd"]
        placements = [  # client, name, type, line, inception, expiry, retention, limit, status, rating
            (0, "Fire & Engineering Surplus", "SURPLUS", "Fire & engineering", jan1, dec31, "50000000", "1500000000", "BOUND", "A-"),
            (0, "Property Cat XoL", "CAT_XOL", "Property", jan1, dec31, "100000000", "2000000000", "BOUND", "A"),
            (0, "Motor XoL per risk", "XOL_PER_RISK", "Motor", jan1, dec31, "20000000", "300000000", "BOUND", "A-"),
            (0, "Marine Cargo Quota Share", "QUOTA_SHARE", "Marine", date(y, 4, 1), date(y + 1, 3, 31), None, "800000000", "BOUND", "A"),
            (1, "Group Life Quota Share", "QUOTA_SHARE", "Group life", jan1, dec31, None, "500000000", "BOUND", "AA-"),
            (2, "Medical Stop Loss", "STOP_LOSS", "Medical", jan1, dec31, None, "1000000000", "BOUND", "A+"),
            (0, "Property Cat XoL (prior year)", "CAT_XOL", "Property", date(y - 1, 1, 1), date(y - 1, 12, 31), "90000000", "1800000000", "EXPIRED", "A"),
            (0, f"Property Cat XoL {y + 1}", "CAT_XOL", "Property", date(y + 1, 1, 1), date(y + 1, 12, 31), "100000000", "2400000000", "PROPOSED", "A"),
            (0, f"Fire & Engineering Surplus {y + 1}", "SURPLUS", "Fire & engineering", date(y + 1, 1, 1), date(y + 1, 12, 31), "60000000", "1800000000", "PROPOSED", "A-"),
            (2, "Facultative - hospital group property", "FACULTATIVE", "Property", date(y, 7, 1), date(y + 1, 6, 30), None, "600000000", "BOUND", "A"),
        ]
        for c, name, ptype, lob, inc, exp, ret, lim, status, rating in placements:
            ReinsurancePlacement.objects.create(
                entity=self.rb, client=clients[c],
                name=name if str(y) in name or str(y - 1) in name or "prior" in name else f"{name} {y}",
                placement_type=ptype, line_of_business=lob, inception_date=inc, expiry_date=exp,
                retention=Decimal(ret) if ret else None, limit=Decimal(lim) if lim else None,
                premium=Decimal(lim) * Decimal("0.035") if lim else None,
                lead_reinsurer="Lead Reinsurer (demo)", lead_security_rating=f"AM Best {rating}",
                placed_percent=Decimal("85") if status == "PROPOSED" else Decimal("100"), status=status,
                approving_resolution=self.ri_resolution if status == "PROPOSED" else None,
                contract=self.library["cat_slip"] if ptype == "CAT_XOL" and status == "BOUND" else None,
                created_by=self.u("ceo"))

    def _recorded_at(self, period_end: date) -> datetime:
        """Figures are recorded about two weeks after the period closes, never in the future."""
        return min(self.at(-(self.today - period_end).days + 14, 10), self.now - timedelta(days=1))

    # ------------------------------------------------------------------ evaluations

    QUESTIONS = [
        ("Composition", "The board has the right mix of skills, experience and independence.", "RATING"),
        ("Composition", "Succession plans for the chair and CEO are adequate.", "RATING"),
        ("Strategy", "The board spends enough time on strategy versus compliance matters.", "RATING"),
        ("Risk oversight", "The board understands the group's risk profile and capital position.", "RATING"),
        ("Risk oversight", "Client money, placement and counterparty risks are reported clearly.", "RATING"),
        ("Information", "Board packs are timely, concise and decision-focused.", "RATING"),
        ("Dynamics", "Discussion is open and every director is able to challenge management.", "RATING"),
        ("Dynamics", "The chair manages meetings effectively.", "RATING"),
        ("Overall", "What is the single most important improvement for next year?", "TEXT"),
    ]

    def seed_evaluations(self):
        y = self.today.year
        respondents = ["chair", "vicechair", "director1", "director2", "director3", "director4", "director5", "ceo"]
        comments = ["Shorter board packs with an executive summary.", "More time on technology and digital disruption.",
                    "Deeper dive on reinsurance counterparties.", "Stronger succession planning for key roles.",
                    "Earlier circulation of papers."]

        def cycle(board, title, kind, year, status, anonymous=True, done=()):
            c = EvaluationCycle.objects.create(
                board=board, title=title, kind=kind, year=year, anonymous=anonymous, status=status,
                opens_at=None if status == "DRAFT" else self.at(-400 if year < y else -12),
                closes_at=None if status == "DRAFT" else self.at(-370 if year < y else 18), created_by=self.u("cosec"))
            qs = [EvaluationQuestion.objects.create(cycle=c, section=s, text=txt, kind=k, order=i)
                  for i, (s, txt, k) in enumerate(self.QUESTIONS)]
            answers = []
            for n, r in enumerate(done):
                EvaluationSubmission.objects.create(cycle=c, user=self.u(r))
                for q in qs:
                    if q.kind == "RATING":
                        answers.append(EvaluationAnswer(question=q, respondent=None if anonymous else self.u(r),
                                                        rating=max(1, min(5, 4 + random.choice([-2, -1, 0, 0, 1])))))
                    else:
                        answers.append(EvaluationAnswer(question=q, respondent=None if anonymous else self.u(r),
                                                        text=comments[n % len(comments)]))
            random.shuffle(answers)  # no order that links answers to a respondent (M09 R1)
            EvaluationAnswer.objects.bulk_create(answers)
            return c

        cycle(self.main, f"Board effectiveness review {y - 1}", "BOARD", y - 1, "CLOSED", done=respondents)
        cycle(self.main, f"Board effectiveness review {y}", "BOARD", y, "OPEN", done=respondents[:5])
        cycle(self.arc, f"ARC effectiveness review {y}", "COMMITTEE", y, "OPEN", done=["director1"])
        cycle(self.main, f"Chair evaluation {y}", "CHAIR", y, "DRAFT")
        cycle(self.main, f"Skills matrix self-assessment {y}", "SKILLS", y, "CLOSED", anonymous=False, done=respondents[:6])

    # ------------------------------------------------------------------ activity

    def seed_activity(self):
        M = self.meetings
        y = self.today.year
        board_people = ["chair", "vicechair", "director1", "director2", "director3", "director4", "director5", "ceo", "cosec"]
        for k in board_people:
            user = self.u(k)
            items = [
                ("BOARD_PACK", f"Board pack published: {M['brd_q4'].title}", f"/meetings/{M['brd_q4'].pk}", False),
                ("MEETING", f"You are invited: {M['brd_next'].title}", f"/meetings/{M['brd_next'].pk}", True),
                ("VOTE", "A vote is open for you", "/resolutions", k in {"chair", "director1", "director4", "ceo"}),
                ("MINUTES", f"Minutes for chair review: {M['brd_strat'].title}", f"/meetings/{M['brd_strat'].pk}", k != "chair"),
                ("COMPLIANCE", "Annual declaration of interests is due", "/compliance", True),
            ]
            for kind, title, link, read in items:
                Notification.objects.create(user=user, kind=kind, title=title, link=link, emailed=True,
                                            body="Sign in to the portal to view the details.",
                                            read_at=self.now - timedelta(hours=random.randint(2, 200)) if read else None)
        for a in ActionItem.objects.filter(status="OVERDUE").select_related("owner"):
            Notification.objects.create(user=a.owner, kind="ACTION_ITEM", title=f"Action overdue: {a.title}", link="/actions")
        Notification.objects.create(user=self.u("admin"), kind="SECURITY", link="/audit",
                                    title="Account locked after repeated failed sign-ins: director6@demo.local")
        Notification.objects.create(user=self.u("cosec"), kind="RECORDS", link="/documents",
                                    title="3 documents reach their retention date next quarter")

        for k in board_people + ["admin", "auditor", "cfo", "cro"]:
            for d in range(3):
                LoginEvent.objects.create(user=self.u(k), email_attempted=self.u(k).email, outcome="SUCCESS",
                                          ip_address=f"10.0.{d}.{random.randint(2, 250)}", user_agent="Mozilla/5.0 (demo)")
        for outcome in ("BAD_PASSWORD", "BAD_PASSWORD", "BAD_MFA", "LOCKED"):
            LoginEvent.objects.create(user=self.u("director6"), email_attempted="director6@demo.local", outcome=outcome,
                                      ip_address="197.248.10.20", user_agent="Mozilla/5.0 (demo)")
        LoginEvent.objects.create(user=None, email_attempted="unknown@example.com", outcome="BAD_PASSWORD",
                                  ip_address="41.90.1.1", user_agent="curl/8.0")

        # a short, valid hash-chained audit trail
        log_event("DEMO_SEEDED", actor=self.u("admin"), metadata={"note": "Demo data created by seed_demo"})
        log_event("MEETING_CREATED", actor=self.u("cosec"), obj=M["brd_q4"])
        log_event("BOARD_PACK_PUBLISHED", actor=self.u("cosec"), obj=M["brd_q4"])
        log_event("MINUTES_APPROVED", actor=self.u("chair"), obj=M["brd_q3"])
        log_event("RESOLUTION_OPENED", actor=self.u("cosec"), obj=self.ri_resolution)
        for v in self.ri_resolution.votes.select_related("voter"):
            log_event("VOTE_CAST", actor=v.voter, obj=self.ri_resolution, metadata={"receipt": v.receipt_hash})
        for d in getattr(self, "q4_papers", [])[:3]:
            log_event("DOCUMENT_VIEWED", actor=self.u("chair"), obj=d)
        log_event("CONFLICT_DECLARED", actor=self.u("director5"), metadata={"counterparty": "East Africa Re Brokers Ltd"})

    # ------------------------------------------------------------------ approvals

    def seed_approvals(self):
        """A few maker-checker requests (W8): waiting, escalated, rejected and approved.

        Goes through the real service so routing, audit and notifications match production.
        Nothing here changes a demo login's password or role.
        """
        from apps.approvals import services as approvals
        from apps.approvals.models import ApprovalRequest

        u = self.u
        # Approved: Head of Risk & Compliance designation, made by the administrator, checked by the ISO.
        req = approvals.submit(u("admin"), "MC1_GRANT_DESIGNATION", u("compliance"), {"code": "HEAD_RISK_COMPLIANCE"},
                               "Ruth takes over as Head of Risk & Compliance from 1 December.")
        approvals.approve(u("secadmin"), req.pk, "Confirmed against the HR appointment letter.")
        # Rejected and returned to the maker.
        req = approvals.submit(u("asst.cosec"), "MC1_CHANGE_ROLE", u("vicechair"), {"role": "CHAIR"},
                               "Vice chair to act as chair while the chair is on leave.")
        approvals.reject(u("cosec"), req.pk, "Acting chair is recorded in the minutes; the role should not change.")
        # Waiting for a checker.
        approvals.submit(u("cosec"), "MC1_CREATE_USER", None, {
            "email": "new.director@demo.local", "first_name": "Naomi", "last_name": "Kariuki", "role": "DIRECTOR",
            "director_type": "INED", "title": "Independent Director", "phone": "+254700000030",
        }, "Appointed by the group board on 28 November; needs access before the next meeting.")
        approvals.submit(u("asst.cosec"), "MC2_RESET_MFA", u("director3"), {},
                         "Director replaced her phone and cannot produce authenticator codes.")
        # Waiting more than five working days, so the escalation job flags it to the Group Company Secretary.
        old = approvals.submit(u("admin"), "MC1_CHANGE_ROLE", u("observer"), {"role": "AUDITOR"},
                               "Regulator observer seat ends; reassign the login to the external audit team.")
        ApprovalRequest.objects.filter(pk=old.pk).update(submitted_at=self.now - timedelta(days=12))
        approvals.escalate_overdue(self.now)

    # ------------------------------------------------------------------ report

    def report(self, users_only: bool = False):
        out = self.stdout
        out.write("")
        out.write(self.style.SUCCESS(f"Demo {'users' if users_only else 'data'} ready "
                                     f"({self.created_users} new login(s)). Every login uses the password {PASSWORD}"))
        rows = [(email, role, title) for email, _, _, role, _, title, _ in USERS if not email.startswith("former.")]
        for email, role, title in rows:
            out.write(f"  {email:<30} {role:<18} {title}")
        out.write("  (former.director@demo.local is deactivated)")
        if not users_only:
            out.write("")
            out.write(f"  {Meeting.objects.count()} meetings, {Document.objects.count()} papers, "
                      f"{Resolution.objects.count()} resolutions, {Risk.objects.count()} risks, "
                      f"{RegulatoryObligation.objects.count()} filings, {EvaluationCycle.objects.count()} evaluations")
            if self.upload_failed:
                out.write(self.style.WARNING("  PDFs were not uploaded (object storage was unreachable)."))
