# Outstanding launch conditions for the first 500-host campaign (CW-EO-001 A.1)

One list, maintained by the Execution Lead. Each condition has an owner (who must act or sign) and an evidence link (what proves it). "Met" needs a receipt. Created 2026-12-13 at adoption. Update in place and keep the history in git.

Roles (CW-EO-001 §2): **Owner**, **Captain** (ChatGPT), **EL** (Execution Lead, Claude), **Science** (Claude Science or an owner-designated substitute, run by the owner).

| # | Condition (clause) | Owner | State | Evidence / where it will live |
|---|---|---|---|---|
| L1 | DEC-27 Gate B1: tune-half planted gain under routed detrending ≥ +20, 300–730 d ≥ −2 (§3.1) | EL (mechanical verdict) | **running**: CALV-W15 stage tune 103/1,244 at 00:23 UTC, ETA about 07:00 UTC | [CALV-W15 plan](../runs/CALV-W15.md), `src/gate_b1.py`, CAL-35 |
| L2 | DEC-27 Gate B complete: stage hold (10.8 h, tier C) and B2 vetting re-tune (main-list noise ≤ 2, low ≤ 12, main-list planted recovery ≥ v1 + 15) (§3.1) | EL runs; **Captain** confirms the tier C stage hold (conflict Q1) | open | [DEC-27](../decisions/DEC-27.md) |
| L3 | DEC-27 Gate C: R6 on the new code path, one R1 re-measure on frozen v2 (≥ 247/290; 300–730 d reported separately), one held-out CAL-V look (§3.1) | EL; Captain sign-off | open | [DEC-27](../decisions/DEC-27.md), [Gate A](../reports/CAL-V/gate-a.md) |
| L4 | Frozen pipeline revision and environment (lock file, warm numba cache, detrending configuration from Gate C) (§4.3, §10.1) | EL | open (depends on L3) | R6 kit `docs/runs/R6.md` pattern |
| L5 | Roster verification: identity, usable cadences (today only archive product presence), crowding, catalogue status, benchmark exclusions (8 done), labelled prior-search overlap (Hansen & Dittmann 2026: 1,605 systems, exact roster unavailable, 4 explicit exclusions) (§4.1) | EL | partial | [P1-HOSTS-targets.json](../../shards/P1-HOSTS-targets.json) (sha256 `2884db87…`, blockers listed inside) |
| L6 | Eligibility and exposure audit per KIC (GATE-20): development use, R1 use, null outcomes seen; provisional 3,278 after R1 and FP exclusions (§9.2) | EL | partial | `purity_forecast.eligible_hosts`, GATE-20 |
| L7 | 500-host selection: 100 seeded random drawn first from the eligible pool, 400 ranked by pre-existing metadata (multiplicity, transit-duration noise, useful coverage, later observing opportunities); scoring function, missing-value policy and tie rule published before selection; known TTV systems not admitted by exception; shortfall reported (§4.2) | EL drafts; **Captain** approves | open | to be: `docs/orders/HOSTS-500-SELECTION.md` + selection code |
| L8 | Science review of the 500-host selection as a new target pool (§10.1: every new target pool needs science review before its first run; DEC-29 approved the host programme, not this targeted selection) | **Science** (via owner) | open (conflict Q4) | to be: a question in `docs/runs/` |
| L9 | Event archive schema and retention policy: measured events, predicted windows, weak measurements and gaps kept apart; signed measurements; windows needed to reproduce non-detections; never a predicted window as an observed transit (§5.1, §5.4) | EL | open | to be: `src/event_archive.py` |
| L10 | End-to-end rehearsal: source photometry to reproducible dossier on development examples, including a planet, a false alarm and an ambiguous case (§3.3, A.2) | EL | open | HOSTS-03 |
| L11 | Orbit evidence status: current exclusions diagnostic, no uncalibrated exclusion removes a signal (§3.3, §6.4) | EL | **met** (scores flagged `diagnostic_only`; no exclusion feeds any list) | [HOSTS-04/06 report](../reports/HOSTS-04/index.md) |
| L12 | Candidate rules frozen: queues A (≥ 4 good events), B (3), C (pairs preserved only); DEC-25 tiers; classes per §7.1 (§5.2, §7) | EL | **met** for A/B tiers (DEC-25, DEC-29); class definitions to be encoded in the dossier (L10) | [DEC-25](../decisions/DEC-25.md), [DEC-29](../decisions/DEC-29.md) |
| L13 | Blind second reviewer arrangement: who, what they receive (observations and comparison cases without the first disposition), how both judgements are recorded before reconciliation, disclosure of shared code and inputs (§2.4) | **Owner / Captain** | open (conflict Q5) | to be recorded in the launch record |
| L14 | Per-block recovery controls and null plan: injections in each block, null handling under DEC-29 (matched non-hosts for development only, §9.3) (§4.3, §4.4) | EL drafts; Captain approves | open | to be: run plan |
| L15 | Run plan with measured cost of the first 50-host monitored block (both sample groups), tier by measured duration, smoke stage (§4.4, §10.1) | EL | open | to be: `docs/runs/HOSTS-500.md` |
| L16 | Launch record: roster hash, pipeline revision and environment, thresholds and masks, input checksums, data exclusions, injection and null plans, event retention policy, candidate rules, blind reviewer arrangement, run budget; readiness items resolved or deferred under DEC-29 (§4.3) | EL | open | to be: `docs/orders/LAUNCH-RECORD-500.md` |
| L17 | DEC-30's pre-outcome re-derivation preserved or explicitly closed before the first production look (§4.3, §9.3) | **Captain** | open (conflict Q3) | [DEC-30](../decisions/DEC-30.md) |
| L18 | Captain's launch-readiness recommendation (A.2) | **Captain** | open | CAPTAIN-QUEUE |
| L19 | Owner's written approval of the first production launch (§2.1) | **Owner** | open | to be recorded in the launch record |

Not launch conditions, recorded so they aren't mistaken for blockers:
- **HOSTS-05's near-threshold gate** (≥ 500 evaluation systems, ≤ 1 wrong true-period exclusion) governs whether alias scores may *exclude* periods, not whether the search may run (§3.3, A.3).
- **CAL-28's matched non-host pilot** is development work for the catalogue route (§9.3), not a discovery launch condition (conflict Q2 asks the Captain to confirm).
- **CAL-16 stays deferred** (§1.4, §9.1).
