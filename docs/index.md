# Ionosondes, TEC and the monthly median as predictors of HF openings

A validation against sixteen years of reception reports.

Martin, LU5DX.

!!! info "Work in progress"

    Not peer reviewed. The figures were revised in December 2026 after an outside review; what
    changed, and why, is [in the method](METHOD.md#corrections).

## The question

The maximum usable frequency of an HF path follows foF2 at the points where the wave is reflected.
foF2 can be taken from three places: from monthly median maps, which know the season and the solar
cycle but not the day; from those maps corrected by the total electron content (TEC) measured that
day from navigation satellites, as proposed by Gulyaeva et al. (2026); or from an ionosonde, which
measures foF2 itself but only where it stands.

How much better is each than the one before, at predicting whether a path is actually open, and how
far from an ionosonde does its measurement stay useful?

## How it was tested

```mermaid
flowchart TB
  A["Monthly median"] --> M
  B["Median corrected by TEC"] --> M
  C["Ionosonde near the<br/>point of reflection"] --> M
  M["foF2 at the points<br/>of reflection"] --> P["MUF of the path<br/>(ITU-R P.1240)"]
  P --> S{{"Does it separate the hours<br/>heard from those not heard?"}}
  O["NCDXF/IARU beacons<br/>heard by the<br/>Reverse Beacon Network"] --> S
```

Each of the three gives a MUF for a path and an hour. Each is scored by how well that MUF separates
the hours in which a beacon was reported by a receiver from the hours in which it was not, while the
receiver was reporting other signals on the band. The score is the area under the ROC curve: 0.5 is
chance, 1 is a perfect separation. The beacons transmit day and night with the same power and
antenna, so a path that is not heard is not a path on which nobody was calling.

Paths of one to three hops by the short path, with an ionosonde within 1,000 km of each point of
reflection; five bands from 14 to 28 MHz; 1 January 2011 to 7 December 2026; 18.4 million hours.

## The result

![Score of each source of foF2, over all hours and over the hours in doubt](assets/charts/scores-light.svg#only-light)
![Score of each source of foF2, over all hours and over the hours in doubt](assets/charts/scores-dark.svg#only-dark)

| foF2 from | All hours (5,392 pairs) | Hours in doubt (4,947 pairs) |
|---|---|---|
| Monthly median | 0.659 | 0.557 |
| Median corrected by TEC | 0.675 | 0.590 |
| Ionosonde near the point of reflection | 0.687 | 0.613 |
| Ionosonde, carried to the point with the TEC-corrected maps | 0.693 | 0.618 |

Mean over the pairs of beacon, receiver, band and year. An hour is in doubt when the beacon was heard
on 10 % to 90 % of the days of that month at that hour: neither almost always open nor almost always
closed. [In full](METHOD.md#main-result).

## Questions and answers

???+ question "Does correcting the median with TEC improve the prediction?"

    Yes, by a little. The gain over the median is 0.015 [0.014, 0.016] over all hours and 0.033
    [0.031, 0.035] over the hours in doubt (95 % intervals). It needs no ionosonde and is there on
    the five bands and in every year with enough paths.

    [In full: the five compared](METHOD.md#main-result) ·
    [by band and by year](METHOD.md#by-band-and-year)

??? question "How much better is an ionosonde?"

    Better than the TEC correction by 0.013 [0.012, 0.013] over all hours and 0.023 [0.022, 0.025]
    over the hours in doubt. The TEC correction gives somewhat more than half of what an ionosonde
    gains on the median.

    [In full](METHOD.md#main-result)

??? question "How far from the point of reflection is an ionosonde still useful?"

    On the hours in doubt its advantage over the TEC correction is 0.03 to 0.04 with the ionosonde
    within 750 km of the point, and 0.01 to 0.02 from there to 1,000 km. Over all hours it falls with
    each class of distance and is gone beyond 750 km, unless its foF2 is carried to the point.

    ![Advantage of the ionosonde over the TEC correction by distance, with 95 % intervals](assets/charts/distance-light.svg#only-light)
    ![Advantage of the ionosonde over the TEC correction by distance, with 95 % intervals](assets/charts/distance-dark.svg#only-dark)

    [In full: by distance](METHOD.md#by-distance) ·
    [by direction](METHOD.md#by-direction)

??? question "What is the best of what was tried?"

    The two together: the foF2 of the ionosonde carried to the point of reflection with the
    TEC-corrected maps. It is the best of the five, or within 0.001 of the best, in every class of
    distance. Taking the factor M(3000)F2 from the ionosonde as well does not help.

    [In full: by distance](METHOD.md#by-distance) ·
    [the factor of the ionosonde](METHOD.md#own-factor)

??? question "When does the TEC correction help most?"

    With a disturbed geomagnetic field: 0.068 over the median with Kp of 4 or more, twice its gain
    over all the hours in doubt. More by night (0.047) than by day (0.030), and least from November
    to February (0.024). More on 10 m than on 20 m.

    [In full: by time of day, activity and season](METHOD.md#by-conditions)

??? question "Does it hold everywhere?"

    No. This is a result for mid-latitudes of the northern hemisphere, where nearly all of these
    paths are. On the 39 pairs with the middle of the path south of the equator, most of them at low
    latitudes in South America with the ionosonde far from the point of reflection, the ionosonde as
    measured did worse than the TEC correction, by 0.016 on the hours in doubt, and reached it only
    when carried to the point.

    At high latitudes of the north the order holds on the hours in doubt and the TEC correction gains
    most. An ionosonde in the auroral zone, as measured, did no better than the median over all
    hours, and was the best of all once carried to the point.

    [In full: paths south of the equator](METHOD.md#south) ·
    [paths at high latitudes](METHOD.md#high-latitudes)

??? question "How much of what is heard does the MUF explain?"

    A part, and not the larger one. The best mean score is 0.693, where 0.5 is chance. Most of what
    decides whether a beacon is heard is not in foF2; absorption, which none of the three describes,
    is one part of it, and how large a part has not been measured. The differences between the three sources of foF2 are a few hundredths.

    [In full: conclusions](METHOD.md#71-in-short) · [limits](METHOD.md#8-limits)

??? question "And the long path?"

    It shows on paths beyond 14,000 km, from 20 m to 12 m, in under 1 % of the hours with beacons.
    The MUF of the long path separates those hours (0.64). That the TEC correction predicts it better
    than the median is not established: the same difference appears on the paths used as a control.

    [In full: the long path](METHOD.md#63-the-long-path)

??? question "How firm is all this?"

    The order of the three holds on the five bands, by day and by night, in three parts of the year,
    with a disturbed field, and whether a path is judged by the beacon, by the stations around it or
    by either. Without 2026, whose solar index is an estimate, the figures change by 0.004 at most.
    Leaving out any one of the ten ionosondes that carry more than half of the hours moves no
    difference by more than 0.003.

    [In full: without 2026](METHOD.md#without-2026) ·
    [one ionosonde left out](METHOD.md#leaving-one-out) ·
    [judged by stations](METHOD.md#by-stations)

!!! warning "What it does not show"

    - No comparison was made with a map that assimilates ionosondes, such as those that radio
      amateurs use every day. Here only the nearest ionosonde is used.
    - The intervals describe the variation between days, not what another set of ionosondes and
      receivers would give. Some classes of distance rest largely on one ionosonde.
    - The TEC maps are a product available some hours later, not a real-time one.
    - A signal that arrives off the great circle, along the twilight line or by sporadic E is
      outside what the three predict.
    - Absorption is not modelled by any of the three.
    - The seasonal pattern of the scores is reported and not explained.

    [All the limits](METHOD.md#8-limits) · [what is pending](ROADMAP.md#what-comes-next)

## Read on

- [The main result in full](METHOD.md#62-the-ionosonde-the-tec-correction-and-the-median-on-the-same-paths):
  section 6.2 of the method, with every table behind this page.
- [Method and results](METHOD.md): the data, the definitions, every result with its numbers, the
  conclusions and the limits.
- [The pilot](PILOT.md): an earlier study on two bands and three years, with paths out of Argentina.
- [The data set](DATASET.md): the tables behind the results and how to build them again.
- [What is done and what is pending](ROADMAP.md), with the steps to reproduce every result.
- [Acknowledgements](ACKNOWLEDGEMENTS.md).

## Data and credit

Reception reports: Reverse Beacon Network. Beacons: NCDXF/IARU International Beacon Project. TEC maps:
UPC-IonSAT. Median maps: CCIR, as computed by PyIRI. Sunspot numbers: SILSO, Royal Observatory of
Belgium. Ionosonde measurements: the Global Ionosphere Radio Observatory (Reinisch and Galkin, 2011), under licence CC BY-NC-SA 4.0 and the Rules of the
Road of the Lowell GIRO Data Center; the measurements themselves are not part of this site.
Geomagnetic and solar indices: NASA OMNI, GFZ Potsdam, NOAA. Full references are in
[Method and results](METHOD.md#references), and the stations and institutions in
[Acknowledgements](ACKNOWLEDGEMENTS.md).
