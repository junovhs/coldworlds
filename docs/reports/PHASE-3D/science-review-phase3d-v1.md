# Independent Science Review — Phase 3D Bright CTOI Readiness (v1 Audit)

- **Reviewed revision:** `5f2b2db` (`curation-freeze-v1.json`, `phase3d-readiness.json`, `src/phase3d_ctoi_readiness.py`)
- **Timestamp:** `2026-12-15T01:30:25Z`
- **Verdict:** **HOLD** (Do Not Authorize Top-20 Pilot FITS Downloads Yet — 5 zero-download curation/design defects identified)

## Blocking Defects Identified

1. **Corrupted ~95–99.8% catalog depths in 3/20 Top-20 targets:** `CTOI 350479101.01` (`966,918 ppm`), `150429807.01` (`950,914 ppm`), `220567625.02` (`998,472 ppm`) — classic ExoFOP flux-ratio unit bugs or total EBs rewarded with maximum depth score.
2. **Discovery epoch inside S56–S86 for 11/20 Top-20 targets (55%):** TSTPC monotransits discovered in Sectors 57–77 double-count their discovery sector and pre-discovery sectors as "fresh revisit" exposure.
3. **SPOC vs. QLP product mismatch:** `184/276` (66.7%) of Top-20 host-sectors are QLP (`9/20` hosts have `0` SPOC sectors), whereas the existing calibration and TPF localization codebase only supports SPOC `_lc.fits`/`_tp.fits`.
4. **Unvetted Gaia DR4 nulls:** `14/20` Top-20 targets have `ruwe: null` and `3/20` have `m_g: null`, silently passing giant/binary cuts; Rank #7 (`362104293.01`) is flagged `"v-shaped"`.
5. **Freeze/code discrepancies:** Hardcoded `|elat| < 60°` (`-462` hosts) was absent from `curation-freeze-v1.json` and lumped into Class C; `r = grp[0]` dropped 34 duplicate CTOI rows without checking other rows for FP/EB/resolved-period flags.

## Yield & Calibration Findings

- **Conditional Yield:** `5.03 [3.02, 7.05]` is overstated ~3×–5×; realistic cleaned Top-20 yield is **`~1.0 [0.3, 2.2]`** using `p_planet = 0.20 [0.10, 0.35]`, strictly post-discovery sectors, and `p_unresolved = 0.50`.
- **Calibration Design:** Matching ~600 independent hosts with exact per-host sector counts fixes the 7.5× exposure bug, provided product mix (SPOC-only or SPOC+QLP with FFI pixel parity) and `(orig_dur, orig_depth)` templates (`30` matched nulls per pilot host) are frozen alongside stratified injections.

## Required Pre-Launch Remediation (Zero-Download)

1. Quarantine/exclude `orig_depth_ppm > 100,000 ppm` and `"v-shaped"` notes; add `|elat| >= 60°` explicitly to `curation-freeze-v2.json` (classified separately as out-of-scope); aggregate all duplicate rows per TIC.
2. Count strictly **post-discovery** unsearched sectors (`sector_start_bjd > orig_epoch_bjd`); audit Gaia DR4 `ruwe`/`m_g`/NSS nulls (quarantine unresolved giants/binaries).
3. Restrict pilot to **SPOC-only** sectors (or implement/freeze QLP FFI pixel parity) and freeze the exact matched 30-per-host null + stratified injection design.
