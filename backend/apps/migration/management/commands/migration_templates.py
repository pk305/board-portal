"""python manage.py migration_templates <folder> - write empty CSV templates (header row only)."""
import csv
from pathlib import Path

from django.core.management.base import BaseCommand

from apps.migration.registers import REGISTERS


class Command(BaseCommand):
    help = "Write one empty CSV template per register (UTF-8, header row only)."

    def add_arguments(self, parser):
        parser.add_argument("folder")

    def handle(self, *args, folder, **opts):
        out = Path(folder)
        out.mkdir(parents=True, exist_ok=True)
        for reg in REGISTERS:
            with (out / reg.file).open("w", newline="", encoding="utf-8") as fh:
                csv.writer(fh).writerow(reg.column_names)
            self.stdout.write(f"  {out / reg.file}")
