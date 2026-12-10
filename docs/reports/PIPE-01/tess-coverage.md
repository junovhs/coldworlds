# TESS control archive coverage

Scheduled checkpoint: 2026-12-09 15:00 UTC. The MAST observation catalogue returned 180 distinct standard SPOC target-sector pairs across seven of eight TESS hosts. stpubdata listed a light-curve key for 165 of the 180 pairs. The receipt preserves the 15 pairs without keys rather than silently dropping them. No raw FITS were downloaded for this inventory.

No standard SPOC rows (and no rows after removing the provenance filter) were returned for exact MAST target name 453147896 (NGTS-39). This is not proof that the host has no TESS observations; check a positional FFI/HLSP route and verify any fallback provenance and S3 location before scoring.

Reproduce: `python -m src.tess_coverage docs/reports/PIPE-01/control-targets.json` with astroquery 0.4.12. The initial run encountered an unmasked NumPy scalar while reading the Astropy table; replacing direct mask access with numpy.ma.is_masked fixed it.

MonoTools 1.0.0 wheel metadata pins Lightkurve 1.11.0 and SciPy 1.12, unlike the verified ingestion/periodic environment (Lightkurve 2.6.0, SciPy 1.15.3). Do not downgrade the working environment; evaluate MonoTools in isolation. No MonoTools detection, benchmark recovery, or Homebox receipt this cycle.
