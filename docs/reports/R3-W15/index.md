# CAL-31: null false alarms at a 1.5 d window, paired with CAL-V (search stage)

Same null curves, same transforms; only the detrending window differs. Produced by `python -m src.r3_pair_compare`.

- Null jobs that passed DEC-14 at 3.0 d and still pass at 1.5 d: **30/63** (95% 35-61%).
- Sample jobs that did not pass at 3.0 d and pass at 1.5 d: **28/400** (95% 4.7-10.0%).
- Estimated tune-half search-stage rate: **9.4%** at 1.5 d against 5.9% at 3.0 d (ratio 1.58).
- Missing receipts: 0.

| Kind | Persist | New in sample |
|---|---|---|
| reflect | 28/49 | 18/207 |
| scramble | 2/14 | 10/193 |

## After vetting v1 (added 2026-12-12 20:50 UTC)

Vetting v1 rule 1 (`docs/reports/CAL-V/vetting-v1-rule-1.json`, tuned on CAL-V's tune half **at 3.0 d**) applied unchanged to the 1.5 d receipts, with the DEC-25 main-list tier (N_good >= 4) and mirrored-astrophysics accounting (`src.null_accounting`; noise features measured on 1.5 d curves by `src.vetting_noise measure` with `COLDWORLDS_WOTAN_WINDOW=1.5`: [noise-measure.json](noise-measure.json), 14 peaks, 0 errors; full table [null-accounting.md](null-accounting.md)). Counts are stars.

| Group | Curves | Main-list noise stars, 3.0 d | Main-list noise stars, 1.5 d | Low-list noise stars, 3.0 d | Low-list noise stars, 1.5 d |
|---|---|---|---|---|---|
| Passed DEC-14 at 3.0 d | 63 | 2 (KIC 8934235 reflect, 7017186 scramble) | 0 | 8 | 2 |
| Random sample of the 997 that didn't | 400 | 0 | 0 | 0 | 6 |
| **Tune half, estimated** | 1,060 | **2** | **0** (sample-scaled; 95% upper limit about 7 by the sample's 0/400 x 997/400) | **8** | **about 17** (2 + 6 x 997/400) |

- Main list: both 3.0 d main-list noise stars drop off at 1.5 d, and nothing new reaches it. Point estimate 0 vs 2; the sample can't exclude a few new main-list stars among the 597 unsearched curves.
- Low list: roughly doubles. Every low-list noise star is at 370-770 d with 3-4 transits, the known false-alarm zone.
- KIC 10229903 (30.1 d) is still classed as mirrored astrophysics on all six passes.
- **Caveat:** the vetting thresholds were tuned on 3.0 d receipts. Adopting 1.5 d means re-tuning them on a 1.5 d CAL-V (DEC-17 order), so these after-vetting numbers are indicative, not a measurement of a frozen 1.5 d pipeline.
