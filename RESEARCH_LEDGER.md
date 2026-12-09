# ColdWorlds Research Ledger

## 2026-12-08 — Phase 0 Scaffold & Live Archive Verification
- Initialized `coldworlds` repository with hourly ChatGPT Dot runbook (`AGENTS.md`), shard manifest (`shards/manifest.json`), timestamped prediction ledger (`predictions/active.json`, `predictions/scoreboard.json`), and live status feed (`docs/status.json`).
- Verified live ESA Gaia DR4 TAP (`120` `gaiadr4.*` tables online at `https://gea.esac.esa.int/tap-server/tap/sync`) and live NASA Exoplanet Archive TAP (`6,476` confirmed planets in `pscomppars`).
- Built and verified frozen 20-star long-period cold-planet control bench (`controls/benchmark_v1.json`) and zero-bloat MAST/AWS Open Data streaming check (`src/stream_check.py`).
- Next: Phase 1 Week-1 Proof of Concept on Homebox (10,000 Kepler stars + injection–recovery + 5 TESS sectors).
