# 500-Host Selection v1 — Frozen Roster, Blocks, and Mandatory Audit (L7)

- **Schema:** `coldworlds.host-selection.v1`
- **Committed seed:** `CW-HOSTS500-v0-2026-12-13` (unchanged from v0/v1, CW-CR-002 / DEC-33)
- **Inputs SHA-256:** `836f3b1de2a3b1a995e6bb4de8b14358d95f637253926588ba20ced07929815c`
- **Counts:** parent = **3521**, rejected = **243**, eligible = **3278**, ranked arm = **400**, random arm = **100**, shortfall = `0`.

## 1. Production Block Order

| Block | Ranked | Random | Total |
|---:|---:|---:|---:|
| 1 | 40 | 10 | 50 |
| 2 | 80 | 20 | 100 |
| 3 | 80 | 20 | 100 |
| 4 | 80 | 20 | 100 |
| 5 | 80 | 20 | 100 |
| 6 | 40 | 10 | 50 |

## 2. Concentration Diagnostic (Tie-Aware)

Independent 400-star overlap reference: `0.1259`.

| Component | Seeded overlap | Expected | Min | Max | Boundary tie | Level (on max) |
|---|---:|---:|---:|---:|---:|---|
| `cdpp_long_ppm` | 0.693 | 0.693 | 0.693 | 0.693 | 1 | **investigate** |
| `kepler_window3` | 0.743 | 0.728 | 0.630 | 0.887 | 338 | **strong objection** |
| `multiplicity` | 0.210 | 0.216 | 0.115 | 0.310 | 401 | **acceptable** |
| `tess_followup` | 0.495 | 0.497 | 0.480 | 0.715 | 2872 | **investigate** |

## 3. Leave-One-Component-Out & Joint Brightness Check

| Removed component | Fraction replaced | Flagged (> 0.40) |
|---|---:|---|
| `cdpp_long_ppm` | 0.225 | `False` |
| `kepler_window3` | 0.415 | `True` |
| `multiplicity` | 0.077 | `False` |
| `tess_followup` | 0.058 | `False` |

- **Joint CDPP + TESS overlap with ranked arm:** `0.733`
- **Spearman rank correlations:** {'cdpp_long_ppm~kepler_window3': -0.3874, 'cdpp_long_ppm~tess_followup': -0.3627, 'kepler_window3~tess_followup': 0.2563, 'multiplicity~cdpp_long_ppm': -0.0699, 'multiplicity~kepler_window3': 0.0281, 'multiplicity~tess_followup': 0.0359}

## 4. Missingness & Review Triggers

- **Review triggers:** ['tess_followup: ranked-arm missingness 0.052 vs pool 0.021']
- `eligible` rates: {'cdpp_long_ppm': 0.0, 'kepler_window3': 0.0, 'multiplicity': 0.0, 'tess_followup': 0.021049}
- `ranking_pool` rates: {'cdpp_long_ppm': 0.0, 'kepler_window3': 0.0, 'multiplicity': 0.0, 'tess_followup': 0.021082}
- `ranked` rates: {'cdpp_long_ppm': 0.0, 'kepler_window3': 0.0, 'multiplicity': 0.0, 'tess_followup': 0.0525}
- `random` rates: {'cdpp_long_ppm': 0.0, 'kepler_window3': 0.0, 'multiplicity': 0.0, 'tess_followup': 0.02}

## 5. Category Enrichment (Ranked Arm vs Ranking Pool)

### `detector_history`
| Category | Pool count | Ranked count | Enrichment ratio |
|---|---:|---:|---:|
| `none` | 3171 | 398 | 1.00x |
| `p1_cal` | 7 | 2 | 2.27x |

### `exposure_class`
| Category | Pool count | Ranked count | Enrichment ratio |
|---|---:|---:|---:|
| `documented` | 7 | 2 | 2.27x |
| `probable` | 1084 | 144 | 1.06x |
| `unlikely` | 2087 | 254 | 0.97x |

### `multiplicity`
| Category | Pool count | Ranked count | Enrichment ratio |
|---|---:|---:|---:|
| `1` | 2584 | 276 | 0.85x |
| `2` | 401 | 78 | 1.55x |
| `3` | 193 | 46 | 1.89x |

## 6. Descriptive Quantiles (p10 / p50 / p90)

### Group: `eligible`
| Metric | n | missing | p10 | p50 | p90 |
|---|---:|---:|---:|---:|---:|
| `cdpp_long_ppm` | 3278 | 0 | 40.22 | 96.48 | 194.5 |
| `kepler_window3` | 3278 | 0 | 0.4042 | 0.651 | 0.661 |
| `kepmag` | 3278 | 0 | 12.6 | 14.63 | 15.71 |
| `radius` | 3278 | 0 | 0.702 | 0.986 | 1.963 |
| `tess_followup` | 3209 | 69 | 0 | 0 | 0 |
| `window_300_450` | 3278 | 0 | 0.6539 | 0.9336 | 0.9379 |
| `window_450_600` | 3278 | 0 | 0.2595 | 0.6006 | 0.6211 |
| `window_600_730` | 3278 | 0 | 0.03958 | 0.15 | 0.1567 |

### Group: `ranked`
| Metric | n | missing | p10 | p50 | p90 |
|---|---:|---:|---:|---:|---:|
| `cdpp_long_ppm` | 400 | 0 | 23.25 | 37.74 | 59.38 |
| `kepler_window3` | 400 | 0 | 0.661 | 0.661 | 0.6611 |
| `kepmag` | 400 | 0 | 11.14 | 12.64 | 13.44 |
| `radius` | 400 | 0 | 0.876 | 1.333 | 2.609 |
| `tess_followup` | 379 | 21 | 0 | 0 | 0.5458 |
| `window_300_450` | 400 | 0 | 0.9379 | 0.9382 | 0.9382 |
| `window_450_600` | 400 | 0 | 0.6208 | 0.6211 | 0.6211 |
| `window_600_730` | 400 | 0 | 0.1567 | 0.1567 | 0.1567 |

### Group: `random`
| Metric | n | missing | p10 | p50 | p90 |
|---|---:|---:|---:|---:|---:|
| `cdpp_long_ppm` | 100 | 0 | 56.06 | 106.2 | 207.8 |
| `kepler_window3` | 100 | 0 | 0.4042 | 0.651 | 0.661 |
| `kepmag` | 100 | 0 | 13 | 14.84 | 15.85 |
| `radius` | 100 | 0 | 0.708 | 0.993 | 2.241 |
| `tess_followup` | 98 | 2 | 0 | 0 | 0 |
| `window_300_450` | 100 | 0 | 0.6539 | 0.9336 | 0.9379 |
| `window_450_600` | 100 | 0 | 0.2595 | 0.6006 | 0.6208 |
| `window_600_730` | 100 | 0 | 0.003333 | 0.15 | 0.1567 |

