# Claude Science question: the 500-host selection design (L8)

Status: **ANSWERED 2026-12-13** (pasted by the owner): material revisions required before selection; design kept. Applied as method v1 ([HOSTS-500-SELECTION.md](../orders/HOSTS-500-SELECTION.md)). The question was drafted 2026-12-13 by the Execution Lead, as CW-CR-001 Q4 asked. Paste everything below the line into a fresh Claude Science session. Paste the answer back under `## Answer`.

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
Claude Science, 2026-12-13, pasted by the owner. Summary of the review as recorded. The full text is in the owner's session; the binding points are below.

**Verdict: revise before approval. Keep the 400 ranked + 100 random design.** Not a waste. There is no evidence that previous searches exhausted the favourable systems, or that a random sample would find as much. **Do not simplify to a random 500.**

Material objections:
1. **Kepler coverage.** Counting usable quarters is weak near the three-transit edge. With continuous coverage over B = 1,470 d, a randomly phased planet shows ≥ 3 transits with probability W₃(P) = max(0, min(1, B/P − 2)): 100% to 490 d, 94% at 500 d, 67% at 550, 45% at 600, 26% at 650, 10% at 700, 1.4% at 730, and 0 from 735 d. Replace it with a cadence-derived window: valid-cadence mask, a frozen 300–730 d grid, uniform phases, the detector's observed-transit definition, a log-uniform period weighting, and sub-bands 300–450, 450–600 and 600–730 published.
2. **TESS.** SNR summed over sectors rewards sensitivity, not opportunity. One 27.4 d sector catches a 500 d transit about 5.5% of the time. Score the conditional probability F = Σ w K·T / Σ w K of a usable later transit, given the Kepler three-transit window. The 1,000 ppm, 12 h reference event is acceptable if it is judged per event, with dilution and noise where available, SPOC/FFI deduplicated, archived vs scheduled kept apart, and never used as an orbit exclusion. Otherwise demote it; don't keep 25% on the v0 metric.
3. **Concentration.** Equal bounded weights help but aren't enough, because correlated components (CDPP, TESS and brightness) vote twice. `concentration()` broke component ties by KIC, which gives false reassurance for discrete attributes (required fix). Report the seeded overlap, the expected/min/max under boundary ties, and category enrichment. Thresholds (engineering judgements): < 60% acceptable, 60–75% investigate, 75–85% material concern, > 85% strong objection; independent reference 400/3,178 = 12.6%. Also leave-one-component-out (> 40% replaced: investigate), rank correlations, and the overlap with a CDPP+TESS-only ranking. Specify them before selection and compute them once; never use them to iterate weights.

Other points:
- **Multiplicity:** keep it positive, but reduce and cap it (1 / 2 / 3+). Don't reverse it or replace it with dynamical room.
- **Prior-search exposure:** a diagnostic, in four classes (documented, probable, unlikely, unknown). Reconstruct Hansen & Dittmann's probable membership from their published selection (Holczer catalogue; the six-day cut, with both readings recorded). Add a penalty only with evidence about remaining recovery prospects.
- **Comparison integrity:** the random-first draw, seed and blocks are sound. Add: eligibility frozen independently of the draw, identical rules for both arms, arm membership hidden from reviewers where practical, every assigned star retained with no discretionary replacements. The random arm describes the eligible population and common outcomes. It cannot establish a rare-yield advantage: with 3 discoverable systems in 3,278, P(none in the random 100) = 91.1%, and 0/100 gives a 95% upper bound of 2.95%. Arm differences are not causal occurrence effects.
- **Missing values:** verified absence is a physical zero, and unknown gets a flagged neutral value. Missing Kepler cadence and multiplicity are resolved during verification; missing CDPP is recovered or gets a frozen fallback. Report missingness by population and by combination. Triggers: > 5% in a principal Kepler component, > 10% in an optional one, a ranked rate > 2× the pool's with a substantial difference. Triggers investigate; they don't eject stars.
- **Recommended v1 weights:** multiplicity (cap 3) 20%, CDPP12 30%, three-transit window 35%, conditional TESS 15%; exposure diagnostic. These are reasoned, not optimized. Make the audit mandatory, with categorical tables. Keep the seed.
- **Disposition:** material revisions required before selection. Executing v0 is on hold.

### Execution Lead verification (2026-12-13 07:00 UTC)
Every number was recomputed: W₃ at 300/400/490/500/550/600/650/700/730/735 d = 100/100/100/94.0/67.3/45.0/26.2/10.0/1.4/0%. P(none of 3 in 100 of 3,278) = 0.9112. 400/3,178 = 0.1259. 1 − 0.05^(1/100) = 0.0295. 27.4/500 = 0.0548. Eligible pool 3,278 (`purity_forecast.eligible_hosts`). The KIC-ordered tie in v0's `concentration()` was confirmed in the code. **All review requirements are applied in v1** (method §9). v1 goes to the Captain for approval (CAPTAIN-QUEUE Q8). I can't give independent sign-off on a method I built (§2.2), so the review stands as the independent check.
