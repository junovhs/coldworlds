# Dossier: KIC 8547972, 370.9-day signal (search pass 1)

*dossier v0 (HOSTS-03, 2026-12-13). Development case. Source receipt `docs/reports/CAL-V/run/scramble/8547972.json` (sha256 `74231d037a97…`).*

## Disposition: **search signal** · not a planet: noise or a single excursion, not a repeating signal

- Not a planet candidate: a planet candidate needs a blind second review, a checkable prediction and the owner's approval (CW-EO-001 §7.1).
- Strongest alternative: **Noise or a single excursion, not a repeating signal**.
- Decisive next test: measure the predicted windows at the surviving periods in an independent extraction; a real signal repeats there.
- Missing evidence: blind second review (owner-designated reviewer, CW-CR-001 Q5); alternative extraction (SAP flux or a different detrending) and a joint transit fit with long-cadence integration; checkable timestamped prediction approved for release; TESS coverage of each surviving period (HOSTS-05).

## The events

Search: SDE 12.2, queue A, N_good 4, duration 8.3 h. Windows: 5 predicted, 0 with a measured dip, 4 weak, 1 gaps, 0 brightenings.

| Window | Predicted (BKJD) | State | Measured mid | ± | Depth (ppm) | SNR | Quarter | Channel |
|---|---|---|---|---|---|---|---|---|
| w0 | 228.27 | weak measurement | n/a | n/a | 326 | 2.4 | 10 | 58 |
| w1 | 599.17 | weak measurement | n/a | n/a | 285 | 2.3 | 2 | 58 |
| w2 | 970.07 | weak measurement | n/a | n/a | 290 | 2.2 | 14 | 58 |
| w3 | 1340.96 | gap | n/a | n/a | n/a | n/a | 14 | 58 |
| w4 | 1711.86 | weak measurement | n/a | n/a | 382 | 1.8 | 6 | 58 |

## Competing explanations

| Explanation | Status | Evidence |
|---|---|---|
| Noise or a single excursion, not a repeating signal | favoured | 0 windows hold an individually measured dip; single-event share 0.60, SNR left after dropping the strongest event 0.81 of the total |
| Eclipsing binary on the target | flagged (uncalibrated check) | secondary/primary depth 0.39 (secondary SNR 3.63), V-vs-flat shape preference 3.10, odd/even mismatch 0.24 sigma, implied companion radius lower bound 0.14 R_J |
| Light from another star (background or neighbour blend) | flagged (uncalibrated check) | difference-image offset 2.99 arcsec at 4.20 sigma over 4 quarters |
| Instrumental systematic shared across the detector (e.g. rolling band, Kepler-year) | unresolved | detector-coincidence test (VET-27) not yet built; detector and season per event are recorded |
| Already-known object (KOI, TCE or eclipsing binary) | disfavoured | catalogue match: new |

## Possible orbits (diagnostic only)

diagnostic only (HOSTS-05 gate not passed); no period is removed.


## Answer key (development only; not used above)

Kind `scramble`; null transform `season_preserving_year_block_derangement`.
