# HOSTS-04: alias-elimination engine, first validation (DEC-29 top discovery priority)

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
