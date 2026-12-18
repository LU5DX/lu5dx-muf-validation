"""Global maps of total electron content (TEC): the UQRG maps of UPC-IonSAT, one IONEX file a day with a map
every 15 minutes.

Source: https://cabrera.upc.edu/upc_ionex_GPSonly-RINEXv3/ (Universitat Politecnica de Catalunya, IonSAT).
The files are kept as they come (compressed, .Z) under out/tec/<year>/.
"""

import datetime as dt
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

from . import paths

BASE = "https://cabrera.upc.edu/upc_ionex_GPSonly-RINEXv3"
AGENT = "lu5dx-muf-validation/0.1 (amateur radio propagation study)"
FOLDER = paths.OUT / "tec"
BEFORE = 15      # days before each year, for the median of the previous days


def name_of(day: dt.date) -> str:
    return f"uqrg{day.timetuple().tm_yday:03d}0.{day:%y}i.Z"


def url_of(day: dt.date) -> str:
    doy = day.timetuple().tm_yday
    return f"{BASE}/{day.year}/{doy:03d}_{day:%y%m%d}.15min/{name_of(day)}"


def file_of(day: dt.date, folder: Path = FOLDER) -> Path:
    return folder / str(day.year) / name_of(day)


def days_for(years, today=None) -> list:
    """Every day of the years, plus the days before each one that the median needs, up to yesterday."""
    last = (today or dt.date.today()) - dt.timedelta(days=1)
    wanted = set()
    for year in years:
        day = dt.date(year, 1, 1) - dt.timedelta(days=BEFORE)
        while day <= min(dt.date(year, 12, 31), last):
            wanted.add(day)
            day += dt.timedelta(days=1)
    return sorted(wanted)


def fetch_one(day: dt.date, folder: Path = FOLDER, waits=(2, 10, 30), timeout=60, opener=urllib.request.urlopen):
    """"have" (already there), "new", "missing" (the server does not have that day) or an error text."""
    target = file_of(day, folder)
    if target.is_file() and target.stat().st_size > 0:
        return "have"
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url_of(day), headers={"User-Agent": AGENT})
    for wait in tuple(waits) + (None,):
        try:
            with opener(request, timeout=timeout) as response:
                data = response.read()
            if not data:
                return "empty answer"
            part = target.with_suffix(target.suffix + ".part")
            part.write_bytes(data)
            part.replace(target)
            return "new"
        except urllib.error.HTTPError as error:
            if error.code == 404:
                return "missing"
            problem = f"HTTP {error.code}"
            if error.code == 429 and wait is not None:
                wait = max(wait, 60)
        except OSError as error:
            problem = str(error)
        if wait is None:
            return problem
        time.sleep(wait)
    return "failed"


def fetch(years, folder: Path = FOLDER, workers: int = 2, pause: float = 0.3, report=None, opener=urllib.request.urlopen):
    """Download what is not there yet. Returns {day: result}. A run goes on from where the last one stopped."""
    days = days_for(years)
    results = {}

    def one(day):
        result = fetch_one(day, folder, opener=opener)
        if result != "have":
            time.sleep(pause)
        return day, result

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = [pool.submit(one, day) for day in days]
        for done, future in enumerate(as_completed(futures), 1):
            day, result = future.result()
            results[day] = result
            if report and done % 20 == 0:
                report(done, len(days))
    return results
