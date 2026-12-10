# PIPE-01 periodic smoke test

Scheduled checkpoint: 2026-12-09 12:00 UTC. This is a single-target development check on KIC 8873090, not a frozen benchmark result. Only a KIC ID is passed to the search; no archival period or epoch is passed.

```sh
OPENBLAS_NUM_THREADS=1 timeout 150 python -m src.kepler_periodic 8873090
```

The periodic path reads quality-filtered PDCSAP quarters using Lightkurve directly from stpubdata in memory, detrends with Wotan, and asks TLS for its strongest periodic peak. That peak is not a vetted candidate or a validated recovery. MonoTools, TESS ingestion, and scoring against the frozen list are outside this check. The frozen list has 10 Kepler and 10 TESS controls; a Kepler-only periodic run cannot score it.

At this checkpoint no matching ColdWorlds workflow or receipt was found in the existing Homebox runner. No production shard was dispatched.

The command exited 0. See `periodic-smoke.json` for provenance, cadences, settings and output. TLS warned that two of three predicted transits had no data and that the true period may be twice the returned period. The strongest peak is retained as an exploratory result, not counted as a recovery.
