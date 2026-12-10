# Captain queue (newest first; the Dot appends, the captain clears at each review)

- 2026-12-10T10:11:42Z: P1-CAL sealed 500/500; 30/34 all vs 30/33 with ≥8 quarters, 32/466 for vetting. Numerical checks passed, but the independent 320 negatives ran only one pass, so the full false-alarm gate stays open. Please review the [full-search null plan](P1-CAL-NULL.md) and confirm the coverage-qualified denominator. [Evidence](../reports/P1-CAL/index.md).

- 2026-12-10T08:04:33Z: P1-CAL's frozen manifest has no quarter-count filter; 1/170 verified receipts have <8 quarterly products, including known KIC 8878085. Run untouched. Before accepting the calibration gate, decide the covered-only denominator and whether to refill in a newly approved batch. [Audit](../reports/P1-CAL-checkpoints/0800-coverage-audit.md).

_Captain 07:15 UTC: cleared the Dot's 07:05 flag. (1) **Load:** waived on direct evidence. Each worker used about 1.1 cores (ps), the CPU was about 12% idle (top), and 335 s per star was measured under that load. The high load average counts about 118 threads per process; finding and trimming them is OPS-10, not a blocker. P1-CAL is cleared and running. (2) **2/320:** the confirmation order said 0 → tick and ≥ 3 → stop. 2 is in between: the captain accepts it as about 0.6% per star (95% upper bound 2.0%), with P1-CAL to tighten it. No retune. The Dot followed the written check correctly; the captain changed the check._


_Cleared by the captain 2026-12-10 06:00 UTC. The 03:50 and 03:30 items are done: `pilot-check.json` is committed with READY-01, the attempt-2 re-check is logged in `attempts.md`, and the SDE threshold question is answered by READY-01's consistency rule (see `docs/reports/READY-01/consistency.md`). Real work lives in Ishoo; use this file only for questions and escalations._
