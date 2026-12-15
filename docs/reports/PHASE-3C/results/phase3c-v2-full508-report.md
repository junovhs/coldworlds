# CW-CR-019 Phase 3C Empirical Null & Injection Calibration Report (`TOI 2298.01`)

- **Authority:** CW-CR-019 (Q26) | **Verdict:** **CALIBRATION GATE FAILED — HALT PROMOTION PER CW-CR-019 §3**
- **Freeze:** `docs\reports\PHASE-3C\freeze-v2-holdout.json` (SHA-256 `6733b054fd1e8aa61b3bfe3d59cfed849b471b72f6466360f3647e364a498e24`)
- **Run:** `2026-12-15T00:53:59Z` → `2026-12-15T00:55:15Z` (`75.83 s`, `508/508` hosts valid, `0` errors)

## Binding Gate Results

| Calibration Gate | Pre-Registered Bar | Measured Result | Verdict |
|---|---|---|---|
| **Empirical Nulls (Inverted `-1`)** | `0 / 508` (`E[N_FA]_95 <= 0.10`) | **`0 / 508`** (`p_95 = 0.588%`, `E[N_FA]_95 = 0.0941`) | **PASS** |
| **High-SNR Injections (`>=12`)** | `>= 90.0%` | **`237 / 350 (67.7%)`** | **FAIL** |
| **Near-Threshold Injections (`8–12`)** | `>= 70.0%` | **`56 / 150 (37.3%)`** | **FAIL** |

*(Unvetted positive `+1` comparison on the same `508` independent non-TOI stars: `0 / 508` hosts, which includes any uncatalogued EBs or planets.)*
