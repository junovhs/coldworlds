# HOSTS-05: alias-engine evaluation, development check (2026-12-13)

Protocol: [HOSTS-05-PREREG.md](../../orders/HOSTS-05-PREREG.md). Code: [`src/alias_eval.py`](../../../src/alias_eval.py),
baseline [`src/alias_engine_v1.py`](../../../src/alias_engine_v1.py). Data: [dev.json](dev.json), from
`PYTHONPATH=. .ishoo/venv-pipe01/bin/python -m src.alias_eval dev docs/reports/HOSTS-05/dev.json --n 300 --workers 12`
(44 s wall). **Development split only; the evaluation split is unopened.**

Near-threshold synthetic systems (per-event SNR 3-5, periods 200-730 d, red noise, monthly gaps and lost modules,
timing variation up to 0.1 d, events search-selected at SNR >= 3, missed and withheld transits left in the flux):

| 251 evaluable of 300 | v1 (withdrawn) | v2 (current) |
|---|---|---|
| True period lost | 59 (23.5%, 95% 18.4-29.2%) | **8 (3.2%, 95% 1.4-6.2%)** |
| ...at enumeration / on evidence | 1 / 58 | 0 / 8 |
| Wrong aliases with data disfavoured | 3,283 / 3,371 (97%) | 2,881 / 3,382 (85%) |
| Single correct period | 132 | 122 |
| Single wrong period | 12 | 1 |
| Several periods left | 64 | 124 |

The gate allows at most 1 loss in 500. **v2 fails it on development data by a wide margin and will not be taken to
the evaluation look.** Its losses do not cluster by SNR, red noise, timing variation or event count (by-bin tables in
`dev.json`). Two causes, from the 8 cases:

1. **Gap edges (5 of 8).** The true transit sits in a data gap (≤ 10% of its in-transit points exist). v2 slides the
   box across the timing window and judges the offsets that reach 50% coverage; those boxes sit on flat data next to
   the gap and read as "no transit where one was due" (down to ln B -21 on dev system 0).
2. **Depth prior biased deep (3 of 8).** Selection at SNR >= 3 plus best-of-window timing make the measured depth
   deeper than the truth, so a real predicted transit of ordinary depth reads as too shallow (expected SNR 6-8, true
   about 4).

Next (HOSTS-23): fix both in a new engine version on the dev split only (count an epoch only when the whole timing
window has coverage, or weight offsets by coverage; correct or widen the depth prior for selection), re-run this
check, then freeze it by hash for the look. v1's 23.5% confirms the review's finding at real-ish conditions.

Limits: synthetic noise only so far (the real-noise stratum is still to be built); box-shaped engine against
trapezoid transits; no false (non-planet) events among the inputs.
