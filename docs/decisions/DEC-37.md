+++
area = "pipeline"
becomes = "test:tests/test_host_selection_freeze.py"
date = "2026-12-13"
evidence = ["HOSTS-08", "docs/orders/CW-CR-002.md", "docs/reports/HOSTS-500/selection-inputs.json", "docs/reports/HOSTS-500/selection-frozen.json", "docs/reports/HOSTS-500/audit.md"]
id = "DEC-37"
revised_at = "2026-12-13T18:50:00Z"
scope = ["docs/reports/HOSTS-500/selection-inputs.json", "docs/reports/HOSTS-500/selection-frozen.json", "docs/reports/HOSTS-500/audit.md", "src/host_selection_inputs.py", "docs/orders/LAUNCH-CONDITIONS.md"]
status = "accepted"
superseded_by = []
supersedes = []
title = "500-host selection v1 executed once with committed seed CW-HOSTS500-v0-2026-12-13 and frozen (400 ranked + 100 random, 6 blocks); mandatory audit flags recorded for Captain review"

[author]
agent = "execution-lead"
person = "junovhs"
+++

# DEC-37: 500-host selection v1 executed once with committed seed CW-HOSTS500-v0-2026-12-13 and frozen (400 ranked + 100 random, 6 blocks); mandatory audit flags recorded for Captain review

## Context

Under CW-CR-002 (DEC-33), after completing the hashed metadata table (HOSTS-16, HOSTS-17, HOSTS-19, HOSTS-20, HOSTS-21) and freezing L5/L6 eligibility (GATE-20: 3,521 parent -> 243 excluded -> 3,278 eligible), the Execution Lead was ordered to execute `src/host_selection.py` v1 (commit `42ed456`, frozen weights 35/30/20/15, unchanged seed `CW-HOSTS500-v0-2026-12-13`) once, freeze the roster, arm assignments, block order, input hashes and complete mandatory audit, and report audit findings to the Captain without discretionary replacements or retrospective weight changes.

## Decision

The approved 500-host selection was executed once (`selection-inputs.json` sha256 `836f3b1de2a3b1a995e6bb4de8b14358d95f637253926588ba20ced07929815c`) and frozen verbatim in `docs/reports/HOSTS-500/selection-frozen.json` (400 ranked + 100 random drawn first; 6 blocks of 40+10, 4 × 80+20, 40+10; byte-identical reproduction enforced by `tests/test_host_selection_freeze.py`).

Mandatory audit findings recorded in `docs/reports/HOSTS-500/audit.md` for Captain review (zero replacements, zero weight changes):
- **Concentration:** `kepler_window3` `max = 0.8875` (`strong objection`, `seeded = 0.7425`, `expected = 0.7275`, driven by a 338-star plateau at the top of `kepler_window3`); `cdpp_long_ppm` `0.6925` (`investigate`); `tess_followup` `max = 0.715` (`investigate`, `seeded = 0.495`, 2,872-star tie at `0.0`); `multiplicity` `0.310` (`acceptable`).
- **Leave-one-out:** `kepler_window3` `0.415` (`flag: True`, just over `0.40`, expected for the 35% weight component); all other components `<= 0.225` (`False`).
- **Missingness trigger:** `tess_followup` ranked-arm missingness `5.25%` (`21/400`) vs pool `2.08%` (`66/3,178`), caused by bright stars without TIC `contratio` scoring higher on CDPP and receiving neutral 0.5 vs faint stars' verified 0.0. Principal components (`multiplicity`, `cdpp_long_ppm`, `kepler_window3`) have `0.00%` missingness.

## Why

CW-CR-002 forbids discretionary replacements or retrospective weight changes after execution. Freezing the exact canonical output and surfacing every audit flag transparently in the launch-readiness bundle preserves full pre-outcome integrity.

## Alternatives rejected

Adjusting weights or replacing stars after seeing the audit flags — explicitly forbidden by CW-CR-002 and CW-EO-001 §4.2.

## Consequences

Launch condition L7 is frozen with byte-identical CI verification; the audit flags are included in the final launch-readiness review package for Captain L18 sign-off.
