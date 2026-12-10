# A replacement to evaluate for single-transit search

Scheduled checkpoint: 2026-12-09 21:00 UTC. MonoTools remains blocked. We ran a standalone synthetic experiment using Nuance 0.8.1 to see whether its published single-transit routine works in this environment. The search found the planted dip 46 seconds from its simulated center. This was not telescope data, was not the blind benchmark, and does not establish usable settings or scalability.

Method: `python tests/nuance_demo.py` in isolated Python 3.10 with Nuance 0.8.1, JAX 0.6.2 and tinygp 0.3.0. The test generated 320 time samples with one 0.3% synthetic dip and seeded simulated noise. The search evaluated all timestamps and 12 durations without using the known epoch. Injected epoch 0.43 days; best epoch 0.4294670846394984 days. Injected duration 0.075 days; best grid duration 0.07818181818181819 days. See upstream's single-transit tutorial (https://nuance.readthedocs.io/en/latest/notebooks/single.html) and paper (https://arxiv.org/abs/2402.06835).

If approved, evaluate in Phase 1 only for isolated dips, keep the existing periodic search and gate, and verify behavior on longer light curves and two-dip cases before any official benchmark run. No rollout, dispatch or recovery count.

## First real-data read-to-search check

With owner approval, the development adapter ran Nuance on 469 usable cadences from one real Kepler quarter. It returned five exploratory peaks. Their strengths are uncalibrated and none has been identified as a planet or verified recovery. See `nuance-kepler-smoke.json` for object key, settings, versions and results. The reader streamed the raw FITS from stpubdata into memory and piped derived time and flux samples to the isolated search process. The benchmark answer key was not read by either process.

## 23:00 UTC: scan a complete Kepler target using IDs only

A one-host development pilot used the answer-free manifest and streamed all 17 available long-cadence products for KIC 3832474. Nuance searched 64,793 usable cadences and emitted 85 exploratory peaks (the five-peak reporting cap was reached in each segment). These are search outputs, not any classification, recovery, or indication of a planet. The program did not read ephemerides. The receipt stores segment keys, settings, versions and unscored results.

Reproduce with the Python 3.10 packages in `requirements-phase1.txt`: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 XLA_FLAGS=--xla_cpu_multi_thread_eigen=false python -m src.blind_search docs/reports/PIPE-01/blind-search-inputs.json --target-index 0`. Three manifest tests passed: accept IDs only, reject ephemerides, and reject duplicates. Also prepared 170 S3 products for the eight TESS hosts using archive metadata. This pilot only scans for single dips; periodic search, pairing, and scoring are separate. The online Homebox self-hosted runner exists, but no ColdWorlds dispatch workflow or science receipt was found. The full test has not started.

## 00:00 UTC: both searches ran on one complete TESS target

The ID-only driver streamed five QLP sectors for TIC 453147896 once, ran Nuance on 5,755 long-cadence-equivalent samples and ran Wotan/TLS on 35,850 native-cadence measurements. TLS's strongest grid peak had data in only two of its six expected windows; the mean-flux warning was retained. No benchmark answer key was opened and the peak remains unscored. The JSON identifies all products and includes a window-by-window count.

Reproduce with `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=2 XLA_FLAGS=--xla_cpu_multi_thread_eigen=false python -m src.blind_search docs/reports/PIPE-01/blind-search-inputs.json --target-index 15 --tess-keys docs/reports/PIPE-01/blind-tess-products.json --periodic`. Six unit tests pass: three on the answer-free manifest and three on a draft period/phase comparison. The latter tests do not score the benchmark.
