# P1-CAL-NULL: verify false alarms for the full search
Tier: B (provisional until a measured pilot)    Status: awaiting-science-review

## Purpose and value (1)
The 500-star calibration measures recovery of planted transits and the workload from unmodified records. Unmodified stars can contain astrophysical signals, so their DEC-14 pass rate is not a false-alarm rate. The independent reflected control ran only one TLS pass. This proposed follow-up asks whether the frozen search still controls noise when the actual iterative stopping rule and masks are applied.

## Inputs and readiness (2–9)
Use original (not injected) Kepler brightness records; keep the detector and settings frozen. Propose 500 unique targets with ≥8 distinct quarters under the DR25 coverage audit and clear separation from the 66 tuning and 320 confirmation records. Start from the qualified CAL targets; if below 500, freeze qualified, independently selected replacements only after review. Freeze target and code digests, versions and exact transform before any compute. Use median-reflected, flattened brightness as the primary negative (same placement as READY-01), retaining timestamps and data gaps. Save per-pass results and all failure receipts outside Ishoo worktrees. Match the release stopping rule, record any one-/two-event routes separately rather than implying they were calibrated, and measure a representative 32-target pilot before requesting the full run. Existing run tripwires apply; no launch yet.

## Success and stop rule (10)
Publish the fraction of stars with any peak passing DEC-14, exact binomial intervals, negatives per depth/period band where meaningful, and both denominators and failures. Test the target of a one-sided 95% upper bound ≤1%; 500 complete independent negatives give room for at most one false trigger. Two or more triggers are a no-go at this sample size, not a reason to raise the threshold on these data. Run only with written review and readiness evidence; if the transform is unrepresentative or targets are too dependent for binomial inference, do not spend the full run.

## Science review question
Would the complete, frozen Kepler search on 500 ≥8-quarter reflected records estimate the per-star false-alarm rate well enough to close the Phase 1 gate? The existing test found 2/320 on the first pass only (0.625%; 95% one-sided upper bound ≈2.0%), while the 500 unmodified/calibration records cannot label all triggers false. We propose a 32-star measured pilot, then 500 complete, independently sampled negatives with timestamps, gaps and per-pass receipts preserved, and no change to DEC-14. Is reflection sufficient given flares and asymmetric systematics, or should a paired block-scramble, held-out negative sky cohort, or a deliberately chosen quality strata design be required? Which result or failure mode should stop the project before committing the full run, and is ≤1% (one-sided 95%) still the operational gate?

## Science review answer
Pending; no launch.
