# Open review findings reconciled with completed work (CW-EO-001 A.1)

Every finding from the outside reviews and Claude Science answers that CW-EO-001 relies on, with what was done and its evidence. "Done" means landed with a receipt. Nothing here should be redone (A.1: "Do not repeat verified work"). Prepared by the Execution Lead on 2026-12-13.

## First outside review (2026-12-12; [record](../runs/REVIEW-2026-12-12.md))
| Finding | Status | Evidence |
|---|---|---|
| CAL-16 two-chance rule passes 7.6% at the bar | Done: rule voided | [DEC-28](../decisions/DEC-28.md) |
| ~2,347 sealed hosts can't reach 1e-3 | Done: redesign via Science | [DEC-29](../decisions/DEC-29.md) |
| Concentrate on known systems; three products | Done | DEC-29, README milestone |
| Keep DEC-27 as registered; report 300–730 d recovery | Done; Gate B running | [Gate A](../reports/CAL-V/gate-a.md) (11/17 routed), [CALV-W15](../runs/CALV-W15.md) |
| Long-period track with dossiers | Approved (DEC-29); dossier not built | HOSTS-03 (open) |
| Detector-coincidence test | Bounded by DEC-29; not started | VET-27 (open) |
| README milestone | Done | [README](../../README.md) |

## Claude Science, null redesign (2026-12-12; [answer](../runs/SCIENCE-QUESTION-NULLS.md))
| Finding | Status | Evidence |
|---|---|---|
| Host-unit sealed design (3,000 × both families) or randomized primary | Recorded; CAL-16 deferred by DEC-30 | DEC-29, [DEC-30](../decisions/DEC-30.md) |
| Freeze U with DEC-23 in full before the design | Done | [r4-budget](../reports/GATE-03/r4-budget.md), `src/purity_forecast.py` |
| Exposure manifest | Partial (roster intersection in code) | GATE-20 (open) |
| Pilot on matched non-hosts | Issue rewritten; not run | CAL-28 (open) |
| Alias engine is the top discovery priority | v1 built, withdrawn; v2 built | [HOSTS-04/06 report](../reports/HOSTS-04/index.md) |
| Loss evidence needs ≤ 1 in 500 independent evaluation injections | Recorded in DEC-29 (6); applied in HOSTS-05 and VET-27 | DEC-29 |

## Second outside review (2026-12-13; [record](../runs/REVIEW-2026-12-13.md))
| Finding | Status | Evidence |
|---|---|---|
| HOSTS-04 validation used the fitted ephemeris | Done: validation now withholds a real transit; events need coverage. **Still open:** per-event measured times from search-selected detections (§5.1 forbids predicted windows as observed transits) | HOSTS-06; HOSTS-05 (open) |
| v1 disfavoured true periods 271/4,500 | Done: reproduced with the reviewer's script and **independently** (272/4,500, own harness, new seeds); v2: 1/4,500 and 7/4,500 | [evidence](evidence/README.md) |
| Injection into judged flux; mismatched detectors; 200-draw saturation; marginal products | Done: v2 uses a flux likelihood ratio, one shared depth, exact quadrature, no injection | `src/alias_engine.py` |
| Enumeration counterexample (100 / 500.35 / 900 d) | Done; regression test | `tests/test_alias_engine.py::test_a_feasible_period_is_not_lost_to_a_least_squares_fit` |
| next_transits hard-coded duration | Done: fit covariance | same file |
| §6.3 items not yet in v2: exposure integration, dilution, correlated-noise model beyond box means, Monte Carlo uncertainty, upstream selection | **Open** | HOSTS-05 |
| §6.4 preregistered strata and minimum wrong-alias rejection vs a baseline | **Open** | HOSTS-05 |
| DEC-30: 3,278 eligible, A_max 0.0835, yield provenance, VET-06 × incidence | Done | DEC-30 correction note, GATE-21 |
| Legacy forecast emits r4_met | Done: `noise_only_forecast`, one verdict path | `src/purity_forecast.py` |
| Main-list share from injections (3,420 / 6,476) | Done (sensitivity) | r4-budget |
| Gate A 6.2% wording | Done | Gate A report |
