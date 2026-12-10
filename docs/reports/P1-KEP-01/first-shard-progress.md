# How much data do we have to search?

The first Kepler batch has searched **34 of 2,500 stars**. Some stars have many more brightness measurements than others. Each bar below shows how many usable measurements went into one search. More measurements can give us more chances to catch a planet crossing its star, but even a long record can have gaps.

![Brightness measurements used per completed search](../../plots/p1-kep-01-coverage-2026-12-10T0200Z.png)

We added artificial planet crossings to 0 of these completed stars to test what our search can pick up. This is a progress snapshot, not a measurement of recovery or a new planet announcement. The full shard is still running.

## Methods and evidence

- Snapshot: 2026-12-10T02:02:47Z. Counted only target IDs with a successful completion in the run log and a readable, matching Kepler receipt. 0 targets have recorded terminal errors so far; 0 individual segments had isolated-dip errors among completed targets.
- The chart uses the number of usable samples entering the periodic search after cleaning, detrending and binning; it is not a count of observed transits.
- [Per-star evidence and SHA-256 hashes](checkpoint-2026-12-10T0200Z.json) · [Phase 1 runner](../../../src/shard_run.py) · [Frozen control test](../P1-CTRL-01/index.md)
