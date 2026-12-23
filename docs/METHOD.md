# Method and results

This document describes what was done, with which data, and what came out, in enough detail to be
reproduced or challenged. It was written as the work went, and keeps that order: a pilot on two bands
and three years (sections 6.1 to 6.12), with the spots of ordinary stations on three paths out of
Buenos Aires and with the beacons of the International Beacon Project heard at receivers over the
globe; then a data set of five bands and sixteen years (section 6.13), on which the ionosonde, the
TEC correction and the monthly median were compared on the same paths (section 6.14). Section 7
gathers the conclusions and says which rest on the pilot and which on the sixteen years. The scores
of the paths carry confidence intervals from a resampling of whole days (section 5.5); the
comparisons of foF2 with ionosondes do not (section 8.1).

Where to start:

- The main study, sixteen years and five bands with ionosondes, the TEC correction and the median on
  the same paths: [section 6.14](#614-the-ionosonde-the-tec-correction-and-the-median-on-the-same-paths),
  with its data in sections 2.6 and 6.13 and its conclusions in [section 7.1](#71-in-short).
- The predictors and the MUF of a path: sections 3 and 4. The score and its intervals: sections 5.3
  and 5.5.
- The pilot on paths out of Argentina, three years and two bands: sections 6.1 to 6.12.
- The long path: section 6.15. What limits all of it: section 8.

## 1. Questions

1. Does the correction of the monthly median foF2 by total electron content (TEC) proposed by
   Gulyaeva et al. (2026) bring the predicted foF2 closer to the foF2 measured by ionosondes, in the
   South American and Atlantic sector?
2. Does that correction improve the prediction of whether an HF path out of central Argentina is
   actually open on 21 and 28 MHz, judged against the spots of the Reverse Beacon Network (RBN)?
3. How does a predictor built only from the RBN spots of other years compare with both?
4. Do the answers hold when the transmitter is a beacon of known place that is always on the air,
   and over paths in every part of the globe?
5. Where an ionosonde stands near the point of reflection of a path, how do its measurement, the
   TEC correction and the monthly median compare as predictors of what is heard, over more than a
   solar cycle and in the regions where transmitters and receivers are many?

## 2. Data

| Data | Source | Use |
|---|---|---|
| Spots, February 2009 to December 2026 | Reverse Beacon Network raw data archive, reversebeacon.net/raw_data | what was heard |
| Global TEC maps | UPC-IonSAT, product UQRG, cabrera.upc.edu/upc_ionex_GPSonly-RINEXv3 | TEC correction |
| Monthly median foF2 and M(3000)F2 | CCIR maps as computed by PyIRI 0.1.7 (Forsythe et al., 2024) | median ionosphere |
| IG12 and Rz12 | IRI indices file `ig_rz.dat`, irimodel.org/indices; observed up to December 2025, and replaced for 2026 by an estimate from the sunspot numbers of SILSO (section 6.14) | solar level |
| foF2 measured | GIRO Digital Ionogram Database, service `fastchar/getbest` (Reinisch and Galkin, 2011) | validation of foF2 |
| Places of the beacons | NCDXF/IARU International Beacon Project, list of locations at ncdxf.org/beacon (read December 2026) | geometry |
| Positions of stations | HamQTH.com, HamDB.org, QRZ.com, a file of Japanese licences, callsign rules | geometry |

### 2.1 Spots

The RBN archive holds one record per spot: receiver (skimmer), station heard, frequency, signal-to-noise
ratio, time and mode. The copy used here runs from 21 February 2009 to 7 December 2026 and holds
2,380,810,850 spots on all bands. The pilot (sections 6.1 to 6.12) uses only the spots between 21000 and
21450 kHz ("15 m") and between 28000 and 29700 kHz ("10 m"): 332,034,216, or 13.9 % of the archive, and
every count of spots in those sections refers to these two bands. The data set of sections 6.13 to
6.15 takes nine bands from 160 m to 10 m and the beacons on five (section 2.7, [DATASET.md](DATASET.md)).

### 2.2 Positions

A spot is usable only if both ends have a known place.

Skimmers: four-character Maidenhead locator from a list of 1,242 receivers. Several receivers of one
station count as one skimmer.

Stations heard: one row per callsign, from the best source available, in this order:

1. a locator returned by a callbook (HamQTH, HamDB or QRZ; for QRZ only when the position is not
   flagged as the centre of the country);
2. a region (state, province, prefecture) derived from a licence file or from the structure of the
   callsign.

154,884 callsigns have a place: 32,041 with a locator (14,893 HamQTH, 12,474 HamDB, 4,674 QRZ) and
122,843 with a region only. Data provided by HamQTH.com, HamDB.org and QRZ.com. The callbook answers
and the code that queries them are not part of this repository.

Known weaknesses: a callbook gives the address of the licensee, not the place of operation; beacons
are looked up under the callsign of their keeper; a region assigned from the structure of a callsign
does not verify that the callsign exists, so miscopied callsigns can enter at that level. Stations
placed by region account for 3.4 % of the spots.

### 2.3 Base table

One row for each day, UTC hour, band, mode, locator of the station and locator of the skimmer, with
the number of spots, of distinct stations and skimmers, and the best signal-to-noise ratio.

| | Spots | Share |
|---|---|---|
| Read | 332,034,216 | 100 % |
| Kept (both ends placed) | 291,331,874 | 87.7 % |
| of which station placed by region only | 11,196,356 | 3.4 % |
| Left out, station without a place | 35,225,669 | 10.6 % |
| Left out, skimmer without a place | 5,476,673 | 1.6 % |

The table has 108,157,383 rows. Coverage is uneven by year, from 64 % (2009, 132,051 spots) to 94 %
(2024); the callbook queries were prioritised with the spots of 2015, 2019 and 2024.

### 2.4 TEC maps

UQRG maps of UPC-IonSAT (Hernández-Pajares et al., 2009; Roma-Dollase et al., 2018): one IONEX file
per day with a map every 15 minutes on a grid of 2.5° of latitude by 5° of longitude. These are rapid
post-processed products, not real-time ones. 1,141 daily files were used: 2015, 2019 and 2024, plus
the 15 days before each year. The four maps of each UTC hour are averaged. No cell is missing.

Check of the reading and of the reference median against Table 2 of Gulyaeva et al. (2026), global
mean TEC on 11 May 2024, unweighted mean over the grid, maps of the hour itself:

| | 00 UT, this study | 00 UT, paper | 12 UT, this study | 12 UT, paper |
|---|---|---|---|---|
| Median of the 15 days before (TECU) | 27.0 | 27.0 | 29.9 | 30.1 |
| That day (TECU) | 32.5 | 32.5 | 21.9 | 21.9 |
| Change | +20.4 % | +20.4 % | −26.6 % | −27.2 % |

### 2.5 Median ionosphere

The median foF2 and M(3000)F2 are taken from the CCIR maps through PyIRI, which returns each at IG12 = 0 and IG12 = 100.
The value of a month is taken linearly between the two at the IG12 of that month read from the IRI
indices file, extrapolated below 0 and capped at 150. Differences from IRI itself: the same index is
used for M(3000)F2 (IRI uses Rz12), and the median is constant within a month (IRI interpolates
between months).

IG12 over the three years: 90.1 to 44.4 during 2015, −10.1 to −13.3 during 2019, 113.5 to 129.0
during 2024.

### 2.6 Ionosondes

For the pilot, foF2 was taken from GIRO for twelve stations, March and September of 2015, 2019 and 2024; 44 of the 72
station-months have data. Values scaled automatically with a confidence score below 70 are discarded;
manually scaled values are kept. One value per hour and day is the median of the soundings of that
hour.

| Code | Station | Lat | Lon |
|---|---|---|---|
| EB040 | Roquetes | +40.8 | +0.5 |
| EA036 | El Arenosillo | +37.1 | −6.7 |
| PRJ18 | Ramey | +18.5 | −67.1 |
| BVJ03 | Boa Vista | +2.8 | −60.7 |
| FZA0M | Fortaleza | −3.9 | −38.4 |
| AS00Q | Ascension Island | −7.9 | −14.4 |
| JI91J | Jicamarca | −12.0 | −76.8 |
| CGK21 | Campo Grande | −20.5 | −55.0 |
| CAJ2M | Cachoeira Paulista | −22.7 | −45.0 |
| SMK29 | Santa Maria | −29.7 | −53.7 |
| HE13N | Hermanus | −34.4 | +19.2 |
| PSJ5J | Puerto Argentino | −51.6 | −57.9 |

Argentina has two ionosondes, both AIS-INGV instruments run by Argentine universities with the
Istituto Nazionale di Geofisica e Vulcanologia: San Miguel de Tucumán (26.9° S, 65.4° W) and Bahía
Blanca (38.7° S, 62.3° W). Neither is in this comparison. Tucumán (codes TUJ2O and TNJ2O) has no data
in the GIRO database for the months examined, and Bahía Blanca was not looked for there; the data of
both are distributed by INGV (eSWua), which was not used. Their absence here says nothing about how
long they have been in operation. Bahía Blanca is some 570 km from Buenos Aires, within the distance
at which, at mid-latitudes, an ionosonde does better than the TEC correction (section 6.10).

The data is released under CC BY-NC-SA 4.0 with the Rules of the Road of the Lowell GIRO Data Center.
It is not redistributed here; only figures derived from it are reported. The providers of the
individual stations have not yet been contacted, which the Rules ask for before use in a publication.

### 2.7 Beacons

The eighteen beacons of the NCDXF/IARU International Beacon Project transmit in turn on 14100,
18110, 21150, 24930 and 28200 kHz: ten seconds every three minutes on each frequency, day and
night, beginning with the callsign at 100 W to a vertical antenna. The skimmers of the RBN report
them like any other station. Unlike a station, a beacon is on the air whether or not anybody is on
the band, its place and power are known, and its frequency lies outside the busiest segments.

The spots of the beacons are taken from the archive by callsign and frequency (within 0.5 kHz), not
by the label the RBN gives them, which was introduced after 2015. Three tables are made, by year:
the hours in which each skimmer reported each beacon on 21150 or 28200 kHz, with the number of
reports and the median of the signal-to-noise ratio; the days in which each beacon was reported by
any skimmer on any of the five frequencies; and the hours in which each skimmer reported anything on
each band.

Places are the grid squares of the list of the project. Two beacons are left out because they moved
during the period by more than a cell of the maps and the dates were not established: VE8AT (Eureka
to Inuvik) and 5Z4B (within Kenya). The beacon of Hawaii changed callsign and island and is treated
as two (KH6WO to 2015, KH6RS after). The place of YV5B is taken from a copy of an older list. Up to
sixteen beacons are therefore in use at a time. A beacon that was reported on
28200 kHz under a different callsign, or a station calling on a beacon frequency, is not counted.

## 3. Predictors of foF2

At a point, for a day and a UTC hour:

- **median**: the monthly median of section 2.5, foF2m.
- **with TEC**:

    \[ f_oF2 = f_oF2_m \sqrt{\frac{TEC}{TEC_{em}}} \]

    where TEC is the hourly map value of the day and \(TEC_{em}\) the median, hour by hour, of the 15
    days before (at least 10 of them present). This is equation 1 of Gulyaeva et al. (2026),
    \(N_mF2 / N_mF2_m = TEC / TEC_{em}\), with \(N_mF2\) proportional to \(f_oF2^2\).
    It assumes the equivalent slab thickness of the day equals its median. Only foF2 is corrected;
    M(3000)F2 keeps its median, since the authors report that their correction does not improve hmF2.

Maps are read at a point by bilinear interpolation.

## 4. Predicted MUF of a path

The MUF of a path is computed at control points, and the path MUF is the lowest of them. The long
path round the globe is computed in the same manner, and a path is taken as open if either path is. Both
ionospheric predictors use the same control points and differ only in the foF2 placed there. The band
is represented by its lower edge, 21.0 and 28.0 MHz.

Five ways of placing the points and of going from foF2 to the MUF were computed. The detailed tables
of section 6.3 use the first; section 6.4 compares the five.

**Simple.** Two control points 2000 km from each end; at each, the MUF is 1.1 · foF2 · M(3000)F2.

**P.1240.** Recommendation ITU-R P.1240-2, Annex 1, section 3. With \(x = f_oF2 / f_oE\) (not below
2) and \(M = M(3000)F2\),

\[ B = M - 0.124 + \left(M^2 - 4\right)\left[0.0215 + 0.005 \sin\left(\frac{7.854}{x} - 1.9635\right)\right] \]

\[ d_{max} = 4780 + \left(12610 + \frac{2140}{x^2} - \frac{49720}{x^4} + \frac{688900}{x^6}\right)\left(\frac{1}{B} - 0.303\right) \ \text{km} \]

\[ F2(D)MUF = \left[1 + \frac{C_D}{C_{3000}}\,(B - 1)\right] f_oF2 \]

\[ C_D = 0.74 - 0.591 Z - 0.424 Z^2 - 0.090 Z^3 + 0.088 Z^4 + 0.181 Z^5 + 0.096 Z^6, \qquad Z = 1 - \frac{2D}{d_{max}} \]

Here \(C_{3000}\) is the value of \(C_D\) at 3000 km.

For a path longer than dmax the Recommendation takes F2(dmax)MUF at two control points, each at half
the hop length d0 of the lowest-order mode from one end. Here the number of hops is the smallest
whole number of hops no longer than dmax, with dmax from the median layer at the middle of the path,
hour by hour; it is the same for both predictors. B and dmax are then evaluated at each control point
with the foF2 of the predictor. At D = dmax the term of the Recommendation in the gyrofrequency is
zero, so no magnetic field model is needed; what is computed is the basic MUF of the ordinary wave.
foE is taken from PyIRI at the same index as foF2 (it depends on the solar flux rather than on IG12,
and enters only through x).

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

For M(3000)F2 between 3.8 and 2.6, dmax by this formula ranges from about 4200 to 6600 km. With median
maps at IG12 = 100 the path to New York (8,524 km) is taken in two hops and that to Paris (11,051 km)
in two or three. Hops of that length need take-off angles near the horizon. No limit on dmax was
found in the text of P.1240-2 or of P.533-9, so two further variants were computed.

**P.1240 with dmax limited to 4000 km, and to 3000 km.** The second corresponds to take-off angles
of a few degrees, closer to what stations achieve; with it the formula reduces to B · foF2, the
MUF(3000), and the paths take 3 hops to New York, 4 to Paris and 7 to Tokyo. Of the five, this
is the closest to what ITURHFProp does: its hops for a minimum elevation of 3° are of similar length,
and for hops of about 3000 km its MUF differs from B · foF2 only by the term in the gyrofrequency.

**P.1240 at every hop.** The same F2(dmax)MUF at the middle of every hop, not only the first and the
last, and the lowest of all. This tests the assumption of the control-point method that the middle of
a long path does not limit it.

Not represented in any of the five: E and F1 modes (none of the paths is shorter than 4000 km), the
extraordinary wave, paths off the great circle, transequatorial modes, sporadic E, and absorption. The
value computed is the basic MUF; the Recommendation gives ratios of 1.10 to 1.35 between the
operational and the basic MUF of F2 modes, by season, time of day and power, which are not applied.

The value given to a UTC hour is that of the median maps at the hour itself, while the spots of that
hour cover the sixty minutes after it. Section 6.6 reports the same results with the maps taken at
the middle of the hour.

## 5. Observation and scoring

### 5.1 Paths

Each end is a circle; a spot belongs to a path when the station is in one circle and the skimmer in
the other. Positions are the centres of four-character locators.

| Path | First end | Second end | Short path |
|---|---|---|---|
| lu-paris | 34.6° S 58.4° W, 500 km | 48.9° N 2.3° E, 300 km | 11,051 km |
| lu-newyork | same | 40.7° N 74.0° W, 300 km | 8,524 km |
| lu-tokyo | same | 35.7° N 139.7° E, 300 km | 18,367 km |

Control points (latitude, longitude):

| Path | Short path | Long path |
|---|---|---|
| lu-paris | (−19.5, −47.4), (+35.3, −13.7) | (−48.3, −74.1), (+58.9, +28.1) |
| lu-newyork | (−17.0, −62.3), (+23.1, −69.6) | (−52.1, −52.4), (+58.0, −81.6) |
| lu-tokyo | (−29.9, −79.0), (+33.4, +161.4) | (−35.6, −36.4), (+34.0, +117.8) |

The radii were chosen, not measured. The first circle includes skimmers in Uruguay.

### 5.2 Activity control

Silence means nothing unless somebody was on the air. For a direction of a path (stations of one end
heard at the other), an hour and band is **testable** when a station of the transmitting circle was
heard by some skimmer anywhere, and a skimmer of the receiving circle heard some station anywhere. It
is **heard** when there is a spot between the two circles in that direction.

The two directions are scored separately. The geometry is the same, but the stations, the receivers
and the hours of activity are not, and skimmers near the first end exist only in part of the period.

This control is necessary and not sufficient. A testable hour without a spot can be a closed band, a
station beaming elsewhere, a signal below the decoding threshold or one masked by stronger signals.
It inflates the apparent false alarms of every predictor alike, so only differences between
predictors are interpreted.

### 5.3 Score

Each predictor gives every testable hour a number. The score is the area under the ROC curve (AUC):
the probability that an hour heard has a higher number than one not heard, ties counting half
(Mann-Whitney statistic). 0.5 is chance, 1 perfect separation. It needs no threshold, so a predictor
gains nothing by being biased upwards.

For the MUF predictors the number is the predicted MUF, the better of the two paths, over the band
frequency.

An earlier analysis counted, among the hours heard, those with a predicted MUF at or above the band.
It was abandoned because it rewards any upward bias. A test confirmed it: stopping IG12 from going
below zero in 2019 raised that count by 5 to 17 points, while the ionosondes show the unmodified
index to be the better one (section 6.1).

In the pilot (sections 6.3 to 6.12) the **edge** hours are those in which the median places the MUF
within 15 % of the band. There the median cannot decide, and any gain must come from information
about the day. That choice restricts the median and whatever follows it closely, which matters when
a predictor that does not follow it is compared with them; the main study (section 6.14) chooses
the hours in doubt by what was heard instead, with no predictor taking part.

### 5.4 Predictor from history

For a testable hour of year Y, the share heard among the testable hours of all other years, same
direction and band, that have the same UTC hour, a day of the year within 30 days, and an IG12 within
25 units. With fewer than 8 such hours the windows are widened to (45 days, 40 units, ±1 hour) and
then (60 days, 60 units, ±1 hour); failing that, the share heard over all other years on that band.
Year Y is never used. The windows were fixed beforehand and not tuned on the results.

A combined number is also scored: the history multiplied by the ratio of the TEC-corrected to the
median MUF, limited to the range 0.5 to 2.

This predictor estimates the probability of being heard, which mixes propagation with habits of
activity, contest calendars and the growth of the network. It is not a model of the ionosphere.

### 5.5 Uncertainty

The hours of a day are not independent: a band open at 14 UTC is likely to be open at 15. The unit
resampled is therefore the day. A resample of a year draws, with replacement, as many days as the year
has, and every testable hour of a drawn day comes with it. 2,000 resamples are drawn for each year,
with a fixed seed. Within a year the same resamples are used for every path, direction and band, so
that what a day has in common across them stays in common.

In each resample the AUC of each predictor is recomputed over the same hours, and so are four
differences: TEC minus median, history minus median, history minus TEC, and history with TEC minus
history. The interval reported is the 2.5 to 97.5 percentile range of the resamples; no correction
of the percentile interval is applied. A difference is called clear when its interval leaves zero
out.

A row (path, direction, year, band) with fewer than 20 hours heard, or fewer than 20 not heard, is
reported but marked, and takes no part in what follows. Over the remaining rows the mean of each
difference is formed, resample by resample, for each year and for the three together. The mean gives
every row the same weight whatever its number of hours: the question asked is whether a predictor
does better across cases, not across hours, which would let the two busiest paths decide.

What the intervals do not cover is in section 8.1.

### 5.6 Beacons as transmitters

The unit is a beacon, a skimmer, a band and an hour.

- **Testable**: the beacon was reported that day by some skimmer on any of its five frequencies; the
  skimmer reported something on the band in that hour; and the skimmer reported some beacon on that
  band during that calendar month, which shows that it covers the beacon frequency (many do not,
  above all on 10 m).
- **Heard**: the skimmer reported the beacon in that hour.

A pair is a beacon, a skimmer, a band and a year. Pairs are used when the short path between them is
longer than 4000 km (so that E modes do not enter) and they have at least 20 testable hours heard
and 20 not heard. Only one direction exists, from the beacon to the skimmer.

Scoring is that of sections 5.3 and 5.5 for the median and the TEC-corrected MUF. Within a year the
same resampled days are used for every pair. The pooled figures give every pair the same weight. The
history predictor of section 5.4 was not computed for the beacons.

The ambiguity of section 5.2 is reduced, not removed: a testable hour not heard may still be one in
which the skimmer was busy elsewhere in its passband, or the beacon was off for part of a day in which
it was reported.

## 6. Results

!!! info "Two studies in this chapter"

    **Sections 6.1 to 6.12 are the pilot:** the years 2015, 2019 and 2024, the bands of 15 m and
    10 m, paths out of Argentina and then the beacons. Every table in them carries those three
    years only.

    **Sections 6.13 to 6.15 are the main study:** every year from 2011 to 2026 and five bands. Its
    result is [section 6.14](#614-the-ionosonde-the-tec-correction-and-the-median-on-the-same-paths).

### 6.1 Median of the maps against the median measured

Ratio of the monthly median foF2 of the maps to that measured, by local solar time (night 22 to 04,
morning 05 to 09, midday 10 to 14, evening 15 to 21). A: IG12 as read. B: IG12 not allowed below 0.
The 2019 months, when IG12 was between −10 and −13:

| Station | Month | Night A / B | Morning A / B | Midday A / B | Evening A / B |
|---|---|---|---|---|---|
| Roquetes | 2019-03 | 0.91 / 1.01 | 0.88 / 0.95 | 0.99 / 1.10 | 0.97 / 1.06 |
| Roquetes | 2019-09 | 0.96 / 1.05 | 0.86 / 0.94 | 0.96 / 1.04 | 1.06 / 1.11 |
| Ramey | 2019-03 | 1.09 / 1.29 | 1.00 / 1.09 | 1.23 / 1.29 | 1.06 / 1.15 |
| Ramey | 2019-09 | 1.19 / 1.29 | 1.02 / 1.09 | 1.30 / 1.36 | 1.24 / 1.33 |
| Boa Vista | 2019-03 | 1.02 / 1.14 | 0.92 / 0.99 | 0.95 / 1.00 | 0.97 / 1.02 |
| Boa Vista | 2019-09 | 1.16 / 1.31 | 0.99 / 1.05 | 0.89 / 0.93 | 1.04 / 1.10 |
| Fortaleza | 2019-03 | 1.00 / 1.08 | 1.01 / 1.07 | 1.07 / 1.12 | 1.19 / 1.22 |
| Fortaleza | 2019-09 | 1.35 / 1.52 | 1.07 / 1.14 | 1.13 / 1.16 | 1.25 / 1.30 |
| Jicamarca | 2019-03 | 1.07 / 1.13 | 1.00 / 1.08 | 1.00 / 1.05 | 1.18 / 1.20 |
| Jicamarca | 2019-09 | 1.12 / 1.16 | 1.01 / 1.07 | 1.03 / 1.08 | 1.20 / 1.22 |
| Ascension Island | 2019-09 | 0.99 / 1.14 | 0.99 / 1.06 | 0.92 / 0.97 | 0.90 / 1.00 |
| Cachoeira Paulista | 2019-03 | 1.04 / 1.29 | 1.03 / 1.12 | 0.98 / 1.04 | 1.06 / 1.13 |
| Santa Maria | 2019-09 | 0.99 / 1.22 | 0.83 / 0.91 | 0.98 / 1.03 | 1.04 / 1.13 |
| Hermanus | 2019-03 | 0.85 / 0.89 | 0.95 / 1.02 | 1.02 / 1.10 | 1.00 / 1.09 |
| Hermanus | 2019-09 | 0.87 / 0.91 | 0.96 / 1.00 | 1.08 / 1.15 | 1.07 / 1.14 |

With the index as read, the maps agree with the measurements at midday in most stations, as expected
of an index built from noon values. They run low at night and in the morning at mid-latitudes
(Roquetes, Hermanus, Santa Maria in the morning) and high in the evening at low latitudes. Variant B
overestimates almost everywhere and was discarded. In 2015 and 2024 the ratios stay mostly within
±15 %, with a few night values well above (1.71 at Cachoeira Paulista in September 2015, 1.51 at
Fortaleza in March 2024) that may reflect the autoscaling under spread F more than the maps.

### 6.2 foF2 day by day

Root mean square of predicted minus measured foF2, in MHz, over all hours and days of the month with
a measurement. **map**: median of the maps. **own**: median of the station's own measurements of that
month, hour by hour, which carries no bias of the maps and, being computed from the month it is
judged on, is a demanding reference. **+TEC**: with the correction of section 3. **r**: correlation
between measured foF2 over its own monthly median and the correction factor.

| Station | Lat | Month | Hours | map | map+TEC | own | own+TEC | r |
|---|---|---|---|---|---|---|---|---|
| Roquetes | +40.8 | 2015-03 | 743 | 1.04 | 0.76 | 0.91 | 0.68 | 0.77 |
| Roquetes | +40.8 | 2015-09 | 715 | 1.01 | 0.75 | 0.92 | 0.57 | 0.80 |
| Roquetes | +40.8 | 2019-03 | 744 | 0.48 | 0.43 | 0.40 | 0.34 | 0.55 |
| Roquetes | +40.8 | 2019-09 | 711 | 0.61 | 0.50 | 0.50 | 0.41 | 0.57 |
| Roquetes | +40.8 | 2024-03 | 743 | 1.08 | 0.91 | 0.96 | 0.66 | 0.77 |
| Roquetes | +40.8 | 2024-09 | 719 | 1.32 | 1.14 | 1.17 | 1.07 | 0.70 |
| El Arenosillo | +37.1 | 2015-03 | 702 | 1.07 | 0.84 | 0.89 | 0.72 | 0.76 |
| El Arenosillo | +37.1 | 2024-03 | 741 | 1.17 | 0.98 | 1.03 | 0.73 | 0.78 |
| El Arenosillo | +37.1 | 2024-09 | 719 | 1.28 | 1.19 | 1.16 | 1.16 | 0.66 |
| Ramey | +18.5 | 2015-03 | 652 | 1.30 | 1.52 | 0.81 | 0.94 | 0.30 |
| Ramey | +18.5 | 2015-09 | 658 | 1.48 | 1.18 | 1.24 | 0.82 | 0.74 |
| Ramey | +18.5 | 2019-03 | 738 | 1.14 | 1.13 | 0.80 | 0.62 | 0.50 |
| Ramey | +18.5 | 2019-09 | 694 | 1.47 | 1.50 | 0.96 | 0.80 | 0.41 |
| Boa Vista | +2.8 | 2015-03 | 486 | 2.48 | 2.24 | 1.75 | 1.68 | 0.57 |
| Boa Vista | +2.8 | 2015-09 | 661 | 1.67 | 1.47 | 1.47 | 1.23 | 0.64 |
| Boa Vista | +2.8 | 2019-03 | 704 | 1.03 | 1.06 | 0.91 | 1.02 | 0.33 |
| Boa Vista | +2.8 | 2019-09 | 661 | 1.21 | 1.09 | 1.05 | 0.99 | 0.59 |
| Fortaleza | −3.9 | 2015-03 | 680 | 2.84 | 2.66 | 2.15 | 1.97 | 0.41 |
| Fortaleza | −3.9 | 2015-09 | 667 | 1.51 | 1.61 | 1.25 | 1.21 | 0.51 |
| Fortaleza | −3.9 | 2019-03 | 711 | 1.44 | 1.50 | 0.82 | 0.91 | 0.17 |
| Fortaleza | −3.9 | 2019-09 | 622 | 1.56 | 1.88 | 0.95 | 0.91 | 0.53 |
| Fortaleza | −3.9 | 2024-03 | 558 | 2.73 | 2.86 | 1.53 | 1.33 | 0.58 |
| Ascension Island | −7.9 | 2019-09 | 634 | 1.27 | 1.12 | 0.96 | 1.13 | 0.28 |
| Ascension Island | −7.9 | 2024-03 | 714 | 2.24 | 2.01 | 1.49 | 1.17 | 0.54 |
| Ascension Island | −7.9 | 2024-09 | 695 | 2.04 | 1.75 | 1.38 | 1.16 | 0.58 |
| Jicamarca | −12.0 | 2015-03 | 663 | 1.28 | 1.21 | 0.86 | 0.84 | 0.36 |
| Jicamarca | −12.0 | 2015-09 | 698 | 0.94 | 0.88 | 0.80 | 0.75 | 0.55 |
| Jicamarca | −12.0 | 2019-03 | 669 | 1.16 | 1.13 | 0.95 | 0.91 | 0.34 |
| Jicamarca | −12.0 | 2019-09 | 570 | 1.21 | 1.51 | 1.09 | 1.20 | 0.15 |
| Campo Grande | −20.5 | 2015-03 | 296 | 1.94 | 1.61 | 1.57 | 1.49 | 0.55 |
| Cachoeira Paulista | −22.7 | 2015-03 | 430 | 1.57 | 1.22 | 1.33 | 1.01 | 0.62 |
| Cachoeira Paulista | −22.7 | 2015-09 | 709 | 1.90 | 2.14 | 1.27 | 0.96 | 0.78 |
| Cachoeira Paulista | −22.7 | 2019-03 | 707 | 1.04 | 0.92 | 0.80 | 0.69 | 0.35 |
| Cachoeira Paulista | −22.7 | 2024-03 | 744 | 1.91 | 1.79 | 1.25 | 1.00 | 0.56 |
| Cachoeira Paulista | −22.7 | 2024-09 | 399 | 1.59 | 1.77 | 1.15 | 1.18 | 0.65 |
| Santa Maria | −29.7 | 2019-09 | 603 | 0.98 | 0.90 | 0.85 | 0.82 | 0.57 |
| Hermanus | −34.4 | 2015-03 | 597 | 1.10 | 0.87 | 0.99 | 0.55 | 0.76 |
| Hermanus | −34.4 | 2015-09 | 718 | 0.84 | 0.90 | 0.72 | 0.55 | 0.68 |
| Hermanus | −34.4 | 2019-03 | 735 | 0.56 | 0.55 | 0.44 | 0.40 | 0.35 |
| Hermanus | −34.4 | 2019-09 | 718 | 0.69 | 0.70 | 0.46 | 0.42 | 0.42 |
| Hermanus | −34.4 | 2024-09 | 136 | 1.13 | 0.93 | 1.01 | 0.93 | 0.53 |
| Puerto Argentino | −51.6 | 2015-03 | 635 | 1.19 | 0.91 | 1.13 | 0.85 | 0.64 |
| Puerto Argentino | −51.6 | 2015-09 | 397 | 0.94 | 1.21 | 0.77 | 0.74 | 0.68 |

All hours together, errors weighted by the number of hours:

| Year | Hours | map | map+TEC | Change | own | own+TEC | Change |
|---|---|---|---|---|---|---|---|
| 2015 | 11,107 | 1.52 | 1.42 | −6 % | 1.19 | 1.02 | −14 % |
| 2019 | 10,221 | 1.10 | 1.12 | +2 % | 0.82 | 0.80 | −2 % |
| 2024 | 6,168 | 1.75 | 1.64 | −6 % | 1.24 | 1.05 | −15 % |

Reading:

- At mid-latitudes (Roquetes, El Arenosillo, Hermanus, Puerto Argentino) the correction reduces the error
  against the station's own median in every month but one, by up to 44 %, with r between 0.35 and 0.80.
- At low and equatorial latitudes (Ramey, Boa Vista, Fortaleza, Ascension Island, Jicamarca) the
  result is mixed, from −34 % to +17 %, and r falls as low as 0.15.
- In 2019 the gain is small everywhere.
- The errors after correction, 0.34 to 2.86 MHz, are of the order of those reported by Gulyaeva et al.
  (2026), 0.4 to 2.0 MHz.

Two candidate explanations, neither tested here: the assumption of an unchanged slab thickness is
least tenable under the equatorial anomaly, as the authors themselves note; and at solar minimum the
TEC is small enough for the error of the maps to be comparable with the day-to-day change sought.
Part of the poor result at the equator may also come from the measurements, since automatic scaling
degrades under spread F.

### 6.3 Paths against spots

AUC over the testable hours, by direction. Columns: testable hours, share heard, then median, with
TEC, history, history with TEC; then the number of edge hours and the same four scores over them.
The intervals of every figure in these tables, and of the differences row by row, are in
[results/pilot-ci-simple.txt](results/pilot-ci-simple.txt), the unedited output of the command that
computes them. The path MUF in this section is the simple one of section 4.
With the rule of section 5.5, 5 of the 36 rows are set aside over all testable hours (the four of
2019 on 10 m with 113 hours or fewer, and Tokyo heard at Buenos Aires on 10 m in 2015) and 11 over
the edge hours.

**lu-paris, stations of the first end heard at the second**

| Year | Band | Testable | Heard | Median | TEC | History | Hist+TEC | Edge | Median | TEC | History | Hist+TEC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2015 | 10m | 1,755 | 44.7 % | 0.583 | 0.616 | 0.686 | 0.703 | 1,056 | 0.600 | 0.653 | 0.673 | 0.697 |
| 2015 | 15m | 1,647 | 22.6 % | 0.582 | 0.579 | 0.628 | 0.630 | 273 | 0.597 | 0.652 | 0.503 | 0.507 |
| 2019 | 10m | 57 | 10.5 % | 0.498 | 0.474 | 0.461 | 0.435 | 24 | 0.602 | 0.432 | 0.648 | 0.614 |
| 2019 | 15m | 460 | 30.0 % | 0.613 | 0.649 | 0.539 | 0.556 | 264 | 0.580 | 0.640 | 0.461 | 0.486 |
| 2024 | 10m | 3,009 | 23.3 % | 0.633 | 0.633 | 0.650 | 0.658 | 1,069 | 0.586 | 0.569 | 0.620 | 0.627 |
| 2024 | 15m | 3,379 | 5.9 % | 0.555 | 0.581 | 0.674 | 0.678 | 387 | 0.609 | 0.508 | 0.662 | 0.650 |

**lu-paris, stations of the second end heard at the first**

| Year | Band | Testable | Heard | Median | TEC | History | Hist+TEC | Edge | Median | TEC | History | Hist+TEC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2015 | 10m | 335 | 17.9 % | 0.584 | 0.606 | 0.520 | 0.541 | 226 | 0.556 | 0.596 | 0.496 | 0.517 |
| 2015 | 15m | 802 | 15.0 % | 0.592 | 0.609 | 0.495 | 0.509 | 123 | 0.548 | 0.534 | 0.530 | 0.539 |
| 2019 | 10m | 113 | 1.8 % | 0.664 | 0.631 | 0.423 | 0.430 | 29 | 0.946 | 0.857 | 0.768 | 0.750 |
| 2019 | 15m | 652 | 18.3 % | 0.709 | 0.736 | 0.751 | 0.758 | 417 | 0.645 | 0.685 | 0.742 | 0.747 |
| 2024 | 10m | 425 | 21.9 % | 0.596 | 0.590 | 0.675 | 0.677 | 122 | 0.319 | 0.339 | 0.686 | 0.678 |
| 2024 | 15m | 1,635 | 19.9 % | 0.494 | 0.515 | 0.696 | 0.698 | 270 | 0.665 | 0.546 | 0.843 | 0.842 |

**lu-newyork, stations of the first end heard at the second**

| Year | Band | Testable | Heard | Median | TEC | History | Hist+TEC | Edge | Median | TEC | History | Hist+TEC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2015 | 10m | 3,150 | 47.9 % | 0.707 | 0.693 | 0.733 | 0.728 | 1,949 | 0.629 | 0.611 | 0.681 | 0.676 |
| 2015 | 15m | 2,577 | 47.2 % | 0.616 | 0.609 | 0.658 | 0.656 | 352 | 0.508 | 0.546 | 0.534 | 0.564 |
| 2019 | 10m | 137 | 31.4 % | 0.718 | 0.737 | 0.675 | 0.727 | 79 | 0.668 | 0.709 | 0.527 | 0.620 |
| 2019 | 15m | 721 | 49.5 % | 0.535 | 0.550 | 0.562 | 0.577 | 314 | 0.490 | 0.533 | 0.564 | 0.590 |
| 2024 | 10m | 5,206 | 46.1 % | 0.700 | 0.702 | 0.748 | 0.753 | 1,962 | 0.576 | 0.577 | 0.701 | 0.707 |
| 2024 | 15m | 4,710 | 35.4 % | 0.538 | 0.557 | 0.739 | 0.743 | 342 | 0.539 | 0.596 | 0.625 | 0.638 |

**lu-newyork, stations of the second end heard at the first**

| Year | Band | Testable | Heard | Median | TEC | History | Hist+TEC | Edge | Median | TEC | History | Hist+TEC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2015 | 10m | 515 | 15.3 % | 0.568 | 0.559 | 0.654 | 0.647 | 372 | 0.534 | 0.522 | 0.625 | 0.616 |
| 2015 | 15m | 1,234 | 12.5 % | 0.560 | 0.562 | 0.587 | 0.590 | 103 | 0.579 | 0.641 | 0.646 | 0.667 |
| 2019 | 10m | 132 | 29.5 % | 0.555 | 0.572 | 0.585 | 0.594 | 60 | 0.492 | 0.542 | 0.459 | 0.480 |
| 2019 | 15m | 2,220 | 77.0 % | 0.661 | 0.674 | 0.638 | 0.651 | 973 | 0.487 | 0.531 | 0.560 | 0.584 |
| 2024 | 10m | 681 | 27.6 % | 0.655 | 0.684 | 0.724 | 0.731 | 189 | 0.647 | 0.525 | 0.757 | 0.742 |
| 2024 | 15m | 2,404 | 27.2 % | 0.546 | 0.566 | 0.702 | 0.704 | 227 | 0.533 | 0.577 | 0.605 | 0.610 |

**lu-tokyo, stations of the first end heard at the second**

| Year | Band | Testable | Heard | Median | TEC | History | Hist+TEC | Edge | Median | TEC | History | Hist+TEC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2015 | 10m | 896 | 24.9 % | 0.604 | 0.650 | 0.717 | 0.725 | 431 | 0.595 | 0.665 | 0.763 | 0.771 |
| 2015 | 15m | 1,704 | 14.6 % | 0.610 | 0.620 | 0.645 | 0.647 | 632 | 0.582 | 0.625 | 0.693 | 0.696 |
| 2019 | 10m | 21 | 19.0 % | 0.846 | 0.956 | 0.963 | 0.985 | 7 | 0.833 | 0.917 | 0.917 | 1.000 |
| 2019 | 15m | 159 | 28.3 % | 0.821 | 0.861 | 0.882 | 0.895 | 67 | 0.708 | 0.803 | 0.836 | 0.857 |
| 2024 | 10m | 2,910 | 13.4 % | 0.709 | 0.718 | 0.822 | 0.826 | 1,578 | 0.591 | 0.616 | 0.799 | 0.801 |
| 2024 | 15m | 4,424 | 6.7 % | 0.629 | 0.651 | 0.687 | 0.692 | 595 | 0.628 | 0.602 | 0.633 | 0.642 |

**lu-tokyo, stations of the second end heard at the first**

| Year | Band | Testable | Heard | Median | TEC | History | Hist+TEC | Edge | Median | TEC | History | Hist+TEC |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 2015 | 10m | 151 | 10.6 % | 0.778 | 0.787 | 0.664 | 0.669 | 91 | 0.557 | 0.698 | 0.636 | 0.653 |
| 2015 | 15m | 623 | 8.8 % | 0.596 | 0.591 | 0.527 | 0.538 | 161 | 0.603 | 0.499 | 0.800 | 0.798 |
| 2019 | 10m | 24 | 0.0 % | – | – | – | – | 1 | – | – | – | – |
| 2019 | 15m | 684 | 19.9 % | 0.686 | 0.714 | 0.721 | 0.734 | 255 | 0.623 | 0.647 | 0.620 | 0.638 |
| 2024 | 10m | 308 | 45.1 % | 0.601 | 0.596 | 0.770 | 0.778 | 124 | 0.624 | 0.549 | 0.897 | 0.886 |
| 2024 | 15m | 2,122 | 15.8 % | 0.563 | 0.597 | 0.625 | 0.636 | 257 | 0.708 | 0.657 | 0.733 | 0.728 |

The width of the intervals of a single score is typically ±0.02 to ±0.05 where there are more than
a thousand testable hours, and ±0.05 to ±0.10 below that. Most differences between predictors within
one row are inside that width, so the rows are read through the differences computed resample by
resample, and through their means.

**Mean difference in AUC over the usable rows, with 95 % intervals.** An asterisk marks an interval
that leaves zero out.

All testable hours:

| Years | Rows | TEC − median | History − median | History − TEC | Hist+TEC − history |
|---|---|---|---|---|---|
| 2015 | 11 | +0.008 [−0.014, +0.030] | +0.023 [−0.001, +0.049] | +0.014 [−0.016, +0.044] | +0.006 [−0.001, +0.013] |
| 2019 | 8 | +0.024 [+0.010, +0.039] * | +0.007 [−0.034, +0.041] | −0.017 [−0.056, +0.015] | +0.017 [+0.010, +0.026] * |
| 2024 | 12 | +0.014 [+0.003, +0.026] * | +0.108 [+0.090, +0.127] * | +0.094 [+0.072, +0.115] * | +0.005 [+0.002, +0.009] * |
| All | 31 | +0.015 [+0.005, +0.024] * | +0.052 [+0.037, +0.067] * | +0.037 [+0.019, +0.053] * | +0.009 [+0.005, +0.012] * |

Edge hours:

| Years | Rows | TEC − median | History − median | History − TEC | Hist+TEC − history |
|---|---|---|---|---|---|
| 2015 | 8 | +0.034 [+0.003, +0.062] * | +0.046 [+0.007, +0.084] * | +0.012 [−0.026, +0.049] | +0.010 [+0.002, +0.018] * |
| 2019 | 7 | +0.050 [+0.015, +0.077] * | +0.016 [−0.040, +0.064] | −0.034 [−0.079, +0.006] | +0.030 [+0.016, +0.043] * |
| 2024 | 10 | −0.024 [−0.050, +0.007] | +0.148 [+0.120, +0.180] * | +0.171 [+0.135, +0.205] * | −0.001 [−0.006, +0.005] |
| All | 25 | +0.015 [−0.002, +0.032] | +0.078 [+0.055, +0.099] * | +0.063 [+0.040, +0.083] * | +0.011 [+0.006, +0.016] * |

**Rows in which a difference is clear**, out of the usable ones (positive / negative):

| Difference | All hours, of 31 | Edge hours, of 25 |
|---|---|---|
| TEC − median | 9 / 0 | 2 / 2 |
| History − median | 15 / 1 | 12 / 0 |
| History − TEC | 12 / 3 | 9 / 2 |
| Hist+TEC − history | 12 / 0 | 6 / 1 |

With intervals of 95 %, one or two rows in each cell of this table would be expected to appear clear
with no effect at all. No correction for the number of comparisons is applied; the counts are
descriptive and the means above are the basis of what follows.

Reading:

- **TEC against median.** Over all testable hours the correction gains 0.015 on average, clear but
  small, and no row shows a clear loss. Over the edge hours, where the correction should matter most,
  the mean gain of the three years is not distinguishable from zero. It is clear in 2015 (+0.034) and
  in 2019 (+0.050); in 2024 the mean is negative (−0.024) with an interval that includes zero, and
  two rows show a clear loss of 0.12: Paris heard at Buenos Aires on 15 m and New York heard at
  Buenos Aires on 10 m.
- **MUF predictors in absolute terms.** They score between 0.49 and 0.86 over all hours, and below
  0.60 in five of the six rows on 15 m in 2024, when the band is predicted open nearly always: the
  MUF says little about whether a station is heard when it is not the limiting factor.
- **History against the MUF predictors.** The advantage of the history is clear on average, and it
  comes mostly from 2024: +0.094 over the TEC-corrected MUF over all hours and +0.171 over the edge
  hours. In 2015 it is not distinguishable from zero against the TEC-corrected MUF, and in 2019 the
  mean is negative with an interval that includes zero. The rows in which the history is clearly
  worse are Buenos Aires heard at Paris and New York heard at Buenos Aires on 15 m in 2019, Paris
  heard at Buenos Aires on 15 m in 2015, and, over the edge hours, Buenos Aires heard at New York on
  10 m in 2019. For 2024 the history draws on the nearest years of a network at its largest; for
  2015 and 2019 the comparable years are fewer and the network smaller. The results cannot tell
  whether the difference between years comes from that or from the solar cycle.
- **History with TEC against history.** A gain of about 0.01, clear on average and never clearly
  negative over all hours. It is largest in 2019 (+0.017 over all hours, +0.030 over the edge hours)
  and absent over the edge hours of 2024.

### 6.4 Sensitivity to the computation of the path MUF

Mean AUC over the 31 usable rows, all testable hours, for the five computations of section 4. The
rows and the hours are the same in all five; the history does not depend on the MUF and scores 0.668
in all. The last column is the mean difference with its 95 % interval, as in section 6.3.

| Path MUF | Median | With TEC | TEC − median |
|---|---|---|---|
| Simple | 0.617 | 0.631 | +0.015 [+0.005, +0.024] |
| P.1240 | 0.613 | 0.623 | +0.011 [+0.001, +0.021] |
| P.1240, dmax ≤ 4000 km | 0.612 | 0.630 | +0.018 [+0.009, +0.027] |
| P.1240, dmax ≤ 3000 km | 0.610 | 0.628 | +0.019 [+0.009, +0.028] |
| P.1240, every hop | 0.604 | 0.615 | +0.011 [+0.001, +0.021] |

The full output of each is among [the results](https://github.com/LU5DX/lu5dx-muf-validation/tree/main/docs/results).

- The five computations give mean scores within 0.013 of each other for the median and within 0.016
  with TEC. The formulation of the Recommendation does not separate heard from not heard better than
  the simple one. No intervals were computed for the differences between computations, so their
  order is not established.
- The gain of the TEC correction over the median is clear with all five, between 0.011 and 0.019.
  The other differences of section 6.3 keep their sign and size: the mean advantage of the history
  over the TEC-corrected MUF is between +0.037 and +0.053.
- Over the edge hours the computations cannot be compared directly: the edge is defined by the MUF
  of each, so each selects different hours and a different number of usable rows (21 to 28). With
  every one of them the TEC correction shows no clear gain over the edge hours of 2024 (mean
  difference between −0.028 and +0.014).
- Requiring every hop gives the lowest mean. On the path to Tokyo, the longest and the one where the
  middle of the path was expected to matter, the median scores lower with every hop than with the
  two end points in six of the nine usable rows, by up to 0.075 (Buenos Aires heard at Tokyo:
  0.578 to 0.526 and 0.591 to 0.560 in 2015, 0.697 to 0.628 and 0.628 to 0.553 in 2024), and higher
  in three (by 0.001, 0.005 and 0.037). These data give no support to adding the middle of the path, and are
  consistent with the practice of the Recommendation. Tokyo is within about 1,600 km of the antipode
  of Buenos Aires, where the great circle is poorly defined, so the test is not a clean one.

A small share of the cells of the TEC table is zero or negative (0.002 % in 2015, 0.010 % in 2019,
0.007 % in 2024; 0.023 % poleward of 50° in 2019). In those hours the TEC-corrected MUF of that path
has no value and the other path is used alone.

### 6.5 Hours heard that the median MUF gave as closed

For P.1240 with dmax ≤ 3000 km, [results/pilot-misses-p1240-3000.txt](results/pilot-misses-p1240-3000.txt)
counts by UTC hour the hours heard in which the median MUF, by the better path, was below 0.85 of the
band. They are not spread evenly over the opening. They concentrate in its first hours, as in these
examples, and less markedly in its last ones:

| Direction, band, year | First hours of the opening | Later |
|---|---|---|
| Buenos Aires heard at New York, 10 m, 2024 | 10–11 UTC: 72 of 72 | 13 UTC: 36 of 146; 17–23 UTC: 0 of 1,477 |
| Buenos Aires heard at New York, 15 m, 2024 | 10 UTC: 19 of 19 | 12–23 UTC: 0 of 1,215 |
| Buenos Aires heard at Paris, 10 m, 2015 | 09–10 UTC: 30 of 33 | 12 UTC: 36 of 84; 17 UTC: 13 of 78 |
| Tokyo heard at Buenos Aires, 10 m, 2024 | 20–21 UTC: 33 of 34 | 22–23 UTC: 0 of 60 |
| New York heard at Buenos Aires, 15 m, 2019 | 11–12 UTC: 99 of 99 | 17 UTC: 34 of 164; 21 UTC: 0 of 167 |

An example of the last hours is Buenos Aires heard at New York on 10 m in 2024, 01–03 UTC: 19 of 24.
The band is heard earlier and later than the median basic MUF allows: the opening predicted
is narrower than the one observed. The hours given as closed do not concentrate in the evening of
the equatorial crossing, as they would if evening transequatorial modes were their main cause.

One case is of level rather than of time: New York heard at Buenos Aires on 15 m in 2019, where 609
of 1,710 hours heard were given as closed, through most of the day.

Possible causes, none of them separated here: reception above the basic MUF, which is what the
operational MUF describes and which weighs most where the prediction is near the band; the smoothing
of the sunrise in monthly maps; and the half hour of section 6.6, which was tested and is not it.

### 6.6 Median maps at the hour and at the middle of the hour

Taking the maps 30 minutes after the hour changes the median foF2 by up to 14 % at sunrise (Buenos
Aires, March 2024, 10 UTC: 6.4 to 7.3 MHz). The effect on the results is small:

| | Maps at the hour | Maps at the middle of the hour |
|---|---|---|
| Mean AUC, median, simple MUF | 0.617 | 0.612 |
| Mean AUC, with TEC, simple MUF | 0.631 | 0.630 |
| Mean AUC, median, P.1240 with dmax ≤ 3000 km | 0.610 | 0.604 |
| Mean AUC, with TEC, P.1240 with dmax ≤ 3000 km | 0.628 | 0.625 |
| RMS error against ionosondes, 2015 / 2019 / 2024, MHz | 1.52 / 1.10 / 1.75 | 1.49 / 1.07 / 1.76 |
| The same with the TEC correction | 1.42 / 1.12 / 1.64 | 1.39 / 1.10 / 1.65 |

Neither the spots nor the ionosondes distinguish the two conventions. A shift in time moves both
edges of the predicted opening the same way, and cannot widen it. The maps at the hour are kept.

### 6.7 Beacons heard at skimmers

Usable pairs beyond 4000 km:

| Year | 15 m | 10 m | Skimmers (15 m / 10 m) | Testable hours (15 m / 10 m) |
|---|---|---|---|---|
| 2015 | 116 | 51 | 27 / 16 | 378,473 / 116,892 |
| 2019 | 76 | 1 | 26 / 1 | 133,225 / 1,195 |
| 2024 | 371 | 218 | 63 / 51 | 1,595,598 / 780,079 |

833 pairs in all, of which 139 between 10,000 and 13,000 km and 79 beyond; 83 have an end within
1,000 km of Buenos Aires. Between 5 % and 9 % of the testable hours are heard.

Mean AUC over the usable pairs, path MUF by P.1240 with dmax ≤ 3000 km, with 95 % intervals for the
difference. The list pair by pair is in
[results/beacon-ci-p1240-3000.txt](results/beacon-ci-p1240-3000.txt).

All testable hours:

| Pairs | Number | Median | With TEC | TEC − median |
|---|---|---|---|---|
| All | 833 | 0.663 | 0.681 | +0.018 [+0.015, +0.020] |
| 2015 | 167 | 0.690 | 0.708 | +0.018 [+0.013, +0.024] |
| 2019 | 77 | 0.730 | 0.759 | +0.028 [+0.024, +0.033] |
| 2024 | 589 | 0.647 | 0.663 | +0.016 [+0.013, +0.019] |
| 15 m | 563 | 0.620 | 0.643 | +0.023 [+0.020, +0.026] |
| 10 m | 270 | 0.753 | 0.760 | +0.007 [+0.003, +0.010] |
| 4,000–7,000 km | 316 | 0.688 | 0.701 | +0.012 [+0.009, +0.015] |
| 7,000–10,000 km | 299 | 0.643 | 0.661 | +0.018 [+0.015, +0.021] |
| 10,000–13,000 km | 139 | 0.630 | 0.654 | +0.024 [+0.020, +0.028] |
| Over 13,000 km | 79 | 0.696 | 0.723 | +0.028 [+0.022, +0.033] |
| An end within 1,000 km of Buenos Aires | 83 | 0.653 | 0.669 | +0.016 [+0.011, +0.022] |

Edge hours:

| Pairs | Number | Median | With TEC | TEC − median |
|---|---|---|---|---|
| All | 610 | 0.550 | 0.594 | +0.045 [+0.039, +0.050] |
| 2015 | 125 | 0.533 | 0.590 | +0.057 [+0.044, +0.069] |
| 2019 | 40 | 0.539 | 0.613 | +0.074 [+0.060, +0.088] |
| 2024 | 445 | 0.555 | 0.594 | +0.038 [+0.032, +0.045] |
| 15 m | 391 | 0.534 | 0.587 | +0.053 [+0.046, +0.060] |
| 10 m | 219 | 0.578 | 0.607 | +0.030 [+0.021, +0.037] |
| An end within 1,000 km of Buenos Aires | 60 | 0.579 | 0.600 | +0.021 [+0.010, +0.031] |

The difference is clear, pair by pair, in favour of the TEC correction in 305 pairs and against it
in 38, of 833; over the edge hours, in 230 and 26 of 610. With no effect, about 21 pairs on each
side would be expected in the first case and 15 in the second.

Reading:

- The gain of the TEC correction is clear in every class of pairs: each year, each band, each range
  of distance. Over the edge hours it is about three times the gain found with ordinary stations
  (section 6.3), and it is clear in 2024, where with stations it was not.
- It is larger at solar minimum, on 15 m and on the longer paths, and about half the overall value
  for the pairs with an end near Buenos Aires, which agrees with the weaker result of the
  correction at low latitudes against ionosondes (section 6.2).
- In absolute terms the scores stay modest. Over the edge hours the correction takes the mean AUC
  from 0.55 to 0.59. On 15 m in 2024 the median scores 0.584 even with a transmitter that is always
  on: when the band is predicted open most of the time, the MUF does not decide whether it is heard.
- The simple path MUF gives the same picture: 0.657 and 0.674 over all hours, a difference of +0.016
  [+0.014, +0.019]; +0.046 [+0.039, +0.051] over the edge hours.
- The mean scores are higher than those of section 6.3 (0.66 against 0.61 for the median), but the
  paths are not the same, so the two cannot be compared as a measure of what the ambiguity of
  activity costs.

The intervals cover the sampling of days. The 833 pairs share at most 63 skimmers a band, and a
receiver with a fault of its own affects all its pairs together; that is not in the intervals.

### 6.8 Signal in the hours heard that the median MUF gave as closed

If the hours of section 6.5 were reception above the basic MUF, by scatter or other marginal
modes, their signals should be weaker than those of the hours given as open. For the beacons the
transmitter, its power, its antenna and its frequency are the same in both, and the comparison is
made within each pair, so that the receiver is the same too. For each pair with at least ten hours
heard of each kind (377 pairs), with the median MUF below 0.85 of the band for "closed" and at or
above 1.00 for "open":

| Quantity | Closed | Open | Closed against open, median over pairs [quartiles] |
|---|---|---|---|
| Signal-to-noise ratio reported, dB (median of pairs) | 9.0 | 10.0 | −1.0 [−2.2, 0.0]; lower in 61 % of pairs |
| The same within thirds of the occupation of the band | | | −0.5 [−2.0, +1.0]; lower in 56 % of 359 pairs |
| Reports of the beacon in an hour heard (mean of pairs) | 1.43 | 1.61 | ratio 0.90 [0.80, 1.01]; lower in 73 % of pairs |
| Stations reported by the skimmer in the hour (median of pairs) | 11 | 26 | |

The hours given as closed carry signals about 1 dB weaker and are decoded about 10 % fewer times
than the hours given as open. Both differences have the sign expected of weaker signals and both
are small. On this evidence the hours heard and given as closed are not, in the main, marginal
reception: the band was open much as in the other hours, and it is the median MUF that is too low
there.

Three reservations. The signal-to-noise ratio of the RBN is relative to the noise of that receiver
at that moment, not a field strength; the band is less occupied in the hours given as closed (11
stations reported against 26), which changes the conditions of the receiver, and comparing hours of
similar occupation is only a partial control. A skimmer reports only what it decodes, so the ratio
reported is cut off from below and would not show a population of signals near the threshold; the
number of reports in the hour is not cut off in that way, but the RBN does not repeat a report at
every transmission, and with about 1.5 reports an hour its range is narrow. And the same count with
the TEC-corrected MUF, which would show how many of these hours the correction recovers, was not
made.

### 6.9 Hours given as closed that the TEC correction opens

For the beacons, with the path MUF by P.1240 with dmax ≤ 3000 km and "closed" meaning a MUF below
0.85 of the band, summing testable hours over the 833 pairs
([results/beacon-recovered.txt](results/beacon-recovered.txt)):

| Hours | Heard | Moved by TEC | Not heard | Moved by TEC | Ratio of the shares |
|---|---|---|---|---|---|
| Closed by the median, opened by TEC | 39,451 | 26.0 % | 1,142,426 | 9.7 % | 2.67 |
| Not closed by the median, closed by TEC | 190,449 | 3.9 % | 1,633,144 | 7.9 % | 0.49 |

The correction opens hours heard nearly three times as readily as hours not heard, and closes them
half as readily: it does not move the MUF at random. By year and band the first ratio runs from
2.31 (15 m, 2024) to 4.62 (15 m, 2019). It leaves closed 74 % of the hours heard that the median
gave as closed.

The same figures give the share of testable hours in which the beacon is heard, by what the two
predictors say:

| Median | With TEC | Share heard |
|---|---|---|
| not closed | (any) | 10.4 % |
| closed | not closed | 8.4 % |
| not closed | closed | 5.4 % |
| closed | closed | 2.8 % |

The hours that the correction opens are heard almost as often as those the median already gave as
not closed. And a beacon is heard in about one hour in ten of those the median gives as not closed: for
a transmitter of 100 W with a vertical antenna, a MUF above the band is far from sufficient. What
the MUF predictors lack in order to separate heard from not heard is mostly not a better MUF but
the strength of the signal against the noise.

These are sums of hours, so the pairs with most hours weigh most, and they carry no intervals.

### 6.10 foF2 from another ionosonde, against the TEC correction

A map that assimilates ionosondes corrects the median with what the ionosondes measure. To see how
far such information carries, the foF2 of each ionosonde was predicted from one other ionosonde:
the median at the first, times the ratio of foF2 measured to the median at the second in the same
UTC hour. It is compared with the TEC correction at the first station over the same hours, with the
median of the maps and with each station's own median of the month, as in section 6.2. Twelve
stations, March and September of the three years; each pair of stations counts in both directions
([results/sonde-transfer.txt](results/sonde-transfer.txt)). RMS error in MHz:

| Distance to the other station | Pairs | Hours | Map | Map + TEC | Map + ionosonde | Own | Own + TEC | Own + ionosonde |
|---|---|---|---|---|---|---|---|---|
| up to 1,500 km | 8 | 4,908 | 1.24 | 1.04 | 0.83 | 1.07 | 0.92 | 0.77 |
| 1,500 to 3,000 km | 42 | 22,284 | 1.71 | 1.67 | 2.36 | 1.25 | 1.16 | 1.80 |
| 3,000 to 5,000 km | 64 | 33,808 | 1.47 | 1.46 | 2.00 | 1.10 | 1.01 | 1.59 |
| 5,000 to 8,000 km | 98 | 56,852 | 1.46 | 1.39 | 1.98 | 1.10 | 0.96 | 1.54 |
| over 8,000 km | 70 | 40,364 | 1.12 | 1.03 | 1.65 | 0.90 | 0.76 | 1.26 |

The first row holds two pairs of stations only, and they disagree:

| Stations | km | Hours | Map | Map + TEC | Map + ionosonde |
|---|---|---|---|---|---|
| Roquetes and El Arenosillo (41° N, 37° N) | 746 | 4,318 | 1.13 / 1.18 | 0.94 / 1.02 | 0.50 / 0.52 |
| Campo Grande and Cachoeira Paulista (20° S, 23° S) | 1,062 | 590 | 1.94 / 1.57 | 1.62 / 1.21 | 2.17 / 1.75 |

- At mid-latitudes, an ionosonde 750 km away halves the error of the median and does much better
  than the TEC correction (0.5 MHz against 0.9 to 1.0).
- At low latitudes, an ionosonde 1,060 km away does worse than the unmodified median, and the TEC
  correction does better than both. This rests on 590 hours.
- Beyond 1,500 km the single ionosonde does worse than the unmodified median in every range of
  distance, while the TEC correction keeps its modest gain.

This is not a test of any existing map. A map that assimilates ionosondes combines many stations and
gives each less weight with distance, falling back on its median far from all of them, so it would
not show the losses of the third and following rows; and carrying a ratio over at the same UTC hour
ignores the difference of local time between stations apart in longitude. What the comparison
supports is narrower: the information of an ionosonde is strong and local, on a scale of several
hundred kilometres at mid-latitudes and less at low latitudes, and the TEC correction is weaker but
available everywhere. With two pairs closer than 1,500 km, the distance at which one overtakes the
other is not determined.

### 6.11 The beacon and the stations near it

A beacon is always on the air but is a weak transmitter; the stations around it are stronger and
many, but are on the air when their operators choose. For each testable hour of the 833 pairs, the
same skimmer either reported the beacon or not, and either reported or not some station whose place
is within 500 km of the beacon, on the same band, away from the beacon frequency
([results/beacon-activity.txt](results/beacon-activity.txt)). Over 3,005,470 testable hours:

| | Share of the testable hours |
|---|---|
| Beacon heard | 7.6 % |
| Some station near the beacon heard | 8.9 % |
| Either | 14.8 % |
| Of the hours with the beacon heard, some station heard | 22.2 % |
| Of the hours with some station heard, the beacon heard | 19.2 % |

The two overlap little: each misses about four in five of the hours in which the other shows the
path to be open. Counting only stations heard in CW changes nothing of note (8.5 %, 21.5 % and
19.3 %; [results/beacon-activity-cw.txt](results/beacon-activity-cw.txt)).

The share of hours with some station heard, given that the beacon is heard, measures how often the
stations of a region make an open path visible. It is ordered, and far from uniform:

| | Stations heard, given the beacon |
|---|---|
| Monday to Friday / Saturday and Sunday (UTC) | 19.4 % / 29.6 % |
| Local solar time at the beacon, 00–06 / 06–12 / 12–18 / 18–24 | 4.7 % / 27.4 % / 24.6 % / 15.2 % |
| 15 m: 2015 / 2019 / 2024 | 23.4 % / 10.3 % / 15.9 % |
| 10 m: 2015 / 2024 | 24.1 % / 37.6 % |
| New York, Lohja, Mt. Asama, Mt. Umunhum | 74.5 %, 63.0 %, 54.2 %, 50.5 % |
| Buenos Aires | 40.2 % |
| Novosibirsk, Tel Aviv, Masterton, Maui, Hong Kong | 23.5 %, 15.8 %, 15.5 %, 13.6 %, 10.3 % |
| Colombo, Madeira, Pretoria, Caracas, Roleystone, Lima | 7.3 %, 6.5 %, 5.6 %, 4.6 %, 3.6 %, 1.3 % |

It follows the day of the week, the local time and, above all, how many stations there are in the
region. Where they are few, the beacon is nearly the only evidence that a path is open: from Lima,
Caracas, Madeira or Pretoria the beacon is heard three to nine times as often as any station.

The reverse share, the beacon heard given that stations are, lies between 10 % and 28 % for every
beacon. It does not follow the population, as expected of a property of the transmitter.

The places of the stations are those of section 2.2, with their errors; a station within 500 km is
not on the same path as the beacon; and a skimmer does not repeat every report, so "heard in the
hour" is a coarse measure for both.

### 6.12 The same paths judged by the beacon, by the stations, and by either

The predictors were scored again on the same pairs and the same testable hours, changing only what
counts as heard: the beacon (section 6.7), some station within 500 km of the beacon, or either. Path
MUF by P.1240 with dmax ≤ 3000 km; mean AUC over the usable pairs
(the files `beacon-ci-p1240-3000*.txt` among [the results](https://github.com/LU5DX/lu5dx-muf-validation/tree/main/docs/results)).

All testable hours:

| Heard | Usable pairs | Median | With TEC | TEC − median | Clear for / against |
|---|---|---|---|---|---|
| The beacon | 833 | 0.663 | 0.681 | +0.018 [+0.015, +0.020] | 305 / 38 |
| Either | 833 | 0.683 | 0.693 | +0.011 [+0.007, +0.014] | 261 / 40 |
| Stations near the beacon | 710 | 0.689 | 0.691 | +0.002 [−0.004, +0.010] | 100 / 31 |

Edge hours:

| Heard | Usable pairs | Median | With TEC | TEC − median | Clear for / against |
|---|---|---|---|---|---|
| The beacon | 610 | 0.550 | 0.594 | +0.045 [+0.039, +0.050] | 230 / 26 |
| Either | 733 | 0.568 | 0.599 | +0.031 [+0.023, +0.039] | 232 / 35 |
| Stations near the beacon | 553 | 0.585 | 0.597 | +0.013 [−0.002, +0.028] | 87 / 26 |

- On the same paths and hours, the gain of the TEC correction is clear when the beacon is the
  observation and is not distinguishable from zero when the stations are. With either, it lies
  between the two.
- The median scores higher with the stations than with the beacon (0.689 against 0.663). Part of
  that is sensitivity. Part is likely to be that operators are on the air at the hours in which a
  band is usually open, so that activity follows the same daily and seasonal pattern as the median;
  this was not separated.
- The TEC correction carries only what is particular to the day. The activity of stations also
  varies from day to day, for reasons that have nothing to do with the ionosphere, and that
  variation falls on the same scale. This is the most direct explanation available for the weak and
  uneven gain found with ordinary stations in section 6.3, including its absence over the edge hours
  of 2024: the observation was too noisy from day to day to show an effect of this size.
- The numbers of usable pairs differ between the three rows, so the means are not over identical
  sets.

For judging a correction that acts from day to day, the beacon alone is the cleaner observation.
The stations add sensitivity and coverage, which matter for describing when a path opens, and they
bring with them the habits of their operators.

### 6.13 Five bands and sixteen years

!!! info "The main study starts here"

    From this section on, every year from 2011 to 2026 and the five bands of the beacons.

After the pilot, the tables were rebuilt as a data set covering nine bands for stations, five for the
beacons, and 2011 to 2026 for the predictions ([DATASET.md](DATASET.md)). The first question put to
it repeats section 6.9 on all of it: the share of hours in which the beacon is heard, by what the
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

On every band the four shares fall in the same order as in section 6.9. The hours that the
correction opens are heard two to six times as often as those it leaves closed, and the hours it
closes about half as often as those it leaves open; the contrast grows with frequency, as it should
if the MUF matters more the higher the band. These are sums of hours without intervals, over pairs
that are not the 833 of section 6.7, and with a looser condition for a testable hour; they show that
the pattern is not particular to two bands and three years, and no more than that. The scoring of
sections 6.7 and 6.12 has not yet been repeated on the data set.

### 6.14 The ionosonde, the TEC correction and the median on the same paths

Sections 6.2 and 6.10 compared the predictors of foF2 with foF2. Here they are taken to the path and
judged by what was heard, in the regions where ionosondes, beacons and receivers are dense.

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
Scoring and intervals as in sections 5.3 and 5.5; a pair is a beacon, a skimmer, a band and a year.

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
correction weakest (sections 6.2 and 6.10). What the pairs show is that the advantage of an ionosonde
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
is below TEC (−0.003) and carried by TEC it is above (0.695 against 0.693). Unlike section 6.12, on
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

### 6.15 The long path

Section 6.14 takes the short path only, since no ionosonde lies along the long path of those paths. The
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

The MUF of the long path was scored as in section 5.3 over the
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
receivers, from 1 January 2011 to 7 December 2026 (section 6.14):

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
section 6.14 says why that choice was wrong.

The long path shows in the hours heard on paths beyond 14,000 km, from 20 m to 12 m, and is rare
with beacons; its MUF separates those hours (0.64), and a gain of the TEC correction proper to it is
not established (section 6.15).

What has not been shown: how any of this compares with a nowcast that assimilates ionosondes; what
holds at low latitudes and in the southern hemisphere beyond the few pairs there are, on which the
ionosonde did not do better than the TEC correction; what another set of ionosondes and receivers would
give, since the intervals describe the variation between days and some classes of distance rest largely
on one ionosonde; whether a real-time TEC product does as well
as the rapid one used here; and how much of what the three miss is absorption, which none of them
describes.

### 7.2 One by one

**The main study: five bands, 2011 to 2026 (sections 6.14 and 6.15).**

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

**The pilot: two bands and the years 2015, 2019 and 2024 (sections 6.1 to 6.12).**

- **P1.** With these data, the TEC correction improves foF2 at mid-latitudes and not consistently at
  low latitudes, and adds little at solar minimum.
- **P2.** The control points of paths from central Argentina to Europe and North America fall at low
  latitudes, where the correction is weakest.
- **P3.** Against spots, the correction gives a gain over the median of 0.015 in AUC on average over
  all testable hours, with a 95 % interval of 0.005 to 0.024; between 0.011 and 0.019, always clear,
  across five computations of the path MUF. Over the hours in which the median cannot decide, the
  gain is clear in 2015 and 2019 and absent in 2024, and over the three years it is not
  distinguishable from zero.
- **P4.** A predictor made of the spots of other years separates heard from not heard better than
  either MUF predictor on average. The advantage is large and clear in 2024 and is not established
  in the other two years, 2015 and 2019. The TEC correction adds about 0.01 to it.
- **P5.** Computing the path MUF by Recommendation ITU-R P.1240-2, with or without a limit on the
  hop length, or at every hop, changes the mean score by 0.013 at most. What limits the MUF
  predictors here is not the formula that takes foF2 to the MUF.
- **P6.** The band is heard at the start and at the end of an opening in hours that the median basic
  MUF gives as closed. With beacons, the signals of those hours are within about 1 dB of those of
  the hours given as open and are decoded nearly as often, which points to a median MUF that is too
  low there rather than to marginal reception above it.
- **P7.** With beacons as transmitters, over 833 pairs of beacon and receiver on paths of 4,000 to
  20,000 km, the TEC correction improves the separation in every class of pairs: by 0.018 [0.015,
  0.020] over all testable hours and by 0.045 [0.039, 0.050] over the hours in which the median
  cannot decide, in 2024 as well. For pairs with an end near Buenos Aires the gain is about half of
  that. The scores remain modest in absolute terms.
- **P8.** The TEC correction opens the hours heard that the median gave as closed nearly three times
  as readily as those not heard, and recovers about a quarter of them. A beacon is heard in about
  one hour in ten of those in which the median MUF is above the band: the MUF is a necessary
  condition, and most of what decides reception is not in it.
- **P9.** Where an ionosonde is within several hundred kilometres at mid-latitudes, what it measures
  predicts foF2 much better than the TEC correction. Farther away, and at low latitudes even at
  1,000 km, a single ionosonde does not help and the TEC correction does, modestly. The two sources
  are complementary rather than equivalent.
- **P10.** A beacon and the stations around it show the same path open in different hours: each
  misses about four in five of the hours shown by the other. How often stations make an open path
  visible runs from 1 % to 75 % with the region, and follows the day of the week and the local time.
- **P11.** Judged by stations instead of by the beacon, on the same paths and hours, the gain of the
  TEC correction is no longer distinguishable from zero. Spots of ordinary stations are too noisy
  from day to day to measure a correction of this size; this qualifies P3, and beacons are
  the observation on which P7 rests.
- **P12.** No comparison was made with nowcasts that assimilate ionosonde measurements, nor with any
  prediction program in its full form; the median used here is not such a program.

## 8. Limits

### 8.1 Uncertainty

The intervals of section 5.5 describe the variation from the sampling of days within a year, and
only that.

- Days are resampled as if independent. Disturbed periods last several days and recur with the solar
  rotation; a resampling of longer blocks would give wider intervals. It has not been tried.
- The years are fixed. In the pilot, three years are not a sample of solar cycles, and the intervals say nothing
  about what another year would show; the difference between 2024 and the other two years is the
  largest effect in section 6.3 and rests on one year of each kind.
- The history predictor is taken as given: the years it draws on are not resampled.
- The definitions (circles, activity control, windows of the history, the 15 % of the edge in the
  pilot and the 10 % to 90 % of the days in section 6.14) are fixed, and the systematic limits of sections 8.3 and 8.4 are outside the intervals.
- Many comparisons are reported without correction for their number.

The comparisons with ionosondes of sections 6.1 and 6.2 have no intervals. The percentages of change
in RMS error given there are descriptive.

### 8.2 Scope

Of the pilot (sections 6.1 to 6.12): two bands, three years for the ionospheric predictors, two months for the ionosondes. With ordinary
stations, three paths from one region. With beacons, up to sixteen transmitters, all of 100 W
to a vertical antenna, in one direction, heard by at most 63 receivers a band, and nothing on 10 m at
solar minimum. Nothing is claimed there for the low bands, for paths shorter than 4000 km, or
for stations with directive antennas.

Of section 6.14: five bands from 14 to 28 MHz, 2011 to 2026, paths of 1,000 to 9,000 km by the short
way with an ionosonde within 1,000 km of each point of reflection; in practice Europe, North America
and the paths between them, with little from East Asia, South America, southern Africa and Australia.
Beacons of 100 W to a vertical antenna as transmitters. Ten ionosondes carry more than half of the
hours. Nothing is claimed for the bands below 14 MHz.

### 8.3 Model

What section 4 lists as not represented; a number of hops fixed by the median layer at the middle of
the path; foE at the index of foF2; a band represented by its lower edge; a median constant within
the month; the same index for foF2 and M(3000)F2; rapid TEC products standing in for what would be
real-time ones in operation. The TEC correction changes foF2 and leaves M(3000)F2, and with it the
height of the layer, at its monthly value. The first control point of the paths to Europe and North
America falls near the southern crest of the equatorial anomaly, where the maps are smoothest
relative to the gradients and where the correction does worst against ionosondes (section 6.2).

In section 6.14 a path is the short path along the great circle, reflected at the F2 layer in the
fewest hops; of the points of reflection of a path of three hops, the middle one is not examined. A
signal that arrives by the long path, off the great circle, along the twilight line, by sporadic E or
by transequatorial modes is, for the three predictors alike, an hour heard with the path closed. The
direction of arrival is not observed, so that propagation off the great circle cannot be told apart
from the rest with these data.

### 8.4 Observation

The limits of the activity control (section 5.2) and of the positions (section 2.2); the network
changed greatly over the period; 12.3 % of the spots are left out for lack of a position, unevenly by
year; all modes are pooled although their decoding thresholds differ.

### 8.5 History predictor

It inherits every habit and bias of the network and would not transfer to a place or a time without
comparable activity. Its windows are untuned. It is scored on the same three years as the others, but
draws on eighteen.

The sources of the data and those who operate the instruments are acknowledged in
[Acknowledgements](ACKNOWLEDGEMENTS.md).

## References

Bilitza, D., et al. (2022). The International Reference Ionosphere model: a review and description of
an ionospheric benchmark. *Reviews of Geophysics*, 60, e2022RG000792.

Forsythe, V. V., Bilitza, D., Burrell, A. G., Dymond, K. F., Fritz, B. A., and McDonald, S. E. (2024).
PyIRI: whole-globe approach to the International Reference Ionosphere modeling implemented in Python.
*Space Weather*, 22. https://doi.org/10.1029/2023SW003739

Gulyaeva, T., Arikan, F., Hernández-Pajares, M., Stanislawska, I., and Padokhin, A. (2026). A
computationally efficient method for deriving instantaneous F2 layer peak parameters from
climatological maps and TEC observations. *Journal of Geophysical Research: Space Physics*, 131,
e2025JA034160. https://doi.org/10.1029/2025JA034160

Hernández-Pajares, M., et al. (2009). The IGS VTEC maps: a reliable source of ionospheric information
since 1998. *Journal of Geodesy*, 83, 263–275.

ITU-R (2015). Recommendation P.1240-2: ITU-R methods of basic MUF, operational MUF and ray-path
prediction.

ITU-R (2007). Recommendation P.533-9: Method for the prediction of the performance of HF circuits.

Reinisch, B. W., and Galkin, I. A. (2011). Global Ionospheric Radio Observatory (GIRO). *Earth,
Planets and Space*, 63, 377–381. http://spase.info/SMWG/Observatory/GIRO

Roma-Dollase, D., et al. (2018). Consistency of seven different GNSS global ionospheric mapping
techniques during one solar cycle. *Journal of Geodesy*, 92, 691–706.

SILSO, World Data Center for the Sunspot Index and Long-term Solar Observations, Royal Observatory of
Belgium, Brussels. Sunspot number, version 2.0: monthly mean and 13-month smoothed monthly total sunspot
number. https://www.sidc.be/SILSO/
