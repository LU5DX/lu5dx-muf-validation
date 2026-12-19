"""The calendar of the large contests, by rule.

Each contest is given by the weekend it falls on and its hours. The dates come from the rules of each contest
as they have stood in recent years ("the last full weekend of October"); a year in which the sponsor moved a
date is not known here. The calendar marks hours; it says nothing of who took part.

A full weekend of a month is a Saturday and the Sunday after it, both in the month.
"""

import datetime as dt
from collections import namedtuple

Contest = namedtuple("Contest", "name mode bands month which start hours")
HF = ("160m", "80m", "40m", "20m", "15m", "10m")
# which: 1, 2, 3 ... the first, second, third full weekend; -1 the last. start: hours after 00 UTC of the
# Saturday (negative: it begins on the Friday). hours: how long it lasts.
CONTESTS = (
    Contest("CQ 160 CW", "CW", ("160m",), 1, -1, -2, 48),
    Contest("CQ WPX RTTY", "RTTY", ("80m", "40m", "20m", "15m", "10m"), 2, 2, 0, 48),
    Contest("ARRL DX CW", "CW", HF, 2, 3, 0, 48),
    Contest("CQ 160 SSB", "SSB", ("160m",), 2, -1, -2, 48),
    Contest("ARRL DX SSB", "SSB", HF, 3, 1, 0, 48),
    Contest("CQ WPX SSB", "SSB", HF, 3, -1, 0, 48),
    Contest("CQ WPX CW", "CW", HF, 5, -1, 0, 48),
    Contest("IARU HF", "CW+SSB", HF, 7, 2, 12, 24),
    Contest("CQ WW RTTY", "RTTY", ("80m", "40m", "20m", "15m", "10m"), 9, -1, 0, 48),
    Contest("CQ WW SSB", "SSB", HF, 10, -1, 0, 48),
    Contest("CQ WW CW", "CW", HF, 11, -1, 0, 48),
    Contest("ARRL 160", "CW", ("160m",), 12, 1, -2, 42),
    Contest("ARRL 10", "CW+SSB", ("10m",), 12, 2, 0, 48),
)


def saturdays(year: int, month: int) -> list:
    """The Saturdays of the full weekends of a month."""
    day, found = dt.date(year, month, 1), []
    while day.month == month:
        if day.weekday() == 5 and (day + dt.timedelta(days=1)).month == month:
            found.append(day)
        day += dt.timedelta(days=1)
    return found


def start_of(contest: Contest, year: int) -> dt.datetime:
    some = saturdays(year, contest.month)
    saturday = some[contest.which - 1] if contest.which > 0 else some[contest.which]
    return dt.datetime(saturday.year, saturday.month, saturday.day) + dt.timedelta(hours=contest.start)


def by_hour(first_year: int, last_year: int) -> dict:
    """{(date, hour): [contests on at that hour]}."""
    marks = {}
    for year in range(first_year, last_year + 1):
        for contest in CONTESTS:
            begin = start_of(contest, year)
            for k in range(contest.hours):
                at = begin + dt.timedelta(hours=k)
                marks.setdefault((at.date(), at.hour), []).append(contest)
    return marks
