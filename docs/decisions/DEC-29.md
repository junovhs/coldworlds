+++
area = "pipeline"
becomes = "history"
date = "2026-12-12"
evidence = ["GATE-18", "base:79da5d2f1f6ed8ff71fee447e5f08e56b7ec3cfd", "docs/decisions/DEC-23.md", "docs/decisions/DEC-28.md", "docs/runs/SCIENCE-QUESTION-NULLS.md"]
id = "DEC-29"
revised_at = "2026-12-12T23:49:03.775565007Z"
scope = ["CAL-16", "CAL-28", "HOSTS-03", "VET-27", "src/purity_forecast.py", "docs/runs/CAPTAIN-AUTOPILOT.md", "AGENTS.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Host discovery programme runs under an individual evidence protocol; R4 stays for catalogue claims; sealed null test redesigned (host unit, zero-survivor endpoint); pilot moves to matched non-hosts; long-period track approved"

[author]
agent = "agent-2125156"
person = "junovhs"
+++

# DEC-29: Host discovery programme runs under an individual evidence protocol; R4 stays for catalogue claims; sealed null test redesigned (host unit, zero-survivor endpoint); pilot moves to matched non-hosts; long-period track approved

## Context

DEC-28 voided CAL-16's two-chance rule and held host-consuming null runs. Claude Science answered the redesign question on 2026-12-12 (docs/runs/SCIENCE-QUESTION-NULLS.md); the captain recomputed every figure.

## Decision

(1) R4 stays a population-level requirement at its existing 95% standard. Individual discovery work may proceed under a frozen, reproducible search and the individual evidence protocol below, disclosing that catalogue-level purity is not certified. Two release states: discovery search (frozen config, receipts, injection recovery, individual investigation, independent substantiation; no occurrence rates) and catalogue release (R4 required). R4 is never restated as a point estimate after the fact. (2) CAL-28 moves to 1,000 matched non-host stars (magnitude, multi-duration CDPP, red noise, quarters, duty cycle, detector-output history, crowding, stellar radius and log g) with a real host's known-planet mask schedule transferred, one balanced primary null each; 0 survivors: next readiness review; 1: diagnose; >= 2: no confirmatory calibration. No further host stars are consumed in exploratory null tuning. (3) Before CAL-16: freeze the eligible independent host count (exposure manifest per KIC) and the instrumental-noise budget U <= (2Y - A)/3521 from surviving main-list yield Y and astrophysical contamination A (DEC-23's full definition, which src/purity_forecast.py must implement). Preferred design if the budget permits: 3,000 distinct hosts x both null families, unit = host, endpoint = either version gives a main-list noise survivor, pass only at 0 surviving hosts at the end, fail at the first; first family on every host before the second. Pre-registered alternative: every eligible host, one family drawn per host (p = 0.5, committed seed), 0 survivors, both family results reported. No repeated version counts as another host. Missing searches are incomplete, never clean. (4) Long-period track approved: queue A (>= 4 good transits, main list) and queue B (3 good transits, individual investigation) start together; queue C (two isolated events) is a later, separately calibrated initiative. Every promoted signal gets a reproducible dossier, quantitative alias analysis (injection-measured recovery probability for each predicted-but-absent event; alias strongly disfavoured below 1% joint), source investigation, blind second review and a timestamped prediction. Public classes: search signal, investigated signal, planet candidate (criteria A-F in the answer), independently substantiated candidate, validated/confirmed. The first milestone requires independent observational substantiation; re-detrending the same pixels does not count. (5) Detector coincidence gets one bounded development experiment (DR25 Skye statistic first, difference of differences, about 4 h compute); it is not a prerequisite for discovery and is dropped as a veto if it rejects < 5 of 9 long-period tune survivors at the permitted loss. (6) Evidence that a test's added loss is < 1% needs <= 1 loss in 500 independent evaluation injections, separate from tuning. (7) Waste rules C1-C7, M1-M5, D1-D7 as in the answer; C1-C7 block only population claims, never individual discovery work. (8) Order: finish DEC-27; reconcile purity_forecast and freeze U; exposure manifest; matched non-host pilot; dossiers and alias engine (top discovery priority); bounded detector test; freeze the discovery pipeline and run the protected host search after operational checks and the owner's go; evaluate 3- and 4-transit signals as receipts arrive; CAL-16 only if feasible and worth it; two-transit search later. If confirmatory inference is to be kept, freeze the pipeline and sealed protocol before looking at production outcomes.

## Why

The individual evidence for one object and the population purity of a list answer different questions; making the first discovery wait on a catalogue bound that the host scope may not be able to demonstrate would cost the project its best science for no gain in rigour. The paired zero-survivor host endpoint bounds both null families without any assumption about within-star dependence, which the two-chance curve-count design could not.

## Alternatives rejected

Restate R4 as a point estimate: rejected as a post-hoc route around a failed gate. Count versions as independent curves or fit a beta-binomial to two events: rejected. Matched non-host nulls alone for R4: supporting evidence only (a transport model would need its own justification). Keep the pilot on hosts: rejected, it spends the sealed population.

## Consequences

The runbook goal splits: readiness for the discovery search (owner's go still required for tier D) no longer waits on R4; R4/R3 stay for the catalogue. CAL-16 and CAL-28 are rewritten; new work: R4 budget reconciliation, host exposure manifest, alias-elimination engine and dossiers (HOSTS-03), bounded detector test (VET-27). DEC-28's hold on host-consuming runs continues as DEC-29's protection of the host population.
