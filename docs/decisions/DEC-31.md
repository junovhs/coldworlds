+++
area = "operations"
becomes = "history"
date = "2026-12-13"
evidence = ["GOV-01", "base:2b53de55fb8980b9e0550201ec0ff75a04a7bb64", "docs/orders/ADOPTION-CW-EO-001.md", "docs/orders/CW-EO-001.md", "docs/orders/LAUNCH-CONDITIONS.md", "docs/runs/CAPTAIN-QUEUE.md"]
id = "DEC-31"
revised_at = "2026-12-13T00:29:57.217611208Z"
scope = ["docs/orders/CW-EO-001.md", "README.md", "AGENTS.md", "CLAUDE.md", "docs/runs/CAPTAIN-AUTOPILOT.md", "docs/runs/README.md", "docs/decisions/INDEX.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Adopt CW-EO-001 as the founding strategic directive; ChatGPT Project Captain, Claude Execution Lead"

[author]
agent = "agent-2125156"
person = "junovhs"
+++

# DEC-31: Adopt CW-EO-001 as the founding strategic directive; ChatGPT Project Captain, Claude Execution Lead

## Context

On 2026-12-13 the owner directed adoption of Executive Order CW-EO-001 v1.0 'The first discovery' as ColdWorlds' founding strategic directive, with reconciliation of governing documents and execution of Appendix A.

## Decision

CW-EO-001 v1.0 is adopted and filed at docs/orders/CW-EO-001.md (PDF sha256 a70d9700...). It governs conflicting project strategy and role descriptions; owner directives prevail; registered experiments keep their original rules (§10.3). Roles: owner (final authority, §2.1), ChatGPT as Project Captain (priorities, conflicts, tests, evidence review, release recommendations; tier C sign-off), Claude as Execution Lead (live runs, implementation, recovery, tests, provenance, handovers; custodian of running jobs), Claude Science or an owner-designated substitute for independent science review. Existing references to the captain in scientific sign-offs transfer to the Captain (§2.5); existing specific authorizations remain valid within scope (§2.1). Prior decisions DEC-01 to DEC-30, standing owner restrictions and the Dot's stand-down are preserved. Next operational priorities: the unexplained-event archive, the first 500-host campaign (400 ranked + 100 seeded random, staged 50 then blocks of <= 100), and a trustworthy test of competing orbits (§1.4); the scientific standard is §7. Conflicts found at adoption are queued for the Captain in docs/runs/CAPTAIN-QUEUE.md (Q1-Q7).

## Why

The owner's direction. The order also sharpens the project toward one well-evidenced discovery, separates discovery from catalogue certification, and fixes the orbit-exclusion failure the outside review found.

## Alternatives rejected

Keep Claude as captain (rejected: the owner appointed ChatGPT). Rewrite prior decisions to match the order (rejected: §10.3 and §10.4 forbid silently rewriting history; prior decisions stand and conflicts are queued).

## Consequences

CLAUDE.md becomes the Execution Lead's instructions; CAPTAIN-AUTOPILOT.md stays as the working runbook and handover (filename kept for history); tier C sign-off moves to the Captain; the scheduled heartbeat prompt needs the owner to install the drafted Execution Lead version; the Ishoo plan outcome moves to launch readiness for the 500-host campaign; the public status gains discovery stages.
