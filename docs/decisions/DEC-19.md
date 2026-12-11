+++
area = "pipeline"
becomes = "test:tests/test_vetting_neighbours.py::test_window_p_is_calibrated_on_red_noise_where_window_z_is_not"
date = "2026-12-11"
evidence = ["CAL-17", "base:b952cd7c85d4ba9744be84b87ed37dd31716de73", "docs/reports/CAL-V/pause-verdict.json", "docs/reports/CAL-V/rejudge-amendment2.json", "docs/runs/CAL-V.md"]
id = "DEC-19"
revised_at = "2026-12-11T12:42:43.389919359Z"
scope = ["docs/runs/CAL-V.md", "src/calv_pause.py", "src/vetting_neighbours.py", "src/vetting_tune.py"]
status = "accepted"
superseded_by = []
supersedes = []
title = "CAL-V stays paused until a tuned vetting combination passes criterion 3 on held-out stars"

[author]
agent = "agent-524493"
person = "junovhs"
+++

# DEC-19: CAL-V stays paused until a tuned vetting combination passes criterion 3 on held-out stars

## Context

At the pre-registered 940-receipt pause (2026-12-11), criteria 1 and 2-MES passed (0 failures, 15.7 h remaining; 84/93 = 90% at MES >= 10). Criterion 3 failed: edge proximity flagged 79% of null false alarms and 75% of injections; same-channel 64% vs 68%. Outside 300-700 d the checks failed too, so Science's band rule alone does not fix it. The same-channel z was white-noise; a red-noise-calibrated version (pre-registered Amendment 2, VET-12) flagged 40% vs 17%: a real but partial discriminator.

## Decision

The remaining 75% of CAL-V does not resume yet. Vetting v1 is tuned as a combination of checks (calibrated same-channel, per-event edge context, detrending robustness where cheap) on the slice's tune side only, at most 5 thresholds, frozen in a numbered DEC, then judged once on the held-out side (VET-13). CAL-V resumes only if the frozen rule kills >= 50% of held-out null false alarms and <= 10% of held-out recovered injections. Otherwise apply the band rule and write the narrower plan. The criteria are never loosened after a look.

## Why

The pause exists to stop 16 h of compute on a question the slice already answered. Search-stage null false alarms are 6.5% per star in 300-700 d and 2.0% outside: far above the 3e-3 ceiling, so vetting decides whether the grind is worth anything. The slice holds enough nulls (53 peaks) and injections (100) to tune and test vetting now, cheaply.

## Alternatives rejected

Resume CAL-V anyway (rejected: violates the pre-registered stop; its R3/R5 numbers are only meaningful with working vetting). Apply the band rule now and grind outside 300-700 d (rejected: the checks also fail there, 2% per star search-stage). Lower criterion 3's bar after seeing 40%/17% (rejected: post-hoc). Keep the white-noise same-channel z (rejected: flags 68% of planets).

## Consequences

CAL-V receipts stay frozen at 940; R1, R2, R3, R5, R7 wait. R2 needs more injections anyway (CAL-22). If vetting passes held-out, CAL-V resumes as a tier C run under captain sign-off.
