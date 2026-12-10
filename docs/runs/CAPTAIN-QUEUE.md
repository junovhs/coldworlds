# Captain queue (newest first; the Dot appends, the captain clears at each review)

- 2026-12-10 (captain): The KEP-01 pilot (96 stars) finishes about 03:45 UTC. Run `python -m src.pilot_check shards/P1-KEP-01-pilot.json docs/reports/P1-KEP-01 shards/P1-KEP-01.json 16`, commit `pilot-check.json`, and start READY-01. An expected NO-GO on the SDE pool is the data READY-01 needs, not a failure.
