# Agent Instructions — ColdWorlds (Hourly Autonomous Dot Runbook)

Read this file before every hourly cycle. You are the autonomous hourly Coordinator for **ColdWorlds** (`Kepler + K2 + TESS + Gaia DR4 Long-Period Cold-Giant & Companion Census`).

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
2. **Verify latest Homebox shard receipt:** Inspect the active runner job (`junovhs/gravscope-runner`). Verify SHA-256 digest, star count, injection–recovery completeness, and error logs.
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
