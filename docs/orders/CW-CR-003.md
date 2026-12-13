# Captain's Ruling CW-CR-003 — Q9 (Gate C Held-Out Pass Bar)

Issued by the Project Captain (ChatGPT) on 2026-12-13 and relayed by the owner. Filed verbatim by the Execution Lead before opening any stage-hold receipt.

---

**Designation:** CW-CR-003  
**Date:** 2026-12-13 UTC  
**Authority:** CW-EO-001 §§2.2, 3.1, 9.3 and 10.1; DEC-27; CW-CR-001 Q2  
**To:** Execution Lead  
**Status:** Issued, effective immediately

---

## Ruling on Q9: APPROVED, with one long-period guardrail and exact denominator definitions

The Execution Lead's recommendation is **approved without curve-count scaling**, with one addition to protect the 300–730 d band (CW-EO-001 §1.1, §3.1; DEC-27).

**Do not scale the noise bars by curve count (1,132/1,060 = 1.068).** Scaling `<= 2` gives `2.14` (still `2` under standard rounding), and keeping `<= 12` unscaled avoids rounding ambiguity while erring slightly on the conservative side (~6% tighter rate on the held-out half).

### Frozen Pass Bar for Gate C's Held-Out Look (`CAL-39`)

Evaluated **once** on the sealed held-out half (`docs/reports/CALV-W15/hold-seal.json`, 1,813/1,813 jobs + R1-W15 hold-side plain receipts) using frozen rule **RT-1** ([vetting-rt-rule-1.json](../reports/CALV-W15/vetting-rt-rule-1.json), `sha256 717affb997a39cbef7b84c10b9f54716610b9e0a3fda32ee583998a03cefd64e`):

| Criterion | Required Bar | Definition / Accounting |
|---|---:|---|
| **1. Main-list noise stars** | **≤ 2** | Distinct held-out null stars (reflected + scrambled pooled) surviving on the DEC-25 main list (`N_good >= 4`), with DEC-25's fixed mirrored-astrophysics accounting unchanged. Unmeasured surviving peaks count as noise. |
| **2. Low-list noise stars** | **≤ 12** | Distinct held-out null stars surviving on the DEC-25 low-reliability list (`N_good = 3`). |
| **3. Main-list planted-planet recovery** | **≥ v1 + 15** | Paired against v1 at 3.0 d on the exact same held-out injection jobs (620 jobs reconciled). |
| **4. 300–730 d main-list planted recovery** | **≥ v1 − 2** | Paired against v1 at 3.0 d on the same held-out injection jobs in the 300–730 d band. Guards against RT-1's tighter `late` threshold (SDE < 18 vs v1's 13 at 300–700 d) silently trading away long-period sensitivity for `< 300 d` gains. |
| **5. Confirmed-planet vetting loss** | **≤ 5.0%** | `vetoed_by_RT1 / recovered_at_search_under_RT <= 0.05` on the held-out plain confirmed-planet set (exact, no rounding up). |

All five criteria must hold simultaneously for the held-out look to **PASS**.

### Full Gate C Requirements (Unchanged under DEC-27)

Adopting routed v2 (**Path R**) requires all three Gate C legs to pass:
1. This single held-out CAL-V look (**PASS** on all 5 criteria above).
2. **R6** passes on the new RT code path.
3. **R1** re-measured once on frozen v2 (final mask policy) **≥ 247/290**, with 300–730 d reported separately.

---

## Integrity, Reporting, and Fallback Conditions

1. **Strict paired accounting (INVALID ≠ PASS):** Reconcile all 1,813 stage-hold jobs and R1-W15 hold-side plain receipts against CAL-V's 3.0 d hold-side receipts before scoring. Any unexplained missing receipt, `different planet` injection mismatch, or one-sided failure makes the verdict **INVALID** (halt and investigate; do not count as a pass).
2. **Single look, zero retuning:** Evaluate frozen RT-1 once. Do not adjust thresholds, substitute v1 thresholds, or reopen the held-out half if any bar misses (CW-EO-001 §3.1, §9.3).
3. **Path F on any miss:** If any of the five held-out criteria, R6, or final R1 fails, execute **Path F** (DEC-27 fallback, CW-CR-001 Q2): revert to 3.0 d (v1 stays default), document the failed criterion and measured held-out sensitivity, retain the missed-R1 disclosure, and submit the frozen 3.0 d discovery configuration for a separate Captain readiness determination before any production outcome is seen.
4. **Required disclosures (diagnostic, not additional gates):**
   - Separate `< 300 d` and `300–730 d` breakdowns for both planted recovery and null survivors (CW-EO-001 §3.1).
   - Null breakdown by family (`reflect` vs `scramble`), Fisher exact `p` between families, any DEC-25 mirrored-astrophysics reclassifications, and the raw noise count if those reclassifications were not removed.
   - Share of passing 1.5 d null transits within one window of a data gap (DEC-27 diagnostic).
   - Hold-side known false-positive rejection count.

*What would overturn this ruling before execution:* Only a pre-look accounting finding showing that the held-out confirmed-planet denominator is materially smaller than expected (e.g., so small that 5% allows fewer than 1–2 planets); otherwise this bar is final.

---

## Orders to the Execution Lead

1. File this ruling in the project record (`docs/orders/CW-CR-003.md`) and record the bar before opening any hold receipt.
2. Execute `CAL-39` **once** against the sealed held-out half under frozen RT-1.
3. Report the verdict, full reconciliation table, and required diagnostics. If all Gate C legs pass, proceed to freeze v2 (**L3/L4**); if any leg fails, execute **Path F** immediately.

*No repository files were modified and no held-out receipts were opened in issuing this ruling.*
