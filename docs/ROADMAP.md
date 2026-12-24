# State of the work and what comes next

The method and the results are in [the method](METHOD.md). This page has three parts: what is done,
how to reproduce it, and what is still to do. Nothing in the third part is done.

## What is done

**The main study: five bands, 2011 to 2026** ([the method](METHOD.md)).

- A data set that every question can be put to with a query ([the data set](DATASET.md)): stations on
  nine bands, beacons on five (14, 18, 21, 24 and 28 MHz), conditions by hour, contests, paths, and
  the predicted MUF of every path with the median and with the TEC correction.
- foF2 of 73 ionosondes (`sondes`), and foF2 with the factor M(D) of the 48 that the paths use
  (`sonde_muf`); the MUF of each path with the ionosonde, as measured and carried to the point
  (`sonde_predictions`).
- The ionosonde, the TEC correction and the median compared on paths of one to three hops with an
  ionosonde near each point of reflection: by distance, band, year, time of day, geomagnetic activity
  and season; judged by the beacon and by the stations near it; with the hours in doubt chosen by
  what was heard; with one ionosonde left out at a time; by the side on which the ionosonde lies;
  and on the paths south of the equator and at high latitudes apart (section 6.2).
- The solar index of 2026 estimated from the observed sunspot numbers in place of the forecast of the
  indices file.
- The long path on paths beyond 14,000 km (section 6.3).

**The pilot: 15 m and 10 m, the years 2015, 2019 and 2024** ([the pilot](PILOT.md)).

- A base table of RBN spots of those two bands, and positions of the stations heard from three
  callbooks, licence files and callsign rules.
- TEC maps of the three years as an hourly table; the monthly median on the same grid; the predicted
  MUF of a path, short and long path, with both.
- foF2 of twelve ionosondes for March and September of the three years, against the median and
  against both predictors day by day.
- Activity control and scoring by separation of heard from not heard; a predictor from the spots of
  other years; confidence intervals by resampling whole days.
- The path MUF by Recommendation ITU-R P.1240-2 in five forms; the hours heard that the MUF gave as
  closed; the median maps at the hour against the middle of the hour.
- The beacons of the International Beacon Project as transmitters: 833 pairs of beacon and skimmer,
  the signal in the hours heard that the MUF gave as closed, and the same paths judged by the beacon,
  by the stations near it, and by either.

## Reproducing it

Everything runs from the root of the repository with `python -m mufval.cli <command>`. The inputs that
are not in the repository are: the RBN archive converted to Parquet with the tables of positions
(`--archive` or `MUFVAL_ARCHIVE`), the callbook answers under `private/`, and the IRI indices file
saved as `out/ig_rz.dat`.

??? info "The steps, in order"

    | Order | Command | Produces |
    |---|---|---|
    | 1 | `places` | `private/station-places.parquet` |
    | 2 | `spots --years 2009 ... 2026` | `out/spots-hourly/<year>.parquet` |
    | 3 | `tec-fetch` | `out/tec/<year>/*.Z` |
    | 4 | `tec-table` | `out/tec-hourly.npz` |
    | 5 | `median` | `out/median.npz` |
    | 6 | `sonde-fetch` | `out/giro/<station>/<month>.txt` |
    | 7 | `sonde-check`, `sonde-daily` | tables of sections 5.1 and 5.2 of the pilot |
    | 8 | `pilot-history` | scores of section 5.3 of the pilot |
    | 9 | `pilot-ci --muf simple p1240 p1240@4000 p1240@3000 p1240-all --save docs/results` | the same scores with intervals, and the differences, for each computation of the path MUF (sections 5.3 and 5.4 of the pilot) |
    | 10 | `pilot-misses --muf p1240 --dmax-cap 3000` | `docs/results/pilot-misses-p1240-3000.txt` (section 5.5 of the pilot) |
    | 11 | `median --offset 0.5 --out out/median-half.npz`, then `pilot-ci --median out/median-half.npz` and `sonde-daily --offset 0.5` | section 5.6 of the pilot; `docs/results/half-hour/` |
    | 12 | `beacons --years 2009 ... 2026`, `beacon-pairs` | `out/beacons/`; the counts of section 5.7 of the pilot |
    | 13 | `beacon-ci --muf p1240@3000 simple` | `docs/results/beacon-ci-*.txt` (sections 5.7 and 5.8 of the pilot) |
    | 14 | `beacon-recovered` | `docs/results/beacon-recovered.txt` (section 5.9 of the pilot) |
    | 15 | `sonde-transfer` | `docs/results/sonde-transfer.txt` (section 5.10 of the pilot) |
    | 16 | `beacon-near`, `beacon-activity`, `beacon-activity --cw` | `out/beacons/near-<year>.parquet`; `docs/results/beacon-activity*.txt` (section 5.11 of the pilot) |
    | 17 | `beacon-ci --heard either`, `beacon-ci --heard stations` | `docs/results/beacon-ci-p1240-3000-either.txt`, `-stations.txt` (section 5.12 of the pilot) |
    | 18 | `data-base`, `data-hours`, `data-cases`, `data-predictions` | the data set (DATASET.md) |
    | 19 | `index-check --fit current --write`, then `median --years 2011 ... 2026` | the solar index of 2026 estimated; the median with it |
    | 20 | `sonde-fetch --whole --known`, `data-sondes --whole <folder>` | `sondes`, `sonde_muf`, `sonde_predictions` |
    | 21 | `sonde-ci --carried --edge observed`, with `--heard` and `--where` | `docs/results/sonde-obs-*.txt` (section 6.2) |
    | 22 | `sonde-ci --own --edge observed` | `docs/results/sonde-obs-own.txt` |
    | 23 | `long-ci` | `docs/results/long-ci-*.txt` (section 6.3) |
    | 24 | `sonde-ci --carried --edge observed --where "p.sonde1 <> 'X' AND coalesce(p.sonde2, '') <> 'X'"` for each of ten stations | `docs/results/sonde-out-<station>.txt` |
    | 25 | `sonde-ci --own --edge observed` leaving out the hours with M(D) outside 2.2 to 4.2 | `docs/results/sonde-own-range.txt` |

The commands `pilot` and `pilot-skill` are earlier forms of step 8: the first counts hours heard that the
prediction explains, which rewards upward bias; the second pools the two directions of a path. They
are kept for reference and should not be used for conclusions.

## What comes next

All of this is pending. It is in five groups; the first is what would be taken up first, and within
the others the order is not fixed. Each group opens when touched.

???+ info "First group · what would be taken up first"

    1. **Real-time TEC in place of the rapid product, scored on the same beacons.** The study scores
        the rapid product of UPC-IonSAT (UQRG); what is lost in going real time is not measured. The
        real-time product of the same group (USRG and UADG) is IONEX on the same grid and cadence,
        archived from 9 September 2019. The USRG archive is complete by day except one day (2022,
        day 254);
        that it is the series as emitted in real time is an indication (99 stations in the real-time
        file against 275 in the rapid one, on the one day compared), to be confirmed by the author, who
        was written to before the download. The median, the TEC-corrected median and the ionosonde are
        re-scored on the same cut and the same hours, so a seven-year number is not set beside a
        sixteen-year one. The pairs usable for scoring are recalculated on that cut, so their number
        differs from the table of section 6.2. Two comparisons, on the pairs and with the resampling of
        section 6.2: the real-time product against the beacons, and against the rapid product. The
        correction is the same (the square root of the TEC over the median of the 15 days before), the
        median taken from the same product. The hour is the mean of the four maps of the hour, as in
        the study; that is not what an operational map would have at the start of the hour, a variant
        left for later. Fixed before any score is seen:

        - USRG is the primary product and UADG the variant; the names are those of the UPC Readme,
          which does not expand them. The UADG archive starts on 9 October 2019 (day 282) and has
          more missing days. The variant is compared with USRG only on the hours where both exist.

        - The real-time files can hold fewer than 96 maps: three of the sixteen days of the sample
          did, starting late or ending early. The maps of a real-time product are therefore placed in
          their hour by the epoch the file declares for each one (EPOCH OF CURRENT MAP), not by their
          order. The hour is the mean of the maps it holds, and an hour with none is empty, so an
          incomplete day keeps its good hours; discarding the whole day is not what an operational map
          would do. The rapid product is read the same way; none of its files is incomplete, and its
          hourly tables come out identical in every year. The rules already fixed stay as they are: a
          missing cell, and at least 10 of the 15 days of the median, counted by cell and hour as now.

        - When a map is missing, each predictor goes back to the same calculation without the TEC
          correction: the real-time TEC to the median, and the carried-by-TEC to the carried value with
          the uncorrected median. The rules the program already uses for a missing cell and for the
          number of days the median needs are kept, and the result is reported two ways, with the
          fallback (what a user would see) and on the hours where the product exists only (what the
          product is worth).

        - When scored, the output tells apart the hours in which the map is missing from those in which
          the map is there but no median can be formed; both fall back, but they are reported separately.

        - The foF2 of the ionosonde carried to the point by the real-time TEC correction is scored too,
          and its difference with the carried-by-TEC of the rapid product.

        - The cut is one per product: the first and the last day the product has a value, over the whole
          table. The whole days missing between them are reported, to set against the list of the server.

        - The rapid product is not on the server from 9 April 2020 for 200 days, which the real-time
          product has. The main comparison stays on the hours where both exist. A second one, declared
          here, sets the real-time TEC against the median on every hour where the real-time product
          exists, whether the rapid one is there or not.

        - The numbers reported are the difference in score between the real-time and the rapid TEC
          with its interval, and the share of the gain over the median that the real-time keeps, with
          no threshold of "good enough".

        - The share is the gain of the real-time TEC over the median, summed over the pairs, divided by
          the same gain of the rapid TEC; it is computed resample by resample, with its interval, and
          reported for the two totals.

        - The new path is checked against the current code, not against the published predictions. The
          published tables were built before a change to double precision in the ratio of foF2 to foE
          (itu.ratio_x, 23 December 2026); on the year checked, 2020, they differ from the current code
          by less than 0.000004 MHz, one unit in the last place of a 32-bit number. The fidelity test
          compares the reduced path with the full path of the same code, so a later difference is the
          product's, not the code's.

        - Rebuilding the published predictions in a folder apart and checking that the main table of
          section 6.2 comes out the same is left for later; in that pass the file of 2025 day 330
          (uqrg3300.25i.Z) is downloaded again, as today it is an incomplete download.

        - One year per row, as in section 6.2, with two totals (2019 to 2025, and with 2026).

        GloTEC of NOAA, which brings the peak density for a direct foF2, is a second step.

    2. **The level of the median set by the ionosondes** in place of the published solar index: the
        index that makes the median agree with the foF2 measured in the hours before, as maps that
        assimilate ionosondes do. The median was offset in 2025 and 2026 and the TEC correction
        inherits the offset (section 6.2). With it, the offsets of the median against the ionosondes
        measured again, and that of 2025, which the published index does not explain.

    3. **An analysis from several ionosondes at once** in place of the nearest one, each carried to
        the point with the TEC-corrected maps and weighted by distance, scored on the same pairs; and,
        if maps of the past can be had from those who publish them, the comparison with a map that
        assimilates ionosondes, which has not been made.

    4. **Absorption.** A lowest usable frequency from the formula of Recommendation ITU-R P.533 (the
        sun's zenith angle along the path and the sunspot number): whether asking for the band to lie
        between it and the MUF separates the hours heard better than the MUF alone. Then a prediction
        program in its full form, VOACAP, on the same pairs: with the sunspot number of the month, to
        see whether its signal-to-noise ratio does better than the MUF, and with a sunspot number
        chosen so that its foF2 matches the TEC-corrected one. The beacons have a known power and
        antenna.

    5. **fmin, foE and foEs of the ionosondes,** which were not retrieved: fmin as a measure of
        absorption over the station, foEs for the hours heard on one hop that no predictor gives as
        open.

??? info "Second group · the main study: how far it holds"

    - Resampling ionosondes or skimmers as well as days, and blocks of several days: the intervals
      describe the variation between single days only.
    - The hours in doubt chosen from the other years instead of the same year.
    - More paths at low latitudes and south of the equator, where the few there are do not show the
      order of the north. Tucumán and Bahía Blanca, the two ionosondes of Argentina, from INGV (eSWua):
      what they cover in time and under what terms.
    - Paths shorter than 1,000 km, where the MUF is close to foF2 and an ionosonde over the point is the
      direct measurement; they need E modes and the term in the gyrofrequency.
    - The same scores by the magnetic latitude of each point of reflection, which is not in the data
      set (high latitudes are taken now by the highest latitude along the path); whether the automatic
      scaling of foF2 under auroral conditions takes part in what an auroral ionosonde misses.
    - The side on which the ionosonde lies for two and three hops, which needs the bearing in
      `sonde_predictions`.
    - Why the factor M(D) of the ionosonde does harm on two and three hops: its spread from hour to hour
      against that of the median.
    - The middle point of reflection of the paths of three hops.
    - The error of each predictor in the hour at which a path opens and closes, in minutes.
    - The hours heard that no predictor gives as open, by local time, season and geometry, starting with
      the passage of the twilight line over each end and with sporadic E on paths of one hop.
    - The long path with the level of the day taken out (section 6.3).

??? info "Third group · the observation"

    - Section 5.8 of the pilot again leaving out the hours with stations within 2 kHz of the beacon (`crowd`); the
      hours heard that the MUF gave as closed counted with the TEC-corrected MUF, by local time at each
      end, and against the ratios of operational to basic MUF of Recommendation ITU-R P.1240-2.
    - A model of how often the stations of a region make an open path visible, by region, local time,
      day of the week and contest calendar, fitted on the hours in which the beacon is heard (section
      5.11 of the pilot), to weigh the hours without a spot on the bands that have no beacon; and a check of it on
      the bands that have both. Then the bands without beacons, from `stations`. On the low bands the
      limit is absorption and not the MUF.
    - The dates at which VE8AT and 5Z4B moved, to bring them in; the periods in which each beacon was off
      or at reduced power.
    - Positions: a second pass through the callbooks (10.6 % of the spots have no position for the
      station, more before 2015); the skimmers still without one (1.6 %).

??? info "Fourth group · the predictor from history"

    - Fitted to earlier years only, not to all the other years; its windows chosen on years held out.
    - On the beacons, where it cannot learn habits of activity. It needs a faster form.
    - Combined with the margin of MUF; and from three paths to any pair of cells.

??? info "Fifth group · the model"

    - A path MUF that follows ITURHFProp exactly, checked against the output of that program; intervals
      for the differences between computations of the path MUF.
    - The median: M(3000)F2 driven by Rz12, as IRI does; foF2 driven by the sunspot number, as the
      classical programs use these maps; interpolation between months.
    - Intervals for the comparisons of foF2 with ionosondes (sections 5.1 and 5.2 of the pilot); manually scaled data
      where it exists; a stricter treatment of nights with spread F.

## Constraints on use

- GIRO data: CC BY-NC-SA 4.0 and the Rules of the Road; not redistributed, non-commercial. The Rules ask
  that the providers of the stations be told of a publication that uses their data.
- Callbook answers: private; only positions aggregated to locators leave `private/`.
- TEC maps, RBN archive and IRI indices: used as published; their terms should be checked before any
  redistribution of files derived from them.
