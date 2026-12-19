# State of the work and what comes next

The method and the results so far are in [METHOD.md](METHOD.md). This file records where the work
stands, how to reproduce it, and what remains, in the order it would be taken up.

## Done

- Base table of RBN spots by day, hour, band, mode and the locators of both ends: 2009 to 2026, 15 m
  and 10 m, one file per year.
- Positions of the stations heard, from three callbooks and from licence files and callsign rules.
- Global TEC maps of 2015, 2019 and 2024 as an hourly table, with the median of the 15 days before;
  reading checked against published figures.
- Monthly median foF2 and M(3000)F2 on the grid of the TEC maps, driven by the IG12 of the IRI
  indices file.
- Predicted MUF of a path by control points, short and long way, with the median and with the TEC
  correction.
- foF2 of twelve ionosondes for March and September of the three years; comparison of the median of
  the maps with the measured median, and of both predictors with foF2 day by day.
- Activity control, scoring by separation of heard from not heard, by direction of the path.
- Predictor from the spots of other years, scored on the same hours.
- Confidence intervals for the scores of the paths and for the differences between predictors, by
  resampling whole days.

## Reproducing it

Everything runs from the root of the repository with `python -m mufval.cli <command>`. The inputs that
are not in the repository are: the RBN archive converted to Parquet with the tables of positions
(`--archive` or `MUFVAL_ARCHIVE`), the callbook answers under `private/`, and the IRI indices file
saved as `out/ig_rz.dat`.

| Order | Command | Produces |
|---|---|---|
| 1 | `places` | `private/station-places.parquet` |
| 2 | `spots --years 2009 ... 2026` | `out/spots-hourly/<year>.parquet` |
| 3 | `tec-fetch` | `out/tec/<year>/*.Z` |
| 4 | `tec-table` | `out/tec-hourly.npz` |
| 5 | `median` | `out/median.npz` |
| 6 | `sonde-fetch` | `out/giro/<station>/<month>.txt` |
| 7 | `sonde-check`, `sonde-daily` | tables of sections 6.1 and 6.2 |
| 8 | `pilot-history` | scores of section 6.3 |
| 9 | `pilot-ci` | the same scores with intervals, and the differences; `docs/results/pilot-ci.txt` |

`pilot` and `pilot-skill` are earlier forms of step 8: the first counts hours heard that the
prediction explains, which rewards upward bias; the second pools the two directions of a path. They
are kept for reference and should not be used for conclusions.

## Next, in order

### 1. Uncertainty

Done for the paths with a resampling of whole days. What remains:

- The same with blocks of several days, to see how much the intervals widen.
- Intervals for the comparisons with ionosondes (sections 6.1 and 6.2 of METHOD.md), resampling days
  within each station and month.
- More years of each phase of the cycle. The largest effect found, the advantage of the history in
  2024 and its absence in 2015 and 2019, cannot be attributed with one year of each kind.

### 2. The path MUF as in Recommendation ITU-R P.1240

Control points at half the maximum hop length from each end, with dmax, the factor B and the
gyrofrequency term, and the E-layer modes. It needs foE and the gyrofrequency at the control points.
The comparison between predictors should be repeated with it, since all of them share the geometry.

### 3. The median

- M(3000)F2 driven by Rz12, as IRI does, with the sunspot scale handled explicitly.
- A variant with foF2 driven by the sunspot number, which is how the classical prediction programs
  use these maps, to be compared with the IG12 variant.
- Interpolation between months.

### 4. Ionosondes

- Every month of the three years, not only March and September, and more stations at low latitudes.
- Manually scaled data where it exists; a stricter treatment of nights with spread F.
- The comparison split by geomagnetic activity.
- Contact with the providers of the stations, as the Rules of the Road of GIRO ask, before anything
  drawn from their data is published.

### 5. Positions

- A second pass through the callbooks with the stations of all the years: 10.6 % of the spots have no
  position for the station, and the share is higher before 2015.
- The skimmers still without a position (1.6 % of the spots).
- Beacons placed from published lists of beacons instead of the address of their keeper.

### 6. Activity control

A testable hour without a spot is ambiguous (METHOD.md, section 5.2). Options to narrow it: beacons
as transmitters of known schedule and place; counting an end as active only when it was heard beyond
some distance in a comparable direction; separating modes with different decoding thresholds.

### 7. Predictor from history

- Combining it with the margin of MUF instead of using one or the other.
- Its windows chosen on years held out from the scoring.
- Generalising from three paths to any pair of cells, which needs the size of the circles to be
  settled by measurement: how often two cells at a given separation agree, hour by hour, on being
  heard from the same far region.

### 8. Scope

- The ionospheric predictors on all the years, which needs the TEC maps of 2009 to 2026.
- Other bands. On the low bands the limiting factor is absorption, not the MUF, and the best
  signal-to-noise ratio kept in the base table is the observable to start from.
- Real-time TEC maps in place of the rapid ones, to know what is lost in operation.

## Constraints on use

- GIRO data: CC BY-NC-SA 4.0 and the Rules of the Road; not redistributed, non-commercial.
- Callbook answers: private; only positions aggregated to locators leave `private/`.
- TEC maps, RBN archive and IRI indices: used as published; their terms should be checked before any
  redistribution of files derived from them.
