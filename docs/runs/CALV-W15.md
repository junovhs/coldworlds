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

B1 verdict: PASS (RT - v1 = +48, bar >= +20; 300-730 d +0, bar >= -2; scored 580/580 tune-side injections, excluded none, accounting problems 0; report docs/reports/CALV-W15/b1.md; scored by scripts/calvw15_chain.sh at 2026-12-13T06:53:22Z under CW-CR-001 Q1)

- 2026-12-13 06:52 UTC (Execution Lead): **launcher died after the last job; seal finished by hand.** `scripts/run_calvw15.sh` was edited in the main checkout at 00:46 UTC (CAL-37) while stage tune's launcher, started 23:13 UTC, was running. Bash reads a script as it goes, so when the job pool finished, it resumed at its old byte offset in the changed file and stopped with `line 43: unexpected EOF` (the only lines in `tune.log`). It skipped the last two steps: copying the queue and `src.calv_completion`. Evidence that every job had finished: 1,244/1,244 receipts parse with ok/skipped status (580 inject, 59 plain, 320+4 reflect, 277+4 scramble); no log holds a Traceback, segfault, fatal error or timeout; the last receipt was written at 06:52:12, one second before the failure. Recovery, at 06:53 UTC: ran exactly those two steps (`cp jobs-tune.txt tune/queue.txt`; `python -m src.calv_completion tune tune/queue.txt 0`). Exit code 0 stands in for xargs's lost status, because no job failed or timed out. DONE: 1,244 valid, 0 bad, 0 failed logs. No receipt was re-run or touched. The chain then scored B1 at 06:53:22 (PASS above) and launched stage hold (pid 3024477), which started from the now-unchanged launcher. Lesson in the runbook: never edit a launcher script while a run started from it is live.

B2 verdict: PASS (2026-12-13 14:33 UTC, CAL-38, `python -m src.gate_b2`; [b2.md](../reports/CALV-W15/b2.md)). Re-tuned on the tune half only: main-list noise stars 0 (bar <= 2), low-list noise stars 9 (bar <= 12), main-list planted planets 207 vs v1-at-3.0 d 159 (bar >= 174). Frozen rule `docs/reports/CALV-W15/vetting-rt-rule-1.json` (dur 0.35, edge 0.67, late 18; sha256 717affb9...), committed before any hold receipt is read. Next: Gate C.

- 2026-12-13 17:46 UTC (Execution Lead): **stage hold HALT on one transient network error; relaunched per §8.** All 1,813 jobs ran; 1,812 had valid receipts. Job scramble/8822401 failed at about 16:43 UTC fetching its Kepler light curve (`ReadTimeout` and SSL handshake timeout from stpubdata.s3.amazonaws.com), a network error, not a science failure. HALT.json moved to `hold/incident-20261213T1746Z.json`, the failed log copied to `hold/incident-20261213T1746Z-scramble-8822401.log`, and `STAGE=hold scripts/run_calvw15.sh` relaunched; it re-runs only the job without a receipt. No hold receipt was opened or scored (Gate C still waits for Captain Q9).
- 2026-12-13 17:48 UTC (Execution Lead): **stage hold sealed.** The relaunch re-ran scramble/8822401 alone and `src.calv_completion` wrote DONE: 1,813/1,813 valid (inject 620 ok, plain 61 ok, reflect 617 ok + 3 skipped, scramble 509 ok + 3 skipped), worker exit 0, queue sha256 48a817be...; every receipt's SHA-256 re-checked against the seal (0 mismatches). Seal committed as `docs/reports/CALV-W15/hold-seal.json`. Receipts unopened: Gate C's single held-out look (CAL-39) waits for the Captain's Q9 bar.
- 2026-12-13 18:15 UTC (Execution Lead): **CW-CR-003 (Q9) filed** in `docs/orders/CW-CR-003.md` before opening any hold receipt. Frozen Gate C held-out pass bar under RT-1 (`docs/reports/CALV-W15/vetting-rt-rule-1.json`, sha256 `717affb997a39cbef7b84c10b9f54716610b9e0a3fda32ee583998a03cefd64e`): (1) main-list noise stars <= 2; (2) low-list noise stars <= 12; (3) main-list planted-planet recovery >= v1 + 15; (4) 300–730 d main-list planted recovery >= v1 - 2; (5) confirmed-planet vetting loss <= 5.0% exact (`vetoed_by_RT1 / recovered_at_search_under_RT <= 0.05`). All 5 must hold simultaneously; strict paired accounting (INVALID != PASS); Path F on any miss.

Gate C verdict: FAIL (2026-12-13 18:20 UTC, CAL-39, `python -m src.gate_c score`; [gate-c.md](../reports/CALV-W15/gate-c.md), one-shot receipt `docs/reports/CALV-W15/gate-c-holdout.json`, [DEC-35](../decisions/DEC-35.md)). Sealed hold verified 1,813/1,813 (0 mismatches), strict paired reconciliation 0 problems (620 inject, 617 reflect, 509 scramble, 185 plain). Results under frozen RT-1: main-list noise stars 2 (bar <= 2, PASS), **low-list noise stars 14 (bar <= 12, FAIL)**, main-list planted 196 vs v1 175 = +21 (bar >= 190, PASS), 300–730 d main-list planted 11 vs v1 11 = +0 (bar >= 9, PASS), confirmed-planet vetting loss 1/136 = 0.74% (bar <= 5.0%, PASS). Zero retuning; **Path F executed immediately**: reverted to v1 (3.0 d default), missed-R1 disclosure retained, frozen 3.0 d configuration submitted to the Project Captain (Q10) for L3 readiness determination.
