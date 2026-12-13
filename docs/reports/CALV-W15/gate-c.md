# DEC-27 Gate C: One-Shot Held-Out Evaluation of Frozen Rule RT-1 (CW-CR-003)

Produced once by `python -m src.gate_c score` on the sealed held-out half (`docs/reports/CALV-W15/hold-seal.json` + R1-W15 hold-side plain receipts, paired against CAL-V at 3.0 d) using frozen rule `/home/juno/coldworlds/docs/reports/CALV-W15/vetting-rt-rule-1.json` (`sha256 717affb997a39cbef7b84c10b9f54716610b9e0a3fda32ee583998a03cefd64e`). Pass bar frozen in [CW-CR-003](../../orders/CW-CR-003.md) before any hold receipt was opened.

**Held-Out Look Verdict: FAIL**

## 1. Frozen Pass Bar Results (CW-CR-003)

| Criterion | v1 (3.0 d) | RT + v1 th (ref) | **RT + RT-1 (Gate C)** | Frozen Bar | Status |
|---|---:|---:|---:|---:|---|
| 1. Main-list noise stars | 1 | 1 | **2** | <= 2 | PASS |
| 2. Low-list noise stars | 15 | 16 | **14** | <= 12 | FAIL |
| 3. Main-list planted recovery | 175 | 196 | **196** (+21) | >= 190 (v1 + 15) | PASS |
| 4. 300–730 d main-list planted | 11 | 11 | **11** (+0) | >= 9 (v1 - 2) | PASS |
| 5. Confirmed-planet vetting loss | 3/128 (2.34%) | — | **1/136 (0.74%)** | <= 5.0% exact | PASS |

## 2. Strict Paired Reconciliation

| Kind | CAL-V hold jobs | Paired ok both | Skipped both |
|---|---:|---:|---:|
| inject | 620 | 620 | 0 |
| reflect | 620 | 617 | 3 |
| scramble | 512 | 509 | 3 |
| plain | 185 | 185 | 0 |

Seal check (`/home/juno/coldworlds/docs/reports/CALV-W15/hold-seal.json`, sha256 `1c89bee54cda...`): 1813/1813 receipts verified, 0 missing, 0 mismatches.
Accounting problems: none. Unmeasured surviving peaks (counted as noise): 17.

## 3. Required Diagnostics (CW-CR-003 §4)

### 3.1 Planted-Planet Recovery by Period Band

| Band | Planted jobs | v1 search | v1 main | RT search | RT main | RT - v1 (main) |
|---|---:|---:|---:|---:|---:|---:|
| <300 d | 430 | 168 | 164 | 188 | 185 | +21 |
| 300-730 d | 190 | 39 | 11 | 39 | 11 | +0 |
| Total | 620 | 207 | 175 | 227 | 196 | +21 |

### 3.2 Null Survivors by Period Band (DEC-25 noise stars, mirrored removed)

| Period band | Main-list noise stars | Low-list noise stars |
|---|---:|---:|
| <300 d | 2 | 2 |
| 300-730 d | 0 | 10 |
| >730 d | 0 | 2 |

### 3.3 Null Breakdown by Family, Fisher Exact p, and Mirrored Astrophysics

| Family | Curves | Noise main stars | Noise low stars | Mirrored-only stars | Main rate | 95% upper limit |
|---|---:|---:|---:|---:|---:|---:|
| reflect | 617 | 1 | 2 | 3 | 1.62e-03 | 7.67e-03 |
| scramble | 509 | 1 | 12 | 0 | 1.96e-03 | 9.29e-03 |

Fisher exact p (reflect vs scramble main-list rate) = 1.000; adopted rate (pooled): 2/1126 = 1.78e-03 (95% upper limit 5.58e-03).
Raw noise count if DEC-25 mirrored-astrophysics reclassifications were NOT removed: **main = 5, low = 14** (reflect: main 4, low 2; scramble: main 1, low 12).
Mirrored-astrophysics peaks reclassified: 7.
Cross-family KIC overlap (same KIC as noise in both reflect and scramble): main=none, low=none.

### 3.4 Passing 1.5 d Null Transits Within One Window (1.5 d) of a Data Gap (DEC-27 Diagnostic)

- All 1.5 d null passing peaks (all periods): **235/1153 (20.4%)** transits across 117 peaks.
- RT-kept 1.5 d null passing peaks (< 300 d): **134/862 (15.5%)** transits across 33 peaks.

### 3.5 Hold-Side Known False-Positive Rejection

- RT + RT-1: **3/22 (13.6%)** rejected (main: 19, low: 0).
- v1 (3.0 d): 4/28 rejected (main: 24, low: 0).

## 4. Surviving Null Peaks (RT + RT-1)

| Family | KIC | Window | Pass | Period (d) | N_good | List | Events measured | Depth chi2_red | Class |
|---|---|---|---:|---:|---:|---|---:|---:|---|
| reflect | 4636464 | 1.5 | 1 | 32.9 | 40 | main | 41 | 0.05 | mirrored |
| reflect | 4636464 | 1.5 | 2 | 32.9 | 42 | main | 43 | 0.09 | mirrored |
| reflect | 4732446 | 3.0 | 2 | 379.0 | 3 | low | n/a | n/a | noise |
| reflect | 6542001 | 1.5 | 1 | 48.3 | 25 | main | 28 | 0.79 | mirrored |
| reflect | 7537833 | 1.5 | 6 | 260.7 | 5 | main | n/a | n/a | noise |
| reflect | 7583299 | 1.5 | 1 | 35.3 | 33 | main | 38 | 0.51 | mirrored |
| reflect | 7583299 | 1.5 | 3 | 35.3 | 33 | main | 41 | 0.75 | mirrored |
| reflect | 7583299 | 1.5 | 4 | 35.3 | 32 | main | 39 | 0.54 | mirrored |
| reflect | 7583299 | 1.5 | 6 | 35.3 | 32 | main | 40 | 0.56 | mirrored |
| reflect | 10469671 | 3.0 | 1 | 444.4 | 3 | low | n/a | n/a | noise |
| scramble | 5701820 | 1.5 | 5 | 237.5 | 3 | low | n/a | n/a | noise |
| scramble | 6423872 | 3.0 | 1 | 318.8 | 3 | low | n/a | n/a | noise |
| scramble | 6521123 | 1.5 | 3 | 30.4 | 39 | main | n/a | n/a | noise |
| scramble | 6521123 | 1.5 | 6 | 30.4 | 40 | main | n/a | n/a | noise |
| scramble | 6691035 | 3.0 | 1 | 497.8 | 3 | low | n/a | n/a | noise |
| scramble | 7098591 | 1.5 | 1 | 268.4 | 3 | low | n/a | n/a | noise |
| scramble | 7800168 | 3.0 | 1 | 577.7 | 3 | low | n/a | n/a | noise |
| scramble | 7817263 | 3.0 | 1 | 331.5 | 3 | low | n/a | n/a | noise |
| scramble | 7895206 | 3.0 | 1 | 520.0 | 3 | low | n/a | n/a | noise |
| scramble | 9935372 | 3.0 | 1 | 788.3 | 3 | low | n/a | n/a | noise |
| scramble | 10470373 | 3.0 | 1 | 366.8 | 3 | low | n/a | n/a | noise |
| scramble | 10471235 | 3.0 | 1 | 662.6 | 3 | low | n/a | n/a | noise |
| scramble | 11667032 | 3.0 | 1 | 750.1 | 3 | low | n/a | n/a | noise |
| scramble | 12317904 | 3.0 | 1 | 719.2 | 3 | low | n/a | n/a | noise |
