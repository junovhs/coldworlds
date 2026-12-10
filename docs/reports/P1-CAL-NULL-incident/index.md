# The noise check is missing one result

The run reported that it was done, but the receipt audit found 255 results where we expected 256. One worker crashed. We’re holding back the final false-alarm rate rather than treating the missing result as a clean one.

![A grid of 256 expected outputs shows 255 verified receipts and one missing after a worker crash.](../../plots/p1-cal-null-receipt-audit.png)

## Technical details

KIC 5552002 was in the frozen full-search list, and its worker log reports `Segmentation fault (core dumped)`. There is no full-search receipt for that target. The existing launcher ignored the nonzero worker exit and unconditionally wrote `DONE`; that explains the false completion, not the native crash. No data or marker in the original run directory was changed. Future launches now verify worker status, target coverage and parseable receipts before writing `DONE`. The captain must approve any recovery; no restart or new search is authorized by this report.

[Receipt audit and log evidence](verification.json) · [Plot code](plot.py) · [Incident in the run plan](../../runs/P1-CAL-NULL.md).
