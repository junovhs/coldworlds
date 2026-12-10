# PIPE-01 ingestion smoke check

Scheduled checkpoint: 2026-12-09 11:00 UTC. Development worktree only; no Homebox run or scientific recovery score.

- Kepler KIC 8873090: 18 long-cadence objects listed in AWS Open Data stpubdata.
- First sorted object: `kepler/public/lightcurves/0088/008873090/kplr008873090-2009131105131_llc.fits`.
- Lightkurve 2.6.0 returned 469 cadences after default quality masking and removal of NaN flux (Lightkurve `remove_nans`); time format BKJD. FITS stayed in memory.
- Reproduce from repository root with the Phase 1 venv: `python -c 'from src.kepler_stream import long_cadence_keys,read_quarter; k=long_cadence_keys(8873090); lc=read_quarter(k[0]); print(len(k),k[0],len(lc),lc.time.format)'`.
- This verifies one data-read path, not Wotan/TLS, MonoTools, blind recovery, or full-shard readiness.
