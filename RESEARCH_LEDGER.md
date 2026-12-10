# ColdWorlds Research Ledger

## 2026-12-10 — First combined search on one TESS target (development)
- Ran the isolated-dip and periodic searches together on five sectors and 35,850 native-cadence measurements for one star. Four of six predicted windows had no data. No orbit or benchmark recovery is claimed. See [chart, methods, and receipt](docs/reports/PIPE-01/tess-combined-public.md).
- All 20 frozen planets are mapped to 16 archive targets. The blind benchmark and production survey counters remain unchanged.

## 2026-12-08 — Phase 0 Scaffold & Live Archive Verification
- Initialized `coldworlds` repository with hourly ChatGPT Dot runbook (`AGENTS.md`), shard manifest (`shards/manifest.json`), timestamped prediction ledger (`predictions/active.json`, `predictions/scoreboard.json`), and live status feed (`docs/status.json`).
- Verified live ESA Gaia DR4 TAP (`120` `gaiadr4.*` tables online at `https://gea.esac.esa.int/tap-server/tap/sync`) and live NASA Exoplanet Archive TAP (`6,476` confirmed planets in `pscomppars`).
- Built and verified frozen 20-star long-period cold-planet control bench (`controls/benchmark_v1.json`) and zero-bloat MAST/AWS Open Data streaming check (`src/stream_check.py`).
- Next: Phase 1 Week-1 Proof of Concept on Homebox (10,000 Kepler stars + injection–recovery + 5 TESS sectors).
