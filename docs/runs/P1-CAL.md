# P1-CAL: 500 Kepler calibration stars with the DEC-14 search
Tier: B    Status: done
expected_hours: 2.7
Approved by: captain (Claude), 2026-12-10 07:10 UTC. Tier B, within the owner-approved Phase 1 rewrite (AGENTS.md §3 step 2); not a new initiative.

## Purpose and value (1)
Feeds the Phase 2 gate item "calibrated completeness and false-alarm curves" and gives P1-VET (PIPE-02) its first full input. Measured on the 32-star re-pilot, the DEC-14 vetting pool is 4% of plain stars, so expect about 20 stars to go to vetting. Changes the plan if the pool is above 15% (noise rule leaks at scale) or below 1% (rule too strict; check completeness).

## Inputs (2)
- Targets: `shards/P1-CAL.json`, SHA-256 `84c723fa59db0f22c616a360be5a11935f46c4db56bc5b88480fc8994ce206a3`. 96 pilot + 32 re-pilot + 372 next P1-KEP-01 targets, disjoint from the 320 flipped-confirmation stars. 34 get a planted signal (deterministic `src/injection.py` plan).
- Code: main at `5a91ec6` (DEC-14: TLS_SDE_MIN 12 plus `src/transit_consistency.py`). The search code is unchanged since bench attempt 4 (`829777c`).
- Versions: wotan 2.1.1, transitleastsquares 2.3.0, lightkurve 2.6.0 (`.ishoo/venv-pipe01`).

## Outputs and consumers (3)
`docs/reports/P1-CAL/receipts/` (one per star, with TLS vetting fields including `snr_per_transit`), `injections/`, `sealed.json`. Consumers: the completeness curve (injection truth versus receipts), the false-alarm and vetting-pool rate (DEC-14 on plain stars), and PIPE-02 vetting (needs the vetting fields; present in the re-pilot receipts).

## Thresholds and calibration (4)
DEC-14. Flipped noise: 0/66 (tuning set), then 2/320 on fresh stars with the rule frozen (about 0.6% per star, 95% upper bound 2.0%). [consistency.md](../reports/READY-01/consistency.md).

## Benchmark (5)
Attempt 4 with this search code: 18/20 ([attempts](../reports/P1-CTRL-01/attempts.md)).

## Pilot result (6)
[`docs/reports/READY-01/repilot32/pilot-check.json`](../reports/READY-01/repilot32/pilot-check.json) (copied into the run directory): go true. 335 s per star at 16 workers, 0/32 failures, big injections 3/3, DEC-14 pool 4% of 28 plain stars. The 32 re-pilot receipts are reused (same code); the 96 original-pilot stars are re-searched because their receipts came from the SDE-7 code.

## Resources (7)
16 workers, about 1.1 cores each (the 1-minute load average peaked at 41 because about 118 mostly idle threads per process count as runnable; CPU was about 88% busy). Receipts about 30 KB per star, about 15 MB total. Disk free 186 GB. Light curves are streamed from S3 (no measurable stall in the re-pilot). Download rate isn't separately measured; the tripwire covers a slowdown.

## Failure handling (8)
Resume: `shard_run run` skips stars that already have a receipt. One in-place retry per star. Failures go to `failed.json`. The output lives in the main checkout (`docs/reports/P1-CAL/`, git-excluded until published), never in an Ishoo worktree (OPS-09).

## Tripwires (9)
Built into `shard_run`: more than 5% failures after 50 stars, or elapsed time above 1.5 × 2.7 h = 4.05 h.

## Success criteria / stop rule (10)
Success: ≥ 98% of stars complete; the DEC-14 pool of plain stars is between 1% and 15%; big-injection recovery is ≥ 80%. Then publish the curves and hand the pool to PIPE-02. Stop and escalate to the captain if the pool is > 15% or the injection recovery is < 70%.

## Science review question
Not required (tier B, approved step of the owner-approved Phase 1 plan).

## Incident log
(none)

## Verified result (2026-12-10)
- Sealed after 3 h 6 min 31 s of wall time; 500/500 records, 0 failed. 30/34 injected signals recovered (26 periodic, 3 paired, 1 single). Twenty-four of 25 large observable injections recovered; all 24 meeting the coverage minimum were recovered. DEC-14 flagged 32/466 unmodified records for vetting (6.9%). All numerical run-plan checks held. [Report, charts and receipts](../reports/P1-CAL/index.md).
- The 320-star first-pass check does not measure full-search false alarms. Phase 1 calibration is not signed off; the [proposed full-search control](P1-CAL-NULL.md) awaits science review.
