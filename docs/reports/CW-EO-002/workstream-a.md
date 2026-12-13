# CW-EO-002 Workstream A — Live Gaia DR4 TAP Verification & Dossier v1.1 Rehearsal

**Date:** 2026-12-13 UTC  
**Authority:** [CW-EO-002](../../orders/CW-EO-002.md) §02 (strictly downstream; `PIPELINE-FREEZE-V1.json` untouched)

## 1. Live ESA Gaia TAP Schema Verification (`gaia-tap-schema.json`)
- **Endpoint:** `https://gea.esac.esa.int/tap-server/tap/sync`
- **`gaiadr4` live tables:** **120 tables** available, including:
  - `gaiadr4.gaia_source` (note: `astrometric_excess_noise_sig` was removed in DR4; `astrometric_excess_noise` and `ruwe` are present)
  - NSS tables: `gaiadr4.nss_two_body_orbit` (114 cols), `gaiadr4.nss_acceleration_astro`, `gaiadr4.nss_masses` (17 cols), `gaiadr4.nss_multiple_orbits`, `gaiadr4.nss_multiplicity`, `gaiadr4.nss_resolved_pair`, `gaiadr4.nss_non_linear_spectro`, `gaiadr4.nss_vim_fl` (plus `_supp` tables)
  - Epoch / astrometry tables: `gaiadr4.all_source_astrometry`, `gaiadr4.bright_source_astrometry`, `gaiadr4.ap_rvs_epoch`, `gaiadr4.ap_xp_epoch`, `gaiadr4.astrometric_satellite_detections`
- **`gaiadr3` fallback:** 91 tables available (`gaiadr3.gaia_source`, `gaiadr3.nss_two_body_orbit`, `gaiadr3.nss_acceleration_astro`). Fallback in `src/gaia_dr4.py` is explicit (`release`, `fallback_used`, `fallback_reason` recorded; never silent). Transient HTTP 503/429 rate bursts are handled with exponential backoff.

## 2. Dossier v1.1 Live Gaia DR4 Rehearsal (`rehearsal/summary.json`)

| Case | Role | Release | `source_id` | RUWE | 30" Neighbours | NSS (`orbit / accel / masses`) |
|---|---|---|---|---:|---:|---|
| `plain` KIC 3645438 | Known planet (K04385.02) | `gaiadr4` (`fallback: False`) | `2052754540819149568` | 0.997 | 20 | `ok / ok / ok` (`nss_hit: False`) |
| `plain` KIC 10350571 | Known FP (K01175.03) | `gaiadr4` (`fallback: False`) | `2080605823183999616` | 0.981 | 13 | `ok / ok / ok` (`nss_hit: False`) |
| `reflect` KIC 8934235 | Null / ambiguous survivor | `gaiadr4` (`fallback: False`) | `2106991181668585728` | 0.985 | 10 | `ok / ok / ok` (`nss_hit: False`) |

Objective Gaia measurements (`checks.gaia`) are automatically included in `.blind.json` packets while automated dispositions remain withheld. Verified by `tests/test_gaia_dossier.py` (missing NSS entries, TAP timeouts, explicit DR3 fallback tagging, and blind-packet provenance) and `tests/test_pipeline_freeze.py` (frozen v1 untouched).
