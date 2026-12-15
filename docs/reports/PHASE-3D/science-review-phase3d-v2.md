# Independent Science Review — Phase 3D Bright CTOI Readiness (v2 Verification)

- **Reviewed revision:** `curation-freeze-v2.json` (`sha256 e4861755fbd067d5ec2e6db070f4269234286d9205995094910e62118f3ddee9`), `src/phase3d_ctoi_readiness.py`, `phase3d-readiness-v2.json`, `phase3d-readiness-v2-report.md`
- **Timestamp:** `2026-12-15T01:37:03Z`
- **Verdict:** **CONDITIONAL GO** (Staged: Calibration First, Science Pilot Gated)

## Remediation Verification

All five blocking v1 defects are cleanly remediated (zero light curves downloaded):
1. Corrupted `>100,000 ppm` depths are quarantined (`Class U = 88`) and `"v-shaped"` notes excluded (`Class C`).
2. `TESS_orbit_times.csv` enforces strictly post-discovery sectors (`sector_start_bjd > orig_epoch_bjd + 5 d`), reducing Top-20 exposure from `276` to **`120` clean post-discovery SPOC host-sectors** (`6.0`/host).
3. **SPOC-only (`_lc.fits` + `_tp.fits`)** enforcement eliminates the QLP product and TPF pixel-localization mismatch completely.
4. Missing Gaia DR4 `M_G`/parallax is quarantined (`-2`), and `ipd_frac_multi_peak = 0` is verified across all 20 pilot hosts.
5. `|elat| >= 60°` is explicitly frozen as `OOS` (`449` hosts, separate from Class C), all duplicate TIC rows are aggregated, and skeptical yield priors give an honest **`0.70 [0.35, 1.22]`** expected recoveries.

The `600`-host (`3,600` SPOC host-sector, `30×` per pilot host) template- and exposure-matched calibration design is statistically sound (`E[N_FA]_95 = 0.0996 <= 0.10` at `0/600` survivors, vetting all events per host, `psf_fit_failed` = surviving).

## Binding Pre-Launch Conditions for Captain Ruling `Q29`

1. **Freeze Detector & Calibration Manifest Before Any FITS Access:** Commit and SHA-256-hash the exact Phase 3D calibration freeze (detector `v2` thresholds, `dt >= 50 d` alias rule, exact `600` non-TOI/non-CTOI SPOC null host-sector/template assignments, and `600` stratified injections including a **`10–20 h`** duration bin—5/20 pilot hosts have `14.0–19.7 h` durations and `321–530 ppm` depths).
2. **Strict Two-Stage Gate (Zero Science FITS Until Calibration Passes):**
   - **Stage 1 (GO):** Run a `20`-host throughput check, then execute the `600`-host SPOC calibration (`3,600` host-sectors + `600` injections).
   - **Stage 2 (GATED):** Authorize the `20`-host (`120`-sector) SPOC science pilot **only if** Stage 1 clears `0/600` null survivors (`E[N_FA]_95 <= 0.10`), `>=90%` high-SNR (`>=12`), and `>=70%` mid-SNR (`8–12`) recovery (report the `10–20 h` stratum separately).
3. **Kill & Disposition Rules:**
   - If `>=1` null host survives end-to-end, **HALT** science pilot (no retuning on the same `600` hosts).
   - For any surviving pilot candidate, verify ExoFOP web comments, TFOPWG SG1–SG4 notes, Gaia DR4 astrometry/NSS flags (especially on the `8/20` hosts with `ruwe=null, aen=null`), and same-detector 30-star veto before promotion. If `0` candidates survive, **HALT** Phase 3D CTOI expansion and publish completeness + negative results.
