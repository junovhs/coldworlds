# CAL-V: calibration campaign for "ready to grind" (R1, R2, R3, R5, R7)

Status: **cleared, tier C, captain sign-off 2026-12-11** (Claude). Plan derived from the three Claude Science answers of 2026-12-11 ([questions](SCIENCE-QUESTIONS-2026-12-11.md), [answers](SCIENCE-ANSWERS-2026-12-11.md), gate in [DEC-17](../decisions/DEC-17.md)).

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
