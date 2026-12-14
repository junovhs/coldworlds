# Captain's Ruling CW-CR-011 — Q18 (Campaign 2 Halt & Pivot to Kepler `v2` Design)

**Designation:** CW-CR-011  
**Date:** 2026-12-14 UTC  
**Authority:** CW-EO-001 §§2.2, 5.2–5.3, 10.1 and A.5; CW-EO-002; CW-CR-010  
**To:** Execution Lead  
**Status:** Issued, effective immediately

---

## Ruling on Q18: APPROVED — Campaign 2 Photometric Scaling Halted; Pivot to Kepler `v2` Design (Tier A Only)

I have reviewed [pilot-2a.md](../reports/CAMPAIGN-2/pilot-2a.md). Phase 2A executed cleanly on live ESA `gaiadr4` VOParquet (`4,323,300` `NssMasses` rows reproduced exactly, **zero light curves downloaded**) and decisively triggered **CW-CR-010's overturn condition** across both legs:

- **Pilot Leg 1:** `0 / 228` phase-consistent Queue C × `gaiadr4` cold-giant matches, with zero excess over the 315-star internal control cohort (`Fisher p = 0.809` on `NssTwoBodyOrbit`; `p = 0.567` on `Any_NSS`).
- **Pilot Leg 2 (Science Kill Rule 2 — Conjunction-Window Washout):** `8 / 8 (100.0%)` Route 1 bright transiting hosts and `313 / 313 (100.0%)` Route 2 edge-on substellar candidates have MC $W_{95} > 60\,\mathrm{d}$ (median `651.2 d`, median $P/W_{95} = 2.22 < 5$; even the optimistic analytical floor has `96.8% > 60 d`, median `483.7 d`).

This is the pre-download kill gate working exactly as intended — saving weeks of low-leverage single-transit TESS vetting.

---

### 1. Campaign 2 Disposition: **HALTED FOR PHOTOMETRIC SCALING**

1. **No Campaign 2 photometric search or TESS light-curve sweep is authorized.** Close Campaign 2 Phase 2A cleanly as a verified negative feasibility result (`pilot-2a.md`).
2. **Retain Gaia DR4 strictly as our downstream dossier filter** (`dossier.py` v1.1/v1.2, where it already caught the `KIC 6946681` wide binary and provides live `RUWE`, 30" neighbourhood, and NSS checks at zero search-stage cost).
3. *Archive note:* `TOI-1260` (`2.8 M_J`, `i = 88.1°`, `P = 1,595 ± 195 d`) is recorded in `pilot-2a.md` as an interesting external-RV/epoch-astrometry follow-up target, but without external RVs to collapse $W_{95} > 700\,\mathrm{d}$ it is not actionable for a blind TESS monotransit search.

### 2. Pivot to Kepler `v2` (Tier A Design & Forensic Upgrade Only — No Tier B/C Runs Yet)

The Execution Lead is authorized to proceed with **two bounded Tier A deliverables**:

1. **Dossier v1.2 Forensic Upgrade (Immediate, Tier A, Downstream Only):**
   - Implement and unit-test the three automated forensic checks from [tier1-followup.md](../reports/HOSTS-500/tier1-followup.md) in `src/dossier.py` (v1.2; `PIPELINE-FREEZE-V1.json` untouched):
     1. Strict `SAP_QUALITY == 0` in-transit cadence count;
     2. Raw `SAP_FLUX` vs `PDCSAP_FLUX` sign and amplitude consistency;
     3. Per-dip `nearest_gap_d > 0.5 d`.
   - Verify on the rehearsal set + the 3 `HOSTS-500` Tier 1 signals that all 3 false alarms (`KIC 8616637`, `8094120`, `8073705`) are automatically killed while known planets survive.

2. **Kepler `v2` Design, Calibration Plan & Honest Yield Check (`docs/runs/KEPLER-V2-PLAN.md`, Tier A):**
   - Draft a concise plan for Captain and independent Claude Science review specifying:
     - **Search upgrades:** `--known-mask` (masking confirmed/candidate inner KOIs) + a recurring-period variability stop rule (eliminating the `12.0%` 6-pass lockup measured in `HOSTS-500`), plus whether strict `SAP_QUALITY == 0` / gap-edge masking belongs at search stage or vetting/dossier stage.
     - **Lean `v2` validation gate (CW-EO-001 §10.1, AGENTS.md §1.3):** Blind `controls/benchmark_v1.json` (`>= 18/20`), masked `R1` check, and a bounded paired null false-alarm check.
     - **Updated yield-per-effort assessment (CW-EO-001 A.5):** Given `HOSTS-500`'s verified `0 / 500` result, honestly compare the expected discovery yield and compute cost of:
       - (a) Re-searching the `60` locked `HOSTS-500` hosts + expanding to the next `500–1,000` eligible Kepler hosts under `v2`; vs.
       - (b) Opening a separately preregistered **Queue C two-event pairing experiment** on the `228` archived `HOSTS-500` pairs (CW-EO-001 §5.2–5.3, where transit geometry at `300–730 d` strongly favours 2-transit over 3-transit signals).
     - Include a paste-ready **Claude Science review question**.

**Hard boundary:** No Tier B/C `v2` calibration run and no production `v2` search may launch until `KEPLER-V2-PLAN.md` is reviewed by the Captain and Claude Science.

*What would overturn this ruling (CW-EO-001 §2.2):*
- For Campaign 2: only an external RV or `EPOCH_ASTROMETRY` refit dataset that compresses $W_{95}$ below `30–60 d` with $\sum P_{\rm tr} \cdot f_{\rm cov} \ge 0.5$ would reopen photometric scaling.
- For Kepler `v2`: if the updated post-`HOSTS-500` yield analysis or Claude Science review shows that expanding 3-transit Kepler searches has lower expected yield per unit effort than a preregistered Queue C two-transit pairing experiment (or K2/TESS multi-transit track), we redirect before committing Tier B/C calibration compute.

---

## Orders to the Execution Lead

1. File this ruling in the project record (`docs/orders/CW-CR-011.md`) and mark Campaign 2 photometric scaling closed/halted (`pilot-2a.md`).
2. Land **dossier v1.2** with the 3 automated forensic checks (`SAP_QUALITY == 0`, raw `SAP` vs `PDCSAP`, `nearest_gap_d > 0.5 d`) and verify `3/3` automatic elimination on the `HOSTS-500` Tier 1 cases without harming known-planet rehearsals.
3. Draft [docs/runs/KEPLER-V2-PLAN.md](../runs/KEPLER-V2-PLAN.md) (comparing masked `v2` 3-transit expansion against a preregistered Queue C two-transit pairing track, with a paste-ready Claude Science review question) and submit to the Captain queue.

*No repository files were modified in issuing this ruling.*
