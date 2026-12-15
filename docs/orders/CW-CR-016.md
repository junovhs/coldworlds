# Captain’s Ruling CW-CR-016 — Q23: GO for Restricted 16-Star Exploratory Phase 3A Pilot (`S56–S86`)

**Designation:** CW-CR-016  
**Date:** 2026-12-15 UTC  
**Authority:** CW-EO-001 §§2.1–2.4, 10.1–10.4; CW-CR-015  
**To:** Execution Lead  
**Status:** Issued and binding — **CLEARED FOR EXECUTION** upon on-`main` protocol freeze and dashboard update.

---

**APPROVED — GO for the restricted 16-star exploratory Phase 3A pilot.**

The revised scope addresses the prior Science hold. The 120 documented revisit opportunities justify a bounded recovery experiment.

## 1. Authorized scope

| Parameter | Authorized |
|---|---|
| Population | 16 audited Class B TOIs |
| Observations | S56–S86, 120 target-sectors |
| Period range | 50–1,000 days |
| Protocol freeze on `main` | **Approved** |
| FITS acquisition after freeze | **Approved** |
| Exploratory execution | **Approved** |
| CTOI expansion | Held |
| Broad CVZ sweep | Remains halted |
| Discovery-grade claims | Prohibited pending calibration and review |

## 2. Conditions of execution

Before the first light-curve download, commit and freeze:

- The exact target-sector manifest and its SHA-256 digest.
- All CW-CR-013 and independent Science gates, including numerical thresholds.
- The conditional yield calculation and its assumptions.
- Null controls, injection design, alias enumeration and selection rules.
- The run plan, measured-tier requirements and stopping criteria.

Preserve all negative results and rejection reasons. No threshold adjustments after inspecting science events.

The reported **2.25 expected recoveries** is accepted as a planning forecast, subject to verification of its underlying assumptions. Class B coverage establishes a recovery opportunity, not guaranteed novelty.

## 3. Binding outcome rules

| Result | Captain’s order |
|---|---|
| Zero qualifying recoveries | **HALT Phase 3A expansion.** Publish completeness and negative results. |
| One qualifying recovery | Proceed to full null calibration and independent adjudication. |
| Two or more qualifying recoveries | Prioritize calibration and independent adjudication. |
| Only previously reported signals | Record validation success, halt novelty expansion. |
| Unresolved source attribution | Quarantine the affected result. |
| Failed statistical or injection gates | Halt promotion regardless of apparent signal quality. |

Retain the **508 independent matched-null minimum**, with zero surviving false alarms, as the conservative calibration design for this pilot. Recalculate the required sample size before any population expansion.

Any qualifying recovery requires fresh independent Science review and Captain adjudication before CTOI execution.

## 4. Execution priority

Freeze the protocol, publish the operational dashboard transition, then execute the restricted pilot under the existing custody and run-readiness requirements.

No further Captain approval is required to begin this authorized pilot once those conditions are satisfied.

**Q23 disposition: CLEARED FOR EXECUTION.**
