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
    pairs = ((weights @ k) * weights).sum(axis=1)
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


def _columns(cases, columns, first_day):
    """(day index, heard, [scores]) from cases given as a list of tuples or as a dict of arrays with the keys
    "day" (dates as datetime64[D]), "heard" and "scores" (a list of arrays)."""
    if isinstance(cases, dict):
        day = (cases["day"].astype("datetime64[D]") - np.datetime64(first_day)).astype(int)
        return day, cases["heard"].astype(bool), [np.asarray(s, dtype=float) for s in cases["scores"]]
    return (np.array([(c[0] - first_day).days for c in cases]), np.array([c[1] for c in cases]),
            [np.array([c[k] for c in cases]) for k in columns])


def analyse(groups: list, resamples: int = 2000, seed: int = 1, edge=(0.85, 1.15), least_heard: int = 20,
            names=SCORES, columns=(2, 3, 4, 5), differences=DIFFERENCES, edge_on=(0,), keep_samples: bool = False) -> dict:
    """groups: [(label, year, band, cases)] or [(label, year, band, cases, tags)]; cases as
    pilot.scored_cases gives them, or as a dict of arrays (see _columns); tags, a set of names of the
    classes the group belongs to. Returns

    {"rows": [dict for each group and for its edge hours], "pooled": [dict for each year, for all years and
    for each tag]}

    A row holds the point value and the interval of each score and of each difference. The pooled figures
    are the mean of each difference over the rows with at least `least_heard` hours heard and as many not
    heard, resample by resample. The edge is defined by the mean of the scores numbered in `edge_on` (by
    default the first alone).
    """
    rng = np.random.default_rng(seed)
    years = sorted({group[1] for group in groups})
    drawn, first_day, n_days = {}, {}, {}
    for year in years:
        first_day[year] = dt.date(year, 1, 1)
        n_days[year] = (dt.date(year + 1, 1, 1) - first_day[year]).days
        drawn[year] = draw(n_days[year], resamples, rng)
    rows = []
    for group in groups:
        label, year, band, cases = group[:4]
        tags = set(group[4]) if len(group) > 4 else set()
        day, heard, scores = _columns(cases, columns, first_day[year])
        if isinstance(cases, dict) and "edge" in cases:
            near = np.asarray(cases["edge"], dtype=bool)        # the hours on the edge, chosen by the caller
        else:
            centre = scores[edge_on[0]] if len(edge_on) == 1 else np.mean([scores[k] for k in edge_on], axis=0)
            near = (centre >= edge[0]) & (centre <= edge[1])
        for subset, pick in (("all", np.ones(heard.size, dtype=bool)), ("edge", near)):
            h, d = heard[pick], day[pick]
            row = {"label": label, "year": year, "band": band, "subset": subset, "hours": int(h.size), "tags": tags,
                   "heard": int(h.sum()), "usable": int(h.sum()) >= least_heard and int((~h).sum()) >= least_heard}
            samples, points = [], []
            for score in scores:
                k, positives, negatives = kernel(score[pick], h, d, n_days[year])
                points.append(float(auc_of(np.ones((1, n_days[year])), k, positives, negatives)[0]))
                samples.append(auc_of(drawn[year], k, positives, negatives))
            row["auc"] = [(point, *interval(sample)) for point, sample in zip(points, samples)]
            row["diff"] = [(points[a] - points[b], *interval(samples[a] - samples[b])) for _, a, b in differences]
            row["_samples"] = samples
            row["_points"] = points
            rows.append(row)
    every_tag = sorted({tag for row in rows for tag in row["tags"]})
    pooled = []
    for subset in ("all", "edge"):
        usable = [row for row in rows if row["subset"] == subset and row["usable"]]
        for scope in years + ["all years"] + every_tag:
            some = [row for row in usable if scope == "all years" or row["year"] == scope or scope in row["tags"]]
            if not some:
                continue
            entry = {"subset": subset, "scope": scope, "rows": len(some), "diff": [],
                     "auc": [float(np.mean([row["_points"][k] for row in some])) for k in range(len(names))]}
            samples = []
            for _, a, b in differences:
                point = float(np.mean([row["_points"][a] - row["_points"][b] for row in some]))
                # rows of different years are resampled independently; of the same year, with the same days
                total = np.zeros(resamples)
                count = np.zeros(resamples)
                for row in some:
                    delta = row["_samples"][a] - row["_samples"][b]
                    ok = ~np.isnan(delta)
                    total[ok] += delta[ok]
                    count[ok] += 1
                with np.errstate(invalid="ignore", divide="ignore"):
                    per_resample = np.where(count > 0, total / count, np.nan)
                    entry["diff"].append((point, *interval(per_resample)))
                if keep_samples:
                    samples.append(per_resample)
            if keep_samples:
                entry["diff_samples"] = samples
            pooled.append(entry)
    for row in rows:
        del row["_samples"], row["_points"]
    return {"rows": rows, "pooled": pooled}
