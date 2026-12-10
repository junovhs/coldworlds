# Frozen benchmark archive IDs

Scheduled checkpoint: 2026-12-09 13:00 UTC. The live NASA Exoplanet Archive TAP resolves all 20 frozen control rows to 16 distinct mission/target pairs (8 Kepler and 8 TESS). Multiple planets orbit some hosts; search each host once and score each control separately.

Reproduce using the Phase 1 environment: `python -m src.control_targets controls/benchmark_v1.json`. The output records the benchmark SHA-256, archive IDs, and zero-based row indexes. No expected transit time, duration, period, or radius enters the periodic search. Supply only `mission` and `archive_id` to the detector and reserve row indexes for scoring.

Kepler matches use nearest-neighborhood positions in the cumulative KOI table (exactly one KIC within 2 arcsec required). TESS matches use the exact hostname and exactly one TIC ID in pscomppars. The initial schema probe rejected `sy_tic` and `kic_id`; TAP_SCHEMA confirms the correct TESS column is `tic_id`. The validation found every row index exactly once. This proves archive-ID resolution, not existence of qualifying light curves, blind recovery, or shard readiness.
