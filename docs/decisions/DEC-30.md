+++
area = "pipeline"
becomes = "test:tests/test_purity_forecast.py::test_noise_budget_reproduces_science_table"
date = "2026-12-12"
evidence = ["GATE-19", "base:ee9d7d63abba2003d590b16df41f09e24a793241", "docs/decisions/DEC-23.md", "docs/decisions/DEC-29.md", "docs/reports/GATE-03/r4-budget.json", "docs/reports/GATE-03/r4-budget.md"]
id = "DEC-30"
revised_at = "2026-12-12T23:52:22.410400912Z"
scope = ["src/purity_forecast.py", "CAL-16", "docs/reports/GATE-03/r4-budget.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "R4 noise budget frozen as U <= (2Y - A)/3521; at the low planning yield the host-unit sealed test cannot demonstrate R4, so CAL-16 is deferred and the host search runs in the discovery-search release state"

[author]
agent = "agent-2125156"
person = "junovhs"
+++

# DEC-30: R4 noise budget frozen as U <= (2Y - A)/3521; at the low planning yield the host-unit sealed test cannot demonstrate R4, so CAL-16 is deferred and the host search runs in the discovery-search release state

> **Corrected 2026-12-13 (GATE-21, outside review [REVIEW-2026-12-13](../runs/REVIEW-2026-12-13.md), every figure reproduced):** (1) eligible hosts are at most **3,278** (235 of the 246 R1 hosts and 8 FP-control hosts are in the roster; computed by `purity_forecast.eligible_hosts`), not 3,275; the shortfall is 148 hosts and the verdict stands. (2) "Any A > 0 makes it impossible on all 3,521" is too strong: the limit is **A > 0.0835**. (3) Stated precisely: *under the frozen conservative yield and efficiency assumptions, the available independent-host design cannot demonstrate R4.* The yield's provenance (P1-HOSTS planning, judged on the low value per DEC-23 as implemented in GATE-10) and its meaning must be fixed in the re-derivation, and A = independent false-positive incidence × VET-06 survival. (4) The legacy noise-only forecast no longer emits an R4 verdict; `noise_budget`/`budget_verdicts` are the only R4 path.

## Context

DEC-29 (2.1) required freezing R4's real noise budget, with DEC-23's astrophysical term and the surviving main-list yield, before choosing the sealed design. GATE-19 implemented it (docs/reports/GATE-03/r4-budget.md).

## Decision

U <= (2Y - A)/N, N = 3,521, Y = new detectable planets x completeness (0.9) x vetting keep (0.95) x main-list share (0.9), judged at the low planning yield of 2 (DEC-23). That gives Y = 1.54 and U <= 8.74e-4 even at A = 0, which needs 3,426 clean eligible independent hosts; at most 3,275 are eligible (before GATE-20's further exclusions), so C2 fails, and with any A > 0, C3 fails too. Under DEC-29 the catalogue purity claim (R4) is not demonstrable in the host scope: CAL-16 is deferred, and the host search proceeds in the discovery-search release state with R4 disclosed as not demonstrated. One allowed re-derivation, before any production outcome is seen: an independent yield estimate (occurrence x transit probability x measured completeness x not-yet-catalogued fraction) and A from VET-06's held-out false-positive survival; if C1-C3 then all clear, CAL-16 may be reconsidered. The yield is never taken from the host search's own discoveries for this purpose.

## Why

Freezing the budget before choosing the design prevents picking whichever design passes; the arithmetic shows the expensive sealed test would most likely end in an unsurprising failure (DEC-29: plug-in pass chance 0.35%) or couldn't pass at all, so its compute is better spent on discovery tooling.

## Alternatives rejected

Use the high yield (4): rejected, DEC-23 judges on the low yield and choosing the favourable planning number after seeing the arithmetic would be the post-hoc move DEC-29 forbids. Restate R4 as a point estimate: forbidden by DEC-29. Count non-host matched nulls toward U: supporting evidence only (DEC-29).

## Consequences

CAL-16 is deferred, not cancelled. GATE-20's exposure manifest is still built (it fixes the eligible count for any future reconsideration and for the finite-population audit). The readiness summary must say that R4 is not demonstrable in the host scope and that results are individual discoveries, not a purity-certified catalogue.
