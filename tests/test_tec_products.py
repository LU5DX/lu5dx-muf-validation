"""The TEC products: the paths of each product, and the fidelity of the new path against the published one."""

import datetime as dt

import pytest

from mufval import tec, tecgrid


def test_product_names():
    day = dt.date(2026, 1, 1)
    assert tec.name_of(day, "uqrg") == "uqrg0010.26i.Z"
    assert tec.name_of(day, "usrg") == "usrg0010.26i.Z"
    assert tec.name_of(day, "uadg") == "uadg0010.26i.Z"


def test_product_urls():
    day = dt.date(2026, 1, 1)
    assert tec.url_of(day, "uqrg") == ("https://cabrera.upc.edu/upc_ionex_GPSonly-RINEXv3/2026/001_260101.15min/"
                                       "uqrg0010.26i.Z")
    assert tec.url_of(day, "usrg") == ("https://chapman.upc.es/tomion/real-time/quick/archive.usrg/2026/001/"
                                       "global_vtec_movie_since_last_midnight/ionex_file/usrg0010.26i.Z")
    assert tec.url_of(day, "uadg") == ("https://chapman.upc.es/tomion/real-time/quick/archive.uadg/2026/001/"
                                       "global_vtec_movie_since_last_midnight/ionex_file/uadg0010.26i.Z")


def test_product_files_and_folders():
    day = dt.date(2026, 1, 1)
    assert tec.file_of(day, "uqrg").parent == tec.PRODUCTS["uqrg"]["folder"] / "2026"
    assert tec.file_of(day, "usrg").parent == tec.PRODUCTS["usrg"]["folder"] / "2026"
    assert tecgrid.yearly_folder("uqrg").name == "tec-hourly"
    assert tecgrid.yearly_folder("usrg").name == "tec-hourly-usrg"
    assert tecgrid.yearly_folder("uadg").name == "tec-hourly-uadg"


def test_sonde_predictions_fidelity(tmp_path):
    """The reduced path of a real-time product gives the same four columns that change with the product as the
    full path, with the same TEC. The full path of a product writes sonde_predictions/<year>.parquet; the
    reduced one writes only the keys and the columns that change. Skipped where the data set is not there or
    the packages it needs are not installed; both builds write to temporary folders."""
    from mufval import paths

    data = paths.OUT / "data"
    year = 2020
    if not ((data / "cases").is_dir() and (data / "sondes.parquet").is_file()
            and (tecgrid.YEARLY / f"{year}.npz").is_file() and (paths.OUT / "median.npz").is_file()):
        pytest.skip("the fidelity check needs the data set")
    pytest.importorskip("duckdb")
    pytest.importorskip("pandas")
    import duckdb

    from mufval import dataset, median, pilot

    sky = lambda y: pilot.Ionosphere.of_year(y, median.TARGET, folder=tecgrid.YEARLY)
    full = tmp_path / "full"
    reduced = tmp_path / "reduced"
    dataset.build_sonde_predictions([year], median.TARGET, product="uqrg", force=True, target_folder=full, sky_of=sky)
    dataset.build_sonde_predictions([year], median.TARGET, product="usrg", force=True, target_folder=reduced, sky_of=sky)
    con = duckdb.connect()
    con.execute(f"CREATE VIEW whole AS SELECT * FROM '{full / f'{year}.parquet'}'")
    con.execute(f"CREATE VIEW reduced AS SELECT * FROM '{reduced / f'{year}.parquet'}'")
    columns = {r[0] for r in con.execute("DESCRIBE reduced").fetchall()}
    assert columns == {"beacon", "de_grid", "day", "utc_hour", "muf_tec", "muf_ttr", "fof2_tec1", "fof2_tec2"}
    rows = con.execute("SELECT count(*) FROM reduced").fetchone()[0]
    assert rows > 0, "the new path built no rows"
    n = con.execute("""SELECT count(*) FROM whole f JOIN reduced r
                       ON f.beacon = r.beacon AND f.de_grid = r.de_grid AND f.day = r.day AND f.utc_hour = r.utc_hour
                       WHERE f.muf_tec <> r.muf_tec OR (f.muf_tec IS NULL) <> (r.muf_tec IS NULL)
                          OR f.muf_ttr <> r.muf_ttr OR (f.muf_ttr IS NULL) <> (r.muf_ttr IS NULL)
                          OR f.fof2_tec1 <> r.fof2_tec1 OR (f.fof2_tec1 IS NULL) <> (r.fof2_tec1 IS NULL)
                          OR f.fof2_tec2 <> r.fof2_tec2 OR (f.fof2_tec2 IS NULL) <> (r.fof2_tec2 IS NULL)""").fetchone()[0]
    assert n == 0, f"{n:,d} of the {rows:,d} rows differ in one of the reduced columns"


def _ionex(tmp_path, epochs, exponent=0):
    """A minimal IONEX file with a 2x2 grid, one TEC map per epoch (year, month, day, hour, minute), the map's
    four cells all equal to its position (1, 2, 3, ...), so the placement of a map into an hour is read off the
    mean of the hour."""
    def line(values, label):
        return f"{values:<60}{label}\n"

    text = line("1.0", "IONEX VERSION / TYPE")
    text += line("87.5 85.0 -2.5", "LAT1 / LAT2 / DLAT")
    text += line("-180.0 -175.0 5.0", "LON1 / LON2 / DLON")
    text += line(str(exponent), "EXPONENT")
    text += line("900", "INTERVAL")
    text += line("", "END OF HEADER")
    for i, (year, month, day, hour, minute) in enumerate(epochs, 1):
        text += f"{i:6d}                                                      START OF TEC MAP\n"
        text += f"{year:6d}{month:6d}{day:6d}{hour:6d}{minute:6d}{0:6d}{'':<24}EPOCH OF CURRENT MAP\n"
        text += f"{i:4d}{i:4d}{i:4d}{i:4d}\n"
        text += f"{i:6d}                                                      END OF TEC MAP\n"
    path = tmp_path / "test.ionex"
    path.write_text(text)
    return path


def test_hourly_places_maps_by_epoch(tmp_path):
    """An incomplete file of 83 maps that starts at 03:15 keeps its good hours: hours 0 to 2 are empty, hour 3
    is the mean of its three maps, and each later hour is the mean of its four maps."""
    import numpy as np

    epochs = [(2025, 12, 19, *divmod(3 * 60 + 15 + k * 15, 60)) for k in range(83)]
    lat, lon, maps, interval, times = tecgrid.read_ionex(_ionex(tmp_path, epochs))
    table = tecgrid.hourly(maps, times, np.datetime64("2025-12-19"))
    assert table.shape == (24, 2, 2)
    assert np.isnan(table[:3]).all(), "hours 0 to 2 should be empty"
    assert np.allclose(table[3], 2.0), "hour 3 is the mean of the three maps (1, 2, 3)"
    for hour in range(4, 24):
        values = [k for k, e in enumerate(epochs, 1) if e[3] == hour]
        assert np.allclose(table[hour], np.mean(values)), f"hour {hour} misplaced"


def test_hourly_drops_the_midnight_of_the_next_day(tmp_path):
    """A full day of 96 maps with the midnight of the next day as a 97th map: the extra map is not used, and the
    day is the same as by order."""
    import numpy as np

    epochs = [(2025, 12, 17, *divmod(k * 15, 60)) for k in range(96)]
    epochs.append((2025, 12, 18, 0, 0))          # the midnight of the next day
    lat, lon, maps, interval, times = tecgrid.read_ionex(_ionex(tmp_path, epochs))
    table = tecgrid.hourly(maps, times, np.datetime64("2025-12-17"))
    assert np.allclose(table[0], 2.5), "hour 0 is the mean of maps 1..4"
    assert np.allclose(table[23], 94.5), "hour 23 is the mean of maps 93..96"
    assert not np.isnan(table).any(), "a full day has no empty hour"


def test_hourly_ignores_a_map_of_the_day_before(tmp_path):
    """A file whose first map is the 23:45 of the day before: that map is not used, and the day itself comes
    out right."""
    import numpy as np

    epochs = [(2025, 12, 18, 23, 45)] + [(2025, 12, 19, *divmod(k * 15, 60)) for k in range(96)]
    lat, lon, maps, interval, times = tecgrid.read_ionex(_ionex(tmp_path, epochs))
    table = tecgrid.hourly(maps, times, np.datetime64("2025-12-19"))
    assert np.allclose(table[0], 3.5), "hour 0 is the mean of maps 2..5, the 23:45 of the day before left out"
    assert np.allclose(table[23], 95.5), "hour 23 is the mean of maps 94..97"
    assert not np.isnan(table).any(), "the day has no empty hour"
