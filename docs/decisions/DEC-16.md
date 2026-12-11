+++
area = "operations"
becomes = "test:tests/test_reflected_noise_score.py::test_first_peak_difference_that_changes_routing_never_gets_a_score"
date = "2026-12-11"
evidence = ["OPS-13", "base:89589145248cc1953e9ff2bb6c728b9fa7d59b65"]
id = "DEC-16"
revised_at = "2026-12-11T03:28:37.687925536Z"
scope = ["src/reflected_noise_score.py", "scripts/seal_full256_recovery.sh"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Recovering one crashed null-run record, and which first-pass differences block a score"

[author]
agent = "agent-30386"
person = "junovhs"
+++

# DEC-16: Recovering one crashed null-run record, and which first-pass differences block a score

## Context

CAL-03's 256-record full search lost one receipt to a worker segfault (KIC 5552002), and one routed record (KIC 5266849) gave a different first peak on replay (728 vs 689 d, both above SDE 12). The scorer refused both, and the Dot waited about 9 hours for captain approval while 16 cores sat idle.

## Decision

(1) If one record of a sealed-list run crashes, re-run that record once, alone, with the same code and settings, into a fresh sibling folder. Never modify the original folder. Build a combined folder of the originals plus the recovered receipt and seal it with src.null_completion. Log it in the run plan's incident section. The Dot is pre-approved for this; a second failure on the same record halts and goes to the captain queue. (2) The scorer refuses a first-pass/full-search first-peak difference only if it changes routing (one side at SDE 12 or above, the other below). Other differences are published in the audit as a reproducibility caveat.

## Why

The full receipt is what gets scored; the first pass only decides routing, so a difference that keeps routing cannot change the result. A clean single-record re-run with identical code is a faithful replacement, and folder separation keeps the original evidence intact.

## Alternatives rejected

Rejected: re-running the whole 256 (3-4 h of compute for one record); scoring 255/256 and treating the missing star as a non-pass (biases the rate down; the recovered star in fact passes); refusing any first-peak difference (blocks every score on one irreproducible replay that cannot change the result).

## Consequences

CAL-03 scored the same night. Runs need less captain attention. Nondeterminism is tracked (1 of 255 so far) rather than hidden.
