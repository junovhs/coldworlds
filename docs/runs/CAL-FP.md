# CAL-FP: evaluation-only search of 400 fresh false-positive KOI hosts (R5)
Tier: B    Status: approved (captain, 2026-12-12; launches only after CAL-V's DONE)
expected_hours: 2.4
Approved by: captain (Claude), 2026-12-12 00:55 UTC. Tier B; not a new method or target pool, but the CAL-V `plain` job run on more false-positive hosts ([DEC-22](../decisions/DEC-22.md)).

## Purpose and value (1)
R5 (DEC-17) needs vetting to reject at least 90% of **at least 100** known false positives, judged on stars never used for tuning. CAL-V's 120 false-positive hosts will give about 38 detected false positives (the search recovered the KOI's own signal on 26 of the first 83, 31%), about 19 on the held-out half. Without this batch R5 can't be scored. Expected yield: 400 × 31% ≈ 125 detected false positives. If the detected count comes out below 100 with the held-out half added, the shortfall is reported and a second numbered batch is drawn from the remaining 740 eligible hosts.

## Inputs (2)
- Targets: [`docs/reports/CAL-V/fp-batch.json`](../reports/CAL-V/fp-batch.json) (CAL-25, sha256 `ca5f831f…590f`), queue [`fp-batch-queue.txt`](../reports/CAL-V/fp-batch-queue.txt) (sha256 `308638e8…31ec`), smoke [`fp-batch-smoke.txt`](../reports/CAL-V/fp-batch-smoke.txt) (its first 4 jobs).
- Code: `src/calib_campaign.py plain`, unchanged since 4787807 (CAL-13), the code CAL-V has run since its launch; the launcher records the git SHA in `fp-run/git-sha.txt`. Frozen search rule DEC-14. Library versions are recorded per receipt.

## Outputs and consumers (3)
`docs/reports/CAL-V/fp-run/plain/<KIC>.json`, the same receipt schema as CAL-V `plain` (peaks, per-event context, segment keys for pixel files). Consumers: VET-06's one held-out evaluation (all vetting stages: rule 1, `src.vetting_eb`, `src.vetting_size`, `src.vetting_centroid_offset`), labelled by `src.vetting_tune` against `koi-30-730.csv`. Every row from this batch is held-out (DEC-22).

## Thresholds and calibration (4)
Search: DEC-14 (frozen), calibrated on reflected and scrambled nulls (P1-CAL-NULL, CAL-V). Vetting thresholds are tuned on CAL-V's tune half only.

## Benchmark (5)
The search code is CAL-V's, bench attempt 4 (18/20) unchanged.

## Pilot result (6)
Measured on this exact job type at this load: CAL-V's 83 false-positive-host `plain` jobs (16 workers): median 302 s, mean 347 s, max 922 s, 0 failures, 0 skips. 400 × 347 s / 16 ≈ 2.4 h. A 4-job smoke stage runs first and halts the run if any fails.

## Resources (7)
16 workers, 1 thread each (the shared cap; CAL-V must be sealed first, which the launcher checks). Light curves are streamed, never stored; about 1 MB of receipts per 10 stars.

## Failure handling (8)
The launcher skips jobs with a non-empty receipt, so a relaunch resumes (crash recovery exercised on CAL-V twice). A single crashed job is re-run per DEC-16. Transient network errors: move HALT.json to an incident file and relaunch.

## Tripwires (9)
Each job is capped at 1 h. Halt (by hand at review) if more than 2% of jobs fail, or wall time exceeds 1.5 × 2.4 h = 3.6 h. `src.calv_completion` writes `DONE` only if every job has a parseable ok/skipped receipt, otherwise `HALT.json`.

## Success criteria / stop rule (10)
Success: 400 sealed receipts, at least 98% ok. Then the detected false positives (peaks matching the KOI period within 1%) join VET-06's held-out evaluation once. Stop and reconsider if detections fall below 80 (then R5 needs a second batch before it can be judged).

## Launch
`setsid nohup scripts/run_fpbatch.sh > docs/reports/CAL-V/fp-run.log 2>&1 < /dev/null &` from the main checkout after `docs/reports/CAL-V/run/DONE` exists. It can share the post-CAL-V slot with the R6 rerun only within 16 workers in total.

## Result (2026-12-12 11:40 UTC, captain)
DONE 11:29 UTC: 400/400 receipts ok, 0 failures. Success criterion held. **114 distinct false-positive KOIs detected** (a DEC-14-passing peak within 1% of the KOI period, on 114 hosts, 28.5%), above the stop line of 80 and R5's 100 on its own, before CAL-V's held-out half is added. Without DEC-14 any peak matches 150. Receipt: `docs/reports/CAL-V/fp-batch-detections.json`. These rows go to VET-06's one held-out evaluation; nobody looks at them before that.

## Incident log
- 2026-12-12 08:35:40-08:41:26 UTC (captain): **search-path files were edited in the main checkout while this run imported them.** PIPE-04's known-planet mask (an optional argument, off by default) was written into src/control_bench.py, src/sde_calibration.py and src/calib_campaign.py in the main checkout for about six minutes, then reverted to the committed code and moved to the PIPE-04 worktree. Jobs started in that window imported the edited files with no mask passed; in that case the new code returns the arrays untouched, so their numbers are unaffected, and their receipts carry no `known_mask` key. Jobs started in the window: plain 11909686, 4042026, 5114623, 6047853, 6599305, 9084832, 9216810. The committed search path is unchanged since launch (`git diff c302ec9 HEAD` on the search modules is empty). Lesson: edit search code only in a worktree while a run is live, and land it only after the run ends.
- 2026-12-12 06:00 UTC (captain): launch split, decided before launch. CAL-FP runs with `WORKERS=8` beside the R6 rerun (8 workers), keeping the 16-worker cap. Measured estimate at 8 workers: 400 × 347 s / 8 ≈ 4.8 h (still tier B); the wall-time tripwire scales to 1.5 × 4.8 h = 7.2 h. When R6 finishes, CAL-FP keeps 8 workers (xargs can't grow); no restart.
- 2026-12-12 06:21 UTC (captain): the captain's 06:12 PID kill of the R6 rerun matched `xargs -P 8`, which was also CAL-FP's worker pool; CAL-FP's xargs got SIGTERM (worker_exit 143) and the completion step wrote HALT.json. Not a science or data failure. HALT moved to `docs/reports/CAL-V/fp-incidents/2026-12-12T0612Z-killed-by-captain.json`; relaunched with `WORKERS=8` (it re-runs only jobs without a receipt). Lesson recorded in CAPTAIN-AUTOPILOT: match kills on the run's own folder, never on generic command text.
