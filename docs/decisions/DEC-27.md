+++
area = "pipeline"
becomes = "test:tests/test_routed_window.py"
date = "2026-12-12"
evidence = ["CAL-32", "base:4ee838422d8d33ba901ce27c59bda89846c72716", "docs/reports/CAL-V/detrend-probe.md", "docs/reports/R1-W15/index.md", "docs/reports/R3-W15/index.md", "docs/runs/SCIENCE-QUESTION-W15.md"]
id = "DEC-27"
revised_at = "2026-12-12T23:06:16.364438283Z"
scope = ["src/control_bench.py", "src/routed_window.py", "docs/runs/SCIENCE-QUESTION-W15.md", "docs/reports/CAL-V/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Detrending window v2: period-routed 1.5 d / 3.0 d search (RT) preferred over plain 1.5 d (W15), judged by pre-registered Gates A-C"

[author]
agent = "agent-2125156"
person = "junovhs"
+++

# DEC-27: Detrending window v2: period-routed 1.5 d / 3.0 d search (RT) preferred over plain 1.5 d (W15), judged by pre-registered Gates A-C

## Context

v1 detrends with a 3.0 d wotan biweight. R1 is 236/290 (fails 85% = 247/290); CAL-26 showed the misses are red-noise stars. A 1.5 d window gives R1 259/290 (R1-W15) but 1.58x the search-stage null rate on paired tune-half nulls (R3-W15), with the extra nulls at 300-700 d and the low list about 17 vs 8 after vetting v1. Claude Science answered the window question on 2026-12-12 (docs/runs/SCIENCE-QUESTION-W15.md, verified by the captain).

## Decision

Step 0, fixed before any routed number is computed. Candidates: W15 = one 6-pass search on the 1.5 d curve. RT = two independent 6-pass searches (1.5 d and 3.0 d curves); keep DEC-14-passing peaks from the 1.5 d search with P < 300 d and from the 3.0 d search with P >= 300 d, union, de-duplicated (peaks within 1% in period count once). The 300 d cut is physical (central transit duration of a Sun-like host reaches 12 h, one third of 1.5 d, at about 290 d) and is not tuned. Gate A (offline, existing receipts: CAL-V, R1-W15, R3-W15): A1 if R1_RT >= 250/290 and RT's search-stage null ratio <= 1.25 (paired estimator of src.r3_pair_compare, against 63/1,060 at 3.0 d) take RT; A2 otherwise take whichever of RT and W15 has the lower null ratio among those with R1 >= 250/290; A3 bootstrap: 10,000 resamples with replacement of the 290 R1 planets (numpy default_rng seed 20261212) on the MES grid in docs/reports/CAL-V/detrend-probe.json; rule for W15: the window in {0.5, 0.75, 1.0, 1.5, 3.0} d maximising the number of planets with MES >= 10, ties to the longer window; rule for RT: the same argmax separately over planets with P < 300 d (short leg) and P >= 300 d (long leg); RT counts as picked when the legs give (1.5, 3.0). If the chosen configuration is picked in < 80% of resamples, continue but report R1 as selection-dependent and rely on Gate C. Disclosed before running: the full-sample MES >= 10 counts are already published (1.5 d 266, 1.0 d 265 of 290), so the plain rule is expected to be close to a coin flip between 1.0 and 1.5 d. Gate B (after re-running CAL-V under the chosen configuration): B1 tune-half net search-stage planted-planet gain over 3.0 d >= +20 with 300-730 d no worse than -2; B2 vetting re-tuned on the tune half with main-list noise stars <= 2 and low-list noise stars <= 12 must still give main-list planted recovery >= v1 at 3.0 d + 15. Gate C: R6 passes on the new code path; R1 re-measured once on frozen v2 (final mask policy) >= 247/290; one held-out CAL-V look with frozen thresholds. Waste (revert to 3.0 d) if B1 fails, B2 can't be met without giving back the gain, or final R1 < 247: then report R1 missed with the red-noise explanation and say the narrower ready reading is post hoc. Reported diagnostic, not a gate: share of passing 1.5 d null transits within one window of a data gap.

## Why

Claude Science's answer: the 1.5 d gains sit below 300 d while its costs (new null peaks, doubled low list) sit at 300-770 d, the part of the range ColdWorlds cares most about; routing keeps v1's calibrated long-period behaviour and vetting thresholds there. Fixing the cut, the gates and the selection-stability rule before computing guards against choosing after seeing the data, which matters because 300 d is a bin edge already looked at.

## Alternatives rejected

Plain 1.5 d (W15): kept as the fallback if RT fails Gate A. Keep 3.0 d and narrow ready to low-beta stars: rejected, it defines the subset after seeing the misses and leaves R1 failing. Three or more windows, or 1.0 d for 30-100 d: rejected, more trials and post-hoc choices for a few planets. CBV/cosine detrending: removes systematics, not the 1-3 d stellar variability. Per-star GP: same depth erosion when unmasked and a much larger v2.

## Consequences

Every production search runs twice under RT (about 2x search compute) and CAL-V must be re-run under the chosen configuration (tier C, about 16 h, captain sign-off, pilot stage), then vetting re-tuned, R6 re-run, R1 re-measured. CAL-22, CAL-27 and CAL-28 run under the chosen configuration. v1 stays the default until Gate C passes.
