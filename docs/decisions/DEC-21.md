+++
area = "pipeline"
becomes = "test:tests/test_vetting_size.py::test_rule_engine_size_veto_is_physical_and_off_unless_switched_on"
date = "2026-12-11"
evidence = ["VET-16", "base:68351205f8723e4f1bb95c84430634d138c270e0", "docs/reports/CAL-V/vet15-tune-size.json", "docs/reports/CAL-V/vet15.md"]
id = "DEC-21"
revised_at = "2026-12-11T20:34:09.671944365Z"
scope = ["src/vetting_rule.py", "src/vetting_size.py"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Physical vetoes sit outside Science's 5-threshold limit"

[author]
agent = "agent-1280249"
person = "junovhs"
+++

# DEC-21: Physical vetoes sit outside Science's 5-threshold limit

## Context

Science Q1 limits vetting v1 to at most 5 tuned thresholds to stop overfitting the tuning half. VET-15 adds an implied-companion-size veto: a companion bigger than 2 R_Jup at the host's lower 1-sigma radius is a star, not a planet.

## Decision

A veto whose cut is a published physical bound, set before any data is looked at and never moved by the tuner, does not count against the 5. In the rule engine it is a boolean switch (th["size"] = True), not a METRICS entry, and the tuner switches it on whenever rows carry it. Anything whose cut is chosen from the data (for example VET-15's dur_ratio) is a tuned threshold and does count.

## Why

The 5-threshold limit guards against freedom to fit the tune half. A fixed physical ceiling adds no such freedom. On the tune side its nearest confirmed planet sits at 55% of the ceiling (1.10 R_J) and it catches 5/9 false-positive KOIs.

## Alternatives rejected

Rejected: counting it as one of the 5 (wastes a slot on a cut with no free parameter); tuning the ceiling on the grid (turns a physical bound into a fitted one and invites overfitting).

## Consequences

Frozen rules without the key (DEC-20 rule 1) are unchanged. Changing the ceiling or the stellar table is a versioned change that needs a re-measure. Each new physical veto needs its bound cited.
