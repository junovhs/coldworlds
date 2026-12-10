# Years apart doesn’t mean years of coverage

We checked 309 of the 500 star records. One practice planet is in a record with only four observing quarters, half the minimum. We’ll show how that gap affects the final score. A telescope can observe a star at the beginning and end of its mission but miss much of the time in between. For planets that take months to orbit, those gaps matter.

![Histogram of distinct observing quarters, with one star at four quarters below the minimum.](../../plots/p1-cal-0900-quarters.png)

## What we verified

309 unsealed Kepler receipts (277 new and 32 reused) matched the frozen target list and successful run log. 308 met the coverage minimum. KIC 8878085 has usable data in quarters Q2, Q6, Q10 and Q14 and is in the planted-signal cohort. We will show both the full and coverage-qualified denominators; no frozen inputs have changed. No recovery or false-alarm result is claimed here.

**Methods:** Counted distinct quarters with nonzero usable cadence counts, matching the DR25 timestamps in [MAST’s Kepler quarter table](https://archive.stsci.edu/kepler/cbv.html). For the extra Q4 product ending in `2010009091648`, verified `QUARTER=4` and `DATA_REL=25` in the [NASA/Ames FITS primary header](https://stpubdata.s3.amazonaws.com/kepler/public/lightcurves/0115/011550481/kplr011550481-2010009091648_llc.fits) via a 2,880-byte HTTP range, without saving raw FITS. Duplicate quarter files, where present, count once. [Target-by-target receipt hashes](0900-quarter-audit.json) · [Audit code](../../../scripts/audit_p1_cal.py) · [Plot code](plot_quarter_audit.py).
