+++
area = "pipeline"
becomes = "test:test_random_arm_is_drawn_before_and_independent_of_scores"
date = "2026-12-13"
evidence = ["HOSTS-14", "base:42ed456aa6efff202364c440f8af7f40e81df3f8", "docs/orders/CW-CR-002.md", "docs/orders/HOSTS-500-SELECTION.md", "docs/runs/SCIENCE-QUESTION-HOSTS-SELECTION.md"]
id = "DEC-33"
revised_at = "2026-12-13T07:07:02.626191783Z"
scope = ["docs/orders/HOSTS-500-SELECTION.md", "src/host_selection.py", "docs/orders/CW-CR-002.md", "docs/orders/LAUNCH-CONDITIONS.md", "HOSTS-08", "GATE-20"]
status = "accepted"
superseded_by = []
supersedes = []
title = "500-host selection method v1 (commit 42ed456) approved with frozen weights; execute once with the committed seed after metadata, L5 and GATE-20 are frozen"

[author]
agent = "agent-3018557"
person = "junovhs"
+++

# DEC-33: 500-host selection method v1 (commit 42ed456) approved with frozen weights; execute once with the committed seed after metadata, L5 and GATE-20 are frozen

## Context

CW-CR-001 Q4.5 requires commit, independent science review, versioned revision, Captain approval, one execution and a freeze. v0 went to Claude Science on 2026-12-13, which kept the 400 ranked + 100 random design but raised three material objections (Kepler coverage, TESS measure, concentration ties). v1 applied every requirement. The Captain approved v1 in Ruling CW-CR-002 (Q8).

## Decision

The selection method is HOSTS-500-SELECTION v1 as implemented at commit 42ed456 (src/host_selection.py, schema coldworlds.host-selection.v1). Its weights are frozen: Kepler three-transit window 35%, CDPP12 30%, multiplicity capped at 3 20%, conditional TESS follow-up 15%. The seed CW-HOSTS500-v0-2026-12-13 is unchanged. Before execution: complete and hash the metadata table (including TESS usable-coverage intervals and the reference-event sensitivity assumptions), complete L5 and GATE-20/L6, and freeze all eligibility and exclusion lists. Execute once. Freeze the roster, arm assignments, block order, input hashes and the full mandatory audit. Report the audit to the Captain. Concentration or missingness flags go to review, never to discretionary replacements or retrospective weight changes. Any material methodological change returns to Science before execution. L8 is met; L7 stays open until the freeze.

## Why

The independent review found the design sound and v1 resolves its material objections. Freezing the method and seed before any real execution keeps the ranked arm reproducible, and keeps the random arm independent of outcomes (CW-EO-001 §4.1-4.2).

## Alternatives rejected

Executing v0 (rejected by the review); a random 500 (rejected by the review: the objective is individual discovery); adjusting weights after seeing the audit (forbidden by the ruling).

## Consequences

HOSTS-08 proceeds to the metadata table and eligibility freeze, then one execution. Any change to src/host_selection.py's scoring before execution is a methodological change needing Science review. The production launch still needs its other launch conditions and the owner's approval.
