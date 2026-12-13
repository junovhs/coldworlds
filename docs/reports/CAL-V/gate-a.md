# DEC-27 Gate A: routed detrending scored from existing receipts

Produced by `python -m src.routed_window` from sealed CAL-V (3.0 d), R1-W15 and R3-W15 (1.5 d) receipts. RT keeps 1.5 d peaks below 300 d and 3.0 d peaks at or above it (DEC-27, committed before this was computed). Search stage only.

| Configuration | R1 | Wilson 95% | Null jobs passing at 3.0 d that still pass | Sampled others that pass | Null rate | Ratio to v1 |
|---|---|---|---|---|---|---|
| v1 | 236/290 | 76.5-85.4% | 63/63 | 0/400 | 5.9% | 1.00 |
| W15 | 259/290 | 85.2-92.4% | 30/63 | 28/400 | 9.4% | 1.58 |
| RT | 258/290 | 84.8-92.1% | 60/63 | 3/400 | 6.4% | 1.07 |

**Gate A: RT (A1).** Bars: R1 >= 250/290 and null ratio <= 1.25.

A3 bootstrap (10,000 resamples, seed 20261212): full-sample planets at MES >= 10 by window 0.5 d 216, 0.75 d 250, 1.0 d 265, 1.5 d 266, 3.0 d 245.
- Plain rule picks: 1.0 d 3195, 1.5 d 6805
- Routed rule picks (short leg / long leg): 1.0/1.5 4898, 1.5/1.5 3751, 1.0/3.0 736, 1.5/3.0 615
- The chosen configuration is picked in 6.2% of resamples: **below 80%, so R1 is reported as selection-dependent and Gate C carries the claim.**

## Reading (captain, 2026-12-12)

- **RT is chosen by A1.** It keeps 22 of W15's 23 net R1 gains (258 vs 259 of 290; v1 236) at a null ratio of 1.07 instead of 1.58. Science's rough estimate was 258/290 and 1.1–1.2. Of the 63 null jobs passing at 3.0 d, 60 still pass under RT (their peaks are at or above 300 d, where RT uses the 3.0 d search unchanged); 3 of the 400 sampled others now pass, from 1.5 d peaks below 300 d.
- **R1's Wilson lower bound is 84.8%**, just under 85% (Science's caveat). R1 has been judged on the point estimate against 247/290, which 258 clears by 11.
- **A3: selection-dependent.** The pre-registered MES rule picks RT's legs (1.5 d below 300 d, 3.0 d above) in only 6.2% of resamples. Its long leg usually prefers 1.5 d, because MES counts planets and doesn't price false alarms; the plain rule picks 1.5 d in 68% (1.0 d otherwise). So the R1 planets alone would not have chosen RT. RT rests on the physical 300 d cut and the null cost, both fixed in DEC-27 before this was computed. As the rule says, work continues, R1 is reported as selection-dependent, and Gate C (R1 re-measured once on frozen v2, plus the held-out CAL-V look) carries the claim.
- **Next: Gate B**, which needs the CAL-V jobs searched at 1.5 d (RT reuses CAL-V's 3.0 d receipts for P >= 300 d).

- **Qualification (outside review, 2026-12-13):** the bootstrap rule maximises the number of R1 planets at MES >= 10 and ignores false alarms, so 6.2% measures how often that MES-only rule reproduces the routed pair. It is not a probability that routing is right; the routed choice also rests on the null cost.
