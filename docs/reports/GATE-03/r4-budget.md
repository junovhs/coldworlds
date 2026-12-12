# GATE-19: R4 noise budget for the 3,521-host search (DEC-23 in full, DEC-29 2.1)

Code: `src/purity_forecast.py` (`surviving_yield`, `noise_budget`, `budget_verdicts`; tests reproduce Claude Science's table). Numbers: [r4-budget.json](r4-budget.json).

**Definition.** Main-list purity Y / (Y + A + N·U) ≥ 1/3 ⇔ **U ≤ (2Y − A) / N**, N = 3,521, where Y = new detectable planets × search completeness × vetting keep fraction × main-list share, A = expected astrophysical false positives surviving the full chain, U = the one-sided 95% upper limit on the per-host noise rate. The old 1.0e-3 bar assumed A = 0 and main-list share 1.

**Inputs** (planning grade, stated before any sealed result):
- New detectable planets in the hosts: **2 (low) to 4 (high)** (P1-HOSTS planning, r4-forecast.md). DEC-23 judges R4 on the low value.
- Search completeness at MES ≥ 10: **0.9** (R2 lower bounds ≥ 83% per bin, CAL-14).
- Vetting keep fraction: **0.95** (Science's earlier factor), sensitivity at 0.90 (DEC-23's ~10% total loss budget).
- Main-list share: **0.9** (VET-22: 0.2–0.4 of 2–4 planets go to the low list), sensitivity at 0.5 (long-period-heavy yield).
- A: **unmeasured.** The held-out false-positive survival is measured once at VET-06's held-out look (114 detected FP KOIs from CAL-FP). Shown at 0, 0.5 and 1.0.
- Eligible independent hosts: at most **3,275** (3,521 minus the 246 R1 development hosts; GATE-20 will lower it further).

**Result** (zero-survivor, host-unit design; C1 budget ≤ 0, C2 hosts needed > eligible, C3 U below the all-host bound 8.50e-4):

| Yield | Main share | Keep | Y | A | U | Hosts needed at 0 | C2 | C3 |
|---|---|---|---|---|---|---|---|---|
| low (2) | 0.9 | 0.95 | 1.54 | 0 | 8.74e-4 | 3,426 | **fail** | ok |
| low (2) | 0.9 | 0.95 | 1.54 | 0.5 | 7.32e-4 | 4,091 | **fail** | **fail** |
| low (2) | 0.9 | 0.95 | 1.54 | 1.0 | 5.90e-4 | 5,075 | **fail** | **fail** |
| low (2) | 0.9 | 0.90 | 1.46 | 0 | 8.28e-4 | 3,616 | **fail** | **fail** |
| low (2) | 0.5 | 0.95 | 0.86 | 0 | 4.86e-4 | 6,167 | **fail** | **fail** |
| high (4) | 0.9 | 0.95 | 3.08 | 0.5 | 1.61e-3 | 1,864 | ok | ok |
| high (4) | 0.9 | 0.95 | 3.08 | 1.0 | 1.46e-3 | 2,045 | ok | ok |
| high (4) | 0.5 | 0.95 | 1.71 | 0.5 | 8.29e-4 | 3,611 | **fail** | **fail** |

(All 24 combinations are in the JSON. C1 holds nowhere: the budget is positive in every case.)

**Verdict (frozen, DEC-30): at the low planning yield on which DEC-23 judges R4, a host-unit zero-survivor test cannot demonstrate R4 in the 3,521-host scope.** Even with no astrophysical contamination it needs 3,426 clean, eligible, independent hosts, and at most 3,275 exist. With any contamination it can't pass even on all 3,521. Under DEC-29 this blocks the **catalogue** purity claim, not discovery: the host search proceeds in the "discovery search" release state with R4 disclosed as not demonstrable, and CAL-16 is deferred. At the high yield the test would be feasible (about 1,900–2,000 hosts), which is why the yield estimate matters.

**The one allowed re-derivation:** before any production outcome is seen, replace the planning yield with an independent estimate (occurrence × transit probability × measured R2 completeness × not-yet-catalogued fraction for the host population, r4-forecast.md line 23) and A with VET-06's measured held-out false-positive survival. If that gives C1–C3 all clear, CAL-16 may be reconsidered. The yield is never estimated from the host search's own discoveries for this purpose.
