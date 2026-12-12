from django.apps import AppConfig


class EntitiesConfig(AppConfig):
    name = "apps.entities"
    label = "entities"

    def ready(self):
        # MC3 seat changes (M02-R6) register with the maker-checker engine.
        from . import approval_actions  # noqa: F401
