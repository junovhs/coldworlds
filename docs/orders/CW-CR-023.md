# Captain’s ruling — CW-CR-023 / Q30 (recorded 2026-12-15)

**APPROVED — Option 1. Close Phase 3D and pivot to Gaia DR4 astrometric discovery.**

The automatic halt was correct. Stage 2 authorization is revoked. The 14 science hosts remain untouched.

## 1. Phase 3D disposition

| Activity | Ruling |
|---|---|
| Stage 1 calibration | **FAILED — CLOSED** |
| Stage 2 science photometry | **NO-GO** |
| Detector redesign and retuning | **DEFERRED** |
| Fresh 600-host calibration | **NOT AUTHORIZED** |
| Negative calibration publication | **AUTHORIZED** |
| Gaia DR4 campaign readiness | **GO — Tier A** |

- Preserve the frozen implementation, receipts and measured results. Document the common-mode dictionary-key defect (`n_flagged_ge_3sigma` vs `n_flagged`) prominently. The five survivors are the observed result of the implemented pipeline with incomplete common-mode evaluation; do not characterize them as a fully validated end-to-end false-alarm estimate.
- Preserve the isolation-veto completeness explanation as a hypothesis unless demonstrated through recorded rejection reasons.
- Negative detector-calibration result only; no inference about planet occurrence in the 14 science hosts is warranted.

## 2. Strategic direction — Phase 4A

Gaia DR4 astrometric giant companions with independent photometric and spectroscopic corroboration (`gaiadr4.nss_two_body_orbit`, `gaiadr4.nss_masses`, `gaiadr4.nss_acceleration_astro`, `gaiadr4.nss_multiple_orbits`, and supplementary tables).

| Lane | Scientific objective | Priority |
|---|---|---:|
| **A** | Astrometric orbital solutions around known planet hosts | **1** |
| **B** | Nearby bright stars with plausible planetary-mass orbital solutions and independent archival evidence | **2** |
| **C** | Astrometric accelerations combined with unexplained archival transit events (exploratory) | **3** |

## 3. Authorized execution — return as Q31

Extend `docs/runs/GAIA-SCOPING.md` under `CW-EO-002` with Tier A readiness work:
1. Live schema verification (`nss_two_body_orbit`, `nss_masses`, `nss_acceleration_astro`, `nss_multiple_orbits`).
2. Aggregate population census (`P = 50–1,000 d` by distance, brightness, period, solution class, mass constraints).
3. Novelty assessment (overlap with Gaia DR3 NSS, NASA Exoplanet Archive, known binaries, published companion catalogues).
4. Contamination controls (luminous companions, photocentre degeneracy, inclination uncertainty, annual aliases, spurious fits, hierarchical multiples; do not carry forward clean-RUWE mechanically).
5. Independent confirmation leverage (archival RVs, TESS/Kepler coverage, prospective follow-up).
6. Yield forecast (conservative, central, optimistic).
7. Fresh independent Science review before returning as `Q31`.

**Binding boundaries:**
- Aggregate catalogue queries and schema exploration only.
- No production candidate sweep, ranked target list, target freeze, or new science photometry downloads.
- No assumption that an NSS orbital solution establishes planetary mass.
- Publish Phase 3D closure and dashboard transition before substantive Phase 4A work.

## 4. TOI 2298.01

HOLD unchanged (`planet_candidate: false`, frozen prediction `2027-02-15 07:37:27 UTC ± 47.8 min`).
