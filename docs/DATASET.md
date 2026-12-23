# The data set

Everything the study asks of the archive is taken out of it once, into tables that any question can be
put to with a query. This file says what the tables are, where each number comes from, how to build
them again, and what is missing. The method and the results are in [METHOD.md](METHOD.md).

The tables live under `out/data/`, which is not in the repository. They hold nothing that is private:
stations appear by locator and prefix, never by callsign. The skimmers appear by callsign; they are
public nodes of the Reverse Beacon Network.

## Asking

    uv run python -m mufval.cli q "SELECT band, count(*) FROM cases GROUP BY ALL"

The tables below are available by name, with these functions: `glat(grid)`, `glon(grid)` (centre of a
four-character locator), `km(lat1, lon1, lat2, lon2)`, and `sun(lat, lon, day, utc_hour)` (elevation
of the Sun in degrees at the middle of the hour).

## Tables

### From the archive of spots (2009 to 2026, 2,347 million spots on nine bands)

The archive ends on 7 December 2026; "2026" in what follows is the year up to that day for the tables
made from spots.

**stations** — 1,002 million rows. One row for each place of the station heard, skimmer, mode, day and
UTC hour, on 160, 80, 40, 30, 20, 17, 15, 12 and 10 m.

| Column | |
|---|---|
| `dx_grid`, `dx_level` | locator of the station (four characters) and how it is known; NULL when not known |
| `dx_pfx` | prefix of the callsign, as the archive gives it |
| `de`, `de_grid` | the station that runs the skimmer, and its locator |
| `tx_mode`, `day`, `utc_hour`, `year`, `band` | |
| `spots`, `stations` | spots, and different callsigns |
| `db_med`, `db_max`, `db_min` | signal-to-noise ratio reported |

The place of the station is known for 83.9 % of the spots: from 76.5 % on 30 m to 91.7 % on 160 m. The
beacons below, on their own frequencies, are not in this table.

**beacons** — one row for each beacon of the NCDXF/IARU International Beacon Project, skimmer, day and
UTC hour, on 14100, 18110, 21150, 24930 and 28200 kHz (within 0.5 kHz): `beacon`, `de`, `de_grid`,
`day`, `utc_hour`, `year`, `band`, `reports`, `db_med`, `db_max`, `db_min`, `khz_med`.

**crowd** — what each skimmer reported within 2 kHz of the beacon frequency of each band, the beacons
left out: `de`, `day`, `utc_hour`, `year`, `band`, `spots`, `stations`.

### Made from those

**cases** — 205.6 million rows. One row for each beacon, skimmer and UTC hour in which the skimmer
reported something on the band, for the skimmers that reported some beacon on that band in that
calendar month. Nothing is decided here about which hours count; the conditions are columns.

| Column | |
|---|---|
| `beacon`, `de`, `de_grid`, `band`, `day`, `utc_hour` | |
| `heard`, `reports`, `db_med`, `db_max`, `db_min` | the beacon at this skimmer in this hour |
| `bcn_skimmers_day` | skimmers that reported the beacon that day on any of its five frequencies |
| `bcn_skimmers_hour` | skimmers that reported it in this hour on this band |
| `sk_beacons_hour`, `sk_beacons_month` | beacons this skimmer reported in the hour, and different ones in the month, on this band |
| `sk_spots`, `sk_stations`, `sk_bands` | what it reported on the band in the hour, and on how many bands it reported |
| `crowd_spots`, `crowd_stations` | what it reported within 2 kHz of the beacon frequency |
| `near250_*`, `near500_*`, `near1000_*` | stations within that many km of the beacon reported by this skimmer in this hour: `_stations`, `_cw`, `_spots`, `_db_max` |
| `sun_beacon`, `sun_skimmer` | elevation of the Sun at each end, degrees |

**paths** — one row for each beacon and locator of a skimmer: `km`, `km_long`, `bearing`,
`bearing_back`, `mid_lat`, `mid_lon`, `maglat_beacon`, `maglat_skimmer`, `maglat_max`,
`maglat_max_long`, `crosses_magnetic_equator`, `km_from_antipode`. Magnetic latitudes are those of the
centred dipole.

**sonde_predictions** — 31.2 million rows, 2011 to 2026. For the pairs of beacon and locator whose
points of reflection all have an ionosonde within 1,000 km: the MUF of the short path each hour with
foF2 from the monthly median, from the median corrected by TEC and from the ionosonde (METHOD.md,
section 6.14).

| Column | |
|---|---|
| `beacon`, `de_grid`, `day`, `utc_hour` | |
| `km`, `hops`, `hop_km` | the short path; the fewest hops of at most 3,000 km |
| `sonde1`, `sonde1_km`, `sonde2`, `sonde2_km` | the ionosonde of each point and its distance from it; the second pair is empty for one hop |
| `muf_med`, `muf_tec`, `muf_snd` | MHz; empty where a value is missing |
| `muf_trn`, `muf_ttr` | with the foF2 of the ionosonde carried to the point: times the ratio of the monthly median at the point to that at the ionosonde, in the same hour; and the same with the medians corrected by TEC |
| `fof2_med1`, `fof2_tec1`, `fof2_snd1`, `fof2_trn1`, `fof2_ttr1`, and the same ending in 2 | foF2 at each point, MHz |

### From other sources

**hours** — one row for each UTC hour from 2009 to 2026.

| Columns | Source | Hours with a value |
|---|---|---|
| `bz`, `bt`, `sw_speed`, `sw_density`, `sw_pressure` | OMNI 2 hourly (NASA/GSFC SPDF) | 98 to 99 % |
| `dst`, `ae`, `pcn`, `kp`, `ap` | OMNI 2 | 89 % (`pcn`) to 99.8 % |
| `protons10`, `protons30`, `protons60` | OMNI 2 | 61.8 % |
| `f107`, `sunspots` (of the day), `lyman_alpha` | OMNI 2 | 99.5 % or more |
| `hp60`, `ap60` | GFZ Potsdam, CC BY 4.0 | 99.8 % |
| `xray_mean`, `xray_max`, `xray_short_max` | GOES-15, -16, -18, 1-minute averages of science quality (NOAA NCEI) | 93.9 % (none in 2009) |
| `ig12`, `rz12` (of the month) | indices file of IRI | 100 % |
| `xray_max_3h`, `_6h`, `_24h`; `bz_min_…`; `hp60_max_…`; `ap60_mean_24h`, `_72h`; `dst_min_24h`; `hours_since_storm` | worked out from the above, over the hours before | |
| `weekday`, `weekend`, `contest`, `contest_modes`, `contest_bands` | calendar of thirteen contests, by rule (`mufval/contests.py`) | |

**predictions** — the predicted MUF for each beacon and locator with the beacon heard at least once in
the year, for every UTC hour, 2011 to 2026: `muf_med`, `muf_tec` (the better of the two paths; path MUF by
Recommendation ITU-R P.1240-2 with the longest hop limited to 3000 km), the same for each path
(`_short`, `_long`) and with the simple path MUF (`_simple`), `hops_short`, `hops_long`, and at the two
control points of the short path `fof2_near`, `fof2_far`, `tec_near`, `tec_far`. From the global TEC
maps of UPC-IonSAT and the CCIR maps through PyIRI, as in METHOD.md.

**sondes** — 4.58 million rows, 73 stations, 2011 to 2026: `station` (URSI code), `name`, `lat`,
`lon`, `day`, `utc_hour`, `fof2` (MHz, the median of the soundings from hh:00 to hh:59 that pass the
filter of section 2.6 of METHOD.md), `soundings`. From GIRO, licence CC BY-NC-SA 4.0: the table is
worked out from the answers kept in `out/giro/` and, like them, is not to be passed on.

**sonde_muf** — 3.59 million rows, 48 stations, 2011 to 20 December 2026 (the day of the retrieval
from GIRO; the comparisons still end on 7 December 2026, the last day of the archive of spots): `station`, `name`, `lat`,
`lon`, `day`, `utc_hour`, `fof2` (as in `sondes`), `fof2_clean` (without the soundings set aside as
failed scalings, METHOD.md section 6.14), `md_clean` (M(D) for 3000 km, the ratio MUF(3000)/foF2 scaled
by the ionosonde), `mufd_clean` (MUF(3000), MHz), `soundings`, `set_aside`. From GIRO, one answer for each
station with the whole period, kept in `out/giro-whole/`; same licence and the same condition as
`sondes`. When this table exists, `sonde_predictions` also carries `muf_cln` and `muf_own`.

**The solar index of 2026.** The indices file is observed up to December 2025. When
`out/ig12-estimated.csv` exists (`index-check --fit current --write`, from the monthly and the smoothed
sunspot numbers of SILSO saved as `out/silso-monthly.csv` and `out/silso-smoothed.csv`), its months
take the place of those of the file in everything built afterwards: the median, `predictions`,
`sonde_predictions` and `hours`. The tables described here were built with it (METHOD.md, section 6.14).

## What is missing

- **TEC maps of 2020.** 166 of 366 days: the product is not on the server from 9 April for 200 days.
  Three more days are missing in 2025 and 2026 and one file of 2025 could not be read. `muf_tec` is NULL
  in those hours and in the fifteen days after a gap long enough to leave the median without data.
- **Proton fluxes** for 38 % of the hours, and **X-rays** for 2009.
- **Places** for 16 % of the spots of stations. They are kept, with the prefix.
- **Two beacons** that moved (VE8AT, 5Z4B) are in the tables with their present places. Leave them out
  until the dates of the moves are known.
- **The calendar of contests** is by rule. A year in which a sponsor moved a date is not known to it.
- **History** is not a table. It is worked out when asked for (`mufval/history.py`).

## Building it again

| Command | Makes | Needs | Took |
|---|---|---|---|
| `data-base` | `stations`, `beacons`, `crowd` | the archive; `private/station-places.parquet` | 7 min |
| `data-hours` | `hours` (downloads 0.6 GB the first time) | `out/ig_rz.dat` | 2 min |
| `data-cases` | `paths`, `cases` | the three base tables | 80 s |
| `tec-fetch --years 2011 … 2026` | the TEC maps, 6.5 GB | | 2 h 45 min |
| `median --years 2011 … 2026` | the monthly median | | 4 min |
| `data-predictions` | yearly TEC tables, `predictions` | the two above, `cases` | 8 min |
| `sonde-fetch --whole --known --years 2011 … 2026` | foF2 of the ionosondes, in `out/giro/` | `out/kc2g-stations.json` for the codes | one night |
| `data-sondes` | `sondes`, `sonde_predictions` | the one above, yearly TEC tables, the median, `cases` | 2 min |
| `data-sondes --whole out/giro-whole` | `sonde_muf`, and `sonde_predictions` again with the two further columns | answers of GIRO with foF2, MUF(D) and M(D), one file for each station | 4 min |

A file that is already there is left alone; `--force` builds it again. Better places for the stations
mean `data-base --force` and `data-cases --force`.

## Sources to credit

- Reverse Beacon Network, for the spots.
- NCDXF/IARU International Beacon Project, for the beacons and their places.
- NASA/GSFC Space Physics Data Facility, OMNIWeb, for OMNI 2.
- GFZ Helmholtz Centre for Geosciences, for Hp60 and ap60 (CC BY 4.0): Matzka et al., Hpo indices.
- NOAA National Centers for Environmental Information, for the GOES X-ray data.
- UPC-IonSAT, for the global ionosphere maps.
