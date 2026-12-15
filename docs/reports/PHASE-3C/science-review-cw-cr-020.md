# Independent Science Review — CW-CR-020 (`TOI 2298.01` / `TIC 229608594`)

**Date:** 2026-12-15 UTC  
**Provenance (CW-EO-001 §2.4):** Fresh, read-only Independent Science Reviewer subagent (`cfcf6e3e`) auditing `main` at `d0cb4c1` with zero inherited conversation context.  
**Recommendation:** **CONTINUE HOLD (`planet_candidate: false`; do NOT promote, do NOT reject).**

## Key Findings

1. **7.5× Exposure / Trials-Factor Mismatch in Phase 3C Calibration:** Both `freeze-v1.json` and `freeze-v2-holdout.json` scanned **1 sector (`S56`) per host** (`508` host-sectors), whereas Phase 3A scanned **120 host-sectors** across 16 hosts (`18` on `TOI 2298.01` alone). Exposure-corrected `E[N_FA]_95` (`×120` instead of `×16`): `v1` LC-only `6.25`, `v1` TPF-only `2.15`, `v1` TPF+flat `1.12`, `v2` LC-only `0.71` (none `<= 0.10`). Additionally, `psf_fit_failed` (3/18 `v1` nulls, 2 flat-bottomed within ~1 pix) was counted as rejected, and `isolated_sector_only` was not pre-registered in `v1`.
2. **`S24` vs `S56` Discrepancies:** `3.61σ` depth mismatch (`2285.7 ± 138.7` vs `1608.9 ± 126.1 ppm` at identical `CROWDSAP = 0.941`), unmentioned `S24` `9.49″` (`3.50σ`) OOT centroid offset, and missing `S24` common-mode check (`0` stars).
3. **`S83` Not Corroborative:** Only `2.14σ` fitted depth (`1453 ± 679 ppm`), collapses to `SNR = 1.70` at `win_5.0x` (`β = 3.87`), `local_inj_recovery = 0.0`, `16.88″` TPF offset (fails `<= 10.5″` on-target bar), and look-elsewhere shows a `3.43σ` fluctuation on an eliminated alias (`n=7`, `S19`).
4. **Path to Promotion:** (a) Run missing `S24` common-mode check + explain `S24` `3.50σ` OOT offset & `3.61σ` depth mismatch + TRICERATOPS/TFOP archival check; (b) confirm prospectively on **`2027-02-15 07:37:27 UTC`** (`n=6`, `146.575544 d`) or `2027-07-11` (`n=1/2/3`), OR run an exposure-matched `>= 3,600` host-sector calibration.
