# 32 fresh stars for a second noise check

The next test rearranges years of Kepler observations to see whether the search finds planet-like patterns where none were planted. We set aside 32 previously unused stars and checked that the archive lists enough observing periods for each. This is a list of what to test, not a result from the test.

![A row per star with archived Kepler quarters in teal. All 32 have products from five Kepler year-blocks.](../../plots/p1-cal-scramble-pilot-coverage.png)

## What the archive check showed

- **2,500** records in the archived draw; **1,680** outside the union of the tuning, confirmation and completed calibration sets. The cancelled 2,500-star search was not run.
- Of the 1,680, **76** have at least one Kepler Object of Interest entry at any disposition and **17** appear in the eclipsing-binary catalogue. All 17 are already in the 76, leaving **1,604**.
- A fixed seeded order was ranked before checking S3. We inspected the first 40 listings and selected the first 32 with at least eight distinct long-cadence product quarters. One of the 40 fell below that minimum; seven qualified but fell after the quota. Products are not proof that enough clean measurements survive filtering.
- All 32 span **five year blocks**, so this pilot cannot characterize weaker scrambling on records with only two blocks. A later cohort must report the block-count distribution and avoid extrapolating this pilot to sparsely observed stars.

## Technical receipts

[Catalogues](https://exoplanetarchive.ipac.caltech.edu/docs/TAP/usingTAP.html): NASA's `cumulative` table without a disposition filter (8,214 distinct KICs), and the [Villanova third-revision Kepler Eclipsing Binary catalogue](https://keplerebs.villanova.edu/) (2,920 rows, 2,907 distinct KICs). Their responses, hashes, source cohort hashes, S3 quarter listing and ranked selections are preserved with the [metadata manifest](../../../shards/P1-CAL-scramble-pilot-metadata.json). The calibration records are excluded by membership, not by position in a list. We read no FITS and ran no search.

Offline check (from repo root): `PYTHONPATH=. pytest -q tests/test_scramble_pilot_targets.py`. The metadata manifest deliberately is not a launch manifest. The separate reflected-noise analysis remains blocked; no archive pilot, final noise rate or readiness gate is claimed.
