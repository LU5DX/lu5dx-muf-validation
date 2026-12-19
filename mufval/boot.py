"""Uncertainty of the scores by resampling whole days.

The hours of a day are not independent: a band that is open at 14 UTC is likely open at 15. Treating the
hours as independent would make every interval too narrow. Here the unit that is resampled is the day: a
resample draws, with replacement, as many days as the year has, and every testable hour of a drawn day comes
with it, in every path, direction and band at once, so that what is common to them on a given day stays
common in the resample.

The separation (AUC) of a resample is worked out without sorting again. With w the number of times each day
was drawn,

    AUC(w) = sum over days d, e of w[d] w[e] K[d, e]  /  (sum of w[d] P[d]) (sum of w[e] N[e])

where P[d] and N[d] are the hours heard and not heard of day d, and K[d, e] counts the pairs made of an hour
heard of day d and an hour not heard of day e in which the first has the higher score (half for a tie).
"""

import datetime as dt

import numpy as np

SCORES = ("median", "TEC", "history", "hist+TEC")
# the differences reported: (name, index of the first score, index of the second); first minus second
DIFFERENCES = (("TEC - median", 1, 0), ("history - median", 2, 0), ("history - TEC", 2, 1), ("hist+TEC - history", 3, 2))


def kernel(score: np.ndarray, heard: np.ndarray, day: np.ndarray, days: int):
    """(K [days, days], P [days], N [days]) of the formula above. day: index of the day of each hour."""
    positives, negatives = np.bincount(day[heard], minlength=days), np.bincount(day[~heard], minlength=days)
    k = np.zeros((days, days))
    pos_score, pos_day = score[heard], day[heard]
    for e in np.unique(day[~heard]):
        below = np.sort(score[~heard & (day == e)])
        wins = np.searchsorted(below, pos_score, side="left") + 0.5 * (
            np.searchsorted(below, pos_score, side="right") - np.searchsorted(below, pos_score, side="left"))
        k[:, e] = np.bincount(pos_day, weights=wins, minlength=days)
    return k, positives.astype(float), negatives.astype(float)


def auc_of(weights: np.ndarray, k: np.ndarray, positives: np.ndarray, negatives: np.ndarray) -> np.ndarray:
    """AUC of each resample; weights [resamples, days]. NaN where a resample has no hour heard or none not heard."""
    pairs = np.einsum("bd,de,be->b", weights, k, weights)
    total = (weights @ positives) * (weights @ negatives)
    with np.errstate(invalid="ignore", divide="ignore"):
        return np.where(total > 0, pairs / total, np.nan)


def draw(days: int, resamples: int, rng) -> np.ndarray:
    """[resamples, days]: how many times each day is drawn, in resamples of `days` days with replacement."""
    return rng.multinomial(days, np.full(days, 1.0 / days), size=resamples).astype(float)


def interval(values: np.ndarray, level: float = 0.95):
    """(low, high) of the central `level` of the resamples, leaving out the ones without a value."""
    values = values[~np.isnan(values)]
    if values.size < 20:
        return float("nan"), float("nan")
    return tuple(float(v) for v in np.quantile(values, [(1 - level) / 2, 1 - (1 - level) / 2]))


def analyse(groups: list, resamples: int = 2000, seed: int = 1, edge=(0.85, 1.15), least_heard: int = 20) -> dict:
    """groups: [(label, year, band, cases)], cases as pilot.scored_cases gives them. Returns

    {"rows": [dict for each group and for its edge hours], "pooled": [dict for each year and for all years]}

    A row holds the point value and the interval of each score and of each difference. The pooled figures
    are the mean of each difference over the rows with at least `least_heard` hours heard and as many not
    heard, resample by resample.
    """
    rng = np.random.default_rng(seed)
    years = sorted({year for _, year, _, _ in groups})
    drawn, first_day, n_days = {}, {}, {}
    for year in years:
        first_day[year] = dt.date(year, 1, 1)
        n_days[year] = (dt.date(year + 1, 1, 1) - first_day[year]).days
        drawn[year] = draw(n_days[year], resamples, rng)
    rows = []
    for label, year, band, cases in groups:
        day = np.array([(c[0] - first_day[year]).days for c in cases])
        heard = np.array([c[1] for c in cases])
        scores = [np.array([c[k] for c in cases]) for k in (2, 3, 4, 5)]
        near = (scores[0] >= edge[0]) & (scores[0] <= edge[1])
        for subset, pick in (("all", np.ones(heard.size, dtype=bool)), ("edge", near)):
            h, d = heard[pick], day[pick]
            row = {"label": label, "year": year, "band": band, "subset": subset, "hours": int(h.size),
                   "heard": int(h.sum()), "usable": int(h.sum()) >= least_heard and int((~h).sum()) >= least_heard}
            samples, points = [], []
            for score in scores:
                k, positives, negatives = kernel(score[pick], h, d, n_days[year])
                points.append(float(auc_of(np.ones((1, n_days[year])), k, positives, negatives)[0]))
                samples.append(auc_of(drawn[year], k, positives, negatives))
            row["auc"] = [(point, *interval(sample)) for point, sample in zip(points, samples)]
            row["diff"] = [(points[a] - points[b], *interval(samples[a] - samples[b])) for _, a, b in DIFFERENCES]
            row["_samples"] = samples
            row["_points"] = points
            rows.append(row)
    pooled = []
    for subset in ("all", "edge"):
        usable = [row for row in rows if row["subset"] == subset and row["usable"]]
        for scope in years + ["all years"]:
            some = [row for row in usable if scope == "all years" or row["year"] == scope]
            if not some:
                continue
            entry = {"subset": subset, "scope": scope, "rows": len(some), "diff": [],
                     "auc": [float(np.mean([row["_points"][k] for row in some])) for k in range(len(SCORES))]}
            for _, a, b in DIFFERENCES:
                point = float(np.mean([row["_points"][a] - row["_points"][b] for row in some]))
                # rows of different years are resampled independently; of the same year, with the same days
                sample = np.nanmean(np.stack([row["_samples"][a] - row["_samples"][b] for row in some]), axis=0)
                entry["diff"].append((point, *interval(sample)))
            pooled.append(entry)
    for row in rows:
        del row["_samples"], row["_points"]
    return {"rows": rows, "pooled": pooled}
