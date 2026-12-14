# Campaign 3 Option B: TESS Bright Multi-Sector / CVZ Years 1–7 Tier A Scoping Brief

- **Authority:** CW-CR-014 (`zero` light-curve downloads; elapsed `165.23 s`)
- **Pre-look freeze:** `docs\reports\TESS-SCOPING\scoping-freeze-v1.json` (SHA-256 `044a6f6b329dbd443c352c445e026b48b1f37a640085689119738fbd3719d2c1`)
- **Verdict:** **KILL RULE TRIGGERED — HALT BEFORE PILOT PHOTOMETRY**

## 1. Kill Rules Summary (`CW-CR-014`)

| Kill Rule | Pre-Registered Bar | Measured Result | Verdict |
|---|---|---|---|
| **Kill 1 (Saturation)** | `<= 85%` searched through S50–S82+ | `100.0%` (empirical CVZ found `100.0%`) | **FAIL** |
| **Kill 2 (Red-Noise Yield)** | `>= 1.0` expected unreported ($R_p \ge 4\,R_\oplus$) | **`3.4`** at $\beta=2.0$ (`3.4` at $\beta=3.0$) | **PASS** |
| **Kill 3 (Crowding Collapse)** | Unblended yield `>= 1.0` after 60″ Gaia DR4 + $|b|\ge 10^\circ$ | Unblended `96.7%` (median `contratio_60 = 0.0396`); yield `3.4` | **PASS** |

## 2. Target Pool & Baseline Census (Live ESA Gaia DR4 TAP)

- **TESS CVZ (`|elat| >= 78°`, ~26–39 sectors across S1–S82+):** `15,937` bright dwarfs/subgiants (`G <= 11.5`; `15,937` at `|b| >= 10°`), and `26,693` at `G <= 12.0` (`26,693` at `|b| >= 10°`).
- **High-Latitude Multi-Sector Ring (`60° <= |elat| < 78°`, ~6–15 sectors):** `85,681` at `G <= 11.5` and `145,531` at `G <= 12.0` (`113,165` at `|b| >= 10°`).
- **Total bright multi-sector pool (`|elat| >= 60°`, `G <= 12.0`):** **`172,224`** dwarfs/subgiants.
- **SPOC vs. FFI coverage:** SPOC 2-min targets cover bright CTL priorities (~15–25% of `G <= 11.5`); MIT QLP / TESS-SPOC FFIs cover ~100% of `Tmag <= 12.0` across S1–S82+.

## 3. Novelty & Saturation Audit (NASA Exoplanet Archive TOI + Confirmed + ExoFOP CTOI)

- **NASA TOIs (`8,183` total):** `194` non-FP TOIs with `P >= 50 d`, `94` single-transit (`P IS NULL`) TOIs.
- **Bright CVZ (`G/T <= 11.5`, `|elat| >= 78°`):** only **`48`** long-period (`P >= 50 d`) and **`7`** monotransit TOIs (`55` combined).
- **Year 1–4 Monotransits with S50–S82+ Revisit Opportunity (`T <= 12.0`, `|elat| >= 60°`):** **`17`** active Year 1–4 monotransit TOIs sit in the multi-sector revisit footprint.
- **ExoFOP CTOIs (`5,139` total):** `72` with `P >= 50 d`, `869` monotransits (`804` bright `T <= 12.0`).
- **Confirmed TESS long-period planets (`P >= 50 d`):** `53` total (`50` with `T <= 12.0`).

## 4. Red-Noise-Penalized Analytical Yield (`Rp >= 6 R_earth` nominal / `4–10 R_earth`, `P in [50, 1000] d`, Duotransits `>= 2` transits)

| Sub-Pool (Unblended, `|b| >= 10°`) | Unblended Stars | Expected Unreported ($\beta=1.5$) | Expected Unreported (**$\beta=2.0$**) | Expected Unreported ($\beta=3.0$) |
|---|---:|---:|---:|---:|
| CVZ (`|elat| >= 78°`, `G <= 11.5`) | 15,406 | 0.8 | **0.8** | 0.8 |
| CVZ (`|elat| >= 78°`, `G <= 12.0`, `|b|>=10°`) | 25,804 | 1.4 | **1.4** | 1.4 |
| High-Lat (`60–78°`, `G <= 12.0`, `|b|>=10°`) | 109,397 | 2.0 | **2.0** | 2.0 |

## 5. Confirmation Leverage & TESS Day-1 Vetting Gates

- **Gaia DR4 astrometry/RUWE leverage ($d \le 200\text{ pc}$):** **`27.7%`** of the CVZ `G <= 11.5` pool (`19.7%` of the full `G <= 12.0` pool).
- **Ground RV/transit leverage ($G \le 12.0$):** **`100%`** of the target pool by construction.
- **Day-1 Vetting Gates (preregistered):** All CW-CR-013 rules verbatim (unrounded Pont+2006 red-noise $\beta$, independent trapezoid duration `[0.35, 1.6] × T14_circ`, `SAP_QUALITY == 0`, raw-SAP consistency, `gap_d > 0.5 d`, matched off-event + polarity-inverted controls) PLUS (1) TESS 21″ difference-image centroiding + Gaia DR4 60″ dilution audit (`contratio_60 <= 0.5`), (2) TESS momentum-dump / scattered-light / 13.7-d orbit-edge buffers, and (3) downstream TTV priority tagging (Option C fold-in).

## 6. Independent Science Review Question (Paste-Ready)

We request Independent Science Review of **Campaign 3 Option B (TESS Bright Multi-Sector / CVZ Years 1–7 Long-Period Duotransit & Revisit Campaign)** before any pilot photometry is downloaded:
1. **Target pool & crowding:** Does our bright, unblended (`contratio_60 <= 0.5`, `|b| >= 10°`) TESS CVZ (`G <= 11.5 / 12.0`, `26,693` dwarfs/subgiants) + Year 1–4 monotransit revisit (`17` active TOIs) design avoid selection-bias and crowding traps?
2. **Null controls & false-alarm calibration:** For a bounded **Tier A/B 500-star CVZ pilot** (SPOC primary + QLP fallback, S1–S82+), what exact null suite (e.g., inverted-flux `(+,-)` polarity control + sector-block scrambled null + matched off-event controls + injected 2-transit planets) and false-alarm ceiling should govern Go/No-Go before scaling?
3. **TESS systematics & BEBs:** Are our day-1 gates (Pont+2006 red-noise $\beta$, independent trapezoid `[0.35, 1.6] × T14_circ`, TESS `QUALITY == 0` + 13.7-d orbit-edge `gap_d > 0.5 d`, raw-SAP vs PDCSAP/KSPSAP, and 60″ Gaia DR4 + difference-image centroiding) sufficient to suppress TESS momentum dumps, scattered-light ramps, and 21″ background eclipsing binaries, or is an additional cut required?
4. **Kill rule for pilot → production:** What exact answer from the 500-star CVZ pilot (e.g., null rate, injection recovery, or zero novel survivors) should make us stop?
