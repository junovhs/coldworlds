# What the original search saved about nine unexplained signals

A planet can make a star dim for a few hours. A pair of stars eclipsing each other can do something similar, but one eclipse may be deeper than the next. After the initial screen, nine patterns remain without the repeating-noise flag. For all nine, the original search saved estimates for the alternating dips and how long each dip lasted. That gives us a place to start without repeating the whole search. It doesn't tell us what caused the dips.

![Nine points show how long the detector estimated each dip lasted, in hours, against the interval between dips, in days. These are search estimates, not independent vetting results.](../../../plots/pipe02-receipt-inventory.png)

| Follow-up question | What is available from the saved search |
| --- | --- |
| Do alternating dips have different depths? | TLS saved both depth estimates and errors for 9 of 9. Those errors have not been calibrated for this test. |
| How long is a dip, and is its shape reasonable for the star? | TLS saved duration and radius ratio for 9 of 9. No independent fit or stellar-density comparison was done here. |
| Is there a secondary eclipse, or did a different star dim? | The inventory does not measure either. |
| How likely is it that the signal is a false positive? | No calibrated probability result or new vetting pass. |

**Technical details.** The audit checks all 75 card peaks against the sealed calibration bundle by star, search pass, period, epoch and SHA-256, then inventories unresolved peaks without the one-percent recurrence flag. It verifies only that both TLS depth pairs have finite values and positive recorded errors, and that duration and radius ratio are positive and finite. No new telescope data or fitting. [Machine-readable receipt](inventory.json) and [plot script](plot.py). Replay: `PYTHONPATH=. python -m src.vetting_receipt_inventory`.
