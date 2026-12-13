+++
area = "pipeline"
becomes = "test:tests/test_gate_c.py"
date = "2026-12-13"
evidence = ["CAL-39", "docs/orders/CW-CR-003.md", "docs/reports/CALV-W15/gate-c-holdout.json", "docs/reports/CALV-W15/gate-c.md", "docs/reports/CALV-W15/hold-seal.json"]
id = "DEC-35"
revised_at = "2026-12-13T18:20:00Z"
scope = ["src/gate_c.py", "docs/reports/CALV-W15/gate-c-holdout.json", "docs/reports/CALV-W15/gate-c.md", "docs/orders/CW-CR-003.md", "docs/orders/LAUNCH-CONDITIONS.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "DEC-27 Gate C held-out look FAILED on low-list noise (14 vs <= 12); Path F executed, reverting to v1 (3.0 d) pending Captain L3 readiness determination"

[author]
agent = "execution-lead"
person = "junovhs"
+++

# DEC-35: DEC-27 Gate C held-out look FAILED on low-list noise (14 vs <= 12); Path F executed, reverting to v1 (3.0 d) pending Captain L3 readiness determination

## Context

Under DEC-27 and Captain's Ruling CW-CR-003 (Q9, filed in `docs/orders/CW-CR-003.md` before any stage-hold receipt was opened), adopting routed detrending (RT, 1.5 d below 300 d and 3.0 d at or above 300 d) with frozen vetting rule RT-1 (`docs/reports/CALV-W15/vetting-rt-rule-1.json`, sha256 `717affb997a39cbef7b84c10b9f54716610b9e0a3fda32ee583998a03cefd64e`) required all five frozen criteria to pass simultaneously on a single look at the sealed held-out half (`docs/reports/CALV-W15/hold-seal.json`, 1,813/1,813 verified receipts + 124 R1-W15 hold-side plain receipts, paired against CAL-V 3.0 d with zero accounting problems).

## Decision

The single held-out look (`CAL-39`, `docs/reports/CALV-W15/gate-c-holdout.json`, `docs/reports/CALV-W15/gate-c.md`) **FAILED** Criterion 2:

| Criterion | v1 (3.0 d) | RT + RT-1 | Frozen Bar (CW-CR-003) | Status |
|---|---:|---:|---:|---|
| 1. Main-list noise stars | 1 | **2** | <= 2 | PASS |
| 2. Low-list noise stars | 15 | **14** | <= 12 | **FAIL** |
| 3. Main-list planted recovery | 175 | **196** (+21) | >= 190 (v1 + 15) | PASS |
| 4. 300–730 d main-list planted | 11 | **11** (+0) | >= 9 (v1 - 2) | PASS |
| 5. Confirmed-planet vetting loss | 3/128 (2.34%) | **1/136 (0.74%)** | <= 5.0% exact | PASS |

Per DEC-27, CW-CR-001 Q2, and CW-CR-003 (zero retuning, no threshold substitution, no second look), **Path F is executed immediately**:
1. **v1 (3.0 d wotan biweight)** remains the production default (`src/control_bench.py`, `WOTAN_WINDOW_DAYS = 3.0`); routed detrending RT / RT-1 is not adopted.
2. **Missed-R1 disclosure retained:** v1 at 3.0 d recovers 236/290 confirmed planets (81.4%, below the 85% = 247/290 target; 11/17 = 64.7% at 300–730 d). Misses are driven by red-noise stars (CAL-26); any narrower low-beta subset reading is post hoc (DEC-27).
3. **Frozen 3.0 d discovery configuration submitted to the Project Captain (Q10)** for a separate L3 readiness determination before any production outcome is seen.

## Why

The pre-registered held-out bar is binding. Even though RT + RT-1 beat v1 on planted recovery (+21 main-list, all `< 300 d`), kept 300–730 d recovery identical (11 vs 11), had lower confirmed-planet loss (0.74% vs 2.34%), and had 1 fewer low-list noise star than v1 on the same hold half (14 vs 15, with 12 of RT's 14 coming from the 3.0 d leg at P >= 300 d), it missed the frozen <= 12 low-list noise bar. Changing the bar or retuning after seeing the hold half would violate CW-EO-001 §§3.1, 9.3 and CW-CR-003.

## Alternatives rejected

Retuning RT-1 on the hold half, scaling the <= 12 bar post hoc by curve count (1,126/1,060), or substituting v1 thresholds — all explicitly forbidden by CW-CR-003 and CW-EO-001 §9.3.

## Consequences

- Launch condition L1/L2 transitions to **Path F**; L3 now awaits the Project Captain's Path F readiness determination (Q10 in `docs/runs/CAPTAIN-QUEUE.md`).
- R6 on the RT code path and an R1 rerun on RT are skipped (not needed under Path F; R6 is already met on v1 at `docs/reports/R6/result.json`, 500/500 reproduced).
- Measured held-out sensitivity of v1 (3.0 d) on the 620 hold injections is recorded: 175/620 main-list (164/430 `< 300 d`, 11/190 `300–730 d`), 1 main-list and 15 low-list noise stars across 1,126 null curves (617 reflect, 509 scramble), and 3/128 (2.34%) confirmed-planet vetting loss.
