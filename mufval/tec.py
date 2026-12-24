"""Global maps of total electron content (TEC): IONEX files, one a day, with a map every 15 minutes.

Three products, in the same IONEX form:

    uqrg    the rapid maps of UPC-IonSAT, from https://cabrera.upc.edu/upc_ionex_GPSonly-RINEXv3/
            (Universitat Politecnica de Catalunya, IonSAT). The files are kept as they come
            (compressed, .Z) under out/tec/<year>/.
    usrg, uadg    the real-time maps of the same group, USRG and UADG, from
            https://chapman.upc.es/tomion/real-time/quick/ (the Readme there names them). Their files
            are kept under out/tec-<product>/<year>/.

The real-time products are fetched one day at a time, slowly, and stop at the first rejection by the
server. The rapid product is fetched with a few downloads at a time.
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

# A product of TEC maps: the IONEX files of one source. "path" is filled with year, doy, ymd and name.
PRODUCTS = {
    "uqrg": {
        "code": "uqrg",
        "base": "https://cabrera.upc.edu/upc_ionex_GPSonly-RINEXv3",
        "path": "{year}/{doy}_{ymd}.15min/{name}",
        "folder": paths.OUT / "tec",
        "workers": 2,
        "pause": 0.3,
    },
    "usrg": {
        "code": "usrg",
        "base": "https://chapman.upc.es/tomion/real-time/quick",
        "path": "archive.usrg/{year}/{doy}/global_vtec_movie_since_last_midnight/ionex_file/{name}",
        "folder": paths.OUT / "tec-usrg",
        "workers": 1,
        "pause": 2.0,
        "realtime": True,
    },
    "uadg": {
        "code": "uadg",
        "base": "https://chapman.upc.es/tomion/real-time/quick",
        "path": "archive.uadg/{year}/{doy}/global_vtec_movie_since_last_midnight/ionex_file/{name}",
        "folder": paths.OUT / "tec-uadg",
        "workers": 1,
        "pause": 2.0,
        "realtime": True,
    },
}


def name_of(day: dt.date, product: str = "uqrg") -> str:
    return f"{PRODUCTS[product]['code']}{day.timetuple().tm_yday:03d}0.{day:%y}i.Z"


def url_of(day: dt.date, product: str = "uqrg") -> str:
    info = PRODUCTS[product]
    parts = {"year": day.year, "doy": f"{day.timetuple().tm_yday:03d}", "ymd": f"{day:%y%m%d}",
             "name": name_of(day, product)}
    return f"{info['base']}/{info['path'].format(**parts)}"


def file_of(day: dt.date, product: str = "uqrg", folder: Path = None) -> Path:
    folder = folder or PRODUCTS[product]["folder"]
    return folder / str(day.year) / name_of(day, product)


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


def fetch_one(day: dt.date, product: str = "uqrg", folder: Path = None, waits=(2, 10, 30), timeout=60,
              opener=urllib.request.urlopen):
    """"have" (already there), "new", "missing" (the server does not have that day), "rejected" (the server
    turned the request away, only for the real-time products) or an error text."""
    info = PRODUCTS[product]
    target = file_of(day, product, folder)
    if target.is_file() and target.stat().st_size > 0:
        return "have"
    target.parent.mkdir(parents=True, exist_ok=True)
    request = urllib.request.Request(url_of(day, product), headers={"User-Agent": AGENT})
    if info.get("realtime"):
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
            return "missing" if error.code == 404 else "rejected"
        except OSError:
            return "rejected"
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


def fetch(years=None, product: str = "uqrg", days=None, folder: Path = None, workers: int = None,
          pause: float = None, report=None, opener=urllib.request.urlopen):
    """Download what is not there yet. Returns {day: result}. A run goes on from where the last one stopped.
    The days are those of `years`, or `days` when given (the real-time products are asked for by day). A
    real-time product is fetched one at a time and stops at the first result that is not have, new or missing."""
    info = PRODUCTS[product]
    days = list(days) if days else days_for(years)
    workers = 1 if info.get("realtime") else max(1, workers if workers is not None else info.get("workers", 2))
    pause = pause if pause is not None else info.get("pause", 0.3)
    results = {}

    def one(day):
        result = fetch_one(day, product=product, folder=folder, opener=opener)
        if result != "have":
            time.sleep(pause)
        return day, result

    if workers > 1:
        with ThreadPoolExecutor(max_workers=workers) as pool:
            futures = [pool.submit(one, day) for day in days]
            for done, future in enumerate(as_completed(futures), 1):
                day, result = future.result()
                results[day] = result
                if report and done % 20 == 0:
                    report(done, len(days))
    else:
        for done, day in enumerate(days, 1):
            day, result = one(day)
            results[day] = result
            if report and (done % 20 == 0 or result not in ("have", "new", "missing")):
                report(done, len(days))
            if info.get("realtime") and result not in ("have", "new", "missing"):
                break
    return results
