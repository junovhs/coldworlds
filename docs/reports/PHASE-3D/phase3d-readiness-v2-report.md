# Phase 3D — Bright CTOI Readiness Report v2 (`CW-CR-021`, SPOC-Only & Post-Discovery Clean, Zero Light Curves Downloaded)

- **Freeze v2 SHA-256:** `e4861755fbd067d5ec2e6db070f4269234286d9205995094910e62118f3ddee9` | **Elapsed:** `98.36 s` | **Light curves downloaded:** `0`
- **Science Review v1 Remediations Applied:** (1) Quarantined `depth > 100,000 ppm` & excluded `v-shaped` notes; (2) Strictly post-discovery `S56–S86` sectors (`sector_start_bjd > orig_epoch_bjd + 5 d`); (3) **SPOC-only** (`_lc.fits` + `_tp.fits` parity); (4) Quarantined missing Gaia DR4 `M_G` & checked `ipd_frac_multi_peak` / `astrometric_excess_noise` when `RUWE` is null; (5) Froze `|elat| >= 60°` separately as `OOS` and aggregated all duplicate rows per TIC.
- **Class Totals (Unique Parent Hosts = `832` from `866` bright LP/mono CTOI records):** **Class A: `0`**, **Class B (eligible SPOC post-discovery): `22`**, **Class C (excluded): `222`**, **Class U (quarantined): `90`**, **Class X (zero post-disc SPOC sectors): `49`**, **Out-of-Scope (`|elat| < 60°`): `449`**.
- **All Clean Class B Exposure & Realistic Yield:** `22` hosts, `128` strictly post-discovery SPOC host-sectors (mean `5.82`/host); skeptical conditional yield **`0.74`** (`[0.37, 1.3]`).
- **Proposed Restricted SPOC-Only Pilot (`20` Hosts):** **`120`** strictly post-discovery SPOC host-sectors (mean `6.0`/host); realistic conditional yield **`0.7`** (`[0.35, 1.22]`); estimated pilot runtime **`~2.2 min`** (Tier A).
- **Exposure- & Template-Matched SPOC Calibration:** **`600`** independent non-TOI/non-CTOI SPOC null hosts (`30` per pilot host, matching exact sector-count distribution & `(orig_dur, orig_depth)` template = **`3,600` SPOC host-sectors**), giving `E[N_FA]_95 = 0.0996 <= 0.10` at `0` survivors (vetting ALL surviving events per host, `psf_fit_failed` = surviving), plus `600` stratified SPOC injections; estimated runtime **`~9.0 min`** at 12 workers (Tier A).

## Selection Waterfall (v2 — Clean)

| Stage | Count |
|---|---:|
| Total ExoFOP CTOIs | 5,139 |
| Bright (`T <= 12.0`) LP/mono parent records | 866 |
| Unique parent hosts (collapsed `34` dups; aggregated all rows per TIC) | 832 |
| Excluded Class C — already in NASA TOI or confirmed planets | -169 |
| Excluded Class C — period already resolved (`> 0 d`) on any row | -26 |
| Excluded Class C — FP/EB/v-shaped/duotransit disposition/notes on any row | -5 |
| Quarantined Class U — missing metadata or corrupted depth (`> 100,000 ppm`) | -88 |
| Out-of-Scope (`OOS`) — outside Option B high-latitude zone (`|elat| < 60°`) | -449 |
| Excluded Class X — zero strictly post-discovery `S56–S86` SPOC (`_lc`+`_tp`) sectors | -49 |
| Excluded Class C — Gaia DR4 giant (`M_G<2`), binary (`RUWE>1.4` or `IPD/AEN`), or crowded (`cont60>0.5`) | -22 |
| Quarantined Class U — Gaia DR4 unresolved or missing `M_G`/parallax | -2 |
| **Final Clean Eligible Class B SPOC Cohort** | **`22`** |

## Ranked Proposed SPOC-Only Pilot Cohort (Top 20 of 22 Clean Class B Hosts)

| Rank | CTOI | TIC | Tmag | Dist (pc) | `RUWE` | `IPD_mp` / `AEN` | `cont60` | Orig Epoch (BJD) | Orig Dur / Depth | Post-Disc SPOC Sectors | Score |
|---:|---|---:|---:|---:|---:|---|---:|---:|---|---:|---:|
| 1 | `236770234.01` | 236770234 | 9.95 | 259.3 | 0.983 | 0/0.0 | 0.0126 | 2458891.0 | 14.4 h / 530 ppm | 15 | 0.694 |
| 2 | `235996401.01` | 235996401 | 9.45 | 198.3 | null | 0/None | 0.0349 | 2460399.2 | 4.4 h / 6316 ppm | 4 | 0.639 |
| 3 | `141428309.01` | 141428309 | 11.39 | 291.2 | null | 0/None | 0.0844 | 2459040.9 | 9.6 h / 12800 ppm | 9 | 0.614 |
| 4 | `55454149.01` | 55454149 | 9.12 | 146.6 | 1.036 | 0/0.017 | 0.0034 | 2458539.8 | 16.3 h / 388 ppm | 9 | 0.604 |
| 5 | `149990098.01` | 149990098 | 8.36 | 154.7 | null | 0/None | 0.002 | 2459234.7 | 8.1 h / 321 ppm | 7 | 0.603 |
| 6 | `232643392.01` | 232643392 | 9.69 | 295.9 | null | 0/None | 0.4069 | 2460298.8 | 2.9 h / 10530 ppm | 8 | 0.568 |
| 7 | `260132330.01` | 260132330 | 9.82 | 274.9 | null | 0/None | 0.3439 | 2459077.5 | 6.0 h / 3849 ppm | 9 | 0.563 |
| 8 | `188835620.01` | 188835620 | 9.66 | 263.5 | 1.284 | 0/0.114 | 0.0065 | 2459712.4 | 8.2 h / 1085 ppm | 7 | 0.551 |
| 9 | `145601161.01` | 145601161 | 7.48 | 131.9 | 0.996 | 0/0.0 | 0.0046 | 2458566.1 | 3.2 h / 731 ppm | 2 | 0.524 |
| 10 | `199616650.01` | 199616650 | 10.54 | 383.7 | null | 0/None | 0.4036 | 2459931.8 | 6.2 h / 3985 ppm | 10 | 0.522 |
| 11 | `388134787.01` | 388134787 | 10.17 | 121.2 | 0.98 | 0/0.0 | 0.0904 | 2458811.0 | 8.7 h / 500 ppm | 9 | 0.508 |
| 12 | `167653919.01` | 167653919 | 10.58 | 88.7 | 0.944 | 0/0.0 | 0.0168 | 2459260.8 | 6.9 h / 798 ppm | 8 | 0.501 |
| 13 | `164365027.01` | 164365027 | 8.68 | 188.4 | 0.97 | 0/0.0 | 0.0003 | 2458999.1 | 1.8 h / 540 ppm | 3 | 0.499 |
| 14 | `235060821.01` | 235060821 | 8.22 | 155.5 | 0.964 | 0/0.0 | 0.0171 | 2458507.5 | 14.0 h / 400 ppm | 2 | 0.492 |
| 15 | `424730711.01` | 424730711 | 10.98 | 230.4 | null | 0/None | 0.0046 | 2458694.9 | 15.3 h / 720 ppm | 8 | 0.477 |
| 16 | `89620053.01` | 89620053 | 8.50 | 199.7 | 1.091 | 0/0.063 | 0.0732 | 2459263.9 | 19.7 h / 390 ppm | 3 | 0.475 |
| 17 | `173639849.01` | 173639849 | 10.27 | 327.4 | 0.982 | 0/0.0 | 0.0163 | 2459234.6 | 3.9 h / 3564 ppm | 1 | 0.468 |
| 18 | `264333501.01` | 264333501 | 11.14 | 442.6 | 0.997 | 0/0.0 | 0.106 | 2459402.7 | 2.3 h / 4280 ppm | 3 | 0.453 |
| 19 | `267608606.01` | 267608606 | 9.57 | 68.8 | null | 0/None | 0.1361 | 2458546.8 | 5.7 h / 2000 ppm | 2 | 0.424 |
| 20 | `233267414.01` | 233267414 | 11.17 | 505.7 | null | 0/None | 0.1416 | 2459425.3 | 14.6 h / 4890 ppm | 1 | 0.414 |
