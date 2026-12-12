# GATE-02: R6 reproducibility, R8 novelty matching and R9 2027 ephemerides on sealed CAL-V

Both scored once on the sealed CAL-V run (`run/DONE` sha256 `611fbc95…a9d2`, 3,766/3,766 receipts valid) with frozen catalogues. R6 (reproducibility rerun) ran 2026-12-12 05:58-11:29 UTC and is scored below.

## R6 reproducibility: passes
Plan: [`docs/runs/R6.md`](../../runs/R6.md). 500 jobs frozen from sealed CAL-V (50 inject, 46 plain, 221 reflect, 183 scramble), rerun in a clean pinned environment (`~/.cache/coldworlds/r6-venv`, `run/env-freeze.txt`) at 8 workers instead of CAL-V's 16, with a numba warm-up stage after the first attempt's segfault incident. Compared with `src.repro_check compare` against thresholds fixed before the run (ΔSDE ≤ 0.1, Δperiod/period ≤ 1e-4, identical DEC-14 pass pattern).

- **500/500 reproduced.** Largest ΔSDE 5.2e-6, largest Δperiod/period 0. Receipt: [`docs/reports/R6/result.json`](../R6/result.json) (sha256 `0583b738…88d1`), `run/DONE` written by the launcher only because every job reproduced.
- Caveat stated plainly: both runs streamed the same archive products on the same machine (Homebox), so this proves software and environment determinism, not independence from the archive or the hardware.

## R8 novelty matching: passes
`python -m src.r8_score docs/reports/CAL-V/run docs/reports/CAL-V/koi-30-730.csv controls/novelty/catalog.json docs/reports/GATE-02/r8-novelty.json`

- **236/236** recovered known planets come out `known` (R8: 100%). For 8 of them the best-matching catalogue row is not their own KOI: 7 duplicate rows in the Kepler EB catalogue and 1 sibling KOI (K01922.03 matched to K01922.02). They are still never reported as new; the attribution is listed in the receipt.
- **0/395** recovered injections match as `known` (R8: 0). 7 are `partial` (some events land on a catalogued TCE's predicted transits).
- Context: of null passing peaks, reflected 118 new, 11 partial, 7 known; scrambled 49 new.

## R9 2027 ephemerides: failed as first scored; passes with refined ephemerides (GATE-14)
`python -m src.ephemeris_check score docs/reports/CAL-V/run controls/ephemeris/koi-ephem.json docs/reports/GATE-02/r9-ephemeris.json`

- **90/236 (38%)** agree with the archive ephemeris within 2σ at the transit nearest 2027-07-01 (R9: ≥ 90%).
- The predictions are close but the error bars are not honest: median |difference| 2.7 h, 90% within 6.0 h, 235/236 within 12 h, against a median quoted σ of 0.37 h (archive 0.83 h). Scaling our σ by 2, 3, 5 or 10 would give 112, 128, 160 or 206 agreeing, so no modest inflation rescues it, and inflating would hide the cause.
- Cause: the ephemeris is TLS's grid period and epoch with a Carter-formula error. Fix (GATE-14): per-transit mid-time fits on the unbinned curve and a weighted linear ephemeris with fit-scatter errors, applied to vetted peaks only.
- **Rescored 2026-12-12 with per-transit timing fits (GATE-14, [report](../GATE-14/index.md)): 226/236 (95.8%, Wilson 92–98%) agree. R9 passes.** Median |difference| 0.68 h, median σ 1.31 h.
