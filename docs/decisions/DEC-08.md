+++
area = "operations"
becomes = "test:test_large_run_refused_without_plan_approval_or_pilot"
date = "2026-12-10"
evidence = ["DOC-01", "OPS-02", "base:91b24e191d2b0f9626da1123d8a952387574c0b5", "docs/reports/P1-KEP-01/pilot-check.json", "docs/runs/README.md"]
id = "DEC-08"
revised_at = "2026-12-10T03:36:07.195339093Z"
scope = ["docs/runs/", "src/shard_run.py", "src/pilot_check.py"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Gate every run by its measured duration; long runs need a plan, a pilot, reviews and sign-off"

[author]
agent = "agent-2406706"
person = "junovhs"
+++

# DEC-08: Gate every run by its measured duration; long runs need a plan, a pilot, reviews and sign-off

## Context

On 2026-12-10, three issues each found in minutes would each have wasted multi-day runs: a run with near-zero expected yield, receipts missing fields that vetting needs, and an uncalibrated threshold (92% of plain stars crossed it). The owner directed lab-grade discipline: work deterministically from a plan and never waste a run, spending up to half a run's duration on preparation.

## Decision

Tier runs by measured wall time from a pilot on this machine under real load: A < 1 h, B 1–6 h, C 6–24 h, D > 24 h. B and above need a run plan (docs/runs/<id>.md) and a passing pilot_check, with go/no-go criteria fixed before the pilot. C adds a 10-item readiness checklist with evidence, a Claude Science review and captain sign-off. D adds owner approval. Runs halt themselves on tripwires (failure rate > 5% after 50 stars, or elapsed > 1.5× expected) and are not restarted until a root cause is written down. src/shard_run.py refuses shards over 200 stars without an approved plan and a passing pilot.

## Why

Every failure that wastes a run should be a new kind of failure, never one a cheap check would have caught. Enforcing this in code matters because the Dot runs unattended.

## Alternatives rejected

Written guidance only was rejected because an autonomous agent can skip it. A fixed prep time per run was rejected: prep should scale with cost and risk, so half the duration is a ceiling, not a quota.

## Consequences

Each new failure mode becomes a checklist item. ETAs are always measured, never estimated. Long runs start later but are far less likely to be wasted.
