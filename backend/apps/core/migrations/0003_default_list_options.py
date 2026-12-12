"""Default entity types and committee kinds for Acentria Group (document 02, M02-R5)."""
from django.db import migrations

from apps.core.list_defaults import ensure_default_list_options


def add(apps, schema_editor):
    ensure_default_list_options(apps.get_model("core", "ListOption"))


class Migration(migrations.Migration):
    dependencies = [("core", "0002_list_options")]
    operations = [migrations.RunPython(add, migrations.RunPython.noop)]
