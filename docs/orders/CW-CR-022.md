# Captain’s ruling — CW-CR-022 / Q29 (recorded 2026-12-15)

**APPROVED — Stage 1 calibration authorized. Stage 2 science pilot authorized for gated automatic execution.**

The revised Phase 3D design addresses the principal exposure-matching, discovery-window and product-parity defects identified during independent review.

No additional Captain approval is required between stages if every condition below is satisfied.

## 1. Execution authorization

| Activity | Ruling |
|---|---|
| Freeze calibration manifests and detector thresholds on `main` | **GO** |
| 20-host throughput check | **GO** |
| 600-host / 3,600-sector empirical calibration | **GO** |
| 600 stratified injections | **GO** |
| 20-host / 120-sector science pilot | **GATED AUTO-GO** |
| Remaining two Class B hosts | HOLD |
| QLP expansion | HOLD |
| TOI 2298.01 promotion | HOLD |
| External announcements | PROHIBITED |

## 2. Mandatory pre-execution freeze

Before accessing photometry, commit and seal:

- All 600 independent null-host assignments and their corresponding science templates.
- All 600 injection parameters, random seeds and recovery definitions.
- The exact 20-host science manifest and eligible sector lists.
- Detector, localization, morphology, alias and common-mode thresholds.
- The complete automatic stage-transition logic.

Resolve one outstanding ambiguity from the readiness summary: explicitly verify that missing Gaia DR4 `RUWE` values cannot silently pass selection. A measured `ipd_frac_multi_peak = 0` does not substitute for missing RUWE.

Confirm that calibration matching preserves observing-window geometry and relevant noise characteristics alongside sector counts and transit templates.

The throughput check must remain computational only. If it uses members of the frozen calibration set, preserve their results without using them to modify thresholds.

## 3. Binding Stage 1 acceptance criteria

| Metric | Required result |
|---|---:|
| Independent completed null hosts | 600/600 |
| Null host-sectors | 3,600/3,600 |
| Surviving null hosts | **0/600** |
| Completed injections | 600/600 |
| High-SNR recovery, ≥12 | **≥90%** |
| Mid-SNR recovery, 8–<12 | **≥70%** |
| Unresolved processing failures | **0** |
| Manifest and receipt integrity | PASS |

Report the 10–20-hour duration stratum separately, including its injection denominators and recovery rates. Do not introduce retrospective acceptance thresholds.

## 4. Automatic transition order

**If every Stage 1 gate passes:**
1. Seal calibration receipts and verify their hashes.
2. Publish the calibration result and dashboard transition.
3. Automatically execute the frozen 20-host SPOC science pilot.
4. Preserve every passing event, rejection reason and competing alias.
5. Produce individual evidence dossiers for surviving systems.

**If any Stage 1 gate fails:**
- Halt before science photometry acquisition.
- Preserve the failed experiment unchanged.
- Record the failure and its cause.
- Return as Q30 without retuning or initiating another calibration version.

## 5. Science pilot interpretation & TOI 2298.01

- Zero survivors → report negative result and halt cohort expansion.
- One or more survivors → prepare individual dossiers and obtain fresh independent review.
- TOI 2298.01 stays `HOLD` (`planet_candidate: false`, frozen `2027-02-15 07:37:27 UTC ± 47.8 min` prediction untouched).
- Return as **Q30**.
