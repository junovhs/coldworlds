# CW-CR-019 Phase 3C Empirical Null & Injection Calibration Report (`TOI 2298.01`)

- **Authority:** CW-CR-019 (Q26) | **Verdict:** **CALIBRATION GATE FAILED — HALT PROMOTION PER CW-CR-019 §3**
- **Freeze:** `docs\reports\PHASE-3C\freeze-v1.json` (SHA-256 `db62309f8d525168d591b4b2d714e09ecbe15785059d7127009afaf44dc9471c`)
- **Run:** `2026-12-15T00:48:24Z` → `2026-12-15T00:49:40Z` (`76.19 s`, `508/508` hosts valid, `0` errors)

## Binding Gate Results

| Calibration Gate | Pre-Registered Bar | Measured Result | Verdict |
|---|---|---|---|
| **Empirical Nulls (Inverted `-1`)** | `0 / 508` (`E[N_FA]_95 <= 0.10`) | **`18 / 508`** (`p_95 = 5.209%`, `E[N_FA]_95 = 0.8335`) | **FAIL** |
| **High-SNR Injections (`>=12`)** | `>= 90.0%` | **`318 / 350 (90.9%)`** | **PASS** |
| **Near-Threshold Injections (`8–12`)** | `>= 70.0%` | **`127 / 150 (84.7%)`** | **PASS** |

*(Unvetted positive `+1` comparison on the same `508` independent non-TOI stars: `12 / 508` hosts, which includes any uncatalogued EBs or planets.)*
