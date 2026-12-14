# Campaign 2 Phase 2A Pilot Report — Pre-Download Gaia DR4 Yield & Window Audit

**Date:** 2026-12-14 UTC  
**Status:** **CLOSED / HALTED FOR PHOTOMETRIC SCALING** per Captain's Ruling [CW-CR-011](../../orders/CW-CR-011.md) (verified negative feasibility result; Gaia DR4 retained strictly as downstream dossier filter).  
**Authority:** [CW-CR-010](../../orders/CW-CR-010.md); [CW-CR-011](../../orders/CW-CR-011.md); [CW-EO-002](../../orders/CW-EO-002.md); [GAIA-SCOPING.md §7](../../runs/GAIA-SCOPING.md)  
**Data Source:** Official ESA Gaia DR4 VOParquet bulk CDN (`https://cdn.gea.esac.esa.int/Gaia/gdr4/Non-single_stars/`, used because ESA's TAP endpoint was returning a temporary-unavailable HTML maintenance page; 100% live `gaiadr4`, zero DR3 substitution; exact `4,323,300` `NssMasses` rows reproduced to the single row).  
**Pre-Download Boundary:** **ZERO light curves downloaded.**

---

## Executive Verdict: **KILL RULE 2 TRIGGERED — HALT CAMPAIGN 2 SCALING & PIVOT TO KEPLER `v2`**

CW-CR-010's exact overturn condition fired cleanly across both pilot legs:

1. **Pilot Leg 1 (`HOSTS-500` Queue C × Live `gaiadr4`):** **`0 / 228`** phase-consistent Queue C × `nss_two_body_orbit` cold-giant matches, and **no statistical excess** over the 315-star non-Queue-C internal control cohort (`Fisher p = 0.809` on `NssTwoBodyOrbit`; `p = 0.567` on `Any_NSS`).
2. **Pilot Leg 2 — Science Kill Rule 2 (Conjunction-Window Washout) TRIGGERED ON BOTH ROUTES:**
   - **Route 1 (Bright Confirmed Transiting Hosts):** **`8 / 8 (100.0%)`** have $W_{95} > 60\text{–}90\,\mathrm{d}$ (`278–1,952 d`; median $P/W_{95} = 1.6 < 5$; $\sum P_{\rm tr} = 0.110 \implies N_{\rm exp, TESS} \approx 0.02$). Bright Kepler hosts (`3,521` scanned) yielded **`0`** edge-on substellar candidates.
   - **Route 2 (Full-Sky `1,949` `NssMasses` Substellar Candidates):** **`313 / 313 (100.0%)`** edge-on (`|cos i| < 0.15`, `P in [400, 2000] d`) candidates have MC $W_{95} > 60\,\mathrm{d}$ (**median `651.2 d`**, **median $P/W_{95} = 2.22 < 5$**). Even on an **optimistic analytical floor** ($3.92\sqrt{\sigma_{T_p}^2 + \sigma_P^2}$, ignoring all $(\Omega, \omega, e)$ uncertainty), **`303 / 313 (96.8%)` still exceed `60 d`** (median floor `483.7 d`).

**Recommendation:** Halt Campaign 2 photometric scaling immediately (zero compute wasted on noisy single-transit TESS searches) and pivot to evaluating **Kepler `v2`** (known-KOI masking + recurring-variability stop + the 3 automated `tier1-followup.md` forensic dossier checks).

---

## 1. Pilot Leg 1 — Frozen `HOSTS-500` Queue C (`228` Pairs) × Live `gaiadr4`

- **Pre-query frozen manifest:** [queue-c-frozen.json](queue-c-frozen.json) (`sha256 dd3886dfb78ed1c077099c10a6c69f808bbc203b9ecf6bfcdefdb672f7699cdc`, committed on `main` as `9a8900ca3` **before** any `gaiadr4` query).
- **Cohort:** `498 / 500` `HOSTS-500` hosts mapped to Gaia `source_id` (`183` Queue C hosts + `315` non-Queue-C internal control hosts; `2` unmapped KICs: `10264660`, `5121511`). Full JSON: [pilot-2a-leg1.json](pilot-2a-leg1.json).

### 1.1 Internal Base-Rate Control Cohort (Fisher's Exact Test)

| Live `gaiadr4` Table | Queue C Hosts (`N = 183`) | Control Hosts (`N = 315`) | Odds Ratio | Fisher Exact `p` |
|---|---:|---:|---:|---:|
| `NssTwoBodyOrbit` | `6` (`3.3%`) | `13` (`4.1%`) | `0.79` | `0.8093` |
| `NssTwoBodyOrbitSupp` | `0` (`0.0%`) | `1` (`0.3%`) | `0.00` | `1.0000` |
| `NssAccelerationAstro` | `7` (`3.8%`) | `5` (`1.6%`) | `2.47` | `0.1355` |
| `NssMasses` | `6` (`3.3%`) | `12` (`3.8%`) | `0.86` | `1.0000` |
| **Any NSS (`Orbit` + `Supp` + `Accel`)** | **`13` (`7.1%`)** | **`18` (`5.7%`)** | **`1.26`** | **`0.5666`** |

### 1.2 Queue C `NssTwoBodyOrbit` Matches (`0 / 228` Phase-Consistent Cold Giants)

| KIC | Solution Type | $P_{\rm DR4}$ (d) | $i$ (deg) | `NssMasses` $m_2$ | Duotransit Alias Match ($3\sigma$)? | Verdict |
|---:|---|---:|---:|---|---|---|
| 4049901 | `Orbital` | `1,751.0 ± 20.3` | `58.1°` | `0.317 Msun` (`[0.256, 0.384]`) | No (`0`) | M-dwarf binary, non-transiting |
| 8873873 | `AstroSpectroSB1` | `2,702.9 ± 95.6` | `55.5°` | `0.471 Msun` (`[0.415, 0.526]`) | No (`0`) | M-dwarf binary, non-transiting |
| 1025986 | `OrbitalPoorlyConstrained` | `6,164.6 ± 1,755` | `126.0°` | none | Trivial (`±5,265 d` $3\sigma$) | Poorly constrained (`sig=3.6`), non-transiting |
| 9084569 | `OrbitalPoorlyConstrained` | `3,853.4 ± 836` | `119.8°` | none | No (`0`) | Poorly constrained (`sig=2.8`), non-transiting |
| 3632418 | `OrbitalAlternative` | `1.07 ± 0.00` | `120.5°` | none | `n=642` alias | 1-day alias, not cold giant |
| 9958387 | `Orbital` | `237.3 ± 0.7` | `90.2°` | none | No (`0`) | Below `400 d`, no alias match |

With `0` phase-consistent cold-giant matches, the 1,000× phase-permutation null trivially yields `p = 1.0`.

### 1.3 Queue C `NssAccelerationAstro` Matches (`7` Phase-Blind `JerkColour` Hits)

- **`KIC 7832787`** (`d = 1,846 pc`, $g = 0.100\,\mathrm{mas\,yr^{-2}}$, $a_{\rm est} = 2.62\,\mathrm{AU}$, $M_{c,\min} = 33.5\,M_J$): **quarantined** ($> 30\,M_J$).
- Remaining `6` (`KIC 5033823`, `5966322`, `4915582`, `6278762` [= known `Kepler-444` triple star], `9006186`, `12785320`): phase-blind accelerations with $M_{c,\min} \le 7.4\,M_J$, no statistical excess over the control cohort (`Fisher p = 0.136`).

---

## 2. Pilot Leg 2 — Route 1 & Route 2 Yield and Window Washout Audit

Full JSON: [pilot-2a-leg2.json](pilot-2a-leg2.json).

### 2.1 Route 1 — Bright Kepler & TESS/Confirmed Transiting Hosts

- **Bright Kepler hosts (`1,246` with `Tmag <= 13.5` of `3,521`):** Only `5` distinct hosts in `NssTwoBodyOrbit` (`d <= 300 pc, P in [400, 2000] d`): 2 M-dwarf binaries (`KIC 3129238`, `4049901`), 1 face-on (`5428199`, `i=20.8°`), 1 wide stellar upper bound (`4147444`, `m2_upper=1.05 Msun`), and 1 real `11 M_J` cold giant (`KIC 10318874`, `P=804 d`, `i=112.5°` — non-transiting). **Yield: `0` transiting cold-giant candidates.**
- **Bright Confirmed Transiting Hosts (`887` hosts passing $M_{p,\min} \le 15\,M_J$, $6.0 \le G \le 12.5$, $d \le 300\,\mathrm{pc}$):** Only `8` distinct hosts in `NssTwoBodyOrbit` (`P in [400, 2000] d`):

| Host | $d$ (pc) | $G$ | Solution | $P$ (d) | $i$ (deg) | $m_2$ ($M_J$) | $W_{95}$ (inf / sup, d) | $P / W_{95}$ | $P_{\rm tr}$ (MC) |
|---|---:|---:|---|---:|---:|---:|---:|---:|---:|
| **TOI-1260** | 73.6 | 11.57 | `Orbital` | `1595.2 ± 194.9` | `88.1 ± 4.0` | `2.8 (<3.1)` | `822.8 / 870.3` | `1.8` | `0.0145` |
| TOI-1736 | 88.9 | 8.78 | `Orbital` | `567.0 ± 20.1` | `89.1 ± 10.4` | none | `860.6 / 891.1` | `0.6` | `0.0198` |
| TOI-2295 | 126.3 | 9.46 | `Orbital` | `1018.1 ± 42.6` | `96.6 ± 7.4` | none | `694.3 / 384.3` | `1.5` | `0.0137` |
| HD 50554 | 31.2 | 6.70 | `OrbitalAlternative` | `1278.4 ± 49.5` | `81.4 ± 5.2` | none | `553.8 / 482.8` | `2.3` | `0.0070` |
| TOI-677 | 141.8 | 9.66 | `OrbitalAlternative` | `1503.4 ± 48.3` | `94.9 ± 4.1` | none | `506.0 / 278.0` | `3.0` | `0.0078` |
| TOI-778 | 161.7 | 8.99 | `OrbitalPoorlyConstrained` | `959.9 ± 30.4` | `93.7 ± 6.9` | none | `471.4 / 289.7` | `2.0` | `0.0244` |
| HD 137496 | 155.3 | 9.77 | `OrbitalAlternative` | `499.2 ± 11.3` | `109.9 ± 15.8` | none | `374.1 / 413.4` | `1.2` | `0.0152` |
| TOI-3693 | 176.4 | 11.96 | `OrbitalAlternative` | `708.3 ± 30.2` | `89.7 ± 12.4` | none | `1317.3 / 1951.6` | `0.4` | `0.0074` |

- **Route 1 Kill Rule 2 Status:** **`8 / 8 (100.0%)` have $W_{95} > 60\text{–}90\,\mathrm{d}$**, median $P/W_{95} = 1.6$ (kill bar: `< 5`), and $\sum P_{\rm tr}(\mathrm{MC}) = 0.110$ (`~0.02` expected TESS transits). **KILLED.** *(Note: `TOI-1260`'s `2.8 M_J` edge-on companion is scientifically notable, but its `±195 d` DR4 period error alone washes out the conjunction window to `> 700 d` without RV or `EPOCH_ASTROMETRY` constraints.)*

### 2.2 Route 2 — Full-Sky `gaiadr4.NssMasses` Substellar Candidates (`1,949` Scanned)

- `4,323,300` total `NssMasses` rows → `1,949` substellar (`m2_lower < 0.03, m2_upper < 0.08`) → `1,872` joined to `NssTwoBodyOrbit` → `1,339` in `P in [400, 2000] d` → **`313` edge-on (`|cos i| < 0.15`)**.
- **Kill Rule 2 (Window Washout) — TRIGGERED DECISIVELY:**
  - Thiele–Innes MC ($N_{\rm MC} = 10^4$, both conjunctions): **`313 / 313 (100.0%)` have $W_{95} > 60\,\mathrm{d}$** (`312/313 = 99.7%` `> 90 d`; **median $W_{95} = 651.2\,\mathrm{d}$**, **median $P / W_{95} = 2.22 < 5$**).
  - Optimistic analytical floor ($3.92\sqrt{\sigma_{T_p}^2 + \sigma_P^2}$, ignoring all $(\Omega, \omega, e)$ error): **`303 / 313 (96.8%)` still have $W_{95,\mathrm{floor}} > 60\,\mathrm{d}$** (**median floor `483.7 d`**). Only `10 / 313` systems even have an analytical floor `<= 60 d`.
  - Expected TESS transiting yield across all 313 targets: $\sum P_{\rm tr}(\mathrm{MC}) = 3.415 \implies N_{\rm exp} \approx 0.68$ planets spread across `313` washed-out windows.

---

## 3. Conclusion & Next-Step Recommendation (Q18)

Phase 2A did its job in ~15 minutes with **zero light curves downloaded**: it proved that pure Gaia DR4 `nss_two_body_orbit` conjunction windows at `P = 400–2000 d` are washed out (`median 484–651 d`) by `~4–195 d` period/periastron uncertainties and the $180^\circ$ node degeneracy, leaving zero false-alarm leverage over blind TESS monotransits.

**Recommendation to Captain (Q18):**
1. **Halt Campaign 2 photometric scaling** per CW-CR-010's overturn condition (no blind 313-star TESS monotransit sweep; keep Gaia DR4 as a high-value **downstream dossier filter**, where it already caught the `KIC 6946681` binary).
2. **Pivot to designing & calibrating Kepler `v2`** (incorporating `--known-mask`, a recurring-variability stop rule to unlock the `12.0%` 6-pass locked hosts, and the 3 automated forensic dossier checks from `tier1-followup.md`: `SAP_QUALITY == 0`, raw `SAP` vs `PDCSAP`, and `gap_d > 0.5 d`).
