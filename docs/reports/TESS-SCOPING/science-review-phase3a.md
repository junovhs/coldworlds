# Independent Science Review — CW-CR-015, Phase 3A

**Date:** 2026-12-14 UTC  
**Verdict:** **CONDITIONAL GO for zero-download readiness. HOLD on FITS acquisition pending a revised prior-search audit and frozen statistical protocol.**

## Summary of Binding Conditions

1. **Broad CVZ sweep:** HALT — retain Kill Rule 1.
2. **Restricted TOI/CTOI revisit:** Conditional GO.
3. **15% unsearched assumption & 3.4 yield:** Rejected / withdrawn for Phase 3A; replace with per-system conditional yield $E[N_{\rm new}] = \sum_i p_{{\rm planet},i} p_{{\rm revisit},i} \epsilon_{{\rm recovery},i} p_{{\rm unresolved},i}$.
4. **Clean post-Year-4 boundary:** Starts at **S56+** (since Year 4 covers S40–S55).
5. **Required zero-download audit before FITS access:** One row per TIC × original event × revisit sector with ExoFOP dispositions/comments/updated ephemerides, S56+ SPOC/QLP product availability, and classification into **Class A** (documented absence of prior search), **Class B** (general pipeline coverage without equivalent seeded second-event search — eligible as recovery experiment), **Class C** (resolved period or equivalent search done — exclude), or **Class U** (insufficient evidence — exclude from primary novelty denominator).
6. **Null calibration & false-alarm ceiling:** Host-level $E[N_{\rm FA}]_{95\%,\text{upper}} \le 0.10$ (requiring 508 independent zero-survivor null hosts for 17 science hosts, or explicitly exploratory pilot until calibration passes), plus polarity inversion, matched off-event anchors, sector-block randomization, $\ge 500$ positive injections ($\ge 90\%$ at $\text{SNR} \ge 12$, $\ge 70\%$ at $\text{SNR} 8\text{–}12$), and $\ge 30$ astrophysical negatives.
7. **TESS source attribution & systematics:** Quantitative PRF difference-image localization ($P_{\text{target}} \ge 0.99$ or exclusion of all resolved Gaia neighbours with $f_{j,\text{ap}}/F_{\text{ap}} \ge \delta_{\text{obs}}$), same-detector $\ge 30$-star common-mode veto ($\ge 3$ stars at $\ge 3\sigma$), actual spacecraft release-note quality/coverage ($\ge 80\%$ in-transit, $\ge 1\,T_{14}$ baseline each side, 2 independent detrenders, raw+corrected consistency), and alias exclusion only at $\ge 95\%$ local injection recovery.
8. **Staged Gate A → B → C:** Up to 17 eligible TOIs first; `0` qualifying recoveries → HALT expansion; `1` → Conditional GO to frozen CTOI cohort; `>= 2` → GO recommendation for CTOI cohort.
