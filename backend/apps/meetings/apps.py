from django.apps import AppConfig


class MeetingsConfig(AppConfig):
    name = "apps.meetings"
    label = "meetings"

    def ready(self):
        # MC8 (publish pack) and MC5 escalation (approve minutes) join the maker-checker engine;
        # minutes waiting on the chair join the shared inbox and MC-R8 escalation.
        from apps.approvals.registry import register_inbox_source

        from . import approval_actions  # noqa: F401
        from .inbox import minutes_inbox

        register_inbox_source(minutes_inbox)
