"""python manage.py import_portal_data <folder> [--dry-run] [--report out.csv]

Loads the go-live migration templates (docs/migration/README.md). Validates every
file first; imports in one transaction only when nothing was rejected (or with
--accept-rejections); writes a reconciliation report for sign-off (DL9, DL16).
"""
import getpass
from datetime import date

from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

from apps.migration.importer import ImportFailed, Importer, default_since
from apps.migration.report import console_summary, write_report


class Command(BaseCommand):
    help = "Validate and import the data migration templates in a folder, and write a reconciliation report."

    def add_arguments(self, parser):
        parser.add_argument("folder", help="Folder holding users.csv, entities.csv, ... and the paper files")
        parser.add_argument("--dry-run", action="store_true", help="Validate and report only; change nothing")
        parser.add_argument("--report", help="Where to write the reconciliation CSV "
                                             "(default: <folder>/reconciliation-<time>.csv)")
        parser.add_argument("--since", type=date.fromisoformat,
                            help=f"Migration cut-off, YYYY-MM-DD: meetings and resolutions before it are rejected "
                                 f"(default {default_since()})")
        parser.add_argument("--operator", default="", help="Name of the person running the import (recorded in the "
                                                           "audit trail and the report)")
        parser.add_argument("--accept-rejections", action="store_true",
                            help="Import the valid rows even though some rows were rejected")

    def handle(self, *args, folder, dry_run, report, since, operator, accept_rejections, **opts):
        imp = Importer(folder, dry_run=dry_run, since=since, operator=operator or _os_user(),
                       allow_rejections=accept_rejections)
        error = None
        try:
            imp.run()
        except ImportFailed as exc:
            error = str(exc)
            imp.finished_at = timezone.now()
        for line in console_summary(imp):
            self.stdout.write(line)
        path = report or (imp.folder / f"reconciliation-{timezone.localtime():%Y%m%d-%H%M%S}.csv")
        try:
            written = write_report(imp, path)
            self.stdout.write(f"\nReconciliation report: {written}")
        except OSError as exc:
            self.stderr.write(f"Could not write the report to {path}: {exc}")
        if error:
            raise CommandError(error)
        if imp.has_errors and not imp.applied:
            what = "Dry run found" if dry_run else "Nothing was imported:"
            raise CommandError(f"{what} rejected rows or files; fix them (see the report) and run again"
                               + ("" if dry_run else ", or use --accept-rejections to load the valid rows") + ".")
        if dry_run:
            self.stdout.write(self.style.SUCCESS("Dry run: every row is valid. Nothing was changed."))
        elif imp.applied:
            self.stdout.write(self.style.SUCCESS("Import complete."))
        else:
            self.stdout.write("Nothing to import.")


def _os_user() -> str:
    try:
        return getpass.getuser()
    except Exception:  # noqa: BLE001
        return ""
