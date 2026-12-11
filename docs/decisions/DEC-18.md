+++
area = "pipeline"
becomes = "test:tests/test_calv_diag.py::test_mes_criterion_counts_only_injections_at_or_above_mes_10"
date = "2026-12-11"
evidence = ["CAL-20", "base:efa199959bdced99515b880ffa1bd8f03b54c3c3"]
id = "DEC-18"
revised_at = "2026-12-11T08:40:38.989196331Z"
scope = ["src/calv_mes.py", "src/calv_diag.py", "docs/runs/CAL-V.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "R2 completeness is measured against duration-scale SNR (MES), not the injection's white-noise target SNR"

[author]
agent = "agent-260230"
person = "junovhs"
+++

# DEC-18: R2 completeness is measured against duration-scale SNR (MES), not the injection's white-noise target SNR

## Context

CAL-V plants each injection at a target SNR computed from the star's white, per-30-minute scatter over every in-transit cadence. The staging criterion 2 (>= 70% recovered at target SNR >= 10, >= 3 transits) stood at 52/83 (63%, Wilson 52-72%) at 482 receipts. CAL-17's diagnosis (2026-12-11, 18 injections with target SNR 10-22, rebuilt light curves): the 10 lost injections have red-noise factor beta 1.4-4.2 and duration-scale SNR (MES) 1.9-12.0; the 8 recovered have beta 1.04-1.18 and MES 8.6-16.8. KIC 9165053 (38 d, target 20.6): the planted signal is in the searched curve at box SNR 17.6, a narrow TLS finds it at SNR 16.8, but red-noise peaks dominate the 30-1000 d spectrum, so pass 1 lands on 509 d at SDE 11.6 and the search stops. The pipeline is not broken; target SNR ignores red noise.

## Decision

R2's 'SNR' and its design SNR are the duration-scale SNR measured on the searched light curve (src.calv_mes): mean in-transit depth x sqrt(transits with data) / robust scatter of out-of-transit means over transit-duration bins, the Kepler MES convention. At the CAL-V pause, criterion 2 is reported both ways: as pre-registered (target SNR, expected to fail) and as criterion 2-MES (>= 70% recovered at MES >= 10 with >= 3 transits), fixed now, before MES is computed for the rest of the slice. Resume needs criterion 2-MES; a failure there is a real pipeline problem. Target SNR stays as the draw variable only.

## Why

Completeness against a noise model that ignores red noise mixes up 'the planet was too faint for this star' with 'the pipeline missed it'. MES is what every Kepler completeness study (Christiansen et al.) bins by, and it is what the grind's candidates will be compared against. 10 is the original criterion's number, set before any MES was seen except the 18 diagnostic stars, and sits above Kepler's 7.1 threshold where DR25 completeness is high.

## Alternatives rejected

Keep target SNR and declare the pipeline failed: wrong, the misses are noise-limited signals. Lower the criterion threshold in target-SNR units: hides the star-to-star noise spread. Change the search (stop rule, SDE 12) to recover more: forbidden, DEC-14 is frozen, and the measured cost belongs in R2 instead. Inject using CDPP-scaled depths: right for a future campaign, but changing CAL-V mid-run would split its receipts.

## Consequences

The pause verdict carries a disclosed deviation from the pre-registered criterion 2. MES must be computed for every injection (about 17 s per star, light curve streamed again) before the verdict. The lost KIC 1569849 at MES 12 shows the stop-at-first-sub-threshold-pass rule costs some completeness at MES >= 10; R2 reports it rather than tuning it away.
