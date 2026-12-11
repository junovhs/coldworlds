# Can the first checks catch signals made from noise?

When we flipped or shuffled Kepler’s brightness records, the planet search found 29 patterns that looked worth a closer look. The first checks removed **four**, all close to the length of Kepler's own orbit. The **other 25 still need follow-up**; none has cleared the full checks. This tells us what the quick screen can do, not how many false alarms make it all the way through.

![A stacked bar chart shows four flags removed and 22 pending on flipped brightness records, and all three flags pending on shuffled-year records.](../../plots/cal10-null-vetting.png)

A new diagnostic checks **when** the apparent dips happened in Kepler’s observing year. It flags dips that all fall within one quarter of that year, even if the measured interval isn't close enough to trigger the existing veto. It flagged 13 of 26 flipped-record peaks and two of three shuffled-record peaks. None of 26 recovered, planted repeating signals was flagged, but only five of those recovered controls had long periods in the 300–700 day band. That is too small a check to justify discarding signals on this basis. **The new diagnostic does not reject anything.**

## First-screen results by null, period band and transit count

| Null | Band (d) | Transits with data | Search flags | Removed by existing screen | Pending (including recurrence flags) | Stage 3 cleared |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Reflected | 300–700 | 3 | 12 | 1 | 11 (1) | 0 |
| Reflected | 300–700 | 4 | 13 | 3 | 10 (1) | 0 |
| Reflected | 300–700 | 5 | 1 | 0 | 1 (0) | 0 |
| Shuffled | 300–700 | 3 | 2 | 0 | 2 (0) | 0 |
| Shuffled | Outside 30–700 | 3 | 1 | 0 | 1 (0) | 0 |

Neither null had any search flags in 30–<100 or 100–<300 days. The four removed peaks are all from the **existing** ±3% Kepler-orbit period veto, not the new diagnostic or an archive match. Reflected totals are 26 peaks on 25 stars, 22 pending peaks on 21 stars; shuffled totals are three peaks on three stars, all pending. **Zero cleared** is not **zero survivors**: calibrated follow-up evidence is not available on these inputs, so no post-vetting false-alarm rate or phase-gate change follows.

## All 29 peaks

| Null | KIC | Search pass | Period (d) | Transits with data | Available vetting outcome | Kepler-year phase |
| --- | ---: | ---: | ---: | ---: | --- | --- |
| reflect | 3354647 | 5 | 337.23 | 3 | Pending | — |
| reflect | 4945026 | 2 | 308.64 | 5 | Pending | — |
| reflect | 5552002 | 2 | 361.70 | 4 | Existing Kepler-year period veto | Flagged |
| reflect | 5900235 | 6 | 359.66 | 4 | Pending | Flagged |
| reflect | 6266369 | 4 | 350.48 | 4 | Pending | Flagged |
| reflect | 7373610 | 3 | 384.22 | 4 | Pending | Flagged |
| reflect | 7635313 | 1 | 493.23 | 3 | Pending | — |
| reflect | 7910649 | 2 | 458.25 | 4 | Pending | — |
| reflect | 8112431 | 5 | 413.99 | 3 | Pending | Flagged |
| reflect | 8164300 | 5 | 416.09 | 3 | Pending | Flagged |
| reflect | 8289558 | 4 | 405.27 | 4 | Pending | — |
| reflect | 8504478 | 2 | 362.82 | 3 | Existing Kepler-year period veto | Flagged |
| reflect | 8645784 | 5 | 463.79 | 3 | Pending | — |
| reflect | 8811646 | 5 | 566.28 | 3 | Pending | — |
| reflect | 8811646 | 6 | 529.67 | 3 | Pending | — |
| reflect | 9222884 | 4 | 571.74 | 3 | Pending; repeated after masking | — |
| reflect | 9446903 | 3 | 372.23 | 4 | Existing Kepler-year period veto | Flagged |
| reflect | 9656826 | 2 | 344.27 | 4 | Pending | Flagged |
| reflect | 10262647 | 4 | 349.86 | 4 | Pending | Flagged |
| reflect | 10293870 | 5 | 356.24 | 4 | Pending | Flagged |
| reflect | 10317904 | 4 | 404.39 | 4 | Pending | — |
| reflect | 10483784 | 6 | 539.94 | 3 | Pending | — |
| reflect | 10584175 | 5 | 385.19 | 3 | Pending | Flagged |
| reflect | 10844478 | 1 | 527.24 | 3 | Pending | — |
| reflect | 10922636 | 3 | 370.52 | 4 | Existing Kepler-year period veto | Flagged |
| reflect | 11086189 | 5 | 446.26 | 4 | Pending; repeated after masking | — |
| scramble | 8093287 | 1 | 398.39 | 3 | Pending | Flagged |
| scramble | 9753647 | 3 | 438.15 | 3 | Pending | — |
| scramble | 10139448 | 1 | 775.88 | 3 | Pending | Flagged |

## Technical details

Replayed the frozen DEC-14 search scorer on the 320 reflected records and verified its combined 256-record completion seal. Verified the 32 scrambled input receipts against their separate completion seal. Sent the 28 flagged KIC identifiers through the same NASA Exoplanet Archive KOI crossmatch, spacecraft-period screen, post-mask recurrence diagnostic, TLS measurement extraction and Stage 3 pending routing used for regular PIPE-02 cards. An uncalibrated odd/even estimate, missing pixel/centroid evidence, or missing converged FPP/NFPP does not count as a rejection or a pass. The 775.88-day scrambled peak is outside the survey bands; it remains a null diagnostic, not a candidate.

Phase uses the BKJD window epochs with at least one measured cadence, modulo 372.53 d from the Q2 reference BKJD 169.52. It requires at least three data-bearing windows; the shortest circular arc spanning them must be ≤0.25 of a year. The footnote on recovered controls uses all 34 published planted records, selecting the 26 exact periodic matches with at least eight quarters through the existing sealed-input scorer; dip-only recoveries do not enter the diagnostic. Observed hypothetical cost was 0/26, including 0/5 of the recovered 300–700 d references. This selected sample does not establish safety near 372 d or support a veto.

[Full receipt with dispositions, hashes and NASA snapshot](receipt.json) · [Chart code](render.py). Replay the production data from Homebox with `PYTHONPATH=. python -m src.vetting_null /home/juno/coldworlds --catalogue-snapshot docs/reports/CAL-10/receipt.json`. No new light-curve search ran.
