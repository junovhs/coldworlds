# HOSTS-500 Consolidated 500-Host Kepler Discovery Campaign Report

**Campaign:** `HOSTS-500` (First 500-Host Kepler Planet-Host Discovery Campaign)  
**Date:** 2026-12-14 UTC  
**Authority:** [CW-EO-001](../../orders/CW-EO-001.md) §§4.4, 7.1, 10.2 and A.4–A.5; [CW-CR-004](../../orders/CW-CR-004.md); [CW-CR-005](../../orders/CW-CR-005.md); [CW-CR-006](../../orders/CW-CR-006.md); [CW-CR-007](../../orders/CW-CR-007.md); [CW-CR-008](../../orders/CW-CR-008.md); [CW-EO-002](../../orders/CW-EO-002.md)  
**Pipeline:** Frozen `v1` (`3.0 d` wotan biweight, 6-pass TLS, DEC-14 consistency rule, `vetting-v1-rule-1.json`, [PIPELINE-FREEZE-V1.json](../../orders/PIPELINE-FREEZE-V1.json)) — **100% unchanged on all 500 production `plain` searches.**

---

## 1. Executive Summary

- **Completion & Integrity:** **`500 / 500` production hosts (`550 / 550` total jobs including 50 embedded liveness controls)** completed across 6 sealed blocks with **`0` failures**, **`0` quarantined stars**, **`0` SHA-256 mismatches**, and **`5.30 hours`** total wall time (`317.9 min` across 16 workers).
- **Known-Planet Recovery:** Re-found **`480` known KOI Queue A signals** (`396` ranked + `84` random) and **`2` known KOI Queue B signals** (`1` ranked + `1` random), plus archived **`228` two-event Queue C pairs** (`190` ranked + `38` random).
- **Unexplained Signals & Noise Consistency:** Across all 500 hosts, only **`12` non-recurring unexplained signals** surfaced (`2` Queue A, `10` Queue B).
  - Queue A unexplained rate: **`0 / 500`** after accounting for 1 known `3×` harmonic (`Kepler-88 b`) and 1 live **Gaia DR4 NSS wide stellar binary** (`KIC 6946681`), consistent with Gate C's `0.09%` held-out expectation.
  - Queue B unexplained rate: **`10 / 500` (`2.00%`)**, fully consistent with Gate C's `1.33%` held-out expectation (`6.7` expected; Poisson 95% interval `3–13`).
- **Live Gaia DR4 + Pixel Dossiers:** Every single non-harmonic unexplained signal (`11 / 11`) received a full **Gaia DR4 + pixel v1.1 dossier** and stripped `.blind.json` packet. **Zero** signals are promoted to `"planet candidate"` here (CW-EO-001 §7.1 requires Owner L13 blind second review, a checkable timestamped prediction, and Owner approval).
- **Top 3 Standout Signals for Follow-Up & Blind Review:** **`KIC 8616637`** (`401.6 d`, Block 3, random arm), **`KIC 8094120`** (`523.8 d`, Block 4, ranked arm), and **`KIC 8073705`** (`486.5 d`, Block 5, ranked arm). Each has 3 individually measured long-period dips and clean live Gaia DR4 astrometry (`RUWE = 1.01–1.07`, `nss_hit = False`), alongside specific caveats documented in §4.
- **6-Pass Inner-Signal Lockup Census (CW-CR-007):** **`92 / 500` (`18.4%`)** of production hosts exhausted all 6 TLS passes, and **`60 / 500` (`12.0%`)** exhausted all 6 passes without ever reaching the `300–730 d` band (`50 / 500 = 10.0%` spent all 6 passes strictly below `50 d`).

---

## 2. Full 500-Host Accounting (By Block and By Arm)

### 2.1 Per-Block Summary

| Block | Hosts (R+Rnd) | Seal (`valid/jobs`) | Wall Time | Liveness Controls | Known KOIs (Q-A / Q-B) | Unexplained Q-A (non-rec) | Unexplained Q-B | Q-C Pairs | Stage-1 Vetoed | Seal Receipt |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---|
| 1 | 50 (40+10) | `55 / 55` | 39.2 min | `3/5` *(white-noise)* | 46 / 0 | 1 (`5446285`, 3× K00142.01) | 0 | 24 | 12 | [block-1-seal.json](block-1-seal.json) |
| 2 | 100 (80+20) | `110 / 110` | 67.3 min | `7/10` *(7/7 unlocked)* | 110 / 0 | 0 | 1 (`8652997`) | 38 | 35 | [block-2-seal.json](block-2-seal.json) |
| 3 | 100 (80+20) | `110 / 110` | 59.3 min | `7/10` *(0 locked, CDPP12)* | 76 / 0 | 1 (`6946681`, Gaia DR4 binary) | 5 (`7106173`, `7273277`, `7429287`, `8616637`, `9761615`) | 51 | 11 | [block-3-seal.json](block-3-seal.json) |
| 4 | 100 (80+20) | `110 / 110` | 64.1 min | `10/10` *(2,000 ppm)* | 101 / 0 | 0 | 1 (`8094120`) | 48 | 9 | [block-4-seal.json](block-4-seal.json) |
| 5 | 100 (80+20) | `110 / 110` | 57.2 min | `8/10` *(2,000 ppm)* | 104 / 1 | 0 | 2 (`8073705`, `10394802`) | 39 | 12 | [block-5-seal.json](block-5-seal.json) |
| 6 | 50 (40+10) | `55 / 55` | 30.8 min | `5/5` *(2,000 ppm)* | 43 / 1 | 0 | 1 (`3229028`) | 28 | 14 | [block-6-seal.json](block-6-seal.json) |
| **Total** | **500 (400+100)** | **`550 / 550`** | **317.9 min (5.30 h)** | **40 / 50** *(23/25 in B4–6)* | **480 / 2** | **2** *(both explained)* | **10** | **228** | **93** | — |

### 2.2 Breakdown by Selection Arm (`400` Ranked vs `100` Random; No Arm-Driven Revision)

| Metric | Ranked Arm (`N = 400`) | Random Arm (`N = 100`) | Combined (`N = 500`) |
|---|---:|---:|---:|
| Completed valid (`ok`) | `400 / 400` (`100%`) | `100 / 100` (`100%`) | `500 / 500` (`100%`) |
| Known KOI Queue A peaks | `396` (`0.99 / star`) | `84` (`0.84 / star`) | `480` (`0.96 / star`) |
| Known KOI Queue B peaks | `1` | `1` | `2` |
| Non-recurring unexplained Queue A | `2` *(both explained)* | `0` | `2` |
| Unexplained Queue B signals | `7` (`1.75%`) | `3` (`3.00%`) | `10` (`2.00%`) |
| Two-event Queue C pairs | `190` (`0.48 / star`) | `38` (`0.38 / star`) | `228` (`0.46 / star`) |
| Stage-1 vetoed peaks | `62` | `31` | `93` |

---

## 3. Mandatory Disclosures & Liveness-Control Progression

1. **Liveness Controls ≠ Survey Completeness (CW-CR-006 / CW-CR-007 / CW-CR-008):**
   - **Block 1 (`3/5`):** Used `plan_injection`'s white-noise bin-scatter scaling; 2 red-noise hosts fell below detection (`195 ppm`, `451 ppm`), triggering a clean halt and diagnosis ([block-1-report.md](block-1-report.md)).
   - **Block 2 (`7/10`):** Upgraded to DR25 `rrmscdpp12p0` `MES = 18` ([blocks-2-6-controls.json](blocks-2-6-controls.json)); `7/7` (`100%`) unlocked controls recovered while `3/10` locked up on `31–36 d` inner signals ([block-2-report.md](block-2-report.md)).
   - **Block 3 (`7/10`):** Added `--known-mask controls/novelty/catalog.json` on synthetic `inject` jobs only (`0/10` locked); 3 shallow `274–756 ppm` controls sat on the wotan-3.0 d noise knee ([block-3-report.md](block-3-report.md)).
   - **Blocks 4–6 (`10/10`, `8/10`, `5/5` = `23/25 = 92%`):** Upgraded synthetic `inject` controls only to unambiguous `2,000 ppm` (`R_p/R_* ≈ 0.045`) with `--known-mask` ([blocks-4-6-controls.json](blocks-4-6-controls.json), `sha256 9a41ab66…`), passing all 3 blocks cleanly without a single pause.
   - **Survey sensitivity** remains the frozen Gate C held-out `v1` curve: `175/620` main-list planted recovery (`164/430` `< 300 d`, `11/190` `300–730 d`), `1/1,126` (`8.88e-4`) main-list noise, `15/1,126` (`1.33%`) low-list noise, `3/128` (`2.34%`) confirmed-planet vetting loss.
2. **Missed-R1 Disclosure (CW-CR-004):** `v1` recovered `236/290` (`81.4%` vs `85% = 247/290`; `11/17 = 64.7%` at `300–730 d`), with misses driven by red-noise stars (`CAL-26`). Any narrower low-beta reading remains post hoc (`DEC-27`).
3. **No Catalogue-Purity or Occurrence-Rate Claims (CW-EO-001 §9.1 / DEC-29 / DEC-30):** All outputs are individual investigated signals judged on their own evidence.

---

## 4. 6-Pass Inner-Signal Lockup Census Across All 500 Hosts (CW-CR-007)

Per CW-CR-007 §3.2, we measured how many of the `500` untouched production `plain` hosts exhausted all 6 TLS passes before reaching long periods:

| Lockup Metric (Untouched `v1` `plain` Searches) | Ranked (`N = 400`) | Random (`N = 100`) | Combined (`N = 500`) |
|---|---:|---:|---:|
| Exhausted all 6 TLS passes (`n_passes == 6`) | `74` (`18.50%`) | `18` (`18.00%`) | **`92` (`18.40%`)** |
| Exhausted all 6 passes **without ever reaching `300–730 d`** | `49` (`12.25%`) | `11` (`11.00%`) | **`60` (`12.00%`)** |
| All 6 passes strictly **`< 100 d`** | `47` (`11.75%`) | `11` (`11.00%`) | **`58` (`11.60%`)** |
| All 6 passes strictly **`< 50 d`** | `39` (`9.75%`) | `11` (`11.00%`) | **`50` (`10.00%`)** |

**Key empirical takeaway for CW-EO-001 A.5:** Exactly **12.0% (`60/500`)** of Kepler planet hosts were effectively unsearched in ColdWorlds' primary `300–730 d` discovery band under unmasked `v1`, because inner KOIs or recurring `< 50 d` stellar variability consumed all 6 passes. A future `v2` re-search adding `--known-mask` (for confirmed/candidate inner KOIs) and a recurring-period variability stop rule would immediately recover `~60` unsearched hosts in this 500-star sample alone (and `~400` hosts across the full 3,278-host pool), subject to a proper `v2` calibration gate.

---

## 5. Ranked Triage of All 12 Non-Recurring Unexplained Signals

Every non-harmonic signal (`11 / 11`) has a live **Gaia DR4 + pixel v1.1 dossier** and stripped `.blind.json` packet under `docs/reports/HOSTS-500/dossiers/`.

### Tier 1 — Priority for Deep Follow-Up & Owner L13 Blind Second Review (3 Signals)

| Rank | KIC | Block / Arm | Period (d) | Queue / SDE | Measured Dips | Depths (ppm) / SNRs | Live Gaia DR4 (`gaiadr4`) | Key Strengths & Caveats | Dossier |
|---:|---:|---|---:|---|---|---|---:|---|---|
| **1** | **8616637** | B3 / random | **401.6** | B / 14.3 | `3 / 4` (`w1` gap) | `948 / 1125 / 702` (`8.9 / 9.8 / 4.0`) | `G=14.47`, `RUWE=1.01`, `nss=False`, `9` nbrs | **Strongest flat-bottomed dips** (`15.4 h`, `dchi2_v=+26.2`, positive = flat-bottomed), clean Gaia DR4. **Caveats:** Kepler-year zone (`401.6 d`), `w2`/`w3` both Ch 42, `odd/even=4.13σ`, `sec SNR=3.55`, 2-Q DIO unmeasurable. | [plain-8616637.md](dossiers/plain-8616637.md) |
| **2** | **8094120** | B4 / ranked | **523.8** | B / 15.7 | `3 / 3` | `241 / 154 / 202` (`6.4 / 7.5 / 3.8`) | `G=13.58`, `RUWE=1.04`, `nss=False`, `13` nbrs | **Cleanly away from Kepler year**, flat-bottomed (`dchi2_v=+13.98`), consistent small-planet depths (`17.0 h`, `odd/even=1.36σ`), multi-channel (Ch 44/42/44), clean Gaia DR4. **Caveats:** `sec SNR=5.06` (`0.48×` primary), 1-Q DIO unmeasurable. | [plain-8094120.md](dossiers/plain-8094120.md) |
| **3** | **8073705** | B5 / ranked | **486.5** | B / 13.9 | `3 / 3` | `69 / 131 / 272` (`3.4 / 4.9 / 17.4`) | `G=12.43`, `RUWE=1.07`, `nss=False`, `4` nbrs | **Away from Kepler year**, flat-bottomed (`dchi2_v=+8.56`), 3-quarter pixel DIO disfavours blend (`0.65σ`), `odd/even=0.12σ`, multi-channel (Ch 56/84/32), clean Gaia DR4. **Caveats:** `single_share=0.83` (dominated by `w2`), `33.1 h` duration, `sec SNR=5.42` (`0.52×`). | [plain-8073705.md](dossiers/plain-8073705.md) |

### Tier 2 — Low Priority / Likely Contaminated (3 Signals)

| KIC | Block / Arm | Period (d) | Queue / SDE | Summary & Reason for Low Priority | Dossier |
|---:|---|---:|---|---|---|
| **8652997** | B2 / ranked | 502.0 | B / 14.5 | Clean Gaia DR4 (`G=11.17`, `RUWE=0.95`, `nss=False`), 3 dips, but `w2` (`BKJD 1472.12`) collides with known `K05554.01` (`362.22 d`, `1472.40`) and `single_share=0.83`. | [plain-8652997.md](dossiers/plain-8652997.md) |
| **7429287** | B3 / ranked | 265.6 | B / 12.6 | Near `3×` harmonic of known `K04260.04` (`88.65 d`); `5/5` weak/noisy dips (`129–209 ppm`), Gaia DR4 clean (`RUWE=0.98`). | [plain-7429287.md](dossiers/plain-7429287.md) |
| **7106173** | B3 / random | 280.2 | B / 12.2 | `29.2 h` duration, `ln B = -13.8` vs no-transit model, `24` neighbours within `30"`, Gaia DR4 `RUWE=0.97`. | [plain-7106173.md](dossiers/plain-7106173.md) |

### Tier 3 — Explained or Eliminated by Dossier / Live Gaia DR4 (6 Signals)

| KIC | Block / Arm | Period (d) | Queue | Disposition / Elimination Reason | Dossier |
|---:|---|---:|---|---|---|
| **6946681** | B3 / ranked | 37.6 | A | **Live Gaia DR4 NSS wide stellar binary** (`gaiadr4.nss_two_body_orbit` + `nss_masses`: `P = 2,742 ± 431 d`, `e = 0.61`, `m1 = 1.62 Msun`, `m2 = 0.22–2.04 Msun`) + sparse `4/39` dips & `2` brightenings. | [plain-6946681.md](dossiers/plain-6946681.md) |
| **5446285** | B1 / ranked | 32.9 | A | Exact `3×` harmonic of confirmed `Kepler-88 b` (`K00142.01`, `10.95 d`). | [block-1-report.md](block-1-report.md) |
| **10394802** | B5 / ranked | 457.3 | B | `not a planet`: `w0` is a `-9,007 ppm` (`-43σ`) brightening, `w1` weak (`0.8σ`), only 2 dips. | [plain-10394802.md](dossiers/plain-10394802.md) |
| **3229028** | B6 / ranked | 523.0 | B | `not a planet` at `523 d`: `w1` is weak (`2.2σ`), only 2 measured dips (`w0`, `w2` `1,046 d` apart on Ch 29; retained as two-dip pair). | [plain-3229028.md](dossiers/plain-3229028.md) |
| **7273277** | B3 / ranked | 363.3 | B | `not a planet`: `1` measured dip (`w2`), `1` brightening, Kepler-year alias. | [plain-7273277.md](dossiers/plain-7273277.md) |
| **9761615** | B3 / random | 369.9 | B | `not a planet`: `1` measured dip (`w0`), `2` weak, Kepler-year alias. | [plain-9761615.md](dossiers/plain-9761615.md) |

---

## 6. Campaign 2 Scoping — Joint Gaia DR4 + Photometry (CW-EO-002 Workstream B)

Per CW-EO-002 §03 and CW-CR-008 Order 3, **Workstream B is complete** and filed at [docs/runs/GAIA-SCOPING.md](../../runs/GAIA-SCOPING.md), grounded in live `gaiadr4` TAP queries (`5,901,111` `nss_two_body_orbit`, `3,365,947` `nss_acceleration_astro`, `4,323,300` `nss_masses`, `1,949` substellar `m2_lower < 0.03, m2_upper < 0.08`). It is ready for Captain and independent Science review before any Campaign 2 target-list freeze or production run.
