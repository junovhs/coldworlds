# CW-EO-002 Workstream B: Campaign 2 Scoping Brief — Joint Gaia DR4 + Photometry

**Status:** **Science-reviewed** (2026-12-14 UTC, Claude Science answer recorded in §7 below). **No production Gaia search, no target-list freeze, and no tier B/C/D run is authorized yet** — awaiting Captain/Owner authorization under CW-EO-001 §10.1 (queued as Q17 in `CAPTAIN-QUEUE.md`).  
**Date:** 2026-12-13 UTC  
**Authority:** CW-EO-001 §§1.3, 8.1, 10.1; CW-EO-002 §03; CW-CR-006 §3.

---

## 1. Verified Live Gaia DR4 Data Availability & Bulk-Query Feasibility

Verified live against `https://gea.esac.esa.int/tap-server/tap/sync` on 2026-12-13 UTC (`docs/reports/CW-EO-002/gaia-tap-schema.json` + live counts):

| Live `gaiadr4` Table | Verified Row Count | Columns | Operational Role |
|---|---:|---:|---|
| `gaiadr4.gaia_source` | Full DR4 catalog | — | Target astrometry (`parallax`, `pm`, `ruwe`, `astrometric_excess_noise`; note `astrometric_excess_noise_sig` removed in DR4) + 30" neighbourhood |
| `gaiadr4.nss_two_body_orbit` | **5,901,111** | 114 | Full orbital astrometric/SB solutions |
| `gaiadr4.nss_acceleration_astro` | **3,365,947** | — | 7- and 9-parameter nonlinear astrometric accelerations (unresolved outer companions with $P \gtrsim 5$ yr) |
| `gaiadr4.nss_masses` | **4,323,300** | 17 | Derived companion masses (`m2_lower`, `m2_upper`); **1,949** rows have `m2_lower < 0.03` and `m2_upper < 0.08` $M_\odot$ |
| `gaiadr4.all_source_astrometry` / `nss_multiple_orbits` / `nss_multiplicity` | Live (120 DR4 tables total) | — | Epoch-level / multi-companion cross-checks |

- **Bulk-query feasibility:** Synchronous TAP queries succeed in 1–5 s for single-target cone/ID lookups and aggregate counts, but ESA TAP emits transient HTTP 503 rate bursts under rapid back-to-back requests (verified live; mitigated by backoff in `src/gaia_dr4.py`). Bulk crossmatches (e.g., 3,521 Kepler hosts or ~2,000–10,000 TESS targets) must use **batched `IN (...)` or TAP async table uploads** (chunks of 500 `source_id`s with 2 s pacing) and local caching—never per-star synchronous loops.

---

## 2. Comparison of Route 1 vs Route 2

### Route 1 — Host-Anchored (Known Transiting-Planet Hosts + Gaia DR4 → Queue C Photometry)
- **Method:** Crossmatch known Kepler (`3,521` hosts, already matched to Gaia `source_id` in `tic-match.json`) and bright TESS confirmed/TOI hosts (`~6,000` stars) against `gaiadr4.nss_acceleration_astro`, `gaiadr4.nss_two_body_orbit`, `gaiadr4.nss_masses`, and `RUWE > 1.4` excess astrometric noise. For hosts with significant outer-companion astrometry (substellar/planetary mass or unexplained acceleration), inspect archival Kepler/TESS photometry for **weak, single, or double transits (Queue C)**—where the astrometric period/inclination constrains the transit window and breaks the single/double-transit period degeneracy.
- **Estimated pool size after cuts:**
  - Kepler hosts (`3,521`): median $G \approx 14.1$ (`~780` brighter than $G = 13$, where DR4 astrometric sensitivity reaches cold giant masses at $1$–$5\text{ AU}$). Expected `nss_acceleration_astro` + `nss_two_body_orbit` + high-RUWE subsample: **~150–400 hosts** (of which **~20–60** will have substellar/low-mass compatible amplitudes after cutting obvious stellar-mass binaries).
  - Bright TESS hosts ($G < 12$, `~3,000–4,000` hosts): much better Gaia astrometric precision (typically $50$–$200\text{ pc}$ vs Kepler's $300$–$1,000\text{ pc}$). Expected astrometric-anomaly subsample: **~200–500 hosts**.
- **Strengths:** Inner transiting planets already guarantee near-edge-on system geometry (raising outer transit probability by ~3–5× over isotropic stars); leverages ColdWorlds' frozen `event_archive.py` v1 (Queue C pairs) and `dossier.py` v1.1 (Gaia DR4 already wired).
- **Limits:** Kepler hosts are mostly faint/distant ($G \sim 14$), so DR4 astrometric sensitivity on Kepler alone reaches only massive super-Jupiters/brown dwarfs except on the brightest ~500 hosts.

### Route 2 — Gaia-Anchored (DR4 Planetary/Acceleration Candidates → Archival TESS/Kepler Photometry)
- **Method:** Start from `gaiadr4.nss_masses` substellar/planetary candidates (**1,949** systems with `m2_lower < 0.03, m2_upper < 0.08` $M_\odot$) and bright, nearby, uncrowded `gaiadr4.nss_acceleration_astro` dwarfs ($G < 11.5$, $d < 100\text{ pc}$, no bright 30" blend) with high-inclination astrometric orbits ($|\cos i| < 0.15$ where available), then search archival TESS SPOC/FFI (and Kepler/K2 where overlapping) light curves around predicted inferior-conjunction windows for single or double transits.
- **Estimated pool size after cuts:**
  - From `nss_masses` (`1,949` substellar/giant): filtering to TESS-observed bright dwarfs with astrometric inclination near edge-on ($i \approx 90^\circ \pm 10^\circ$) leaves **~50–150 highest-priority targets** (plus **~1,000–3,000** bright nearby `nss_acceleration_astro` dwarfs without solved inclinations).
- **Strengths:** Directly targets the brightest, closest stars in the sky ($G < 11$, $d < 100\text{ pc}$), where Gaia DR4 reaches down to Saturn/Jupiter masses and any transiting cold giant is immediately follow-up-ready for RV and JWST.
- **Limits:** Geometric transit probability at $2$–$5\text{ AU}$ is $\sim 0.1$–$0.2\%$ for isotropic orbits (even with astrometric inclination cuts, $\sigma_i \sim 5^\circ$–$15^\circ$ keeps transit probability ~5–15%), and day-one community teams are already sweeping `nss_two_body_orbit` directly.

---

## 3. Novelty Boundary (Avoiding Day-One `nss_two_body_orbit` Duplication)
- **Hard boundary:** ColdWorlds will **not** claim novelty on a published `gaiadr4.nss_two_body_orbit` planetary candidate solely from its Gaia orbit. Day-one community sweeps will catalog the 1,949 `nss_masses` substellar solutions immediately.
- **ColdWorlds' differentiated niche:**
  1. **Joint transit + astrometry discoveries** where the *transiting* nature (single or double transit in archival Kepler/TESS photometry) is unreported, turning an astrometric-only candidate or unexplained acceleration into a **transiting cold giant** with a true radius, true mass (no $\sin i$ degeneracy), and a checkable future transit prediction (CW-EO-001 §1.2).
  2. **Unexplained `nss_acceleration_astro` + Queue C pairs** around known transiting-planet hosts (Route 1), which day-one `nss_two_body_orbit` sweeps miss because the outer period exceeds Gaia's baseline or lacks a closed two-body solution.

---

## 4. Principal False-Positive Mechanisms & Required Controls
1. **Unresolved stellar/white-dwarf binaries:** Low-mass M-dwarfs, white dwarfs, or equal-mass binaries (photocenter shift cancels!) can mimic substellar astrometric amplitudes. *Control:* require `nss_masses` upper bound + CMD/photometric excess check + Kepler/TESS secondary-eclipse & V-shape checks + RV literature crossmatch.
2. **Perspective acceleration & crowding/blending:** High-proper-motion nearby stars have real perspective acceleration; faint 30" neighbours bias Gaia astrometry and dilute TESS 21" pixels. *Control:* explicit perspective-acceleration subtraction (using radial velocity + proper motion), 30" Gaia DR4 neighbour census (already in `src/gaia_dr4.py`), and difference-image centroiding.
3. **Spurious TESS single-transit dips (scattered light / momentum dumps):** Single dips in TESS are overwhelmingly instrumental. *Control:* never promote a single dip without an independent-extraction check, pixel centroid check, and a **pre-registered false-alarm control set** (time-reflected / shifted-window TESS curves at the exact astrometric inferior-conjunction windows, mirroring DEC-15).

---

## 5. Estimated Compute & Dossier-Review Cost
- **Gaia bulk crossmatch (async TAP):** ~15–30 min wall time (Tier A), < 50 MB cached JSON.
- **Route 1 (Kepler + bright TESS hosts with DR4 anomalies, ~300–500 stars):** Archival targeted window / single-dip search at 16 workers: **~1–2 h** (Tier B). Expected Queue C / single-dip dossier workload: **~15–40 signals** (manageable for Gaia-enriched v1.1 dossiers + blind second review).
- **Route 2 (Edge-on `nss_masses` substellar + bright nearby accelerations, ~100–300 stars):** Targeted inferior-conjunction photometry check in TESS/Kepler: **~1 h** (Tier A/B). Expected dossier workload: **~5–20 signals**.

---

## 6. Recommendation & Science Review Question

**Recommendation:** Prioritize **Route 1 (Host-Anchored)** first—starting with the `3,521` Kepler hosts (already archived with Kepler timestamps and TIC/Gaia IDs) plus bright TESS multi-planet hosts—and pair it with a small, surgical **Route 2 edge-on `nss_masses` transit check** (~50–150 stars) focused strictly on **unreported transits** (not astrometric-only rediscovery).

### Science Review Question (for Claude Science — Approved by Captain CW-CR-009, Ready to Submit)
> **Goal:** Design Campaign 2 to find an unreported *transiting* cold giant by combining live Gaia DR4 astrometry (`nss_two_body_orbit`, `nss_acceleration_astro`, `nss_masses`) with archival Kepler/TESS photometry.  
> **Proposal:** (a) Route 1: crossmatch known Kepler/TESS transiting hosts with DR4 accelerations/orbits and search their photometry for single/double transits (Queue C); (b) Route 2: check the ~50–150 edge-on (`|cos i| < 0.15`) DR4 `nss_masses` substellar candidates (`1,949` total) for unreported transits in TESS/Kepler.  
> **Questions for Science:** (1) What astrometric-window + photometric false-alarm control (analogous to DEC-15) is required before a single transit inside a Gaia inferior-conjunction window can be called an "investigated signal" or "planet candidate"? (2) What bright-host / distance cut makes Route 1 viable on Kepler vs TESS? (3) What result would tell us to stop Campaign 2 rather than scale it? (4) How should we control false positives and selection bias when crossmatching our already-archived `228` `HOSTS-500` Queue C pairs against `gaiadr4.nss_acceleration_astro` / `nss_two_body_orbit`?


---

## 7. Independent Science Review Answer (Claude Science, 2026-12-14 UTC)

### 1. Astrometric-Window + Photometric False-Alarm Control (DEC-15 Analog)

A single dip inside a Gaia DR4 conjunction window cannot be treated like a folded multi-transit detection. Two DR4-specific failure modes have to be baked into the gate before photometric vetting even starts:

- **$180^\circ$ node/periastron degeneracy:** Purely astrometric `Orbital` solutions (`nss_two_body_orbit` and `nss_two_body_orbit_supp`) cannot distinguish $(\Omega, \omega)$ from $(\Omega + \pi, \omega + \pi)$, which swaps inferior conjunction (transit) and superior conjunction (occultation). Unless an `AstroSpectroSB1` solution or external RVs break the sign of $\sin\omega$, both conjunction epochs ($\nu = \pi/2 - \omega$ and $\nu = 3\pi/2 - \omega$) must be searched and counted in the trials factor.
- **Nonlinear error propagation:** Never propagate Campbell element uncertainties independently near $i \approx 90^\circ$. Draw $N_{\rm MC} \ge 10^4$ samples from the Thiele–Innes $(A, B, F, G, P, e, T_p)$ covariance matrix (or directly refit DataLink `EPOCH_ASTROMETRY` when accessible) to form the empirical 95% highest-density conjunction window $W_{95}$ at the photometric epoch $t_{\rm phot}$, and verify the astrometric orbit itself passes $\Delta\chi^2 > 50$ against a 5-parameter fit (FPR $\lesssim 0.03\%$ in `gaiamockplus`), $P \in [400, 2000]\,\mathrm{d}$, `SA_ASTRO_3PSI < 10`, `SA_PHOTO_2PSI < 10`, and `ipd_frac_multi_peak <= 2`.

**Empirical Window-Conditioned FAP:** Run the identical single-transit detector (matched trapezoid/box grid over physically allowed durations) on (a) all out-of-window photometry of the target star, (b) the inverted light curve ($2 - f$) inside and outside $W_{95}$, and (c) 10–20 matched control stars (same $T_{\rm mag}/G$, $T_{\rm eff}$, CDPP bin, and sectors/quarters). Measure the empirical false-alarm rate per unit time $\lambda_{\rm FA}(\mathrm{SNR} \ge S_0)$ and evaluate $\mathrm{FAP}_{\rm win} = 1 - \exp(-\lambda_{\rm FA}(S_0)\,\Delta T_{\rm eff})$, where $\Delta T_{\rm eff}$ is the actual photometric time observed inside $W_{95}$ (summed across both conjunctions for pure astrometric solutions).

**Velocity–Duration Physics Gate:** Because DR4 fixes $(P, e, \omega)$, the orbital velocity at conjunction fixes the maximum central transit duration $T_{14,\max} = \frac{P\sqrt{1-e^2}}{\pi a}\frac{R_\star + R_p}{1 + e\sin\omega_{\rm conj}}$. Any single dip with $T_{14} > 1.3\,T_{14,\max}$ (outside the 99% propagated posterior) is physically inconsistent with the Gaia orbit and must be rejected regardless of SNR.

#### Two-Tier Promotion Gate

| Criterion | Tier 1: **Investigated Signal** | Tier 2: **Planet Candidate** (Single-Transit Astrometric PC) |
| --- | --- | --- |
| **Window alignment** | Midpoint $t_0 \in W_{95}$; window compression $P / W_{95} \ge 4$ | Joint astrometry + transit-time fit gives $\Delta\chi^2_{\rm astro} < 9$ over unconstrained DR4 fit |
| **Photometric SNR & null** | $\mathrm{SNR} \ge 8$ (Kepler) or $\ge 9$ (TESS); exceeds max inverted-flux SNR on same star by $\ge 2$ | $\mathrm{FAP}_{\rm win} < 10^{-3}$ (individual) and campaign Benjamini–Hochberg $q < 0.05$ |
| **Duration & depth** | $T_{14}$ inside 99% Gaia-predicted interval ($0 \le b \le 0.95$); clear of dumps/ramps/SSO crossings | Dilution-corrected $R_p < 1.8\,R_J$; flat-bottomed or grazing fit still consistent with Gaia $i$ |
| **Pixel & blend vetting** | Present in SAP + custom aperture; no background-flux spike | TPF difference-image centroid offset $< 3\sigma$ ($<2''$ Kepler / $<4''$ TESS); no DR4 neighbor capable of depth $\delta$ |
| **Mass / binary check** | `nss_masses` upper bound $< 80\,M_J$; single-star CMD position | `nss_masses` consistent with $< 13\text{–}30\,M_J$; DR4 RVS epoch RVs / secondary-eclipse check rule out stellar EB; TRICERATOPS (with Gaia contrast prior) $\mathrm{FPP} < 0.01$ |

### 2. Bright-Host / Distance Cut for Route 1: Kepler vs. TESS

- **Unified Physical Cut (preferred over flat $d$ cut):** $M_{p,\min}(G, d, M_\star) = \frac{\alpha_{\rm th}(G)\,d}{0.954\,\mathrm{mas}\cdot 4^{2/3}}(M_\star/M_\odot)^{2/3} \le 15\,M_J$.
- **Kepler (Route 1):** $d \le 200\,\mathrm{pc}$ (up to $300\,\mathrm{pc}$ for K/M dwarfs or $10\text{–}30\,M_J$), $G \le 13.0$ ($G \le 13.5$ for M/K dwarfs). Only ~5–8% of Kepler hosts qualify (~100–150 stars); mostly rescues low-SNR/gap-adjacent dips.
- **TESS (Route 1 — main yield driver):** $6.0 \le G \le 12.5$ ($T \le 12.0$), $d \le 150\,\mathrm{pc}$ ($1\text{–}5\,M_J$) / $d \le 250\,\mathrm{pc}$ ($5\text{–}13\,M_J$, up to $300\,\mathrm{pc}$ for $M_\star < 0.7\,M_\odot$), $\ge 3$ sectors or verified TESS overlap with DR4 $W_{95}$.

### 3. Stop / Kill Criteria for Campaign 2

1. **Route 2 Expected-Yield Collapse (Compute Before Downloading Light Curves):** Conditional transit probability $P_{\rm tr \mid |\cos i| < 0.15} \approx 1.5\%$; multiplied by TESS duty cycle $f_{\rm cov} \sim 0.10\text{–}0.25$, expected yield across 50–150 stars is $N_{\rm exp} = \sum_k P_{\rm tr}(k)\,f_{\rm cov}(k) \approx 0.2\text{–}0.6$. **Kill Rule:** if $\sum_k P_{\rm tr}(k)\,f_{\rm cov}(k) < 0.5$, treat Route 2 as a strictly bounded one-off sweep ranked by $(R_\star/a_{\rm conj}) \times f_{\rm cov}$ and **do not scale it**.
2. **Conjunction-Window Washout:** If $>70\%$ of targets have $W_{95} > 60\text{–}90\,\mathrm{d}$ (median $P/W_{95} < 5$), stop scaling unless RVs or DR4 `EPOCH_ASTROMETRY` refits tighten $W_{95}$.
3. **Empirical Null / Stellar-EB Dominance:** If the pilot yields no statistical excess of in-window Tier-1 dips over out-of-window + inverted-flux baseline (Poisson $p > 0.1$), or $>80\%$ resolve into stellar EBs, stop and overhaul the binary pre-filter.
4. **Week-1 DR4 Saturation:** If auditing the top 25–30 highest-$P_{\rm tr}\cdot f_{\rm cov}$ targets across Routes 1 and 2 produces **zero unreported Tier-1 signals**, halt Campaign 2 rather than pushing into fainter, binary-dominated stars.

### 4. False-Positive & Selection-Bias Controls for the 228 Archived `HOSTS-500` Queue C Pairs

1. **Freeze & SHA-256 hash** an immutable manifest of all 228 Queue C event midpoints, durations, depths, and host IDs **before** querying DR4. Match hosts via Gaia `source_id` / DR3–DR4 cross-ID ($|\Delta G| < 0.1\,\mathrm{mag}$) and flag any neighbour within $2''$.
2. **Internal Base-Rate Control Cohort:** Run the identical DR4 crossmatch on the **~272 non-Queue-C `HOSTS-500` hosts** (stratified by $G$, $d$, $T_{\rm eff}$, baseline coverage) and test for excess DR4 match rate (Fisher exact test).
3. **Separate `nss_two_body_orbit` from `nss_acceleration_astro`:**
   - For `nss_two_body_orbit`: run a **1,000$\times$ phase-permutation null** (fixing the 228 Queue C times/durations while randomly shifting DR4 $T_p \bmod P$), and require at least one duotransit alias $P_n = \Delta t / n$ within the DR4 $3\sigma$ period interval.
   - For `nss_acceleration_astro`: never count as phase confirmation; compute dynamical minimum mass $M_{c,\min} \approx 2.65\,M_J (g/\mathrm{mas\,yr^{-2}})(d/100\,\mathrm{pc})(a_{\rm est}/\mathrm{AU})^2$ and quarantine $M_{c,\min} > 30\text{–}80\,M_J$ (or $P < 5.5\,\mathrm{yr}$ unresolved by DR4) as outer stellar/BD companions.
4. **Duplicate-Publication & Tier Accounting:** Log matches already in DR3/HGCA or Week-1 DR4 papers and `nss_two_body_orbit_supp`-only matches separately.

---

## 8. Phase 4A Live Gaia DR4 Tier A Readiness Census (`CW-CR-023` & `OWNER-DIRECTIVE-2026-12-15`)

**Status:** **Sealed & Science-Reviewed** (`2026-12-17T15:57:08Z`, `elapsed_s = 528.04 s`, receipt `docs/reports/PHASE-4A/phase4a-gaia-scoping.json`, `sha256 = a1d431da924dbe7aa67f62433c9e7f5f0f29d14b483603e68a206b5a1ebee6c5`).  
**Binding Boundary Verified:** Aggregate catalogue counts and schema exploration only — **zero** target lists, **zero** candidate sweeps, **zero** target freezes, **zero** science photometry downloaded.  
**Priority Realignment (`OWNER-DIRECTIVE-2026-12-15.md`):** Narrows ColdWorlds to **"findable now" signals** strongly supported from data that already exists (no wait for a future transit), promoting **Lane C** (DR4 astrometric orbits/accelerations crossmatched against unexplained archival Kepler/K2/TESS transit events) and the **archival-evidence subset of Lane B** (bright nearby DR4 substellar orbits corroborated by existing archival photometry or public RVs) above future-transit-only searches.

### 8.1 Live Schema Verification (`CW-CR-023 §3.1`)
Verified live against `https://gea.esac.esa.int/tap-server/tap/sync` across all 16 `gaiadr4.nss*` tables (`docs/reports/PHASE-4A/dr4-schema-verified.md` + `phase4a-gaia-scoping.json`):

| Live `gaiadr4` Table | Verified Rows | Role |
|---|---:|---|
| `gaiadr4.nss_two_body_orbit` | **5,901,111** | Primary two-body orbital solutions (114 cols) |
| `gaiadr4.nss_two_body_orbit_supp` | **37,603** | Supplementary two-body orbital solutions |
| `gaiadr4.nss_masses` | **4,323,300** | Derived companion masses (`m2`, `m2_upper`, `fluxratio`, 17 cols) |
| `gaiadr4.nss_masses_supp` | **34,362** | Supplementary derived masses |
| `gaiadr4.nss_acceleration_astro` | **3,365,947** | 7- and 9-parameter astrometric accelerations (62 cols) |
| `gaiadr4.nss_acceleration_astro_supp` | **6,888** | Supplementary astrometric accelerations |
| `gaiadr4.nss_multiple_orbits` / `_supp` | **16,681** / **1,153** | Hierarchical two-orbit / orbit+acceleration solutions |
| `gaiadr4.nss_orbital_alternative_validation_criteria_k1_a0` | **135,489** | Alternative validation criteria (`k1_a23`: 13,483; `k2_a0`: 1,088) |
| `gaiadr4.nss_resolved_pair` / `nss_multiplicity` | **22,829,105** / **229,083,823** | Resolved-pair & multiplicity cross-checks |

- **Critical Schema Discovery (`GAIA-02`):** `gaiadr4.nss_masses` and `gaiadr4.nss_two_body_orbit` carry **distinct DPAC module `solution_id`s** (e.g., `4329405996008407073` vs `4329405996008423489`). Joining on `m.solution_id = o.solution_id` silently returns **0 rows**; all DR4 joins between `nss_masses` and `nss_two_body_orbit` must join on `source_id` (and deduplicate by `DISTINCT source_id`, since a single source can hold both `Orbital` and `OrbitalAlternative` rows).

### 8.2 Aggregate Population Census (`P = 50–1,000 d`, `CW-CR-023 §3.2`)
- **Total DR4 `nss_two_body_orbit` (`50–1,000 d`):** **`1,986,801`** vs **`249,064`** in Gaia DR3 (**`7.98×` expansion**).
- **By solution class (`50–1,000 d`):** `Orbital` = `1,612,506` | `AstroSpectroSB1` = `141,280` | `SB1` = `124,530` | `OrbitalAlternative` = `59,241` | `OrbitalPoorlyConstrained` = `38,914` | `EclipsingBinary` = `3,219` | `Pulsation` = `2,889` | `SB1ScanAngleK1` = `2,736` | other = `1,486`.
- **By period band (`50–1,000 d`):** `50–100 d`: `103,166` | `100–300 d`: `376,019` | `300–600 d`: `587,401` | `600–1,000 d`: `920,215`.
- **By native parallax distance (`50–1,000 d`):** `d <= 50 pc`: **`2,354`** | `50–100 pc`: **`14,086`** | `100–200 pc`: **`68,895`** (`<= 200 pc` subtotal: **`85,335`**) | `d > 200 pc`: `1,767,172`.
- **All `gaiadr4.nss_masses` mass regimes (`m2 IS NOT NULL`):** `m2 <= 13 M_J`: **`935`** (`m2_upper <= 13 M_J`: **`878`**) | `13–25 M_J`: **`442`** (`<= 25 M_J` subtotal: **`1,377`**) | `25–80 M_J` (BD): **`2,789`** | `> 80 M_J` (stellar): **`554,444`**.

#### Lane-by-Lane Aggregate Breakdown (Live Counts)
| Lane | Population / Metric | Live DR4 Count | Notes |
|---|---|---:|---|
| **Lane A** (Known NEA hosts, `4,526` with Gaia ID) | `nss_two_body_orbit` (all periods / `50–1,000 d`) | **177** / **47** | `2.14×` DR3 (`22` in DR3 `50–1,000 d`) |
| **Lane A** | `nss_masses` (`m2 <= 25 M_J` / `<= 13 M_J`) | **17** / **16** | Nearly all planetary-mass NEA matches are `<= 13 M_J` |
| **Lane A** | `nss_acceleration_astro` / `nss_multiple_orbits` | **237** / **34** | Direct outer-companion / hierarchical pool around known transiting/RV hosts |
| **Lane B** (Nearby bright substellar, `50–1,000 d`, `m2 <= 25 M_J`) | All-sky / Bright & nearby (`G <= 12`, `d <= 200 pc`) | **293** / **170** | `135/170` (`79.4%`) have `m2 <= 13 M_J`; `166/170` (`97.6%`) have `m2_upper <= 25 M_J` |
| **Lane B** (Quality & corroboration slices of the `170`) | `significance >= 10` / RVS epochs (`AstroSpectroSB1`) | **29** / **5** | Strong astrometric SNR cuts `170 → 29`; `147` carry `OrbitalAlternative`, `112` `Orbital`, `5` `AstroSpectroSB1`, `1` `OrbitalPoorlyConstrained` (sources may have >1 row) |
| **Lane C** (Exploratory accelerations) | `nss_acceleration_astro` total / `d <= 200 pc` | **3,365,947** / **71,136** | Acceleration alone does not fix period; requires archival transit/RV anchor |

### 8.3 Novelty Assessment (`CW-CR-023 §3.3`)
- **Gaia DR3 NSS overlap:** Only **`4 / 170` (`2.4%`)** of the bright nearby Lane B substellar sample existed in `gaiadr3.nss_two_body_orbit` (`97.6%` are new to DR4). Across Lane A (`50–1,000 d`), DR4 adds `25` net-new orbital solutions (`47` vs `22` in DR3).
- **NASA Exoplanet Archive overlap:** Only **`6 / 170` (`3.5%`)** of the Lane B bright nearby substellar sample are already confirmed NEA planet hosts (`164` are non-NEA stars).
- **Published companion / day-one duplication boundary:** Because `170` bright nearby `nss_masses` substellar stars are trivial for day-one community teams to list from DR4 alone, ColdWorlds claims **zero novelty** from a DR4 astrometric orbit by itself. Novelty requires **independent archival corroboration** (an unreported archival Kepler/K2/TESS transit matching the DR4 conjunction window, an unreported archival RV orbit/trend corroboration, or an unreported outer companion around a known host).

### 8.4 Contamination Controls (`CW-CR-023 §3.4`)
Live DR4 counts expose five mandatory contamination controls — and prove that one Phase 3 rule must **not** be carried forward mechanically:
1. **Do NOT apply a mechanical `RUWE <= 1.4` cut:** **`120 / 170` (`70.6%`)** of the bright nearby Lane B substellar orbits have `RUWE > 1.4` or `NULL`. Because an unmodeled orbital wobble inflates single-star `RUWE`, carrying forward clean `RUWE <= 1.4` would discard >70% of real astrometric planet signals. Replace single-star `RUWE` with orbital goodness-of-fit (`significance >= 10`, `astrometric_jitter`, `nss_orbital_alternative_validation_criteria`, and `ipd_frac_multi_peak <= 2`).
2. **Low-significance & `OrbitalAlternative` dominance:** Only **`29 / 170` (`17.1%`)** clear `significance >= 10`, and **`147 / 170`** appear in `OrbitalAlternative` (vs `112` in `Orbital`). Any Phase 4B pilot must stratify `Orbital` (`significance >= 10`) separately from `OrbitalAlternative` and `significance < 10`.
3. **Luminous companions & photocentre degeneracy:** Although **`170 / 170`** pass `fluxratio <= 0.01 OR fluxratio IS NULL`, a null `fluxratio` does **not** prove a dark companion (equal-mass binaries cancel photocentre motion and mimic low `m2`). Require CMD/Gaia BP-RP excess checks, `nss_resolved_pair` / 30" neighbour checks, and secondary-eclipse/RV-amplitude bounds.
4. **Annual & half-year scanning aliases:** **`6 / 170` (`3.5%`)** sit inside the `175–190 d` or `345–385 d` alias bands (`164 / 170` outside); exclude or quarantine both alias windows by default.
5. **Hierarchical multiples:** **`11 / 170` (`6.5%`)** of Lane B and **`34`** NEA hosts also appear in `gaiadr4.nss_multiple_orbits`. Cross-check `nss_multiple_orbits` and `nss_multiplicity` before treating any two-body mass as planetary.

### 8.5 Independent Archival Confirmation Leverage (`CW-CR-023 §3.5` & Owner Directive)
Aligned with `OWNER-DIRECTIVE-2026-12-15.md` ("findable now" only, no waiting for future transits):
- **Lane C + Archive-Anchored Hosts (Top Priority):** Crossmatch already-archived unexplained single/double transit events (ColdWorlds' `228` frozen `HOSTS-500` Queue C pairs + public Kepler/K2/TESS mono/duo-transit catalogues) against `gaiadr4.nss_two_body_orbit` and `gaiadr4.nss_acceleration_astro` (with internal non-Queue-C base-rate control and 1,000× phase-permutation null per §7.4).
- **Lane B Archival Corroboration (Co-Top Priority):** Start from the **`29`** high-significance (`significance >= 10`) bright nearby `m2 <= 25 M_J` orbits (especially the **`5`** `AstroSpectroSB1` systems where RVS breaks the $180^\circ$ node degeneracy), compute MC Thiele–Innes conjunction windows $W_{95}$, and check **existing** archival TESS/Kepler/K2 photometry and public RV archives (HARPS/ESO, Keck/HIRES, SOPHIE, Gaia RVS) for corroboration.
- **Lane A Known Planet Hosts (`47` orbits + `237` accelerations + `34` multiples):** High-leverage archival check for outer cold giants around known transiting hosts (near-edge-on geometry raises outer transit probability 3–5×), checking existing Kepler/TESS/RV archives first.

### 8.6 Yield Forecast (`CW-CR-023 §3.6`)
Under the "findable now" archival-evidence-only bar (requiring independent archival transit or RV corroboration, not astrometry alone):

| Scenario | Archival Corroborated Candidates (12-Month Horizon) | Driving Mechanism & Assumptions |
|---|---:|---|
| **Conservative** | **0–1** | Most of the `29` high-significance Lane B orbits are non-transiting ($P_{\rm tr} \sim 1\text{–}3\%$ even after inclination cuts) or already claimed in Week-1 DR4 papers; Queue C × DR4 matches resolve mostly to outer stellar/BD binaries (`M_c,min > 30 M_J`). |
| **Central** | **1–3** | `1–2` archival transit+astrometry or RV+astrometry discoveries from Lane C (`HOSTS-500` Queue C + public TESS/Kepler mono-transits × DR4) plus `0–1` archival-corroborated Lane B/A bright nearby giant (`significance >= 10`, `d <= 200 pc`), prepared as owner-approved ExoFOP/community packages. |
| **Optimistic** | **4–6** | High-inclination subset of the `164` non-NEA Lane B orbits (`29` at `sig >= 10`) yields `1–2` archival TESS/Kepler single-transit matches, plus `2–3` outer companions around Lane A hosts (`47` orbits / `237` accelerations) corroborated by archival RVs/photometry, plus `1` Lane C Queue C match. |

### 8.7 Independent Science Review & `Q31` Referral (`CW-CR-023 §3.7`)
Recorded in `docs/reports/PHASE-4A/science-review-phase4a.md` and submitted as **`Q31`** in `docs/runs/CAPTAIN-QUEUE.md`. No target list, target freeze, or photometry download is authorized until `Q31` is cleared.
