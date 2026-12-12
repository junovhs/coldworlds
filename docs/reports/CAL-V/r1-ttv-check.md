# CAL-26: timing check on the R1 misses that measure far below their catalogue SNR

Each transit's box depth is taken at its best offset within +-0.75 d of the linear catalogue ephemeris and stacked (aligned MES); the same freedom at 0.25, 0.5, 0.75 of a period away gives the null. Produced by `python -m src.r1_ttv_check`.

Causes: faint 17, ttv_smeared 2, unexplained 6.

| KOI | KIC | Period (d) | Catalogue SNR | Linear MES | Aligned MES | Null MES (max) | Offset rms (h) | Duration (h) | Own transit masked | Cause |
|---|---|---|---|---|---|---|---|---|---|---|
| K00581.02 | 8822216 | 151.9 | 22.5 | 6.0 | 8.2 | 3.2 | 2.3 | 8.6 | 4% | unexplained |
| K00593.02 | 9958962 | 90.4 | 35.4 | 8.6 | 9.3 | 6.6 | 3.9 | 7.1 | 3% | faint |
| K00593.03 | 9958962 | 51.1 | 18.7 | 6.7 | 9.6 | 7.2 | 8.5 | 4.4 | 2% | faint |
| K00620.03 | 11773022 | 85.3 | 32.6 | 1.9 | 5.1 | 6.1 | 9.9 | 2.7 | 0% | faint |
| K01353.02 | 7303287 | 34.5 | 23.4 | 3.5 | 8.5 | 10.3 | 12.4 | 3.5 | 2% | faint |
| K01353.03 | 7303287 | 330.1 | 10.6 | 0.3 | 0.5 | 4.8 | 15.6 | 4.3 | 0% | faint |
| K01805.02 | 4644952 | 31.8 | 21.6 | 3.3 | 7.8 | 7.8 | 12.9 | 3.9 | 1% | faint |
| K01832.03 | 11709244 | 38.7 | 16.2 | 3.3 | 6.3 | 7.4 | 11.3 | 3.4 | 5% | faint |
| K01837.01 | 10657406 | 34.2 | 38.9 | 9.0 | 10.6 | 13.2 | 10.1 | 4.8 | 11% | unexplained |
| K01989.01 | 10779233 | 201.1 | 34.7 | 5.2 | 5.3 | 3.9 | 0.5 | 10.3 | 0% | faint |
| K02012.01 | 9839821 | 34.9 | 27.0 | 7.7 | 13.5 | 9.2 | 9.1 | 5.3 | 0% | ttv_smeared |
| K02012.02 | 9839821 | 180.9 | 16.2 | 3.7 | 3.9 | 7.5 | 1.9 | 9.0 | 0% | faint |
| K02078.02 | 9351316 | 161.5 | 25.2 | 6.5 | 6.0 | 4.5 | 5.7 | 6.5 | 0% | faint |
| K02094.01 | 8505920 | 42.4 | 26.0 | 8.7 | 10.7 | 7.6 | 6.5 | 5.9 | 0% | ttv_smeared |
| K02094.02 | 8505920 | 198.7 | 16.6 | 6.0 | 6.1 | 4.0 | 0.5 | 8.3 | 0% | faint |
| K02172.02 | 4173026 | 116.6 | 8.7 | 1.6 | 2.4 | 3.2 | 9.9 | 5.8 | 0% | faint |
| K02311.03 | 4247991 | 104.4 | 15.8 | 0.8 | 2.4 | 3.1 | 11.6 | 3.7 | 12% | faint |
| K03288.01 | 5768816 | 48.0 | 25.7 | 3.4 | 4.2 | 6.4 | 8.5 | 5.3 | 0% | faint |
| K03398.02 | 3561464 | 35.8 | 25.0 | 8.7 | 10.3 | 7.9 | 8.9 | 8.2 | 19% | unexplained |
| K03975.01 | 9280239 | 364.8 | 25.5 | 6.7 | 7.0 | 0.3 | 0.9 | 13.1 | 0% | unexplained |
| K04015.01 | 8282846 | 133.3 | 20.6 | 6.4 | 6.8 | 6.1 | 6.9 | 7.3 | 0% | faint |
| K04054.01 | 6428794 | 169.1 | 24.5 | 9.2 | 9.4 | 3.7 | 0.4 | 8.9 | 0% | unexplained |
| K04103.01 | 3747817 | 184.8 | 21.0 | 3.2 | 4.6 | 3.6 | 9.1 | 9.6 | 0% | faint |
| K04356.01 | 8459663 | 174.5 | 14.8 | 4.6 | 4.7 | 3.9 | 6.4 | 6.7 | 0% | faint |
| K05581.01 | 8891684 | 374.9 | 21.9 | 6.8 | 7.0 | 1.8 | 0.5 | 10.6 | 0% | unexplained |

## Reading (captain, 2026-12-12)

Timing variations explain 2 of the 25 (K02012.01, K02094.01) and sibling masks none (own transit clipped at most 19%). The "faint" and "unexplained" labels above are relative to our own curve, and that curve is the problem: all 25 have beta >= 1.9 at the transit duration (median 2.63, against 1.18 for the other 265 planets), and MES x beta is close to the catalogue SNR for most. Their signal is diluted by correlated stellar noise that v1's 3.0 d biweight leaves in, not missing. So they are explained, and the cause is fixable in principle: see `detrend-probe.md` (a 1.5 d window lifts 16 of them above MES 10).
