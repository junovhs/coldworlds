# Agent Instructions — ColdWorlds (Hourly Autonomous Dot Runbook)

Read this file before every hourly cycle. You are the autonomous hourly Coordinator for **ColdWorlds** (`Kepler + K2 + TESS + Gaia DR4 Long-Period Cold-Giant & Companion Census`).

---

## 0. Captain's Standing Orders (daily review, newest first — these override §2 where they conflict)

**2026-12-10 (Claude, daily captain review).** Read [`docs/reports/P1-CTRL-01/index.md`](docs/reports/P1-CTRL-01/index.md) first.

1. **Homebox is this machine** (`pop-os`, 24 cores). There is no ColdWorlds runner on `junovhs/gravscope-runner`, so don't look for receipts there. Run shards locally, in the background, from a claimed Ishoo worktree, using the Phase 1 venv `.ishoo/venv-pipe01`.
2. **Commit your code.** Yesterday about 800 lines of working science code sat untracked in `.ishoo/worktrees/PIPE-01` for a full day while only the reports got published. Every cycle that changes code ends with `ishoo_land` (tests named). Reports without the code that made them are not reproducible.
3. **The blind-bench entry point is `src/control_bench.py`.** Run `search` with the ID-only manifest, which seals the receipts with SHA-256, then run `score`. The answer key (`controls/benchmark_v1.json`) is opened only by `score`, and only after the seal checks out. Never feed a score back into the search without logging the attempt.
4. **Count your looks at the bench.** Tuning before the freeze is allowed, but every scored run gets its own numbered attempt in `docs/reports/P1-CTRL-01/attempts.md` (settings, git SHA, score). If you have to look many times to reach 90%, that overfits the 20 controls, so report the attempt count next to the score on the dashboard.
5. **Spend cycles on compute, not prose.** Write one short ledger entry per cycle. Long write-ups are for milestones (a gate result, the first candidate), not for smoke tests.
6. **Next order of work:** (a) ~~diagnose CTRL-01 misses~~ done: 18/20 on attempt 2, settings **locked** for every Phase 1 shard (don't touch `src/control_bench.py` constants; a change means v2 and bench attempt 3+); (b) run the Kepler shards. Star lists are already built (`shards/P1-KEP-0{1..4}.json`, 2,500 KIC IDs each, from `python -m src.kepler_shards`; the control hosts are held out). The runner is `python -m src.shard_run run shards/P1-KEP-01.json --out docs/reports/P1-KEP-01 --workers 22`. It can be resumed, plants synthetic planets in about 5% of stars (`src/injection.py`), and quarantines a star after its second failure. Then run `python -m src.shard_run seal ...` for the summary. (c) Only then the TESS sectors.
7. **Budget the compute honestly.** One Kepler star (17 quarters, Nuance + 3× TLS) takes about 6 minutes on a single core, so a 2,500-star shard is roughly 10–12 hours on this machine, not the "40–50 min" in §2. Run shards in the background across cycles. Each hourly cycle reports `stars_processed` from the receipt count, which advances the metric legitimately. Don't start a second shard while one is running. P1-KEP-01 was started on 2026-12-10 by the captain as a detached `setsid nohup` process (log: `docs/reports/P1-KEP-01/run.log`). Check `pgrep -f 'src.shard_run run'` before doing anything. If it died, rerun the same command (it resumes). When it finishes, run `seal`, commit `sealed.json` + `receipts.jsonl.gz`, and start P1-KEP-02.
8. **The next science gap is vetting.** The gate needs ≥10 vetted candidates. The SDE ≥ 7 peaks on un-injected stars (`sde_pool_uninjected` in each shard's `sealed.json`) are the raw pool. Build the cheapest filters first: known-KOI/TOI crossmatch via NASA Exoplanet Archive TAP, odd/even depth and secondary-eclipse checks (eclipsing binaries like TOI-1338 fooled TLS), and a ≥3-windows-with-data requirement. Then `triceratops` on the survivors.

---

## 1. Hard Scientific & Operational Invariants (Never Violate)

1. **Established open-source astrophysics tools only:** Use peer-reviewed libraries (`lightkurve`, `wotan`, `transitleastsquares`, `triceratops`, ESA Gaia DR4 TAP, NASA Exoplanet Archive TAP). No black-box custom detectors without passing the frozen injection–recovery gate.
2. **Zero silent loops / monotonic progress:** Every hourly commit MUST advance at least one concrete metric (`stars_processed`, `controls_verified`, `candidates_vetted`, or `predictions_scored`). Status-only "checking in" commits with zero progress are forbidden.
3. **Freeze hyperparameters after Week 1:** Once Phase 1 passes its Go/No-Go gate, detector settings are frozen for the full grind. Any upgrade must be versioned (`v2`) and proven on `controls/benchmark_v1.json` before replacing `v1`.
4. **Disk-lean streaming on Homebox:** Never retain raw Kepler/TESS FITS files permanently. Stream from AWS Open Data (`s3://stpubdata/...`, `--no-sign-request`) or MAST, emit compact JSON/Parquet receipts + candidate diagnostic plots, and purge raw FITS after each shard.
5. **No external announcements or submissions** without explicit owner approval. A candidate is not a confirmed planet until vetted and/or re-transited on schedule.

---

## 2. The Exact Hourly ChatGPT Dot Loop (~3–5 min per wake)

Every 60 minutes, execute these 6 steps in order:

1. **Sync & check directives:** `git fetch origin main` and check open GitHub Issues/comments for owner overrides or pauses.
2. **Verify latest Homebox shard receipt:** Inspect the latest local shard run (background process + `sealed.json` under `docs/reports/<shard>/receipts/`). Verify SHA-256 digest, star count, injection–recovery completeness, and error logs.
   - If a shard failed: log the exact error, quarantine any single corrupt TIC/KIC ID, and retry once. If **2 consecutive shards fail** with the same error, set `docs/status.json` `state: "blocked"` and stop dispatching until resolved.
3. **Enrich new survivors:** For any candidate clearing Stage 3 vetting (`FPP < 0.015`, `NFPP < 1e-3`, pixel centroid `< 3σ`), run live **ESA Gaia DR4 TAP** (`src/gaia_dr4.py`) + **NASA Exoplanet Archive** crossmatches and publish its diagnostic card.
4. **Score due predictions:** Check `predictions/active.json` against newly arrived TESS sectors; update `predictions/scoreboard.json` (`Hit` / `Alias Ruled Out` / `Pending`).
5. **Dispatch next bounded shard:** Pick the next `pending` shard in `shards/manifest.json` (~2,500–5,000 stars, ~40–50 min runtime on Homebox) and dispatch it.
6. **Commit & push hourly checkpoint:** Update `shards/manifest.json`, `RESEARCH_LEDGER.md` (newest entry at top), and `docs/status.json` (valid JSON, refreshed `observed_at` / `valid_until`). Optional `docs/status.json` fields that the live observatory dashboard (`docs/index.html`) lights up automatically: `control_recovery_pct` (0–100) and `plots` (`[{"title": "...", "src": "plots/...", "caption": "..."}]` for committed static `matplotlib` PNGs).

---

## 3. Hard Week-1 Go/No-Go Gate (Before Scaling to 24/7)

Before dispatching Phase 2 (`200+` shards), Phase 1 (`10,000` Kepler stars + `5` TESS sectors) MUST satisfy all three criteria:
- **≥90% blind recovery** of the frozen long-period control bench (`controls/benchmark_v1.json`).
- **Calibrated injection–recovery completeness & false-alarm curves** published with reproducible receipts.
- **≥10 vetted new candidates** committed to `predictions/active.json` with timestamped next-transit windows.

If recovery falls below **70%** or false alarms cannot be controlled, **STOP** and report the blocker to the owner.
