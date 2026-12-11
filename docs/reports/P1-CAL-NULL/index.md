# How often does the search find a planet in pure noise? (reflected null, full search)

We flipped the light curves of 320 ordinary Kepler stars upside down, so any real dip becomes a bump. Then we ran the complete planet search on them, every pass included. Anything it reports is a false alarm by construction.

**Result: 25 of the 320 stars (7.8%) produced at least one signal that passes our periodic rule** (95% exact interval 5.1–11.3%). **Every one of them has a period between 308 and 572 days.** None appeared below 300 days (0/320; the 95% upper bound is 1.2% per star).

Most of these look-alikes surface on later passes, after the strongest feature has been masked: 2 stars pass on pass 1, and the other 23 only on passes 2 to 6. That is why the first-pass check in READY-01 saw only 2/320.

About half of them (14 of 26 passing peaks) have a period within 10% of Kepler's 372.5-day orbit around the Sun. Kepler rolled every quarter, so each star returned to the same detector chip once a year; slow instrumental drifts that repeat on that cycle can line up into a convincing "orbit". The rest spread over 400–570 days with three or four transits.

This is a **search-stage** rate, before vetting. Under DEC-15 the gate is the number that survives vetting, which still has to be measured. In practice: a planet-search over 3,500 stars would raise roughly 180–400 false alarms at 300–700 days that vetting must remove, and close to none at shorter periods.

The [independent replay and chart](independent/index.md) reproduced every reported peak and count.

## Passing peaks

| KIC | pass | period (d) | SDE | transits with data | per-transit SNR |
|---|---|---|---|---|---|
| 3354647 | 5 | 337.23 | 12.3 | 3 | 6.8, 0.0, 4.7, 6.1 |
| 4945026 | 2 | 308.64 | 13.5 | 5 | 6.4, 9.8, 5.4, 2.4, 13.6 |
| 5552002 | 2 | 361.70 | 16.6 | 4 | 8.0, 12.6, 4.9, 0.5 |
| 5900235 | 6 | 359.66 | 12.5 | 4 | 6.9, 8.9, 3.2, 1.7 |
| 6266369 | 4 | 350.48 | 12.4 | 4 | 3.4, 5.9, 1.4, 2.7 |
| 7373610 | 3 | 384.22 | 15.0 | 4 | 10.1, −1.1, 8.0, 10.9 |
| 7635313 | 1 | 493.23 | 15.6 | 3 | 10.5, 6.4, 5.7 |
| 7910649 | 2 | 458.25 | 14.3 | 4 | 7.3, 3.5, 6.9, 1.4 |
| 8112431 | 5 | 413.99 | 15.8 | 3 | 8.5, 4.7, 6.0 |
| 8164300 | 5 | 416.09 | 12.1 | 3 | 10.4, 3.5, 4.8 |
| 8289558 | 4 | 405.27 | 13.8 | 4 | 0.4, 3.8, 5.3, 10.4 |
| 8504478 | 2 | 362.82 | 16.9 | 3 | 14.4, 17.4, 0.0, 23.6 |
| 8645784 | 5 | 463.79 | 12.7 | 3 | 7.2, 3.0, 3.8 |
| 8811646 | 5 | 566.28 | 18.1 | 3 | 5.7, 10.9, 4.8 |
| 8811646 | 6 | 529.67 | 14.4 | 3 | 6.6, 7.0, 4.8 |
| 9222884 | 4 | 571.74 | 14.2 | 3 | 4.4, 3.3, 9.4 |
| 9446903 | 3 | 372.23 | 12.0 | 4 | 0.3, 6.3, 7.8, 10.5 |
| 9656826 | 2 | 344.27 | 27.5 | 4 | 11.2, 11.5, 8.6, −0.9 |
| 10262647 | 4 | 349.86 | 14.1 | 4 | 5.9, 0.1, 5.5, 7.4 |
| 10293870 | 5 | 356.24 | 15.8 | 4 | 7.6, 10.1, 0.8, 5.1 |
| 10317904 | 4 | 404.39 | 14.1 | 4 | 8.7, 0.5, 6.5, 5.5 |
| 10483784 | 6 | 539.94 | 14.7 | 3 | 5.3, 3.4, 4.0 |
| 10584175 | 5 | 385.19 | 12.0 | 3 | 5.8, 4.6, 6.3 |
| 10844478 | 1 | 527.24 | 17.3 | 3 | 29.7, 21.3, 27.0 |
| 10922636 | 3 | 370.52 | 13.1 | 4 | 0.7, 6.7, 8.1, 3.9 |
| 11086189 | 5 | 446.26 | 13.7 | 4 | 1.3, 7.4, 10.5, 6.3 |

By band and transit count (stars): 300–700 d with 3 transits: 11; with 4: 13; with 5: 1. Other bands: 0.

## Receipts and how this was made

- Inputs: the 320 READY-01 flipped records (`docs/reports/READY-01/flipped-confirm/`); 64 stopped below SDE 12 on pass 1 and cannot pass. The other 256 got the full search in [`full256/`](full256/) (captain run, 2026-12-10).
- One worker segfaulted (KIC 5552002; [incident](../P1-CAL-NULL-incident/index.md), OPS-13), and the original marker was falsely written. The record was re-run once, alone, with the same code and settings, in [`full256-recovery/`](full256-recovery/) and succeeded on the first attempt. The kernel recorded no stack, so the crash cause is unknown; a clean deterministic re-run points to a transient native fault rather than this star's data. `full256/` was not modified.
- [`full256-sealed/`](full256-sealed/) holds the 255 original receipts plus the recovered one, sealed by `src.null_completion` (256/256 valid, worker exit 0, no failed logs); provenance in `provenance.json.txt`. Built by `scripts/seal_full256_recovery.sh`.
- Score: [`score.json`](score.json) from `PYTHONPATH=. python -m src.reflected_noise_score score docs/reports/READY-01/flipped-confirm-targets.txt docs/reports/READY-01/flipped-confirm docs/reports/P1-CAL-NULL/full256-targets.txt docs/reports/P1-CAL-NULL/full256-sealed <out>`. Rule: `src.transit_consistency.passes` (DEC-14), unchanged.
- Reproducibility caveat: 254 of 255 first-pass peaks replayed exactly in the full search. KIC 5266849 moved from 728.05 d (SDE 23.7) to 689.32 d (SDE 25.2). Both are above SDE 12, so routing is unchanged, and the full receipt is what gets scored (neither peak passes DEC-14). The scorer now blocks only differences that would change routing (captain ruling, OPS-13).
- Kepler-year clustering (captain check): transit year-phases computed from epoch and period with Kepler year 372.53 d and phase zero at the start of Q2 (BKJD 169.52). 14/26 passing peaks have a period within 10% of 372.5 d, and 13/26 have all their data-bearing transits within a quarter-year of phase. This is a diagnosis, not yet a veto.

## Second null, pilot: year-block scramble on 32 fresh stars (CAL-04)

Instead of flipping the light curve, this test shuffles whole Kepler years between each other. Real dips stay dips, but a true orbit loses its rhythm. The stars are 32 fresh ones never used before, with known planet hosts and eclipsing binaries removed (CAL-06).

**3 of 32 stars passed (9%; 95% exact interval 2–25%)**, consistent with the reflected result. The pilot sealed cleanly (32/32 receipts, worker exit 0, no failed logs; [`scramble32/`](scramble32/), launched by `scripts/run_null_scramble32.sh`). Median 166 s per star, maximum 679 s, about 10 minutes wall time on 15 workers.

| KIC | pass | period (d) | SDE | per-transit SNR |
|---|---|---|---|---|
| 10139448 | 1 | 775.9 | 16.9 | 31.8, 14.0, 28.2 |
| 8093287 | 1 | 398.4 | 18.2 | 8.3, 0.0, 12.3, 4.7 |
| 9753647 | 3 | 438.1 | 12.1 | 11.2, 8.0, 0.0, 8.0 |

Caveat: a scramble keeps individual real events, so a strong one can line up into a fake orbit. KIC 10139448's three dips are strong enough that its *unscrambled* light curve needs a look. It is not a candidate.

## Second null, full run: year-block scramble on 500 fresh stars (CAL-04, sealed 2026-12-11)

**28 of 500 stars (5.6%, Wilson 95% 3.9–8.0%) produce a peak that passes DEC-14 at search stage.** Search stage only: vetting comes later (VET-06). The set is `scramble500-sealed/`: 499 original receipts plus one DEC-16 recovery (KIC 9141881, transient SSL download error; [incident](../../runs/P1-CAL-NULL.md)). All 500 receipt digests match the `null_completion` seal.

| Period band | Stars passing | Rate (95% interval) |
|---|---|---|
| < 300 d | 2 (231 d, 278 d) | 0.4% (0.1–1.4%) |
| 300–700 d | 21 | 4.2% (2.8–6.3%) |
| > 700 d | 5 (725–797 d) | 1.0% (0.4–2.3%) |

- **Transits with data:** 3 transits on 16 stars, 4 on 11, 5 on 1.
- **Year blocks:** 496 stars have 5 occupied year blocks and 4 have 4. All 28 passes come from 5-block stars (the 4-block stratum is too small to say anything).
- **Kepler-year zone (335–410 d):** 9 of 28 (337–402 d), 4 of them within 1 d of 372.5 d.
- **Unlike the reflected null, most scrambled false alarms pass on the first search pass:** 19 of 28, against 2 of 25 for the reflected null. Requiring a higher SDE on passes 2–6 (Science Q1, rule 2) will therefore not remove most scrambled false alarms; context and same-channel checks have to.
- **Two below 300 d** (KIC 10207807 at 231 d, pass 1, SDE 13.0, 4 transits; KIC 8624918 at 278 d, pass 6, SDE 12.5, 5 transits). The reflected null had none there. The scramble moves whole years, so this band is not empty of false alarms.
- **Above 700 d:** these exist only because the scramble moves data to later dates (see the Science answers' captain verification).

Every passing star (KIC, period, pass, SDE, transits): 10207807 231.4 d p1 13.0 4; 8624918 278.5 p6 12.5 5; 8094681 322.9 p1 12.6 4; 11617681 337.0 p1 13.1 4; 6272547 360.2 p1 14.6 4; 8308791 367.7 p1 12.6 4; 10273355 370.5 p2 12.0 3; 5791190 371.0 p1 15.0 4; 6128990 372.2 p1 12.4 3; 10163311 372.4 p1 14.5 4; 5131142 402.1 p2 12.1 4; 7770563 412.7 p4 13.1 4; 9101443 421.0 p1 12.5 4; 6301297 441.8 p1 13.3 3; 7545518 446.4 p3 12.4 4; 11954159 453.9 p2 12.0 3; 8144913 469.8 p1 13.2 3; 2580632 472.1 p5 14.6 3; 7183757 510.4 p1 14.6 3; 9285636 581.6 p1 14.7 3; 8758300 593.6 p1 13.1 3; 6346865 607.1 p1 13.8 3; 10384772 634.3 p1 12.3 3; 8172108 725.4 p1 15.1 3; 9779406 738.0 p5 13.0 3; 6200754 744.4 p1 12.8 3; 8482144 775.1 p1 13.8 3; 12105500 796.8 p3 16.6 3.
