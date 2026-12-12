# CAL-30: R1 with the known-planet mask (R1-MASK) against CAL-V unmasked

Search stage only (no vetting). A planet is recovered when a DEC-14-passing peak lies within 1% of its catalogue period, the same count CAL-V used. Produced by `python -m src.r1_mask_compare`.

| | Recovered of 290 | Share | Wilson 95% | P >= 100 d |
|---|---|---|---|---|
| Unmasked (CAL-V) | 236 | 81.4% | 76.5%-85.4% | 124/154 |
| Masked (R1-MASK) | 237 | 81.7% | 76.9%-85.7% | 122/154 |

R1's bar is 85%, i.e. 247/290.

Per planet: kept 231, gained 6, lost 5, missed both ways 48.

## Gained (6)

| KIC | KOI | Period (d) | KOIs masked | Data masked | Own transit clipped | Duration (h) | Masked-run passing peaks (d) |
|---|---|---|---|---|---|---|---|
| 10350571 | K01175.01 | 31.59 | 2 | 7.0% |  | 0.0 |  |
| 10982872 | K00343.03 | 41.81 | 2 | 15.5% |  | 0.0 |  |
| 4139816 | K00812.03 | 46.18 | 3 | 8.1% |  | 0.0 |  |
| 6021275 | K00284.04 | 110.29 | 3 | 10.0% |  | 0.0 |  |
| 6541920 | K00157.04 | 46.69 | 3 | 8.0% |  | 0.0 |  |
| 9002278 | K00701.04 | 267.28 | 3 | 7.0% |  | 0.0 |  |

## Lost (5)

| KIC | KOI | Period (d) | KOIs masked | Data masked | Own transit clipped | Duration (h) | Masked-run passing peaks (d) |
|---|---|---|---|---|---|---|---|
| 10028792 | K01574.02 | 191.24 | 2 | 10.7% | 14.6% | 16.9 | 114.736, 382.317 |
| 11442793 | K00351.02 | 210.60 | 2 | 8.0% | 8.8% | 12.0 | 331.618, 59.736, 91.937 |
| 11442793 | K00351.07 | 124.92 | 2 | 8.0% | 0.0% | 11.9 | 331.618, 59.736, 91.937 |
| 4142847 | K02210.02 | 210.63 | 1 | 4.6% | 5.8% | 8.4 |  |
| 8552719 | K01792.01 | 88.41 | 2 | 45.7% | 4.8% | 12.3 |  |

## Missed both ways (48)

Own transit clipped by sibling masks: {'not clipped': 46, 'clipped >= 10%': 2}. Their causes without the mask are in `docs/reports/CAL-V/r1-misses.md` (CAL-26).

## Verdict (captain, 2026-12-12)

- Seal: 246/246 receipts valid, 0 failures (`seal.json`, copied from `run/DONE`; code at c9118d0).
- **The mask is net neutral on R1: 237/290 masked against 236/290 unmasked (6 gained, 5 lost).** It is not the route to R1's 247/290, so no mask redesign earns bench attempt 6 on R1 grounds. The mask stays off in v1 (DEC-26 stands).
- Gains are the expected ones: planets whose inner siblings' harmonics used up search passes (KOI-343.03, KOI-157.04, KOI-284.04 and others).
- Losses: Kepler-87 c again (15% of its own transit clipped), Kepler-90 g (9%) and f (0% clipped, lost when the changed curve reordered the search passes), KOI-2210.02 (6%) and KOI-1792.01 (5%, though 46% of the host's data was masked by a sibling false-positive KOI). Only Kepler-87 c is a clear clipping loss.
- The remaining gap to 85% is the 48 planets missed both ways. Only 2 of them have >= 10% of their transit clipped, so masking can't close it; see `docs/reports/CAL-V/r1-ttv-check.md` (CAL-26): the misses that read far below their catalogue SNR all sit on stars with strong red noise left by our detrending.
