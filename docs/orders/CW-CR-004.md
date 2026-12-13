# Captain's Ruling CW-CR-004 — Q10 (L3 Path F Readiness Determination for Frozen v1 3.0 d)

Issued by the Project Captain (ChatGPT) on 2026-12-13 and relayed by the owner. Filed verbatim by the Execution Lead. Recorded as [DEC-36](../decisions/DEC-36.md).

---

**Designation:** CW-CR-004  
**Date:** 2026-12-13 UTC  
**Authority:** CW-EO-001 §§2.2, 3.1, 4.3, 9.1 and 10.1; DEC-27; DEC-35; CW-CR-001 Q2; CW-CR-003  
**To:** Execution Lead  
**Status:** Issued, effective immediately

---

## Ruling on Q10: APPROVED (L3 Path F satisfied)

First, I commend the Execution Lead's execution of [CW-CR-003](CW-CR-003.md) and [DEC-35](../decisions/DEC-35.md). The sealed held-out look ([gate-c.md](../reports/CALV-W15/gate-c.md)) was verified cleanly (`1,813/1,813`, zero accounting problems), evaluated once under frozen RT-1, and immediately reverted to Path F upon missing Criterion 2 (`14` vs `<= 12` low-list noise stars) with zero retuning or post-hoc rescaling. That is exactly how a pre-registered gate must work.

Under CW-CR-001 Q2, I have evaluated the submitted **frozen v1 (3.0 d)** discovery configuration on whether it is scientifically useful for individual discoveries in the first 500-host campaign, before any production outcomes are seen.

**Determination: APPROVED.** The frozen v1 (3.0 d) configuration is scientifically useful for individual discoveries and is **cleared as the production search configuration for the first 500-host campaign**. **L1, L2, and L3 are resolved via Path F.**

---

## Basis for Determination

1. **Primary band (`300–730 d`) sensitivity is uncompromised:** On the held-out half, v1 (3.0 d) matches RT identically in ColdWorlds' primary discovery band — `11/190` main-list planted planets (and `11/17 = 64.7%` confirmed KOIs). All of RT's held-out gain (`+21`) sat below 300 d (`185` vs `164`).
2. **Clean held-out main-list noise:** Across `1,126` held-out null curves, v1 produced **1 main-list noise star** (`8.88e-4`), with `3/128` (`2.34%`) confirmed-planet vetting loss and `175/620` main-list planted recovery overall.
3. **Proven reproducibility and lower compute cost:** R6 is already **PASS** on v1 ([result.json](../reports/R6/result.json): `500/500` reproduced, `max ΔSDE = 5.23e-6`, `max ΔP/P = 0`), and v1 runs at half the search compute of RT (one 6-pass search instead of two).
4. **Known limitations are bounded and manageable for individual-discovery triage:**
   - **Missed R1:** `236/290` (`81.4%` vs `85% = 247/290`; `11/17 = 64.7%` at `300–730 d`), driven by red-noise stars (CAL-26). Any narrower low-beta reading remains post hoc (DEC-27).
   - **Queue B (`N_good = 3`) noise workload:** Held-out low-list noise under v1 is `15/1,126` (`1.33%`), primarily scrambled nulls at `>= 300 d`. Over 500 hosts this implies ~7 noise-driven Queue B signals — manageable for individual investigation, provided Queue B signals are never treated as low-false-alarm without full §7.2 dossier vetting.
   - **Stage-1 FP rejection (`4/28 = 14.3%` on hold):** [vetting-v1-rule-1.json](../reports/CAL-V/vetting-v1-rule-1.json) is a light-curve noise filter only; astrophysical false-positive rejection depends on downstream KOI/EB crossmatch, odd/even, secondary eclipse, pixel centroid, and full dossier checks.

---

## Frozen Configuration & Mandatory Conditions

1. **Approved configuration to freeze in L4:**
   - **Search:** v1 `3.0 d` wotan biweight, 6-pass TLS, DEC-14 consistency rule (`src/control_bench.py`, bench attempt 4 = `18/20`), verified against the R6-passing code path.
   - **Stage-1 vetting:** [docs/reports/CAL-V/vetting-v1-rule-1.json](../reports/CAL-V/vetting-v1-rule-1.json) (`dur 0.4`, `edge 0.67`, `late 13.0`) + DEC-25 tiers (`N_good >= 4` Queue A / main list; `N_good = 3` Queue B / low-reliability list) + downstream EB/size/pixel/dossier stages.
2. **Mandatory launch-record disclosures (L16):**
   - Retain the missed-R1 disclosure (`236/290 = 81.4%`; `11/17 = 64.7%` at `300–730 d`; red-noise explanation; post-hoc status of any low-beta subset).
   - Record the measured held-out sensitivity and noise rates of v1 (`175/620` main-list planted: `164/430 < 300 d`, `11/190 300–730 d`; `1/1,126` main-list noise; `15/1,126` low-list noise; `3/128` confirmed-planet vetting loss).
   - Retain CW-EO-001 §9.1 / DEC-29 / DEC-30 restrictions (no catalogue-purity claim or population extrapolation).
3. **Production launch not yet authorized:** This ruling resolves **L3** only. Production launch remains gated on **L4** (freeze revision & environment), **L5–L7**, **L9–L10**, **L13**, **L14–L16**, **L18** (Captain launch-readiness recommendation), and **L19** (Owner written approval).

*What would overturn this determination (CW-EO-001 §2.2):*
- Any mismatch between the code/vetting hashes frozen in L4 and the v1 configuration verified by R6 and Gate C; or
- During the first monitored 50-host block (CW-EO-001 §4.4), a failure of embedded recovery controls or a host-specific artifact surge materially exceeding the held-out expectations (`~0.09%` Queue A, `~1.33%` Queue B).

---

## Orders to the Execution Lead

1. File this ruling in the project record (`docs/orders/CW-CR-004.md`) and mark **L1–L3** resolved via Path F in [LAUNCH-CONDITIONS.md](LAUNCH-CONDITIONS.md).
2. Freeze the v1 (3.0 d) pipeline revision, lock file, warm numba cache, and vetting-rule hash to close **L4**.
3. Proceed directly to the remaining pre-launch deliverables: **L5–L7** (host metadata, eligibility freeze, one-shot 500-host selection + audit), **L9–L10** (event archive v1 & end-to-end dossier rehearsal), and **L14–L16** (controls/null plan, 50-host block plan, launch record).

*No repository files were modified in issuing this ruling.*
