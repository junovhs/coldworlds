# HOSTS-500 Block 3 — §10.2 Block Report (CW-EO-001 §4.4, CW-CR-007)

**Date:** 2026-12-14 02:31 UTC  
**Pipeline:** Frozen `v1` (`3.0 d` wotan biweight, `PIPELINE-FREEZE-V1.json`, verified `--check-env` prior to launch)  
**Seal:** `docs/reports/HOSTS-500/block-3-seal.json` (`110/110` valid receipts: `100` plain + `10` inject, `0` bad, `0` failed logs, `0` SHA-256 mismatches, `worker_exit = 0`)  
**Wall Time:** **59 min (`0.98 h`)** (01:32–02:31 UTC)  
**Cumulative Progress:** **`250/500` production hosts searched** (`0` failures across Blocks 1–3)  
**Status:** **BLOCK 3 COMPLETE — HALTED BEFORE BLOCK 4** on `7/10` liveness controls (bar `≥ 8/10`; diagnosed below, queued as Q15).

---

## 1. Operational & Tripwire Summary

| Check | Measured | Bar / Tripwire | Status |
|---|---|---|---|
| Completion rate | **`110/110` (`100.0%`)** (`100` plain + `10` inject) | `≤ 2%` failures | **PASS** |
| Embedded liveness controls (`--known-mask` on `inject` only) | **`7/10` (`70%`)** (`0` locked, `3` shallow under wotan 3.0 d) | `≥ 8/10` (`80%`) | **TRIPPED → HALT** |
| Unexplained non-recurring Queue A | **`1/100`** (`KIC 6946681`, `37.6 d` — Gaia DR4 binary NSS hit!) | `< 5` | **PASS** |
| Unexplained Queue B (`N_good = 3`) | **`5/100`** (all 5 dossiers built below) | `< 10` | **PASS** |

---

## 2. Liveness Control Diagnosis (`7/10` — DR25 CDPP vs Wotan 3.0 d Noise Floor)

With `--known-mask` enabled on the synthetic `inject` controls, **zero controls suffered 6-pass lockup (`0/10` locked)**. The 3 missed controls (`KIC 7269493` at `358 ppm`, `KIC 9885417` at `274 ppm`, `KIC 7287995` at `756 ppm`) stopped at `SDE = 8.9–10.9` because **DR25 `rrmscdpp12p0`** is measured after NASA's 2-day multiscale MAP detrending, which is ~2× quieter than **wotan 3.0 d biweight** on active hosts—so `18 × CDPP12` gave an effective wotan-3.0 d MES of ~8–11 (`7/10` = `70%`, right at the detection knee). Meanwhile, `100/100` production hosts completed cleanly and recovered **`76` known KOI Queue A signals** (`65` ranked + `11` random).

**Remedy proposed for Blocks 4–6 (Q15):** Plant unambiguous Saturn/Jupiter-size liveness controls (**`2,000 ppm`**, `R_p/R_* ≈ 0.045`, `MES ~ 30–80`) in Blocks 4–6 so liveness controls cleanly test whether the pipeline is awake rather than sitting on the wotan-3.0 d red-noise knee.

---

## 3. Six Novel Non-Recurring Signals — Live Gaia DR4 + Pixel Dossiers v1.1

Every novel non-recurring Queue A/B survivor from Block 3 received a live **Gaia DR4 + pixel dossier v1.1** and stripped `.blind.json` packet immediately (`docs/reports/HOSTS-500/dossiers/`):

| KIC | Arm | Period (d) | Queue | Measured dips | `single_share` | Gaia DR4 (`RUWE`, `NSS`) | Dossier Class & Key Finding |
|---:|---|---:|---|---:|---:|---|---|
| **[`8616637`](dossiers/plain-8616637.md)** | random | **401.6** | B | **3** (w1 gap) | 0.68 | `gaiadr4` (`1.01`, `nss=False`) | **`investigated signal`** — **Most interesting signal so far:** 3 strong dips (`948 / 1125 / 702 ppm`, SNR `8.9 / 9.8 / 4.0`, `15.4 h`, flat-bottomed `+26.2`, clean Gaia DR4); caveats: `401.6 d` in Kepler-year zone, odd/even `4.1σ`, 2-quarter DIO unmeasurable. Needs VET-27 & blind review. |
| [`6946681`](dossiers/plain-6946681.md) | ranked | 37.6 | A | 4 (of 39 + 2 bright.) | 0.32 | `gaiadr4` (**`nss=True`**) | **`investigated signal`** — **Live Gaia DR4 NSS hit!** Wide stellar binary (`P = 2,742 ± 431 d`, `e = 0.61`, `m1 = 1.62 Msun`, `m2 = 0.22–2.04 Msun`); sparse 4/39 dips + 2 brightenings point to binary/stellar activity. |
| [`7106173`](dossiers/plain-7106173.md) | ranked | 280.2 | B | 3 (+1 weak) | 0.76 | `gaiadr4` (`0.99`, `nss=False`) | **`investigated signal`** (`novelty: new`) — Very long `29.0 h` duration, `w3` weak (`SNR 0.9`), `ln B = -13.8` disfavoured; likely noise/variability. |
| [`7429287`](dossiers/plain-7429287.md) | ranked | 265.6 | B | 3 | 0.78 | `gaiadr4` (`1.04`, `nss=False`) | **`investigated signal`** — Near `3×` of known candidate `K04260.04` (`84.8 d`), high `single_share = 0.78`. |
| [`7273277`](dossiers/plain-7273277.md) | ranked | 363.3 | A→B | 1 | 0.64 | `gaiadr4` (`nss=False`) | **`search signal` (eliminated)** — `not a planet: noise or a single excursion` (only 1 measured dip). |
| [`9761615`](dossiers/plain-9761615.md) | random | 369.9 | A→B | 1 | 0.81 | `gaiadr4` (`0.98`, `nss=False`) | **`search signal` (eliminated)** — `not a planet: noise or a single excursion` (only 1 measured dip). |

**None of the six is called a planet candidate** (CW-EO-001 §7.1); `KIC 8616637` (`401.6 d`) is preserved with its stripped `.blind.json` packet for follow-up once the 500-host campaign finishes.
