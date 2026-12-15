# CW-CR-020 End-to-End Downstream TPF Vetting of the 18 `v1` Inverted Null Survivors

- **Preserved `v1` light-curve-only count:** `18 / 508` (`E[N_FA]_95 = 0.8335`)
- **After TPF difference-image localization (`offset <= 10.5″` & `<= 3σ`, `peak_in_aperture`):** **`4 / 508`** (`p_95 = 1.793%`, `E[N_FA]_95 = 0.2868`)
- **After TPF localization + flat-bottomed shape (`ing <= 0.25`):** **`1 / 508`** (`p_95 = 0.930%`, `E[N_FA]_95 = 0.1489`)
- **Elapsed:** `71.02 s`

| TIC | SNR | `ing` | TPF Status | WCS Offset | In Ap | TPF Pass | TPF+Flat Pass |
|---:|---:|---:|---|---:|---|---|---|
| 100855066 | 6.52 | 0.419 | measured | 4.4" (3.8σ) | True | **False** | **False** |
| 100970512 | 5.87 | 0.072 | psf_fit_failed | n/a | None | **False** | **False** |
| 118034329 | 6.8 | 0.48 | psf_fit_failed | n/a | None | **False** | **False** |
| 118048385 | 7.87 | 0.434 | measured | 9.55" (1.41σ) | True | **True** | **False** |
| 118048631 | 14.81 | 0.283 | measured | 17.5" (35.76σ) | True | **False** | **False** |
| 118049473 | 5.91 | 0.266 | measured | 22.81" (14.85σ) | True | **False** | **False** |
| 119580026 | 17.22 | 0.131 | psf_fit_failed | n/a | None | **False** | **False** |
| 119583175 | 5.61 | 0.48 | measured | 12.52" (7.66σ) | True | **False** | **False** |
| 120344587 | 5.09 | 0.392 | measured | 17.15" (2.29σ) | True | **False** | **False** |
| 120679100 | 8.46 | 0.314 | measured | 43.52" (50.73σ) | True | **False** | **False** |
| 200214474 | 6.44 | 0.164 | measured | 15.22" (20.67σ) | True | **False** | **False** |
| 207495585 | 8.19 | 0.372 | measured | 33.36" (42.12σ) | True | **False** | **False** |
| 207497136 | 8.24 | 0.48 | measured | 7.69" (2.8σ) | True | **True** | **False** |
| 210039039 | 12.3 | 0.334 | measured | 16.73" (21.47σ) | True | **False** | **False** |
| 210094763 | 17.2 | 0.289 | measured | 4.94" (3.16σ) | True | **False** | **False** |
| 217543538 | 5.45 | 0.391 | measured | 1.8" (0.68σ) | True | **True** | **False** |
| 218046095 | 7.91 | 0.15 | measured | 6.7" (1.34σ) | True | **True** | **True** |
| 219097594 | 5.34 | 0.414 | measured | 9.48" (4.04σ) | True | **False** | **False** |
