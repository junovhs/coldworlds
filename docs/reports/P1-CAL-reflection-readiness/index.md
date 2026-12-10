# One repeat check found a different rhythm

We compared the first search for each star with the first step of its repeat search. In 254 records, the strongest signal matched exactly. For one star, it shifted from about 728 days to 689 days. That moves it across a boundary we use to report results. It is not a planet finding or a false-alarm measurement.

![The same reflected star's strongest interval moved from 728.0 to 689.3 days, across the 700-day reporting boundary.](../../plots/p1-cal-reflected-scorer-coverage.png)

## Verified inputs and stop conditions

- The first-pass archive has **320 distinct receipts**. **256** reached the preset threshold and match the full-search target list exactly; **64** stopped below it. No settings were changed.
- We compared the available full-search receipts without scoring them. KIC **5266849** has 17 data segments and 64,794 cadences in both receipts, but its highest first-pass period changes from 728.0452 to 689.3236 days and SDE from 23.7450 to 25.1983. The matching counts do not establish identical underlying bytes or explain the change. Both first-pass SDE values are above 12, so this does not change its routing. The cause is not established.
- KIC **5552002** still has no full-search receipt. Its worker log shows a segmentation fault. Collection and scoring are separately blocked on recovery and reconciliation; neither original directory was modified.

The [audit](preflight.json) records both target-list digests and all receipt hashes. The [scorer](../../../src/reflected_noise_score.py) refuses incomplete, failed, unsealed or unreconciled inputs. Tests on small invented cohorts cover later passes, the recorded transit signal strengths, exact intervals and counting a star only once. A future complete score is for search-stage flags, not the false-alarm rate after vetting required by DEC-15.
