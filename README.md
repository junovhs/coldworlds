# ColdWorlds — Kepler + K2 + TESS + Gaia DR4 Long-Period Cold-Giant Census

**First milestone (2026-12-12, DEC-28):** discover and independently substantiate **one previously unreported long-period transiting planet around a known Kepler planetary system**, with a reproducible evidence package and a prospective, checkable prediction of its next transit. One real, well-documented discovery comes before any catalogue.

**Long-term aspiration:** a uniform, completeness-calibrated census of long-period (`P > 30–1,000+ d`) cold transiting worlds and hidden TTV companions, stitching isolated dips across `Kepler`, `K2` and `TESS` light curves and adding **ESA Gaia DR4 astrometry** for companion masses on bright, nearby hosts, plus a JWST-ready menu of cold transiting planets with **public, timestamped next-transit predictions**. The earlier "500+ worlds" figure is an aspiration, not a forecast: the measured planning estimate for the first search (3,521 Kepler planet hosts) is 2–4 new planets.

**Live dashboard:** https://coldworlds.strangesystems.dev

## How the project runs (DEC-09)
- **The Dot** (ChatGPT, hourly) grinds, following `AGENTS.md`.
- **The captain** (Claude) reviews once or twice a day with the owner, following `CLAUDE.md`.
- **Claude Science** vets every big initiative before compute is spent.

## Repository Map
- `AGENTS.md`: the Dot's hourly runbook, the captain's standing orders (§0), and the Phase 1 plan and gate (§3, rewritten 2026-12-10, DEC-07).
- `CLAUDE.md`: the captain's role and review routine (imports `AGENTS.md`).
- `docs/runs/README.md`: run-readiness tiers, checklist, tripwires and escalation (DEC-08). `docs/runs/CAPTAIN-QUEUE.md` holds the Dot's questions for the captain.
- `docs/decisions/`: decision records DEC-01 to DEC-11. `docs/rules/`: active rules by area.
- `RESEARCH_LEDGER.md`: chronological research ledger (newest at top).
- `docs/status.json`: live machine-readable status feed for the dashboard.
- `controls/benchmark_v1.json`: frozen 20-planet blind control bench (SHA-256 verified). Results and every scored attempt are in `docs/reports/P1-CTRL-01/` (DEC-10).
- `shards/`: `manifest.json` run queue plus ID-only star lists.
- `predictions/active.json` & `predictions/scoreboard.json`: timestamped next-transit predictions, scored as new TESS sectors arrive.
- `src/control_bench.py`: blind bench search (seals receipts) and scorer. `src/shard_run.py`: resumable shard runner with readiness guard and tripwires. `src/pilot_check.py`: pre-registered go/no-go for pilots. `src/injection.py`: deterministic 5% synthetic planets. `src/isolated_dips.py` / `src/blind_search.py`: Nuance single-dip and Wotan+TLS periodic search. `src/kepler_stream.py`, `src/tess_stream.py`, `src/archive_stream.py`: disk-lean AWS Open Data streaming.
- `src/gaia_dr4.py`: live ESA Gaia DR4 TAP client. `src/controls.py`: control-bench builder and verifier.
- `site/`: Astro source of the public site (Node 24): front page, lab notebook and circulars, built from `docs/status.json`, the scored bench file, `controls/benchmark_v1.json` and `RESEARCH_LEDGER.md` (DEC-12). `npm --prefix site run build` publishes it to `docs/`, which Cloudflare serves via `scripts/deploy-site.sh` on a 10-minute timer (DEC-11). `scripts/site-worker.js` also serves `/live.json`, the live run feed that `src/live_feed.py` publishes every 2 minutes (SITE-04).
- `docs/reports/`: per-run reports and receipts. `docs/reports/STRATEGY-01/` holds the yield review behind the Phase 1 rewrite.
