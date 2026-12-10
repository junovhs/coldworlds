+++
area = "pipeline"
becomes = "history"
date = "2026-12-10"
evidence = ["DOC-01", "OPS-02", "base:91b24e191d2b0f9626da1123d8a952387574c0b5", "docs/reports/STRATEGY-01/yield-review.md"]
id = "DEC-07"
revised_at = "2026-12-10T03:36:00.401149748Z"
scope = ["AGENTS.md", "shards/", "docs/reports/STRATEGY-01/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Rewrite Phase 1 around where new long-period candidates are likely, not 10,000 random Kepler stars"

[author]
agent = "agent-2406706"
person = "junovhs"
+++

# DEC-07: Rewrite Phase 1 around where new long-period candidates are likely, not 10,000 random Kepler stars

## Context

The original Phase 1 searched 10,000 random Kepler DR25 dwarfs and required at least 10 new vetted candidates. A Claude Science literature yield review estimated about 1 new P ≥ 30 d candidate from that sample (P(≥10) ≈ 1e-4), because DR25 and later single-transit searches already mined Kepler. The captain verified this against the live archive: 164 known KOIs with P > 30 d are already in our 10,000-star list.

## Decision

Cancel P1-KEP-01..04 and the five arbitrary TESS sectors. Phase 1 becomes: P1-READY (instrument fixes), P1-CAL (500 Kepler calibration stars), P1-VET, P1-HOSTS (Kepler planet hosts not yet searched for single transits, about 2–4 new expected), and P1-TDUO (a test on about 140k TESS northern stars observed in two widely separated years, with a stop rule fixed in advance: fewer than 20% new means stop and report). The gate becomes at least 3 new vetted candidates plus that stop rule; the target of 10 moves to Phase 2.

## Why

Compute and calendar time should go to pools with a real chance of new discoveries. The original plan would have spent about 4 days of the machine for about 1 candidate and failed its own gate. The owner approved the rewrite.

## Alternatives rejected

Running the 10,000 Kepler stars anyway was rejected: a near-certain gate failure. Going straight to the full 1.4 million-star TESS northern search was rejected: untested yield assumption, unmeasured download cost, so it starts as a 140k test with a stop rule.

## Consequences

The Kepler shard lists stay only as a source for the calibration set. The original ≥10-candidate gate in older docs is superseded by AGENTS.md §3. P1-TDUO must measure archive download volume before its run plan.
