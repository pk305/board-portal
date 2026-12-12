from django.apps import AppConfig


class MigrationConfig(AppConfig):
    """Go-live data migration tooling (document 06: DL9, DL16; risk R4). No models."""

    name = "apps.migration"
    label = "data_migration"
    verbose_name = "Data migration"
