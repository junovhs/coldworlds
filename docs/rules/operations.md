# Operations (Hourly Dot Coordinator & Homebox Shards)

1. **operations.1** Keep each Homebox shard bounded to ~2,500–5,000 stars (~40–50 min runtime) with a verified SHA-256 receipt recorded in `shards/manifest.json`.
2. **operations.2** Never commit status-only "checking in" updates with zero metric progress. Every hourly checkpoint updates `shards/manifest.json`, `RESEARCH_LEDGER.md` (newest at top), and valid `docs/status.json` with refreshed `observed_at` and `valid_until`.
3. **operations.3** On a shard failure, log the exact error, quarantine any single corrupt TIC/KIC ID, and retry once. If 2 consecutive shards fail with the same error, set `docs/status.json` `state: "blocked"` and stop dispatching until the owner or a fix clears it.
4. **operations.4** Score due windows in `predictions/active.json` against newly arrived TESS sectors and update `predictions/scoreboard.json` (`Hit`, `Alias Ruled Out`, or `Pending`).
