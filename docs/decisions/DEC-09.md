+++
area = "operations"
becomes = "history"
date = "2026-12-10"
evidence = ["DOC-01", "OPS-03", "OPS-04", "base:91b24e191d2b0f9626da1123d8a952387574c0b5"]
id = "DEC-09"
revised_at = "2026-12-10T03:36:13.287760806Z"
scope = ["AGENTS.md", "CLAUDE.md", "docs/runs/CAPTAIN-QUEUE.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Run ColdWorlds with three roles: the Dot grinds, Claude captains, Claude Science vets big initiatives"

[author]
agent = "agent-2406706"
person = "junovhs"
+++

# DEC-09: Run ColdWorlds with three roles: the Dot grinds, Claude captains, Claude Science vets big initiatives

## Context

A ChatGPT 'Dot' was running hourly but drifting: code left uncommitted, an invalid runner assumed, an unrealistic throughput plan. A stronger model reviewing once a day corrected course quickly, and a Claude Science literature review caught a strategic error before compute was spent.

## Decision

The Dot (ChatGPT, hourly, AGENTS.md) grinds without stopping. Claude is the captain (CLAUDE.md): it meets the owner once or twice a day, corrects the Dot, steers and accelerates; its orders in AGENTS.md §0 override the Dot. Claude Science vets every new initiative and every tier C/D run before time is risked. The Dot writes the question in the run plan and keeps working on other cleared tasks; the owner runs it. The Dot leaves questions for the captain in docs/runs/CAPTAIN-QUEUE.md.

## Why

Cheap continuous grinding combined with expensive, high-judgement review at the points where mistakes are costliest. This is the owner's chosen way of working.

## Alternatives rejected

Letting the Dot plan on its own was rejected: it drifted within a day. Having the captain do all the work was rejected: it is not continuously available.

## Consequences

The Dot never sits idle waiting for review. Captain reviews follow CLAUDE.md's routine and check the Dot's claims against data on disk.
