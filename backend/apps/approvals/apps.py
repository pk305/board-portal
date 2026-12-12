from django.apps import AppConfig


class ApprovalsConfig(AppConfig):
    name = "apps.approvals"
    verbose_name = "Maker-checker approvals"

    def ready(self):
        # Built-in actions register themselves on import (MC1/MC2 live in accounts).
        from apps.accounts import approval_actions  # noqa: F401

        # Native workflows (MC12-MC14 in risk and compliance) join the inbox and MC-R8 escalation.
        from .sources import register_builtin_sources

        register_builtin_sources()
