from django.apps import AppConfig


class DocumentsConfig(AppConfig):
    name = "apps.documents"
    label = "documents"

    def ready(self):
        # MC6 (disposal) and MC7 (legal hold removal) register with the maker-checker engine.
        from . import approval_actions  # noqa: F401
