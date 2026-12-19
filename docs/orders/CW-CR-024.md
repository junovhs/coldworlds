# Captain’s ruling — CW-CR-024 / Q31 (recorded 2026-12-17)

**APPROVED WITH AMENDMENT — Execute Bounded Archival-Only Phase 4B (Lane B Tier-1 `sig >= 10` & Lane A Known-Host Novelty Audit); Reject Redundant Queue C Rerun.**

## 1. Disposition of Q31 & Duplicate-Work Catch

| Proposed Workstream | Ruling | Rationale |
|---|---|---|
| Proposed 4B-1 (`HOSTS-500` Queue C × DR4) | **REJECTED (DUPLICATE)** | Already executed and sealed on live `gaiadr4` in Campaign 2 (`docs/reports/CAMPAIGN-2/pilot-2a.md`, `pilot-2a-leg1.json`): `0 / 228` phase-consistent cold-giant matches, Fisher `p = 0.809` (`NssTwoBodyOrbit`) and `p = 0.567` (`Any_NSS`) vs `315` non-Queue-C controls. Re-running wastes Tier A budget on a closed negative result. |
| **Amended 4B-1 (Lane B Tier-1 `sig >= 10`, `P = 50–1,000 d`)** | **GO — Tier A (Archival Only)** | Campaign 2 only tested `P = 400–2,000 d` (where $W_{95}$ washed out to median `651 d`). Phase 4A opened `50–400 d` and isolated **`<= 29`** high-significance (`significance >= 10`) bright nearby substellar orbits (including **`5` `AstroSpectroSB1`** with Gaia RVS epochs). |
| **Amended 4B-2 (Lane A Known NEA Hosts × DR4 `m2 <= 25 M_J` & `50–1,000 d`)** | **GO — Tier A (Archival Only)** | Phase 4A found **`17`** known NEA planet hosts with DR4 `m2 <= 25 M_J` (`16 <= 13 M_J`) and **`47`** with `50–1,000 d` orbits (`25` net-new vs DR3). Catalogue-level novelty audit against NEA `pscomppars` immediately separates already-known planets from genuinely unreported outer companions around stars with rich existing archival RVs/photometry. |
| Science photometry downloads (TESS/Kepler/K2 FITS) | **NO-GO (GATED)** | Zero light curves downloaded until Phase 4B archival-overlap, window-washout, binary-screen, and novelty receipts are sealed and Science-reviewed as `Q32`. |

## 2. Authorized Execution — Return as Q32

1. **Freeze-Before-Look Pre-Registration:** Write and SHA-256 hash the exact ADQL queries, cut thresholds, alias exclusions (`175–190 d`, `345–385 d`), and stop rules before inspecting per-star archival overlap.
2. **Workstream 4B-1 (Lane B Tier-1 Archival Overlap & Window Audit):**
   - Query live `gaiadr4.nss_two_body_orbit` + `gaiadr4.nss_masses` (joined on `source_id`) + `gaiadr4.gaia_source` for bright nearby (`G <= 12`, `d <= 200 pc`), `P = 50–1,000 d`, `m2 <= 25 M_J`, `significance >= 10`, excluding annual aliases (`175–190 d`, `345–385 d`), `nss_multiple_orbits`, and confirmed NEA hosts.
   - Stratify explicitly by **`P < 400 d` vs `P >= 400 d`** and **`AstroSpectroSB1` vs `Orbital`/`OrbitalAlternative`**.
   - Compute nonlinear Monte Carlo conjunction windows $W_{95}$ ($N_{\rm MC} = 10^4$, both conjunctions for pure `Orbital` solutions, single inferior conjunction for `AstroSpectroSB1` where RVS breaks the $180^\circ$ node degeneracy), geometric transit probability $P_{\rm tr}$, and archival TESS sector footprint via `tess-point` (plus Kepler/K2 footprint check).
   - Record contamination controls without mechanical `RUWE <= 1.4` exclusion: `exoplanet_candidate_hrd_proba`, `lowmass_candidate_hrd_proba`, `fluxratio`, `astrometric_jitter`, `tuwe`, `gof`, `ipd_frac_multi_peak`, `nss_resolved_pair` membership, and `ruwe` (diagnostic only).
   - Evaluate §7.3 stop criteria: conjunction-window washout (`>70%` with $W_{95} > 60\text{–}90$ d or median $P/W_{95} < 5$) and expected archival transit yield ($\sum P_{\rm tr} \cdot f_{\rm cov} < 0.5$).
3. **Workstream 4B-2 (Lane A Known NEA Host Novelty Audit):**
   - Crossmatch the live Lane A DR4 `nss_two_body_orbit` (`P = 50–1,000 d`) and `nss_masses` (`m2 <= 25 M_J`) solutions around NEA confirmed planet hosts against `pscomppars` (`pl_orbper`, `pl_bmassj`, `discoverymethod`, `tran_flag`, `rv_flag`) and `gaiadr3.nss_two_body_orbit`.
   - Classify each DR4 orbit as **Known NEA Match** (DR4 period within `±20%` or `3σ` of a catalogued NEA planet on that host), **Known Binary / Stellar** (`m2 > 25 M_J` or `m2_upper > 30 M_J`), or **Potentially Unreported Substellar Companion** (`m2 <= 25 M_J`, no NEA period match, clean HRD/multiplicity flags).
4. **Independent Science Review & Q32:** Audit sealed Phase 4B receipts (`docs/reports/PHASE-4B/phase4b-gaia-audit.json` + `.sha256`), issue Phase 4C verdict (`GO` / `CONDITIONAL GO` / `NO-GO`), and file `Q32`.

## 3. Binding Boundaries & Unchanged Directives

- **Zero light-curve downloads** in Phase 4B (catalogue/metadata + `tess-point` geometry only).
- **No public planet-candidate claims** and **no external submissions** without explicit owner approval (`OWNER-DIRECTIVE-2026-12-15.md` §1).
- **TOI 2298.01:** `HOLD` unchanged (`2027-02-15 07:37:27 UTC ± 47.8 min`).
