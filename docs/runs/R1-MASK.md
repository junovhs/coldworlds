# R1-MASK: known-planet recovery with the known-planet mask (DEC-17 R1; CAL-26, PIPE-04/05)
Tier: B    Status: done (sealed 246/246 2026-12-12 13:56 UTC; scored as CAL-30: R1 237/290 masked vs 236/290 unmasked, docs/reports/R1-MASK/index.md)
expected_hours: 1.5
Approved by: captain (Claude). Tier B; no new target pool or method beyond PIPE-04's mask, which bench attempt 5 tests first.

## Purpose and value (1)
CAL-V measured R1 at 236/290 (81.4%) with no known-planet mask, and 5 misses were put down to unmasked inner planets whose harmonics used up the search passes (r1-misses.md). The grind will run with every catalogued KOI masked, so R1 has to be measured the way the grind will search. This run answers "with the mask on, does R1 reach 85%?" If it stays below 247/290 with misses not explained by something fixable, that is one of DEC-25's "not ready" conditions.

**After bench attempt 5 (17/20, 2026-12-12):** the mask lost Kepler-87 c to the 2x alias because masking its 5.8 d and 9.0 d siblings clipped its 17 h transits. So this run is now a **measurement of the mask's net effect**, not an adoption step: per planet against CAL-V's unmasked receipts, how many are gained (harmonics no longer eat passes), how many lost (transits clipped by sibling masks), with each loss's clipped in-transit fraction. The mask is not used in v1 until a design wins on these 290 planets and on a new numbered bench attempt.

## Inputs (2)
- Jobs: `docs/reports/R1-MASK/jobs.txt`, CAL-V's 246 known-planet hosts (`docs/reports/CAL-V/known-targets.txt`), each with its confirmed 30-730 d KOIs from `koi-30-730.csv` kept in the curve (290 planets, the R1 denominator). All other catalogued KOIs on the host (any disposition, any period) are masked at 2x catalogue duration (`src/known_mask.py`, catalogue `controls/novelty/catalog.json`, rows digest recorded in each receipt).
- Code: `src/calib_campaign.py plain --known-mask … --keep-koi …` at the SHA in `run/git-sha.txt`. Search rule DEC-14, unchanged.
- Departure, stated: sibling planets inside 30-730 d that are themselves scored stay in the curve together (per host, not one job per planet), so this is slightly harder than a strict one-planet leave-one-out.

## Outputs and consumers (3)
`docs/reports/R1-MASK/run/plain/<KIC>.json`, sealed by `src.calv_completion` (`DONE` or `HALT.json`). Scored with `src.calv_score` (R1 the same way CAL-V counts it) and `src.r1_misses` (cause per miss). Consumer: R1 in the readiness checklist, CAL-26.

## Thresholds (4)
R1: >= 85% of confirmed 30-730 d planets recovered at search stage (DEC-17), every miss explained. Recovered = a DEC-14-passing peak within 1% of the KOI period.

## Benchmark (5)
Bench attempt 5 (PIPE-05) with the same mask must be logged before launch; the launcher refuses otherwise.

## Pilot result (6)
Same job type as CAL-V's `plain` kind on these exact 246 hosts: median 381 s at 16 workers, 0 failures (CAL-V; R6 reran 46 of them identically). The mask removes cadences, so jobs can only get cheaper or stay the same. 246 x 381 s / 16 ≈ 1.6 h. A 4-job smoke stage runs first and halts the run if any fails.

## Resources (7)
16 workers, 1 thread each (nothing else running). Light curves streamed, never stored.

## Failure handling (8)
The launcher skips jobs with a receipt, so a relaunch resumes. A single crashed job: DEC-16. Transient network errors: move HALT.json to an incident file and relaunch.

## Tripwires (9)
Each job is capped at 1 h. Halt by hand if wall time exceeds 1.5 x 1.6 h ≈ 2.4 h, or if more than 2% of jobs fail.

## Success criteria / stop rule (10)
Success: 246 sealed receipts, >= 98% ok, then R1 scored once. R1 is claimed met only if >= 247/290 and every miss has a cause from `src.r1_misses`. If R1 falls (the mask hides real planets), stop and diagnose before the mask is used anywhere else.

## Incident log
