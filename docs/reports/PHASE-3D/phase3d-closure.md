# Phase 3D Closure — Negative Detector-Calibration Result (`CW-CR-023`)

- **Authority:** [CW-CR-023](../orders/CW-CR-023.md) (Q30 ruling, 2026-12-15)
- **Disposition:** **CLOSED (Stage 1 FAILED; Stage 2 Science Photometry NO-GO; 0 of 14 Science Hosts Touched)**
- **Frozen Implementation & Receipts Preserved Unchanged:**
  - Pre-execution freeze: [`phase3d-execution-freeze-v1.json`](phase3d-execution-freeze-v1.json) (`sha256 f34ced3a10c356c7e8eb7b2c5f1ddb25b3e149f21a509d1064573465adf48181`)
  - Stage 1 calibration report & receipts: [`results/stage1-calibration-report.md`](results/stage1-calibration-report.md), [`results/stage1-calibration-results.json`](results/stage1-calibration-results.json) (`600/600` matched SPOC null hosts, `3,867/3,867` host-sectors, `600/600` stratified injections, `0` unresolved errors, `11.05 min`).

## Measured Calibration Outcome
- **Injection Completeness (Decisive Closure Basis):** High-SNR (`>=12`) = **`277/400 (69.2%)`** (required `>=90%`, **FAIL**); Mid-SNR (`8–<12`) = **`93/200 (46.5%)`** (required `>=70%`, **FAIL**); `10–20 h` duration stratum = `121/200 (60.5%)` (`72.2%` High / `37.3%` Mid). Even perfect null rejection would leave both injection gates well below specification.
- **Observed Null Survivors (`5/600`, Incomplete Common-Mode Evaluation):** `5/600` null hosts (`E[N_FA]_95 = 0.2442` on 14 hosts) survived the implemented pipeline (`2` conservative `psf_fit_failed` + `3` on-target inverted stellar brightenings/flares).
- **Prominent Code Defect Disclosure:** Post-run audit identified a dictionary-key mismatch in `src/phase3d_execution.py` (`cm.get("n_flagged_ge_3sigma", 0)` instead of `n_flagged` returned by `same_detector_common_mode`), which caused common-mode counts to be unlogged (`None`) on those `5` triggers. Consequently, the `5/600` figure is the **observed output of the implemented pipeline with incomplete common-mode evaluation**, not a fully validated end-to-end false-alarm rate.
- **Hypothesis Note:** The `isolated_sector_only = True` veto is preserved strictly as an unverified hypothesis for the completeness drop, not a demonstrated cause.
- **Scientific Scope:** This is a negative detector-calibration result only; **zero** science photometry was accessed and no inference about planet occurrence in the 14 untouched science hosts is warranted.
