# Phase 4B — archival-only Gaia DR4 audit (CW-CR-024) — results and Q32

Execution Lead, 2026-12-18. Run on the frozen manifest (`phase4b-freeze-manifest.json`, sha256 `563acc41…`, frozen 2026-12-17T17:42:14Z, verified unchanged before the run). Sealed output: `phase4b-gaia-audit.json` (sha256 in `phase4b-gaia-audit.sha256`), generated 2026-12-19T05:33:59Z, 88.7 s, **zero photometry downloaded**.

## 1. Bugs fixed before the sealed run (code only; no cut, query or stop rule changed)

The 17 Dec script had never been run. Four defects were found and fixed, each with a regression test that fails on the old code (`tests/test_phase4b_gaia_audit.py`):

1. **Thiele–Innes inversion put ω exactly 90° off** (`atan2(B+F, G−A)` instead of `atan2(−B−F, A−G)`). Affects 4 of 25 Lane B orbits (the other 21 use catalogue Campbell elements).
2. **TESS coverage read tess-point's CCD column as the sector.** The Kepler field came back as sectors 1–4. Every coverage figure would have been wrong.
3. **19-digit Gaia source_ids were parsed through `float`,** changing the ID. Every ID-set lookup (multiple-orbit and known-host exclusions, DR3 novelty, resolved pairs) silently failed, and Lane A crashed.
4. **The run re-wrote the freeze manifest** with a new timestamp. It now verifies the frozen file and refuses to run if code and manifest differ.

Two conservative choices, both open for the reviewer: (a) AstroSpectroSB1 orbits solved through Thiele–Innes keep **both** conjunctions, because Thiele–Innes fixes ω only modulo 180°, so the RV information is not carried into the samples (no SB1 survived the cuts, so this changed nothing); (b) the archival TESS limit was raised from sector 86 to **96**, the latest public FFI sector per MAST TESSCut (measured 2026-12-18; this is a coverage constant, not a frozen cut).

## 2. Workstream 4B-1 — 25 strong, bright, nearby substellar orbits: STOP (both pre-registered rules fire)

- 29 sources pass the frozen query (matches the Phase 4A census exactly). 4 excluded (2 known planet hosts, 2 in the multiple-orbit table). **25 audited:** 21 Orbital, 4 OrbitalAlternative, 0 AstroSpectroSB1. 2 at 50–400 d, 23 at 400–1,000 d. None in DR3's non-single-star tables, none in the Kepler field.
- **Expected archival transits, summed over all 25: 0.039** (rule: < 0.5 → stop). 50–400 d: 0.010; 400–1,000 d: 0.030.
- **Window washout: 25/25 have W95 > 60 d; median P/W95 = 1.76** (rule: > 70% or < 5 → stop).
- **Why it fails is geometry, not window width.** Gaia measures these inclinations to a few degrees, and most are far from edge-on. At a/R★ ≈ 300–500 a transit needs i within ~0.2° of 90°. The five nearest edge-on (319.8 d at 93±4.5°, 892 d at 96±5°, 924.6 d at 88±3°, 942 d at 88±3°, 995 d at 92±3.5°) give P_tr ≈ 2–4% each. Ignoring Gaia's element correlations can widen windows, but cannot move the yield from 0.04 to 0.5.
- RUWE is null for 24/25 in DR4 `gaia_source`. The Phase 4A "71% have RUWE > 1.4 or null" figure is therefore mostly nulls, not evidence of high RUWE.

## 3. Workstream 4B-2 — known planet hosts with a DR4 orbit: one strong lead

59 known hosts have a DR4 orbit at 50–1,000 d or a companion ≤ 25 M_J. 45 match a catalogued planet; 1 is stellar (BEBOP-4 A, 485 M_J at 72 d); 9 have no mass solution (mostly low-significance OrbitalAlternative); **4 are flagged as possibly unreported substellar companions:**

| Host | DR4 period (d) | m2 (M_J) | Significance | Solution | Known planets | Read |
|---|---|---|---|---|---|---|
| **TIC 390586021** | **828 ± 10.5** | **9.9** (upper 10.5) | **15.2** | Orbital | b: 2.75 d transiting, 0.027 M_J | Strongest. e = 0.54, i = 96.6°, 115 pc, not in DR3 |
| TOI-1260 | 1595 ± 195 | 2.8 | 9.3 | Orbital | three small transiting planets (3.1, 7.5, 16.6 d) | Below significance 10; period ~ DR4 baseline |
| TOI-1533 | 2290 ± 189 | 9.1 | 8.7 | OrbitalAlternative | two small transiting planets | Weak; period beyond baseline |
| TOI-2537 | 1416 ± 72 | 7.5 | 10.6 | Orbital | c: 1920 d, 7.2 M_J (RV) | **Almost certainly TOI-2537 c.** Same mass; the period misses the frozen 20% match only because DR4's ~5.5-yr baseline cannot pin down a 1,920-d orbit |

None of these is a candidate; they are leads for the archival check below. DR4 has been public only a few weeks, so others may already be writing up TIC 390586021; a literature and ExoFOP check comes first.

## 4. Recommendation (Q32)

1. **Close 4B-1's photometric route** as a published negative: archival photometry cannot test the 25 strong orbits (expected 0.04 transits).
2. **Open a bounded archival radial-velocity check (Tier A, no photometry):** TIC 390586021 first, then TOI-1260 and TOI-1533. Their inner planets have published masses, so public RV time series exist. A 9.9 M_J companion at 828 d around this star should give K ≈ 250–320 m/s (host mass 1.0–0.7 M☉), which would be obvious in RVs spanning more than a few months. Compare the published RVs (and any reported trend) with the RV curve the DR4 orbit predicts. Agreement = an archival-corroborated companion (dossier, then owner decision on any submission); no trend where one is required = the DR4 solution is wrong.
3. **Optional, same method:** an RV-archive check of the 25 Lane B stars (G ≤ 12, ≤ 200 pc). Many bright nearby stars have archival RVs, and a 5–25 M_J companion gives K of 100–1,000 m/s.

## 5. Paste-ready question for Gemini (Captain and independent science reviewer)

---

You ruled on Q31 (ColdWorlds, long-period giant planets and companions; owner directive: only "findable now" evidence from existing archives). We ran your bounded archival-only Phase 4B on its frozen manifest, with zero photometry downloaded. Please review the result and rule.

**Bugs found and fixed before the sealed run** (code only; no cut or stop rule changed; each has a regression test): ω from the Thiele–Innes inversion was exactly 90° off (affects 4 of 25 orbits); TESS coverage read tess-point's CCD column as the sector; 19-digit Gaia source IDs were rounded through floats, so the multiple-orbit and known-host exclusions silently failed; the script re-wrote the freeze manifest on each run (it now verifies it instead). We also kept both conjunctions for AstroSpectroSB1 orbits solved via Thiele–Innes (ω only known mod 180°; none survived the cuts) and counted archival TESS through sector 96, the latest public one.

**4B-1 (bright nearby DR4 orbits, G ≤ 12, d ≤ 200 pc, P 50–1,000 d, m2 ≤ 25 M_J, significance ≥ 10):** 29 pass (matching the earlier census), 4 excluded (2 known hosts, 2 multiple-orbit), 25 audited (21 Orbital, 4 OrbitalAlternative; 23 at P > 400 d). Summed expected archival transits = 0.039 (stop rule < 0.5); 25/25 have 95% conjunction windows > 60 d, median P/W95 = 1.76 (stop rule). The cause is geometry: inclinations are measured to a few degrees and most are far from 90°, while a/R★ ≈ 300–500 needs i within ~0.2° of 90°; the five nearest edge-on give P_tr ≈ 2–4% each. Also, RUWE is null for 24/25 in DR4, so the earlier "71% RUWE > 1.4 or null" figure is mostly nulls.

**4B-2 (known planet hosts × DR4):** 59 hosts; 45 match catalogued planets, 1 stellar companion, 9 without mass solutions, 4 flagged unreported: **TIC 390586021** (828 ± 10.5 d, 9.9 M_J, significance 15.2, Orbital, e = 0.54, i = 96.6°, 115 pc, not in DR3; known planet: a 2.75 d transiting sub-Neptune with a measured mass); TOI-1260 (1595 ± 195 d, 2.8 M_J, significance 9.3); TOI-1533 (2290 ± 189 d, 9.1 M_J, significance 8.7, OrbitalAlternative); TOI-2537 (1416 ± 72 d, 7.5 M_J), which we think is the known RV planet c (1920 d, 7.2 M_J) with a baseline-limited DR4 period.

**Our recommendation:** close the photometric route for 4B-1 as a negative; open a bounded archival RV check (no photometry): literature and ExoFOP novelty check, then compare published RVs for TIC 390586021 (expected K ≈ 250–320 m/s), then TOI-1260 and TOI-1533, with the RV curve predicted by the DR4 orbit.

**Questions:**
1. Do you accept the four fixes, and do they need any further check before results are relied on?
2. Do you agree 4B-1's photometric route is closed, or is there a reason to treat Gaia element correlations before closing it?
3. Should TOI-2537's DR4 orbit be reclassified as known planet c despite the 26% period difference? What rule should replace the fixed 20% match when P approaches the DR4 baseline?
4. Do you authorize the archival RV check for TIC 390586021, TOI-1260 and TOI-1533? What agreement test (for example, χ² of published RVs against the DR4-predicted curve with K, phase and trend free or fixed) and what result would count as corroboration versus refutation?
5. Should the same RV-archive check be extended to the 25 Lane B stars, or held until the three-host check reports?
6. What result would tell us to stop the Gaia route altogether?

---

## Answer

*(pending: paste Gemini's ruling here; the Execution Lead checks every number against live data before acting)*
