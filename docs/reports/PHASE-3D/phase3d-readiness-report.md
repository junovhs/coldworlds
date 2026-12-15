# Phase 3D — Bright CTOI Readiness Report (`CW-CR-021`, Zero Light Curves Downloaded)

- **Freeze SHA-256:** `15ee2909cd53313b0f6fc1f49a6ecbe3207f49cfe48335fc262d4f299fd75ac9` | **Elapsed:** `168.17 s` | **Light curves downloaded:** `0`
- **Class Totals (Unique Parent Hosts = `832` from `866` bright LP/mono CTOI records):** **Class A: `0`**, **Class B (eligible): `69`**, **Class C (excluded): `690`**, **Class U (quarantined): `63`**, **Class X (no S56–S86 coverage): `10`**.
- **All Class B Exposure & Yield:** `69` hosts, `521` `S56–S86` host-sectors (mean `7.55`/host); conditional yield **`9.96`** (`[5.97, 13.94]`).
- **Proposed Restricted Top-20 Pilot:** `20` hosts, **`276`** `S56–S86` host-sectors (mean `13.8`/host); conditional yield **`5.03`** (`[3.02, 7.05]`); estimated pilot runtime **`~5.1 min`** (Tier A).
- **Exposure-Matched Calibration Design (Fixes the 7.5× Bug):** To bound `E[N_FA]_95 <= 0.10` across `276` science host-sectors at `0` survivors requires **`8,267` matched null host-sectors** (drawn with the **exact same sector-count distribution per host** as the Top 20, vetting *all* surviving events per host and treating `psf_fit_failed` conservatively as surviving), estimated **`~20.7 min`** at 12 workers (Tier A).

## Selection Waterfall

| Stage | Count |
|---|---:|
| Total ExoFOP CTOIs | 5,139 |
| Bright (`T <= 12.0`) LP/mono parent records | 866 |
| Unique parent hosts (collapsed `34` dups) | 832 |
| Excluded Class C — already in NASA TOI or confirmed planets | -169 |
| Excluded Class C — period already resolved (`> 0 d`) | -25 |
| Excluded Class C — FP/EB/duotransit disposition/notes | -2 |
| Excluded Class C — outside Option B high-latitude multi-sector zone (`|elat| < 60°`) | -462 |
| Quarantined Class U — missing epoch/dur/depth/coords | -63 |
| Excluded Class X — zero public `S56–S86` SPOC/QLP sectors | -10 |
| Excluded Class C — Gaia DR4 giant (`M_G<2`), high `RUWE>1.4`, or crowded (`contratio_60>0.5`) | -32 |
| Quarantined Class U — Gaia DR4 unresolved | -0 |
| **Final Eligible Class B Cohort** | **`69`** |

## Ranked Top 20 Class B Opportunities (Pre-Look Metadata Only)

| Rank | CTOI | TIC | Tmag | Dist (pc) | `RUWE` | `cont60` | Orig Dur (h) / Depth (ppm) | S56–S86 Sectors | Score |
|---:|---|---:|---:|---:|---:|---:|---|---:|---:|
| 1 | `235996401.01` | 235996401 | 9.45 | 198.3 | n/a | 0.0349 | 4.4 h / 6316 ppm | 13 (9 SPOC) | 0.849 |
| 2 | `230130556.01` | 230130556 | 10.90 | 477.2 | 0.955 | 0.0626 | 8.5 h / 11080 ppm | 18 (0 SPOC) | 0.794 |
| 3 | `198357385.01` | 198357385 | 11.38 | 434.9 | n/a | 0.0276 | 6.1 h / 8193 ppm | 19 (0 SPOC) | 0.778 |
| 4 | `237200979.01` | 237200979 | 11.23 | 262.4 | n/a | 0.0552 | 4.4 h / 16563 ppm | 19 (0 SPOC) | 0.776 |
| 5 | `350479101.01` | 350479101 | 9.28 | 229.0 | 0.975 | 0.0154 | 4.4 h / 966918 ppm | 9 (7 SPOC) | 0.774 |
| 6 | `198182313.01` | 198182313 | 11.61 | 281.3 | n/a | 0.0594 | 5.5 h / 21902 ppm | 18 (0 SPOC) | 0.751 |
| 7 | `362104293.01` | 362104293 | 10.11 | 95.3 | n/a | 0.0083 | 1.5 h / 1515 ppm | 17 (14 SPOC) | 0.725 |
| 8 | `150429807.01` | 150429807 | 9.62 | n/a | n/a | 0.0116 | 6.9 h / 950914 ppm | 7 (0 SPOC) | 0.708 |
| 9 | `220567625.02` | 220567625 | 7.35 | 128.1 | n/a | 0.0001 | 6.3 h / 998472 ppm | 2 (1 SPOC) | 0.697 |
| 10 | `236770234.01` | 236770234 | 9.95 | 259.3 | 0.983 | 0.0126 | 14.4 h / 530 ppm | 15 (14 SPOC) | 0.694 |
| 11 | `233056078.01` | 233056078 | 11.88 | 472.9 | 0.982 | 0.0682 | 14.7 h / 3998 ppm | 18 (0 SPOC) | 0.690 |
| 12 | `232643392.01` | 232643392 | 9.69 | 295.9 | n/a | 0.4069 | 2.9 h / 10530 ppm | 13 (11 SPOC) | 0.685 |
| 13 | `357098189.01` | 357098189 | 11.64 | 435.9 | 0.977 | 0.0938 | 5.1 h / 3446 ppm | 17 (0 SPOC) | 0.673 |
| 14 | `356199125.01` | 356199125 | 11.26 | 197.4 | 0.995 | 0.1003 | 4.4 h / 3254 ppm | 14 (0 SPOC) | 0.663 |
| 15 | `424730711.01` | 424730711 | 10.98 | 230.4 | n/a | 0.0046 | 15.3 h / 720 ppm | 18 (7 SPOC) | 0.640 |
| 16 | `199616650.01` | 199616650 | 10.54 | 383.7 | n/a | 0.4036 | 6.2 h / 3985 ppm | 16 (13 SPOC) | 0.639 |
| 17 | `424697634.01` | 424697634 | 9.48 | n/a | n/a | 0.0923 | 9.3 h / 809 ppm | 12 (3 SPOC) | 0.633 |
| 18 | `188835620.01` | 188835620 | 9.66 | 263.5 | 1.284 | 0.0065 | 8.2 h / 1085 ppm | 10 (6 SPOC) | 0.621 |
| 19 | `387679084.01` | 387679084 | 10.51 | n/a | n/a | 0.0183 | 12.7 h / 1289 ppm | 12 (0 SPOC) | 0.617 |
| 20 | `141428309.01` | 141428309 | 11.39 | 291.2 | n/a | 0.0844 | 9.6 h / 12800 ppm | 9 (7 SPOC) | 0.614 |
