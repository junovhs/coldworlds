+++
area = "pipeline"
becomes = "test:test_recorded_flipped_noise_and_injections"
date = "2026-12-10"
evidence = ["CAL-02", "base:8d52e833c506d4f4cfc65a4dbd5fe87b18ffaee1", "docs/reports/P1-CAL-vetting/initial-screen.json", "docs/reports/READY-01/consistency.md", "docs/runs/P1-CAL-NULL.md"]
id = "DEC-15"
revised_at = "2026-12-10T16:01:23.110141504Z"
scope = ["AGENTS.md §3 Go/No-Go", "docs/runs/P1-CAL-NULL.md", "P1-CAL completeness reporting"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Phase 1 false-alarm standard: expected false alarms surviving vetting, from two nulls, by period and transit count"

[author]
agent = "agent-2932570"
person = "junovhs"
+++

# DEC-15: Phase 1 false-alarm standard: expected false alarms surviving vetting, from two nulls, by period and transit count

## Context

P1-CAL (500 stars) measured completeness. The only noise test behind DEC-14 was reflected light curves, first pass only (2/320). Claude Science reviewed the proposed 500-record reflected run on 2026-12-10 and showed it was likely to fail uninformatively. Even a pass (at most 1%/star) would mean about 1,000 false flags per 100,000 stars, and reflection misses the long-period excess that Kepler DR25 reproduced only by scrambling (Thompson 2018).

## Decision

(1) A per-star false-alarm bar at the search stage (the old 1%) is not a gate. The Phase 2 gate needs the expected number of false alarms that survive the full vetting pipeline, per planned survey. It is reported by period band (30-100, 100-300, 300-700 d) and transit count, and estimated from two nulls: median-reflected and year-block-scrambled (whole Kepler years reordered, each quarter kept in its season, no detrending across joins, known KOIs/EBs excluded). A separate number reports the vetting workload (rule-passing real stars). (2) Completeness is headlined on stars with at least 8 quarters of data, with the all-stars figure published alongside, and every frozen target list drops stars with fewer than 8 quarters before freezing. (3) DEC-14's 75%-good-fraction clause is load-bearing: without it, one strong dip plus many noise transits passes (46% at 48 transits, 100% at 100).

## Why

The survey's value is the share of flags that are real. At 5 real candidates per 100,000 stars, 1% gives 0.5% real flags and 0.01% gives 33%. The false alarms that matter are the ones left after vetting, and they concentrate where reflection is weakest: 300-500 d with 3 transits (both reflected passes, and 7 of the 14 unexplained real-star passes in P1-CAL).

## Alternatives rejected

Keep the at-most-1%/star reflected gate on 500 records: rejected as likely to fail at about 82%, uninformative, and not survey-grade even when passed. Quiet-star cohort as the null: rejected, since selection biases it low and the stars can host planets (diagnostic only). Raise SDE thresholds on the same data: rejected as tuning on the test set.

## Consequences

The 500-record reflected run is cancelled. Instead: the full search on all 256 high-SDE reflected records (exact 320-record full-search result), then a scrambled null on fresh stars (CAL-04; scoring the 256 is CAL-03). curves_calibrated stays false until both nulls and PIPE-02 vetting give a surviving-false-alarm estimate per band. Rule changes still need a numbered bench attempt (DEC-14).
