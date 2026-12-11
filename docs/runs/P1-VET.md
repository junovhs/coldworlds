# P1-VET: calibrate the cheap checks before assigning a verdict

Status: awaiting-science-review
Tier: unmeasured; no run authorized

## Purpose and inputs
Keep the detector frozen. Use the exact sealed P1-CAL peaks as evidence already in hand, not as labels for tuning. The cheap question is whether the alternating-dip and secondary checks can distinguish a planet from an eclipsing system when only three to five windows have data. The existing checks for Kepler-1026 b and KOI-7303.01 exercise catalogue matching, **not** this comparison. They are integration controls only.

## Science review question
ColdWorlds has 32 sealed Kepler vetting cards (75 peaks). Nine unflagged, unresolved peaks have raw TLS odd/even depth pairs and duration estimates. Seven are at 325–482 days; their observed window splits are four 2/1, two 2/2, and one 3/2. The other two are about 31 and 36 days. A window counted here can contain as little as one usable cadence. None of the nine has a calibrated Stage 3 verdict, and the two TRICERATOPS smoke runs used the same known-planet fold.

Should we treat odd/even consistency as uninformative whenever either set has only one observation, or can a predeclared, coverage-aware diagnostic extract value without discarding rare planets? We propose to start with the public Kepler DR25 Robovetter diagnostics and design, then check transfer to our gap pattern using archived planted-signal receipts with known truths and known eclipsing-binary controls with reliable labels. Freeze a matched positive and negative panel before evaluating performance; stratify at least 2/1 versus better-covered windows, and keep targets separate from test data used for threshold setting. Use Kepler-1026 b and KOI-7303.01 only to exercise the pipeline links, not to infer sensitivity or specificity. If DR25 provides a reliable enough statistic for a given target and ephemeris, reuse it rather than fitting a new one. For half-phase secondary tests, what controls are needed to separate eclipses from stellar variability and prevent a missing half-phase window from counting as a non-detection?

**Existing positive references (verified offline):** of the 34 sealed P1-CAL injections, 26 have a recovered periodic peak with at least eight quarters. Five have planted periods of 300–700 days: three 2/1 and two 2/2 windows, with planted depths of 1,785.50–12,211.37 ppm. These are detection-conditioned examples; they do not supply comparable eclipsing binaries or a large independent panel. [Coverage audit](../reports/PIPE-02/injection-coverage/index.md). Does this leave enough material for a useful dry run before building a separately frozen panel?

What minimum panel sizes, matching variables (depth, duration, window count, period, noise), and independent validation would make this worth doing? Specify which outcomes should remain inconclusive. Stop the cheap approach if a matched positive panel would mostly be rejected or left unmeasurable, or if known binary controls with similar coverage cannot be identified without changing the question. Do not use the nine unlabeled follow-up signals to choose a threshold. If a small control pilot cannot distinguish measurement failure from true depth agreement, retain a pending verdict and address centroid and probability evidence separately.

## Readiness and outputs
Wait for the owner-run Science answer before new measurements or freezing any new control pool. Then record labelled target and input hashes, versions and settings, measured pilot cost and false vetoes, plus explicit coverage and unresolved reasons. A later Stage 3 pass still needs calibrated centroid and converged probability evidence. No run, gate change or prediction authorized here.
