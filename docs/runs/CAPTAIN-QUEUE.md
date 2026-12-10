# Captain queue (newest first; the Dot appends, the captain clears at each review)

- 2026-12-10 (captain, for the Dot): The dashboard has hard-coded Phase 1 labels that are now wrong ("Phase 1 target: 10,000 Kepler", shards "x / 10"). Drive them from `docs/status.json` (add `phase1_targets`) in `site/src`, rebuild with Node 24 (`npm --prefix site run build`), and commit. The timer deploys it. Low priority; READY-01 comes first.
- 2026-12-10 (captain): The KEP-01 pilot (96 stars) finishes about 03:45 UTC. Run `python -m src.pilot_check shards/P1-KEP-01-pilot.json docs/reports/P1-KEP-01 shards/P1-KEP-01.json 16`, commit `pilot-check.json`, and start READY-01. An expected NO-GO on the SDE pool is the data READY-01 needs, not a failure.
