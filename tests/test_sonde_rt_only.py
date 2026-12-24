"""The --rt-only mode of sonde-ci: the real-time TEC against the median on every hour the real-time product
has a value, whether the rapid one is there or not."""

import argparse

import pytest

pytest.importorskip("duckdb")
pytest.importorskip("pandas")

from mufval import cli


def _args(**over):
    a = argparse.Namespace(product="usrg", rt_only=False, carried=False, own=False, fallback=False,
                           data="out/data", memory="8GB", heard="beacon", near=500, where="true",
                           resamples=2000, seed=1, edge="median", often=[0.1, 0.9], years=[2020], save=None)
    for key, value in over.items():
        setattr(a, key, value)
    return a


def test_rt_only_rejects_forbidden_combinations():
    """--rt-only needs --product and does not go with --carried, --own or --fallback."""
    for bad in (dict(rt_only=True, product=None), dict(rt_only=True, carried=True),
                dict(rt_only=True, own=True), dict(rt_only=True, fallback=True)):
        with pytest.raises(SystemExit):
            cli.cmd_sonde_ci(_args(**bad))


def test_rt_only_includes_the_hours_the_rapid_lacks(tmp_path, capsys):
    """A pair whose rapid TEC is NULL for ten of thirty days: the normal mode scores the twenty days that have
    both, --rt-only scores the thirty that have the real-time product."""
    import duckdb

    (tmp_path / "cases").mkdir()
    (tmp_path / "sonde_predictions").mkdir()
    (tmp_path / "sonde_predictions_usrg").mkdir()
    con = duckdb.connect()
    con.execute("""
        CREATE TABLE cases AS
        SELECT 'B' AS beacon, 'D' AS de, 'AA00' AS de_grid, '15m' AS band, make_date(2020, 1, d) AS day,
               h AS utc_hour, (d + h) % 2 = 0 AS heard, 0 AS near500_stations, 10 AS bcn_skimmers_day
        FROM range(1, 31) t(d), range(0, 24) u(h)""")
    con.execute("""
        CREATE TABLE sonde_predictions AS
        SELECT 'B' AS beacon, 'AA00' AS de_grid, make_date(2020, 1, d) AS day, h AS utc_hour, 20.0 AS muf_med,
               CASE WHEN d BETWEEN 11 AND 20 THEN NULL ELSE 22.0 END AS muf_tec, 21.0 AS muf_snd,
               1 AS hops, 100.0 AS sonde1_km, 200.0 AS sonde2_km
        FROM range(1, 31) t(d), range(0, 24) u(h)""")
    con.execute("""
        CREATE TABLE sonde_predictions_usrg AS
        SELECT 'B' AS beacon, 'AA00' AS de_grid, make_date(2020, 1, d) AS day, h AS utc_hour, 22.0 AS muf_tec
        FROM range(1, 31) t(d), range(0, 24) u(h)""")
    con.execute("""
        CREATE TABLE hours AS
        SELECT make_date(2020, 1, d) AS day, h AS utc_hour FROM range(1, 31) t(d), range(0, 24) u(h)""")
    for name in ("cases", "sonde_predictions", "sonde_predictions_usrg"):
        con.execute(f"COPY {name} TO '{tmp_path / name / '2020.parquet'}' (FORMAT PARQUET)")
    con.execute(f"COPY hours TO '{tmp_path / 'hours.parquet'}' (FORMAT PARQUET)")

    def hours_scored(rt_only):
        cli.cmd_sonde_ci(_args(data=str(tmp_path), resamples=100, rt_only=rt_only))
        out = capsys.readouterr().out
        line = next(l for l in out.splitlines() if "only hours with the three predictions" in l)
        return int(line.split(":")[1].split("of")[0].replace(",", ""))

    assert hours_scored(False) == 480      # the 20 days that have the rapid TEC
    assert hours_scored(True) == 720       # the 30 days that have the real-time TEC
