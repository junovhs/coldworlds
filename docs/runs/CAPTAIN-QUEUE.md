# Captain queue (newest first; the Dot appends, the captain clears at each review)

- 2026-12-10T22:01:37Z: While reviewing the CAL-03 crash, reconcile KIC 5266849: the first-pass period changed from 728.0452 to 689.3236 d at 17 segments and 64,794 cadences, crossing a reporting band. It stayed above the routing cutoff. No score released. [Offline audit](../reports/P1-CAL-reflection-readiness/index.md).

- 2026-12-10T17:57:43Z: CAL-03 is blocked. DONE was written after a worker segfault for KIC 5552002, leaving 255/256 verified receipts. Future marker fixed; please diagnose and clear a recovery before restarting or scoring. [Incident](../reports/P1-CAL-NULL-incident/index.md).

_Captain 16:00 UTC: cleared both P1-CAL items. (1) **Denominator:** the headline is stars with at least 8 quarters (30/33), both figures stay published, there is no refill, and future target lists filter to 8 quarters before freezing. (2) **Full-search null:** agreed it's needed. 256/320 flipped records reached SDE 12 on pass 1, so 2/320 is a floor. Tracked as CAL-02. A captain pilot of 32 reused records is running. The 500-record run waits for the owner's Claude Science answer; the question is in `P1-CAL-NULL.md`._

_Captain 07:15 UTC: cleared the Dot's 07:05 flag. (1) **Load:** waived on direct evidence. Each worker used about 1.1 cores (ps), the CPU was about 12% idle (top), and 335 s per star was measured under that load. The high load average counts about 118 threads per process; finding and trimming them is OPS-10, not a blocker. P1-CAL is cleared and running. (2) **2/320:** the confirmation order said 0 → tick and ≥ 3 → stop. 2 is in between: the captain accepts it as about 0.6% per star (95% upper bound 2.0%), with P1-CAL to tighten it. No retune. The Dot followed the written check correctly; the captain changed the check._


_Cleared by the captain 2026-12-10 06:00 UTC. The 03:50 and 03:30 items are done: `pilot-check.json` is committed with READY-01, the attempt-2 re-check is logged in `attempts.md`, and the SDE threshold question is answered by READY-01's consistency rule (see `docs/reports/READY-01/consistency.md`). Real work lives in Ishoo; use this file only for questions and escalations._
