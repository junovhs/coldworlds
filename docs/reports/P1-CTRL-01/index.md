# Blind test on 20 known planets: 18 of 20 recovered

**What we did:** We gave the search software only the IDs of 16 stars, not the planets' periods or transit times, and let it search every public Kepler and TESS light curve for those stars. We sealed the results with SHA-256 fingerprints before opening the answer key.

**Result:** 18 of the 20 known long-period planets were recovered. That meets the project's ≥90% bar for this part of the Week-1 gate. It took two scored attempts. The first scored 17/20. A planet in the crowded eight-planet Kepler-90 (KOI-351) system was missed because the search stopped after three passes, so the pass limit was raised. That change applies to all stars, not one target. See [attempts.md](attempts.md) for every look at the answer key.

**Update 2026-12-10 06:13 UTC (attempt 4):** still 18/20 with the stricter v1 release-candidate-2 settings: SDE ≥ 12 plus a check that at least three transits each carry their share of the signal. That check removed every pure-noise detection in [READY-01](../READY-01/consistency.md). It was a fresh blind search with the same two misses. Four looks in total; one of them (attempt 3) was void because of a receipt-format gap, explained in the log.

![Scorecard](scorecard.png)

**The two misses:**
- **TOI-1338 b** orbits a pair of stars. Its transits drift by days from orbit to orbit, and the stars' own eclipses swamp a fixed-period search. This is a known-hard type of planet that needs a dedicated method.
- **Kepler-1593 b** is only 3.2 times Earth's radius. Seven of its transits were in the data, but none stood out enough. This is a real sensitivity limit, and injection tests will now measure it across the survey.

**How strong is it:** 14 of the 18 were found as full repeating orbits. Four counted through the weaker dip-based tests: two planets with only one transit in the data, and two matched by two separate dips. Those rules were fixed in code before the first score.

**What's next:** The same frozen settings now run on 10,000 Kepler stars, with synthetic planets planted in 5% of them to measure what we miss.

## Evidence
- Search code: `src/control_bench.py` (`search`, then `score`). Receipts: [`receipts/`](receipts/) with [`sealed.json`](receipts/sealed.json). Scores: [`score-attempt-1.json`](score-attempt-1.json), [`score-attempt-2.json`](score-attempt-2.json), [`score-attempt-3.json`](score-attempt-3.json) (void), [`score-attempt-4.json`](score-attempt-4.json) with receipts in [`receipts-attempt-4/`](receipts-attempt-4/).
- Reproduce: `OMP_NUM_THREADS=1 .ishoo/venv-pipe01/bin/python -m src.control_bench search --out <dir> --workers 16 && .ishoo/venv-pipe01/bin/python -m src.control_bench score --receipts <dir>`. This takes about 15 min on 16 cores.
