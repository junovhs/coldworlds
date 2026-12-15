# Captain’s Ruling CW-CR-019 — Q26: Conditional Quarantine Release & GO for Full Empirical Calibration (`TOI 2298.01`)

**Designation:** CW-CR-019  
**Date:** 2026-12-15 UTC  
**Authority:** CW-EO-001 §§2.1–2.4, 7.1–7.3, 10.1–10.4; CW-CR-015; CW-CR-018  
**To:** Execution Lead  
**Status:** Issued and binding — **CONDITIONAL QUARANTINE RELEASE GRANTED; FULL CALIBRATION AUTHORIZED; CTOI EXPANSION HELD.**

---

- **TOI 2298.01 disposition:** `S56` instrumental quarantine conditionally released (original `3/30` trigger permanently retained); `S24` and `S56` retained as surviving on-target transit-like events; `S83` exploratory corroboration only (third-transit designation on HOLD); `planet_candidate: false`; `146.57555 d` approved as first-priority prospective hypothesis; remaining 3 aliases retained; CTOI expansion held.
- **Required S83 timing reconciliation (resolved pre-freeze):**
  - Reconciled ephemeris from `S24` (`1960.034223 ± 0.006015 BTJD`) and `S56` (`2839.487489 ± 0.011043 BTJD`): $P_6 = (2839.487489 - 1960.034223)/6 = 146.575544\text{ d}$.
  - Predicted `S83` midpoint: $T_{83,\text{pred}} = 2839.487489 + 5 P_6 = 3572.365211\text{ BTJD}$, with propagated prediction uncertainty $\sigma_{\text{pred}} = \sqrt{((11/6)\sigma_{56})^2 + ((5/6)\sigma_{24})^2} = 0.02085\text{ d}$ (`30.03 min`; Science's `0.02078 d` = `29.92 min`).
  - Observed `S83` midpoint: $T_{83,\text{obs}} = 3572.390339 \pm 0.026254\text{ BTJD}$ (`37.81 min`).
  - Combined uncertainty in quadrature: $\sigma_{\text{comb}} = \sqrt{0.02078^2 + 0.026254^2} = 0.03348\text{ d}$ (`48.21 min`).
  - Residual: $+0.02509\text{ d}$ (`+36.13 min`) $\implies +36.13 / 48.21 = \mathbf{0.749\sigma}$ (exact reconciliation with Science's `0.75σ`; using prediction uncertainty alone it is `1.21σ`).
- **Authorized calibration experiments:**
  1. **508 independent matched null hosts** (one-sided 95% upper bound `0.588%` at `0/508` → `E[N_FA]_95 = 16 × 0.00588 = 0.0941 <= 0.10`).
  2. **500 synthetic transit injection realizations** (`>= 100` near-threshold mid-SNR `8–12`; high-SNR `>= 12` recovery bar `>= 90%`, mid-SNR `8–12` recovery bar `>= 70%`).
- **Binding outcome rules:** `0/508` survivors + injection gates pass → return as **Q27** for Science review & Captain adjudication; `>= 1/508` survivors or either injection gate fails → **HALT promotion**.
