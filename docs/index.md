# Ionosondes, TEC and the monthly median as predictors of HF openings

A validation against sixteen years of reception reports.

Martin, LU5DX. Work in progress; not peer reviewed.

## The question

The maximum usable frequency of an HF path follows foF2 at the points where the wave is reflected.
foF2 can be taken from three places: from monthly median maps, which know the season and the solar
cycle but not the day; from those maps corrected by the total electron content (TEC) measured that
day from navigation satellites, as proposed by Gulyaeva et al. (2026); or from an ionosonde, which
measures foF2 itself but only where it stands.

How much better is each than the one before, at predicting whether a path is actually open, and how
far from an ionosonde does its measurement stay useful?

## How it was tested

Each of the three gives a MUF for a path and an hour. Each is scored by how well that MUF separates
the hours in which a beacon of the NCDXF/IARU International Beacon Project was reported by a receiver
of the Reverse Beacon Network from the hours in which it was not, while the receiver was reporting
other signals on the band. The score is the area under the ROC curve: 0.5 is chance, 1 is a perfect
separation. The beacons transmit day and night with the same power and antenna, so that a path that
is not heard is not a path on which nobody was calling. As a second observation, the stations within
500 km of the beacon are used in its place, and together with it.

Paths of one to three hops by the short path, with an ionosonde within 1,000 km of each point of
reflection, five bands
from 14 to 28 MHz, 1 January 2011 to 7 December 2026: 18.4 million hours. Intervals come from resampling whole days.

## What came out

Mean over the pairs of beacon, receiver, band and year:

| foF2 from | All hours (5,392 pairs) | Hours in doubt (4,947 pairs) |
|---|---|---|
| Monthly median | 0.659 | 0.557 |
| Median corrected by TEC | 0.675 | 0.590 |
| Ionosonde near the point of reflection | 0.687 | 0.613 |
| Ionosonde, carried to the point with the TEC-corrected maps | 0.693 | 0.618 |

An hour is in doubt when, for that pair and year, the beacon was heard on 10 % to 90 % of the days of
that month at that hour: neither almost always open nor almost always closed.

Each step is clear of zero. On the hours in doubt, TEC over the median by 0.033 [0.031, 0.035] and the
ionosonde over TEC by 0.023 [0.022, 0.025] (95 % intervals). The TEC correction, which needs no
ionosonde, gives somewhat more than half of what an ionosonde gains on the median.

The advantage of the ionosonde over TEC is about 0.03 on the hours in doubt with the ionosonde within
750 km of the point of reflection, and smaller, 0.01 to 0.02, from there to 1,000 km.

The order of the three is the same on the five bands, in every year with enough paths, by day and by
night, with a disturbed geomagnetic field, in three parts of the year, and whether a path is judged
by the beacon, by the stations around it, or by either. The gain of the TEC correction is largest
with a disturbed field.

These differences are a few hundredths, and the figures were revised after an outside review: an
earlier choice of the hours in doubt, made with the median itself, gave the ionosonde an advantage two
to four times as large.

## What it does not show

- No comparison was made with a nowcast that assimilates ionosondes, such as those behind the maps
  that radio amateurs use every day. Here only the nearest ionosonde is used, as
  measured or carried to the point with the TEC-corrected maps.
- This is a result for mid-latitudes of the northern hemisphere, where nearly all of these paths are.
  On the 39 pairs with the middle of the path south of the equator, most of them at low latitudes in
  South America with the ionosonde far from the point of reflection, the ionosonde as measured did
  worse than the TEC correction, and reached it only when carried to the point. In an earlier pilot
  on paths out of Argentina the TEC correction itself did worse near the equatorial anomaly.
- The TEC maps are a product available some hours later, not a real-time one.
- A signal that arrives by the long path, off the great circle, along the twilight line or by sporadic
  E is outside what the three predict. The long path was looked at apart: it shows on paths beyond
  14,000 km and is rare with beacons.
- Ten ionosondes carry more than half of the hours. Leaving out any one of them moves no difference
  by more than 0.003, but the intervals describe the variation between days, not what another set of
  ionosondes and receivers would give.
- The solar index of 2026 is an estimate; without that year the figures change by 0.004 at most.
- The best mean score over all the pairs is 0.693. Most of what decides whether a beacon is heard is
  not in foF2; absorption, which none of the three describes, is one part of it.
- The seasonal pattern of the scores is reported and not explained.

## Read on

- [The main result in full](METHOD.md#614-the-ionosonde-the-tec-correction-and-the-median-on-the-same-paths):
  section 6.14 of the method, with every table behind this page.
- [Method and results](METHOD.md): the data, the definitions, every result with its numbers, the
  conclusions and the limits. It keeps the order of the work, so an earlier pilot comes first.
- [The data set](DATASET.md): the tables behind the results and how to build them again.
- [What comes next](ROADMAP.md).
- [Acknowledgements](ACKNOWLEDGEMENTS.md).

## Data and credit

Reception reports: Reverse Beacon Network. Beacons: NCDXF/IARU International Beacon Project. TEC maps:
UPC-IonSAT. Median maps: CCIR, as computed by PyIRI. Sunspot numbers: SILSO, Royal Observatory of
Belgium. Ionosonde measurements: the Global Ionosphere Radio Observatory (Reinisch and Galkin, 2011), under licence CC BY-NC-SA 4.0 and the Rules of the
Road of the Lowell GIRO Data Center; the measurements themselves are not part of this site.
Geomagnetic and solar indices: NASA OMNI, GFZ Potsdam, NOAA. Full references are in
[Method and results](METHOD.md#references), and the stations and institutions in
[Acknowledgements](ACKNOWLEDGEMENTS.md).
