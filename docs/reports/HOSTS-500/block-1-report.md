# HOSTS-500 Block 1 — §10.2 Monitored Block Report (CW-EO-001 §4.4, CW-CR-005)

**Date:** 2026-12-13 23:41 UTC  
**Pipeline:** Frozen `v1` (`3.0 d` wotan biweight, `PIPELINE-FREEZE-V1.json`, verified `--check-env` prior to launch)  
**Seal:** `docs/reports/HOSTS-500/block-1-seal.json` (`55/55` valid receipts, `0` bad, `0` failed logs, `0` SHA-256 mismatches, `worker_exit = 0`)  
**Status:** **BLOCK 1 COMPLETE — HALTED BEFORE BLOCK 2** on embedded-control tripwire (`3/5` vs `≥ 4/5` bar; diagnosed below, queued as Q13 for Captain clearance).

---

## 1. Operational Summary & Tripwire Audit

| Check | Measured | Bar / Tripwire | Status |
|---|---|---|---|
| Pre-launch `pipeline_freeze verify --check-env` | `ok`, 0 problems | Exit 0 | **PASS** |
| 4-host smoke stage | `4/4` valid, `0` tracebacks (23:12 UTC) | `4/4`, `0` tracebacks | **PASS** |
| Completion rate | **`55/55` (`100.0%`)** (`50` plain + `5` inject) | `≤ 2%` failures | **PASS** |
| Wall time | **39 min (`0.65 h`)** (23:02–23:41 UTC) | `≤ 1.5 h` | **PASS** |
| Embedded controls (`block-1-controls.json`) | **`3/5` (`60%`)** | `≥ 4/5` (`80%`) | **TRIPPED → HALT** |
| Unexplained Queue A (`N_good ≥ 4`) | **3 stars** (all explained below: 1 inner-planet 3× harmonic, 2 recurring 31–33 d stellar variability) | `< 3` unexplained | **PASS** (0 unexplained) |
| Unexplained Queue B (`N_good = 3`) | **`0/50`** (expected ~0.67) | `< 6` unexplained | **PASS** |
| Unexplained `300–730 d` signals | **`0/50`** | — | **Clean** |

---

## 2. Embedded Recovery Controls (`3/5` — Root-Cause Diagnosis)

| KIC | Arm | Planted Period (d) | Band | `target_snr` (white-noise) | Depth (ppm) | Transits | Recovered? | Stage-1 Vetting |
|---:|---|---:|---|---:|---:|---:|---|---|
| `7449136` | ranked | 543.3 | `300–730` | 17.23 | 195 | 3 | **No** (pass 1 SDE 6.78) | — |
| `7762723` | ranked | 385.4 | `300–730` | 16.40 | — | — | **Yes** | `low` (Queue B) |
| `3632089` | ranked | 148.5 | `30–300` | 21.52 | — | — | **Yes** | `main` (Queue A) |
| `3442055` | ranked | 52.6 | `30–300` | 20.23 | — | — | **Yes** | `main` (Queue A) |
| `4857213` | random | 115.1 | `30–300` | 21.27 | 451 | 12 | **No** (pass 1 SDE 9.35) | — |

**Diagnosis (not a pipeline failure):**
1. The pipeline itself executed cleanly (`50/50` hosts valid, `46` known KOI signals recovered on Queue A, `0` errors).
2. Both missed controls (`KIC 7449136` at `195 ppm`, 3 transits; `KIC 4857213` at `451 ppm`, 12 transits) stopped on Pass 1 with `SDE < 12` (`6.78` and `9.35`). `src.calib_campaign.plan_injection` computes `depth` from **white-noise bin scatter** (`sigma / sqrt(n_in)`), NOT red-noise-adjusted **MES**. On hosts with stellar red noise and 3.0 d detrending erosion, a white-noise `target_snr = 17–21` injection can have actual red-noise MES well below 10—the exact same red-noise effect documented in CAL-26 / CW-CR-004.
3. **Remedy proposed for Blocks 2–6 (Q13):** Set embedded control depths from a **red-noise-calibrated MES ≥ 15** (or `2×` white-noise depth / `box_scatter` from `src.vetting_noise`) so embedded controls genuinely test pipeline liveness (`MES ≥ 10`) rather than re-measuring red-noise attenuation.

---

## 3. Production Host Results by Arm (`50` Hosts: `40` Ranked + `10` Random)

| Metric | Ranked (`40`) | Random (`10`) | Total (`50`) |
|---|---:|---:|---:|
| Hosts completed (`ok`) | 40 | 10 | **50** |
| Failures / quarantined | 0 | 0 | **0** |
| Queue A — already-known KOI peaks | 43 | 3 | **46** |
| Queue A — non-exact-match peaks (detail below) | 7 (2 stars) | 5 (1 star) | **12 (3 stars)** |
| Queue B (`N_good = 3`) — known / novel | 0 / 0 | 0 / 0 | **0 / 0** |
| Queue C (`2` windows with data, below periodic rule) | 23 | 1 | **24** |
| Stage-1 vetoed peaks (`vetting-v1-rule-1`) | 6 | 6 | **12** |

### Non-Exact-Match Queue A Signals (3 Stars — 0 Novel Planet Candidates)
1. **`KIC 5446285` (ranked, pass 1, `P = 32.862 d`, SDE `13.75`, `N_good = 37`):** Exact **`3 ×` harmonic** of confirmed inner planet `K00142.01` (`Kepler-88 b`, `P = 10.916 d`, famous TTV system), picked up under unmasked v1.
2. **`KIC 4945764` (random, passes 1, 3, 4, 5, 6, `P = 31.33 d`, SDE `12.71–13.24`, `N_good = 31–38`):** Recurring `31.3 d` stellar rotation/variability signal reappearing on 5 separate passes after masking (also `TCE 4945764-02` partial match).
3. **`KIC 8494783` (ranked, passes 1–6, `P = 33.23 d`, SDE `13.82 → 22.11`, `N_good = 39–43`):** Recurring `33.2 d` stellar variability signal reappearing on all 6 passes with monotonically rising SDE after masking (same 30–37 d spot-modulation class seen in P1-CAL).

**No novel long-period (`300–730 d`) signal or unexplained Queue A/B candidate emerged in Block 1.**

---

## 4. Parallel CW-EO-002 Workstream A Status
Completed and landed (`eef9d8543`, [workstream-a.md](../CW-EO-002/workstream-a.md)): live ESA **Gaia DR4** (`120` tables including `gaia_source`, `nss_two_body_orbit`, `nss_acceleration_astro`, `nss_masses`) verified and integrated into `dossier.py` v1.1 (3/3 live DR4 rehearsal cases succeeded, `PIPELINE-FREEZE-V1.json` untouched).

---

## 5. Next Step
Per CW-CR-005, expansion to **Blocks 2–6** is held pending Captain clearance of **Q13** in `docs/runs/CAPTAIN-QUEUE.md` (addressing the `3/5` white-noise control tripwire). Per CW-EO-002 §03, Workstream B (`docs/runs/GAIA-SCOPING.md`) is now unlocked after this Block 1 report.
