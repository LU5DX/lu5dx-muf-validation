# Method and results

This document describes what was done, with which data, and what came out, in enough detail to be
reproduced or challenged. It is the main study: five bands, every year from 2011 to 2026, the beacons
of the International Beacon Project as transmitters, and the ionosonde, the TEC correction and the
monthly median compared on the same paths. An earlier pilot on two bands and three years has a page of
its own, [The pilot](PILOT.md); what it adds is named in section 7.3.

Where to start:

- The result: [section 6.2](#62-the-ionosonde-the-tec-correction-and-the-median-on-the-same-paths),
  and the conclusions in [section 7.1](#71-in-short).
- The predictors and the MUF of a path: sections 3 and 4. The score and its intervals: section 5.
- What limits all of it: section 8.

!!! note "Section numbers"

    Until 23 December 2026 this page also held the pilot, and its sections were numbered otherwise.
    What is now section 6.2 was numbered 6.14; section 6.1 was 6.13, and section 6.3 was 6.15.

## 1. Questions

1. Does the correction of the monthly median foF2 by total electron content (TEC) proposed by
   Gulyaeva et al. (2026) improve the prediction of whether an HF path is open, judged against what
   receivers heard?
2. Where an ionosonde stands near the point of reflection of a path, how do its measurement, the
   TEC correction and the monthly median compare as predictors of what is heard, over more than a
   solar cycle and in the regions where transmitters and receivers are many?
3. How far from the point of reflection does an ionosonde stay useful, and does carrying its
   measurement to the point help?
4. Do the answers hold by band, year, time of day, season and geomagnetic activity, with another
   observation of what is heard, and in other parts of the globe?
5. Does the long path show in what is heard, and does the TEC correction predict it?

## 2. Data

| Data | Source | Use |
|---|---|---|
| Spots, February 2009 to December 2026 | Reverse Beacon Network raw data archive, reversebeacon.net/raw_data | what was heard |
| Places of the beacons | NCDXF/IARU International Beacon Project, list of locations at ncdxf.org/beacon (read December 2026) | geometry |
| Global TEC maps | UPC-IonSAT, product UQRG, cabrera.upc.edu/upc_ionex_GPSonly-RINEXv3 | TEC correction |
| Monthly median foF2 and M(3000)F2 | CCIR maps as computed by PyIRI 0.1.7 (Forsythe et al., 2024) | median ionosphere |
| IG12 and Rz12 | IRI indices file `ig_rz.dat`, irimodel.org/indices; observed up to December 2025 | solar level |
| Sunspot numbers | SILSO, Royal Observatory of Belgium | solar level of 2026 |
| foF2, MUF(3000) and M(D) measured | GIRO Digital Ionogram Database, service `fastchar/getbest` (Reinisch and Galkin, 2011) | the ionosonde as a predictor |

### 2.1 Spots and beacons

The RBN archive holds one record per spot: receiver (skimmer), station heard, frequency,
signal-to-noise ratio, time and mode. The copy used here runs from 21 February 2009 to 7 December
2026 and holds 2,380,810,850 spots on all bands.

The eighteen beacons of the NCDXF/IARU International Beacon Project transmit in turn on 14100,
18110, 21150, 24930 and 28200 kHz: ten seconds every three minutes on each frequency, day and
night, beginning with the callsign at 100 W to a vertical antenna. The skimmers of the RBN report
them like any other station. Unlike a station, a beacon is on the air whether or not anybody is on
the band, its place and power are known, and its frequency lies outside the busiest segments.

The spots of the beacons are taken from the archive by callsign and frequency (within 0.5 kHz), not
by the label the RBN gives them, which was introduced after 2015. From them the data set
holds, for the five bands, the hours in which each skimmer reported each beacon, the days in which
each beacon was reported by any skimmer on any of the five frequencies, and the hours in which each
skimmer reported anything on each band ([DATASET.md](DATASET.md)).

Places are the grid squares of the list of the project. Two beacons are left out because they moved
during the period by more than a cell of the maps and the dates were not established: VE8AT (Eureka
to Inuvik) and 5Z4B (within Kenya). The beacon of Hawaii changed callsign and island and is treated
as two (KH6WO to 2015, KH6RS after). The place of YV5B is taken from a copy of an older list. Up to
sixteen beacons are therefore in use at a time. A beacon that was reported on
28200 kHz under a different callsign, or a station calling on a beacon frequency, is not counted.

Skimmers are placed by a four-character Maidenhead locator from a list of 1,242 receivers. Several
receivers of one station count as one skimmer.

### 2.2 TEC maps

UQRG maps of UPC-IonSAT (Hernández-Pajares et al., 2009; Roma-Dollase et al., 2018): one IONEX file
per day with a map every 15 minutes on a grid of 2.5° of latitude by 5° of longitude. These are rapid
post-processed products, not real-time ones. The maps from 2011 to 17 December 2026 are used ([DATASET.md](DATASET.md)). The four maps of each
UTC hour are averaged.

Check of the reading and of the reference median against Table 2 of Gulyaeva et al. (2026), global
mean TEC on 11 May 2024, unweighted mean over the grid, maps of the hour itself:

| | 00 UT, this study | 00 UT, paper | 12 UT, this study | 12 UT, paper |
|---|---|---|---|---|
| Median of the 15 days before (TECU) | 27.0 | 27.0 | 29.9 | 30.1 |
| That day (TECU) | 32.5 | 32.5 | 21.9 | 21.9 |
| Change | +20.4 % | +20.4 % | −26.6 % | −27.2 % |

### 2.3 Median ionosphere

The median foF2 and M(3000)F2 are taken from the CCIR maps through PyIRI, which returns each at IG12 = 0 and IG12 = 100.
The value of a month is taken linearly between the two at the IG12 of that month read from the IRI
indices file, extrapolated below 0 and capped at 150. Differences from IRI itself: the same index is
used for M(3000)F2 (IRI uses Rz12), and the median is constant within a month (IRI interpolates
between months).

For 2026 the indices of the file are a forecast, and were replaced by an estimate from the sunspot
numbers observed ([section 6.2](#solar-index)).

### 2.4 Ionosondes

From GIRO, for 2011 to 2026: foF2 of 73 stations, and foF2 with MUF(3000) and their ratio M(D) of the
48 that the paths of section 6.2 use. Values scaled automatically with a confidence score below 70
are discarded; manually scaled values are kept. The value of an hour is the median of the soundings
from hh:00 to hh:59, the hour over which reports are counted. The retrieval, the stations and what
was set aside are described where they are used ([section 6.2](#ionosondes-used)).

The data is released under CC BY-NC-SA 4.0 with the Rules of the Road of the Lowell GIRO Data Center.
It is not redistributed here; only figures derived from it are reported. Those who provide it are
named in [Acknowledgements](ACKNOWLEDGEMENTS.md), and those whose entries at GIRO ask to be told of a
publication were told of this one in December 2026.

### 2.5 The data set

All of the above is gathered in tables that can be queried, one row for each beacon, skimmer, band
and hour, with the conditions of the hour and the predicted MUF of the path. They are described in
[DATASET.md](DATASET.md), with the commands that build them.

## 3. Predictors of foF2

At a point, for a day and a UTC hour:

- **median**: the monthly median of section 2.3, foF2m.
- **with TEC**:

    \[ f_oF2 = f_oF2_m \sqrt{\frac{TEC}{TEC_{em}}} \]

    where TEC is the hourly map value of the day and \(TEC_{em}\) the median, hour by hour, of the 15
    days before (at least 10 of them present). This is equation 1 of Gulyaeva et al. (2026),
    \(N_mF2 / N_mF2_m = TEC / TEC_{em}\), with \(N_mF2\) proportional to \(f_oF2^2\).
    It assumes the equivalent slab thickness of the day equals its median. Only foF2 is corrected;
    M(3000)F2 keeps its median, since the authors report that their correction does not improve hmF2.

Maps are read at a point by bilinear interpolation.

Where an ionosonde stands near the point, a third value is the foF2 that it measured in that hour,
as measured or carried to the point ([section 6.2](#five-predictors)).

## 4. Predicted MUF of a path

The MUF of a path is computed at its points of reflection, and the path MUF is the lowest of them.
All the predictors use the same points and differ only in the foF2 placed there. A band is
represented by its lower edge.

**The formula.** Recommendation ITU-R P.1240-2, Annex 1, section 3. With \(x = f_oF2 / f_oE\) (not
below 2) and \(M = M(3000)F2\),

\[ B = M - 0.124 + \left(M^2 - 4\right)\left[0.0215 + 0.005 \sin\left(\frac{7.854}{x} - 1.9635\right)\right] \]

\[ d_{max} = 4780 + \left(12610 + \frac{2140}{x^2} - \frac{49720}{x^4} + \frac{688900}{x^6}\right)\left(\frac{1}{B} - 0.303\right) \ \text{km} \]

\[ F2(D)MUF = \left[1 + \frac{C_D}{C_{3000}}\,(B - 1)\right] f_oF2 \]

\[ C_D = 0.74 - 0.591 Z - 0.424 Z^2 - 0.090 Z^3 + 0.088 Z^4 + 0.181 Z^5 + 0.096 Z^6, \qquad Z = 1 - \frac{2D}{d_{max}} \]

Here \(C_{3000}\) is the value of \(C_D\) at 3000 km.

For a hop of length D up to dmax this is the MUF of that hop; beyond dmax the Recommendation takes
F2(dmax)MUF. The Recommendation adds a term in the gyrofrequency, (fH/2)(1 − D/dmax), which is left
out here at every distance: what is computed is the basic MUF of the ordinary wave, and no model of
the magnetic field is needed. foE is taken from PyIRI at the same index as foF2 (it depends on the
solar flux rather than on IG12, and enters only through x).

The expressions for B, dmax, C_D and x, as written above and in the code, were compared with the
source of ITURHFProp, the program of ITU-R Study Group 3 for Recommendation P.533, whose equations
(3) to (6) for the F2 basic MUF are these same ones (file `P533/Src/P533/MUFBasic.c`, revision
8201759 of May 2025 of github.com/ITU-R-Study-Group-3/ITU-R-HF). They agree term by term. The way that
program applies them differs from the reading of P.1240-2 made here in three respects:

- it finds the number of hops by geometry, from a mirror reflection height of 1490/M(3000)F2 − 176 km
  (500 km at most) at the middle of the path and a minimum elevation of 3°, with hops of 4000 km at
  most; that gives hops of about 2900 to 4000 km for heights of 250 to 500 km;
- it takes dmax at the middle of the path, limited to 4000 km, and uses it at both control points;
- at each control point it evaluates the MUF for the hop length d0 rather than for dmax, and keeps
  the term in the gyrofrequency, (fH/2)(1 − d0/dmax), which for these paths is of the order of
  0.1 to 0.2 MHz.

No numerical comparison with the output of that program was made.

**As applied.** In section 6.2 the short path is taken in the fewest hops of at most 3,000 km. The
points of reflection are the middle of the path for one hop, and the middle of the first and of the
last hop for more; at each, the MUF is that of the formula for the length of the hop, with dmax
limited to 3,000 km. For a hop of 3,000 km the formula reduces to B · foF2, the MUF(3000).

Sections 6.1 and 6.3 use the predictions of the data set: for every pair of beacon and locator, the
MUF of the short path and of the long path, each at the control points of its first and last hop,
with dmax limited to 3,000 km. The limit corresponds to take-off angles of a few degrees, closer to
what stations achieve than the longest hop of the formula. The pilot compared five computations of
the path MUF and found that they change the mean score by 0.013 at most
([section 3 of the pilot](PILOT.md#3-five-computations-of-the-path-muf)).

**Not represented.** E and F1 modes, though the paths of section 6.2 begin at 1,000 km; the
extraordinary wave; paths off the great circle; transequatorial modes; sporadic E; and absorption.
The value computed is the basic MUF; the Recommendation gives ratios of 1.10 to 1.35 between the
operational and the basic MUF of F2 modes, by season, time of day and power, which are not applied.

The value given to a UTC hour is that of the median maps at the hour itself, while the reports of
that hour cover the sixty minutes after it.

## 5. Observation and scoring

### 5.1 Testable and heard

The unit is a beacon, a skimmer, a band and an hour. A beacon is on the air whether or not anybody
is on the band, so that an hour without a report can be read.

- **Testable**: the skimmer reported something on the band in that hour, and the beacon was reported
  that day by some skimmer on any of its five frequencies.
- **Heard**: the skimmer reported the beacon in that hour.

A pair is a beacon, a skimmer, a band and a year. A pair is used when it has at least 20 testable
hours heard and 20 not heard. Only one direction exists, from the beacon to the skimmer.

This control is necessary and not sufficient. A testable hour not heard can be a closed band, a
signal below the decoding threshold or masked by stronger ones, a skimmer busy elsewhere in its
passband, or a beacon off for part of a day in which it was reported. It inflates the apparent false
alarms of every predictor alike, so only differences between predictors are interpreted.

Section 6.2 also judges the same paths by the stations within 500 km of the beacon
([there](#by-stations)).

### 5.2 Score

Each predictor gives every testable hour a number. The score is the area under the ROC curve (AUC):
the probability that an hour heard has a higher number than one not heard, ties counting half
(Mann-Whitney statistic). 0.5 is chance, 1 perfect separation. It needs no threshold, so a predictor
gains nothing by being biased upwards.

The number is the predicted MUF over the frequency of the band.

Besides all the testable hours, the **hours in doubt**, or on the edge, are scored apart: those in
which, for the pair and year, the beacon was heard on 10 % to 90 % of the days of that month at that
hour ([section 6.2](#hours-in-doubt)). No predictor takes part in choosing them. The pilot chose them
with the median MUF instead, which favours a predictor that does not follow the median; what that
changes is shown in [section 6.2](#corrections).

### 5.3 Uncertainty

The hours of a day are not independent: a band open at 14 UTC is likely to be open at 15. The unit
resampled is therefore the day. A resample of a year draws, with replacement, as many days as the year
has, and every testable hour of a drawn day comes with it. 2,000 resamples are drawn for each year,
with a fixed seed. Within a year the same resamples are used for every pair, so that what a day has
in common across them stays in common.

In each resample the AUC of each predictor is recomputed over the same hours, and so are the
differences between predictors. The interval reported is the 2.5 to 97.5 percentile range of the
resamples; no correction of the percentile interval is applied. A difference is called clear when
its interval leaves zero out.

Over the pairs the mean of each score and of each difference is formed, resample by resample. The
mean gives every pair the same weight whatever its number of hours: the question asked is whether a
predictor does better across pairs, not across hours, which would let the busiest pairs decide.

What the intervals do not cover is in section 8.1.

## 6. Results

<a id="613-five-bands-and-sixteen-years"></a>

### 6.1 Five bands and sixteen years

The data set covers nine bands for stations, five for the beacons, and 2011 to 2026 for the
predictions ([DATASET.md](DATASET.md)). The first question put to it repeats, on all of it, one of the
pilot ([section 5.9 of the pilot](PILOT.md#59-hours-given-as-closed-that-the-tec-correction-opens)): the share of hours in which the beacon is heard, by what the
median MUF and the TEC-corrected MUF say. "Closed" is a MUF below 0.85 of the lower edge of the band;
hours with the beacon reported somewhere that day, pairs more than 4000 km apart with the beacon heard
at least once in the year; 106.8 million hours in all.

| Band | Hours (millions) | Both open | Median closed, TEC open | Median open, TEC closed | Both closed |
|---|---|---|---|---|---|
| 20 m | 38.6 | 4.89 % | 3.69 % | 2.65 % | 1.75 % |
| 17 m | 23.4 | 6.95 % | 5.57 % | 3.71 % | 2.00 % |
| 15 m | 22.6 | 5.99 % | 4.02 % | 2.75 % | 1.19 % |
| 12 m | 10.7 | 8.74 % | 5.33 % | 3.60 % | 1.48 % |
| 10 m | 11.5 | 6.46 % | 3.18 % | 2.22 % | 0.55 % |

On every band the four shares fall in the same order as in the pilot. The hours that the
correction opens are heard two to six times as often as those it leaves closed, and the hours it
closes about half as often as those it leaves open; the contrast grows with frequency, as it should
if the MUF matters more the higher the band. These are sums of hours without intervals, over pairs
that are not the 833 of the pilot, and with a looser condition for a testable hour; they show that
the pattern is not particular to two bands and three years, and no more than that. The scores with
intervals are those of section 6.2, on the paths that have an ionosonde.

<a id="614-the-ionosonde-the-tec-correction-and-the-median-on-the-same-paths"></a>

### 6.2 The ionosonde, the TEC correction and the median on the same paths

The pilot compared the predictors of foF2 with the foF2 measured
([sections 5.2 and 5.10 of the pilot](PILOT.md#52-fof2-day-by-day)). Here they are taken to the path
and judged by what was heard, in the regions where ionosondes, beacons and receivers are dense.

An earlier form of this section took the hours "on the edge" as those in which the MUF with the
median lies within 15 % of the band, used the foF2 of the ionosonde as measured, without carrying it
to the point of reflection, and used for 2026 the solar index of the indices file, which is a
forecast. An outside review pointed out the three, and each was put to the test; what follows is the
result with them corrected. What each correction changed is given under "What the corrections
changed".

#### Ionosondes { #ionosondes-used }

Values of foF2 were requested from GIRO for 2011 to 2026 and for every station code known to us
(those listed by the station table of prop.kc2g.com, which gives only codes and places, and
others): 73 stations returned data, 4.58 million hours with foF2 (`sondes`, [DATASET.md](DATASET.md)).
The value of an hour is the median of the soundings from hh:00 to hh:59, the hour over which reports
are counted.

#### Paths { #paths-used }

Short path only, from 1,000 km up to three hops. The geometry is fixed: the fewest hops of
at most 3,000 km, and as points of reflection the middle of the path for one hop and the middle of
the first and of the last hop for more. A pair of beacon and locator is used in a year when each of
those points has an ionosonde with at least 1,000 hours of that year within 1,000 km; the nearest one
is taken. Between 52 (2011) and 312 (2026) pairs of beacon and locator a year.

#### Predictors { #five-predictors }

At each point the MUF for the length of the hop by Recommendation ITU-R P.1240-2
(section 4), with M(3000)F2 and foE of the monthly median in all of them. They differ in foF2 and in
nothing else. The MUF of the path is the lower of the two points.

| Name | foF2 at the point |
|---|---|
| Median | the monthly median |
| TEC | the monthly median corrected by TEC (section 3) |
| Ionosonde | as measured in that hour by the ionosonde of the point |
| Carried | the same, times the ratio of the monthly median at the point to that at the ionosonde, in the same hour |
| Carried by TEC | the same, with the ratio of the medians corrected by TEC |

#### Hours { #hours-scored }

From 1 January 2011 to 7 December 2026, the last day of the archive of spots used. The
skimmer reported something on the band, the beacon was reported by someone that day, and the
predictions exist: 18.4 of the 25.2 million hours with the first two have a sounding (73.1 %).
Scoring and intervals as in sections 5.2 and 5.3; a pair is a beacon, a skimmer, a band and a year.

#### Hours on the edge { #hours-in-doubt }

An hour is on the edge when, for that pair and year, the beacon was heard on
10 % to 90 % of the days of that month at that hour: hours that are neither almost always open nor
almost always closed. No predictor takes part in choosing them. They are chosen with the observation
that is then predicted, of the same month and year: this sets aside the hours that hardly vary and
treats every predictor alike, so it bears on the level of the scores and not on the differences
between predictors. Choosing them from the other years instead has not been tried.

#### The five compared { #main-result }

Heard: the skimmer reported the beacon. Mean separation (AUC); differences with 95 % intervals.

| Hours | Pairs | Median | TEC | Ionosonde | Carried | Carried by TEC |
|---|---|---|---|---|---|---|
| All | 5,392 | 0.659 | 0.675 | 0.687 | 0.692 | 0.693 |
| Edge | 4,947 | 0.557 | 0.590 | 0.613 | 0.615 | 0.618 |

| Hours | TEC − median | Ionosonde − TEC | Carried − ionosonde | Carried by TEC − carried |
|---|---|---|---|---|
| All | +0.015 [+0.014, +0.016] | +0.013 [+0.012, +0.013] | +0.004 [+0.004, +0.004] | +0.002 [+0.001, +0.002] |
| Edge | +0.033 [+0.031, +0.035] | +0.023 [+0.022, +0.025] | +0.002 [+0.002, +0.002] | +0.002 [+0.002, +0.003] |

![Score of each of four predictors, over all hours and over the hours on the edge](assets/charts/scores-light.svg#only-light)
![Score of each of four predictors, over all hours and over the hours on the edge](assets/charts/scores-dark.svg#only-dark)

The order median, TEC, ionosonde holds over all hours and over the edge. The TEC correction gives
0.015 of the 0.028 that the ionosonde gains on the median over all hours, and 0.033 of 0.056 on the
edge: somewhat more than half in both. Carrying the foF2 of the ionosonde to the point adds a little,
and carrying it with the TEC-corrected medians a little more; the last is the best of the five, or
within 0.001 of the best, in every class of the table by distance below.

#### Without 2026 { #without-2026 }

Without 2026, whose solar index is estimated (see below): 0.657, 0.672, 0.683, 0.687 and 0.689 over
all hours (4,587 pairs); 0.556, 0.588, 0.610, 0.612 and 0.614 on the edge (4,208 pairs).

#### By the distance from the point to its ionosonde { #by-distance }

The farther of the two for more than one hop.
Scores with TEC, with the ionosonde as measured and carried by TEC:

| Hops | Distance (km) | Pairs | All hours: TEC | Ionosonde | Carried by TEC | Pairs | Edge: TEC | Ionosonde | Carried by TEC |
|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 to 250 | 504 | 0.645 | 0.674 | 0.675 | 457 | 0.574 | 0.612 | 0.613 |
| 1 | 250 to 500 | 1,051 | 0.648 | 0.669 | 0.669 | 976 | 0.579 | 0.608 | 0.608 |
| 1 | 500 to 750 | 608 | 0.710 | 0.725 | 0.731 | 569 | 0.624 | 0.652 | 0.658 |
| 1 | 750 to 1,000 | 330 | 0.596 | 0.590 | 0.601 | 309 | 0.552 | 0.561 | 0.566 |
| 2 | 0 to 250 | 52 | 0.758 | 0.779 | 0.778 | 48 | 0.617 | 0.643 | 0.644 |
| 2 | 250 to 500 | 933 | 0.681 | 0.695 | 0.697 | 863 | 0.593 | 0.612 | 0.614 |
| 2 | 500 to 750 | 599 | 0.669 | 0.681 | 0.686 | 537 | 0.581 | 0.602 | 0.607 |
| 2 | 750 to 1,000 | 324 | 0.664 | 0.664 | 0.669 | 296 | 0.581 | 0.588 | 0.594 |
| 3 | 500 to 750 | 160 | 0.714 | 0.734 | 0.739 | 142 | 0.601 | 0.634 | 0.642 |
| 3 | 750 to 1,000 | 831 | 0.721 | 0.720 | 0.738 | 750 | 0.604 | 0.627 | 0.639 |

![Advantage of the ionosonde over the TEC correction by distance, hours on the edge, with 95 % intervals](assets/charts/distance-light.svg#only-light)
![Advantage of the ionosonde over the TEC correction by distance, hours on the edge, with 95 % intervals](assets/charts/distance-dark.svg#only-dark)

Ionosonde as measured minus TEC, one hop: +0.028 [+0.026, +0.031], +0.022 [+0.020, +0.023], +0.015
[+0.013, +0.018] and −0.006 [−0.010, −0.003] over all hours, from the nearest class to the farthest;
+0.038 [+0.034, +0.041], +0.028 [+0.026, +0.031], +0.028 [+0.025, +0.031] and +0.008 [+0.005, +0.012]
on the edge. On the edge the advantage of the ionosonde as measured is 0.03 to 0.04 up to 750 km and
0.01 beyond; over all hours it falls with each class and is gone beyond 750 km, where the ionosonde as
measured is level with TEC (two and three hops) or below it (one hop). Carried by TEC, the ionosonde
is above TEC in every class of the table, by 0.005 at the least, and is the highest of the three
columns in every class but one (two hops within 250 km over all hours, 0.778 against 0.779 as
measured). The gain from carrying it grows with the distance, to
0.011 on one hop and 0.018 on three hops at 750 to 1,000 km, all hours.

#### Leaving out one ionosonde at a time { #leaving-one-out }

Ten ionosondes carry more than half of the hours. The
comparison was repeated ten times, each without the paths that use one of them (JR055, MHJ45, EA036,
AT138, IF843, AL945, TR169, FF051, PRJ18, DB049). Over the ten, TEC minus median is +0.014 to +0.017
over all hours and +0.030 to +0.035 on the edge; ionosonde minus TEC, +0.011 to +0.015 and +0.022 to
+0.025. Every interval stays clear of zero, the order of the five predictors is the same in each, and
so is the sign of both differences in every class of hops and distance. The scores themselves move
more than the differences: the best of the five is 0.683 without Millstone Hill and 0.700 without
Idaho, against 0.693.

Some classes of the table above rest largely on one ionosonde, on the edge:

| Class | Pairs | Ionosonde − TEC | Without | Pairs | Ionosonde − TEC |
|---|---|---|---|---|---|
| 1 hop, 0 to 250 km | 457 | +0.038 | Juliusruh (JR055) | 144 | +0.032 [+0.027, +0.037] |
| 1 hop, 750 to 1,000 km | 309 | +0.008 | Idaho (IF843) | 152 | +0.016 [+0.010, +0.022] |
| 2 hops, 0 to 250 km | 48 | +0.026 | El Arenosillo (EA036) | 0 | |
| 3 hops, all | 892 | +0.025 | Millstone Hill (MHJ45) | 216 | +0.022 [+0.017, +0.028] |
| 3 hops, 750 to 1,000 km | 750 | +0.023 | Fairford (FF051) | 396 | +0.016 [+0.010, +0.022] |

The advantage of the ionosonde beyond 750 km on one hop is therefore between 0.008 and 0.016, smaller
than within 750 km in either case; the class of two hops within 250 km is one ionosonde. This says
that the result does not rest on any one of the ten; it does not turn the intervals into intervals
between places.

#### By the side on which the ionosonde lies { #by-direction }

The classes of distance take no account of direction,
though the layer changes faster with latitude than with longitude. The paths of one hop were divided
by whether the ionosonde is farther from the point in latitude than in longitude, both in kilometres
("north or south"), or not ("east or west"). Hours on the edge:

| Ionosonde | Distance (km) | Pairs | TEC | Ionosonde | Carried | Carried by TEC | Ionosonde − TEC | Carried − ionosonde |
|---|---|---|---|---|---|---|---|---|
| North or south | 0 to 250 | 172 | 0.559 | 0.588 | 0.588 | 0.589 | +0.029 [+0.023, +0.036] | 0.000 [−0.001, +0.001] |
| North or south | 250 to 500 | 611 | 0.572 | 0.600 | 0.598 | 0.599 | +0.027 [+0.024, +0.030] | −0.002 [−0.002, −0.001] |
| North or south | 500 to 750 | 395 | 0.632 | 0.664 | 0.663 | 0.666 | +0.031 [+0.027, +0.035] | −0.001 [−0.002, +0.001] |
| North or south | 750 to 1,000 | 62 | 0.609 | 0.619 | 0.619 | 0.625 | +0.010 [+0.002, +0.019] | 0.000 [−0.003, +0.002] |
| North or south | all | 1,240 | 0.591 | 0.619 | 0.618 | 0.620 | +0.028 [+0.026, +0.030] | −0.001 [−0.002, 0.000] |
| East or west | 0 to 250 | 285 | 0.583 | 0.626 | 0.627 | 0.627 | +0.043 [+0.039, +0.046] | +0.002 [+0.001, +0.002] |
| East or west | 250 to 500 | 365 | 0.591 | 0.621 | 0.622 | 0.623 | +0.030 [+0.026, +0.033] | +0.001 [0.000, +0.002] |
| East or west | 500 to 750 | 174 | 0.605 | 0.627 | 0.635 | 0.638 | +0.022 [+0.017, +0.027] | +0.008 [+0.007, +0.010] |
| East or west | 750 to 1,000 | 247 | 0.538 | 0.546 | 0.548 | 0.551 | +0.008 [+0.004, +0.012] | +0.003 [+0.001, +0.004] |
| East or west | all | 1,071 | 0.579 | 0.606 | 0.609 | 0.610 | +0.027 [+0.025, +0.029] | +0.003 [+0.002, +0.003] |

Over all distances the advantage of the ionosonde on TEC is the same on both sides, 0.028 and 0.027. By
class it is larger to the east or west within 250 km and larger to the north or south at 500 to 750
km: no steady effect of direction shows. The two groups are different paths and largely different
ionosondes, so the comparison between them is not a clean one. Carrying the foF2 with the ratio of the
medians helps when the ionosonde lies east or west, where the difference between the two places is
mostly one of local time, which the median describes, and does nothing when it lies north or south;
the step with the TEC-corrected medians adds on both sides. Paths of two and three hops were not
divided.

#### Paths at high latitudes { #high-latitudes }

Two ways of taking them, both fixed before the scores were seen. By the path: those that reach 60°
of magnetic latitude somewhere along the short path, the ends included. By the ionosonde: those with
Tromsø, Gakona or Norilsk at one of their points. All are in the north; no ionosonde of the study
lies beyond 35° S.

| Paths | Hours | Pairs | Median | TEC | Ionosonde | Carried | Carried by TEC | TEC − median | Ionosonde − TEC |
|---|---|---|---|---|---|---|---|---|---|
| Reaching 60° of magnetic latitude | All | 835 | 0.699 | 0.723 | 0.725 | 0.737 | 0.741 | +0.023 [+0.021, +0.025] | +0.002 [−0.001, +0.004] |
| Reaching 60° of magnetic latitude | Edge | 749 | 0.556 | 0.606 | 0.630 | 0.636 | 0.642 | +0.050 [+0.046, +0.054] | +0.024 [+0.020, +0.027] |
| With an auroral ionosonde | All | 280 | 0.706 | 0.734 | 0.705 | 0.738 | 0.746 | +0.028 [+0.024, +0.031] | −0.029 [−0.035, −0.024] |
| With an auroral ionosonde | Edge | 241 | 0.543 | 0.606 | 0.620 | 0.632 | 0.642 | +0.064 [+0.056, +0.070] | +0.013 [+0.004, +0.021] |

The TEC correction gains more here than over all the pairs: 0.050 and 0.064 on the edge, against
0.033. On the paths that reach 60° the ionosonde keeps on the edge the advantage it has elsewhere
(0.024), and over all hours it is level with TEC as measured and above it when carried. Of those 835
pairs 619 are of three hops, most with the ionosonde beyond 750 km, and that class behaves so at any
latitude (table by distance): the two cannot be told apart here.

With an auroral ionosonde the two definitions part. Over all hours its foF2 as measured does no
better than the median, and is below the TEC correction by 0.029; on the edge it keeps half of its
usual advantage. Carried to the point it gains 0.034 and, carried by TEC, is the best of the five.
That carrying repairs it suggests that what fails is the place and not the measurement: the layer
changes fast with latitude there, and the ionosonde stands away from the point of reflection. Whether
the automatic scaling of foF2 under auroral conditions also takes part was not examined.

#### Paths with the middle south of the equator { #south }

They are few: 39 usable pairs, on ten combinations
of beacon and ionosondes, nearly all in South America at low latitudes (the beacons of Caracas, Lima
and Buenos Aires with the ionosondes of Boa Vista, Jicamarca, Campo Grande and Santa Maria), and the
rest from Australia and South Africa. Of the 37 pairs with hours on the edge, 31 are of two hops with
the farther ionosonde 750 to 1,000 km from its point; none is on 10 m.

| Hours | Pairs | Median | TEC | Ionosonde | Carried | Carried by TEC | TEC − median | Ionosonde − TEC | Carried − ionosonde |
|---|---|---|---|---|---|---|---|---|---|
| All | 39 | 0.637 | 0.638 | 0.616 | 0.638 | 0.642 | +0.001 [−0.004, +0.006] | −0.022 [−0.030, −0.014] | +0.023 [+0.019, +0.027] |
| Edge | 37 | 0.568 | 0.580 | 0.563 | 0.581 | 0.587 | +0.012 [+0.006, +0.018] | −0.016 [−0.026, −0.007] | +0.017 [+0.012, +0.023] |

Here the order of the rest of the study does not hold. The ionosonde as measured is below the TEC
correction, and below the median; carried to the point it is level with TEC, and carried by TEC it is
the best of the five by a small margin. The TEC correction gains on the median on the edge, by a
third of what it gains over all the pairs, and nothing over all hours. Latitude and distance cannot
be told apart in so few pairs: these are ionosondes far from the point, across the steep gradients of
the equatorial anomaly, which is where the pilot found a single ionosonde of no help and the TEC
correction weakest ([sections 5.2 and 5.10 of the pilot](PILOT.md#52-fof2-day-by-day)). What the pairs show is that the advantage of an ionosonde
over the TEC correction is not established south of the equator nor at low latitudes, and that a
distant ionosonde there has to be carried to the point to be of use.

#### By band and by year { #by-band-and-year }


| Band | All hours: median | TEC | Ionosonde | Carried by TEC | Edge: median | TEC | Ionosonde | Carried by TEC |
|---|---|---|---|---|---|---|---|---|
| 10 m | 0.713 | 0.731 | 0.746 | 0.753 | 0.558 | 0.610 | 0.644 | 0.649 |
| 12 m | 0.655 | 0.674 | 0.693 | 0.701 | 0.551 | 0.596 | 0.623 | 0.630 |
| 15 m | 0.681 | 0.698 | 0.710 | 0.717 | 0.558 | 0.597 | 0.621 | 0.627 |
| 17 m | 0.666 | 0.681 | 0.692 | 0.697 | 0.559 | 0.588 | 0.609 | 0.614 |
| 20 m | 0.624 | 0.636 | 0.646 | 0.649 | 0.556 | 0.577 | 0.597 | 0.599 |

Both differences fall from 10 m to 20 m.

By year, every year from 2011 to 2026:

**All hours.**

| Year | Pairs | Median | TEC | Ionosonde | Carried by TEC | TEC − median | Ionosonde − TEC |
|---|---|---|---|---|---|---|---|
| 2011 | 3 | 0.637 | 0.636 | 0.617 | 0.642 | 0.000 [−0.021, +0.019] | −0.019 [−0.054, +0.015] |
| 2012 | 23 | 0.534 | 0.544 | 0.575 | 0.572 | +0.010 [−0.003, +0.023] | +0.031 [+0.019, +0.044] |
| 2013 | 33 | 0.569 | 0.595 | 0.598 | 0.596 | +0.026 [+0.016, +0.033] | +0.003 [−0.007, +0.013] |
| 2014 | 238 | 0.615 | 0.629 | 0.631 | 0.637 | +0.014 [+0.009, +0.019] | +0.001 [−0.003, +0.006] |
| 2015 | 226 | 0.636 | 0.649 | 0.668 | 0.674 | +0.013 [+0.009, +0.018] | +0.018 [+0.014, +0.022] |
| 2016 | 193 | 0.678 | 0.696 | 0.708 | 0.715 | +0.018 [+0.014, +0.022] | +0.012 [+0.007, +0.016] |
| 2017 | 238 | 0.636 | 0.653 | 0.668 | 0.673 | +0.017 [+0.012, +0.022] | +0.015 [+0.011, +0.020] |
| 2018 | 238 | 0.665 | 0.675 | 0.677 | 0.684 | +0.010 [+0.007, +0.014] | +0.002 [−0.003, +0.006] |
| 2019 | 266 | 0.669 | 0.685 | 0.685 | 0.694 | +0.016 [+0.012, +0.019] | +0.001 [−0.004, +0.005] |
| 2020 | 209 | 0.700 | 0.704 | 0.718 | 0.723 | +0.005 [0.000, +0.009] | +0.014 [+0.007, +0.021] |
| 2021 | 456 | 0.660 | 0.675 | 0.694 | 0.701 | +0.015 [+0.012, +0.018] | +0.019 [+0.015, +0.022] |
| 2022 | 622 | 0.652 | 0.669 | 0.684 | 0.689 | +0.016 [+0.013, +0.019] | +0.015 [+0.012, +0.018] |
| 2023 | 568 | 0.665 | 0.684 | 0.693 | 0.699 | +0.019 [+0.015, +0.023] | +0.009 [+0.006, +0.012] |
| 2024 | 577 | 0.651 | 0.662 | 0.677 | 0.681 | +0.012 [+0.008, +0.015] | +0.014 [+0.012, +0.017] |
| 2025 | 697 | 0.666 | 0.683 | 0.692 | 0.697 | +0.018 [+0.014, +0.021] | +0.008 [+0.006, +0.010] |
| 2026 | 805 | 0.676 | 0.692 | 0.712 | 0.718 | +0.016 [+0.012, +0.020] | +0.020 [+0.017, +0.023] |
| All | 5,392 | 0.659 | 0.675 | 0.687 | 0.693 | +0.015 [+0.014, +0.016] | +0.013 [+0.012, +0.013] |

**Hours on the edge.**

| Year | Pairs | Median | TEC | Ionosonde | Carried by TEC | TEC − median | Ionosonde − TEC |
|---|---|---|---|---|---|---|---|
| 2011 | 2 | 0.546 | 0.550 | 0.524 | 0.549 | +0.005 [−0.031, +0.040] | −0.026 [−0.082, +0.036] |
| 2012 | 23 | 0.509 | 0.539 | 0.573 | 0.568 | +0.030 [+0.012, +0.047] | +0.034 [+0.018, +0.051] |
| 2013 | 30 | 0.505 | 0.530 | 0.527 | 0.529 | +0.025 [+0.012, +0.037] | −0.003 [−0.016, +0.011] |
| 2014 | 219 | 0.543 | 0.574 | 0.582 | 0.587 | +0.030 [+0.023, +0.037] | +0.008 [+0.003, +0.014] |
| 2015 | 205 | 0.555 | 0.589 | 0.619 | 0.624 | +0.034 [+0.027, +0.040] | +0.029 [+0.022, +0.036] |
| 2016 | 178 | 0.563 | 0.603 | 0.624 | 0.630 | +0.039 [+0.032, +0.045] | +0.021 [+0.015, +0.028] |
| 2017 | 216 | 0.535 | 0.567 | 0.595 | 0.597 | +0.033 [+0.026, +0.039] | +0.027 [+0.022, +0.033] |
| 2018 | 217 | 0.537 | 0.560 | 0.584 | 0.588 | +0.023 [+0.018, +0.028] | +0.024 [+0.018, +0.030] |
| 2019 | 238 | 0.549 | 0.581 | 0.599 | 0.606 | +0.032 [+0.026, +0.036] | +0.019 [+0.013, +0.025] |
| 2020 | 191 | 0.560 | 0.580 | 0.605 | 0.610 | +0.020 [+0.013, +0.026] | +0.025 [+0.015, +0.034] |
| 2021 | 414 | 0.548 | 0.577 | 0.608 | 0.614 | +0.029 [+0.025, +0.034] | +0.031 [+0.027, +0.035] |
| 2022 | 576 | 0.560 | 0.591 | 0.617 | 0.622 | +0.031 [+0.026, +0.035] | +0.027 [+0.023, +0.031] |
| 2023 | 532 | 0.564 | 0.603 | 0.620 | 0.625 | +0.039 [+0.032, +0.045] | +0.018 [+0.014, +0.022] |
| 2024 | 527 | 0.567 | 0.595 | 0.619 | 0.622 | +0.027 [+0.022, +0.033] | +0.024 [+0.020, +0.028] |
| 2025 | 640 | 0.563 | 0.600 | 0.615 | 0.619 | +0.037 [+0.032, +0.043] | +0.016 [+0.013, +0.019] |
| 2026 | 739 | 0.560 | 0.601 | 0.632 | 0.637 | +0.040 [+0.034, +0.046] | +0.031 [+0.026, +0.036] |
| All | 4,947 | 0.557 | 0.590 | 0.613 | 0.618 | +0.033 [+0.031, +0.035] | +0.023 [+0.022, +0.025] |

On the edge the TEC correction is clearly above the median in every year from 2012 on, by 0.020 to
0.040, and the ionosonde clearly above the TEC correction in 2012 and in every year from 2014 on, by
0.008 (2014) to 0.034 (2012). Over all hours the ionosonde as measured is not clearly above TEC in
2011, 2013, 2014, 2018 and 2019, and the TEC correction not clearly above the median in 2011 and 2012.
The first three years have few pairs: 3, 23 and 33 over all hours. No year reverses the order with an
interval clear of zero.

#### Judged by the stations near the beacon { #by-stations }

The same pairs and hours, with "heard" as some station
within 500 km of the beacon reported by the same skimmer, or as either that or the beacon; the edge
is chosen with the same observation.

| Heard | Hours | Pairs | Median | TEC | Ionosonde | Carried by TEC | TEC − median | Ionosonde − TEC |
|---|---|---|---|---|---|---|---|---|
| Beacon | All | 5,392 | 0.659 | 0.675 | 0.687 | 0.693 | +0.015 [+0.014, +0.016] | +0.013 [+0.012, +0.013] |
| Beacon or stations | All | 8,440 | 0.692 | 0.703 | 0.706 | 0.712 | +0.011 [+0.009, +0.012] | +0.003 [+0.001, +0.004] |
| Stations | All | 7,769 | 0.686 | 0.693 | 0.690 | 0.695 | +0.007 [+0.005, +0.009] | −0.003 [−0.005, −0.001] |
| Beacon | Edge | 4,947 | 0.557 | 0.590 | 0.613 | 0.618 | +0.033 [+0.031, +0.035] | +0.023 [+0.022, +0.025] |
| Beacon or stations | Edge | 8,008 | 0.578 | 0.604 | 0.616 | 0.621 | +0.026 [+0.024, +0.028] | +0.013 [+0.011, +0.014] |
| Stations | Edge | 7,166 | 0.565 | 0.585 | 0.590 | 0.594 | +0.020 [+0.018, +0.022] | +0.005 [+0.003, +0.008] |

The order is the same with the three observations on the edge, with smaller differences the more the
observation rests on stations. Over all hours and judged by stations alone, the ionosonde as measured
is below TEC (−0.003) and carried by TEC it is above (0.695 against 0.693). Unlike the pilot ([section 5.12 of the pilot](PILOT.md#512-the-same-paths-judged-by-the-beacon-by-the-stations-and-by-either)), on
these shorter paths between dense regions the gain of the TEC correction is measurable with stations.

#### By time of day, geomagnetic activity and season { #by-conditions }

Judged by the beacon; hours on the edge. Nearly
all of these paths are in the northern hemisphere.

| Hours | Pairs | Median | TEC | Ionosonde | TEC − median | Ionosonde − TEC |
|---|---|---|---|---|---|---|
| Sun up at both ends | 4,345 | 0.538 | 0.568 | 0.590 | +0.030 [+0.028, +0.032] | +0.022 [+0.020, +0.024] |
| Sun down at both ends | 2,257 | 0.594 | 0.641 | 0.678 | +0.047 [+0.044, +0.049] | +0.037 [+0.035, +0.040] |
| Kp of 4 or more | 1,647 | 0.538 | 0.605 | 0.636 | +0.068 [+0.059, +0.075] | +0.030 [+0.025, +0.035] |
| November to February | 3,619 | 0.569 | 0.593 | 0.624 | +0.024 [+0.021, +0.026] | +0.031 [+0.029, +0.033] |
| March, April, September, October | 3,574 | 0.570 | 0.617 | 0.642 | +0.048 [+0.044, +0.051] | +0.025 [+0.023, +0.027] |
| May to August | 2,920 | 0.543 | 0.588 | 0.611 | +0.045 [+0.042, +0.048] | +0.023 [+0.020, +0.025] |

The order is the same in the six parts, and over all the hours of each as well. The gain of the TEC
correction is largest with Kp of 4 or more, twice that of all the hours, and smallest from November to
February, the only part in which the ionosonde gains more on TEC than TEC on the median. The
differences are larger by night than by day.

#### The hours without a sounding { #without-sounding }

Of the hours with the first two predictions, those left out for
want of a sounding differ from those kept mainly in the time of day:

| | Hours (millions) | Beacon heard | Sun up at both ends | Mean Kp | Kp of 5 or more |
|---|---|---|---|---|---|
| Without a sounding | 6.76 | 13.5 % | 42.0 % | 1.87 | 2.71 % |
| With one | 18.41 | 17.8 % | 51.1 % | 1.86 | 2.22 % |

Night is under-represented among the hours scored; disturbed hours, hardly. By night the differences
are larger than by day, so the hours left out do not come from a part in which the order fails among
the hours measured; what the ionosonde would have given in the hours it did not measure is not known.

#### With the M(3000)F2 scaled by the ionosonde { #own-factor }

In all of the above the factor that takes foF2 to the
MUF is that of the monthly median. For the 48 ionosondes that the paths use, foF2, MUF(3000) and
their ratio M(D) were retrieved again from GIRO, one request for each station and the whole period
(`sonde_muf`). Two more predictors were scored on the hours that have them (18.3 of the 18.4
million): the ionosonde without failed scalings, and the same with its own M(D) in place of the
M(3000)F2 of the median.

A sounding was set aside as a failed scaling when its foF2 was more than 30 % away from the median
foF2 of the soundings of the station within an hour and a half before and after it: 116,197 of 21.2
million soundings that pass the confidence score (0.55 %). Only foF2 was examined. Setting them aside changes no mean score by more than 0.001. The foF2 of this second
retrieval gives the same scores as the first.

Own M(D) minus the M(3000)F2 of the median, with the same foF2:

| Hops | Distance (km) | All hours | Edge |
|---|---|---|---|
| 1 | 0 to 250 | +0.006 [+0.004, +0.007] | +0.003 [+0.001, +0.005] |
| 1 | 250 to 500 | 0.000 [−0.001, +0.001] | +0.001 [0.000, +0.002] |
| 1 | 500 to 750 | 0.000 [−0.001, +0.001] | +0.001 [0.000, +0.002] |
| 1 | 750 to 1,000 | +0.008 [+0.006, +0.010] | +0.007 [+0.005, +0.010] |
| 2 | 0 to 250 | 0.000 [−0.003, +0.003] | +0.001 [−0.004, +0.006] |
| 2 | 250 to 500 | −0.007 [−0.008, −0.006] | −0.004 [−0.005, −0.003] |
| 2 | 500 to 750 | −0.010 [−0.011, −0.009] | −0.007 [−0.008, −0.005] |
| 2 | 750 to 1,000 | −0.004 [−0.006, −0.003] | −0.002 [−0.004, 0.000] |
| 3 | 500 to 750 | −0.017 [−0.020, −0.015] | −0.009 [−0.013, −0.005] |
| 3 | 750 to 1,000 | −0.008 [−0.009, −0.007] | +0.001 [0.000, +0.003] |
| all | | −0.003 [−0.004, −0.003] | −0.001 [−0.001, 0.000] |

The factor scaled by the ionosonde helps a little on one hop and does harm on two and three; over all
pairs it is not better than that of the median.

Values of M(D) that cannot be are few and do not explain it. Of 3.57 million hours with M(D), 14,136
(0.40 %) are outside 2.2 to 4.2; the middle 98 % lies between 2.53 and 4.01, and the extremes are 1.36
and 6.55. They are spread over the stations, 1.3 % at the one with most. Leaving out every hour in
which the ionosonde of either point gave a value outside 2.2 to 4.2, the differences on the edge are
+0.002, +0.001, +0.001 and +0.006 on one hop, +0.001, −0.003, −0.006 and −0.002 on two, and −0.008 and
+0.001 on three, in the order of the table: within 0.001 of those above. The cause was not
established. On more than one hop the MUF of the path is the lower of two points, each with a factor
that varies from hour to hour more than that of the median; whether that is the reason was not
measured.

#### The solar index of 2026 { #solar-index }

The indices file carries the date 19 August 2025 in its heading, and the
copy at its source was the same on 18 and on 22 December 2026. Its Rz12 equals the smoothed sunspot
number observed (SILSO) in every month up to December 2025; from January 2026 it is a forecast, which
has the activity rise again (Rz12 112.4 in January, 119.4 in May) where the observed number fell
(104.1 and 84.7). For 2026 the indices were therefore replaced (`index-check`, `out/ig12-estimated.csv`):
Rz12 is the observed smoothed number up to May and, from June, the same 13-month mean taken over the
months that exist; IG12 is a straight line in Rz12 fitted to the file from the maximum of the cycle
(October 2024) to December 2025, IG12 = 0.8066 Rz12 + 2.22, which is within 2.4 of the file in the
twelve months of 2025. A line fitted to the falling part of the cycle before (April 2014 to December
2019) is 15 above the file in those months and was not used. The estimate runs from 86.2 in January to
57.0 in December, against 87.5 and 73.1 in the file. It is an extrapolation below the range of the
fit, its check is on months that took part in the fit, and from June to December it leans high, since
the mean then takes in months that had not yet fallen.

Against the ionosondes within 250 km of a point, the foF2 of the median was on average 0.02 to 0.17
MHz below the measured from 2011 to 2023, level in 2024, 0.12 and 0.09 MHz above it in the two halves
of 2025, where the index is observed, and 0.19 and 0.35 MHz above it in the two halves of 2026 with
the index of the file. The TEC correction carried the same offsets (0.31 and 0.27 MHz in 2026): it
follows the departures of a day from the days before it, and takes its level from the median. The
offsets after the replacement were not measured again.

#### What the corrections changed { #corrections }


| Edge chosen by | Pairs | Median | TEC | Ionosonde | Ionosonde − TEC |
|---|---|---|---|---|---|
| The MUF with the median within 15 % of the band | 4,033 | 0.573 | 0.619 | 0.668 | +0.049 |
| The mean of the three MUF within 15 % of the band | 4,113 | 0.529 | 0.569 | 0.643 | +0.074 |
| What was heard (used above) | 4,947 | 0.557 | 0.590 | 0.613 | +0.023 |

An edge chosen with the median leaves little spread in the median among the hours chosen, and little
in the TEC correction, which follows it closely; the ionosonde, which does not, is favoured. An edge
chosen with the mean of the three does the same, since two of the three are nearly one. With the first,
the advantage of the ionosonde on one hop fell from 0.118 within 250 km to 0.033 at 750 to 1,000 km,
and reached 0.160 from November to February; with the edge chosen by what was heard it is 0.038 and
0.008, and 0.031 in those months. The scores over all hours do not depend on any of this.

The replacement of the index of 2026 changed no mean score over all hours by 0.001. Carrying the foF2
of the ionosonde is the difference between the columns of the tables above.

What this does not settle: skimmers at one locator share beacon and ionosonde, so the pairs are not
independent and the intervals describe the variation between days, not between places, nor what
another set of ionosondes and receivers would give; the number of hops is fixed by the length of the
path and not by the layer of each hour; and the best mean score over all the pairs is 0.693, and 0.78 in the most favourable class, so most
of what decides reception is outside foF2 here as well.

<a id="615-the-long-path"></a>

### 6.3 The long path

Section 6.2 takes the short path only, since no ionosonde lies along the long path of those paths. The
table of predictions holds the MUF of each path apart, with the median and with the TEC correction, for
every pair of beacon and locator of the data set, 2011 to 2026 (`predictions`, [DATASET.md](DATASET.md)).
By which path a signal came is not observed; the long path can only be looked for in the hours in which
the short path is given as closed.

#### Where it shows { #long-path-where }

Hours with the MUF of the short path, with TEC, below 0.70 of the band. Share of
them in which the beacon was heard, with the MUF of the long path at or above the band and with it
below 0.85 of the band, by the length of the short path:

| Short path (km) | | 20 m | 17 m | 15 m | 12 m | 10 m |
|---|---|---|---|---|---|---|
| under 6,000 | long path open | 18.85 % | 20.08 % | 15.07 % | 15.46 % | 9.84 % |
| | long path closed | 7.19 % | 9.39 % | 6.90 % | 9.40 % | 4.86 % |
| 6,000 to 10,000 | long path open | 0.89 % | 0.51 % | 0.23 % | 0.15 % | 0.06 % |
| | long path closed | 1.05 % | 1.00 % | 0.55 % | 0.61 % | 0.23 % |
| 10,000 to 14,000 | long path open | 0.37 % | 0.22 % | 0.09 % | 0.04 % | 0.05 % |
| | long path closed | 0.55 % | 0.34 % | 0.22 % | 0.24 % | 0.10 % |
| over 14,000 | long path open | 0.83 % | 0.74 % | 0.47 % | 0.76 % | 0.03 % |
| | long path closed | 0.45 % | 0.22 % | 0.10 % | 0.11 % | 0.02 % |

Beyond 14,000 km the beacon is heard 1.8 to 7 times as often with the long path open, from 20 m to
12 m, and not on 10 m; between 6,000 and 14,000 km it is heard less often with the long path open.
Under 6,000 km, where the long path is longer than 34,000 km, the beacon is heard in 5 to 20 % of
the hours whatever the long path: there the short path is not closed as the model has it, and the
difference between the two rows is not propagation by the long path. A first count over all lengths
together showed a difference on 20 m only, which came from those short paths.

With a beacon of 100 W and a vertical antenna the long path is rare: under 1 % of the hours in which
it is given as open and the short path as closed. With the stations within 500 km of the beacon added,
the hours heard on the paths beyond 14,000 km are twice as many (16,741 against 8,506).

#### Median and TEC on the long path { #long-path-tec }

The MUF of the long path was scored as in section 5.2 over the
hours in which both predictors give the short path as closed (below 0.70 of the band), all the pairs of
a band and a year together, since few pairs have enough hours heard of their own. The paths of 6,000
to 14,000 km, on which no propagation by the long path is seen, are the control
(the files `long-ci-*.txt` among [the results](https://github.com/LU5DX/lu5dx-muf-validation/tree/main/docs/results)).

| Short path (km) | Heard | Hours (millions) | Heard | Bands and years | Median | TEC | TEC − median |
|---|---|---|---|---|---|---|---|
| over 14,000 | beacon | 4.62 | 8,506 | 42 | 0.643 | 0.654 | +0.011 [+0.007, +0.014] |
| over 14,000 | beacon or stations | 4.62 | 16,741 | 57 | 0.596 | 0.602 | +0.006 [+0.003, +0.009] |
| 6,000 to 14,000 | beacon | 20.95 | 88,059 | 67 | 0.441 | 0.452 | +0.010 [+0.009, +0.012] |
| 6,000 to 14,000 | beacon or stations | 20.95 | 216,936 | 77 | 0.479 | 0.483 | +0.004 [+0.002, +0.006] |

Judged by the beacon, beyond 14,000 km, by band: 20 m 0.552 and 0.576; 17 m 0.656 and 0.662; 15 m
0.722 and 0.735; 12 m 0.718 and 0.714; 10 m 0.631 and 0.627.

On the paths beyond 14,000 km the MUF of the long path separates the hours heard from the rest (0.64);
on the control it does not, and falls below one half (0.44): where the long path is given as open and
is not in use, the beacon is heard less often, which is what the short path in darkness would give.

Over the hours in which the short path is closed, the TEC correction scores 0.011 above the median on
the paths where long-path propagation is seen, and 0.010 above it on the paths where none is seen. A
gain of the TEC correction that is proper to the long path is therefore not established. A level of
the ionosphere common to both paths on a given day, which the TEC correction follows and the median
does not, would give the same difference in both groups; this was not tested. The TEC correction is
the only one of the two corrections to the median that can be applied on those paths, since no
ionosonde lies along them.

## 7. Conclusions

### 7.1 In short

On paths of one to three hops by the short path, in the regions with many ionosondes, beacons and
receivers, from 1 January 2011 to 7 December 2026 (section 6.2):

- The foF2 measured by an ionosonde near the point of reflection predicts what is heard better than
  the monthly median corrected by TEC, and that better than the monthly median alone: 0.687, 0.675
  and 0.659 over all hours, and 0.613, 0.590 and 0.557 over the hours in which a path is sometimes
  open and sometimes not.
- The order is the same on the five bands, in every year with enough paths, by day and by night, in
  three parts of the year, with Kp of 4 or more, and whether a path is judged by the beacon, by the
  stations near it, or by either.
- The TEC correction needs no ionosonde and gives somewhat more than half of the gain of one over the
  median. Its gain is largest in disturbed hours and smallest in the northern winter. It corrects the
  departures of a day and not the level, which it takes from the median.
- The advantage of the ionosonde over the TEC correction is about 0.03 on the hours in doubt with the
  ionosonde within 750 km of the point of reflection, and smaller, 0.01 to 0.02, from there to 1,000
  km.
- Leaving out, one at a time, each of the ten ionosondes that carry more than half of the hours moves
  neither difference by more than 0.003.
- Nearly all of this is the northern hemisphere at mid-latitudes. On the 39 pairs with the middle of
  the path south of the equator, most of them at low latitudes in South America with the ionosonde
  far from the point, the order does not hold: the ionosonde as measured is below the TEC correction
  (by 0.016 on the hours in doubt), and only carried to the point does it reach it.
- At high latitudes the order holds on the hours in doubt, and the TEC correction gains most (0.050
  to 0.064 over the median). An auroral ionosonde as measured does no better than the median over all
  hours, and is the best of the five once carried to the point.
- An ionosonde away from the point serves better when its foF2 is carried to the point with the
  TEC-corrected maps: that combination is the best of those tried, or within 0.001 of it, in every
  class of distance.
- Taking the factor M(3000)F2 from the ionosonde as well adds a little on one hop and takes away on
  two and three, and values of the factor out of range do not explain it. What the ionosonde
  contributes is foF2.
- The best mean score over all the pairs is 0.693. Most of what decides whether a beacon is heard is
  not in foF2.

The differences between predictors are a few hundredths. An earlier form of these figures, with the
hours in doubt chosen by the median MUF, gave the ionosonde an advantage two to four times as large;
section 6.2 says why that choice was wrong.

The long path shows in the hours heard on paths beyond 14,000 km, from 20 m to 12 m, and is rare
with beacons; its MUF separates those hours (0.64), and a gain of the TEC correction proper to it is
not established (section 6.3).

What has not been shown: how any of this compares with a nowcast that assimilates ionosondes; what
holds at low latitudes and in the southern hemisphere beyond the few pairs there are, on which the
ionosonde did not do better than the TEC correction; what another set of ionosondes and receivers would
give, since the intervals describe the variation between days and some classes of distance rest largely
on one ionosonde; whether a real-time TEC product does as well
as the rapid one used here; and how much of what the three miss is absorption, which none of them
describes.

### 7.2 One by one

- **M1.** On paths of one to three hops with an ionosonde within 1,000 km of each point of
  reflection, 2011 to 2026, the foF2 measured by the ionosonde separates heard from not heard better
  than the TEC-corrected median, and that better than the median: 0.687, 0.675 and 0.659 over all
  hours; 0.613, 0.590 and 0.557 over the hours in which the path is heard on 10 % to 90 % of the
  days. The advantage of the ionosonde over TEC on those hours is 0.038 with the ionosonde within
  250 km of the point and 0.008 at 750 to 1,000 km (0.032 and 0.016 without the ionosonde that
  carries most of each class). The order is the same judged by the beacon, by the stations near it,
  or by either, and leaving out any one of the ten ionosondes with most hours. It does not hold on
  the 37 pairs with the middle of the path south of the equator, where the ionosonde as measured is
  below TEC by 0.016 [0.007, 0.026] on those hours.
- **M2.** On paths beyond 14,000 km, in the hours with the short path closed, the MUF of the long path
  separates the hours in which a beacon is heard (0.643 with the median, 0.654 with TEC), and does
  not on paths of 6,000 to 14,000 km (0.441, 0.452). The TEC correction is above the median by the
  same amount in both, so that a gain proper to the long path is not established.

### 7.3 What the pilot adds

The pilot is on two bands and the years 2015, 2019 and 2024, and is not repeated here. Its
conclusions, P1 to P12, are [on its page](PILOT.md#6-conclusions). What they add to the above:

- Against ionosondes, day by day, the TEC correction improves foF2 at mid-latitudes and not
  consistently at low latitudes, and adds little at solar minimum (P1, P9).
- Five computations of the path MUF change the mean score by 0.013 at most: what limits the
  predictors is not the formula that takes foF2 to the MUF (P5).
- A band is heard at the start and at the end of an opening in hours that the median MUF gives as
  closed, with signals about as strong as in the hours given as open (P6).
- A beacon and the stations around it show the same path open in different hours, and the spots of
  ordinary stations are too noisy from day to day to measure a correction of this size (P10, P11).
- A predictor made from the spots of other years separates heard from not heard better than either
  MUF on average, clearly so in one year of three (P4).

## 8. Limits

### 8.1 Uncertainty

The intervals of section 5.3 describe the variation from the sampling of days within a year, and
only that.

- Days are resampled as if independent. Disturbed periods last several days and recur with the solar
  rotation; a resampling of longer blocks would give wider intervals. It has not been tried.
- Skimmers at one locator share the beacon and the ionosonde, so the pairs are not independent. The
  intervals do not describe the variation between places, nor what another set of ionosondes and
  receivers would give; leaving out one ionosonde at a time
  ([section 6.2](#leaving-one-out)) is a check of that and not a measure of it.
- The definitions (the testable hour, the 10 % to 90 % of the days of the hours in doubt, the 1,000
  km within which an ionosonde is taken) are fixed, and the systematic limits of sections 8.3 and
  8.4 are outside the intervals.
- Many comparisons are reported without correction for their number.

### 8.2 Scope

Five bands from 14 to 28 MHz, 2011 to 2026, paths of 1,000 to 9,000 km by the short path with an ionosonde within 1,000 km of each point of reflection; in practice Europe, North America
and the paths between them, with little from East Asia, South America, southern Africa and Australia.
Beacons of 100 W to a vertical antenna as transmitters. Ten ionosondes carry more than half of the
hours. At high latitudes the paths are those of the north, most of them of three hops. Nothing is claimed for the bands below 14 MHz.

### 8.3 Model

What section 4 lists as not represented; foE at the index of foF2; a band represented by its lower
edge; a median constant within the month; the same index for foF2 and M(3000)F2; a solar index
estimated for 2026; rapid TEC products standing in for what would be real-time ones in operation.
The TEC correction changes foF2 and leaves M(3000)F2, and with it the height of the layer, at its
monthly value.

In section 6.2 a path is the short path along the great circle, reflected at the F2 layer in the
fewest hops; of the points of reflection of a path of three hops, the middle one is not examined. A
signal that arrives by the long path, off the great circle, along the twilight line, by sporadic E or
by transequatorial modes is, for the three predictors alike, an hour heard with the path closed. The
direction of arrival is not observed, so that propagation off the great circle cannot be told apart
from the rest with these data.

### 8.4 Observation

The limits of the control of section 5.1. The beacons transmit 100 W to a vertical antenna: what is
heard from them is less than what stations with more power and directive antennas hear. The network
of receivers grew greatly over the period, from 52 pairs of beacon and locator in 2011 to 312 in 2026.
The hours without a sounding are left out, and differ from those kept mainly in the time of day
([section 6.2](#without-sounding)).

The sources of the data and those who operate the instruments are acknowledged in
[Acknowledgements](ACKNOWLEDGEMENTS.md).

## References

Bilitza, D., et al. (2022). The International Reference Ionosphere model: a review and description of
an ionospheric benchmark. *Reviews of Geophysics*, 60, e2022RG000792.
<https://doi.org/10.1029/2022RG000792>

Forsythe, V. V., Bilitza, D., Burrell, A. G., Dymond, K. F., Fritz, B. A., and McDonald, S. E. (2024).
PyIRI: whole-globe approach to the International Reference Ionosphere modeling implemented in Python.
*Space Weather*, 22. <https://doi.org/10.1029/2023SW003739>

Gulyaeva, T., Arikan, F., Hernández-Pajares, M., Stanislawska, I., and Padokhin, A. (2026). A
computationally efficient method for deriving instantaneous F2 layer peak parameters from
climatological maps and TEC observations. *Journal of Geophysical Research: Space Physics*, 131,
e2025JA034160. <https://doi.org/10.1029/2025JA034160>

Hernández-Pajares, M., et al. (2009). The IGS VTEC maps: a reliable source of ionospheric information
since 1998. *Journal of Geodesy*, 83, 263–275. <https://doi.org/10.1007/s00190-008-0266-1>

ITU-R (2015). Recommendation P.1240-2: ITU-R methods of basic MUF, operational MUF and ray-path
prediction. <https://www.itu.int/rec/R-REC-P.1240>

ITU-R (2007). Recommendation P.533-9: Method for the prediction of the performance of HF circuits.
<https://www.itu.int/rec/R-REC-P.533>

Reinisch, B. W., and Galkin, I. A. (2011). Global Ionospheric Radio Observatory (GIRO). *Earth,
Planets and Space*, 63, 377–381. <https://doi.org/10.5047/eps.2011.03.001>

Roma-Dollase, D., et al. (2018). Consistency of seven different GNSS global ionospheric mapping
techniques during one solar cycle. *Journal of Geodesy*, 92, 691–706.
<https://doi.org/10.1007/s00190-017-1088-9>

SILSO, World Data Center for the Sunspot Index and Long-term Solar Observations, Royal Observatory of
Belgium, Brussels. Sunspot number, version 2.0: monthly mean and 13-month smoothed monthly total sunspot
number. <https://www.sidc.be/SILSO/>
