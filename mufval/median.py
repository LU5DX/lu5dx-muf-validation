"""The monthly median ionosphere: foF2 and M(3000)F2 from the CCIR maps, on the grid of the TEC maps.

The maps are those of the International Reference Ionosphere as PyIRI computes them (Forsythe et al., 2024,
https://doi.org/10.1029/2023SW003739): two values in each cell, for a solar activity index IG12 of 0 and
of 100, between which the value of the month is taken in a straight line (and beyond them, down to the negative
values IG12 has at a deep minimum and up to a cap). IG12 is read from the indices file of IRI (mufval.solar).
The factor M(3000)F2 is taken at the same index, as PyIRI does. The median is the same for every day of a month.
The value of a UTC hour is that of the maps at the hour itself or, with an offset of 0.5, at its middle.

Everything is kept in out/median.npz:

    months   "2015-03", ... in order          ig12, rz12  the indices of each month
    lat, lon the grid of the TEC maps
    fof2     [month, hour, lat, lon] in MHz    m3000   the same shape, the factor M(3000)F2
    foe      the same shape, the critical frequency of the E layer in MHz

foE is taken between the same two levels and by the same index. It depends on the solar flux rather than on
IG12, and is used only in the ratio foF2 / foE that sets the longest hop (mufval.itu).
"""

from pathlib import Path

import numpy as np

from . import paths, solar

TARGET = paths.OUT / "median.npz"
IG_CAP = 150.0      # above this the maps are not carried further (the layer saturates; IRI does the same)
OFFSET = 0.0       # hours after the hour at which the maps are taken; 0.5 is the middle of each UTC hour
IG_FLOOR = None     # no floor: at a deep minimum IG12 is negative and the maps are carried below their level 0


def months_for(years) -> list:
    return [(year, month) for year in sorted(years) for month in range(1, 13)]


def maps(year: int, month: int, ig12: float, lat: np.ndarray, lon: np.ndarray, ccir_or_ursi: int = 0,
         floor=IG_FLOOR, offset=None):
    """(foF2 [hour, lat, lon] in MHz, M3000, foE, the same shape) of a month at the given IG12. With a floor,
    an IG12 below it is taken as the floor."""
    import PyIRI
    import PyIRI.main_library as ml

    lon2d, lat2d = np.meshgrid(lon, lat)
    hours = np.arange(24.0) + (OFFSET if offset is None else offset)
    every = ml.IRI_monthly_mean_par(year, month, hours, lon2d.ravel(), lat2d.ravel(), PyIRI.coeff_dir, ccir_or_ursi)
    f2, e = every[0], every[2]
    weight = min(ig12 if floor is None else max(ig12, floor), IG_CAP) / 100.0
    shape = (24, lat.size, lon.size)

    def at_index(values):      # values[hour, cell, 0 for IG12 = 0 | 1 for IG12 = 100]
        return (values[:, :, 0] + (values[:, :, 1] - values[:, :, 0]) * weight).reshape(shape).astype(np.float32)

    return at_index(f2["fo"]), at_index(f2["M3000"]), np.maximum(at_index(e["fo"]), 0.0)


def build(indices: Path, years, lat: np.ndarray, lon: np.ndarray, target: Path = TARGET, report=None,
          floor=IG_FLOOR, offset=None) -> dict:
    table = solar.read_ig_rz(indices)
    wanted = months_for(years)
    missing = [key for key in wanted if key not in table]
    if missing:
        raise SystemExit(f"{indices} has no indices for {missing[0][0]}-{missing[0][1]:02d}")
    ig12 = np.array([table[key][0] for key in wanted])
    rz12 = np.array([table[key][1] for key in wanted])
    fof2 = np.empty((len(wanted), 24, lat.size, lon.size), dtype=np.float32)
    m3000 = np.empty_like(fof2)
    foe = np.empty_like(fof2)
    for i, (year, month) in enumerate(wanted):
        fof2[i], m3000[i], foe[i] = maps(year, month, float(ig12[i]), lat, lon, floor=floor, offset=offset)
        if report:
            report(i + 1, len(wanted))
    target.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(target, months=np.array([f"{y}-{m:02d}" for y, m in wanted]), ig12=ig12, rz12=rz12,
                        lat=lat, lon=lon, fof2=fof2, m3000=m3000, foe=foe,
                        offset=OFFSET if offset is None else offset)
    return {"months": wanted, "ig12": ig12, "rz12": rz12}


class Median:
    """The table of out/median.npz."""

    def __init__(self, path: Path = TARGET):
        data = np.load(path)
        self.lat, self.lon = data["lat"], data["lon"]
        self.fof2, self.m3000 = data["fof2"], data["m3000"]
        self.foe = data["foe"] if "foe" in data else None
        self.ig12, self.rz12 = data["ig12"], data["rz12"]
        self._index = {str(name): i for i, name in enumerate(data["months"])}

    def month(self, year: int, month: int):
        """(foF2 [hour, lat, lon], M3000 [hour, lat, lon]) of a month."""
        i = self._index[f"{year}-{month:02d}"]
        return self.fof2[i], self.m3000[i]

    def month_e(self, year: int, month: int):
        """foE [hour, lat, lon] of a month."""
        if self.foe is None:
            raise SystemExit("the table of the median has no foE: run the command median again")
        return self.foe[self._index[f"{year}-{month:02d}"]]

    def cell(self, lat: float, lon: float):
        """Indices of the cell of the grid nearest to a point."""
        return int(np.abs(self.lat - lat).argmin()), int(np.abs(self.lon - lon).argmin())
