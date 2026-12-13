# Executive Order 002: Gaia DR4 Dossier Integration & Joint Discovery Scoping

**CW-EO-002 · Version 1.0 · 13 December 2026 UTC**  
**Issued by:** Project Captain, at the Owner's direction  
**To:** Execution Lead  
**Authority:** CW-EO-001 §§1.3, 2.1, 2.2, 8.1 and 10.1  
**Precedence:** Supplements [CW-EO-001](CW-EO-001.md). Does not amend CW-EO-001's evidentiary standards, frozen launch artifacts, or the 500-host Kepler campaign.

---

## 01 Protect the 500-Host Launch

1. **Zero interference with `HOSTS-500`.** The first 500-host Kepler discovery campaign remains the immediate operational priority. Nothing in this order modifies `PIPELINE-FREEZE-V1.json`, `selection-frozen.json`, `vetting-v1-rule-1.json`, or Block 1 launch readiness.
2. **Gaia enrichment is strictly downstream.** All Gaia work under §2 operates in the post-search dossier and follow-up layer only. It must not alter the frozen `v1` search, Stage-1 vetting, or `R6` reproducibility path.

---

## 02 Workstream A — Wire Gaia DR4 into Candidate Dossiers (Immediate, Parallel, Tier A)

Execute in parallel with `HOSTS-500` launch preparation and Block 1 execution:

1. **Verify live ESA Gaia TAP tables.** Test [src/gaia_dr4.py](../../src/gaia_dr4.py) against the live ESA Gaia TAP server and record the exact available tables and schemas for `gaiadr4` (`gaia_source`, `nss_two_body_orbit`, `nss_acceleration_astro`, `nss_masses`, and any exposed epoch-astrometry tables).
   - If a `gaiadr4` table is unavailable or renamed on the live endpoint, record the exact TAP schema response and fall back to `gaiadr3` with explicit release tagging. **Never silently substitute catalogues.**
2. **Integrate Gaia checks into `src/dossier.py` (v1.1 / enrichment layer).** For every Queue A, Queue B, and promoted Queue C survivor, automatically query and cache:
   - **Target astrometry:** `source_id`, parallax, proper motion, `phot_g_mean_mag`, `RUWE`, and astrometric excess noise.
   - **Resolved neighbourhood (within 30"):** Angular separations, $\Delta G$, and parallaxes/proper motions of nearby stars for dilution and background eclipsing-binary checks.
   - **Non-single-star (NSS) records:** Any matching rows in `nss_two_body_orbit`, `nss_acceleration_astro`, and `nss_masses` (to reject stellar-mass companions or supply independent astrometric support / companion mass upper limits per CW-EO-001 §8.1).
   - **Provenance & blinding:** Record the Gaia release, table names, `source_id`, and query UTC timestamp in the dossier. Include objective Gaia measurements in `.blind.json`, while keeping any automated disposition withheld.
3. **Rehearsal test.** Run the Gaia-enriched dossier on at least three development cases (one known planet, one known eclipsing binary / false positive, and one null/ambiguous case) and add unit/integration tests covering missing NSS entries, TAP timeouts, and release-tag provenance.

---

## 03 Workstream B — Scope Campaign 2: Joint Gaia + Photometry (After Block 1 Report)

**Do not begin until `HOSTS-500` Block 1's §10.2 report is delivered.** Then prepare a concise scoping brief (`docs/runs/GAIA-SCOPING.md`) for Captain and independent Science review comparing two joint cold-giant discovery routes:

1. **Route 1 (Host-anchored):** Search known Kepler/TESS transiting-planet hosts for outer cold-giant companions using Gaia DR4 astrometry/accelerations, then cross-check archival Kepler/TESS photometry for weak, single, or double transits (Queue C).
2. **Route 2 (Gaia-anchored):** Crossmatch Gaia DR4 planetary-mass astrometric candidates or unexplained accelerations against archival TESS/Kepler photometry to identify single- or double-transit systems where astrometry + photometry jointly constrain period and mass.

The scoping brief must establish:
- Verified live Gaia DR4 data availability, table schemas, and bulk-query feasibility.
- Candidate pool sizes after quality, crowding, and brightness cuts.
- **Novelty boundary:** How ColdWorlds avoids duplicating day-one bulk sweeps of published `nss_two_body_orbit` catalogues.
- Principal false-positive mechanisms (unresolved binaries, perspective acceleration, blending) and required controls.
- Estimated compute and dossier-review cost.

**Hard boundary:** This order authorizes **scoping only** for Campaign 2. No production Gaia search, no target-list freeze, and no tier B/C/D run may start without independent Science review and Captain/Owner authorization under CW-EO-001 §10.1.

---

## 04 Filing and Reporting

1. File this order verbatim as `docs/orders/CW-EO-002.md` and link it from `README.md` and `docs/orders/CW-EO-001.md` as a supplemental order.
2. Report Workstream A verification results (live Gaia TAP schema status and rehearsal output) in your next status update or alongside the `HOSTS-500` Block 1 report.

*Issued for ColdWorlds · Project Captain · CW-EO-002 v1.0 · 2026-12-13 UTC*
