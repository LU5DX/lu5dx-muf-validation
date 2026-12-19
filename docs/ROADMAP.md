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
- Path MUF by Recommendation ITU-R P.1240-2, with and without a limit on the hop length and at every
  hop, compared with the simple computation; hours heard that the MUF gave as closed, by UTC hour;
  the median maps at the hour against the middle of the hour.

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
| 9 | `pilot-ci --muf simple p1240 p1240@4000 p1240@3000 p1240-all --save docs/results` | the same scores with intervals, and the differences, for each computation of the path MUF (sections 6.3 and 6.4) |
| 10 | `pilot-misses --muf p1240 --dmax-cap 3000` | `docs/results/pilot-misses-p1240-3000.txt` (section 6.5) |
| 11 | `median --offset 0.5 --out out/median-half.npz`, then `pilot-ci --median out/median-half.npz` and `sonde-daily --offset 0.5` | section 6.6; `docs/results/half-hour/` |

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

### 2. The path MUF

Done as far as the F2 layer over long paths goes (METHOD.md, sections 4 and 6.4). What remains:

- Intervals for the differences between computations of the path MUF; the resamples are already the
  same across them.
- A computation that follows ITURHFProp exactly (hops by geometry with a minimum elevation, dmax at
  the middle of the path, the MUF for the hop length with the gyrofrequency term), checked
  numerically against the output of that program on a few cases.
- A long path that is not near the antipode, to repeat the test of the hops in the middle.
- E modes and the gyrofrequency term, when paths shorter than dmax are added.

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

The band is heard at both ends of an opening in hours given as closed (METHOD.md, section 6.5). To be
examined: the ratios of operational to basic MUF of Recommendation ITU-R P.1240-2 as a predictor in
their own right; the signal-to-noise ratio of the spots of those hours against that of mid-opening,
which would tell reception above the MUF from an error of the maps; and the same count with the
TEC-corrected MUF.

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
