# Independent Science Review — Phase 4A Gaia DR4 Tier A Readiness (`CW-CR-023` / `Q31`)

- **Date:** 2026-12-17 UTC
- **Reviewer Role:** Independent Science Reviewer (per `OWNER-DIRECTIVE-2026-12-15.md` §2 & `CW-CR-023` §3.7)
- **Reviewed Artifacts:**
  - `docs/reports/PHASE-4A/phase4a-gaia-scoping.json` (`sha256: a1d431da924dbe7aa67f62433c9e7f5f0f29d14b483603e68a206b5a1ebee6c5`)
  - `docs/reports/PHASE-4A/dr4-schema-verified.md`
  - `docs/runs/GAIA-SCOPING.md` (§§1–8)
  - `src/phase4a_gaia_scoping.py` & `tests/test_phase4a_gaia_scoping.py`
  - `docs/orders/CW-CR-023.md` & `docs/orders/OWNER-DIRECTIVE-2026-12-15.md`

---

## 1. Verdict

**CONDITIONAL GO** for a strictly bounded, zero-photometry-first **Phase 4B Archival Crossmatch & Feasibility Pilot** (Tier A, aggregate/statistical gates first), subject to the 5 mandatory conditions in §4 below.  
**NO-GO** on any unconditioned all-sky `nss_two_body_orbit` sweep, any `OrbitalAlternative`-only discovery claim, or any science photometry download before pre-registered manifests and null controls are frozen.

---

## 2. Boundary & Data-Integrity Verification

1. **CW-CR-023 hard boundaries upheld:** Verified that `phase4a-gaia-scoping.json` contains **zero `source_id`s, zero target lists, zero candidate sweeps, and zero photometry downloads**. Unit test `tests/test_phase4a_gaia_scoping.py` explicitly asserts zero `source_id` leakage.
2. **Real schema bug caught and fixed before sealing:** Live TAP probing revealed that `gaiadr4.nss_masses` and `gaiadr4.nss_two_body_orbit` carry distinct DPAC `solution_id`s (`4329405996008407073` vs `4329405996008423489`), causing an `AND m.solution_id = o.solution_id` join to silently return `0` rows. Joining on `source_id` with `COUNT(DISTINCT source_id)` recovered the true `293` all-sky (`170` bright nearby) substellar population.
3. **All 7 `CW-CR-023 §3` deliverables present:** Live 16-table schema verification, `50–1,000 d` aggregate census (`1,986,801` DR4 vs `249,064` DR3 = `7.98×`), DR3/NEA/multiple-orbit novelty overlap, contamination controls, archival confirmation leverage, yield forecast (`0–1` / `1–3` / `4–6`), and this review.

---

## 3. Skeptical Scientific Audit — Key Findings & Risks

1. **The `significance >= 10` cliff (`29 / 170` = `17.1%`) is the single most important filter in Lane B:**
   - Out of `170` bright nearby (`G <= 12`, `d <= 200 pc`, `P = 50–1,000 d`, `m2 <= 25 M_J`) sources, **`147`** appear in `OrbitalAlternative` and **`141`** sit below `significance = 10`.
   - Treating the `170` stars as a uniform planetary pool would invite a high false-positive rate from marginal astrometric fits. Phase 4B must split **Tier 1 (`Orbital` / `AstroSpectroSB1` with `significance >= 10`, `N <= 29`)** from **Tier 2 (`OrbitalAlternative` or `significance < 10`)**, and evaluate Tier 1 first.
2. **Mechanical `RUWE <= 1.4` would destroy the sample (`120 / 170` = `70.6%` have `RUWE > 1.4` or `NULL`):**
   - This quantitatively validates `CW-CR-023 §3.4`'s warning: single-star `RUWE` is inflated by the very orbital motion we are looking for. Phase 4B must retire `RUWE <= 1.4` as an exclusion cut and instead use orbital-fit quality (`significance >= 10`, `astrometric_jitter`, `ipd_frac_multi_peak <= 2`, and `nss_orbital_alternative_validation_criteria`).
3. **`fluxratio IS NULL` (`170 / 170` pass `<= 0.01 OR NULL`) is NOT proof of a dark companion:**
   - Pure astrometric `Orbital` solutions typically leave `fluxratio` null; an equal-mass binary produces near-zero photocentre shift and mimics a low `m2`. Every surviving system still requires a CMD photometric-excess check, `nss_resolved_pair` / `30″` neighbour audit, and an RV/secondary-eclipse check before planetary mass is claimed.
4. **Node degeneracy & archival transit probability constrain Lane B yield:**
   - Only **`5 / 170`** bright nearby Lane B sources are `AstroSpectroSB1` (with Gaia RVS epochs breaking the $180^\circ$ $(\Omega, \omega)$ degeneracy). The remaining `Orbital` solutions require searching **both** conjunction epochs ($\nu = \pi/2 - \omega$ and $\nu = 3\pi/2 - \omega$), doubling the trials factor.
   - Expected yield of **`1–3`** archival-corroborated discoveries over 12 months (central; `0–1` conservative) is realistic and well-calibrated to `OWNER-DIRECTIVE-2026-12-15.md` ("several over a year is an acceptable pace").
5. **Lane C (`HOSTS-500` Queue C × DR4) has the sharpest "findable now" leverage—if and only if the base-rate control is enforced:**
   - Known hosts already show `237` DR4 accelerations, `47` `50–1,000 d` orbits, and `34` `nss_multiple_orbits` out of `4,526` NEA hosts (`~5.2%` acceleration base rate). Crossmatching the `228` frozen `HOSTS-500` Queue C pairs against DR4 without comparing against the `~272` non-Queue-C `HOSTS-500` hosts and a `1,000×` phase-permutation null would produce false coincidences.

---

## 4. Mandatory Conditions for Phase 4B Authorization (`Q31`)

1. **Strict "Findable Now" Scope (`OWNER-DIRECTIVE-2026-12-15.md`):** Authorize **two** bounded, archival-only workstreams—no future-transit-only searches:
   - **Workstream 4B-1 (Lane C Priority 1):** Freeze & SHA-256 hash the `228` `HOSTS-500` Queue C pairs + `~272` non-Queue-C control hosts manifest, crossmatch both identically against `gaiadr4.nss_two_body_orbit`, `nss_acceleration_astro`, and `nss_multiple_orbits`, run the Fisher exact base-rate test and `1,000×` phase-permutation null (§7.4), and quarantine any `M_c,min > 30 M_J` stellar/BD accelerations.
   - **Workstream 4B-2 (Lane B Archival Priority 1b):** Restrict first-pass archival corroboration to the **`<= 29`** bright nearby (`G <= 12`, `d <= 200 pc`, `P = 50–1,000 d`, `m2 <= 25 M_J`, `significance >= 10`, outside `175–190 d` & `345–385 d` aliases, excluding `nss_multiple_orbits` & already-confirmed NEA hosts) orbits. Compute MC Thiele–Innes conjunction windows $W_{95}$ ($N_{\rm MC} \ge 10^4$) and check **archival coverage overlap** (`tess-point`/Kepler/K2 + public RV catalogues) *before* downloading any light curves; apply §7.3's stop rule ($\sum P_{\rm tr} \cdot f_{\rm cov} < 0.5$ → bounded one-off audit, do not scale).
2. **Freeze Before Look:** SHA-256 freeze both input manifests and exact cut rules before touching any per-star archival photometry or RV time series.
3. **No Mechanical `RUWE` Cut & No Null-`fluxratio` Assumption:** Enforce orbital goodness-of-fit + CMD/neighbour/RV binary controls per §3.2–3.3.
4. **Tiered Promotion & Public-Claim Gate:** Apply the §7.1 two-tier gate (`Investigated Signal` vs `Planet Candidate`, including velocity–duration $T_{14} \le 1.3\,T_{14,\max}$ and empirical window-conditioned $\mathrm{FAP}_{\rm win} < 10^{-3}$). Never label any object a planet candidate publicly or submit to ExoFOP without explicit owner approval (`OWNER-DIRECTIVE-2026-12-15.md` §1).
5. **Return as `Q32`:** Report sealed Phase 4B-1 null/base-rate results and Phase 4B-2 archival overlap/expected-yield audit before downloading any new science photometry.
