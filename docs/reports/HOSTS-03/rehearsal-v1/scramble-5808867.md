# Dossier: KIC 5808867, 674.1-day signal (search pass 1)

*dossier v1 (HOSTS-03, 2026-12-13). Development case. Source receipt `/home/juno/coldworlds/docs/reports/CAL-V/run/scramble/5808867.json` (sha256 `0ce84159d5bc…`).*

## Disposition: **investigated signal** · unresolved; flagged by uncalibrated checks: eclipsing binary on the target

- Not a planet candidate: a planet candidate needs a blind second review, a checkable prediction and the owner's approval (CW-EO-001 §7.1).
- Strongest alternative: **Eclipsing binary on the target**.
- Decisive next test: look for the secondary eclipse and odd/even depth difference at higher precision, or radial velocities.
- Missing evidence: pixel localization (unmeasurable or not run): source attribution unresolved; blind second review (owner-designated reviewer, CW-CR-001 Q5); checkable timestamped prediction approved for release; TESS coverage of each surviving period (HOSTS-05).

## The events

Search: SDE 14.1, queue B, N_good 3, duration 15.2 h. Windows: 3 predicted, 3 with a measured dip, 0 weak, 0 gaps, 0 brightenings.

| Window | Predicted (BKJD) | State | Measured mid | ± | Depth (ppm) | SNR | Quarter | Channel |
|---|---|---|---|---|---|---|---|---|
| w0 | 256.17 | measured event (dip) | 256.17 | 0.04 | 407 | 9.8 | 11 | 13 |
| w1 | 930.27 | measured event (dip) | 930.07 | 0.12 | 341 | 8.9 | 2 | 9 |
| w2 | 1604.36 | measured event (dip) | 1604.32 | 0.08 | 224 | 4.2 | 13 | 69 |

## Competing explanations

| Explanation | Status | Evidence |
|---|---|---|
| Noise or a single excursion, not a repeating signal | open | 3 windows hold an individually measured dip; single-event share 0.75, SNR left after dropping the strongest event 0.73 of the total |
| Eclipsing binary on the target | flagged (uncalibrated check) | secondary/primary depth 0.92 (secondary SNR 8.06), V-vs-flat shape preference 0.60, odd/even mismatch 0.52 sigma, implied companion radius lower bound 0.17 R_J |
| Light from another star (background or neighbour blend) | unresolved | pixel stage not run for this dossier |
| Instrumental systematic shared across the detector (e.g. rolling band, Kepler-year) | unresolved | detector-coincidence test (VET-27) not yet built; detector and season per event are recorded |
| Already-known object (KOI, TCE or eclipsing binary) | disfavoured | catalogue match: new |

## Possible orbits (diagnostic only)

diagnostic only (HOSTS-05 gate not passed); no period is removed.

| Period (d) | ln B vs no transits | Diagnostic status | Next transits after 2027-01-01 (BKJD ± 1σ) |
|---|---|---|---|
| 674.08 | 0.0 | surviving | 6996.85 ± 0.82, 7670.93 ± 0.92 |
| 337.04 | -19.9 | disfavoured | 6659.81 ± 0.78, 6996.85 ± 0.82 |
| 224.69 | -26.7 | disfavoured | 6772.16 ± 0.79, 6996.85 ± 0.82 |
| 168.52 | -24.6 | disfavoured | 6659.81 ± 0.78, 6828.33 ± 0.80 |
| 134.82 | -32.6 | disfavoured | 6592.40 ± 0.77, 6727.22 ± 0.79 |
| 112.35 | -38.4 | disfavoured | 6659.81 ± 0.78, 6772.16 ± 0.79 |
| 96.30 | -39.1 | disfavoured | 6611.66 ± 0.77, 6707.96 ± 0.79 |
| 84.26 | -44.2 | disfavoured | 6575.55 ± 0.77, 6659.81 ± 0.78 |
| … 14 more | | | |

## Answer key (development only; not used above)

Kind `scramble`; null transform `season_preserving_year_block_derangement`.
