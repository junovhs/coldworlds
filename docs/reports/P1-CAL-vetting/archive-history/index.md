# The 46 patterns don’t match Kepler’s archived events

We checked what Kepler previously flagged on the same 14 stars. Its archive listed 16 events, but none had the same repeating interval as the signals we’re checking. That doesn’t mean the remaining patterns are planets. The chart shows why a previous alert on a star doesn’t automatically account for a different dip pattern on that same star.

![Earlier Kepler events and unvetted search peaks, shown as period versus star. None has a direct period match.](../../../plots/p1-cal-archive-history.png)

## Technical details

- Checked all 46 unvetted DEC-14 peaks from the [initial screen](../index.md), across 14 stars. Each input was checked against the published seal and corresponding receipt hash.
- Queried the NASA Exoplanet Archive’s [Q1–Q17 DR25 threshold-crossing events](https://exoplanetarchive.ipac.caltech.edu/docs/program_interfaces.html#tce), with periods in days and midpoints in BKJD. The archive returned 16 events on 8 of the 14 stars. No event was within 1% of the same star’s search period. The rule for a direct match additionally requires two covered windows to align within half the published transit duration.
- This check does not test harmonics for these event-table rows and does not establish novelty. It does not count for the false-alarm gate or promote any signal to a candidate.
- [Archive query, input digest and annotations](tce-crosscheck.json) · [Screening code](https://github.com/junovhs/coldworlds/blob/694a359c7902c4945394f22fdd72438d8ff5c58f/src/vetting_archive_history.py) · [Plot code](plot_periods.py).
