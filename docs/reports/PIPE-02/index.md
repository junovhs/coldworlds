# The vetting pipeline separates a known planet from a false alarm

The new automatic check recognized Kepler-1026 b and rejected a known eclipsing binary before running expensive checks. It made a report card for every flagged star. The three earlier leads are already in those 32 cards; none has cleared full vetting.

![The first vetting step separates 75 peaks into catalogue matches, spacecraft-period matches and signals that still need vetting.](../../plots/pipe02-pipeline-cards.png)

## Technical details

The pipeline checks 75 DEC-14 peaks in the sealed 32-star calibration pool with the NASA cumulative KOI catalogue and the Kepler-year and half-year veto. It includes TLS measurements for unmatched peaks and identifies missing Stage 3 evidence without marking anything as passed. Kepler-1026 b passes the known-control identity check with a confirmed KOI match and the archived ESA Gaia DR4 cone receipt. KOI-7303.01 is rejected at the KOI stage, where its observed period is about three times the catalogue binary period. This control pass is not a fresh planet validation.

The automated test runs the same logic on the frozen search receipts and snapshotted catalogue rows. The published batch used a fresh NASA catalogue query. There are 46 peaks on 14 stars still unvetted. Duration, astrophysical shape, calibrated centroid and reliable false-positive probability checks are not implied by these cards.

[Batch summary and query](cards/summary.json) · [All cards](cards/) · [Known planet](cards/4813563.json) · [Known binary](cards/10274244.json) · [READY-01 lead 1](cards/12734905.json), [lead 2](cards/3117123.json), [lead 3](cards/8331644.json).

Reproduce with `python -m src.vetting_pipeline docs/reports/P1-CAL docs/reports/PIPE-02/fixed-ephemeris.json <new-output-directory>`, writing outside any Ishoo worktree.
