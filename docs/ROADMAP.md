# State of the work and what comes next

The method and the results so far are in [METHOD.md](METHOD.md). This file records where the work
stands, how to reproduce it, and what remains, in the order it would be taken up.

## Done

- For the pilot, a base table of RBN spots by day, hour, band, mode and the locators of both ends:
  2009 to 2026, 15 m and 10 m only, one file per year. The data set further down takes nine bands for
  the stations and five for the beacons.
- Positions of the stations heard, from three callbooks and from licence files and callsign rules.
- Global TEC maps of 2015, 2019 and 2024 as an hourly table, with the median of the 15 days before;
  reading checked against published figures.
- Monthly median foF2 and M(3000)F2 on the grid of the TEC maps, driven by the IG12 of the IRI
  indices file.
- Predicted MUF of a path by control points, short and long path, with the median and with the TEC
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
- A data set that every question can be put to with a query (DATASET.md): stations on nine bands,
  beacons on five, conditions by hour, contests, paths, and predictions for 2011 to 2026.
- Tables of the NCDXF beacons from the archive, 2011 to 2026; the MUF predictors scored on 833 pairs
  of beacon and skimmer; signal and number of reports in the hours heard that the MUF gave as closed.
- foF2 of 73 ionosondes for 2011 to 2026 (`sondes`), and foF2 with the factor M(D) of the 48 that the
  paths use (`sonde_muf`); the MUF of each path with the median, with TEC and with the ionosonde, as
  measured and carried to the point (`sonde_predictions`).
- The three compared on paths of one to three hops with an ionosonde near each point of reflection,
  by distance, band, year, time of day, geomagnetic activity and season, judged by the beacon and by
  the stations near it; the hours in doubt chosen by what was heard; one ionosonde left out at a
  time; the side on which the ionosonde lies (METHOD.md, section 6.14).
- The solar index of 2026 estimated from the observed sunspot numbers in place of the forecast of the
  indices file.
- The long path on paths beyond 14,000 km (METHOD.md, section 6.15).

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
| 12 | `beacons --years 2009 ... 2026`, `beacon-pairs` | `out/beacons/`; the counts of section 6.7 |
| 13 | `beacon-ci --muf p1240@3000 simple` | `docs/results/beacon-ci-*.txt` (sections 6.7 and 6.8) |
| 14 | `beacon-recovered` | `docs/results/beacon-recovered.txt` (section 6.9) |
| 15 | `sonde-transfer` | `docs/results/sonde-transfer.txt` (section 6.10) |
| 16 | `beacon-near`, `beacon-activity`, `beacon-activity --cw` | `out/beacons/near-<year>.parquet`; `docs/results/beacon-activity*.txt` (section 6.11) |
| 17 | `beacon-ci --heard either`, `beacon-ci --heard stations` | `docs/results/beacon-ci-p1240-3000-either.txt`, `-stations.txt` (section 6.12) |
| 18 | `data-base`, `data-hours`, `data-cases`, `data-predictions` | the data set (DATASET.md) |
| 19 | `index-check --fit current --write`, then `median --years 2011 ... 2026` | the solar index of 2026 estimated; the median with it |
| 20 | `sonde-fetch --whole --known`, `data-sondes --whole <folder>` | `sondes`, `sonde_muf`, `sonde_predictions` |
| 21 | `sonde-ci --carried --edge observed`, with `--heard` and `--where` | `docs/results/sonde-obs-*.txt` (section 6.14) |
| 22 | `sonde-ci --own --edge observed` | `docs/results/sonde-obs-own.txt` |
| 23 | `long-ci` | `docs/results/long-ci-*.txt` (section 6.15) |
| 24 | `sonde-ci --carried --edge observed --where "p.sonde1 <> 'X' AND coalesce(p.sonde2, '') <> 'X'"` for each of ten stations | `docs/results/sonde-out-<station>.txt` |
| 25 | `sonde-ci --own --edge observed` leaving out the hours with M(D) outside 2.2 to 4.2 | `docs/results/sonde-own-range.txt` |

`pilot` and `pilot-skill` are earlier forms of step 8: the first counts hours heard that the
prediction explains, which rewards upward bias; the second pools the two directions of a path. They
are kept for reference and should not be used for conclusions.

## Next, in order

### 0. The analyses on the data set

The scoring of METHOD.md sections 6.7 to 6.12 was done with programs that worked out everything
again each time, on two bands and three years. To be repeated as queries on the data set, with the
resampling as a separate step: the separation of each predictor and its intervals on five bands and
sixteen years; the definition of a testable hour, which is now a matter of choosing columns (in
particular, requiring that the skimmer reported some beacon in the same hour); the history predictor
with the conditions of the day (`hours`); and then the bands without beacons, from `stations`.

Done on the paths with an ionosonde near their points of reflection (METHOD.md, section 6.14), and
revised after an outside review: the hours in doubt chosen by what was heard, the foF2 of the
ionosonde carried to the point, and the solar index of 2026 estimated. What remains there, in order:

1. Resampling ionosondes or skimmers as well as days: the intervals describe the variation between
   days only. Leaving out one ionosonde at a time is done (section 6.14).
2. Why the factor M(D) of the ionosonde does harm on two and three hops: values out of range do not
   explain it (section 6.14). Its spread from hour to hour against that of the median is next.
3. A prediction program in its full form, VOACAP, on the same pairs: with the sunspot number of the
   month, to see whether its signal-to-noise ratio separates the hours heard better than the MUF
   alone, which measures how much of what the MUF misses is absorption; and with a sunspot number
   chosen so that its foF2 matches the TEC-corrected one, to see whether the TEC correction improves
   it. The beacons have a known power and antenna.
4. The offsets of the median against the ionosondes measured again with the estimated index of 2026;
   and the offset of 2025, which the index does not explain.
5. The error of each predictor in the hour at which a path opens and closes, in minutes.
6. Paths shorter than 1,000 km, where the MUF is close to foF2 and an ionosonde over the point is the
   direct measurement; Tucumán and Bahía Blanca, from INGV, belong here.
7. The middle point of reflection of the paths of three hops, with the TEC-corrected median there.
8. The hours heard that no predictor gives as open, by local time, season and geometry, starting
   with the passage of the twilight line over each end and with sporadic E on paths of one hop.
9. The long path with the level of the day taken out (section 6.15).
10. Section 6.8 again leaving out the hours with stations within 2 kHz of the beacon (`crowd`).
11. The predictor from history fitted to earlier years only, not to all the other years.
12. The same scores by magnetic latitude. By the side on which the ionosonde lies it is done for one
    hop (section 6.14); two and three hops need the bearing in `sonde_predictions`.
13. The level of the median set by the ionosondes themselves in place of the published solar index:
    the index that makes the median agree with the foF2 measured in the hours before, as maps that
    assimilate ionosondes do. The median was offset in 2025 and 2026 and the TEC correction inherits
    the offset (section 6.14).
14. A lowest usable frequency from the absorption along the path (the formula of Recommendation ITU-R
    P.533 in the sun's zenith angle and the sunspot number): whether a predictor that asks for the band
    to lie between it and the MUF separates the hours heard better than the MUF alone. A first
    measure of the absorption, before VOACAP.
15. fmin, foE and foEs of the ionosondes, which were not retrieved: fmin as a measure of absorption
    over the station, foEs for the hours heard on one hop that no predictor gives as open.
16. An analysis from several ionosondes at once in place of the nearest one, each carried to the
    point with the TEC-corrected maps and weighted by distance; and more paths at low latitudes and
    south of the equator, where the few there are do not show the order of the north (section 6.14).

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

- Tucumán and Bahía Blanca, the two ionosondes of Argentina, from INGV (eSWua): what they cover in
  time, under what terms, and then both in every comparison. They are the stations nearest to the
  paths of the study and the ones that decide whether the TEC correction or an ionosonde serves
  central Argentina better.
- Every month of the three years, not only March and September, and more stations at low latitudes.
- More pairs of ionosondes closer than 1,500 km, at several latitudes, to find the distance at which
  an ionosonde stops doing better than the TEC correction (METHOD.md, section 6.10); and several
  ionosondes combined with weights by distance, which is nearer to what an assimilating map does.
- Manually scaled data where it exists; a stricter treatment of nights with spread F.
- The comparison split by geomagnetic activity.
- Contact with the providers of the stations, as the Rules of the Road of GIRO ask, before anything
  drawn from their data is published.

### 5. Positions

- A second pass through the callbooks with the stations of all the years: 10.6 % of the spots have no
  position for the station, and the share is higher before 2015.
- The skimmers still without a position (1.6 % of the spots).
- Beacons placed from published lists of beacons instead of the address of their keeper.

### 6. Activity control and beacons

Beacons remove most of the ambiguity of a testable hour without a spot (METHOD.md, sections 5.6 and
6.7). What remains:

- The dates at which VE8AT and 5Z4B moved, to bring them in; the periods in which each beacon was off
  or at reduced power, from the records of the project.
- The predictor from history on the beacons, where it cannot learn habits of activity. It needs a
  faster form than the present one.
- The hours heard that the MUF gave as closed (sections 6.5 and 6.8): the same count with the
  TEC-corrected MUF; by local time at each end; and against the ratios of operational to basic MUF of
  Recommendation ITU-R P.1240-2.
- A model of how often the stations of a region make an open path visible, by region, local time,
  day of the week and contest calendar, fitted on the hours in which the beacon is heard (section
  6.11), to weigh the hours without a spot on bands and paths that have no beacon; and a check of
  it on the bands that have both.
- The beacons on 14100, 18110 and 24930 kHz, which the archive also holds.
- Whether the higher score of the median with stations (section 6.12) is activity following the
  usual hours of opening: the same scoring with the hours of the day and the months resampled apart.
- Pairs shorter than 4000 km, with E modes.
- A resampling that also draws skimmers, since many pairs share a receiver.
- For ordinary stations: counting an end as active only when it was heard beyond some distance in a
  comparable direction; separating modes with different decoding thresholds.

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
- Real-time TEC maps in place of the rapid ones, to know what is lost in operation: GloTEC of NOAA has
  an archive from May 2025, long enough to score it on the beacons against the rapid product.
- A solar index that does not rest on a forecast: the indices file was a forecast for the whole of
  2026 (METHOD.md, section 6.14).

## Constraints on use

- GIRO data: CC BY-NC-SA 4.0 and the Rules of the Road; not redistributed, non-commercial.
- Callbook answers: private; only positions aggregated to locators leave `private/`.
- TEC maps, RBN archive and IRI indices: used as published; their terms should be checked before any
  redistribution of files derived from them.
