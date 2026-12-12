"""Reconciliation report: one CSV the company secretariat can check and sign (DL9, DL16)."""
import csv
from pathlib import Path

from django.conf import settings
from django.utils import timezone

from .registers import CREATED, PRESENT, REJECTED, VERSION_ADDED

COLUMNS = ["section", "register", "source_file", "row", "key", "outcome", "reason", "rows_in_source", "created",
           "versions_added", "already_present", "rejected", "control_total", "sha256"]

PLANNED = {CREATED: "WOULD_CREATE", VERSION_ADDED: "WOULD_ADD_VERSION"}
SIGN_OFF = ["Prepared by (business analyst)", "Checked by (company secretary)",
            "Approved by (Group Company Secretary)"]


def shown(outcome: str, applied: bool) -> str:
    return outcome if applied else PLANNED.get(outcome, outcome)


def summary_rows(imp) -> list[dict]:
    rows = []
    tot = dict(rows_in_source=0, created=0, versions_added=0, already_present=0, rejected=0)
    for res in imp.results:
        reg = res.register
        if not res.supplied:
            rows.append(dict(section="SUMMARY", register=reg.name, source_file=reg.file, outcome="NOT_SUPPLIED"))
            continue
        counts = dict(rows_in_source=res.rows_in_source, created=res.count(CREATED),
                      versions_added=res.count(VERSION_ADDED), already_present=res.count(PRESENT),
                      rejected=res.count(REJECTED))
        for k, v in counts.items():
            tot[k] += v
        balanced = counts["rows_in_source"] == sum(v for k, v in counts.items() if k != "rows_in_source")
        outcome = "FILE_REJECTED" if res.file_error else ("HAS_REJECTIONS" if counts["rejected"] else "OK")
        rows.append(dict(section="SUMMARY", register=reg.name, source_file=reg.file, outcome=outcome,
                         reason=res.file_error or ("" if balanced else "counts do not add up"),
                         control_total=reg.control_total(res.accepted),
                         sha256=res.file_sha256, **counts))
        if reg.name == "papers" and res.accepted:
            rows.append(dict(section="SUMMARY", register="papers (file contents)", source_file=reg.file,
                             reason="SHA-256 over the sorted SHA-256 of every accepted file",
                             sha256=res.content_sha256()))
    if imp.applied:
        for name in ("agenda_items", "folders", "minutes"):
            rows.append(dict(section="DERIVED", register=name, created=imp.derived.get(name, 0),
                             reason={"agenda_items": "created for papers, resolutions or declarations naming an item",
                                     "folders": "library folders named in papers.csv",
                                     "minutes": "approved minutes records for MINUTES_APPROVED meetings, "
                                                "pointing at the signed copy"}[name]))
    rows.append(dict(section="TOTAL", register="all registers", outcome=imp.mode, **tot))
    return rows


def write_report(imp, path) -> Path:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=COLUMNS)
        w.writeheader()
        meta = [
            ("report", "Board portal data migration reconciliation"), ("run_id", imp.run_id), ("mode", imp.mode),
            ("started_at", timezone.localtime(imp.started_at).isoformat(timespec="seconds")),
            ("finished_at", timezone.localtime(imp.finished_at or imp.started_at).isoformat(timespec="seconds")),
            ("note", "In a dry run, or when nothing was imported, created and versions_added are what the import would do"),
            ("source_folder", str(imp.folder)), ("cut_off_since", imp.since.isoformat()),
            ("operator", imp.operator), ("database", settings.DATABASES["default"].get("NAME", "")),
            ("storage_bucket", settings.STORAGE_BUCKET),
        ]
        for k, v in meta:
            w.writerow(dict(section="RUN", key=k, reason=v))
        for msg in imp.warnings:
            w.writerow(dict(section="WARNING", reason=msg))
        for row in summary_rows(imp):
            w.writerow(row)
        for res in imp.results:
            for r in sorted(res.rows, key=lambda x: x.line):
                w.writerow(dict(section="ROW", register=res.register.name, source_file=res.register.file, row=r.line,
                                key=r.display, outcome=shown(r.outcome, imp.applied), reason=r.reason,
                                sha256=(r.data or {}).get("sha256", "")))
        for who in SIGN_OFF:
            w.writerow(dict(section="SIGN_OFF", key=who, reason="Name:                Signature:                Date:"))
    return path


def console_summary(imp) -> list[str]:
    lines = [f"Run {imp.run_id}  mode {imp.mode}  cut-off {imp.since}  folder {imp.folder}", ""]
    head = f"{'register':<26}{'source':>8}{'created':>9}{'+vers':>7}{'present':>9}{'rejected':>10}  control total"
    if not imp.applied:
        head = head.replace("created", "  to add").replace("+vers", "+ver?")
    lines += [head, "-" * len(head)]
    for row in summary_rows(imp):
        if row["section"] == "SUMMARY" and row.get("outcome") == "NOT_SUPPLIED":
            lines.append(f"{row['register']:<26}{'(no file)':>8}")
        elif row["section"] in ("SUMMARY", "TOTAL") and "rows_in_source" in row:
            lines.append(f"{row['register']:<26}{row['rows_in_source']:>8}{row['created']:>9}{row['versions_added']:>7}"
                         f"{row['already_present']:>9}{row['rejected']:>10}  {row.get('control_total', '')}")
        elif row["section"] == "DERIVED":
            lines.append(f"  derived {row['register']:<17}{'':>8}{row['created']:>9}")
    for res in imp.results:
        if res.file_error:
            lines.append(f"  ! {res.register.file}: {res.file_error}")
    rejected = [(res.register.file, r) for res in imp.results for r in sorted(res.rows, key=lambda x: x.line)
                if r.outcome == REJECTED and not res.file_error]
    if rejected:
        lines += ["", f"Rejected rows ({len(rejected)}; first 20 shown, all are in the report):"]
        lines += [f"  {f} row {r.line}: {r.reason}" for f, r in rejected[:20]]
    for msg in imp.warnings:
        lines.append(f"  warning: {msg}")
    return lines
