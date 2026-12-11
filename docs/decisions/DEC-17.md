+++
area = "product"
becomes = "history"
date = "2026-12-11"
evidence = ["CAL-12", "base:ccd749e199e8e51ab6f954783f97890784d27452"]
id = "DEC-17"
revised_at = "2026-12-11T04:17:04.272124459Z"
scope = ["AGENTS.md", "docs/runs/CAL-V.md", "docs/runs/SCIENCE-ANSWERS-2026-12-11.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Ready to grind means measured checklist R1-R10, not 3 new candidates"

[author]
agent = "agent-30386"
person = "junovhs"
+++

# DEC-17: Ready to grind means measured checklist R1-R10, not 3 new candidates

## Context

The Phase 1 gate (AGENTS.md §3) required 3 new vetted candidates from P1-HOSTS and P1-TDUO before Phase 2. CAL-03 measured search-stage false alarms at 7.8% per star (all 300-600 d), and cheap vetting removed only 4 of 29. Claude Science (2026-12-11, three questions) showed that at that rate 3 'candidates' appear whether or not any are real, and that the gate measured luck, not readiness. The owner handed the definition of readiness to the captain and Science.

## Decision

The grind starts when checklist R1-R10 (docs/runs/SCIENCE-ANSWERS-2026-12-11.md) passes: known-planet recovery (R1), near-threshold injection completeness (R2), after-vetting null survivors at most 3 in at least 3,000 null curves (R3), purity forecast (R4), vetting rejecting at most 5% of injections and at least 90% of known false positives (R5), reproducibility (R6), measured throughput (R7), novelty matching (R8), ephemeris predictions (R9), automated stop rules S1-S7 (R10). '3 new candidates' and the TESS two-visit test leave the gate and become Phase 2 outputs. The grind runs on the 65,267-star Kepler FGK universe, in 10,000-star chunks with stop rules S1-S7, first chunk TTV and multi-planet hosts. The owner's go remains required to start it (tier D).

## Why

Discoveries before the grind invite tuning until something appears; measured completeness and a measured after-vetting false-alarm rate are what make a long run trustworthy.

## Alternatives rejected

Rejected: keep the 3-candidate gate (measures luck at a 7.8% false-alarm rate); keep TESS two-visit in the gate (a different pipeline and instrument, so passing says nothing about the Kepler grind, and its 20%-new rule would pass trivially); run the full 3,521-host search first (Science: about 270 false flags for 0-2 real, a waste until vetting passes).

## Consequences

§3 is rewritten. CAL-V (CAL-12) measures R1, R2, R3, R5 and R7 in one campaign; vetting v1 is tuned and tested on held-out halves of its receipts; R6, R8, R9 and R10 follow. HOSTS-02 becomes the TTV/multi-planet first chunk; TDUO-01 leaves Phase 1.
