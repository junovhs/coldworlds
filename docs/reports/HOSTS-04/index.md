# HOSTS-04 / HOSTS-06: alias-elimination engine

**Status: v2 (HOSTS-06, 2026-12-13). Exclusion scores are diagnostic only until HOSTS-05's near-threshold gate passes** (at least 500 independent near-threshold evaluation systems, at most one wrong true-period elimination, wrong-alias elimination also measured; DEC-29 and the review below). No public dossier may exclude a period on these scores alone.

Code: [`src/alias_engine.py`](../../../src/alias_engine.py) (tests `tests/test_alias_engine.py`). Data: [withheld.json](withheld.json) (`python -m src.alias_engine withheld docs/reports/HOSTS-04/withheld.json --n 1500`), [planted.json](planted.json) (`python -m src.alias_engine planted docs/reports/HOSTS-04/planted.json --n 12`).

## Why v1 was withdrawn
A second outside review (2026-12-13, [record](../../runs/REVIEW-2026-12-13.md)) showed that v1 wrongly disfavoured the **true** period in 5.1% / 8.3% / 4.6% of trials at per-event SNR 3 / 4 / 5 when a fourth real transit happened to read weak (reproduced exactly with the reviewer's script). Four causes: (1) the absence test injected a transit into the same flux it was judging, so a weak real dip was penalised; (2) the observed check searched timing while injections used the exact centre; (3) 200 draws saturated at q = 1, reporting near-zero probabilities that 200 trials can't resolve (152 of 154 wrong aliases showed exactly 0); (4) predicted epochs were multiplied as independent though they share one depth. Enumeration also rejected feasible periods (a least-squares fit tested against a max-residual rule: events at 100, 500.35 and 900 d returned nothing although P = 400 d fits within 0.175 d). And v1's validation gave the engine the answer: its events were the fitted ephemeris's own windows, so no true period ever faced a missing-transit test.

## v2
- **Enumeration:** a Chebyshev (min-max) fit per cycle assignment, kept when the largest residual is within tolerance, plus the feasible period range from two linear programs.
- **Evidence from the flux, not from injections:** at each predicted epoch, the box depth over the timing grid with red-noise-aware noise from the surrounding data (outside the searched window). The likelihood ratio for "transit of depth d" against "none" is averaged over timing, and **one depth is shared by all epochs** (prior from the observed events, exact quadrature). Weak dips count *for* a period; flat flux where a deep transit was due counts against it. Disfavoured below a Bayes factor of 1/100, which bounds the true-period elimination rate at 1% if the model is right.
- **Predictions:** next-transit windows from the least-squares epoch-period covariance (σ²(T_k) = σ²(T₀) + k²σ²(P) + 2k·cov), not a hard-coded duration.

## Results
**Withheld fourth transit** (reviewer's test: a 400 d planet, events at 100/500/900 d given, the 1,300 d transit left in the flux; white noise; 1,500 trials per row):

| Per-event SNR | v1 true period disfavoured | v2 true period disfavoured |
|---|---|---|
| 3 | 77 (5.1%) | **5 (0.33%)** |
| 4 | 125 (8.3%) | **1 (0.07%)** |
| 5 | 69 (4.6%) | **1 (0.07%)** |

**Planted planets with real Kepler noise, one covered transit withheld** (it stays in the flux; 12 recovered tune-side CAL-V injections with 3–5 transits): true period survives **12/12**, every time with positive evidence from the withheld transit (ln B 7.8–165; one planet had only two covered transits, so nothing could be withheld); a wrong alias disfavoured **12/12**; a single surviving period **6/12** (with two events left, two periods usually survive; v1's "12/12 unique" came from the leaked ephemeris).

## Limits still open (HOSTS-05)
Events here still come from the search's fitted windows; real use needs event times measured per event and search-selected (so near threshold the depth prior is biased deep). The box shape stands in for a transit fit; the noise model is Gaussian box means; the synthetic test has white noise only. HOSTS-05 must add red noise, timing variation, search-selected events, randomly withheld events and ≥ 500 near-threshold evaluation systems, and TESS coverage.

## v1 history (withdrawn)
### v1 report (superseded)

Code: [`src/alias_engine.py`](../../../src/alias_engine.py) (tests `tests/test_alias_engine.py`). Validation data: [planted.json](planted.json), from `python -m src.alias_engine planted docs/reports/CAL-V/run docs/reports/HOSTS-04/planted.json --n 12`.

**What it does.** From the times of the transit-like events the search found on a star, it enumerates every period that puts all of them at whole orbits (P = span / n, timing tolerance 0.25 × duration + 0.1 d). For each period it lists every further transit that period predicts inside Kepler's data. At each predicted time it checks whether a dip is actually there (local box SNR ≥ 3) and, if not, how likely we were to have seen one: q_j comes from 200 injections of the transit at that time, with depth, timing and duration drawn from their uncertainties and noise measured from same-width box means in the surrounding data, so red noise counts. P(no detections | period) = Π(1 − q_j). A period is "disfavoured" below 1% (DEC-29). Data gaps are uninformative (q = 0), so they never rule a period out.

**Synthetic tests (pass):** a 400 d planet keeps its true period while 200 d is ruled out by the transits it predicts but that aren't there; gaps at the predicted times keep 200 d alive; a signal too weak to show single transits can't rule out its aliases; next-transit windows widen with cycle count.

**Planted planets (12 recovered tune-side CAL-V injections with 3–5 transits with data, first 12 in sha256 order, events taken from the search's own peak windows):**

| | Result |
|---|---|
| True period among the enumerated aliases | 12/12 |
| True period survives | **12/12** |
| At least one wrong alias ruled out by missing predicted transits | **12/12** |
| A single surviving period | **12/12** |

Each wrong alias (mostly P/2 and P/3) predicts 2–5 transits at times Kepler observed, and the planted planets are strong enough per event that every one would have been seen (q ≈ 1), so they fall far below 1%. Planted periods ran from 285 to 656 d with 3–5 events.

**Limits (honest):** these are recovered planted planets, so mostly clear per-event signals. Near-threshold cases, where q_j is well below 1 and several aliases should survive, are where the engine matters most and still need a validation set (planted planets at MES 7–10, next). The box shape stands in for the joint transit fit (HOSTS-03), the q_j are treated as independent, and TESS coverage (tess-point) is not in yet. The engine judges which periods are possible, not whether the events are a planet: null survivors go through the dossier rubric (HOSTS-03), not this report.
