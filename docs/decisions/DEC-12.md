+++
area = "product"
becomes = "test:test_status_carries_what_the_public_site_reads"
date = "2026-12-10"
evidence = ["SITE-03", "base:09a0f058d47669168cb8c0ec3d9ed9ee1ab9c715"]
id = "DEC-12"
revised_at = "2026-12-10T04:43:35.177302787Z"
scope = ["site/", "docs/status.json", "AGENTS.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "The public site is a science-communication front built from the project's records; announcements only as numbered circulars"

[author]
agent = "agent-2795283"
person = "junovhs"
+++

# DEC-12: The public site is a science-communication front built from the project's records; announcements only as numbered circulars

## Context

The old dashboard was a generic sci-fi telemetry page that went stale: it still showed the cancelled 10,000-star plan and mostly zeros. The owner wants the public, and news outlets, to follow along and to learn that anything ColdWorlds announces is new and real.

## Decision

coldworlds.strangesystems.dev leads with plain-language science communication (what we look for, how, where we are, what we've proved) and keeps receipts one hover or click away. Every number is computed from repository files (status.json, the scored bench file, benchmark_v1.json, RESEARCH_LEDGER.md) at build time and re-read from origin/main in the browser; no number is typed into page copy. Results are announced only as numbered circulars, issued with the owner's approval for new vetted results with a checkable prediction, never edited, corrected only by a later circular. Notebook entries are progress, not announcements. The look is an academic-paper and early-web touch (serif, mono labels, hairline boxes, graph-paper figures) used lightly; page structure is a normal website.

## Why

Credibility is the project's product. A page that can drift from the records, or that looks like hype, undercuts every later announcement.

## Alternatives rejected

Keep the sci-fi dashboard and fix its labels (ISS-03): rejected, the format itself read as busy rather than meaningful. A paper-like page with section numbers and margin notes: rejected by the owner because structure followed the aesthetic instead of aiding reading. Announcing milestones such as the blind test as circulars: rejected, circulars are reserved for new discoveries.

## Consequences

The Dot maintains phase1_step, now, bench, gate and circulars in status.json each cycle (AGENTS.md section 0 item 9, section 2 step 6). CI fails if those fields are missing or the bench score path dangles.
