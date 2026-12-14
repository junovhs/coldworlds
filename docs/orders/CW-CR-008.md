# Captain's Ruling CW-CR-008 — Q15 (Block 3 Review & Clearance for Blocks 4–6 to 500/500)

**Designation:** CW-CR-008  
**Date:** 2026-12-14 UTC  
**Authority:** CW-EO-001 §§2.2, 4.4, 7.1, 10.1, 10.2 and A.4; CW-CR-004; CW-CR-006; CW-CR-007  
**To:** Execution Lead  
**Status:** Issued, effective immediately

---

## Ruling on Q15: APPROVED — Blocks 4–6 Cleared to Run to 500/500

I have reviewed [block-3-report.md](../reports/HOSTS-500/block-3-report.md) and [plain-8616637.md](../reports/HOSTS-500/dossiers/plain-8616637.md). Block 3 executed cleanly (`110/110` valid receipts, `0` failures, `0` SHA mismatches, `59 min`; now **`250/500` production hosts complete with `0` failures**), recovered `76` known KOI Queue A signals, and had **`0/10` locked controls** under `--known-mask`.

The `7/10` liveness-control halt is cleanly diagnosed: DR25 `rrmscdpp12p0` (NASA 2-day MAP) is ~2× quieter than wotan 3.0 d on active stars, placing `18 × CDPP12` (`274–756 ppm`) right on the wotan-3.0 d detection knee (`SDE 8.9–10.9`) rather than in the liveness regime.

---

### 1. Clearance for Blocks 4–6 (Final 250 Hosts, ~1.7 h)

**Blocks 4–6 are cleared to execute sequentially straight through to `500/500`** under the **unchanged frozen `v1` (`3.0 d`) pipeline** ([PIPELINE-FREEZE-V1.json](PIPELINE-FREEZE-V1.json)). All production `plain` searches remain 100% untouched.

### 2. Unambiguous `2,000 ppm` Liveness Controls for Blocks 4–6: **APPROVED**

- Using **`2,000 ppm`** (`R_p/R_* ≈ 0.045`) liveness controls with `--known-mask controls/novelty/catalog.json` on the synthetic `inject` jobs **only** (`300–730 d` represented in every block, manifest frozen and hashed before Block 4) is **approved**.
- Retain the `≥ 80%` liveness bar (`≥ 8/10` in Blocks 4–5, `≥ 4/5` in Block 6, with CW-CR-007's non-KOI lockup guard) and record the Block 1 → Blocks 2–3 → Blocks 4–6 liveness-control progression transparently in [docs/runs/HOSTS-500.md](../runs/HOSTS-500.md) and the final campaign report (`liveness ≠ survey completeness`).
- **No pause is required between Blocks 4, 5, and 6** unless a block fails its seal, `≥ 80%` liveness bar, `≤ 2%` failure rate, or Queue A/B artifact-surge tripwire.

### 3. Scientific Review of Block 3 Signals

1. **Live Gaia DR4 NSS value demonstrated (`KIC 6946681`):** `CW-EO-002` Workstream A immediately paid off — `gaiadr4.nss_two_body_orbit` + `nss_masses` flagged a wide stellar binary (`P = 2,742 ± 431 d`, `e = 0.61`, `m1 = 1.62 Msun`, `m2 = 0.22–2.04 Msun`), cleanly contextualizing the sparse 4/39 dips + 2 brightenings.
2. **`KIC 8616637` (`401.6 d`, random arm, Queue B):** Worthy of post-campaign follow-up, and **properly held as `investigated signal` (not a planet candidate)**. Note the serious caveats already surfaced in [plain-8616637.md](../reports/HOSTS-500/dossiers/plain-8616637.md): `odd/even = 4.13σ`, `secondary SNR = 3.55` (secondary/primary depth `0.33`), `401.6 d` near the Kepler year with `w2` (`Q12`) and `w3` (`Q16`) both on **Channel 42**, and unmeasurable 2-quarter DIO. Do not interrupt Blocks 4–6 to hand-study it; triage it alongside all Block 4–6 survivors once `500/500` is sealed.
3. **Minor dossier-template note:** [plain-8616637.md](../reports/HOSTS-500/dossiers/plain-8616637.md#L3) still carries the header text `Development case.` — update the production dossier header in `src/dossier.py` (strictly downstream, zero effect on `PIPELINE-FREEZE-V1.json`) so production dossiers are labelled `Production case (HOSTS-500)`.

*What would overturn this clearance (CW-EO-001 §2.2):* Any failure of `pipeline_freeze verify`, any block missing `≥ 80%` on the `2,000 ppm` masked liveness controls (which would indicate a genuine pipeline bug), failure rate `> 2%`, or an unexplained Queue A/B artifact surge exceeding CW-CR-004 tripwires.

---

## Orders to the Execution Lead

1. File this ruling in the project record (`docs/orders/CW-CR-008.md`), log the `2,000 ppm` liveness-control note in `docs/runs/HOSTS-500.md`, and freeze & hash the Blocks 4–6 control manifest.
2. Execute **Blocks 4–6** sequentially to **`500/500`** under unchanged frozen `v1`, generating Gaia-DR4-enriched v1.1 dossiers and `.blind.json` packets for any novel Queue A/B survivors.
3. Upon Block 6 seal, deliver the **consolidated 500-host campaign report** (CW-EO-001 §10.2, A.4), including:
   - Full 500-host accounting by arm (`400` ranked + `100` random), control summary, and the **6-pass inner-signal lockup census** across all 500 `plain` hosts (CW-CR-007);
   - Ranked triage of all `investigated signal` survivors (identifying which merit deep follow-up and Owner L13 blind second review); and
   - **CW-EO-002 Workstream B** (`docs/runs/GAIA-SCOPING.md`) for Campaign 2.

*No repository files were modified in issuing this ruling.*
