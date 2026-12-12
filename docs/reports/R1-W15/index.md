# R1 per planet: R1-W15 (1.5 d detrending window, no mask) against CAL-V (v1, 3.0 d)

Search stage only (no vetting). A planet is recovered when a DEC-14-passing peak lies within 1% of its catalogue period, the same count CAL-V used. Produced by `python -m src.r1_mask_compare`.

| | Recovered of 290 | Share | Wilson 95% | P >= 100 d |
|---|---|---|---|---|
| CAL-V (v1) | 236 | 81.4% | 76.5%-85.4% | 124/154 |
| This run | 259 | 89.3% | 85.2%-92.4% | 136/154 |

R1's bar is 85%, i.e. 247/290.

Per planet: kept 235, gained 24, lost 1, missed both ways 30.

## Gained (24)

| KIC | KOI | Period (d) | KOIs masked | Data masked | Own transit clipped | Duration (h) | Masked-run passing peaks (d) |
|---|---|---|---|---|---|---|---|
| 10026502 | K04706.01 | 101.95 | 0 | 0.0% |  | 0.0 |  |
| 10350571 | K01175.01 | 31.59 | 0 | 0.0% |  | 0.0 |  |
| 10657406 | K01837.01 | 34.17 | 0 | 0.0% |  | 0.0 |  |
| 10779233 | K01989.01 | 201.12 | 0 | 0.0% |  | 0.0 |  |
| 11177543 | K01648.01 | 38.33 | 0 | 0.0% |  | 0.0 |  |
| 11284772 | K04622.01 | 207.25 | 0 | 0.0% |  | 0.0 |  |
| 11769890 | K01980.01 | 122.88 | 0 | 0.0% |  | 0.0 |  |
| 3326377 | K01830.02 | 198.71 | 0 | 0.0% |  | 0.0 |  |
| 5768816 | K03288.01 | 47.99 | 0 | 0.0% |  | 0.0 |  |
| 5938970 | K04016.01 | 125.41 | 0 | 0.0% |  | 0.0 |  |
| 6428794 | K04054.01 | 169.14 | 0 | 0.0% |  | 0.0 |  |
| 6432345 | K02757.01 | 234.64 | 0 | 0.0% |  | 0.0 |  |
| 6606438 | K02860.01 | 103.43 | 0 | 0.0% |  | 0.0 |  |
| 6869184 | K01732.01 | 43.32 | 0 | 0.0% |  | 0.0 |  |
| 8160953 | K01858.01 | 116.33 | 0 | 0.0% |  | 0.0 |  |
| 8231667 | K03494.01 | 42.88 | 0 | 0.0% |  | 0.0 |  |
| 8282846 | K04015.01 | 133.30 | 0 | 0.0% |  | 0.0 |  |
| 8311864 | K07016.01 | 384.85 | 0 | 0.0% |  | 0.0 |  |
| 8505920 | K02094.01 | 42.43 | 0 | 0.0% |  | 0.0 |  |
| 8611257 | K02931.01 | 99.25 | 0 | 0.0% |  | 0.0 |  |
| 9351316 | K02078.02 | 161.52 | 0 | 0.0% |  | 0.0 |  |
| 9832208 | K02553.01 | 88.07 | 0 | 0.0% |  | 0.0 |  |
| 9839821 | K02012.01 | 34.85 | 0 | 0.0% |  | 0.0 |  |
| 9958962 | K00593.02 | 90.41 | 0 | 0.0% |  | 0.0 |  |

## Lost (1)

| KIC | KOI | Period (d) | KOIs masked | Data masked | Own transit clipped | Duration (h) | Masked-run passing peaks (d) |
|---|---|---|---|---|---|---|---|
| 10055126 | K01608.03 | 232.04 | 0 | 0.0% |  | 0.0 | 36.704, 36.704, 36.704, 36.704, 39.476, 39.476 |

## Missed both ways (30)

K01905.03, K03335.01, K00343.03, K04036.01, K01832.03, K00620.03, K03398.02, K04103.01, K00812.03, K02172.02, K02311.03, K04491.01, K01805.02, K00284.04, K00157.04, K01353.02, K01353.03, K00571.05, K04356.01, K02094.02, K01274.01, K00581.02, K02650.01, K05581.01, K00701.04, K03975.01, K02298.02, K00179.02, K02012.02, K00593.03.

Their causes at 3.0 d are in `docs/reports/CAL-V/r1-misses.md` (CAL-26).

## Verdict (captain, 2026-12-12)

- Seal: 246/246 receipts valid, 0 failures (`seal.json`; code 7a1400d with `COLDWORLDS_WOTAN_WINDOW=1.5`, recorded in every receipt).
- **R1 at a 1.5 d window: 259/290 (89.3%, Wilson 95% 85.2-92.4%) against 236/290 at v1's 3.0 d.** Gained 24, lost 1, so the net is +23. By period: 30-100 d 112 → 123 of 136, 100-300 d 113 → 124 of 137, 300-730 d 11 → 12 of 17; P >= 100 d 124 → 136 of 154.
- 9 of the gains are among the 25 red-noise misses CAL-26 named; the other 15 were misses CAL-29 had put down as below design MES or lost by the search at 3.0 d.
- The one loss, K01608.03 (232 d, 12 h transits), came back with every pass on a 36.7 d signal and its 39.5 d neighbour; it isn't clipped (no mask in this run).
- R1-W15's own rule (net gain >= 8 or R1 >= 247) is met. **This does not change v1.** It is a measurement on the same 290 planets that the window was chosen on (disclosed in the plan). Adoption needs the paired null result (R3-W15, running) and Claude Science's answer (`docs/runs/SCIENCE-QUESTION-W15.md`), because a window change means re-running the calibration campaign under it.
