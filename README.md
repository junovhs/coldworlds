# ColdWorlds — Kepler + K2 + TESS + Gaia DR4 Long-Period Cold-Giant Census

**Scale `X` → Unlock `Y`:**
- **Scale `X`:** Pin down **500+ long-period (`P > 30–1,000+ d`) cold transiting worlds and hidden TTV companions** by stitching isolated single dips across 17 years of NASA light curves (`Kepler` 2009–2013, `K2` 2014–2018, `TESS` 2018–2026+) and combining them with **ESA Gaia DR4 astrometry** (released Dec 2, 2026) for true companion masses on bright/nearby hosts.
- **Unlock `Y`:** The first uniform, completeness-calibrated census of Solar-System-like cold giants and a JWST-ready target menu of cold transiting planets with **public, timestamped, self-verifying next-transit predictions**.

## Repository Map
- `AGENTS.md` — Mandatory hourly ChatGPT Dot runbook, anti-loop guardrails, and Go/No-Go gates.
- `RESEARCH_LEDGER.md` — Chronological hourly research ledger (newest at top).
- `docs/status.json` — Live machine-readable status feed.
- `controls/benchmark_v1.json` — Frozen 20-star known long-period cold-planet control bench (SHA-256 verified).
- `shards/manifest.json` — Deterministic Homebox compute shard queue (`pending` / `running` / `verified`).
- `predictions/active.json` & `predictions/scoreboard.json` — Timestamped next-transit predictions scored automatically as new TESS sectors drop.
- `src/gaia_dr4.py` — Live ESA Gaia DR4 TAP astrometry client.
- `src/controls.py` — NASA Exoplanet Archive control-bench builder & verifier.
- `src/stream_check.py` — Zero-bloat MAST / AWS Open Data light-curve streaming verifier.
