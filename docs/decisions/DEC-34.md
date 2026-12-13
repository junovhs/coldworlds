+++
area = "pipeline"
becomes = "test:tests/test_gate_b2.py"
date = "2026-12-13"
evidence = ["CAL-38", "base:c2db4fd91fc19c34bdaa6dab05a4e5ab4f394861"]
id = "DEC-34"
revised_at = "2026-12-13T14:33:04.643190608Z"
scope = ["src/gate_b2.py", "docs/reports/CALV-W15/vetting-rt-rule-1.json", "docs/reports/CALV-W15/b2.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Gate B2 passed: vetting rule RT-1 frozen for routed detrending (dur 0.35, edge 0.67, late 18) before the held-out half is read"

[author]
agent = "agent-3833663"
person = "junovhs"
+++

# DEC-34: Gate B2 passed: vetting rule RT-1 frozen for routed detrending (dur 0.35, edge 0.67, late 18) before the held-out half is read

## Context

DEC-27 Gate B2 requires vetting re-tuned on the tune half under routed detrending (RT) to give main-list noise stars <= 2 and low-list noise stars <= 12 while main-list planted recovery is >= v1 at 3.0 d + 15. B1 passed at 06:53 UTC (+48 at search stage). The tune half (CALV-W15 stage tune, R3-W15, R1-W15 at 1.5 d; CAL-V at 3.0 d) is sealed; stage hold is still running and is reserved for Gate C's single look.

## Decision

Vetting thresholds for RT are those chosen by src.vetting_rule.tune with v1's grid and 5% planted-loss budget on the RT tune rows: duration ratio < 0.35, >= 67% of events within 1.5 d of a data edge, or pass >= 2 at 300-700 d with SDE < 18 veto a peak; DEC-25's main-list tier and mirrored accounting unchanged. Frozen in docs/reports/CALV-W15/vetting-rt-rule-1.json (sha256 717affb997a39cbef7b84c10b9f54716610b9e0a3fda32ee583998a03cefd64e). B2 result on the tune half: main-list noise stars 0, low-list 9, main-list planted planets 207 vs 159 (bar 174): PASS. v1 stays the production default until Gate C passes.

## Why

DEC-27 fixed the bars and the tuning tools before any number was computed; the tuner is deterministic and saw only tune-half rows; the baseline reproduces the published VET-23 tune-half table exactly (2 main, 8 low), so the comparison is like for like.

## Alternatives rejected

Keep v1's thresholds unchanged on RT (also within the bars: 0 main, 8 low, 207 planted) — rejected because DEC-27 specifies a re-tune and the tuner's objective prefers the chosen set; pick the grid point that minimises low-list nulls — rejected as selecting on the gate's own bars.

## Consequences

Gate C judges this frozen file once on stage hold (after its DONE), alongside R6 on the RT code path and one R1 re-measure. One new mirrored classification (reflected KIC 10934543) is disclosed; counted as noise it would make main = 1, still within the bar. Known false-positive rejection is 0/26 here, so R5 still depends on later vetting stages.
