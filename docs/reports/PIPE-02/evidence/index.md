# Before trusting a check, make sure it tested the same dip

Two records can show the same repeating dip and still come from different searches. We checked which measurements can be traced to the exact record we're vetting. Seven matched and eight came from different search records. None proves that a dip came from a planet.

![A bar for each diagnostic type shows whether its input matches the sealed search. Four folds, one pixel difference image, and two probability experiments matched; all eight older odd/even and pixel-center diagnostics used different parent receipts.](../../../plots/pipe02-evidence-coverage.png)

## Evidence and limits

- The offline audit verified all **32 cards and 75 peaks** against the sealed calibration bundle. It requires the correct star, search pass, period, recorded epoch where present, and exact search SHA-256.
- Of **15 named diagnostic records**, four folded light curves, one descriptive difference image and two TRICERATOPS integration runs traced to the sealed peaks. The probability runs used the same known-planet fold; they aren't two independent control stars and do not establish convergence.
- Four fixed-ephemeris summaries and four pixel-moment summaries agreed in period and pass but point to a different search receipt. They remain useful context, not evidence attached to those sealed peaks. This is an audit of the listed artifacts, not a measurement of sensitivity or false alarms.
- No calibrated odd/even, secondary eclipse, transit-shape or stellar-density, pixel-localization, or probability result was produced here. The known-planet and known-false-positive catalogue checks are unchanged. **No new signal cleared Stage 3.**

[Machine-readable audit and hashes](audit.json). Replay with `PYTHONPATH=. pytest -q tests/test_vetting_evidence.py`. No new search or archive photometry was needed.
