# Phase 3D Stage 1 — Exposure- & Template-Matched SPOC Calibration Report (`CW-CR-022`)

- **Freeze SHA-256:** `f34ced3a10c356c7e8eb7b2c5f1ddb25b3e149f21a509d1064573465adf48181` | **Elapsed:** `662.84 s` (`11.05 min`, Tier A)
- **Stage 1 Overall Verdict:** **`FAIL — HALTED BEFORE SCIENCE FITS`**

## Binding Stage 1 Acceptance Table (`CW-CR-022 §3`)

| Metric | Required | Measured | Status |
|---|---:|---:|---|
| Independent completed null hosts | `600/600` | `600/600` | PASS |
| Null SPOC host-sectors (exact window match) | `3867` | `3867` | PASS |
| Surviving null hosts (end-to-end LC+TPF+CM) | **`0/600`** | **`5/600`** (`E[N_FA]_95 = 0.24418`) | **FAIL** |
| Completed stratified injections | `600/600` | `600/600` | PASS |
| High-SNR (`>=12`) recovery | `>=90.0%` | `277/400 (69.2%)` | FAIL |
| Mid-SNR (`8–<12`) recovery | `>=70.0%` | `93/200 (46.5%)` | FAIL |
| Unresolved processing failures | `0` | `0` | PASS |

## Injection Recovery by Duration Stratum (`10–20 h` Reported Separately)

- **`< 5 h`:** `125/200 (62.5%)`
- **`5–10 h`:** `124/200 (62.0%)`
- **`10–20 h` (separate report):** `121/200 (60.5%)` — High-SNR: `96/133 (72.2%)`, Mid-SNR: `25/67 (37.3%)`

- **Light-curve triggers vetted end-to-end with SPOC `_tp.fits` + 30-star common-mode:** `25` triggers across `15` null hosts -> **`5` surviving hosts**.
