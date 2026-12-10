+++
area = "pipeline"
becomes = "test:test_recorded_flipped_noise_and_injections"
date = "2026-12-10"
evidence = ["READY-01", "base:b9b88b2c4ba85c98eb1e1bd6c99eb0a99c53d974", "docs/reports/P1-CTRL-01/attempts.md", "docs/reports/READY-01/consistency.md"]
id = "DEC-14"
revised_at = "2026-12-10T06:14:46.408198099Z"
scope = ["src/transit_consistency.py", "src/control_bench.py"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Periodic detections need SDE >= 12 and at least 3 transits that each carry their share of the signal"

[author]
agent = "agent-2932570"
person = "junovhs"
+++

# DEC-14: Periodic detections need SDE >= 12 and at least 3 transits that each carry their share of the signal

## Context

With TLS SDE >= 7 as the only test, 62 of 66 flipped (pure-noise) Kepler pilot records and 61 of 66 unmodified ones were flagged, and stars ran 4.9 TLS passes on average. Flipped noise reached SDE 43, so no SDE cutoff alone gives a usable false-alarm rate.

## Decision

A periodic TLS peak counts only if SDE >= 12 and at least 3 transits with data each have SNR >= 0.5 times an equal share of the total, with at least 75% of transits with data passing. The search stops at the first pass below SDE 12. Two-transit signals are handled by the two-dip route (pair matching plus vetting), not by loosening this rule.

## Why

On the 66 flipped records it passed 0, versus 62 at SDE 7. It kept 23 of 26 found pilot injections; the 3 lost have exactly two transits, where noise also lives. A fresh blind bench search still scored 18/20 with the same misses, and TLS passes per host fell from 4.9 to 3.1.

## Alternatives rejected

A higher SDE cutoff alone (rejected: it needs > 43 to clear the noise and loses many real planets). Odd/even or shape tests first (kept for PIPE-02 vetting; they don't address noise stitched across mostly empty windows).

## Consequences

Peaks without vetting.snr_per_transit are refused, so pre-OPS-02 receipts can't be scored. The rule was tuned on the same 66 noise records, so it stays a release candidate until 320 fresh flipped stars pass 0. Changing its numbers is a new bench attempt.
