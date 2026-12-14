# Track B Queue C Two-Transit Duotransit Pilot Report (`HOSTS-500` + `CAL-V`)

**Date:** 2026-12-14 UTC  
**Authority:** [CW-CR-012](../../orders/CW-CR-012.md) (Steps 3.1 → 3.4); [KEPLER-V2-PLAN.md](../../runs/KEPLER-V2-PLAN.md); [CW-EO-001](../../orders/CW-EO-001.md) §§5.1–5.3, 7.1, 10.1–10.2  
**Verdict:** **ALL THREE KILL RULES B1, B2, B3 PASSED.** Track B surfaces **`4` genuinely isolated (`n_epochs == 2`), high-SNR (`SNR 7.5–18.6`), gap-free (`1.45–8.21 d`), SAP-confirmed, Gaia-DR4-clean duotransits** inside our `500` already-searched `HOSTS-500` stars (`3` with spot-on main-sequence/subgiant transit durations `1.10–1.29×` `T14_circ`: **`KIC 7757620`**, **`KIC 9286088`**, **`KIC 9450647`**). **Zero** signals are called `"planet candidate"` here (`CW-EO-001 §7.1`); all require pixel centroiding, literature/TCE/Wang+15/H&D+26 cross-checks, alias resolution, and blind second review.

---

## 1. Kill Rules Evaluation Summary (CW-CR-012 §4)

| Kill Rule | Pre-Registered Bar | Measured Pilot Result | Verdict |
|---|---|---|---|
| **Kill B1 (Nulls & Polarity)** | `CAL-V` `reflect` & `scramble` `<= 2.0%` per star **AND** `HOSTS-500 (+,-) < 50%` of `(+,+)` | `reflect = 7/1,200 (0.58%)`, `scramble = 14/1,000 (1.40%)`, `HOSTS-500 (+,-) = 0/500 (0% of 13)` | **PASS** |
| **Kill B2 (Sensitivity)** | `>= 75%` retention of `CAL-V` 2-transit `MES >= 10` injections | **`32 / 33 (97.0%)`** at frozen `C_dur = 1.6` (`33/35 = 94.3%` at `2.2`) | **PASS** |
| **Kill B3 (Zero Yield)** | `>= 1` novel surviving `(+,+)` pair across `HOSTS-500` | **`13 / 500`** surviving stars (`4` isolated 2-epoch pairs + `9` multi-epoch stars) | **PASS** |

---

## 2. Step 3.1–3.3 Pre-Look Calibration & Frozen Constants

- **Step 3.1 (Corrected Queue C Manifest):** Preserved `docs/reports/CAMPAIGN-2/queue-c-frozen.json` untouched; fixed fractional depth `(1 - depth)*1e6` (`136–1,708 ppm`), extracted both `228` TLS `n_transits_min=2` pairs and `2,515` KOI-filtered Nuance `480–1,460 d` pairs (`2,743` total), and built the `Skye`-style cross-host coincidence table (`1,660` novel `SNR >= 5` excursions across `500` hosts -> `bg = 1.14/d`, threshold `>= 3` unrelated stars within `±0.5 d`, immediately vetoing `94/228 = 41.2%` of TLS pairs at synchronous Kepler quarter-edge epochs `568, 184, 1183, 232, 907, 1306`).
- **Step 3.2–3.3 (Frozen Before Opening `HOSTS-500`):** Fixed `src/dossier.py` v1.2.1 (`reflect` sign inversion, `scramble_years` `map_epochs`, `qflag_frac <= 0.35`, duration-scaled `n_clean_in`, `sap_ratio in [0.25, 3.0]`, `13/13` unit tests). Frozen config ([track-b-frozen-config.json](track-b-frozen-config.json), `sha256 fb705d670428f88ed3244cfae7b0ae61035d3d5c1ee44c464474dcf13cc8c10c`): `C_pdc = 5.0`, `C_sap = 3.0`, `C_dur_lo = 0.35`, `C_dur_hi = 1.6`, `rp_max = 2.0 R_Jup`, `gap_d > 0.5 d`, `z_dep <= 3.0` (`10%` floor), `Skye >= 3`. Full calibration JSON: [calv-calibration.json](calv-calibration.json).

---

## 3. Step 3.4 — `HOSTS-500` Audit Results (`500` Hosts, `0` New Search CPU)

Full compact audit JSON: [hosts500-audit.json](hosts500-audit.json).
- `2,743` frozen `(+,+)` pairs → `1,453` pairs across `141` stars passed fast physical/Skye gates → **`13 / 500` (`2.60%`)** stars survived full `SAP/PDCSAP/SAP_QUALITY==0/gap/z_dep` forensics, while **`0 / 500`** survived the `(+,-)` polarity-mismatch control.
- Of the `13` surviving stars, `9` have `4–39` distinct uncatalogued dip epochs (likely uncatalogued rotational variability or multi-transit harmonics: `KIC 5524229`, `9775385`, `9173014`, `7429287`, `11251991`, `4739229`, `7869917`, `9955262`, `5552808`), and **`4` are genuinely isolated 2-epoch duotransits (`1` pair, `2` distinct epochs)**:

### Standout Isolated 2-Epoch Duotransits (`investigated signal`, NOT Planet Candidates)

| KIC | Known Host KOI | Source | `t1 / t2` (BKJD) | `Δt` (d) | Dur (h) / `T14_circ` | `PDCSAP` (ppm / SNR) | `SAP` (ppm) | Gap (d) | Implied $R_p$ | Gaia DR4 NSS | Notes |
|---:|---|---|---|---:|---|---|---|---|---:|---|---|
| **7757620** | `K05422.01` (CAND, 360.6 d) | TLS | `771.93 / 1288.01` | **516.09** | `17.0 / 14.6` (**`1.17×`**) | `675 (14.9)` / `528 (12.9)` | `670 / 547` | `8.16 / 1.45` | `~2.7 R_earth` | Clean (`[]`) | Strongest isolated TLS pair; verify `R*` from Gaia DR4 |
| **9286088** | `K04318.01` (CAND, 14.8 d) | Nuance | `895.79 / 1496.51` | **600.72** | `21.1 / 19.2` (**`1.10×`**) | `477 (18.6)` / `318 (8.6)` | `470 / 288` | `8.21 / 7.83` | `~2.9 R_earth` | Clean (`[]`) | Spot-on duration (`R*=1.32 Rsun`, `Teff=6356 K`); both dips far from gaps |
| **9450647** | `K00110.01` (CONF, 9.94 d) | TLS | `697.06 / 995.31` | **298.25** | `18.7 / 14.5` (**`1.29×`**) | `204 (9.2)` / `302 (18.4)` | `226 / 235` | `5.91 / 4.96` | `~2.2 R_earth` | Clean (`[]`) | Confirmed planet host (`R*=1.26 Rsun`); check `298 d` alias & literature |
| **6448890** | `Kepler-56` (CONF, 10.5/21.4 d) | TLS | `479.38 / 1106.12` | **626.73** | `15.8 / 60.9` (`0.26×`) | `270 (7.5)` / `353 (9.4)` | `270 / 355` | `3.10 / 6.67` | `~8.4 R_earth` | Clean (`[]`) | Red giant (`R*=4.36 Rsun, logg=3.30`); `0.26×` duration suggests shorter alias or giant pulsation |

---

## 4. Next Steps for Captain Review (Q20)

1. **Immediate Tier A deep vetting on the 3 main-sequence/subgiant isolated duotransits (`KIC 7757620`, `9286088`, `9450647`):**
   - Full pixel difference-image centroiding (TPF DIO), trapezoid/secondary-eclipse/V-shape fit, literature novelty audit (Wang+15, Uehara+16, Foreman-Mackey+16, Kawahara & Masuda 2019, Hansen & Dittmann 2026), and archival TESS alias-elimination check (`HOSTS-05`).
   - Only signals surviving all elimination checks proceed via `.blind.json` to Owner L13 blind second review (`CW-EO-001 §7.1`).
2. **Track B Scaling Decision:** Pending deep vetting of these 3 isolated duotransits (if `>= 1` survives pixel + literature novelty checks as genuinely unreported), prepare a bounded Track B expansion plan across the remaining `2,778` eligible Kepler hosts.
