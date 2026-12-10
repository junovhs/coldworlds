# P1-CAL-NULL: verify false alarms for the full search
Tier: B (provisional until a measured pilot)    Status: awaiting-science-review

## Purpose and value (1)
The 500-star calibration measures recovery of planted transits and the workload from unmodified records. Unmodified stars can contain astrophysical signals, so their DEC-14 pass rate is not a false-alarm rate. The independent reflected control ran only one TLS pass. This proposed follow-up asks whether the frozen search still controls noise when the actual iterative stopping rule and masks are applied.

## Inputs and readiness (2–9)
Use original (not injected) Kepler brightness records; keep the detector and settings frozen. Propose 500 unique targets with ≥8 distinct quarters under the DR25 coverage audit and clear separation from the 66 tuning and 320 confirmation records. Start from the qualified CAL targets; if below 500, freeze qualified, independently selected replacements only after review. Freeze target and code digests, versions and exact transform before any compute. Use median-reflected, flattened brightness as the primary negative (same placement as READY-01), retaining timestamps and data gaps. Save per-pass results and all failure receipts outside Ishoo worktrees. Match the release stopping rule, record any one-/two-event routes separately rather than implying they were calibrated, and measure a representative 32-target pilot before requesting the full run. Existing run tripwires apply; no launch yet.

## Success and stop rule (10)
Publish the fraction of stars with any peak passing DEC-14, exact binomial intervals, negatives per depth/period band where meaningful, and both denominators and failures. Test the target of a one-sided 95% upper bound ≤1%; 500 complete independent negatives give room for at most one false trigger. Two or more triggers are a no-go at this sample size, not a reason to raise the threshold on these data. Run only with written review and readiness evidence; if the transform is unrepresentative or targets are too dependent for binomial inference, do not spend the full run.

## Science review question
_Captain revision, 2026-12-10 16:00 UTC: self-contained, with the pass-1 SDE count. The owner is running this one. The Dot's original draft is in git history (a01d644)._

**Context.** We search archival Kepler light curves for long-period transiting planets (30–700 d). The search uses Wotan biweight detrending (3 d window), then iterative TLS (transitleastsquares 2.3.0). After each pass it masks the best peak and searches again, stopping at the first peak with SDE < 12. A peak counts as a detection only if it passes a per-transit consistency rule we fixed in advance:
- SDE ≥ 12
- at least 3 individual transits each have SNR ≥ 0.5 × (total SNR / √n)
- at least 75% of the predicted transits fall on data

We built the rule because SDE alone cannot separate noise from planets: median-reflected light curves (flux mirrored about the median, so dips become bumps and bumps become dips) reached SDE 43.

**Evidence so far.**
- **Tuning set:** 0/66 reflected records passed the rule. It kept 23/26 injected transits; the 3 lost had only two transits.
- **Blind benchmark:** 18/20 known planets recovered, the same two misses as before the rule.
- **Fresh confirmation:** 320 unseen reflected records, **first TLS pass only**. 310/320 crossed SDE 7 and **256/320 crossed SDE 12**. Only 2/320 passed the full rule (0.6%; exact 95% one-sided upper bound about 2.0%). In the real search, those 256 records would get extra passes, each a new chance to produce a passing peak. So 0.6% is a lower bound on the full-search rate.
- **500-star calibration** (real records, 34 with injected transits):
  - 30/34 injections recovered overall; 24/24 deep injections on stars with ≥8 quarters of data.
  - 32/466 unmodified stars produced a rule-passing peak (6.9%). These include real astrophysical signals and known Kepler objects, so this is a workload rate, not a false-alarm rate.
- **Cost:** about 325 s per star on 16 workers, so 500 stars take about 3 hours.

**Proposed test.**
- **Pilot:** 32 records, measured first.
- **Full run:** the complete, frozen, multi-pass search on 500 reflected Kepler records.
- **Records:** each has ≥8 quarters of data and none overlaps the 66 tuning or 320 confirmation records. Timestamps and data gaps are kept.
- **Pass:** at most 1 record with a rule-passing peak, which gives a one-sided 95% upper bound ≤ 1% per star.
- **Fail:** 2 or more is a no-go at this sample size. We would not raise thresholds on these same data.

The goal is to close the "calibrated false-alarm rate" requirement before moving from 500 stars to a large survey.

**Questions.**
1. Is median reflection a fair stand-in for noise? It turns flares and other positive excursions into fake dips and removes real dips, so it may be too harsh or too lenient. Would a block-scrambled (time-shuffled segments) or a held-out cohort of quiet stars be a better or necessary second control?
2. Is ≤1% per star (one-sided 95%) the right bar? The planned survey is about 100,000+ stars with an expected yield of a few new candidates, and each flagged star costs vetting time.
3. Is 500 records enough to measure what we need, or does the 256/320 first-pass rate suggest a cheaper test that answers the question first? For example, run the full search only on the 256 records that already had a first-pass SDE ≥ 12.
4. What result, or what failure mode, would make this test a waste of 3 hours?

## Captain pilot (tier A, reused records)
Started at 15:53 UTC from the main checkout at f5a3a10: `scripts/run_null_pilot.sh`, 16 workers. It runs the full search (`src.sde_calibration --full`) on 32 records drawn with seed 20261210 from the 256 confirmation records whose first pass reached SDE 12 ([list](../reports/P1-CAL-NULL/pilot32-targets.txt)). These records were seen before, at the first pass only, so the pilot measures seconds per star and how many extra passing peaks the later passes add. It is not the fresh rate. Results: pending.

## Science review answer
Pending; no launch.
