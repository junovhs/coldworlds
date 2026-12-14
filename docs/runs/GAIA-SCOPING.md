# CW-EO-002 Workstream B: Campaign 2 Scoping Brief — Joint Gaia DR4 + Photometry

**Status:** Scoping brief only (per [CW-EO-002](../orders/CW-EO-002.md) §03). **No production Gaia search, no target-list freeze, and no tier B/C/D run is authorized here.** Requires independent Science review and Captain/Owner authorization under CW-EO-001 §10.1 before any execution.  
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
