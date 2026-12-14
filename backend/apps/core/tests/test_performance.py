"""Performance tests for the core screens (document 06, "Testing and assurance").

Document 01 (quality targets) and document 04 (non-functional requirements):
pages load in under 3 seconds for 95% of requests on a 10 Mbps link, with "one
request for the dashboard". These tests guard the API's share of that budget on
a realistic data set (the demo seed: a group of six companies, a year of
meetings, packs, resolutions, registers and risk data):

  * Every query that a core screen sends (read verbatim from the web app's
    operation documents in frontend/src/features/*/data/*.graphql) runs as a
    real signed-in user without errors.
  * No N+1 queries: the same SQL shape (literals removed) may not run more than
    REPEAT_LIMIT times in one request. N+1 queries grow with the data and are
    the usual cause of pages slowing down after go-live.
  * Bounded work: a SQL query budget per request and a server time budget
    (TIME_BUDGET_MS, a fraction of the 3 second page budget, so network transfer
    and rendering fit in the rest).
  * Compact responses: at 10 Mbps (1.25 MB/s) a 3 second page leaves room for
    well under 1 MB; each screen's JSON must stay under PAYLOAD_BUDGET_BYTES.

Known problems in areas owned by other work packages are listed in
KNOWN_N_PLUS_ONE with the operation and the reason, so the suite still fails
on any new regression. Document 06 needs this list empty by gate G3.

Set PERF_REPORT=1 to print a table of the measurements, and PERF_TRACE=1 to
print where in the code each repeated SQL shape comes from.
"""
from __future__ import annotations

import io
import json
import os
import re
import time
import traceback
from collections import Counter
from functools import cache
from pathlib import Path

from django.core.management import call_command
from django.db import connection
from django.test import TestCase, override_settings
from django.test.utils import CaptureQueriesContext
from graphql import FragmentDefinitionNode, FragmentSpreadNode, OperationDefinitionNode, Visitor, parse, print_ast, visit

FEATURES = Path(__file__).resolve().parents[4] / "frontend" / "src" / "features"
PASSWORD = "Demo-Board-2026!"  # seed_demo's shared demo password (synthetic data only)

TIME_BUDGET_MS = 1000          # server time for one screen query; the page budget is 3000 ms
PAYLOAD_BUDGET_BYTES = 256_000  # ~0.2 s at 10 Mbps
QUERY_BUDGET = 60              # SQL statements in one request, including authentication
REPEAT_LIMIT = 5               # the same SQL shape more often than this is an N+1

# Known N+1 patterns in code owned by other work packages (not fixed here).
# operation -> [(text in the repeated SQL, where it comes from)]. Only the listed
# patterns are tolerated, and the SQL query budget is not applied to these
# operations; any other repeated query still fails. An entry that no longer
# matches fails the test, so the list stays current. Empty by gate G3.
KNOWN_N_PLUS_ONE: dict[str, list[tuple[str, str]]] = {}


# --------------------------------------------------------------------------
# The web app's operation documents
# --------------------------------------------------------------------------


@cache
def _definitions():
    ops, frags = {}, {}
    for path in sorted(FEATURES.glob("*/data/*.graphql")):
        for node in parse(path.read_text()).definitions:
            if isinstance(node, OperationDefinitionNode) and node.name:
                ops[node.name.value] = node
            elif isinstance(node, FragmentDefinitionNode):
                frags[node.name.value] = node
    return ops, frags


def operation_source(name: str) -> str:
    """The named operation plus every fragment it uses, as the web app sends it."""
    ops, frags = _definitions()
    nodes, seen, todo = [ops[name]], set(), [ops[name]]
    while todo:
        spreads = []

        class Collect(Visitor):
            def enter_fragment_spread(self, node: FragmentSpreadNode, *_):
                spreads.append(node.name.value)

        visit(todo.pop(), Collect())
        for s in spreads:
            if s not in seen:
                seen.add(s)
                nodes.append(frags[s])
                todo.append(frags[s])
    return "\n\n".join(print_ast(n) for n in nodes)


# --------------------------------------------------------------------------
# SQL shapes
# --------------------------------------------------------------------------

_LITERALS = [
    (re.compile(r"'(?:[^']|'')*'"), "?"),
    (re.compile(r"\bIN \([^)]*\)", re.I), "IN (...)"),
    (re.compile(r"\b\d+(\.\d+)?\b"), "?"),
]


def sql_shape(sql: str) -> str:
    for pattern, repl in _LITERALS:
        sql = pattern.sub(repl, sql)
    return sql


class _ShapeOrigins:
    """execute_wrapper that remembers the first app-code frames of each SQL shape."""

    def __init__(self):
        self.origins: dict[str, list[str]] = {}

    def __call__(self, execute, sql, params, many, context):
        result = execute(sql, params, many, context)
        shape = sql_shape(connection.ops.last_executed_query(context["cursor"], sql, params))
        if shape not in self.origins:
            stack = traceback.extract_stack()
            frames = [f"{Path(f.filename).relative_to(_APPS.parent)}:{f.lineno} {f.name}"
                      for f in stack if f.filename.startswith(str(_APPS)) and "/tests/" not in f.filename
                      and not f.filename.endswith(("middleware.py", "core/logging.py"))]
            libs = [f"{'/'.join(Path(f.filename).parts[-2:])}:{f.lineno} {f.name}" for f in stack
                    if "/django/db/" not in f.filename and "/tests/" not in f.filename
                    and not f.filename.startswith(str(_APPS))]
            self.origins[shape] = frames[-3:] or libs[-3:]
        return result


_APPS = Path(__file__).resolve().parents[2]


def repeated_shapes(queries) -> list[tuple[int, str]]:
    counts = Counter(sql_shape(q["sql"]) for q in queries)
    return sorted(((n, s) for s, n in counts.items() if n > REPEAT_LIMIT), reverse=True)


# --------------------------------------------------------------------------
# Tests
# --------------------------------------------------------------------------


@override_settings(MFA_REQUIRED=False)
class CoreScreenPerformanceTest(TestCase):
    """Each core screen's queries, as the company secretary and as a director."""

    @classmethod
    def setUpTestData(cls):
        call_command("seed_demo", force=True, no_files=True, stdout=io.StringIO())
        from apps.approvals.models import ApprovalRequest
        from apps.evaluations.models import EvaluationCycle
        from apps.meetings.models import Meeting
        from apps.resolutions.models import Resolution

        from apps.entities.models import BoardMembership

        director_boards = BoardMembership.objects.filter(user__email="director1@demo.local").values("board_id")
        approval = ApprovalRequest.objects.filter(maker__email="cosec@demo.local").order_by("pk").first()
        cls.ids = {
            "meeting": str(Meeting.objects.get(reference="BRD/DEMO/Q4").pk),
            # An open resolution both the secretary and the director can see.
            "resolution": str(Resolution.objects.filter(status="OPEN", board_id__in=director_boards)
                              .order_by("pk").first().pk),
            "cycle": str(EvaluationCycle.objects.filter(status="CLOSED").order_by("pk").first().pk),
            "approval": str(approval.pk) if approval else None,
        }

    # Screens and the operations they send on first load (besides the shell's
    # Me / Notifications / ApprovalInboxCount, measured separately).
    def screens(self, ids):
        return {
            "cosec@demo.local": [
                ("Dashboard", {}),
                ("Meetings", {"upcoming": True}),
                ("Meetings", {"upcoming": False}),
                ("MeetingDetail", {"id": ids["meeting"]}),
                ("MyBoards", {}),
                ("Documents", {}),
                ("LibraryFolders", {}),
                ("ApprovalInbox", {}),
                *([("ApprovalRequest", {"id": ids["approval"]})] if ids["approval"] else []),
                ("Resolutions", {}),
                ("ResolutionDetail", {"id": ids["resolution"]}),
                ("Compliance", {}),
                ("FitAndProper", {}),
                ("RiskOverview", {}),
                ("ActionItems", {}),
                ("Evaluations", {}),
                ("EvaluationResults", {"cycleId": ids["cycle"]}),
                ("BoardDirectory", {}),
                ("AuditLogs", {}),
            ],
            "director1@demo.local": [
                ("Dashboard", {}),
                ("Meetings", {"upcoming": True}),
                ("MeetingDetail", {"id": ids["meeting"]}),
                ("Documents", {}),
                ("Resolutions", {}),
                ("ResolutionDetail", {"id": ids["resolution"]}),
                ("Compliance", {}),
                ("RiskOverview", {}),
                ("ActionItems", {}),
                ("Evaluations", {}),
            ],
        }

    SHELL = [("Me", {}), ("Notifications", {}), ("ApprovalInboxCount", {})]

    def setUp(self):
        self.tokens = {}

    def token(self, email):
        if email not in self.tokens:
            r = self.client.post(
                "/graphql/",
                json.dumps({"query": "mutation($e:String!,$p:String!){ login(email:$e,password:$p){ accessToken } }",
                            "variables": {"e": email, "p": PASSWORD}}),
                content_type="application/json",
            ).json()
            self.assertNotIn("errors", r, r)
            self.tokens[email] = r["data"]["login"]["accessToken"]
        return self.tokens[email]

    def run_operation(self, email, name, variables):
        token = self.token(email)
        body = json.dumps({"query": operation_source(name), "variables": variables, "operationName": name})
        origins = _ShapeOrigins()
        with CaptureQueriesContext(connection) as ctx:
            started = time.perf_counter()
            if os.environ.get("PERF_TRACE"):
                with connection.execute_wrapper(origins):
                    resp = self.client.post("/graphql/", body, content_type="application/json",
                                            HTTP_AUTHORIZATION=f"Bearer {token}")
            else:
                resp = self.client.post("/graphql/", body, content_type="application/json",
                                        HTTP_AUTHORIZATION=f"Bearer {token}")
            elapsed_ms = (time.perf_counter() - started) * 1000
        self.origins = origins.origins
        return resp, elapsed_ms, ctx.captured_queries

    def check(self, email, name, variables, results):
        label = f"{name}{'(' + json.dumps(variables) + ')' if variables else ''} as {email}"
        # One warm-up run so one-off costs (imports, caches, permission maps) are
        # not counted; the measured run is a steady-state request.
        self.run_operation(email, name, variables)
        resp, ms, queries = self.run_operation(email, name, variables)
        payload = len(resp.content)
        data = resp.json()
        repeats = repeated_shapes(queries)
        results.append((label, ms, len(queries), payload, repeats[0][0] if repeats else 0))

        with self.subTest(label):
            self.assertEqual(resp.status_code, 200, label)
            self.assertNotIn("errors", data, f"{label}: {data.get('errors')}")
            self.assertLessEqual(ms, TIME_BUDGET_MS, f"{label}: {ms:.0f} ms")
            self.assertLessEqual(payload, PAYLOAD_BUDGET_BYTES, f"{label}: {payload} bytes")
            known = KNOWN_N_PLUS_ONE.get(name, [])
            for text, _where in known:
                if any(text in shape for _n, shape in repeats):
                    self.matched_known.add((name, text))
            unexpected = [(n, shape) for n, shape in repeats if not any(text in shape for text, _ in known)]
            detail = "\n".join(
                f"  {n}x {shape[:300]}" + "".join(f"\n      at {o}" for o in self.origins.get(shape, []))
                for n, shape in unexpected[:3])
            self.assertFalse(unexpected, f"{label}: N+1 query pattern(s):\n{detail}")
            if not known:
                self.assertLessEqual(len(queries), QUERY_BUDGET, f"{label}: {len(queries)} SQL queries")

    def test_core_screens_within_budget(self):
        results = []
        self.matched_known = set()
        for email, ops in self.screens(self.ids).items():
            for name, variables in [*self.SHELL, *ops]:
                self.check(email, name, variables, results)
        stale = [f"{op}: {where}" for op, entries in KNOWN_N_PLUS_ONE.items() for text, where in entries
                 if (op, text) not in self.matched_known]
        self.assertFalse(stale, "Fixed - remove from KNOWN_N_PLUS_ONE:\n" + "\n".join(stale))
        if os.environ.get("PERF_REPORT"):
            print(f"\n{'operation':<70} {'ms':>6} {'sql':>4} {'bytes':>8} {'repeat':>6}")
            for label, ms, n, size, rep in results:
                print(f"{label[:70]:<70} {ms:6.0f} {n:4d} {size:8d} {rep:6d}")
