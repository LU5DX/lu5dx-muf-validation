"""Measurements of ionosondes: foF2 from the Digital Ionogram Database of GIRO, the Global Ionospheric Radio
Observatory (Reinisch and Galkin, 2011, Earth, Planets and Space, 63, 377-381; http://spase.info/SMWG/Observatory/GIRO).

The data is released under the licence CC BY-NC-SA 4.0 with the Rules of the Road of the Lowell GIRO Data
Center (https://giro.uml.edu/didbase/RulesOfTheRoad.html): non-commercial use, acknowledgement of the provider
of each station, and no passing on of the data. The answers are therefore kept as they come under out/giro/,
which is not part of the repository, and only figures worked out from them are reported.

One answer for each station and month. The service sometimes returns something that is neither data nor its
own "no data" notice; such an answer is asked for again and never kept.
"""

import datetime as dt
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import numpy as np

from . import paths

URL = "https://lgdc.uml.edu/fastchar/getbest"
AGENT = "lu5dx-muf-validation/0.1 (amateur radio propagation study)"
FOLDER = paths.OUT / "giro"
HEADER = "# Global Ionospheric Radio Observatory"
NO_DATA = "STATUS: ERROR (No measurement"
TOO_MANY = "too many requests"
# stations near the control points of the pilot and in three bands of latitude
STATIONS = ("EB040", "EA036", "PRJ18", "BVJ03", "FZA0M", "JI91J", "AS00Q", "CAJ2M", "CGK21", "SMK29", "HE13N", "PSJ5J")
# Codes to ask the database about when looking for ionosondes near the paths. They are candidates written
# down from memory of the stations that have contributed to GIRO; the database decides: a code it does not
# know, or a station without data in the months asked, simply yields nothing. The place of each station is
# read from the answer of the database, not from this list.
CANDIDATES = (
    # Europe and around
    "EB040", "EA036", "DB049", "JR055", "PQ052", "RL052", "FF051", "RO041", "AT138", "NI135", "SO148", "VT139",
    "GM037", "TR169", "MO155", "WA951", "LN047", "SQ832",
    # North America and Greenland
    "MHJ45", "WP937", "BC840", "AU930", "EG931", "PA836", "IF843", "AL945", "GA762", "CO764", "EI764", "THJ76",
    "THJ77", "GSJ53", "PRJ18", "ME929", "DS932", "SMJ67", "NQJ61", "KS759", "WI937",
    # Africa and the Atlantic
    "HE13N", "GR13L", "LV12P", "MU12K", "AS00Q", "IL008", "NKK1N",
    # Asia and the Pacific
    "KJ609", "GU513", "IC437", "JJ433", "WU430", "BP440", "SA418", "MH453", "KS526", "OK426", "TO536", "WK545",
    "YG431", "CHK11", "KR835", "NO369", "ZH466", "IR352", "TK356", "KB548", "PK553",
    # Australia and New Zealand
    "LM42B", "PE43K", "DW41K", "TV51R", "BR52P", "CB53N", "HO54K", "NI63_", "CW46O", "MW26P", "EUJ5A",
    # South America
    "JI91J", "FZA0M", "BVJ03", "CAJ2M", "CGK21", "SMK29", "SAA0K", "PSJ5J", "TUJ2O", "TNJ2O", "BLJ03", "BHB01",
)
_LOCATION = re.compile(r"Location: GEO \(\s*([\d.]+)\s*([NS])\s+([\d.]+)\s*([EW])\s*\), URSI-Code (\w+), (.+)")


def file_of(code: str, year: int, month: int, folder: Path = FOLDER) -> Path:
    return folder / code / f"{year}-{month:02d}.txt"


def url_of(code: str, year: int, month: int) -> str:
    last = (dt.date(year + (month == 12), month % 12 + 1, 1) - dt.timedelta(days=1)).day
    return (f"{URL}?ursiCode={code}&charName=foF2&DMUF=3000"
            f"&fromDate={year}/{month:02d}/01+00:00:00&toDate={year}/{month:02d}/{last:02d}+23:59:59")


def fetch_one(code: str, year: int, month: int, folder: Path = FOLDER, waits=(10, 30, 60), timeout=180,
              opener=urllib.request.urlopen) -> str:
    """"have", "new" (with data), "empty" (the service has nothing for that month) or an error text."""
    target = file_of(code, year, month, folder)
    if target.is_file() and target.stat().st_size > 0:
        return "have"
    request = urllib.request.Request(url_of(code, year, month), headers={"User-Agent": AGENT})
    problem = "failed"
    for wait in tuple(waits) + (None,):
        try:
            with opener(request, timeout=timeout) as response:
                text = response.read().decode("utf-8", "replace")
            if text.startswith(HEADER):
                target.parent.mkdir(parents=True, exist_ok=True)
                part = target.with_suffix(".part")
                part.write_text(text, encoding="utf-8")
                part.replace(target)
                return "empty" if NO_DATA in text else "new"
            problem = f"an answer that is not the service's ({len(text.splitlines())} lines)"
        except (urllib.error.HTTPError, OSError) as error:
            problem = str(error)
        if wait is not None:
            time.sleep(wait)
    return problem


def folder_of(char: str = "foF2") -> Path:
    """Where the answers for a characteristic are kept: out/giro for foF2, out/giro-<name> for another."""
    return FOLDER if char == "foF2" else paths.OUT / ("giro-" + "".join(c for c in char.lower() if c.isalnum()))


def years_with_data(code: str, folder: Path = FOLDER) -> list:
    """The years of a station with some measurement kept."""
    years = set()
    for file in (folder / code).glob("????-??.txt"):
        if file.stat().st_size > 2000:
            years.add(int(file.name[:4]))
    return sorted(years)


def year_url(code: str, year: int, char: str = "foF2") -> str:
    return (f"{URL}?ursiCode={code}&charName={urllib.parse.quote(char, safe=',')}&DMUF=3000"
            f"&fromDate={year}/01/01+00:00:00&toDate={year}/12/31+23:59:59")


def fetch_year(code: str, year: int, folder: Path = FOLDER, waits=(10, 30, 60), timeout=600,
               opener=urllib.request.urlopen, char: str = "foF2") -> str:
    """A whole year in one request, kept as the twelve answers by month that the rest of the package reads:
    the lines of the heading of the answer in each, and under them the measurements of that month. A month
    without measurements gets the heading and the notice of no data, so that it is not asked for again.

    Returns "have" (the twelve files were there), "new", "empty" (nothing in the year) or an error text.
    """
    targets = [file_of(code, year, month, folder) for month in range(1, 13)]
    if all(t.is_file() and t.stat().st_size > 0 for t in targets):
        return "have"
    request = urllib.request.Request(year_url(code, year, char), headers={"User-Agent": AGENT})
    problem = "failed"
    for wait in tuple(waits) + (None,):
        try:
            with opener(request, timeout=timeout) as response:
                text = response.read().decode("utf-8", "replace")
            if text.startswith(HEADER):
                break
            problem = f"an answer that is not the service's ({len(text.splitlines())} lines)"
        except (urllib.error.HTTPError, OSError) as error:
            problem = str(error)
            if getattr(error, "code", None) == 429:
                return TOO_MANY
        if wait is not None:
            time.sleep(wait)
    else:
        return problem
    lines = text.splitlines()
    heading = [line for line in lines if line.startswith("#")]
    months = {month: [] for month in range(1, 13)}
    for line in lines:
        if line[:5] == f"{year}-" and line[5:7].isdigit() and 1 <= int(line[5:7]) <= 12:
            months[int(line[5:7])].append(line)
    nothing = NO_DATA in text or not any(months.values())
    if nothing:
        heading = [line for line in heading if NO_DATA not in line]
    for month, target in enumerate(targets, 1):
        if target.is_file() and target.stat().st_size > 0:
            continue
        body = months[month] or [f"# {NO_DATA} in this month of the answer for the whole year)"]
        target.parent.mkdir(parents=True, exist_ok=True)
        part = target.with_suffix(".part")
        part.write_text("\n".join(heading + body) + "\n", encoding="utf-8")
        part.replace(target)
    return "empty" if nothing else "new"


def read(path: Path, least_score: int = 70):
    """(station dict or None, times as numpy datetime64[s], foF2 in MHz) of a kept answer. Values scaled
    automatically with a confidence score below least_score are left out; manual ones (999) are kept."""
    station, times, values = None, [], []
    for line in Path(path).read_text("utf-8", "replace").splitlines():
        if line.startswith("#"):
            found = _LOCATION.search(line)
            if found:
                lat, ns, lon, ew, code, name = found.groups()
                lon = float(lon) if ew == "E" else -float(lon)
                station = {"code": code, "name": name.strip(), "lat": float(lat) * (1 if ns == "N" else -1),
                           "lon": (lon + 180) % 360 - 180}
            continue
        parts = line.split()
        if len(parts) < 3:
            continue
        try:
            score, value = int(parts[1]), float(parts[2])
        except ValueError:      # the service writes --- for a characteristic it could not scale
            continue
        if value > 0 and (score >= least_score or score == 999):
            times.append(parts[0].rstrip("Z"))
            values.append(value)
    return station, np.array(times, dtype="datetime64[s]"), np.array(values, dtype=np.float32)


def hourly_median(times: np.ndarray, values: np.ndarray, least_days: int = 10):
    """(median foF2 for each UTC hour over the month [24], days with data in each hour [24]). The median is
    taken over one value a day, itself the median of the soundings of that hour; NaN with too few days."""
    hours = (times.astype("datetime64[h]") - times.astype("datetime64[D]")).astype(int)
    days = times.astype("datetime64[D]")
    median, count = np.full(24, np.nan, dtype=np.float32), np.zeros(24, dtype=int)
    for hour in range(24):
        pick = hours == hour
        daily = [float(np.median(values[pick & (days == day)])) for day in np.unique(days[pick])]
        count[hour] = len(daily)
        if len(daily) >= least_days:
            median[hour] = np.median(daily)
    return median, count
