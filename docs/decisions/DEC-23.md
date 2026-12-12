+++
area = "pipeline"
becomes = "history"
date = "2026-12-12"
evidence = ["GATE-12", "base:616fb8e14983781dbe6217dac03e82db7fbf1631", "docs/reports/CAL-V/w1-null-eb.json", "docs/reports/GATE-03/deep-research-reliability-2026-12-12.md", "docs/runs/SCIENCE-QUESTIONS-2026-12-12.md"]
id = "DEC-23"
revised_at = "2026-12-12T04:01:53.021641866Z"
scope = ["R3", "R4", "VET-06", "VET-19", "VET-20", "CAL-16", "GATE-03", "HOSTS-02"]
status = "accepted"
superseded_by = []
supersedes = []
title = "R4 restated as per-list purity on the 95% upper limit; planet hosts first with host-derived sequential nulls; thresholds set at fixed planted-planet loss"

[author]
agent = "agent-141487"
person = "junovhs"
+++

# DEC-23: R4 restated as per-list purity on the 95% upper limit; planet hosts first with host-derived sequential nulls; thresholds set at fixed planted-planet loss

## Context

The R4 forecast (docs/reports/GATE-03/r4-forecast.md) missed by 19x (hosts) to 113x (full search) at the only held-out after-vetting null rate (6/265). The owner ran a Claude Science question and a deep-research report (docs/runs/SCIENCE-QUESTIONS-2026-12-12.md); the captain recomputed every number and ran Science's W1 check: the eclipsing-binary stages remove only 3 of 11 tune-half null stars surviving rule 1.

## Decision

(1) R4 = main-list purity >= 1/3, judged on the one-sided 95% upper limit; expected false = N x (noise upper limit from nulls + astrophysical rate x survival of held-out known false positives through the full chain); expected real = yield x completeness x vetting keep fraction. The low-reliability list has no purity bar, is capped at about 3x the main list and never counts toward R3/R4. (2) First scope: the 3,521 Kepler planet hosts; the full 65,267-star search is deferred until a stricter non-host SDE threshold (new DEC; DEC-14 stays frozen) shows a null upper limit <= 2e-4 with expected real >= 3. (3) R3/R4 nulls for the hosts come from host light curves with the same known-planet masking, run in blocks of 1,000: fail at k >= 4 by 2,500; pass once UL95(k)/N <= the hosts bar (about 1.0e-3); budget about 6,000 curves. TTV hosts enter only after their own null subset passes. (4) Vetting thresholds are set at a fixed loss of planted planets (about 1% each, about 10% total for hosts), never chosen to minimise null survivors. (5) Pixel-stage effectiveness is credited only to the astrophysical term; pixel-level nulls are built only if the surviving nulls' features are mostly off-target (VET-20). (6) W1 failed, so the noise checks (VET-19) come before any fresh-null run.

## Why

Science's arithmetic and the literature agree: DR25 reached 98.8% null rejection at 200-500 d only at about 75% completeness, so a uniform 99.7% at <= 5% loss for the full search isn't realistic, while the hosts' 98.3% is plausible at about 10% loss. The tune half can't resolve a 1e-3 bar (one survivor is already 1e-3), so optimising thresholds on it would fit 1-2 curves. Host light curves carry masking gaps and residuals that random dwarfs don't, so only host-derived nulls test the host search.

## Alternatives rejected

Keep R4 as a point estimate on the full search (fails by 113x and needs about 15,000 zero-survivor curves; Science: a 15,000-curve run now would be wasted). Multiply known-false-positive pixel effectiveness into the null rate (different population, stages not independent). Use CAL-V's random-dwarf nulls for the host search (misses masking residuals). Put TTV hosts first (most likely to produce fakes from imperfect masking).

## Consequences

CAL-16 becomes host-derived nulls, budget about 6,000 (about 34 h, tier C). VET-06's tuner must change to fixed-planted-loss thresholds. VET-19 and VET-20 filed. The CAL-24 random-dwarf pool is kept for injections and cross-checks only. W5 goes to the owner: whether follow-up can absorb a main list of about 10 that may be two-thirds false.

**Amended 2026-12-12 by [DEC-25](DEC-25.md):** the CAL-16 stopping rule in (3) (fail at k >= 4 by 2,500) is withdrawn and replaced by DEC-25's (fail at the second main-list survivor; pass at 0/2,996 or 1/4,744); CAL-16 now follows an unsealed host pilot and a launch gate. Everything else here stands.
