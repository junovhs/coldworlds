+++
area = "pipeline"
becomes = "history"
date = "2026-12-12"
evidence = ["PIPE-05", "base:c9118d045d3bf337bc830fdbe72f35648e2cd8fd", "docs/reports/P1-CTRL-01/attempts.md", "docs/reports/P1-CTRL-01/score-attempt-5.json", "docs/runs/R1-MASK.md"]
id = "DEC-26"
revised_at = "2026-12-12T12:04:25.546267915Z"
scope = ["src/known_mask.py", "src/control_bench.py", "src/calib_campaign.py", "docs/reports/P1-CTRL-01/attempts.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "The known-planet mask as built (cadence removal at 2x duration) is not adopted for v1"

[author]
agent = "agent-1247832"
person = "junovhs"
+++

# DEC-26: The known-planet mask as built (cadence removal at 2x duration) is not adopted for v1

## Context

PIPE-04 built a mask that removes every cadence within 2x catalogue duration of each catalogued KOI before the search, to stop inner planets' harmonics using up TLS passes (5 of CAL-V's 54 R1 misses). Masking is a search change, so DEC-02 required a bench attempt. Bench attempt 5 (leave-one-out keep map) scored 17/20, one below attempt 4: Kepler-87 c (191 d, 17 h transits) was returned at its 2x alias because masking its 5.8 d and 9.0 d sibling candidates removed 10.7% of cadences and clipped its transits.

## Decision

The mask stays in the code, off by default, and is not used by the v1 search, the R1 claim, CAL-16 or the grind. A redesign (for example a narrower window, subtracting a transit model instead of removing cadences, or masking only siblings whose harmonics fall in the search range) is adopted only if it beats the unmasked search on R1-MASK's 290 known planets (net gained minus lost) and scores at least 18/20 on a new numbered bench attempt.

## Why

PIPE-05's rule, written before the score, was adopt only at >= 18/20. The loss mechanism (short-period sibling masks clipping long-duration transits) hits multi-planet hosts, which the grind searches first, so a mask that helps one host can hurt another, and one bench planet can't measure the balance.

## Alternatives rejected

Adopt anyway because 17/20 is above the 70% hard stop (rejected: it breaks a rule fixed before scoring, and it trades a known loss for an unmeasured gain). Accept the 382 d alias as a recovery (rejected: changes the scorer after seeing the result). Tune the mask width on Kepler-87 c (rejected: overfits one control).

## Consequences

R1 stays at CAL-V's unmasked 236/290 until R1-MASK reports net gains and losses. Hosts whose inner-planet harmonics eat search passes remain an open R1 cost (CAL-26). Bench looks: 5 scored (attempt 3 void).
