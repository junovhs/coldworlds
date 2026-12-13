+++
area = "pipeline"
becomes = "test:tests/test_pipeline_freeze.py"
date = "2026-12-13"
evidence = ["OPS-42", "docs/orders/CW-CR-004.md", "docs/orders/PIPELINE-FREEZE-V1.json", "docs/reports/R6/result.json", "docs/reports/CALV-W15/gate-c-holdout.json"]
id = "DEC-36"
revised_at = "2026-12-13T18:45:00Z"
scope = ["docs/orders/CW-CR-004.md", "docs/orders/PIPELINE-FREEZE-V1.json", "src/pipeline_freeze.py", "docs/orders/LAUNCH-CONDITIONS.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "CW-CR-004 (Q10) approved: v1 (3.0 d) cleared for the first 500-host campaign (L1-L3 Path F resolved) and frozen in PIPELINE-FREEZE-V1.json (L4)"

[author]
agent = "execution-lead"
person = "junovhs"
+++

# DEC-36: CW-CR-004 (Q10) approved: v1 (3.0 d) cleared for the first 500-host campaign (L1-L3 Path F resolved) and frozen in PIPELINE-FREEZE-V1.json (L4)

## Context

After Gate C's held-out look failed Criterion 2 (DEC-35) and Path F reverted to v1 (3.0 d), the Execution Lead submitted the frozen v1 (3.0 d) configuration to the Project Captain (Q10) for the L3 Path F readiness determination required by CW-CR-001 Q2 and CW-CR-003.

## Decision

The Project Captain issued **CW-CR-004** approving v1 (3.0 d) for individual discoveries in the first 500-host campaign, resolving launch conditions **L1, L2, and L3** via Path F. The Execution Lead immediately froze the v1 (3.0 d) search path, Stage-1 vetting rule (`docs/reports/CAL-V/vetting-v1-rule-1.json`, sha256 `55b9e33b...`), `requirements-grind.lock` (`4c0ee251...`), and warm numba cache environment (`~/.cache/coldworlds/r6-venv`, 93 compiled `.nbc`/`.nbi` artifacts) in `docs/orders/PIPELINE-FREEZE-V1.json`, guarded by `src/pipeline_freeze.py` and `tests/test_pipeline_freeze.py`, closing **L4**.

## Why

v1 (3.0 d) matches RT identically in the primary `300–730 d` band (`11/190` main-list planted, `11/17` confirmed KOIs), has clean held-out main-list noise (`1/1,126 = 8.88e-4`), passed R6 reproducibility (`500/500`, `max ΔSDE = 5.23e-6`), and runs at half RT's compute cost. Freezing every file hash in `PIPELINE-FREEZE-V1.json` with a CI test guarantees the production search cannot drift from the R6- and Gate-C-verified code path.

## Alternatives rejected

Adopting RT despite Gate C FAIL (forbidden by CW-CR-003 and CW-EO-001 §9.3); launching without a machine-verified freeze manifest (would violate L4 and CW-CR-004's overturn condition).

## Consequences

- Launch conditions **L1, L2, L3, and L4** are met.
- Any modification to a frozen search-path or vetting-path file fails `tests/test_pipeline_freeze.py` until a versioned upgrade (`v2`) is explicitly approved.
- Mandatory CW-CR-004 disclosures (missed R1, held-out v1 sensitivity/noise rates, CW-EO-001 §9.1 / DEC-29 / DEC-30 restrictions) carry forward into the L16 launch record.
