+++
area = "pipeline"
becomes = "test:test_frozen_fp_batch_is_fresh_false_positive_hosts_only"
date = "2026-12-12"
evidence = ["VET-17", "base:1aea604523d9925bfa576badc93bc046ec31b38e"]
id = "DEC-22"
revised_at = "2026-12-12T00:50:03.580103395Z"
scope = ["docs/reports/CAL-V/fp-batch.json", "src/fresh_pool.py", "VET-06", "R5"]
status = "accepted"
superseded_by = []
supersedes = []
title = "R5 is scored on an evaluation-only batch of fresh false-positive hosts, frozen before results"

[author]
agent = "agent-14508"
person = "junovhs"
+++

# DEC-22: R5 is scored on an evaluation-only batch of fresh false-positive hosts, frozen before results

## Context

Science's R5 asks vetting to reject at least 90% of at least 100 known DR25 false positives. CAL-V searches 120 false-positive KOI hosts, and the search recovers the KOI's own signal on about 31% of them (26 of the first 83), so CAL-V gives about 38 detected false positives, about 19 on the held-out half. That can't support a 100-object test.

## Decision

A batch of 400 fresh 30-730 d false-positive KOI hosts (no confirmed planet on the host, disjoint from every earlier list and the CAL-24 fresh pool, fixed hash order with seed coldworlds-cal25-fp-v1) is frozen in docs/reports/CAL-V/fp-batch.json (CAL-25, 1aea604). It is evaluation-only: searched with the frozen search, scored once with frozen vetting v1 together with CAL-V's held-out half, and never used to choose a threshold. Stars and FP peaks from it never enter the tuning table.

## Why

Freezing the list before any result is seen, and keeping it out of tuning, makes the R5 rejection rate an honest held-out number with a sample big enough for Science's at-least-100 rule (about 125 expected detections).

## Alternatives rejected

Score R5 on CAL-V's 19 held-out false positives only (too few; fails R5's sample-size clause). Pool all CAL-V false positives into the test (the tune-side ones were used to set thresholds, so they would bias the rate upward). Draw the batch after seeing CAL-V results (lets results steer the draw).

## Consequences

About 2.4 h more search after CAL-V (tier B: run plan and pilot first). VET-06's held-out evaluation includes this batch. Any change to the list is a new numbered batch, never an edit.
