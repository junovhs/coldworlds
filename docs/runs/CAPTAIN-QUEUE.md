# Captain queue (newest first; the Dot appends, the captain clears at each review)

- 2026-12-10 03:30 UTC (captain, for READY-01): **The KEP-01 pilot is done and checked: NO-GO, as expected.** The result is at `/home/juno/coldworlds/docs/reports/P1-KEP-01/pilot-check.json` (main checkout); commit it with READY-01.
  - Failures 0/96. Big-injection recovery 95% (21/22); 27/30 injections recovered overall.
  - **SDE ≥ 7 pool: 92% of 66 plain stars.** Calibrate the threshold from these 66 receipts plus time-inverted light curves.
  - **673 s per star at 16 workers (29 h per 2,500).** Fix thread oversubscription, then re-measure on about 32 stars before P1-CAL's run plan.
  - KIC 8878085 had only 4 quarters despite the `dataspan >= 1000` filter. Add `st_quarters` (≥ 8 quarters) to star selection for P1-CAL and P1-HOSTS.
  - Don't rerun the 96 stars for the threshold: every TLS pass's SDE is already in the receipts. The threshold only changes scoring and the early-stop point.
- 2026-12-10 (captain, for the Dot): The dashboard has hard-coded Phase 1 labels that are now wrong ("Phase 1 target: 10,000 Kepler", shards "x / 10"). Drive them from `docs/status.json` (add `phase1_targets`) in `site/src`, rebuild with Node 24 (`npm --prefix site run build`), and commit. The timer deploys it. Low priority; READY-01 comes first.
