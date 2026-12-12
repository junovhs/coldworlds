# VET-19: light-curve noise checks on rule-1 survivors (tune half of sealed CAL-V)

**Result: no check passes Science's adoption rule (DEC-23).** With each threshold fixed at 1% loss of recovered planted planets (1 of 188 tune-half injections that survive rule 1), the best single check removes 1 of the 4 surviving tune-half null stars at 30–300 d; the bar is 2 of 4. None is adopted into VET-06.

- Code: `src/vetting_noise.py` (tests `tests/test_vetting_noise.py`). Measurements: [`vet19-noise.json`](vet19-noise.json) (206 peaks, 0 errors). Adoption: [`vet19-adopt.json`](vet19-adopt.json), from `python -m src.vetting_noise adopt`.
- Inputs: sealed CAL-V (`run/DONE` sha256 `611fbc95…a9d2`, 3,766/3,766 valid), frozen rule 1 (`vetting-v1-rule-1.json`, DEC-20), tune half only. Null curves rebuilt exactly as searched (`src.null_w1.transformed_curve`); injections rebuilt with the planted signal (`src.calv_mes.searched_curve`).
- Per-event depth errors are red-noise aware: robust scatter of same-width box means across the star's own out-of-transit data.

## Survivors being targeted
13 tune-half null stars keep a main- or low-list peak after rule 1, out of 1,060 tune-half null curves (1.2%; 8 stars on the main list, 0.75%). Only 4 of the 13 sit at 30–300 d; 9 sit at 300–820 d with 3–5 events.

## Per check (threshold set on planted planets only)

| check | flags when | threshold | planted lost | 30–300 d null stars removed | all null stars removed | kept |
|---|---|---|---|---|---|---|
| single-event share | ≥ | 0.752 | 1/188 | 1/4 | 4/13 | no |
| SNR left after dropping the strongest event (fraction) | ≤ | 0.718 | 1/188 | 1/4 | 2/13 | no |
| single-event share × √N | ≥ | 2.664 | 1/188 | 0/4 | 0/13 | no |
| drop fraction normalised to N equal events | ≤ | 0.833 | 1/188 | 1/4 | 2/13 | no |
| reduced χ² of event depths | ≥ | 6.99 | 1/188 | 1/4 | 1/13 | no |
| period recurs within 1% on another pass | = 1 | 1 | 1/188 | 1/4 | 1/13 | no |

Exploratory only (not a pre-registered check, not adopted): the union of every check removes 5/13 stars and 2/4 in band.

Two items from the issue are not separate checks here. Spacecraft-event timing is already rule 1's `edge` metric plus the Kepler-year arc. Rotation aliases need the unflattened curve, which the null rebuild does not keep; deferred.

## What the survivors are
- **KIC 10229903 (reflected, 30.1 d):** returns on all six passes with about 38 consistent events. Recurrence flags it, but one recovered injection also recurs, so at 1/188 recurrence uses up the whole loss budget alone.
- **KIC 5265212 (reflected, 43.1 d, 33 events, χ² 0.94):** a strictly periodic, consistent signal in the reflected curve, i.e. a real periodic **brightening** on the star turned into dips by the reflection. No light-curve transit check can separate it from a planet. This is an artefact of how the reflected null is built, and it bears on CAL-16 (host-derived nulls should not count reflected astrophysical brightenings as transit false alarms without a shape test against pulses).
- **9 stars at 300–820 d with 3–5 events:** single-event share 0.6–0.9. For N = 3 a perfectly consistent signal already has share 0.58, so these overlap the planted 3-transit planets, which is why share × √N removes nothing at fixed loss.

## Consequence
Light-curve-only vetting v1 (rule 1 plus the eclipsing-binary stages plus these checks) cannot reach the planet-host noise bar (UL95 about 1e-3 per star) on this evidence: 13/1,060 survive rule 1 and the checks remove at most 5 of them at about 1–2% planted loss. Per CAPTAIN-AUTOPILOT "If the evidence says no", the next steps are (a) Science's band rule for 300–700 d (a low-reliability list), (b) the null-construction question for reflected brightenings (above), and (c) VET-20's pixel-level nulls, since the pixel stages (difference-image offset, centroid) cannot act on transformed light curves at all. Filed as VET-21.
