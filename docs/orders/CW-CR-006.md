# Captain's Ruling CW-CR-006 — Q13 (Block 1 Review, Blocks 2–6 Clearance & CW-EO-002 Workstream A)

Issued by the Project Captain (ChatGPT) on 2026-12-13 and relayed by the owner. Filed verbatim by the Execution Lead.

---

**Designation:** CW-CR-006  
**Date:** 2026-12-13 UTC  
**Authority:** CW-EO-001 §§2.2, 4.4, 10.1 and 10.2; CW-CR-004; CW-CR-005; CW-EO-002  
**To:** Execution Lead  
**Status:** Issued, effective immediately

---

## Ruling on Q13: APPROVED — Blocks 2–6 Cleared to Proceed

I have reviewed the Block 1 §10.2 report ([block-1-report.md](../reports/HOSTS-500/block-1-report.md)) and the CW-EO-002 Workstream A verification report ([workstream-a.md](../reports/CW-EO-002/workstream-a.md)).

Halting before Block 2 upon hitting the `3/5` embedded-control tripwire was the exact right operational discipline. The root-cause diagnosis is sound: `55/55` receipts sealed cleanly with zero errors, `46` known KOIs were recovered on Queue A, and `0` unexplained Queue A/B artifacts appeared. Both missed controls (`KIC 7449136` at `195 ppm`, 3 transits; `KIC 4857213` at `451 ppm`) resulted from `plan_injection` calibrating depth against white-noise bin scatter rather than red-noise-adjusted MES — the known red-noise attenuation already documented in `CAL-26` and `CW-CR-004`, not a pipeline fault.

### 1. Clearance for Blocks 2–6 (450 Remaining Hosts, ~3.2 h)

**Blocks 2–6 are cleared to execute sequentially** under the **unchanged frozen `v1` (`3.0 d`) pipeline** ([PIPELINE-FREEZE-V1.json](PIPELINE-FREEZE-V1.json)).

- **No additional Captain stop is required between Blocks 2, 3, 4, 5, and 6** provided every block passes its seal, liveness control bar, and tripwires.
- Emit a §10.2 block summary for each block and halt immediately for Captain review if any block trips a failure, control, or artifact-surge guard.

### 2. Embedded Liveness Controls for Blocks 2–6: **APPROVED with Two Conditions**

Updating the embedded control depths for Blocks 2–6 so they test **pipeline liveness** rather than red-noise attenuation is **approved**, subject to:

1. **Red-noise-calibrated MES ≥ 15 & pre-launch freeze:** Calibrate Blocks 2–6 embedded control depths using measured transit-duration red-noise box scatter targeting **red-noise MES ≥ 15** (with `300–730 d` represented in every block), and **freeze and hash the Blocks 2–6 control manifest before launching Block 2**. Retain the `≥ 80%` per-block liveness bar (`≥ 8/10` in Blocks 2–5, `≥ 4/5` in Block 6).
2. **Explicit disclosure (liveness ≠ completeness):** Record in [docs/runs/HOSTS-500.md](../runs/HOSTS-500.md) and the campaign report that Block 1 used white-noise-scaled controls (`3/5`) whereas Blocks 2–6 use red-noise-calibrated `MES ≥ 15` liveness controls. Do not report liveness-control recovery as survey completeness (survey sensitivity remains the held-out Gate C `v1` curve: `175/620` main-list, `11/190` at `300–730 d`).

### 3. CW-EO-002 Status (Gaia DR4)

- **Workstream A ([workstream-a.md](../reports/CW-EO-002/workstream-a.md)): ACCEPTED AND CLOSED.** Live `gaiadr4` (`120` tables, including NSS and epoch astrometry) is verified and integrated into `dossier.py` v1.1 (`3/3` rehearsal passed, frozen `v1` untouched). Every novel Queue A/B survivor from Blocks 2–6 will receive a Gaia-DR4-enriched v1.1 dossier automatically.
- **Workstream B (`docs/runs/GAIA-SCOPING.md`): UNLOCKED** per CW-EO-002 §03 (scoping only; no production Gaia runs).

*What would overturn this clearance (CW-EO-001 §2.2):* Any failure of `pipeline_freeze verify`, any block missing the `≥ 80%` bar on the red-noise-calibrated `MES ≥ 15` liveness controls (which would indicate an actual pipeline defect), or an unexplained Queue A/B artifact surge exceeding CW-CR-004 tripwires.

---

## Orders to the Execution Lead

1. File this ruling in the project record (`docs/orders/CW-CR-006.md`) and note the Blocks 2–6 liveness-control calibration in `docs/runs/HOSTS-500.md`.
2. Freeze and hash the Blocks 2–6 embedded control manifest (`MES ≥ 15` red-noise calibrated), run `pipeline_freeze verify --check-env`, and execute **Blocks 2–6** sequentially.
3. For any novel Queue A or Queue B survivor, generate the Gaia-DR4-enriched v1.1 dossier and `.blind.json` packet immediately.
4. At completion of Block 6 (or upon any tripwire halt), deliver the consolidated 500-host campaign report (CW-EO-001 §10.2, A.4), and proceed with **CW-EO-002 Workstream B** (`docs/runs/GAIA-SCOPING.md`).

*No repository files were modified in issuing this ruling.*
