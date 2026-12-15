# CW-CR-018 Quarantine Investigation Dossier: `TOI 2298.01` (`TIC 229608594`)

- **Authority:** CW-CR-018 (Q25); machine-readable receipt: [toi2298-quarantine.json](toi2298-quarantine.json)
- **Status:** Quarantine remains in force (`planet_candidate: false`); routed directly to **Independent Science Review** per CW-CR-018 §3.

## Order A — S56 `3 / 30` Flagged Comparison Stars (Preserved Unchanged)

None of the three flagged `S56 Cam4 CCD2` comparison stars exhibits a synchronous dip at `BTJD 2839.49`; all three are variable stars (`sector_rms = 979–5,165 ppm`) whose local minima sit **`29–32 hours`** before or after `TOI 2298.01`:

| TIC | Tmag | Sep from 2298 | PDC / SAP SNR at `2839.49` | Sector RMS | Local Min Offset from `2839.49` | SAP_BKG |
|---:|---:|---:|---|---:|---:|---:|
| `229441400` | `5.32` | `12.87°` | `5.41` / `4.66` | `1,120 ppm` | **`+31.2 h`** (`2840.79`) | `-1.74σ` |
| `229464312` | `9.01` | `11.90°` | `6.20` / `6.44` | `5,165 ppm` | **`+31.8 h`** (`2840.81`) | `-1.05σ` |
| `229582807` | `8.05` | `1.76°` | `3.24` / `4.04` | `979 ppm` | **`-28.8 h`** (`2838.29`) | `-0.94σ` |

## Order B — S83 `146.57667 d` Prediction (`BTJD 3572.37333`)

- **Pre-existing prediction:** `3572.37333 BTJD` → **Fitted midpoint:** `3572.39034 ± 0.02625 BTJD` (**residual `+0.0170 d` = `+24 min` = `0.65σ`**).
- **Photometry & Morphology:** `depth = 1,453 ± 679 ppm` (raw `SAP = 1,344 ppm`, `SAP SNR = 3.64`; `win_2.5x SNR = 7.28`, `win_3.5x SNR = 4.28`, `win_5.0x SNR = 1.70` as $\beta$ rises to `3.87`), **`dur = 6.66 ± 1.95 h`** (vs `S24` `6.46 h`, `S56` `7.37 h`), **flat-bottomed `ing_frac = 0.039`** (vs `S56` `0.040`), `SAP_BKG = -0.43σ`.
- **TPF Difference Image (`S83 Cam4 CCD2`):** `peak_in_aperture = True`, offset `16.88″ ± 6.56″` (`2.62σ` WCS / `2.51σ` OOT — consistent within `< 3σ`, lower precision than `S24`/`S56` due to lower SNR).
- **S83 Same-Detector Common-Mode:** **`1 / 25`** stars `>= 3σ` (`max = 3.35σ`) — clean.

## Order C — S56 Spacecraft Systematics (`BTJD 2839.49`)

- **`222 / 222` in-transit cadences have `QUALITY == 0`** (`0` flagged, `0` straylight flags).
- Nearest momentum dump (`bit 5`): **`0.759 d` (`18.2 h`) away**.
- `SAP_BKG = -0.13σ`, `POS_CORR1/2 = -0.52σ / -0.93σ`, `MOM_CENTR1/2 = -0.52σ / -0.66σ` — spotless.

## Order D — Complete 17-Alias Accounting (`n = 1..17` in `50–1,000 d`)

- **Surviving (`4`):** **`n=1` (`879.45 d`)**, **`n=2` (`439.73 d`)**, **`n=3` (`293.15 d`)**, **`n=6` (`146.58 d`, supported by `S83` transit)**.
- **Eliminated at `>= 95%` local injection recovery (`13`):** `n = 4, 5, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17` (`219.9 d` down to `51.7 d`).
