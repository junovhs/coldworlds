# Dossier: KIC 7175289, 622.5-day signal (search pass 1)

*dossier v1 (HOSTS-03, 2026-12-13). Development case. Source receipt `/home/juno/coldworlds/docs/reports/CAL-V/run/scramble/7175289.json` (sha256 `5ec45b9afb9c…`).*

## Disposition: **search signal** · not a planet: noise or a single excursion, not a repeating signal

- Not a planet candidate: a planet candidate needs a blind second review, a checkable prediction and the owner's approval (CW-EO-001 §7.1).
- Strongest alternative: **Noise or a single excursion, not a repeating signal**.
- Decisive next test: measure the predicted windows at the surviving periods in an independent extraction; a real signal repeats there.
- Missing evidence: pixel localization (unmeasurable or not run): source attribution unresolved; blind second review (owner-designated reviewer, CW-CR-001 Q5); checkable timestamped prediction approved for release; TESS coverage of each surviving period (HOSTS-05).

## The events

Search: SDE 12.5, queue B, N_good 3, duration 32.6 h. Windows: 3 predicted, 1 with a measured dip, 0 weak, 0 gaps, 2 brightenings.

| Window | Predicted (BKJD) | State | Measured mid | ± | Depth (ppm) | SNR | Quarter | Channel |
|---|---|---|---|---|---|---|---|---|
| w0 | 38.16 | measured event (brightening) | 36.80 | 0.01 | -2136 | -7.3 | 16 | 31 |
| w1 | 660.67 | measured event (dip) | 660.58 | 0.04 | 2229 | 11.5 | 11 | 83 |
| w2 | 1283.17 | measured event (brightening) | 1284.53 | 0.01 | -1332 | -5.8 | 5 | 3 |

## Competing explanations

| Explanation | Status | Evidence |
|---|---|---|
| Noise or a single excursion, not a repeating signal | favoured | 1 windows hold an individually measured dip; single-event share 0.89, SNR left after dropping the strongest event 0.62 of the total |
| Eclipsing binary on the target | flagged (uncalibrated check) | secondary/primary depth 0.35 (secondary SNR 4.31), V-vs-flat shape preference -31.18, odd/even mismatch 6.26 sigma, implied companion radius lower bound 0.34 R_J |
| Light from another star (background or neighbour blend) | unresolved | pixel stage not run for this dossier |
| Instrumental systematic shared across the detector (e.g. rolling band, Kepler-year) | unresolved | detector-coincidence test (VET-27) not yet built; detector and season per event are recorded |
| Already-known object (KOI, TCE or eclipsing binary) | disfavoured | catalogue match: new |

## Possible orbits (diagnostic only)

diagnostic only (HOSTS-05 gate not passed); no period is removed.


## Answer key (development only; not used above)

Kind `scramble`; null transform `season_preserving_year_block_derangement`.
