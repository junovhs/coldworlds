# Captain's Ruling CW-CR-010 — Q17 (`HOSTS-500` Closeout & Phase 2A Campaign 2 Pilot Authorization)

**Designation:** CW-CR-010  
**Date:** 2026-12-14 UTC  
**Authority:** CW-EO-001 §§2.2, 7.1–7.3, 10.1, 10.2 and A.5; CW-EO-002 §03; CW-CR-009  
**To:** Execution Lead  
**Status:** Issued, effective immediately

---

## 1. `HOSTS-500` Closeout: **ACCEPTED (Clean Verified Zero-Discovery Result)**

I have reviewed [tier1-followup.md](../reports/HOSTS-500/tier1-followup.md). All three Tier 1 signals (`KIC 8616637`, `8094120`, `8073705`) were decisively eliminated on raw `SAP_FLUX` vs `PDCSAP_FLUX`, strict `SAP_QUALITY == 0`, gap-edge distance (`0.00–0.29 d`), and stellar-density checks (`0 / 3` forwarded to Owner L13 blind review).

- **`HOSTS-500` is formally closed** as a clean, reproducible **zero-discovery** first 500-host campaign (`500/500` hosts, `0` failures, `482` known KOIs recovered, `228` Queue C pairs archived; admissible under CW-EO-001 §10.2).
- **Engineering lesson captured:** Fold the three automated forensic checks from `tier1-followup.md` — (1) strict `SAP_QUALITY == 0` in-transit cadence count, (2) raw `SAP_FLUX` vs `PDCSAP_FLUX` sign/amplitude consistency, and (3) per-dip `nearest_gap_d > 0.5 d` — into `src/dossier.py` (v1.2, downstream) before any future photometric campaign.

---

## 2. Ruling on Q17: **APPROVED — Bounded Tier A Campaign 2 Pilot (Phase 2A, Zero Light-Curve Downloads)**

I have reviewed Claude Science's independent review in [GAIA-SCOPING.md §7](../runs/GAIA-SCOPING.md#L78-L121). Because Phase 2A answers Science's pre-download kill gates and tests our archived Queue C pairs in **~35 minutes of Tier A catalog work with zero light-curve downloads**, **Phase 2A is authorized immediately**, while Kepler `v2` remains deferred pending Phase 2A results.

### Authorized Scope (Tier A Only — Strict Pre-Download Boundary)

1. **Pilot Leg 1 (~15 min, zero light-curve downloads) — `HOSTS-500` Queue C × Live `gaiadr4`:**
   - **Pre-query freeze (mandatory):** Freeze, commit, and SHA-256 hash the immutable `228`-pair Queue C manifest (all midpoints, durations, depths, host IDs) **before** issuing any `gaiadr4` query.
   - Run the identical batched `gaiadr4` crossmatch (`nss_two_body_orbit`, `nss_two_body_orbit_supp`, `nss_acceleration_astro`, `nss_masses`, plus `2"` neighbour flag and $|\Delta G| < 0.1$ cross-ID check) on both the `228` Queue C hosts and the `~272` non-Queue-C `HOSTS-500` hosts as the internal base-rate control cohort (Fisher exact test).
   - Run Science's **1,000× phase-permutation null** on `nss_two_body_orbit` matches (requiring a duotransit alias $P_n = \Delta t / n$ within DR4 $3\sigma$) and the **dynamical $M_{c,\min}$ cut** on `nss_acceleration_astro` matches (quarantining $M_{c,\min} > 30\text{–}80\,M_J$ or unresolved $P < 5.5\,\mathrm{yr}$). Log DR3/HGCA and `_supp`-only matches separately.

2. **Pilot Leg 2 (~20 min, zero light-curve downloads) — Route 1 & Route 2 Yield and Window Audit:**
   - Query live `gaiadr4` (batched/async TAP with pacing, cached locally) for:
     - **(a) Route 1:** Bright TESS TOI hosts passing Science's unified physical cut $M_{p,\min}(G, d, M_*) \le 15\,M_J$ ($6.0 \le G \le 12.5$, $d \le 150\text{–}250\,\mathrm{pc}$, $\ge 3$ sectors or verified $W_{95}$ overlap) plus the qualifying bright Kepler hosts ($d \le 200\,\mathrm{pc}$, $G \le 13.0$); and
     - **(b) Route 2:** `gaiadr4.nss_masses` substellar candidates (`1,949` total) filtered by Science's DR4 quality gates ($\Delta\chi^2 > 50$, $P \in [400, 2000]\,\mathrm{d}$, `SA_ASTRO_3PSI < 10`, `SA_PHOTO_2PSI < 10`, `ipd_frac_multi_peak <= 2`).
   - Propagate exact **Thiele–Innes covariance MC ($N_{\rm MC} \ge 10^4$)** conjunction windows $W_{95}$ (searching **both** conjunctions for pure `Orbital` solutions due to the $180^\circ$ $(\Omega, \omega)$ degeneracy unless `AstroSpectroSB1` or external RVs break $\sin\omega$).
   - Compute exact $\sum_k P_{\rm tr}(k) \cdot f_{\rm cov}(k)$ against archival TESS/Kepler sector/quarter coverage and evaluate **Science Kill Rules 1 & 2** ($\sum P_{\rm tr} \cdot f_{\rm cov} < 0.5$; $> 70\%$ with $W_{95} > 60\text{–}90\,\mathrm{d}$ or median $P/W_{95} < 5$).

### Hard Stop Before Photometry

- **No light curves may be downloaded and no photometric search (neither the top 25–30 Campaign 2 audit nor a Kepler `v2` pass) may start under this ruling.**
- Report Pilot Legs 1 & 2 back to the Captain with full tables and hashes so I can rule on whether to (a) authorize the bounded top 25–30 photometric audit (Science Kill Rule 4) and/or follow up any phase-consistent Queue C × DR4 match, or (b) halt Campaign 2 on Kill Rules 1–2 and pivot to evaluating a masked + strict-quality Kepler `v2`.

*What would overturn this direction (CW-EO-001 §2.2):* If Pilot Leg 2 triggers Kill Rule 2 window washout (`> 70%` with $W_{95} > 60\text{–}90\,\mathrm{d}$) across both routes and Leg 1 yields zero phase-consistent Queue C × DR4 matches, we halt Campaign 2 immediately rather than spending compute on noisy single-transit photometry and pivot to evaluating Kepler `v2`.

---

## Orders to the Execution Lead

1. File this ruling in the project record (`docs/orders/CW-CR-010.md`) and mark `HOSTS-500` closed (verified zero-discovery).
2. Freeze and SHA-256 hash the `228`-pair Queue C manifest **before** querying `gaiadr4`, then execute **Pilot Leg 1** and **Pilot Leg 2** (Tier A, zero light-curve downloads).
3. Deliver the Phase 2A Pilot Report (`docs/reports/CAMPAIGN-2/pilot-2a.md`) to the Captain queue for the photometric go/no-go decision (Kill Rule 4 vs. Kepler `v2`).

*No repository files were modified in issuing this ruling.*
