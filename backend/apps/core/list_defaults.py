"""Default entity types and committee kinds for Acentria Group (document 02, M02-R5).

Administrators can change these lists; the defaults are loaded by migration
core.0003 and again by `seed_demo` (a flush empties the table).
"""

DEFAULTS = {
    "ENTITY_TYPE": [
        ("HOLDING", "Holding company"),
        ("INSURANCE_BROKER", "Insurance broker"),
        ("REINSURANCE_BROKER", "Reinsurance broker"),
        ("ACTUARIAL", "Actuarial services"),
        ("INVESTMENT", "Investment adviser / fund manager"),
        ("TECHNOLOGY", "Technology"),
    ],
    "COMMITTEE_KIND": [
        ("MAIN_BOARD", "Board of directors"),
        ("AUDIT", "Audit committee"),
        ("RISK", "Risk & compliance committee"),
        ("INVESTMENT", "Investment committee"),
        ("NOMINATIONS", "Nominations & governance committee"),
        ("REMUNERATION", "Remuneration / HR committee"),
        ("ICT", "ICT & digital committee"),
        ("ESG", "ESG & sustainability committee"),
        ("OTHER", "Other committee"),
    ],
}


def ensure_default_list_options(ListOption):
    """Create any missing default option; existing labels and order are left alone."""
    for list_name, options in DEFAULTS.items():
        for i, (code, label) in enumerate(options):
            ListOption.objects.get_or_create(list_name=list_name, code=code, defaults={"label": label, "sort_order": i})
