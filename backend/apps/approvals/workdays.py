"""Working days for MC-R8 escalation: Monday to Friday, less Kenyan public holidays.

Fixed-date holidays (Public Holidays Act, Cap. 110, as amended) and Easter are
computed; a holiday falling on a Sunday is observed on the Monday. Eid al-Fitr
and any one-off gazetted holidays move each year and are not included yet.
"""
from datetime import date, timedelta
from functools import lru_cache

from dateutil.easter import easter

FIXED_HOLIDAYS = [(1, 1), (5, 1), (6, 1), (10, 10), (10, 20), (12, 12), (12, 25), (12, 26)]


@lru_cache(maxsize=32)
def kenyan_public_holidays(year: int) -> frozenset[date]:
    fixed = [date(year, m, d) for m, d in FIXED_HOLIDAYS]
    days = set(fixed)
    for d in fixed:
        if d.weekday() == 6:  # Sunday -> next free weekday (Boxing Day after a Sunday Christmas -> Tuesday)
            observed = d + timedelta(days=1)
            while observed in days:
                observed += timedelta(days=1)
            days.add(observed)
    e = easter(year)
    days |= {e - timedelta(days=2), e + timedelta(days=1)}  # Good Friday, Easter Monday
    return frozenset(days)


def is_working_day(d: date) -> bool:
    return d.weekday() < 5 and d not in kenyan_public_holidays(d.year)


def working_days_between(start: date, end: date) -> int:
    """Working days after `start` up to and including `end` (0 when end <= start)."""
    n, d = 0, start
    while d < end:
        d += timedelta(days=1)
        if is_working_day(d):
            n += 1
    return n
