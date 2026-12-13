# CALV-W15: CAL-V searched again at a 1.5 d window, for DEC-27 Gate B (routed detrending)
Tier: C (stage tune measured 7.0 h at 16 workers; whole run 17.3 h)    Status: stage tune running (captain, launched 2026-12-12 23:12 UTC; smoke passed 23:22 UTC)
expected_hours: 7.5 (stage tune); 10.8 (stage hold)
Approved by: captain (Claude), tier C sign-off under CLAUDE.md (2026-12-12); **reaffirmed by the Project Captain, CW-CR-001 §Q1 (2026-12-13), below.** Gate A of [DEC-27](../decisions/DEC-27.md) chose the routed design RT (`docs/reports/CAL-V/gate-a.md`).

## Purpose and value (1)
RT keeps 1.5 d peaks below 300 d and 3.0 d peaks above. Gate A was computed from existing receipts; Gate B needs every CAL-V job also searched at 1.5 d, so that planted-planet recovery (B1) and re-tuned vetting (B2) can be measured on the tune half, and later the one held-out look (Gate C). Is it worth 17 h? Yes if RT is adopted: without it there is no calibrated v2 and R1 stays failed under DEC-25. The stage split makes the waste case cheap: B1 is judged on the tune half alone, so if it fails the 10.8 h hold stage never runs.

## Inputs (2)
- Jobs: CAL-V's queue (3,766) minus receipts reused from runs on the same search code (git diff 7a1400d..HEAD touches no search-path file): R1-W15's 246 plain jobs and R3-W15's 463 tune-half null jobs. Remaining 3,057, split by `src.vetting_tune.side`: `docs/reports/CALV-W15/jobs-tune.txt` (1,244: 580 inject, 324 reflect, 281 scramble, 59 plain; sha256 793e4205…) and `jobs-hold.txt` (1,813: 620 inject, 620 reflect, 512 scramble, 61 plain; sha256 7f013f8b…), each ordered longest-first by CAL-V's measured wall time.
- Code: `src.calib_campaign` at the SHA in `<stage>/git-sha.txt` with `COLDWORLDS_WOTAN_WINDOW=1.5`. **Inject jobs replant CAL-V's recorded planet** (`--injection-from docs/reports/CAL-V/run/inject/<KIC>.json`, CAL-34): CAL-V solved each depth from the scatter after a 3.0 d flatten, so a fresh plan at 1.5 d would plant a different, shallower planet and break the pairing B1 needs. All 1,200 CAL-V inject receipts carry a frozen truth.

## Outputs and consumers (3)
`docs/reports/CALV-W15/tune/<kind>/<KIC>.json` and `.../hold/...`, each stage sealed by `src.calv_completion` (DONE). The 1.5 d view of CAL-V = R1-W15 + R3-W15 + these two stages. Consumers: Gate B1 (tune-half planted gain under RT over v1), B2 (vetting re-tune under RT), Gate C (held-out look), and R6 on the new code path.

## Thresholds (4)
Gate B1, fixed in DEC-27 before launch: on the tune half, RT's net search-stage recovery of planted planets over v1 (3.0 d) >= +20, with 300-730 d no worse than -2 (RT is unchanged there by construction). A planted planet counts as recovered when a DEC-14-passing accepted peak is within 1% of its period (the CAL-V count).
**The hold stage starts only after a line beginning `B1 verdict: PASS` is written in this file** (the launcher refuses anything else, CW-CR-001 Q1). `scripts/calvw15_chain.sh` waits for stage tune's DONE, checks the seal (1,244/1,244 valid), scores B1 with strict paired-injection accounting (`--jobs`: all 580 tune-side injection jobs reconciled; a missing receipt, a different planet or a one-sided skip makes the verdict INVALID; skips on both windows are listed), appends the verdict line, and launches stage hold only on PASS. FAIL: stop, revert to 3.0 d per DEC-27 and report (DEC-27 fallback, CW-CR-001 Q2). INVALID: no launch; the Execution Lead investigates.

> **Captain approval, 2026-12-13, CW-CR-001 §Q1:** CALV-W15 stage hold authorized under CW-EO-001 §10.1, conditional on sealed tune completion, valid paired-injection accounting and recorded affirmative DEC-27 B1 PASS. Existing resource limits and tripwires apply. Held-out scientific evaluation remains protected until Gate C.

Held-out receipts are computed by stage hold but **not inspected or scored** before Gate C's single look; B2 uses the tune half only.

## Benchmark (5)
Bench attempt 6 at 1.5 d scored 18/20, the same as v1 (logged). RT's 3.0 d leg is v1.

## Pilot result (6)
No new pilot: R1-W15 (246 jobs) and R3-W15 (463 jobs) are full-size runs of this exact configuration on CAL-V stars: 709 receipts, 0 failures. Measured 1.5 d / 3.0 d wall ratios on those paired jobs (sum): plain 1.10, reflect 1.09, scramble 0.99; inject assumed 1.10. ETA = sum of CAL-V's measured per-job wall times for these exact jobs x ratio / 16 workers (the runbook lesson): tune 7.0 h, hold 10.3 h, plus smoke (the 4 longest jobs, about 15 min) and tail (longest job 14 min tune, 28 min hold). A 4-job smoke stage runs first; the frozen-injection path is new and is checked on the first inject receipt (planted period, epoch and radius ratio equal to CAL-V's).

## Resources (7)
16 workers, 1 thread each, nothing else running. Light curves streamed, never stored. Detached with `setsid nohup`.

## Failure handling (8)
Relaunch resumes (jobs with receipts are skipped; smoke is skipped once passed). A single crashed job: DEC-16. Transient network errors (SSLError, ConnectionError, ReadTimeout, HTTP 5xx): move HALT.json to `incident-<time>.json`, relaunch. Any other error: diagnose and log here first.

## Tripwires (9)
Each job capped at 1 h. Halt by hand past 9.5 h wall for stage tune (13.5 h for hold) or more than 2% failed jobs.

## Success criteria / stop rule (10)
Each stage: all jobs sealed, >= 98% ok/skipped. Stage tune then scored once for B1; the verdict line goes here before stage hold.

## Progress
- 2026-12-12 23:22 UTC: smoke passed (4/4, the four longest jobs, no tracebacks). Frozen-injection check on inject/8938210: period, epoch, radius ratio, a/R* and inclination identical to CAL-V's receipt, `frozen_from_receipt` true, wall 595 s.

## Incident log
