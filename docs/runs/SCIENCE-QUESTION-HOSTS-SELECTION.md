# Claude Science question: the 500-host selection design (L8)

Status: **READY for the owner to send** (drafted 2026-12-13 by the Execution Lead; CW-CR-001 Q4 asked for it). Paste everything below the line into a fresh Claude Science session. Paste the answer back under `## Answer`.

---

You are reviewing a target-selection design for a search for long-period transiting planets (orbital periods of roughly 300 to 730 days and longer) in Kepler photometry. The search runs on known Kepler planet-host stars only. Please judge the design independently. The people who wrote it can't approve their own method.

**Goal.** Choose 500 host stars for a first discovery campaign. Each campaign star is searched for planets that show 3 or more transits in Kepler's four years. Any signal goes through an individual evidence protocol (dossier, orbit-alias tests, source checks, blind second review, a timestamped prediction). Zero discoveries is an admissible result. The selection must be reproducible and fixed before any outcome is seen. Its yield will not be extrapolated to all Kepler stars.

**Plan** (full text: `docs/orders/HOSTS-500-SELECTION.md`, code `src/host_selection.py`):
1. Parent roster: 3,521 confirmed and candidate Kepler planet hosts with at least 8 long-cadence quarters. Removing development-use stars (known-planet recovery and false-positive calibration lists) leaves about **3,278 eligible**. A per-star exposure audit may remove more. Overlap with a 2026 prior long-period search of 1,605 systems (exact list unavailable) is labelled, not excluded.
2. **100 random stars are drawn first** from the eligible pool, by a seeded hash, before any score exists.
3. **400 ranked stars**: an equal-weight (0.25 each) mean of rank percentiles of (a) the number of known planets and candidates on the star, (b) Kepler 12-hour CDPP (lower is better), (c) usable long-cadence quarters, and (d) predicted TESS sensitivity: the expected SNR of a fixed 1,000 ppm, 12 h transit, summed over the sectors that observe the star. A missing value gets the neutral percentile 0.5. Ties are broken by a seeded hash.
4. Blocks run in order: 40 ranked + 10 random, then four blocks of 80 + 20, then 40 + 10, in seeded order within each arm. The campaign stops at the first block for review.
5. A descriptive audit is published but never used as a quota: magnitude, radius, noise, multiplicity, long-period window sensitivity, detector history, prior-search exposure and follow-up opportunity. It also reports, per component, the share of the 400 that the component alone would have chosen.

**Numbers you may need.** Kepler's long-period window: a 300–730 d planet shows 2–5 transits in about 1,470 days, and our detector requires 3 or more good transits. Measured recovery of known planets at 30–730 d is 236/290 (81%) under the frozen v1 pipeline, and about 259/290 with a shorter detrending window under evaluation. Most misses are red-noise stars. Expected new planets in the host pool are low (planning range of a few). One hundred random stars can't measure a rare-rate difference.

**Questions.**
1. *Discoverability versus exhaustion.* Quiet, bright, multi-planet, well-covered systems are easiest to search, and likely the most searched before. Does this ranking risk choosing systems with little left to find? Should multiplicity be weighted down, reversed, or replaced (for example by dynamical room for an outer planet), or should prior-search exposure enter the score rather than only be labelled?
2. *Concentration.* Are equal weights on bounded percentiles enough to stop one attribute from deciding the sample? What concentration-diagnostic value would you treat as a material objection?
3. *TESS value.* Is "expected SNR of a fixed reference transit summed over sectors" a defensible measure of useful later sensitivity for 300–730 d planets? Or should it measure the chance that a predicted transit window falls in TESS coverage, which is what actually tests a prediction?
4. *Comparison integrity.* Is drawing 100 random stars first, with a committed seed, and interleaving both arms in every block enough to keep the comparison honest? What should the random arm's result be allowed to claim?
5. *Missing values and ties.* Is neutral imputation acceptable, or does it favour stars with sparse metadata?

**What would make this a waste.** Tell us plainly if the ranked 400 would very probably be systems already exhausted by earlier long-period searches, so that the random 100 are likely to find as much. Tell us also if the design can't support any statement beyond "we searched these 500 stars". In either case, recommend whether to simplify to a single seeded random 500 (or a stratified one) instead.

---

## Answer
(pending)
