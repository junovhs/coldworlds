+++
area = "operations"
becomes = "history"
date = "2026-12-13"
evidence = ["GOV-02", "base:3b7546496f1e73cbb0b49be81bf64dcbb4f30d64", "docs/orders/CW-CR-001.md", "scripts/calvw15_chain.sh", "src/gate_b1.py"]
id = "DEC-32"
revised_at = "2026-12-13T00:48:36.973738155Z"
scope = ["docs/orders/CW-CR-001.md", "docs/orders/LAUNCH-CONDITIONS.md", "docs/runs/CALV-W15.md", "DEC-27", "DEC-30", "HOSTS-05", "HOSTS-08"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Captain's Ruling CW-CR-001 is the controlling interpretation: CALV-W15 hold authorized on a valid B1 PASS; DEC-27 resolves by success or registered fallback; DEC-30's pre-outcome option closed; selection needs Science review; reviewer roles fixed; DEC-27 to DEC-30 ratified"

[author]
agent = "agent-2125156"
person = "junovhs"
+++

# DEC-32: Captain's Ruling CW-CR-001 is the controlling interpretation: CALV-W15 hold authorized on a valid B1 PASS; DEC-27 resolves by success or registered fallback; DEC-30's pre-outcome option closed; selection needs Science review; reviewer roles fixed; DEC-27 to DEC-30 ratified

## Context

The Project Captain answered Captain queue Q1-Q7 on 2026-12-13 (docs/orders/CW-CR-001.md), relayed by the owner.

## Decision

(Q1) CALV-W15 stage hold is Captain-authorized (tier C, CW-EO-001 §10.1) to launch automatically on a valid B1 PASS: sealed tune stage, all 580 tune-side injection jobs reconciled (no unexplained missing receipts, no unresolved different-planet results, skips listed), an affirmative PASS line; held-out receipts computed but not inspected or scored before Gate C; B2 on the tune half only; on FAIL run DEC-27's fallback and don't launch. (Q2) Launch conditions: DEC-27 resolution, Gate C (if routed v2 is adopted), frozen pipeline, event archive and rehearsal, protection against uncalibrated alias exclusions, independent review of the targeted sample and the owner's authorization are conditions; CAL-28, CAL-16 and HOSTS-05's exclusion validation are not. A failed routed experiment leads to the registered 3.0 d reversion and a separate Captain readiness determination, not the end of discovery. (Q3) DEC-30's pre-production re-derivation is closed for the first 500-host campaign; CAL-16 stays deferred; campaign results are never used to manufacture assumptions for certifying the same campaign; exposure is recorded per KIC without excluding promising targets merely for earlier calibration use. (Q4) The 400 ranked + 100 random selection needs independent science review covering discoverability vs exhausted systems, concentration, useful TESS coverage and comparison integrity; 100 random drawn first with a committed seed; blocks 40+10, 4 x (80+20), 40+10 in seeded order; sequence: commit method, Science review, versioned revision, Captain approval, execute once, freeze. (Q5) ChatGPT outputs (reviews, order, rulings) are Captain outputs; Claude Science is the independent methodological reviewer; the blind second candidate reviewer is owner-designated with a defined packet and withheld items; both dispositions frozen before reconciliation; disagreement blocks promotion; seek an external professional astronomer for the first serious candidate, subject to the owner. (Q6) Execution Lead heartbeat recognized; one custodian per campaign. (Q7) DEC-27 to DEC-30 ratified with their corrections. HOSTS-05 must also preregister a paired v1/v2 comparison of true-period retention, wrong-alias rejection, correct and incorrect unique periods and unresolved multiplicity, by SNR, gaps, correlated noise and timing uncertainty.

## Why

Captain authority under CW-EO-001 §2.2; recording it keeps later sessions from re-litigating settled questions.

## Alternatives rejected

None recorded by the Execution Lead; the Captain weighed preserving DEC-30's option and accepted the opportunity cost of closing it.

## Consequences

Launch register L1-L4 now has two paths, L17 is met, L7/L8/L13 stay open; the B1 auto-chain enforces Q1; HOSTS-05 and HOSTS-08 carry the new requirements; the Day-7 review on 2026-12-20 expects a working archive record and one development case investigated end to end.
