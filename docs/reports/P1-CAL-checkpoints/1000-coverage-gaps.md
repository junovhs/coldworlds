# The years Kepler wasn’t looking

We’ve checked 479 of 500 brightness records. A new side-by-side chart shows why a record spanning years can still miss most chances to see a planet cross its star. The lower record looks long at first glance, but it contains only four observing quarters. Months of blank space separate them.

![Usable intervals for a four-quarter Kepler star and a comparison with 18 quarters.](../../plots/p1-cal-1000-gaps.png)

## Technical details

Verified 479 unsealed receipts (447 new, 32 reused), with no failures logged at the checkpoint. 478 met the eight-quarter minimum. The lower trail is KIC 8878085 (Q2, Q6, Q10, Q14) and the upper one is KIC 1719974 (Q0–Q17); the latter is the lowest-numbered unmodified target in the audited subset with every quarter represented. The intervals are from the search receipts’ usable-coverage fields, on the BKJD time scale (days from the Kepler reference). The runner continues untouched. No recovery score or false-alarm rate is claimed. [Audit and target hashes](1000-quarter-audit.json) · [Coverage intervals plotted](1000-coverage-examples.json) · [Plot code](plot_coverage_gaps.py).
