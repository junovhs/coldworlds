# Captain's Ruling CW-CR-012 — Q19 (Dossier v1.2 Closeout, Track B Queue C Pilot Authorization & Track A Deferral)

**Designation:** CW-CR-012  
**Date:** 2026-12-14 UTC  
**Authority:** CW-EO-001 §§2.1, 2.2, 2.4, 5.1–5.3, 7.1–7.3, 10.1, 10.2, 10.4 and A.5; CW-CR-011  
**Provenance Disclosure (CW-EO-001 §2.4):** Issued by a fresh, read-only Project Captain review subagent (`Model: pro`, blank conversation context) after review by a fresh, read-only independent Science Reviewer subagent, per Owner directive on 2026-12-14 eliminating manual copy-paste relay for internal review gates. Owner remains final authority for public candidate claims, external announcements, and strategic overrides.  
**To:** Execution Lead  
**Status:** Issued, effective immediately

---

## Ruling on Q19: DOSSIER v1.2 CLOSED (DOWNSTREAM `HOSTS-500` ONLY); TRACK B TIER A PILOT AUTHORIZED; TRACK A (`v2`) DEFERRED

I have reviewed [KEPLER-V2-PLAN.md](../runs/KEPLER-V2-PLAN.md), [CAPTAIN-QUEUE.md (Q19)](../runs/CAPTAIN-QUEUE.md), [tier1-followup.md](../reports/HOSTS-500/tier1-followup.md), [src/dossier.py](../../src/dossier.py), [queue-c-frozen.json](../reports/CAMPAIGN-2/queue-c-frozen.json), and the independent Science review of `KEPLER-V2-PLAN.md`.

Science's independent verdict is decisive and directly confirmed by repository inspection:

1. **Track A (`~6–9.5 h` Kepler `v2` 3-transit expansion) is not justified on current yield evidence.** `HOSTS-500` ranked stars were already selected for quietest/brightest metrics (`audit.md`; `0/351` ranked, `0/440` unlocked), `CAL-30` showed `--known-mask` was net neutral overall (`236 → 237 / 290`) and net negative at `P >= 100 d`, and realistic remaining 3-transit yield across `560–1,060` hosts is `~0.1–0.7` planets (`~0.02–0.08` planets/compute-hr).
2. **Track B (Queue C duotransits, `P = 480–1,460 d`) tests the unmined two-transit regime at zero new search compute (~30–45 min Tier A)**, provided three concrete codebase/manifest defects verified in `src/dossier.py` and `queue-c-frozen.json` are repaired *before* trusting any null or yield rate.

---

### 1. Dossier v1.2 Disposition: **ACCEPTED & CLOSED (With Mandatory Pre-Null Forensics Fix)**

- **Accept and close `dossier v1.2`** (`src/dossier.py`, strictly downstream, `PIPELINE-FREEZE-V1.json` untouched) as having fulfilled CW-CR-011's `HOSTS-500` closeout verification (`3 / 3` automatic elimination of the `HOSTS-500` Tier 1 `plain` false alarms while preserving `KIC 9425139`).
- **Mandatory defect disclosure & fix required before any `CAL-V` null run:** `forensics_check(kic, dip_epochs, dur_d)` in `src/dossier.py` currently streams raw `SAP_FLUX`/`PDCSAP_FLUX` without (a) inverting flux for `kind == "reflect"` or (b) mapping `scramble_years` epochs back to original BKJD timestamps via `to_original_times` / `map_epochs`. Fix this in `src/dossier.py` and strengthen per-dip cuts for Track B (see §3.2) *before* running `CAL-V` calibration.

---

### 2. Strategic Decision (Track B vs. Track A): **RUN TRACK B TIER A PILOT FIRST; DEFER TRACK A**

- **Track A (`Kepler v2` 3-transit calibration & expansion, `~6–9.5 h` Tier B/C) is DEFERRED.** Zero `v2` calibration and zero `v2` production search compute may be expended under this ruling.
- **Track B (Preregistered Queue C Two-Event Pairing Pilot) is AUTHORIZED strictly at Tier A (`~30–45 min`)** on already-computed `HOSTS-500` and `CAL-V` products under steps 3.1 → 3.4 below.

---

### 3. Exact Authorized Scope — Track B Tier A Pilot (~30–45 min)

Execute steps **3.1 → 3.4 strictly in order**. **Do not score or inspect `HOSTS-500` `(+,+)` real pairs until Steps 3.1–3.3 are unit-tested, calibrated on `CAL-V`, and frozen with a SHA-256 hash.**

1. **Step 3.1 — Fix Queue C Extraction & Diagnose Epoch Clustering:** Preserve [queue-c-frozen.json](../reports/CAMPAIGN-2/queue-c-frozen.json) (`sha256 dd3886df…`) untouched; freeze a new versioned Track B Queue C manifest fixing fractional depth `(1.0 - peak["depth"]) * 1e6`, combining both TLS `n_transits_min=2` (`P <= 1,000 d`) AND Nuance `segments[*]["events"]` pairs (`480–1,460 d`), and diagnosing the synchronous Kepler gap/quarter-edge epoch clustering.
2. **Step 3.2 — Fix Null Forensics & Implement Full Track B Vetting Gates:** Fix `reflect` sign inversion and `scramble_years` `to_original_times` mapping in `src/dossier.py` with unit tests, and implement all Science-mandated Track B gates: `2/2` KOI/TCE/EB ephemeris non-collision, `SAP_QUALITY == 0` (`n_clean_in >= max(5, 0.5*T14/0.020434)` and `qflag_frac <= 0.35`), `gap_d > 0.5 d`, raw `SAP`/`PDCSAP` SNR & ratio `0.25–3.0×`, Skye cross-host detector-coincidence veto (`>= 3` unrelated stars within `±0.5 d`), red-noise undiluted depth match (`<= 3σ`, 10% floor), trapezoid duration match (`ratio <= 1.6`, `<= 3σ`), host-scaled stellar-density duration bounds (`0.35×` to `C_dur × T14_circ`), `R_p,lo <= 2.0 R_Jup`, and live Gaia DR4 check.
3. **Step 3.3 — `CAL-V` Null & 2-Transit Injection Calibration (Freeze Before `HOSTS-500`):** Run the exact Track B pipeline on `CAL-V` `reflect` + `scramble_years` nulls (`>= 500–1,000` each) and `CAL-V` 2-transit `MES >= 10` injections; freeze `C_pdc`, `C_dur`, and config SHA-256 before opening `HOSTS-500` pairs.
4. **Step 3.4 — Bounded `HOSTS-500` Track B Audit & `(+,-)` Polarity Control:** Run the frozen Track B pipeline on `HOSTS-500` `(+,+)` pairs and `(+,-)` polarity-mismatch controls, evaluate Kill Rules B1/B2/B3, generate Gaia-DR4 dossiers + `.blind.json` for any survivors, and submit to the Captain queue.

---

### 4. Track B Kill Rules & Master Stop Rule (Binding)

- **Kill B1 (False-Alarm / Polarity Failure):** `CAL-V` null survival rate `> 2.0%` per star (on either `reflect` or `scramble_years`) **OR** `HOSTS-500` `(+,-)` polarity-mismatch survivors `>= 50%` of `(+,+)` survivors.
- **Kill B2 (Sensitivity Failure):** `> 25%` loss (`< 75%` retention) of `CAL-V` 2-transit `MES >= 10` injections.
- **Kill B3 (Zero-Yield Failure):** `0` novel surviving `(+,+)` pairs across all `500` `HOSTS-500` hosts.
- **Master Stop Rule:** If Track B `HOSTS-500` pilot yields `0` novel surviving candidates (and optional `~0.5 h` `v2` unlock of the `60` locked `HOSTS-500` hosts also yields `0`), stop Kepler host searches permanently and pivot to **TESS multi-year separated-sector duotransits** (North CVZ / Cycles 2+4+6+8 bright stars, `Tmag < 12`).

---

### 5. Hard Boundaries

1. Zero Track A (`v2`) compute authorized; zero scaling beyond `HOSTS-500`.
2. Zero post-hoc retuning after opening `HOSTS-500` `(+,+)` / `(+,-)` outcomes.
3. Never alter `PIPELINE-FREEZE-V1.json` or `docs/reports/CAMPAIGN-2/queue-c-frozen.json`.
4. Evidentiary cap remains strictly `"investigated signal"` (`planet_candidate: False`, CW-EO-001 §7.1).

*No repository files were modified in issuing this ruling.*
