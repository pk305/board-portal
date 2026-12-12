from django.apps import AppConfig


class ApprovalsConfig(AppConfig):
    name = "apps.approvals"
    verbose_name = "Maker-checker approvals"

    def ready(self):
        # Built-in actions register themselves on import (MC1/MC2 live in accounts).
        from apps.accounts import approval_actions  # noqa: F401
