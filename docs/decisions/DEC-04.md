+++
area = "operations"
becomes = "product.4"
date = "2026-12-09"
evidence = ["AGENTS.md", "SETUP-01", "base:d82fe178b947c825154c057d938c9e20a24ee377", "docs/status.json"]
id = "DEC-04"
revised_at = "2026-12-09T05:50:45.889779594Z"
scope = ["AGENTS.md", "docs/status.json", "RESEARCH_LEDGER.md", "shards/"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Monotonic hourly progress, single-star quarantine, and 2-failure circuit breaker"

[author]
agent = "agent-3367709"
person = "junovhs"
+++

# DEC-04: Monotonic hourly progress, single-star quarantine, and 2-failure circuit breaker

## Context

An autonomous hourly coordinator (ChatGPT Dot) running unattended can easily fall into noisy no-op commit loops or retry-storms if guardrails are not explicit.

## Decision

Require every hourly commit to advance at least one concrete metric (`stars_processed`, `controls_verified`, `candidates_vetted`, or `predictions_scored`), quarantine any single corrupt TIC/KIC ID and retry once, and set `docs/status.json` `state: "blocked"` to halt dispatch after 2 consecutive identical shard failures.

## Why

Monotonic progress keeps the ledger trustworthy and readable, single-star quarantine isolates bad archive files, and the 2-failure circuit breaker fails closed instead of looping on systemic errors.

## Alternatives rejected

Allowing hourly check-in commits even when nothing progressed: rejected because it pollutes git history and hides stalled runs. Infinite automatic retries on failing shards: rejected because a broken upstream API or code bug would burn compute endlessly.

## Consequences

Every git commit in the hourly loop represents real scientific progress, transient single-star corruption never halts a shard, and systemic failures stop cleanly for owner investigation.
