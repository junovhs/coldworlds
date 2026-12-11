# P1-CAL-NULL: verify false alarms for the full search
Tier: B    Status: revised after science review (2026-12-10 16:20 UTC). The 500-record reflected run is CANCELLED; see "Captain verification and revised plan".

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

## Science review answer (Claude Science, pasted by the owner 2026-12-10, summarized by the captain)
- **Don't run the 500 reflected records as written.** It would probably fail: if the full-search rate only equals 2/320, P(≤1 in 500) is 18%. And a pass wouldn't license the survey, because 1% means about 1,000 false flags per 100,000 stars.
- **Correction:** 2/320 is not a lower bound on the full-search rate. Its 95% lower limit is 0.11%.
- **Reflection is useful but not sufficient.** Kepler DR25 (Thompson 2018) needed both inversion and scrambling. Scrambling reproduces the long-period excess beyond 200 d. Reorder whole year-blocks, keeping each quarter in its season, and don't detrend across the joins. Mask or exclude known planets and EBs. Treat 30–100 d with caution, since short periods can survive scrambling (Burke 2019). Stars with only 8 quarters have just two year-blocks and scramble weakly. Quiet stars are a diagnostic, not a null.
- **≤1% per star is the wrong bar.** Set it on false alarms **surviving all vetting**, per survey, split by period and transit count, with a separate bar for vetting workload. Survey-grade rates need about 3,000 null records for ≤0.1% (17 h) or about 30,000 for ≤0.01%.
- **The 256-record idea is sound.** It gives the exact full-search result for all 320 (keep 320 as the denominator).
- **Cheapest test:** vet the 32 real-star passes. More than about 15 unexplained would mean reflection misses most of the problem.
- **Suspected rule weakness:** "≥3 transits above half the equal share" might pass one strong dip plus many noise transits.
- **Plan:** vet the 32, finish the 256, fix the rule if needed, then spend the 3 hours on 500 fresh **year-block scrambled** stars, reporting a rate and interval.

## Captain verification and revised plan (2026-12-10 16:20 UTC)
Checked against receipts before acting:
1. **Rule weakness: does not apply to our rule.** The toy omitted DEC-14's second clause: at least 75% of transits with data must be good, with the equal share measured in quadrature (RMS). Simulating one 25σ dip plus N(0,1) noise transits gives 0.0% passes at n = 4, 8, 12, 16, 24, 48 and 100 (4,000 trials each). The "≥3 good" clause alone does fail, at 46% for n = 48 and 100% for n = 100, so the 75% clause is load-bearing and must never be dropped. The two reflected first-pass passes have 3 transits each, all strong (KIC 10844478 at 527 d: SNR 29.7/21.3/27.0; KIC 7635313 at 493 d: 10.5/6.4/5.7). No rule change.
2. **The real-star pool has 14/466 unexplained (3.0%)** after the Dot's catalogue and spacecraft-period screen ([initial-screen.json](../reports/P1-CAL-vetting/initial-screen.json)). That is close to Science's threshold of about 15. They form two groups:
   - **7 stars at 30–37 d where the same period returns on every pass with rising SDE** (3003991, 4451755, 5456359, 6545018, 7950775, 8958035, 9664387). Masking doesn't remove them: continuous variability, not transits. This needs a cheap vetting filter (PIPE-02).
   - **7 stars at 325–482 d with 3 transits and SDE 12–15** (3117123, 4358823, 5179711, 5535890, 8331644, 11548780, 12734905). This is the same zone as both reflected passes. It is the real false-alarm problem, and where scrambling is needed.
3. **Extra passes add false alarms (pilot, partial).** After 7/32 records, KIC 4945026 passes on its second pass (309 d, SDE 13.5), while its first pass did not.

**Revised plan.**
- **(a) Running, captain-approved tier B:** the full search on all 256 (`scripts/run_null_full256.sh`, output `docs/reports/P1-CAL-NULL/full256/`, `DONE` when finished). It starts automatically when the 32-record pilot ends and reuses the pilot's receipts. Measured runtime so far is about 300 s per record per worker, but records needing extra passes run longer. ETA about 3–4 h (multi-pass records take 10–15 min each). The tripwire is 6 h: if it isn't done by then, stop and write an incident. **Scoring is CAL-03:** score it with `src.transit_consistency.passes` over every peak, denominator 320.**
- **(b) Not yet run:** the year-block scrambled null on 500 fresh stars (CAL-04): build, pilot on 32, then run. Report a rate with an exact interval, split by period band (30–100, 100–300, 300–700 d) and transit count.
- **(c) Gate standard:** DEC-15.

## CAL-03 incident: false completion marker

The captain’s full256 launcher wrote DONE with 255 valid target receipts; KIC 5552002 is missing and logged `Segmentation fault (core dumped)`. The script ignored the xargs return status, which explains the false marker. The cause of the worker crash is unverified. Original artifacts are untouched. Hold the final 320-record score; captain must document the crash cause and approve any recovery before a rerun. [Verified incident](../reports/P1-CAL-NULL-incident/index.md).

## Captain update 2026-12-11 03:30 UTC (OPS-13, CAL-03, CAL-04)

- **Recovery:** KIC 5552002 re-run alone (`full256-recovery/`), first attempt clean. Combined set sealed 256/256 in `full256-sealed/`; `full256/` untouched. Cause of the original segfault: unknown (no core, no stack); treated as transient.
- **Reflected null (full search, denominator 320): 25 stars pass (7.8%, 95% 5.1–11.3%), all at 308–572 d.** 0/320 below 300 d. About half are within 10% of the Kepler year. [Report](../reports/P1-CAL-NULL/index.md).
- **Scramble pilot (32 fresh stars): 3/32 pass**, sealed clean, median 166 s per star. The pilot passes; **the captain signs off the 500-fresh-star scrambled run (tier B, ≈2 h on 16 workers)** once its target list is frozen by the CAL-06 method.
- Next under DEC-15: the gate number is false alarms that **survive vetting**. Run the 26 + 3 passing null peaks through the PIPE-02 pipeline and count survivors per band.

## CAL-04 incident: one record lost to a download error (2026-12-11, captain)

The 500-star scramble run (`scramble500-service/`) halted at 499/500: KIC 9141881 died mid-download with `requests.exceptions.SSLError: DECRYPTION_FAILED_OR_BAD_RECORD_MAC`, a transient network fault, not a search fault. Per DEC-16 the captain re-ran that record once, alone, into `scramble500-recovery/` (clean first attempt; search code identical, since only new files were added after the run's git SHA). `scripts/seal_scramble500_recovery.sh` copied the 499 originals plus the recovered receipt into `scramble500-sealed/` and sealed 500/500 with `src.null_completion`; `scramble500-service/` is untouched. Captain's search-stage count (for the Dot to verify and publish under CAL-04): 28/500 stars pass DEC-14 (5.6%, Wilson 95% 3.9–8.0%), including two below 300 d (231 and 278 d); KIC 9141881 does not pass.
