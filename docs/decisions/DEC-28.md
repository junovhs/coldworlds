+++
area = "pipeline"
becomes = "history"
date = "2026-12-12"
evidence = ["GATE-17", "base:d5c3b4f42a58aac2f8bc2b694c50b96be3ca2ce6", "docs/decisions/DEC-25.md", "docs/reports/CAL-V/gate-a.json", "docs/reports/CAL-V/tiers.md", "docs/runs/REVIEW-2026-12-12.md"]
id = "DEC-28"
revised_at = "2026-12-12T23:18:16.020090387Z"
scope = ["docs/decisions/DEC-25.md", "CAL-16", "CAL-28", "README.md", "docs/status.json"]
status = "accepted"
superseded_by = []
supersedes = []
title = "CAL-16's two-chance stopping rule is void (7.6% at the boundary); host-consuming null runs held until a host-dependence-aware redesign; 300-730 d recovery is a primary metric; first milestone is one substantiated long-period planet"

[author]
agent = "agent-2125156"
person = "junovhs"
+++

# DEC-28: CAL-16's two-chance stopping rule is void (7.6% at the boundary); host-consuming null runs held until a host-dependence-aware redesign; 300-730 d recovery is a primary metric; first milestone is one substantiated long-period planet

## Context

An external review forwarded by the owner on 2026-12-12 (docs/runs/REVIEW-2026-12-12.md) found that DEC-25 item (5)'s sealed-null rule, pass at 0/2,996 or 1/4,744 and fail at the second main-list survivor, passes with probability 0.07595 when the true per-curve rate is the 1e-3 bar: P = (1-p)^2996 + 2996 p (1-p)^4743. Each bound alone is a correct 95% limit; offering two chances to pass is the error. It also found that the two-thirds host split (about 2,347 hosts) cannot reach 1e-3 even with zero survivors if hosts, not curves, are the independent unit (best 1.276e-3). The captain recomputed every figure.

## Decision

(1) DEC-25 item (5)'s CAL-16 stopping rule is void; no sealed CAL-16 launches under it. Valid replacements at 5.0%, if trials are independent, are fixed-sample <= 1 survivor in 4,744, or sequential 3,500/5,171 or 4,000/4,836; which one, and on what unit, waits for Claude Science. (2) No host-consuming null run (CAL-28's unsealed pilot, CAL-16) starts until a redesign that treats host dependence is answered by Claude Science (docs/runs/SCIENCE-QUESTION-NULLS.md) and verified; the host split stays untouched meanwhile. (3) Known-planet recovery at 300-730 d (today 11/17 under v1 and under DEC-27's routed design) and main-list completeness by period band are primary reported metrics next to R1. (4) The README's first milestone is one previously unreported long-period planet around a known Kepler system, independently substantiated with a reproducible evidence package and a prospective prediction; 500+ worlds is a long-term aspiration. (5) The exploratory long-period dossier track and the matched detector-coincidence test are new initiatives and wait for Science. DEC-27 and CALV-W15 continue unchanged.

## Why

A pre-registered test whose real false-pass rate is 7.6% at the bar would certify a pipeline the bar is meant to reject; finding this before launch costs nothing, finding it after would void a sealed result. Spending host stars on pilots before the effective sample size is understood can make the final claim impossible to demonstrate at any cost.

## Alternatives rejected

Launch CAL-16 as written: rejected, it breaks its own error budget. Pick the fixed-sample 4,744 design now: rejected for now, it assumes independent curves while realizations of one host share variability, detector history and gaps, and 4,744 independent hosts don't exist in the 3,521-host scope. Drop the population purity claim now: left to Science; it is the runbook's narrower alternative if the redesign can't reach the precision.

## Consequences

CAL-16 and CAL-28 are blocked on the Science answer. R3/R4 in DEC-17 (<= 3 survivors in >= 3,000 curves; purity UL) are judged only after the redesign states its unit of independence. The window work (DEC-27, CALV-W15, Gate B) is unaffected. The public status shows 300-730 d recovery.
