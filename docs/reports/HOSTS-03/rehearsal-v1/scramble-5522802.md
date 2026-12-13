# Dossier: KIC 5522802, 348.8-day signal (search pass 1)

*dossier v1 (HOSTS-03, 2026-12-13). Development case. Source receipt `/home/juno/coldworlds/docs/reports/CAL-V/run/scramble/5522802.json` (sha256 `43490f2504f1…`).*

## Disposition: **investigated signal** · not a planet: noise or a single excursion, not a repeating signal

- Not a planet candidate: a planet candidate needs a blind second review, a checkable prediction and the owner's approval (CW-EO-001 §7.1).
- Strongest alternative: **Noise or a single excursion, not a repeating signal**.
- Decisive next test: measure the predicted windows at the surviving periods in an independent extraction; a real signal repeats there.
- Missing evidence: pixel localization (unmeasurable or not run): source attribution unresolved; blind second review (owner-designated reviewer, CW-CR-001 Q5); checkable timestamped prediction approved for release; TESS coverage of each surviving period (HOSTS-05).

## The events

Search: SDE 12.3, queue B, N_good 3, duration 41.9 h. Windows: 5 predicted, 2 with a measured dip, 1 weak, 1 gaps, 1 brightenings.

| Window | Predicted (BKJD) | State | Measured mid | ± | Depth (ppm) | SNR | Quarter | Channel |
|---|---|---|---|---|---|---|---|---|
| w0 | 280.32 | gap | n/a | n/a | n/a | n/a | 3 | 57 |
| w1 | 629.07 | measured event (dip) | 628.74 | 0.05 | 333 | 7.9 | 11 | 57 |
| w2 | 977.82 | weak measurement | n/a | n/a | 51 | 1.6 | 14 | 17 |
| w3 | 1326.58 | measured event (dip) | 1326.58 | 0.60 | 204 | 4.1 | 6 | 17 |
| w4 | 1675.33 | measured event (brightening) | 1673.91 | 0.05 | -145 | -4.1 | 2 | 17 |

## Competing explanations

| Explanation | Status | Evidence |
|---|---|---|
| Noise or a single excursion, not a repeating signal | favoured | 2 windows hold an individually measured dip; single-event share 0.76, SNR left after dropping the strongest event 0.74 of the total |
| Eclipsing binary on the target | flagged (uncalibrated check) | secondary/primary depth 0.33 (secondary SNR 3.38), V-vs-flat shape preference -25.55, odd/even mismatch 7.31 sigma, implied companion radius lower bound 0.11 R_J |
| Light from another star (background or neighbour blend) | unresolved | pixel stage not run for this dossier |
| Instrumental systematic shared across the detector (e.g. rolling band, Kepler-year) | unresolved | detector-coincidence test (VET-27) not yet built; detector and season per event are recorded |
| Already-known object (KOI, TCE or eclipsing binary) | disfavoured | catalogue match: new |

## Possible orbits (diagnostic only)

diagnostic only (HOSTS-05 gate not passed); no period is removed.

| Period (d) | ln B vs no transits | Diagnostic status | Next transits after 2027-01-01 (BKJD ± 1σ) |
|---|---|---|---|
| 697.83 | 0.0 | surviving | 6909.25 ± 3.23, 7607.08 ± 3.61 |
| 348.92 | -7.3 | disfavoured | 6909.25 ± 3.23, 7258.17 ± 3.42 |
| 232.61 | -19.2 | disfavoured | 6676.64 ± 3.10, 6909.25 ± 3.23 |
| 174.46 | -26.3 | disfavoured | 6734.79 ± 3.13, 6909.25 ± 3.23 |
| 139.57 | -27.6 | disfavoured | 6630.12 ± 3.08, 6769.68 ± 3.15 |
| 116.31 | -10.5 | disfavoured | 6676.64 ± 3.10, 6792.94 ± 3.17 |
| 99.69 | -31.7 | disfavoured | 6610.18 ± 3.07, 6709.87 ± 3.12 |
| 87.23 | -31.7 | disfavoured | 6647.56 ± 3.09, 6734.79 ± 3.13 |
| … 15 more | | | |

## Answer key (development only; not used above)

Kind `scramble`; null transform `season_preserving_year_block_derangement`.
