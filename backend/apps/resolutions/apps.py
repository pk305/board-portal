from django.apps import AppConfig


class ResolutionsConfig(AppConfig):
    name = "apps.resolutions"
    label = "resolutions"

    def ready(self):
        # MC9 (open voting / withdraw by the drafter, M06-R10) joins the maker-checker engine.
        from . import approval_actions  # noqa: F401
