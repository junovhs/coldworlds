# HOSTS-500 Tier 1 Deep Follow-Up Report (`KIC 8616637`, `8094120`, `8073705`)

**Date:** 2026-12-14 UTC  
**Authority:** [CW-CR-009](../../orders/CW-CR-009.md) §1 (Orders 2–4); [CW-EO-001](../../orders/CW-EO-001.md) §§7.1–7.3, 8.1, 10.2  
**Verdict:** **`0 / 3` survive to Owner L13 blind second review.** All three Tier 1 signals are **decisively eliminated as Kepler gap-edge / quality-flag / raw-SAP thermal artifacts**, confirming a clean, honest **zero-discovery** first 500-host Kepler campaign (fully consistent with Gate C's held-out Queue B noise expectation of `~6.7` signals across 500 hosts).

---

## 1. `V-vs-flat` (`dchi2_v`) Sign Convention Verification (CW-CR-009 §1.2)

Verified directly in [src/vetting_rule.py](../../../src/vetting_rule.py#L17) and [src/dossier.py](../../../src/dossier.py#L155):
- **`dchi2_v > 0`** means a **flat-bottomed** (box-like) model fits better than a V-shape by `+dchi2_v` in $\chi^2$; **`dchi2_v < 0`** means a V-shape fits better (`veto if dchi2_v <= -t`).
- All three Tier 1 signals had **positive** `dchi2_v` (`+26.15`, `+13.98`, `+8.56` — flat-bottomed, not V-shaped). Their dossiers flagged `Eclipsing binary on the target` solely from `sec_snr >= 3` (`3.55`, `5.06`, `5.42`) and/or `odd_even > 3` (`4.13σ` on `8616637`).
- Corrected in [campaign-report.md](campaign-report.md#L87-L89).

---

## 2. Objective Forensic Checks & Verdicts

Each target was re-extracted directly from AWS Open Data Kepler long-cadence FITS (`SAP_FLUX`, `PDCSAP_FLUX`, and strict `SAP_QUALITY == 0`) with independent local linear-baseline detrending ($\pm 3.5\,\mathrm{d}$ around each window, excluding $\pm 0.75\,T_{14}$ from the baseline), combined with NASA Exoplanet Archive DR25 stellar parameters, live Gaia DR4 astrometry, and `docs/reports/HOSTS-META/tess-followup.json` archival TESS coverage.

### 2.1 `KIC 8616637` (`401.6 d`, Block 3, Random Arm) — **KILLED (Gap-Edge Thermal / Ramp Artifact)**

- **Stellar & TESS context:** $R_* = 0.787\,R_\odot$, $M_* = 0.823\,M_\odot$ (`K00579.01/.02` confirmed host); circular central duration $T_{14,\mathrm{circ}} = 11.3\,\mathrm{h}$ vs observed `15.4 h` (`1.37×`). Gaia DR4 `RUWE = 1.01`, `nss_hit = False`. Archival TESS: `11` sectors (`Tmag = 13.55`, `snr_upper_bound = 3.96`, `0` predicted transit hits in Sector 82). Channel 42 cross-host check: `0` simultaneous isolated dips in `HOSTS-500` within $\pm 1.5\,\mathrm{d}$ of `w2`/`w3`.
- **Decisive elimination (SAP/PDCSAP + gap distance):**
  - **`w0` (`BKJD 323.55`, Q3 Ch 41):** sits **`0.00 d` (literally on a data gap)** with `3` quality-flagged cadences (`PDCSAP SNR = 4.06`, `SAP SNR = 4.49`).
  - **`w1` (`BKJD 725.31`):** complete data gap (`0` cadences).
  - **`w2` (`BKJD 1126.63`, Q12 Ch 42):** sits **`0.01 d` (14 min) from a data gap**; in linear-detrended raw **SAP** it is a massive **brightening (`-3,353 ppm`, `SNR = -19.59`)** and in **PDCSAP** it is also a brightening (`-821 ppm`, `SNR = -5.94`). Wotan's 3.0 d biweight turned a post-gap thermal ramp into an artificial dip.
  - **`w3` (`BKJD 1528.48`, Q16 Ch 42):** only 1 real dip (`1,121 ppm` PDCSAP `SNR 11.41`, `1,048 ppm` SAP `SNR 10.24`, `2.33 d` from gap).
- **Disposition:** **NOT A PLANET (do not send to L13 blind review).** Only 1 clean dip (`w3`) + 2 gap-edge ramps (`w0`, `w2`).

### 2.2 `KIC 8094120` (`523.8 d`, Block 4, Ranked Arm) — **KILLED (Quality-Flag + Gap-Edge SAP Ramp)**

- **Stellar & TESS context:** $R_* = 1.585\,R_\odot$, $M_* = 1.127\,M_\odot$ (`K04881.01` candidate host); $T_{14,\mathrm{circ}} = 22.3\,\mathrm{h}$ vs observed `17.0 h` (`0.76×`, physically plausible). Gaia DR4 `RUWE = 1.04`, `nss_hit = False`, `13` neighbours within `30"`. Archival TESS: `10` sectors (`Tmag = 13.21`, `snr_upper_bound = 4.86`).
- **Decisive elimination (strict `SAP_QUALITY == 0` + SAP/PDCSAP):**
  - **`w0` (`BKJD 326.18`, Q3 Ch 44):** **`0` clean (`SAP_QUALITY == 0`) cadences** — every cadence in the dip carried a Kepler quality flag that Lightkurve's default bitmask allowed through.
  - **`w1` (`BKJD 850.01`, Q9 Ch 42):** 1 clean dip (`196 ppm` PDCSAP `SNR 7.47`, `646 ppm` SAP `SNR 12.36`, `4.39 d` from gap).
  - **`w2` (`BKJD 1373.79`, Q15 Ch 44):** **`24` quality-flagged cadences** inside the window, **`0.29 d` from a data gap**, leaving only `8` clean cadences (`PDCSAP SNR = 1.61`, noise), while raw **SAP** shows a **`-6,120 ppm` (`SNR = -7.35`) brightening/thermal ramp**.
  - Secondary `k=1` (`BKJD 1111.97`) also shows a `3.6σ` PDCSAP / `5.3σ` SAP dip.
- **Disposition:** **NOT A PLANET (do not send to L13 blind review).** Only 1 clean dip (`w1`); `w0` is 100% quality-flagged and `w2` is a quality-flagged gap-edge ramp.

### 2.3 `KIC 8073705` (`486.5 d`, Block 5, Ranked Arm) — **KILLED (10× SAP/PDCSAP Gap-Edge Ramp + Unphysical Duration)**

- **Stellar & TESS context:** $R_* = 1.303\,R_\odot$, $M_* = 1.009\,M_\odot$ (`K03245.01` confirmed host); circular central duration **$T_{14,\mathrm{circ}} = 18.6\,\mathrm{h}$ vs observed `33.1 h` (`1.78×` too long for a circular orbit)**. Gaia DR4 `RUWE = 1.07`, `nss_hit = False`. Archival TESS: `8` sectors (`Tmag = 12.04`, `ref_snr_12h = 7.90`).
- **Decisive elimination (SAP/PDCSAP + gap distance + quality flags):**
  - **`w2` (`BKJD 1526.21`, Q16 Ch 32 — carried 83% of the entire signal's SNR):** sits **`0.07 d` (1.7 h) from a data gap/quarter edge**, where raw **SAP** drops by **`5,715 ppm` (`SNR = 90.4`)** while PDCSAP partially removes it to `602 ppm` — a **9.5× SAP-to-PDCSAP discrepancy** characteristic of a Kepler quarter-edge thermal recovery ramp.
  - **`w0` (`BKJD 553.60`, Q6 Ch 56):** **`25` quality-flagged cadences** inside the window (`~12.5 h` of flagged data).
  - **`w1` (`BKJD 1040.34`, Q11 Ch 84):** `2.3×` SAP-to-PDCSAP discrepancy (`824 ppm` SAP vs `351 ppm` PDCSAP), and secondary `k=0` (`BKJD 797.01`) also shows a `5.1σ` PDCSAP / `4.6σ` SAP dip.
- **Disposition:** **NOT A PLANET (do not send to L13 blind review).** Dominated by a `5,715 ppm` raw-SAP gap-edge ramp (`w2`), `25` quality-flagged cadences (`w0`), and an unphysical `1.78×` duration.

---

## 3. Summary Table & Engineering Lesson

| KIC | Period (d) | $T_{14,\mathrm{obs}} / T_{14,\mathrm{circ}}$ | Clean Dips (`SAP_QUALITY==0`, `gap_d > 0.5 d`, SAP agrees) | Primary Kill Reason | Forward to L13? |
|---:|---:|---:|---:|---|---|
| **8616637** | 401.6 | `15.4 / 11.3 h` (`1.37×`) | `1 / 3` (`w3` only) | `w0` at `0.00 d` gap; `w2` at `0.01 d` gap & `-3,353 ppm` SAP brightening | **No** |
| **8094120** | 523.8 | `17.0 / 22.3 h` (`0.76×`) | `1 / 3` (`w1` only) | `w0` has `0` clean cadences; `w2` has `24` quality flags & `-6,120 ppm` SAP ramp (`0.29 d` from gap) | **No** |
| **8073705** | 486.5 | `33.1 / 18.6 h` (`1.78×`) | `1 / 3` (`w1` only, `2.3×` SAP/PDC) | `w2` (`83%` SNR) is `5,715 ppm` SAP gap-edge ramp (`0.07 d`); `w0` has `25` quality flags; `1.78×` duration | **No** |

**Engineering lesson for future `v2` / Campaign 2 dossiers:** All three Queue B survivors survived Stage-1 vetting and wotan 3.0 d because Lightkurve's default quality mask let flagged cadences through and wotan biweight converted gap-edge thermal ramps into box-like dips. Adding three cheap automated dossier checks — (1) strict `SAP_QUALITY == 0` in-transit cadence count, (2) raw `SAP_FLUX` vs `PDCSAP_FLUX` sign/amplitude consistency, and (3) per-dip `nearest_gap_d > 0.5 d` — eliminates all three automatically.
