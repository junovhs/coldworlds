# Three practice planets had the same kind of gap

We already knew the software could find some planted planet signals in Kepler's records. Could those practice signals also help test what happens when the telescope misses a dip? Of five long-interval planted signals already recovered by the repeating-dip search, three have only one window with data in one set of alternating dips. They give us examples to start with. Three is not enough to tell us how often a vetting test would wrongly reject a real planet.

![Five recovered planted signals plotted by their planted orbital interval and depth. Three have one window with data in one set of alternating dips; two have at least two in each set.](../../../plots/pipe02-injection-coverage.png)

**Technical details.** We checked all 34 planted receipts against the existing sealed calibration and replayed the existing recovery scorer, not the search. With the eight-quarter requirement, 26 planted signals matched a periodic peak; five had planted periods in 300–700 days. For those five, the recorded observed-window splits were three 2/1 and two 2/2, ignoring order. Planted depths spanned 1,785.50–12,211.37 ppm. A window with data need not yield a measurable depth. Recovered positives are conditioned on detection and do not test eclipsing binaries, shallow-signal performance or false vetoes. No new control pool was frozen and no Stage 3 verdict was changed.

[Machine-readable audit](coverage.json) · [Plot code](plot.py) · [Science review question](../../../runs/P1-VET.md#science-review-question). Replay: `PYTHONPATH=. python -m src.vetting_injection_coverage docs/reports/P1-CAL`.
