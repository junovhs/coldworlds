# STRATEGY-01: Why Phase 1 changed from 10,000 Kepler stars (2026-12-10)

## Question
Would a blind re-search of 10,000 random Kepler DR25 dwarfs (Kp ≤ 15) give the ≥10 *new* vetted long-period candidates that the original Week-1 gate required?

## External literature review (Claude Science, about 25 min, owner-run)
- **Expected new P ≥ 30 d candidates from 10,000 random Kepler dwarfs: about 1 (95% range 0–4). P(≥10) ≈ 10⁻⁴.**
  - Three or more transits: about 0.3. Most detectable planets are already DR25 KOIs, and later independent searches (Kunimoto & Matthews 2020) found only about 7% of what simple independence models predict.
  - One or two transits: about 0.7. Kepler's single transits were mined by Wang 2015, Uehara 2016, Foreman-Mackey 2016, Herman 2019 and Kawahara & Masuda 2019.
- **Better pools, ranked by new candidates per core-hour:** TESS stars observed in widely separated years ("two-visit"/duotransits, north) about 17× better; Kepler planet hosts not yet searched for single transits 12–25× better; one- and two-transit events in the TESS northern continuous viewing zone about 8× better.
- **SDE ≥ 7 is too low for Kepler-length data:** 14 of 16 pure-noise Kepler-length light curves reached SDE ≥ 7.
- **Caveats it stated:** the NASA archive was unreachable from its sandbox; "20–50% of northern duotransit candidates unreported" is a judgement, not a measurement; two key papers (Hawthorn 2024, Hansen & Dittmann 2026) reached it only as automatic summaries; timings exclude downloads.

## Captain's verification against our own data (same day)
| Claim | Check | Result |
|---|---|---|
| Detectable long-period planets in random Kepler stars are mostly known | Live NASA Exoplanet Archive `cumulative`: KOIs with P > 30 d whose KIC is in our 4 × 2,500 shard lists | 164 KOIs (100 CANDIDATE, 64 FALSE POSITIVE), consistent with its ~74–88 detectable per 10,000 |
| SDE ≥ 7 is too low | First-pass TLS SDE on the KEP-01 pilot's stars with no planted planet | 13 of 14 ≥ 7, median 8.7 |
| Raising the threshold is safe for the benchmark | Bench periodic-match SDEs (attempt 2) | Lowest is 14.8; all dip recoveries have SNR ≥ 20.7. 18/20 holds at any threshold up to about 14 |
| Eligible star count | Our DR25 query | 65,267 (its estimate was 45,000–65,000) |

## Decision (owner approved the rewrite, 2026-12-10)
Phase 1 becomes three arms plus calibration, each run gated by [`docs/runs/README.md`](../../runs/README.md). See AGENTS.md §3.
