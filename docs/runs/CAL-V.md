# CAL-V: calibration campaign for "ready to grind" (R1, R2, R3, R5, R7)

Status: **staged. Stage 1 (pilot) running, tier B; continuation only by the criteria below.** Restaged 2026-12-11 05:45 UTC after the owner's fail-fast challenge: the original single 22 h launch used a borrowed estimate and had no real pilot, contrary to docs/runs/README.md. Plan derived from the three Claude Science answers of 2026-12-11 ([questions](SCIENCE-QUESTIONS-2026-12-11.md), [answers](SCIENCE-ANSWERS-2026-12-11.md), gate in [DEC-17](../decisions/DEC-17.md)).

## Why
The old gate asked for 3 new candidates; Science showed that at a 7.8% search-stage false-alarm rate, 3 "candidates" appear whether or not any are real. Readiness is now measured: completeness near threshold, after-vetting false alarms on a large held-out null, recovery of known planets, rejection of known false positives, and measured cost. The search is frozen (DEC-14); everything here produces search receipts once, and vetting is tuned and tested on them afterwards (tuning and held-out halves split by star).

## What runs (3,766 jobs, one queue, 16 workers, each job capped at 1 h)
| Job | Stars | Measures |
|---|---|---|
| `reflect` | 1,200 fresh FGK dwarfs from `P1-KEP-02` (no KOI, no EB, never used before) | null false alarms (R3) |
| `scramble` | first 1,000 of the same panel | second null (R3) |
| `inject` | same 1,200, one planet each: P log-uniform 30–730 d, impact 0–0.9, depth set from the star's own scatter to a target SNR log-uniform 5–30 | completeness vs SNR near threshold (R2) |
| `plain` | 246 confirmed-planet hosts (all 146 hosts with a planet ≥ 100 d, plus 100 random hosts of 30–100 d planets; bench hosts excluded) | known-planet recovery (R1) |
| `plain` | 120 random Kepler false-positive KOI hosts, 30–730 d | false-positive rejection (R5) |

Together with the 320 reflected, 32 scrambled and 500 scrambled records already sealed: about 3,050 null light curves on 2,052 stars.

Inputs: `docs/reports/CAL-V/` (`panel-targets.txt`, `known-targets.txt`, `fp-targets.txt`, `koi-30-730.csv` with its SHA-256 in the ledger, `queue.txt` shuffled with seed `coldworlds-calv-queue-v1`). Output: `docs/reports/CAL-V/run/<kind>/<KIC>.json`, sealed by `src.calv_completion` (`DONE` or `HALT.json`).

## Readiness
- Pilots: the reflected (pilot32, full256) and scrambled (scramble32, scramble500) runs used the same search code; injection and plain searches are the P1-CAL code path. New code (`src/calib_campaign.py`) is tested offline (`tests/test_calib_campaign.py`), and the launcher runs an 8-job smoke stage (2 per kind) before the queue and halts if any fails.
- Measured cost from earlier runs: reflected ≈ 450 s, scrambled ≈ 200 s, real/injected ≈ 350 s per job. **ETA ≈ 22 h.** Tripwire: 30 h, or more than 2% of jobs failing.
- Starts automatically when the scramble500 run finishes (16-worker cap). Detached (`setsid nohup scripts/run_calv.sh`).

## Success / stop
Success: sealed receipts for all 3,766 jobs (ok or a recorded skip). Stop: the smoke stage fails, the tripwire is hit, or the same error hits 2 jobs in a row of one kind; diagnose before any restart (DEC-16 applies to single crashes).

## Staging (owner's fail-fast rule, 2026-12-11)
The queue is shuffled with a fixed seed, so its first jobs are a random sample of the whole campaign. `scripts/calv_checkpoint.sh` pauses the run at **940 receipts (25%, about 5.5 h; tier B)** and writes `run/PAUSED.json`. Nothing resumes until the slice is judged against these criteria, written **before** any result was seen:

**Continue (resume `scripts/run_calv.sh`; remainder about 16 h, tier C, captain sign-off) only if all hold:**
1. **Runs clean:** non-skip failures ≤ 2% of jobs, excluding transient network errors (those are re-run); measured throughput projects the remaining 75% at ≤ 24 h. Above 24 h it is tier D and goes to the owner.
2. **The pipeline finds faint planets:** recovered injections with target SNR ≥ 10 and ≥ 3 transits with data ≥ 70%. Lower means a pipeline problem: stop and diagnose.
3. **Vetting has something to work with** (Science Q1's rule, applied to the slice's DEC-14-passing peaks): edge proximity (any event within 1.5 d of a gap or edge) **or** same-channel coincidence flags ≥ 50% of null false alarms while flagging ≤ 10% of recovered injections. Report counts with Wilson intervals; with fewer than 15 null false alarms in the slice, extend the pilot to 50% (one more pause) rather than guess.

**Amendment to criterion 2 (captain, 2026-12-11 08:40 UTC, before the pause; [DEC-18](../decisions/DEC-18.md)).** At 482 receipts criterion 2 as written stood at 52/83 (63%). The CAL-17 diagnosis showed why: target SNR uses white noise, and the lost injections sit on red-noise stars (beta 1.4–4.2, duration-scale SNR 2–12) while the recovered ones don't (beta ≈ 1.1, MES 8.6–17). The verdict reports criterion 2 **both** as written and as **criterion 2-MES: ≥ 70% recovered at MES ≥ 10 with ≥ 3 transits** (`src.calv_mes`, then `src.calv_diag --mes`). Resuming needs 2-MES; this deviation is disclosed in the verdict.

**Stop if criterion 3 fails clearly** (both checks flag < 30% of null false alarms, or both flag > 25% of injections). Cheap vetting can't clean 300–700 d, so apply Science's band rule: plan the grind without 300–700 d in the main list, with candidates there on a separate low-reliability list. Write that narrower plan and its smaller calibration, then judge again. Don't spend the remaining 16 h on a question the slice already answered.

### Pause verdict (captain, 2026-12-11 12:19 UTC): STOP, criterion 3, branch STOP-BAND-RULE
Paused 10:53 UTC at 940 receipts. MES finished for all 295 injections first, then `src.calv_pause … --neighbours --mes` ([verdict](../reports/CAL-V/pause-verdict.json), every peak's neighbour detail inside).

| Criterion | Result | Pass |
|---|---|---|
| 1. Runs clean | 937 ok, 3 skipped, 0 failed, 0 network; 180 receipts/h, remaining 2,826 jobs ≈ 15.7 h | yes |
| 2-MES (DEC-18, decides) | 84/93 recovered at MES ≥ 10, ≥ 3 transits = 90% (Wilson 83–95%) | yes |
| 2 as written (disclosed) | 95/168 at target SNR ≥ 10 = 57% (49–64%) | no |
| 3. Vetting has something to work with | edge: 42/53 null FAs (79%) vs 75/100 injections (75%); same-channel: 34/53 (64%) vs 68/100 (68%) | **no: both flag > 25% of injections** |

Completeness by MES: 0/81 below 5, 1/44 at 5–7, 15/45 at 7–10, 49/57 at 10–15, 35/36 at 15 and above.

**So the remaining 75% does not resume** as pre-registered. What the receipts say about why:
- **The band rule alone doesn't rescue it.** Outside 300–700 d the checks fail too (edge 94% of nulls vs 83% of injections; same-channel 88% vs 77%, 16 null peaks against 78 injections). Search-stage null false alarms per star: 35/539 = 6.5% (4.7–8.9%) in 300–700 d and 11/539 = 2.0% (1.1–3.6%) outside it. A narrower grind still needs checks that discriminate.
- **Same-channel is miscalibrated, not empty.** Per event it flags 38% of null events against 20% of injection events, so it carries signal. But its z-score divides by white noise: 11–17% of neighbour windows reach |z| ≥ 3 where Gaussian noise gives 0.3%, and "any event flags the peak" punishes planets with many transits (14 events per injection vs 8 per null).
- **Edge proximity at 1.5 d is uninformative on Kepler**, whose monthly downlinks put most long-period events within 1.5 d of some gap.

**Amendment 2: calibrated same-channel re-test (captain, committed 12:21 UTC in b952cd7, before running it).** The check is rebuilt with no fitted parameter: each neighbour's event-window mean is ranked against that same neighbour's windows of the same width across the whole quarter (stride a quarter of the duration), giving an empirical p = (1 + #{|z_win| ≥ |z_event|}) / (1 + N); a neighbour counts as checked only with N ≥ 99 windows and is a hit at p ≤ 0.01. The event and peak rules are unchanged (event flagged at ≥ 2 hits and ≥ 25% of checked; peak flagged if any event is). Under no-coincidence the chance flag rate is about 0.3% per event, about 4% for a 14-event planet. It runs on the same 53 null false alarms and 100 recovered injections with the same neighbours (same seed). **Resume** only if it flags ≥ 50% of null false alarms and ≤ 10% of recovered injections (criterion 3's own thresholds). Otherwise CAL-V stays paused, and vetting is redesigned before any more search compute. Either way the result is recorded here.

**Amendment 2 result (12:41 UTC; [rejudge](../reports/CAL-V/rejudge-amendment2.json), code at b952cd7, committed before the run): not met, CAL-V stays paused.** The calibrated check flags 21/53 null false alarms (40%, Wilson 28–53%) and 17/100 recovered injections (17%, 11–26%); the bar was ≥ 50% and ≤ 10%. The calibration itself behaved: injection neighbours hit at 1.3% (expected 1%), null neighbours at 2.7%; per event it flags 5.3% of null events and 1.5% of injection events. So same-channel coincidence is a real but partial discriminator, consistent with Science's "half detector systematics, half edge coincidences". No single cheap check carries criterion 3. Per [DEC-19](../decisions/DEC-19.md), the next step is vetting v1 tuned as a combination on the slice's tuning half and judged once on its held-out half (VET-13); the remaining 75% of CAL-V resumes only if that held-out result meets criterion 3's thresholds.

**VET-13 held-out result (14:28 UTC; [frozen rule](../reports/CAL-V/vetting-v1-rule-1.json), [held-out receipt](../reports/CAL-V/vetting-v1-holdout-1.json), [DEC-20](../decisions/DEC-20.md); rule committed and pushed in 45b93d2 before the held-out side was read): met, CAL-V resumes.** Tuned on the tune side only (22 null false alarms, 47 recovered injections, 24 confirmed planets), the frozen rule vetoes a passing peak if its fitted duration is < 0.4 of a Sun-like central transit at that period, or >= 67% of its events lie within 1.5 d of a data edge, or it was found on pass >= 2 at 300-700 d with SDE < 13. On the held-out side, judged once: **19/31 null false alarms killed (61%, Wilson 44-76%) and 1/53 recovered injections (1.9%, 0-10%)**; at 300-700 d, 13/17 nulls (76%, 53-90%) and 0/13 injections (0-23%). The duration ratio carries most of it: null false alarms sit at TLS's short-duration floor (0.22-0.38) while real transits mostly don't. Costs and limits, disclosed: 2/45 held-out confirmed planets are vetoed (4.4%, 1-15%), the rule rejects only 1/11 known false positives (R5's eclipsing-binary rejection must come from the later vetting stages), and after this cheap stage 6/265 held-out null curves still leave a main-list peak (2.3% per star; 3/265 at 300-700 d), far above R3's 1e-3, so the later stages (odd/even, secondary, centroid, TRICERATOPS) still have to carry R3. **Captain sign-off (tier C): the remaining 2,826 jobs resumed at 14:30 UTC** with `scripts/run_calv.sh` (16 workers, search code unchanged since the run's SHA 09464b9; pause markers kept in `docs/reports/CAL-V/incidents/2026-12-11T1430Z-pause-resume/`), ETA about 06:30 UTC 12-12 (measured 940 receipts in about 5.5 h).

## Incident log
- **2026-12-11 06:06 UTC, host crash (not a science failure).** Homebox crashed and rebooted, killing the run and its pause watchdog at 84 receipts (all parse, no partial `.tmp` files, no marker written). Search code unchanged since launch (b173608; later commits only add modules), so the captain relaunched `scripts/run_calv.sh` detached at 06:08 UTC; it skips jobs with receipts, so the 16 in-flight jobs simply re-run. The launcher rewrites `git-sha.txt`, `started.txt` and `smoke-passed.txt`; the originals, the receipt count and the in-flight log list are kept in [`incidents/2026-12-11T0606Z-host-crash/`](../reports/CAL-V/incidents/2026-12-11T0606Z-host-crash/). The relaunched watchdog was first handed the wrong session id (a `pgrep -f` that matched the launching shell) and was corrected within a minute; it now targets the launcher's session and still pauses at 940 receipts. The pause moves to about 11:40 UTC. The slice stays a random sample (the queue order is unchanged), and the verdict's throughput counts only receipts written after the relaunch. Lesson for later launches: take the session id from the launcher's own PID (`$!`), never from `pgrep -f`.
