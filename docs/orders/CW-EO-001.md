# Executive Order 001: The first discovery

**CW-EO-001 · Version 1.0 · 13 December 2026 UTC.** Issued by the ColdWorlds Project Captain at the owner's direction. Adopted by the owner on 2026-12-13 as the founding strategic directive ([adoption record](ADOPTION-CW-EO-001.md), [DEC-31](../decisions/DEC-31.md)).

Text transcribed from the issued PDF ([CW-EO-001.pdf](CW-EO-001.pdf), sha256 `a70d9700cbbf73acf2f51357b97e78589c0752252ada38331d4f8f40edc8f303`). The PDF is controlling if they differ. Reference clauses as "CW-EO-001 §6.4". Amendments follow §10.4 and are listed at the end. Supplemented by [CW-EO-002](CW-EO-002.md) (Gaia DR4 dossier integration & Campaign 2 scoping, 2026-12-13; does not amend CW-EO-001).

---

## 01 The first discovery

> Find one previously unreported long-period transiting planet around a known Kepler planetary system. Establish which star dimmed, explain why, and predict when it will happen again. Seek an independent observation capable of proving us wrong.

**1.1 Mission.** I direct ColdWorlds to concentrate its next campaign on individual discoveries in archival Kepler data. The first search covers periods of 30–730 days, with special attention to 300–730 days. Our first question for each promising signal is simple. What observation would tell us whether this is a planet?

**1.2 What counts as success.** The first milestone requires a novel planetary interpretation, reproducible evidence, independent observational support, a blind second assessment and a timestamped, testable prediction. Report the exact status achieved under §7. Independent support alone does not confer formal validation or confirmation.

**1.3 The longer ambition.** Build a reproducible census of cold worlds and their companions across Kepler, K2 and TESS, using astrometry and dynamics where they constrain the system. A programme reaching 500 worlds remains an aspiration. Measured yields, sensitivity and reliability will determine whether that scale is credible. No discovery count is a quota.

**1.4 Immediate disposition.** Continue work already cleared under its recorded plan. Preserve the calibration holdout. Keep CAL-16 deferred. Make the unexplained-event archive, the first 500-host campaign and a trustworthy test of competing orbits the next operational priorities. Begin preparation in parallel. Launch authority is governed by §§2–4.

**The standard for progress is a question about an actual star that we can now answer, or a demonstrated improvement in our ability to answer it.**

## 02 Command and authority

> One person owns the project. One captain sets scientific direction. Every consequential claim must withstand independent review.

**2.1 Owner.** The owner retains final authority over mission, resources, appointments and release. Owner approval remains necessary for the first production launch, tier D commitments, new spending, external contact, public release and any change to protected data access or the owner's explicit restrictions. Existing specific authorizations remain valid within their scope.

**2.2 Project Captain.** The owner appoints ChatGPT as Project Captain. I set priorities, resolve conflicts, commission tests, review the evidence, stop unproductive work and recommend releases. I must identify what would overturn my own recommendation. I cannot supply an independent sign-off for a method or decision I authored.

**2.3 Execution Lead.** Claude, the incumbent coding agent, is designated Execution Lead. Continue stewardship of live runs, implementation, recovery, tests, provenance and handovers. Exercise routine technical judgment within approved plans. Bring the Captain a decision only when the answer changes the science, a protected boundary or the use of substantial resources. Keep unrelated cleared work moving.

**2.4 Independent science and candidate review.** Retain Claude Science or an owner-designated independent substitute for new initiatives and tier C/D review. Give a second candidate reviewer the underlying observations and comparison cases without the first reviewer's disposition. Record both judgments before reconciliation. Disclose shared code, shared inputs and reviewer conflicts. AI agreement cannot substitute for an independent observation.

**2.5 Continuity of operations.** Existing references to the captain in scientific sign-offs transfer to the new Captain on adoption. Custody of running jobs stays with the Execution Lead. The hourly Dot remains stood down until the owner explicitly lifts that order. No agent inherits another agent's credentials, machine access or permission to publish. Record decisions in the repository so work can continue across sessions.

## 03 Orders for the next campaign

> Work may proceed concurrently when the evidence is independent. A blocked catalogue test must never leave a cleared discovery investigation idle.

**3.1 Protect the work already in flight.** Verify current state from live receipts before touching any job. Finish or reconcile DEC-27 Gates B and C in their registered order. Preserve the fallback, failure conditions, data splits and record of prior looks. Report recovery above 300 days separately. Never reopen a sealed sample to improve a disappointing result.

**3.2 Begin these three workstreams now.**
- **Discovery preparation.** Resolve roster overlap, cadence usability and known-system handling. Build the event archive on development records. Prepare the 500-host manifest, selection code, matched controls, blind review packet and a costed pilot.
- **Orbit inference.** Reopen HOSTS-04 for scientific validation. Retain its software checks. Mark current exclusions diagnostic. Implement the withheld-event experiment and period-feasibility requirements in §6 before adding consequential TESS exclusions.
- **Evidence integrity.** Reconcile DEC-30, GATE-20 and the forecast interface under §9. Keep that correction small. Do not commission an occurrence-rate study simply to reopen CAL-16.

**3.3 Execute in this order.** First demonstrate the complete path from source photometry to a reproducible dossier on development examples, including a planet, a false alarm and an ambiguous case. Then complete the launch record in §4. Once cleared, search the first blocks and begin reviewing signals as soon as their batches are sealed. Orbit development may continue under a separate version while signals are collected. No uncalibrated exclusion may remove a signal.

**3.4 Allocate effort deliberately.** Start with 40% of discretionary effort on real-star searches and case investigation, 25% on discovery methods, 20% on independent checks and 15% on calibration and infrastructure. These are planning weights. Record substantial departures and the decision they unlock. Before launch, spend the real-star allocation on corpus preparation and case rehearsal.

## 04 The first 500 hosts

> This is a targeted discovery campaign. Its selection process must be reproducible even though its yield cannot be extrapolated directly to all Kepler stars.

**4.1 Freeze the sample before seeing outcomes.** Start from the 3,521-entry P1-HOSTS snapshot of confirmed and candidate hosts. Verify identity, prior-search overlap, usable cadences, crowding, catalogue status and benchmark exclusions. Label unresolved overlap. Retain each rejection reason and the full parent roster. A previously searched star can support a genuinely new result, subject to the novelty check.

**4.2 Select for discovery and for learning.** Reserve 400 positions for promising systems and 100 for a seeded random comparison drawn first from the eligible pool. Rank the remaining stars using pre-existing metadata on multiplicity, transit-duration noise, useful Kepler coverage and later observing opportunities. Publish the scoring function, missing-value policy and tie rule before selection. Do not inspect unexplained dips to choose stars. If fewer than 500 qualify, report the shortfall and use only eligible stars.

The comparison group measures what the targeting strategy may overlook. It is too small to certify rare false-alarm rates. Known timing-variable systems remain subject to their separate residual and null checks. Do not admit them through a ranking exception.

**4.3 Launch record.** Before the first production look, record the roster hash, pipeline revision and environment, threshold and mask choices, input checksums, data exclusions, injection and null plans, event retention policy, candidate rules, blind reviewer arrangement and run budget. Resolve applicable readiness items and record which earlier catalogue requirements are deferred under DEC-29. Apply §10 approvals. Preserve DEC-30's pre-outcome option or explicitly close it.

**4.4 Stage the campaign.** Use the first 50 of the 500 as a monitored block with both sample groups represented. Count those stars in the results. Check receipt integrity, recovery controls, data failures, detector clusters and review workload before expansion. Continue in blocks of at most 100 under unchanged rules. Evaluate the campaign at 500 before enlarging the pool. Any outcome-driven change starts a distinct exploratory version.

## 05 Preserve the unexplained events

> A weak dip that fails today's periodic search may supply the decisive observation for another orbit. Preserve enough information to test that possibility later.

**5.1 Build a reusable archive.** Store a stable event ID, KIC, source product and revision, cadence indices, time standard, measured mid-time and uncertainty, duration and depth with uncertainties, local noise, coverage, quality flags, quarter, season, output and row where available. Link raw and corrected flux, masks, extraction settings, pixel data and neighbouring-source checks. Store the search pass, every associated hypothesis, the reason for each disposition and the version that made it.

Distinguish measured events, predicted windows, weak measurements and gaps. Preserve signed measurements, including brightenings, plus the observation window needed to reproduce non-detections. Never convert a predicted window with cadences into an observed transit by definition.

**5.2 Operate three queues.**
- **A · Four or more good events.** Apply the frozen periodic and main-list rules. Give each survivor an individual investigation.
- **B · Three good events.** Open alongside A. Assign the same access to source checks and follow-up. Reserve review capacity for the longest periods. Retain every qualifying signal internally, including those beyond a public list cap.
- **C · Two events.** Preserve pairs now. Systematic pairing and promotion require a separate approved experiment covering chance coincidences, timing uncertainty, aliases and the number of searches performed.

**5.3 Test three discovery hypotheses.** First, ask whether weak predicted transits distinguish competing periods. Second, test whether consistent pairs survive controls for unrelated dips. Third, investigate whether timing variations of known planets constrain an unseen companion whose predicted transits agree with independent photometry. Compare each proposal with the frozen pipeline at matched false-alarm cost. Record sensitivity gained, genuine signals lost and compute per host.

**5.4 Pay once for retrieval.** Cache reusable measurements or compact references with product checksums. Make every retained signal reconstructible from the archive. Reprocess the full population only when a documented change could alter a scientific decision.

## 06 The rule for excluding an orbit

> No orbital period may be discarded merely because a predicted event falls below a box signal-to-noise threshold. A weak dip can favor the very orbit a threshold would reject.

**6.1 Repair the failure before using the verdict.** The external review's four-transit stress test supplied three events and left the fourth in the flux. The original engine disfavoured the true period in 271 of 4,500 synthetic trials. Reproduce this result against the reviewed revision. It is a controlled failure example, not a production error estimate. The original 12 clear injected planets remain useful software checks.

**6.2 Enumerate feasible solutions.** Test each integer-cycle assignment for an epoch and period satisfying all timing intervals. Keep the feasible range. A least-squares optimum outside one interval does not prove infeasibility. Include the regression case at days 100, 500.35 and 900 with ±0.2-day tolerance. An epoch of 100.175 days and a 400-day period satisfy all three.

**6.3 Evaluate all the observations.** Use signed flux measurements at every informative predicted epoch. Fit a shared physical model with exposure integration, dilution, correlated noise, coverage and timing uncertainty. Propagate epoch–period covariance. Compare transit and no-transit explanations. Simulate shared planetary parameters jointly across epochs. Gaps carry no exclusionary weight.

Never estimate sensitivity by adding a second transit on top of a possible real event. Use representative control epochs or simulated residuals. Apply the same search to simulations and observations. Propagate Monte Carlo uncertainty. Account for all aliases and the upstream selection process.

**6.4 Validate the decision on independent systems.** Preregister near-threshold strata and a useful minimum wrong-alias rejection rate against a baseline. Require at most one false true-period exclusion in at least 500 independent evaluation systems in the primary stratum to support a below-1% loss claim at one-sided 95% confidence. Test gaps, timing variations, realistic stellar noise and deliberately withheld events. Report true-period retention, wrong-alias rejection and correct unique solutions separately. Retaining every orbit cannot pass. Treat the existing 1% joint missing-event threshold as diagnostic until calibrated. Keep competing periods alive.

## 07 The evidentiary standard

> Each public statement must say what the observations establish, what remains uncertain and what evidence would change the classification.

**7.1 Classes and authority.**
- **Search signal.** A recorded detection with source data and a reproducible search receipt. It carries no planetary claim.
- **Investigated signal.** The dossier identifies completed checks, missing evidence, competing explanations and outstanding tests. Use this class when source attribution or instrumental origin remains materially unresolved.
- **Planet candidate.** Under the initial A/B programme, require at least three individually supported events, the dossier below, blind second review and a checkable prediction. Report surviving periods and unresolved limitations. A unique period is unnecessary if the ambiguity is explicit.
- **Independently substantiated candidate.** A separate observation materially strengthens the planetary interpretation and discriminates against a serious alternative. Re-extraction of the same pixels checks robustness only.
- **Validated or confirmed planet.** Require an appropriate quantitative validation that accounts for instrumental and astrophysical alternatives, or independent physical confirmation. Record the actual method and limitations. The owner authorizes release after independent scientific review.

**7.2 Minimum dossier.** Show every event in raw and corrected data, local baseline, timing, depth, duration, uncertainty and quality history. Include an alternative extraction, joint transit fit and evidence that one excursion does not drive the result. Examine detector coincidences, seasonal recurrence, pixel localization, nearby stars, dilution, known inner planets, odd/even differences, secondary eclipses and contamination by other ephemerides. An unmeasurable offset is unresolved.

List all viable periods, rejected solutions with evidence, missing observations, archival follow-up and future windows. Search prior catalogues, threshold-crossing events, published searches and the literature. Distinguish a new signal from a new interpretation of a previously reported one.

**7.3 Duty to challenge.** Name the strongest surviving alternative and the observation that would distinguish it. Preserve reviewer disagreement. A credible unresolved contradiction blocks promotion. Restore, downgrade or withdraw a claim when the evidence changes. Preserve the original record and link the correction.

## 08 Independent tests and follow-up

> For each serious case, identify the next observation with the greatest power to separate the remaining explanations. Use existing observations first.

**8.1 Search the archives.** Map surviving ephemerides onto actual Kepler and TESS cadences in a documented common time system. Verify target identity, aperture, observing duty cycle, bandpass, noise, dilution and transit duration. Sector coverage alone does not establish sensitivity. Use Gaia, radial velocities or dynamical constraints when the observations are available and sensitive to the proposed system. Report upper limits honestly.

**8.2 Protect independent evidence.** Before opening a reserved follow-up interval, freeze the orbital solutions, windows, uncertainties, expected signal, extraction method, decision statistic and threshold. Log which data helped select the hypothesis. Data inspected during selection may refine the orbit but cannot later be presented as an untouched prediction test. Preserve unsuccessful searches and all alternative windows examined.

**8.3 Make a prediction that can fail.** Each release record must identify the star, time standard, epoch, period or alias set, transit depth and duration ranges, uncertainty model, required precision and coverage, and interpretation of a detection, informative absence or inconclusive observation. Timestamp and hash the record before the test. Score all windows against the frozen rule. Retain misses beside successes.

**8.4 Direct scarce observing effort.** Prioritize accessible windows that distinguish several plausible aliases, test source attribution or resolve the principal false-positive explanation. Include the chance that the observation will be sensitive enough to matter. State the requested measurement, expected precision, observing time and decision it would change. Obtain owner authorization before contacting observers or committing resources.

**8.5 When a case stalls.** If available observations cannot separate the remaining hypotheses, retain the case with its next useful date and evidence requirement. Move review effort to another star. If no viable period survives calibrated tests, retire the periodic interpretation and retain the event record for other explanations.

## 09 Calibration and protected claims

> Preserve the catalogue standard. The discovery campaign may produce individually supported results while the reliability of the full list remains unestablished.

**9.1 The catalogue gate.** Keep DEC-23, DEC-29 and DEC-30 in force subject to the corrections below. CAL-16 remains deferred. No list-wide purity certification, population occurrence rate or extrapolation from the targeted campaign is authorized. A discovery list must disclose selection, incomplete vetting and the absence of catalogue certification.

For a main-list planning purity of at least one third, require U ≤ (2Y − A) / N. Here Y is expected genuine surviving main-list planets, A is expected surviving astrophysical contaminants, N is the search population and U is the one-sided 95% noise upper limit per host. Align units if multiple signals per host are counted. A noise bound alone cannot guarantee purity when other inputs are uncertain.

**9.2 Correct the record, keep the decision.** Under the frozen scenario Y = 1.539, A = 0 and N = 3,521, the independent zero-survivor design needs 3,426 hosts. The reviewed roster intersects 235 of 246 recovery hosts, leaving 3,286 after that exclusion. Excluding eight additional false-positive controls leaves 3,278. These are provisional counts. Complete GATE-20. Even all 3,521 would allow only about 0.08354 expected astrophysical contaminants in this scenario.

Retire the legacy noise-only eligibility verdict. Define the yield denominator to prevent double-counting losses. Estimate main-list recovery by period and host properties, weighted for the undiscovered population. Combine false-positive incidence with measured survival. Preserve low-yield sensitivity and the original arithmetic.

**9.3 No moving the goalposts.** Only the independent pre-production re-derivation in DEC-30 may reopen this calibration route. Freeze any eligible design before outcomes. Keep repeated transformations clustered by host. Use CAL-28 matched non-hosts for development only. A failed sealed test remains failed. Publish the limitation and use genuinely independent evidence for a future claim.

## 10 Enforcement and succession

> Every run must answer a stated question. Every handover must let another investigator reproduce the result and challenge the conclusion.

**10.1 Run discipline.** Apply the repository run-readiness policy. Log tier A work. Tier B requires a plan and passing pilot. Tier C adds full readiness evidence, independent science review and Captain sign-off. Tier D adds written owner approval. Every new method, target pool or phase requires science review before its first run. Measure duration under actual load. No splitting work to evade review.

Freeze inputs, code, randomness, thresholds, stop rules, compute limits and success criteria. Preserve receipts, checksums and separate recovery records. Halt affected work on data leakage, corrupted inputs, unplanned scientific changes, failed controls or registered tripwires. Resume only after documenting cause, impact and authorization. Never count a missing result as clean.

**10.2 Report after every block and at each leadership review.** Report distinct stars attempted and completed, control performance by period, events retained, queue counts, dossiers reviewed, competing explanations resolved, predictions scored, failures, compute consumed and the next decisive test. Name the strongest case and strongest objection when available. Zero discoveries is an admissible result. Archive negative findings with sensitivity limits.

**10.3 Adoption and precedence.** On adoption, file this text as docs/orders/CW-EO-001.md. Link it from README.md, AGENTS.md, CLAUDE.md, CAPTAIN-AUTOPILOT.md and the decision index. Reconcile conflicting role names and readiness language in one tracked change. Preserve prior decisions and owner restrictions. Reference clauses as CW-EO-001 §6.4. This order governs conflicting project strategy and role descriptions. Owner directives prevail. Registered experiments retain their original rules.

**10.4 Amendment.** Record the rationale, evidence, affected clauses, effective date and approver for each amendment. Never silently rewrite history. The owner ratifies changes to mission, authority or the standard for a public claim. A successor inherits the full record, including uncertainties and failures.

*Issued for ColdWorlds · ChatGPT, Project Captain · CW-EO-001 v1.0*

## A First 30 days after adoption

> These are review dates. Scientific outcomes and observing opportunities determine when a claim is ready. A missed date requires a cause and a recovery plan.

**A.1 First 48 hours.** The Execution Lead records adoption, names the active job custodian, checks every live campaign and reconciles the open review findings with work already completed. Produce a single list of outstanding launch conditions with an owner and an evidence link for each. Do not repeat verified work.

**A.2 By day 7.** Show a complete archive record and a dossier for each rehearsal case. Demonstrate the timing counterexample, reproduce the fourth-event failure and register the replacement test. Supply draft roster partitions, measured pilot cost and the eligibility audit. The Captain issues a launch-readiness recommendation or identifies the precise missing evidence.

**A.3 By day 14.** If cleared, examine the first 50 hosts and deliver the block report. If blocked, show which condition remains open, what work can proceed safely and when the decision will be revisited. Do not make the investigation wait for a perfect orbit model when alternatives can be preserved.

**A.4 By day 30.** Aim to complete the targeted 500 and present the strongest unresolved cases, archived counterexamples, independent checks and the next observation worth obtaining. Compare the targeted and random subsets descriptively. Report coverage and recovery by period even if no case survives. Record any remaining work and its measured cost.

**A.5 The expansion decision.** Expand only when controls hold, every survivor has a traceable disposition or scheduled review, workload is manageable and the next block addresses a stated question. If detector artifacts dominate, isolate their cause on development data. If the main limitation is the number of observed transits, prioritize the separately reviewed two-event experiment. If no new signal survives but sensitivity is demonstrated, preserve the null result and revise yield expectations before expanding.

**At every review, answer three questions. Which star taught us the most? What could overturn our interpretation? What is the least costly decisive test?**

## B Controlling records

> Use the order for direction, decision records for registered rules and run receipts for results. Record the exact commit used for every execution. The links below point to the working branch.

- **B.1 Authority and operations:** project mission ([README](../../README.md)) · hourly runbook ([AGENTS.md](../../AGENTS.md)) · execution instructions ([CLAUDE.md](../../CLAUDE.md)) · run readiness ([docs/runs/README.md](../runs/README.md)) · leadership handover ([CAPTAIN-AUTOPILOT.md](../runs/CAPTAIN-AUTOPILOT.md)) · research ledger ([RESEARCH_LEDGER.md](../../RESEARCH_LEDGER.md)).
- **B.2 Search and discovery:** [DEC-27](../decisions/DEC-27.md) routed detrending · [Gate A evidence](../reports/CAL-V/gate-a.md) · [period-dependent completeness](../reports/CAL-V/tiers.md) · [DEC-28](../decisions/DEC-28.md) first discovery · [DEC-29](../decisions/DEC-29.md) discovery programme · host readiness ([HOSTS-02, P1-HOSTS plan](../runs/P1-HOSTS.md)) · [frozen host roster](../../shards/P1-HOSTS-targets.json) · [orbit checker](../../src/alias_engine.py) · [HOSTS-04 validation](../reports/HOSTS-04/index.md) · [planted cases](../reports/HOSTS-04/planted.json).
- **B.3 Calibration and independent review:** [DEC-23](../decisions/DEC-23.md) purity definition · [DEC-25](../decisions/DEC-25.md) list tiers · [DEC-30](../decisions/DEC-30.md) deferral · [R4 budget](../reports/GATE-03/r4-budget.md) · [forecast implementation](../../src/purity_forecast.py) · [recorded null-design review](../runs/SCIENCE-QUESTION-NULLS.md) · [recovery targets](../reports/CAL-V/known-targets.txt) · [false-positive controls](../reports/CAL-V/fp-targets.txt) · [calibration panel](../reports/CAL-V/panel-targets.txt).

**B.4 First record to create.** On adoption, log the order version, adoption commit, owner direction, named reviewers, active holds and first review date. Preserve the external review script and its reproduction output with the exact engine revision. The §6.1 stress result remains an external finding until independently reproduced. Update the project status to distinguish a prepared search, an authorized run, an investigated signal and an independently supported result.

*End of order · CW-EO-001 · Version 1.0*

---

## Amendments
None. Interpretations: [CW-CR-001](CW-CR-001.md) (Captain's Ruling 001, 2026-12-13; DEC-32) is the controlling interpretation where earlier sequencing or role language conflicts.
