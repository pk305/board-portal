from django.apps import AppConfig


class ApprovalsConfig(AppConfig):
    name = "apps.approvals"
    verbose_name = "Maker-checker approvals"

    def ready(self):
        from apps.accounts import approval_actions  # noqa: F401

        from .sources import register_builtin_sources

        register_builtin_sources()
