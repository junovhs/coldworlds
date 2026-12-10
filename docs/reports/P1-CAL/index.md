# The search found 30 of 33 practice planets in well-observed stars

We planted artificial dips in real Kepler records to see what the search misses. It found 30 of 33 signals in stars with at least eight observing quarters (30 of 34 across all stars). Separately, 32 unmodified records need a closer look. None is a discovery.

The first chart shows which kinds of dips were easier to find. The second asks a different question: what still triggers the search when we turn dips into bumps? That test ran only the first pass, so it does not tell us how often the full search gets fooled.

![Recovery by depth and orbit length. Each point has a 95% interval.](../../plots/p1-cal-completeness.png)

![First-pass flipped-record rates across score cutoffs. The frozen cutoff is highlighted.](../../plots/p1-cal-first-pass-noise.png)

## Technical details

| Measurement | All completed | At least eight observing quarters |
| --- | ---: | ---: |
| Search records | 500 | 499 |
| Planted signals recovered | 30/34 (88.2%) | 30/33 (90.9%) |
| Recovery among injections with at least one observed dip | 30/34 (88.2%) | 30/33 (90.9%) |
| Recovery among injections ≥1,000 ppm with at least one observed dip | 24/25 (96.0%) | 24/24 (100.0%) |
| Unmodified records flagged by DEC-14 | 32/466 (6.9%) | 32/466 (6.9%) |

- The frozen benchmark scorer can match the planted signal by periodic, paired-dip or single-dip evidence. Of the recoveries, 26 were periodic orbit matches, 3 were paired dips and 1 matched a single dip. Dip matches alone do not establish an orbit. No search settings were changed. Small bins have wide exact 95% intervals; counts and uncertainties are in the [statistics receipt](statistics.json).
- The [vetting pool](vetting-pool.json) identifies unmodified stars and qualifying peaks, with quarter counts and an eight-quarter flag. The pool rate (32/466 (6.9%), 95% interval 4.74%–9.56%) measures workload, not false alarms. Its members can include real planets or astrophysical variability.
- On the independent [320 reflected records](../READY-01/consistency.md), the frozen threshold flagged 2/320 (0.6%) on the first pass, exact two-sided 95% interval 0.08%–2.24%. This does not calibrate false alarms for the whole multi-pass pipeline. The overall calibration gate stays open.
- Completed 500/500 (100.0%) of frozen enrollment. One record fell below eight quarters and contained one of the planted signals. The search missed that signal; the coverage-qualified result is shown separately. The run met its numerical checks: at least 98% completed, a 1–15% pool, and at least 80% recovery on large observable injections. Neither stop threshold fired. [Full-pipeline follow-up proposed for science review](../../runs/P1-CAL-NULL.md).
- [Manifest and injection truth audit](verification.json), [seal](sealed.json), [compressed search receipts](receipts.jsonl.gz), and [run plan](../../runs/P1-CAL.md). Bundle SHA-256: 22fab7e28669edd1fee2878e0bbc15ae8c9341f4d5f656fc478e5e1f765ece35.
