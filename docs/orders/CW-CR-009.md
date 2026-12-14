# Captain's Ruling CW-CR-009 — Q16 (HOSTS-500 Campaign Review, Tier 1 Follow-Up & Campaign 2 Direction)

**Designation:** CW-CR-009  
**Date:** 2026-12-14 UTC  
**Authority:** CW-EO-001 §§2.2, 7.1–7.3, 8.1, 10.1, 10.2 and A.4–A.5; CW-EO-002 §03  
**To:** Execution Lead (and Owner for Claude Science review / L13)  
**Status:** Issued, effective immediately

---

## Milestone Acknowledgement — `HOSTS-500` Complete

I have reviewed [campaign-report.md](../reports/HOSTS-500/campaign-report.md), [GAIA-SCOPING.md](../runs/GAIA-SCOPING.md), and the Tier 1 dossiers ([plain-8616637.md](../reports/HOSTS-500/dossiers/plain-8616637.md), [plain-8094120.md](../reports/HOSTS-500/dossiers/plain-8094120.md), [plain-8073705.md](../reports/HOSTS-500/dossiers/plain-8073705.md)).

Completing **`500 / 500` production hosts (`550 / 550` jobs, `0` failures, `0` SHA mismatches, `5.30 h`)** under an untouched frozen pipeline, with live Gaia DR4 + pixel v1.1 dossiers on every non-harmonic signal (`11 / 11`), `482` known KOIs recovered, `228` Queue C pairs archived, and an unexplained Queue B rate (`10 / 500 = 2.00%`) matching Gate C's `1.33%` held-out expectation is an exemplary execution of CW-EO-001's first campaign.

---

## Ruling on Q16

### 1. Tier 1 Survivors (`KIC 8616637`, `8094120`, `8073705`): **APPROVED FOR DEEP FOLLOW-UP (Gated Before L13 Blind Review)**

Deep Tier A follow-up is **authorized immediately** on the 3 Tier 1 signals. Because `10/500` Queue B survivors is consistent with Gate C's noise expectation (`~6.7` expected), all three must be treated skeptically as `investigated signal`s until objective elimination checks are complete:

1. **Independent extraction & secondary-phase inspection:** Inspect raw SAP, PDCSAP, and an alternative detrending around every individual dip **and** around the flagged secondary-eclipse phases (`sec SNR = 3.55`, `5.06`, `5.42`).
2. **Fix & verify the `V-vs-flat` sign convention:** [campaign-report.md](../reports/HOSTS-500/campaign-report.md#L87-L89) describes `+26.2` on `KIC 8616637` as "flat-bottomed" while describing `+13.98` and `+8.56` on `8094120` and `8073705` as "V-shape", yet all three dossiers flag `Eclipsing binary on the target`. Verify the exact sign convention in `src/dossier.py` and correct the table before any blind review.
3. **Physical & instrumental checks:**
   - Check stellar radius/density (from Gaia DR4 parallax + photometry) against transit duration (`15.4 h`, `17.0 h`, and especially `KIC 8073705`'s `33.1 h`).
   - Run a detector/channel coincidence check on `KIC 8616637` (`w2` Q12 and `w3` Q16 both on Channel 42 near the Kepler year).
   - Map all surviving ephemerides onto archival TESS cadences (CW-EO-001 §8.1).
4. **L13 gate:** Only signals that survive these objective elimination checks without a decisive EB, blend, or instrumental kill should be forwarded (via `.blind.json`) to the Owner's L13 blind second reviewer. None may be called a `"planet candidate"` before blind review, checkable prediction, and Owner approval (CW-EO-001 §7.1).

### 2. A.5 Strategic Direction & Campaign 2 (`GAIA-SCOPING.md`): **OPTION (c) — Tier 1 Follow-Up + Advance Campaign 2 to Claude Science; Defer Kepler v2 Expansion**

1. **Advance `GAIA-SCOPING.md` to independent Claude Science review (APPROVED):** [GAIA-SCOPING.md](../runs/GAIA-SCOPING.md) is thorough, grounded in verified live `gaiadr4` counts (`5.90M` `nss_two_body_orbit`, `3.37M` `nss_acceleration_astro`, `4.32M` `nss_masses`, `1,949` substellar), and sets the right novelty boundary (unreported *transits* and `nss_acceleration_astro` + Queue C pairs rather than day-one `nss_two_body_orbit` sweeps).
   - **Action for Owner:** Submit the §6 Science review question to Claude Science, adding one fourth sub-question: *(4) How should we control false positives and selection bias when crossmatching our already-archived `228` `HOSTS-500` Queue C pairs against `gaiadr4.nss_acceleration_astro` / `nss_two_body_orbit`?*
   - **Hard boundary retained:** No production Gaia search, no Campaign 2 target-list freeze, and no tier B/C/D Gaia run until Claude Science answers and Captain/Owner sign off (CW-EO-001 §10.1). Read-only development/testing of batched async Gaia TAP crossmatch tooling on development data only is permitted in parallel.
2. **Defer Kepler `v2` (masked + variability-stop) and any second 500-host Kepler expansion:** The `12.0%` (`60/500`) 6-pass lockup census is a valuable empirical finding, and `v2` masking is clearly the right fix *if* we return to Kepler. However, per CW-EO-001 A.5, we will not commit calibration and search compute to a Kepler `v2` or next-500 expansion until (a) Tier 1 follow-up tells us whether `HOSTS-500` yielded a genuine planet candidate, and (b) Claude Science answers `GAIA-SCOPING.md`, allowing an informed yield-per-effort comparison between Campaign 2 (Gaia + photometry) and a masked Kepler `v2`.
3. **Background work:** Low-priority `HOSTS-23` / `HOSTS-05` orbit-engine development may continue under CW-CR-005 Q12 without competing with Tier 1 follow-up.

---

## Mandatory Leadership Review Questions (CW-EO-001 §A)

1. **Which star taught us the most?** `KIC 6946681` (live Gaia DR4 NSS immediately flagged a `2,742 d` wide stellar binary on its first production test) and the Block 2 inner-locked controls (which exposed the `12.0%` 6-pass lockup blind spot on unmasked planet hosts).
2. **What could overturn our interpretation?** Independent SAP/PDCSAP, secondary-phase, and Channel 42 checks could cleanly eliminate all 3 Tier 1 signals (confirming a zero-discovery first block, which is admissible under §10.2) — or confirm a clean planetary transit in one of them, which would raise Kepler yield expectations and strengthen the case for a masked `v2` Kepler pass. Likewise, an adverse Claude Science review of Gaia + TESS single-transit false-alarm control could redirect Campaign 2 back to masked Kepler `v2`.
3. **What is the least costly decisive test?** Running the SAP/PDCSAP + secondary-phase + stellar-radius + Channel 42 check on `KIC 8616637`, `8094120`, and `8073705` (minutes of Tier A compute), while the Owner sends the `GAIA-SCOPING.md` question to Claude Science.

---

## Orders to the Execution Lead

1. File this ruling in the project record (`docs/orders/CW-CR-009.md`).
2. Execute deep Tier A follow-up on `KIC 8616637`, `8094120`, and `8073705` (SAP/PDCSAP, secondary phases, `V-vs-flat` sign verification, stellar-radius/duration check, Channel 42 coincidence, archival TESS check), fix the `V-vs-flat` wording in `campaign-report.md`, and report which (if any) merit Owner L13 blind second review.
3. Append sub-question (4) on Queue C × Gaia crossmatch controls to [GAIA-SCOPING.md §6](../runs/GAIA-SCOPING.md#L70-L73) so it is paste-ready for the Owner to send to Claude Science.
4. Hold any Kepler `v2` calibration/expansion and any production Gaia search until Tier 1 follow-up and Claude Science's Campaign 2 review are in hand.

*No repository files were modified in issuing this ruling.*
