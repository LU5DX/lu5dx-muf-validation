"""Solar and geomagnetic activity.

Two files:

  ig_rz.dat, the indices file of the International Reference Ionosphere (https://irimodel.org/indices/):
  for each month since 1958 the 12-month running mean of the global ionospheric index, IG12, and of the sunspot
  number, Rz12. IG12 is worked out from measurements of ionosondes and is the index the foF2 maps are used
  with. From 2014 on the Rz12 of the file is on the scale of the sunspot number version 2.

  Kp_ap_Ap_SN_F107_since_1932.txt, the daily file of GFZ Potsdam (https://kp.gfz.de, Matzka et al., 2021,
  licence CC BY 4.0), in the archive folder: Kp, Ap, sunspot number (version 2) and F10.7 by day.
"""

import re

from pathlib import Path

import numpy as np

FILE = "Kp_ap_Ap_SN_F107_since_1932.txt"
# columns of the file, counted from 0: year month day ... Kp x 8 (7-14), ap x 8 (15-22), Ap, SN, F10.7obs, F10.7adj
YEAR, MONTH, DAY, KP1, AP_DAY, SN, F107 = 0, 1, 2, 7, 23, 24, 25


def read_daily(path: Path) -> np.ndarray:
    """One row per day: year, month, day, the eight Kp of the day, Ap, SN, F10.7 observed. Missing is NaN."""
    rows = []
    with Path(path).open(encoding="ascii", errors="replace") as handle:
        for line in handle:
            if line.startswith("#") or not line.strip():
                continue
            p = line.split()
            rows.append([float(p[YEAR]), float(p[MONTH]), float(p[DAY])] + [float(v) for v in p[KP1:KP1 + 8]]
                        + [float(p[AP_DAY]), float(p[SN]), float(p[F107])])
    table = np.array(rows)
    table[:, 3:][table[:, 3:] < 0] = np.nan      # the file writes -1 for a missing value
    return table


def monthly_sn(daily: np.ndarray) -> dict:
    """{(year, month): mean sunspot number of the month}."""
    months = {}
    for year, month, sn in zip(daily[:, 0].astype(int), daily[:, 1].astype(int), daily[:, 12]):
        months.setdefault((year, month), []).append(sn)
    return {key: float(np.nanmean(values)) for key, values in months.items() if not np.all(np.isnan(values))}


def r12(monthly: dict) -> dict:
    """{(year, month): 12-month smoothed sunspot number}, the usual 13-month mean with half weight at the ends.
    A month has a value only when the six months before and after it are in the table."""
    keys = sorted(monthly)
    values = np.array([monthly[key] for key in keys])
    smoothed = {}
    for i in range(6, len(keys) - 6):
        window = values[i - 6:i + 7]
        smoothed[keys[i]] = float((0.5 * window[0] + window[1:12].sum() + 0.5 * window[12]) / 12.0)
    return smoothed


IG_RZ = "ig_rz.dat"


ESTIMATED = "ig12-estimated.csv"


def read_ig_rz(path: Path, estimated: bool = True) -> dict:
    """{(year, month): (IG12, Rz12)} from the indices file of IRI.

    When a file ig12-estimated.csv stands beside it (see `estimate`), its months replace those of the file,
    unless `estimated` is false.

    The file holds the date of its last update, the first and last month it covers, and then two blocks of
    numbers, IG12 and Rz12, each running from the month before the first to the month after the last.
    """
    numbers = [float(v) for v in re.findall(r"-?\d+(?:\.\d+)?", Path(path).read_text("ascii", "replace"))]
    if len(numbers) < 7:
        raise ValueError(f"{path}: not an indices file")
    month1, year1, month2, year2 = (int(v) for v in numbers[3:7])
    count = (year2 - year1) * 12 + (month2 - month1) + 1 + 2
    values = numbers[7:]
    if len(values) != 2 * count:
        raise ValueError(f"{path}: {len(values)} values, {2 * count} expected for {month1}/{year1} to {month2}/{year2}")
    ig, rz = values[:count], values[count:]
    table = {}
    year, month = (year1, month1 - 1) if month1 > 1 else (year1 - 1, 12)
    for a, b in zip(ig, rz):
        table[(year, month)] = (a, b)
        year, month = (year, month + 1) if month < 12 else (year + 1, 1)
    beside = Path(path).with_name(ESTIMATED)
    if estimated and beside.is_file():
        for line in beside.read_text().splitlines()[1:]:
            p = line.split(",")
            if len(p) >= 4:
                table[(int(p[0]), int(p[1]))] = (float(p[2]), float(p[3]))
    return table


def read_silso(path: Path) -> dict:
    """{(year, month): value} from a monthly file of SILSO (Royal Observatory of Belgium, Brussels), either the
    monthly means or the 13-month smoothed numbers: year;month;fraction of year;value;... with -1 for no value."""
    table = {}
    for line in Path(path).read_text("ascii", "replace").splitlines():
        p = [x.strip() for x in line.split(";")]
        if len(p) > 3 and float(p[3]) >= 0:
            table[(int(p[0]), int(p[1]))] = float(p[3])
    return table


def _shift(key, by):
    months = key[0] * 12 + key[1] - 1 + by
    return months // 12, months % 12 + 1


def estimate(file_table: dict, smoothed: dict, monthly: dict, last, fit=((2014, 4), (2019, 12)), agree: float = 1.0):
    """IG12 and Rz12 for the months in which the indices file holds a forecast.

    The forecast starts after the last month in which the Rz12 of the file agrees with the smoothed sunspot
    number observed (within `agree`). From there to `last`:

      Rz12 is the observed smoothed number where there is one; where there is not yet (the last six months),
      the same 13-month mean with half weight at the ends, taken over the months that exist;
      IG12 is a straight line in Rz12, fitted by least squares to the months of the file between the two
      months of `fit` (by default the falling part of the cycle before, from its smoothed maximum to its
      minimum), where both are observed.

    Returns {"agree_until", "line": (slope, intercept), "check": [(month, IG12 of the file, line)] for the
    twelve months up to agree_until, "months": [(month, IG12, Rz12, how, IG12 of the file, Rz12 of the file)]}.
    """
    both = sorted(k for k in file_table if k in smoothed)
    agree_until = max(k for k in both if abs(file_table[k][1] - smoothed[k]) <= agree)
    xs = np.array([file_table[k][1] for k in sorted(file_table) if fit[0] <= k <= fit[1]])
    ys = np.array([file_table[k][0] for k in sorted(file_table) if fit[0] <= k <= fit[1]])
    slope, intercept = np.polyfit(xs, ys, 1)
    check = [(k, file_table[k][0], slope * file_table[k][1] + intercept)
             for k in (_shift(agree_until, -n) for n in range(11, -1, -1)) if k in file_table]
    months, key = [], _shift(agree_until, 1)
    while key <= last:
        if key in smoothed:
            rz, how = smoothed[key], "observed"
        else:
            weights = [(monthly.get(_shift(key, n)), 0.5 if abs(n) == 6 else 1.0) for n in range(-6, 7)]
            have = [(v, w) for v, w in weights if v is not None]
            if len(have) < 6:
                break
            rz, how = sum(v * w for v, w in have) / sum(w for _, w in have), f"mean of {len(have)} months"
        months.append((key, float(slope * rz + intercept), float(rz), how, file_table[key][0], file_table[key][1]))
        key = _shift(key, 1)
    return {"agree_until": agree_until, "line": (float(slope), float(intercept)), "check": check, "months": months}
