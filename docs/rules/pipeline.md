# Pipeline (Detection, Vetting, Controls & Gaia DR4)

1. **pipeline.1** Keep `controls/benchmark_v1.json` frozen and SHA-256 verified. Blind control runs (`P1-CTRL-01`) must never read known ephemerides; recovery ≥90% passes, <70% triggers an immediate hard stop.
2. **pipeline.2** Stage 3 vetting requires `triceratops` `FPP < 0.015`, `NFPP < 1e-3`, pixel centroid shift `< 3σ`, live ESA Gaia DR4 TAP crossmatch (`src/gaia_dr4.py`), and NASA Exoplanet Archive crossmatch before a candidate enters `predictions/active.json`.
3. **pipeline.3** Every production Kepler/K2/TESS shard includes 5% deterministic seeded synthetic cold-giant injections so completeness and false-alarm curves remain calibrated across the entire census.
4. **pipeline.4** Never persist raw Kepler/K2/TESS FITS files after shard completion; keep only compact JSON/Parquet receipts and candidate diagnostic cards.
