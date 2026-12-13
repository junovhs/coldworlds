# ColdWorlds — Kepler + K2 + TESS + Gaia DR4 Long-Period Cold-Giant Census

**First milestone (2026-12-12, DEC-28):** discover and independently substantiate **one previously unreported long-period transiting planet around a known Kepler planetary system**, with a reproducible evidence package and a prospective, checkable prediction of its next transit. One real, well-documented discovery comes before any catalogue.

**Long-term aspiration:** a uniform, completeness-calibrated census of long-period (`P > 30–1,000+ d`) cold transiting worlds and hidden TTV companions, stitching isolated dips across `Kepler`, `K2` and `TESS` light curves and adding **ESA Gaia DR4 astrometry** for companion masses on bright, nearby hosts, plus a JWST-ready menu of cold transiting planets with **public, timestamped next-transit predictions**. The earlier "500+ worlds" figure is an aspiration, not a forecast: the measured planning estimate for the first search (3,521 Kepler planet hosts) is 2–4 new planets.

**Live dashboard:** https://coldworlds.strangesystems.dev

## How the project runs ([CW-EO-001](docs/orders/CW-EO-001.md), adopted 2026-12-13; DEC-31)
**Founding strategic directive: [Executive Order CW-EO-001, "The first discovery"](docs/orders/CW-EO-001.md)** (supplemented by [CW-EO-002](docs/orders/CW-EO-002.md), Gaia DR4 dossier integration & Campaign 2 scoping). It governs strategy and roles; owner directives prevail; registered experiments keep their original rules.
- **The owner** holds final authority over mission, resources, appointments and release.
- **The Project Captain** (ChatGPT) sets priorities, resolves conflicts, commissions tests, reviews evidence and signs off tier C runs. Its rulings go in `docs/runs/CAPTAIN-QUEUE.md`.
- **The Execution Lead** (Claude) runs the work: live runs, implementation, recovery, tests, provenance and handovers, following `CLAUDE.md` and the working runbook `docs/runs/CAPTAIN-AUTOPILOT.md`.
- **Claude Science** (or an owner-designated substitute) independently reviews new initiatives and tier C/D runs.
- **The Dot** (hourly) is stood down until the owner lifts that order; `AGENTS.md` is its runbook. (Before 2026-12-13 Claude held the captain role; older records use that name.)

## Repository Map
- `docs/orders/`: **CW-EO-001** (the governing order, its PDF, adoption record, launch conditions, review reconciliation and evidence).
- `AGENTS.md`: the Dot's hourly runbook, standing orders (§0) and the Phase 1 plan (§3).
- `CLAUDE.md`: the Execution Lead's role and routine (imports `AGENTS.md`).
- `docs/runs/README.md`: run-readiness tiers, checklist, tripwires and escalation (DEC-08). `docs/runs/CAPTAIN-QUEUE.md` holds decisions and conflicts for the Project Captain.
- `docs/decisions/`: decision records, indexed in [`docs/decisions/INDEX.md`](docs/decisions/INDEX.md). `docs/rules/`: active rules by area.
- `RESEARCH_LEDGER.md`: chronological research ledger (newest at top).
- `docs/status.json`: live machine-readable status feed for the dashboard.
- `controls/benchmark_v1.json`: frozen 20-planet blind control bench (SHA-256 verified). Results and every scored attempt are in `docs/reports/P1-CTRL-01/` (DEC-10).
- `shards/`: `manifest.json` run queue plus ID-only star lists.
- `predictions/active.json` & `predictions/scoreboard.json`: timestamped next-transit predictions, scored as new TESS sectors arrive.
- `src/control_bench.py`: blind bench search (seals receipts) and scorer. `src/shard_run.py`: resumable shard runner with readiness guard and tripwires. `src/pilot_check.py`: pre-registered go/no-go for pilots. `src/injection.py`: deterministic 5% synthetic planets. `src/isolated_dips.py` / `src/blind_search.py`: Nuance single-dip and Wotan+TLS periodic search. `src/kepler_stream.py`, `src/tess_stream.py`, `src/archive_stream.py`: disk-lean AWS Open Data streaming.
- `src/gaia_dr4.py`: live ESA Gaia DR4 TAP client. `src/controls.py`: control-bench builder and verifier.
- `site/`: Astro source of the public site (Node 24): front page, lab notebook and circulars, built from `docs/status.json`, the scored bench file, `controls/benchmark_v1.json` and `RESEARCH_LEDGER.md` (DEC-12). `npm --prefix site run build` publishes it to `docs/`, which Cloudflare serves via `scripts/deploy-site.sh` on a 10-minute timer (DEC-11). `scripts/site-worker.js` also serves `/live.json`, the live run feed that `src/live_feed.py` publishes every 2 minutes (SITE-04).
- `docs/reports/`: per-run reports and receipts. `docs/reports/STRATEGY-01/` holds the yield review behind the Phase 1 rewrite.
