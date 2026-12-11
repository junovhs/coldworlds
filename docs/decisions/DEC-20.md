+++
area = "pipeline"
becomes = "test:tests/test_vetting_rule.py::test_freeze_never_overwrites_and_held_out_is_evaluated_once"
date = "2026-12-11"
evidence = ["VET-13", "base:aedbedb520880fa2be80a468d918d2726d81ce9a"]
id = "DEC-20"
revised_at = "2026-12-11T14:29:54.523107232Z"
scope = ["src/vetting_rule.py", "src/vetting_calv13.py", "docs/reports/CAL-V/vetting-v1-rule-1.json"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Vetting v1 rule 1 is frozen from the CAL-V slice's tune side before the held-out half is read"

[author]
agent = "agent-626423"
person = "junovhs"
+++

# DEC-20: Vetting v1 rule 1 is frozen from the CAL-V slice's tune side before the held-out half is read

## Context

CAL-V paused at 940 receipts on criterion 3 (DEC-19): no single cheap check separated null false alarms from recovered injections. VET-13 tunes a combination on the tune side (split by star, vetting_tune.side) and judges the held-out side once. Exploration on the tune side showed null false alarms pile up at a fitted duration of 0.22-0.38 of a Sun-like central transit (TLS's short-duration floor), while confirmed KOIs on that side sit at 0.39-1.47 and injections at 0.5-1.4, so a duration-ratio metric was added to the rule before tuning.

## Decision

Frozen rule docs/reports/CAL-V/vetting-v1-rule-1.json (sha256 55b9e33b04b28c906a61fa244c9e0c87ca883e792af5d38c85aab949cd8ad8c4): veto a DEC-14-passing peak if duration_ratio < 0.4, or >= 67% of its events lie within 1.5 d of a data edge, or it was found on pass >= 2 at 300-700 d with SDE < 13. Same-channel coincidence, Kepler-year arc and detrending are off. Tuned by src.vetting_rule.tune (fewest main-list null stars, injection and confirmed-planet loss each <= 5%, at most 5 metrics). Tune side: 21/22 null peaks killed, 0/47 injections, 1/24 confirmed planets (K01099.01, ratio 0.39), 1/9 known false positives. The held-out side is judged once with src.vetting_calv13 holdout; CAL-V resumes only if it kills >= 50% of held-out null false alarms and <= 10% of held-out recovered injections.

## Why

Pre-registering the exact thresholds and their file digest before the held-out look is the only way the held-out number means anything (Science Q1: tune on half, freeze, evaluate once).

## Alternatives rejected

Retuning after seeing held-out results (rejected: overfits); a hard edge or same-channel rule alone (rejected by the pause verdict and Amendment 2); duration cut at 0.35 (the tuner preferred 0.4 by its pre-set objective; the frozen file is never rewritten).

## Consequences

This rule does not reject eclipsing-binary false positives (1/9); R5's >= 90% false-positive rejection needs the later vetting stages (odd/even, secondary, centroid, TRICERATOPS). Duration is scaled to a Sun-like star, so short real transits (high impact, small dense stars) lose some completeness: measure it in R2 after vetting. A new rule is a new numbered file and DEC.
