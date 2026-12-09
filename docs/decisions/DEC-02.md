+++
area = "pipeline"
becomes = "product.2"
date = "2026-12-09"
evidence = ["AGENTS.md", "SETUP-01", "base:d82fe178b947c825154c057d938c9e20a24ee377", "controls/benchmark_v1.json"]
id = "DEC-02"
revised_at = "2026-12-09T05:50:45.681926359Z"
scope = ["controls/", "shards/manifest.json", "src/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Enforce Week-1 Go/No-Go gate and freeze v1 detector hyperparameters before Phase 2"

[author]
agent = "agent-3367709"
person = "junovhs"
+++

# DEC-02: Enforce Week-1 Go/No-Go gate and freeze v1 detector hyperparameters before Phase 2

## Context

A uniform occurrence-rate census requires every star in the survey to be searched with the exact same detection and vetting parameters, and we must verify high recovery before committing 24/7 compute.

## Decision

Enforce a hard Week-1 Go/No-Go gate (>=90% blind recovery on `controls/benchmark_v1.json`, calibrated injection-recovery completeness & false-alarm curves, >=10 vetted candidates in `predictions/active.json`; hard stop if recovery <70%) and freeze `v1` detector hyperparameters once passed. Any upgrade must be versioned (`v2`) and proven on `controls/benchmark_v1.json` before replacing `v1`.

## Why

Freezing hyperparameters guarantees apples-to-apples completeness calibration across all 200+ shards, while the 90%/70% control gate catches pipeline regressions before scaling.

## Alternatives rejected

Continuously tuning thresholds during the 200+ shard grind: rejected because mid-survey tuning invalidates completeness calibration across shards and makes occurrence rates non-uniform. Skipping a Week-1 gate: rejected because a broken pipeline would waste weeks of Homebox compute.

## Consequences

Phase 2 cannot start until GATE-01 passes and `detector_version` locks to `v1_frozen`. Mid-grind improvements must wait for a versioned `v2` benchmarked on `controls/benchmark_v1.json`.
