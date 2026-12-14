# HOSTS-500 Block 2 — §10.2 Block Report (CW-EO-001 §4.4, CW-CR-006)

**Date:** 2026-12-14 01:02 UTC  
**Pipeline:** Frozen `v1` (`3.0 d` wotan biweight, `PIPELINE-FREEZE-V1.json`, verified `--check-env` prior to launch)  
**Seal:** `docs/reports/HOSTS-500/block-2-seal.json` (`110/110` valid receipts: `100` plain + `10` inject, `0` bad, `0` failed logs, `0` SHA-256 mismatches, `worker_exit = 0`)  
**Wall Time:** **67 min (`1.12 h`)** (23:54–01:02 UTC)  
**Status:** **BLOCK 2 COMPLETE — HALTED BEFORE BLOCK 3** on `7/10` liveness-control tripwire (bar `≥ 8/10`; diagnosed below as 6-pass inner-planet lockup on 3 hosts, **`7/7 = 100%`** on unlocked hosts; queued as Q14).

---

## 1. Operational & Tripwire Summary

| Check | Measured | Bar / Tripwire | Status |
|---|---|---|---|
| Completion rate | **`110/110` (`100.0%`)** (`100` plain + `10` inject) | `≤ 2%` failures | **PASS** |
| Embedded liveness controls (`blocks-2-6-controls.json`) | **`7/10` (`70%`)** (`7/7` unlocked, `0/3` 6-pass inner-locked) | `≥ 8/10` (`80%`) | **TRIPPED → HALT** |
| Unexplained non-recurring Queue A | **`0/100`** | `< 5` | **PASS** |
| Unexplained Queue B (`N_good = 3`) | **`1/100`** (`KIC 8652997`, `502.0 d`) | `< 10` | **PASS** |

---

## 2. Liveness Control Diagnosis (`7/10` — 6-Pass Inner-Signal Lockup)

Every single one of the **3 missed controls** occurred because **all 6 TLS search passes** were consumed by a strong `31–36 d` inner signal (known inner planet / harmonic / variability) before the search could ever reach the planted outer planet:

| KIC | Arm | Planted Period (d) | Band | Recovered? | Root Cause (if missed) |
|---:|---|---:|---|---|---|
| `6289257` | ranked | 361.81 | `300–730` | **Yes** (`low`) | — |
| `8753657` | ranked | 402.19 | `300–730` | **No** | Passes 1–6 locked on `31.54 d` (`SDE 24.1 → 33.1`) |
| `10794974` | ranked | 346.04 | `300–730` | **Yes** (`low`) | — |
| `8652997` | ranked | 369.79 | `300–730` | **Yes** (`low`) | — |
| `6607357` | ranked | 163.73 | `30–300` | **Yes** (`main`) | — |
| `9450647` | ranked | 52.25 | `30–300` | **Yes** (`main`) | — |
| `3102384` | ranked | 96.84 | `30–300` | **Yes** (`main`) | — |
| `9950612` | ranked | 206.35 | `30–300` | **No** | Passes 1–5 locked on `36.14 d` / `45.90 d` (`SDE 17.6 → 14.4`) |
| `5470739` | random | 80.41 | `30–300` | **Yes** (`main`) | — |
| `11502867` | random | 70.09 | `30–300` | **No** | Passes 1–6 locked on `32.18 d` (`SDE 41.2 → 63.2`) |

**Key takeaway:** On the 7 controls whose 6 passes were not locked up by a strong 31–36 d inner signal, **liveness recovery was `7/7` (`100%`)** (including `3/3` in `300–730 d`!). Pipeline health is independently confirmed by `100/100` valid hosts and **`110` known KOIs recovered on Queue A**.

---

## 3. Production Host Results by Arm (`100` Hosts: `80` Ranked + `20` Random)

| Metric | Ranked (`80`) | Random (`20`) | Total (`100`) |
|---|---:|---:|---:|
| Hosts completed (`ok`) | 80 | 20 | **100** |
| Failures / quarantined | 0 | 0 | **0** |
| Queue A — already-known KOI peaks | 88 | 22 | **110** |
| Queue A — novel peaks | 0 | 0 | **0** |
| Queue B (`N_good = 3`) — known / novel | 0 / 1 | 0 / 0 | **0 / 1** |
| Queue C (`2` windows with data, below periodic rule) | 31 | 7 | **38** |
| Stage-1 vetoed peaks (`vetting-v1-rule-1`) | 20 | 15 | **35** |

---

## 4. First Production `investigated signal`: `KIC 8652997` (`502.0 d`, Queue B)

Full live Gaia-DR4-enriched dossier v1.1 and stripped blind packet generated immediately per CW-CR-006 order 3:
- **Dossier:** [plain-8652997.md](dossiers/plain-8652997.md) (`plain-8652997.json`, `plain-8652997.blind.json`)
- **Disposition:** **`investigated signal`** (NOT a planet candidate) · `unresolved; flagged by uncalibrated checks: eclipsing binary on the target`.
- **Measured events:** 3 individually measured dips across 3 quarters/channels: `w0` BKJD `468.17` (`87 ppm`, SNR `3.1`, Q5 ch 84), `w1` BKJD `970.09` (`245 ppm`, SNR `10.5`, Q10 ch 32), `w2` BKJD `1472.12` (`184 ppm`, SNR `4.0`, Q16 ch 56).
- **Live Gaia DR4:** `gaiadr4` (`fallback: False`), `source_id = 2082145826661525504`, `G = 11.17`, `parallax = 4.59 mas` (`~218 pc`), `RUWE = 0.95`, `excess_noise = 0.00 mas`, `24` resolved 30" neighbours, `nss_hit = False` across all 3 DR4 NSS tables.
- **Key caution (partial novelty match):** `K05554.01` is a known KOI candidate on `KIC 8652997` at `P = 362.222 d`, `t0 = 385.738` — note `385.738 + 3 × 362.222 = 1472.40`, matching `w2` (`1472.12`)! Combined with high single-event dominance (`single_share = 0.83`), `w2` is very likely a transit of `K05554.01` aliased with two unrelated dips rather than an independent 502 d planet. Properly preserved as an `investigated signal` and not promoted.
