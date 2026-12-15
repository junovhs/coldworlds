# Blind Second Review — CW-CR-020 (`TOI 2298.01` / `TIC 229608594`)

**Date:** 2026-12-15 UTC  
**Provenance (CW-EO-001 §2.4, §7.1):** Fresh, read-only Blind Second Reviewer subagent (`43a3bc28`) reading **ONLY** `docs/reports/PHASE-3C/toi2298-blind-packet.json` (withholding preferred interpretation, Captain recommendations, Science conclusions, and period ranking).

- **`reviewer_class`:** **`"investigated signal"`**
- **`confidence`:** **`high`**
- **`strongest_alternative`:** Non-planetary instrumental/background systematics (`S24` background/systematic artifact and/or `S56` red-noise/common-mode systematic, with `S83` detrending-amplified red noise), closely followed by a blended or bound eclipsing binary (explaining the `3.61σ` `S24`–`S56` depth mismatch and `S24`/`S83` centroid offsets).
- **`decisive_next_test`:** Zero-cost archival pixel-level and diagnostic audit of `S24` and `S56`: (a) run missing `S24` spacecraft/quality/centroid-shift & 30-star same-detector common-mode check; (b) inspect per-pixel TPF light curves in `S24` and `S56` to resolve the `S24` `9.49″` (`3.5σ`) OOT centroid offset and bound the `18.82″` / `58.62″` Gaia contaminants; (c) inspect raw light curves of the 3 flagged `S56` comparison stars directly at `BTJD 2839.49`.
- **`blocking_objections`:**
  1. `3.61σ` depth discrepancy between `S24` (`2285.7 ± 138.7 ppm`) and `S56` (`1608.9 ± 126.1 ppm`) at identical `CROWDSAP` (`0.9413` vs `0.9407`).
  2. `S83` retrospective dip is not credible (`2.14σ` fit, `SNR 1.70` at `win_5.0x` with `β = 3.87`, `16.88″` / `2.62σ` offset toward the `18.82″` Gaia neighbour).
  3. Triggered `S56` `3/30` common-mode veto requires direct light-curve check at `2839.49`.
  4. Missing `S24` common-mode/spacecraft diagnostics (`0` comparison stars) + unexplained `9.49″` (`3.5σ`) OOT centroid offset despite ExoFOP's `S24` background-contamination warning.
  5. Four unranked period aliases survive (`146.58`, `293.15`, `439.73`, `879.45 d`) with no high-res imaging, RV, or secondary-eclipse checks.
