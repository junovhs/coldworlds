# Shuffling the years broke the planted orbit, but left a convincing look-alike

We planted dimming events 400 days apart, then moved whole years of the synthetic record without changing the observations inside them. The search no longer picked the planted orbit. It picked a different rhythm, around 345 days. That is why we need to measure false alarms in scrambled data rather than assume shuffling gets rid of every convincing pattern.

![Two search-score plots show the strongest peak move from 400 to 345 days after shuffling.](../../plots/p1-cal-scramble-synthetic.png)

## Technical details

One synthetic example uses four year blocks, 16 quarters and 4,208 observations. The regression test verifies that the cadence and gaps within each quarter are unchanged, flux is not reflected, and every block moves while retaining its Kepler observing season. TransitLeastSquares 2.3.0 scanned 300–490 days with the same settings before and after shuffling. Its strongest peak moved from 400.04 d (SDE 23.51) to 345.01 d (SDE 21.53). This seed reversed the four blocks; the new peak is close to twice the 372.53-day shift minus 400 days (345.06 days), consistent with an alias created by the reversal. The test does not establish that arbitrary shuffles erase all coherent signals.

The real-data pilot requires a separately frozen, unsearched sample with eight usable distinct quarters, catalogue exclusions for known KOIs and eclipsing binaries, and grouping by number of years. No real stars were searched here. The original reflected run stays blocked; this synthetic result cannot be counted as a false-alarm rate or a passing pilot.

[Measured synthetic receipt](synthetic.json) · [Plot code](plot.py) · [Transform](../../../src/sde_calibration.py) · [Regression test](../../../tests/test_null_scramble.py).
