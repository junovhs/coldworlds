# Captain’s Ruling CW-CR-014 — Q21: Strategic Direction for Campaign 3 (Option B: TESS Bright Multi-Sector / CVZ Years 1–7)

**Designation:** CW-CR-014  
**Date:** 2026-12-14 UTC  
**Authority:** CW-EO-001 §§1.1–1.3, 2.1–2.4, 5.3, 10.1–10.4; CW-CR-013  
**To:** Execution Lead  
**Status:** Issued and binding; Option B authorized for Tier A zero-download scoping brief only (no light-curve downloads or pilot runs until Kill Rules 1–3 clear and Independent Science Review signs off).

---

**Ruling: Authorize Option B (TESS Bright Multi-Sector / CVZ Years 1–7 Long-Period Campaign) as ColdWorlds' primary next discovery lane, gated behind a Tier A zero-download scoping and saturation brief.** Option A is parked; Option C is deferred as a standalone lane and folded into Option B only as a downstream priority tag.

## Strategic Comparison

| Criterion | Option A: Kepler Remaining 2,778 | Option B: TESS Bright Multi-Sector / CVZ (S1–S82+) | Option C: TTV-Guided Outer Companions |
| --- | --- | --- | --- |
| **Photometric Floor** | ~30–80 ppm CDPP (sub-Neptune capable) | ~200–500 ppm (giant-planet biased, $R_p \gtrsim 4\text{–}6\,R_\oplus$) | Host-dependent (Kepler or TESS) |
| **Literature Saturation** | **Severe.** Frozen since 2013; 0/440 unlocked in HOSTS-500; ~12% masked pocket is small (~333 hosts) | **Moderate / Uneven.** Years 1–4 well-mined, but S50–S82+ revisits actively convert old single transits into duotransits | **High in Kepler**; narrow sample with high modeling degeneracy |
| **Confirmability (CW-EO-001 §1.1–1.2)** | **Weak.** $G = 13\text{–}15$ hosts and 13+ yr ephemeris drift block ground RV/transit verification | **Strong.** $T_{\text{mag}} \le 11.5\text{–}12.0$ enables RV, ground transit recovery, and Gaia DR4 astrometry ($d \lesssim 200\text{ pc}$) | Moderate, but requires N-body inversion before transit check |
| **Primary Failure Mode** | Spending a full cycle confirming Kepler saturation on unconfirmable faint candidates | TESS 21″ pixel blends (BEBs), momentum dumps, and sparse sector window functions | Over-parameterized TTV fits without a null-calibrated baseline |
| **Verdict** | **Park** | **Authorize (Tier A Scoping First)** | **Defer (Tag-Only)** |

## Why Option B Wins Before Science Review

* **Falsifiability beats raw ppm.** A $G = 14.5$ Kepler duotransit with a 2-year period alias is almost impossible to independently confirm or refute in 2027. A bright TESS target ($T_{\text{mag}} \le 11.5$) with a fresh Year 5–7 epoch can be tested with ground-based RV reconnaissance, targeted transit recovery, and Gaia DR4 RUWE/acceleration constraints.
* **Sectors 50–82+ create a real novelty wedge.** Rather than competing head-on with 10+ years of Kepler sweeps, TESS's multi-year revisits turn archival Year 1–4 monotransits into constrained duotransits and add fresh high-latitude baseline that automated SPOC/QLP pipelines routinely miss across multi-year gaps.
* **CW-CR-013 hardened the exact tooling TESS needs.** Because TESS has higher correlated systematics than Kepler, enforcing Pont+2006 red-noise $\beta$, trapezoid duration bounds (`[0.35, 1.6] × T14_circ`), quality bitmasks, raw-SAP consistency, and `gap_d > 0.5 d` from day 1 directly addresses TESS's main false-alarm sources.
* **Option A's empirical prior is already flashing red.** HOSTS-500 returned 0/440 unlocked 3-transit discoveries, and CW-CR-013 showed that surviving low-SNR Kepler duotransits are heavily contaminated by $\beta = 3\text{–}5$ stellar modulation. Re-entering Kepler before auditing TESS's unmined bright baseline has poor expected value.

---

## Tier A Scoping Brief Requirements (Zero Light-Curve Downloads)

Before submitting the full preregistered package to Independent Science Review—or downloading a single light curve—the Tier A brief for Option B must deliver five catalog-only outputs:

1. **Target Pool & Baseline Census:** Exact counts of bright stars ($T_{\text{mag}} \le 11.5$ and $\le 12.0$, dwarf/subgiant cuts via TIC/Gaia) with $\ge 6$ and $\ge 10$ TESS sectors across Sectors 1–82+, split by CVZ vs. non-CVZ and by SPOC 2-min vs. FFI (QLP/TESS-SPOC) coverage.
2. **Novelty & Saturation Audit:** Crossmatch against TOIs, CTOIs, and published TESS monotransit/duotransit catalogs (e.g., Gill/NGTS, Cooke, Dong, Yao, Planet Hunters TESS) to isolate (a) Year 1–4 monotransits with newly available S50–S82+ revisit windows and (b) high-sector bright targets with unsearched S50–S82+ coverage.
3. **Red-Noise-Penalized Yield Estimate:** Analytical detection sensitivity ($R_p$ vs. $P \in [50, 1000]\text{ d}$) incorporating TESS sector window functions and an explicit day-1 red-noise penalty ($\beta = 1.5\text{–}3.0$) rather than white-noise CDPP alone.
4. **TESS-Specific Day-1 Vetting Gates:** Carry over all CW-CR-013 rules verbatim and add three TESS-mandatory gates to the preregistered design:
   * **21″ Pixel Crowding & Blend Control:** Difference-image / centroid-offset vetting plus Gaia DR4 60″ neighbor dilution audit (upgraded from Kepler's 30″ cone).
   * **Spacecraft Systematics Guard:** Explicit masking of TESS `QUALITY != 0`, momentum dumps, Earth/Moon scattered-light ramps, and 13.7-day orbit-edge buffers (`gap_d > 0.5 d`).
   * **TTV Priority Tag (Option C fold-in):** Flag any bright TESS multi-planet host in the pool with published TTVs for prioritized inspection without building a separate TTV inversion pipeline.
5. **Confirmation Leverage Breakdown:** Fraction of the final target pool with $d \le 200\text{ pc}$ (viable Gaia DR4 astrometry/RUWE) and $V/G \le 12.0$ (viable ground-based RV/transit follow-up).

## Proposed Tier A Kill Rules (Pre-Review Stop Gates)

* **Kill Rule 1 (Saturation):** If $> 85\%$ of the unblended $N_{\text{sec}} \ge 10$, $T_{\text{mag}} \le 11.5$ pool has already been systematically searched through S50–S82+ in public TOI/CTOI/duotransit releases, restrict the lane strictly to the unsearched delta or halt.
* **Kill Rule 2 (Red-Noise Yield):** If the $\beta$-penalized analytical yield of *unreported* detectable long-period planets ($R_p \ge 4\,R_\oplus$) across the unsearched pool drops below 1.0 expected discovery, halt before pilot photometry.
* **Kill Rule 3 (Crowding Collapse):** If galactic-plane crowding and 60″ Gaia neighbor dilution eliminate enough of the high-sector bright pool to push expected unblended yield below threshold, enforce a $|b|$ latitude cut and re-check Kill Rule 2 before proceeding.

Proceed with drafting the Option B Tier A scoping brief under an on-main pre-look freeze; no photometry downloads or pilot runs until the brief clears these three gates and Independent Science Review signs off.
