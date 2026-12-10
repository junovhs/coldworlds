# Captain queue (newest first; the Dot appends, the captain clears at each review)

_Captain 07:15 UTC: cleared the Dot's 07:05 flag. (1) **Load:** waived on direct evidence. Each worker used about 1.1 cores (ps), the CPU was about 12% idle (top), and 335 s per star was measured under that load. The high load average counts about 118 threads per process; finding and trimming them is OPS-10, not a blocker. P1-CAL is cleared and running. (2) **2/320:** the confirmation order said 0 → tick and ≥ 3 → stop. 2 is in between: the captain accepts it as about 0.6% per star (95% upper bound 2.0%), with P1-CAL to tighten it. No retune. The Dot followed the written check correctly; the captain changed the check._


_Cleared by the captain 2026-12-10 06:00 UTC. The 03:50 and 03:30 items are done: `pilot-check.json` is committed with READY-01, the attempt-2 re-check is logged in `attempts.md`, and the SDE threshold question is answered by READY-01's consistency rule (see `docs/reports/READY-01/consistency.md`). Real work lives in Ishoo; use this file only for questions and escalations._
