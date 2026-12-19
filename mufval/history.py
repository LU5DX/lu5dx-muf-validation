"""The predictor from history, in a form fast enough for many paths.

It gives the same numbers as pilot.history_score. For a testable hour of year Y, the score is the share
heard among the testable hours of the other years on the same path and band that are near it in the three
senses of pilot.HIST_STAGES: time of the year, solar index IG12 of the month, and UTC hour. Which days are
near which depends only on the calendar and on the index, not on the path, so that part is worked out once
(nearness) and applied to every path as a product of matrices (score).
"""

import datetime as dt

import numpy as np

from . import pilot


class Calendar:
    """Every day from the first of January of the first year to the end of the last, with what the windows
    need: year, day of the year, and the IG12 of its month (NaN when the indices file does not have it)."""

    def __init__(self, years, ig12: dict):
        first, last = dt.date(min(years), 1, 1), dt.date(max(years), 12, 31)
        self.days = [first + dt.timedelta(days=i) for i in range((last - first).days + 1)]
        self.row = {day: i for i, day in enumerate(self.days)}
        self.year = np.array([d.year for d in self.days])
        self.doy = np.array([d.timetuple().tm_yday for d in self.days])
        self.index = np.array([ig12.get((d.year, d.month), np.nan) for d in self.days])


def nearness(calendar: Calendar, targets: np.ndarray, stages=pilot.HIST_STAGES) -> list:
    """For each stage, a matrix [target, day] of 1 where the day is in another year and within the windows of
    days of the year and of IG12 of the target day, 0 elsewhere. targets: rows of the calendar."""
    apart = np.abs(calendar.doy[targets][:, None] - calendar.doy[None, :])
    apart = np.minimum(apart, 365 - apart)
    others = calendar.year[targets][:, None] != calendar.year[None, :]
    with np.errstate(invalid="ignore"):
        solar = np.abs(calendar.index[targets][:, None] - calendar.index[None, :])
    known = ~np.isnan(calendar.index)[None, :] & ~np.isnan(calendar.index[targets])[:, None]
    return [(others & known & (apart <= days) & (solar <= level)).astype(np.float32) for days, level, _ in stages]


def score(testable: np.ndarray, heard: np.ndarray, calendar: Calendar, targets: np.ndarray, near: list,
          stages=pilot.HIST_STAGES, least: int = pilot.HIST_LEAST) -> np.ndarray:
    """[target, 24]: the score of each hour of the target days. testable, heard: [day of the calendar, 24], 1
    or 0. NaN where the other years have no testable hour at all."""
    known = ~np.isnan(calendar.index)
    t = testable.astype(np.float32) * known[:, None]
    h = heard.astype(np.float32) * known[:, None]
    result = np.full((targets.size, 24), np.nan)
    for year in np.unique(calendar.year[targets]):
        rows = calendar.year[targets] == year
        others = calendar.year != year
        total = t[others].sum(axis=0)       # by hour, for the base: all hours together
        if total.sum() > 0:
            result[rows] = h[others].sum() / total.sum()
    settled = np.zeros(result.shape, dtype=bool)
    for (_, _, hours), mask in zip(stages, near):
        some, good = mask @ t, mask @ h      # [target, 24]
        if hours:
            some = sum(np.roll(some, k, axis=1) for k in range(-hours, hours + 1))
            good = sum(np.roll(good, k, axis=1) for k in range(-hours, hours + 1))
        use = ~settled & (some >= least)
        with np.errstate(invalid="ignore", divide="ignore"):
            result[use] = (good.astype(float) / some.astype(float))[use]
        settled |= use
    return result
