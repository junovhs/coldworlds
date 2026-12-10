+++
area = "pipeline"
becomes = "test:test_receipt_edited_after_sealing_is_rejected"
date = "2026-12-10"
evidence = ["DOC-01", "PIPE-01", "base:91b24e191d2b0f9626da1123d8a952387574c0b5", "docs/reports/P1-CTRL-01/attempts.md"]
id = "DEC-10"
revised_at = "2026-12-10T03:36:18.854878Z"
scope = ["src/control_bench.py", "docs/reports/P1-CTRL-01/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Score the control bench only after sealed, ID-only searches, and log every look"

[author]
agent = "agent-2406706"
person = "junovhs"
+++

# DEC-10: Score the control bench only after sealed, ID-only searches, and log every look

## Context

The 20-planet bench is the main correctness check. Tuning against it repeatedly would overfit it, and leaking ephemerides into the search would make recovery meaningless.

## Decision

src/control_bench.py search reads only mission and archive IDs and seals receipts with SHA-256. score verifies the seal before it first opens controls/benchmark_v1.json. Every scored look is logged as a numbered attempt in docs/reports/P1-CTRL-01/attempts.md, with settings, code base and result, including incomplete looks. Credit rules (TLS SDE threshold, period within 1% with at least 2 phase-matched windows, dip SNR ≥ 7.1, single-dip credit only when fewer than 2 transits were observed) are fixed in code before scoring. Settings are locked as v1_rc for Phase 1; changes become later attempts.

## Why

It keeps the recovery rate honest and reproducible, and makes overfitting visible as an attempt count.

## Alternatives rejected

Feeding known ephemerides to help the search was rejected (not blind). Unlogged re-scoring was rejected because it hides overfitting.

## Consequences

Attempt 1 scored 17/20 and attempt 2 scored 18/20. Recalibrating the SDE threshold in READY-01 is logged as attempt 3.
