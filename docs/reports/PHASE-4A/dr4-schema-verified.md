# Phase 4A — Live Gaia DR4 NSS Schema Verification (Checkpoint for Pickup)

- **Authority:** [CW-CR-023](../orders/CW-CR-023.md) (Q30 ruling, 2026-12-15)
- **Status:** Phase 3D closure published on `main` (`6ddaeaf`); live Gaia DR4 NSS schema verified below; aggregate census script (`src/phase4a_gaia_scoping.py`) ready to finish (optimize Step 3 `lane_b` into a single `SELECT` / async TAP query to avoid 11 sequential `gaia_source` joins), extend `docs/runs/GAIA-SCOPING.md`, run fresh Independent Science Review, and file `Q31`.

## Verified Live `gaiadr4.nss*` Tables (`https://gea.esac.esa.int/tap-server/tap/sync`)

| Table | Verified Row Count | Key Columns & Units Verified Live |
|---|---:|---|
| `gaiadr4.nss_two_body_orbit` | **5,901,111** | 114 cols: `solution_type`, `period` [d], `eccentricity`, `inclination` [deg], `semi_major_axis` [mas], `a_thiele_innes` [mas], `semi_amplitude_primary` [km/s], `mass_function` [solMass], `significance`, `flags`, `astrometric_jitter` [mas], `n_significant_periods`, `n_edge_observations`, `rv_n_good_obs_primary`, `correlations` + `bit_index` |
| `gaiadr4.nss_two_body_orbit_supp` | **37,603** | Supplementary two-body orbital solutions |
| `gaiadr4.nss_masses` | **4,323,300** | 17 cols: `m1`/`m1_lower`/`m1_upper`/`m1_ref` [solMass], `m2`/`m2_lower`/`m2_upper` [solMass], `fluxratio`/`fluxratio_lower`/`fluxratio_upper` (direct luminous-companion constraint), `lowmass_candidate_hrd_proba`, `flag`, `correlations` |
| `gaiadr4.nss_masses_supp` | **34,362** | Supplementary derived masses |
| `gaiadr4.nss_acceleration_astro` | **3,365,947** | 62 cols: `acceleration_ra`/`dec` [mas yr⁻²], `derivative_acceleration_ra`/`dec` [mas yr⁻³], `significance`, `flags`, `astrometric_excess_noise`, `visibility_periods_used`, `correlations` |
| `gaiadr4.nss_multiple_orbits` | **16,681** | 121 cols: two-orbit + acceleration hierarchical multiple solutions (`period`, `period2`, `inclination`, `inclination2`, `semi_major_axis`, `semi_major_axis2`, `correlations`, `bit_index`) |
| `gaiadr4.nss_orbital_alternative_validation_criteria_k1_a0` | **135,489** | DR4 alternative orbital validation criteria (`k1_a0`, plus `k1_a23` = 13,483 and `k2_a0` = 1,088) |
| `gaiadr4.nss_resolved_pair` / `nss_multiplicity` | **22,829,105** / **229,083,823** | Resolved-pair and multiplicity cross-checks |
