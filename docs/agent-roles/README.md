# ColdWorlds Multi-Agent Role Prompts

This folder contains the standalone, portable system prompts for ColdWorlds' three-role scientific governance architecture under [CW-EO-001](../orders/CW-EO-001.md) and [CW-EO-002](../orders/CW-EO-002.md). Any new agent platform (at work, on Homebox, or across different model families) can spin up these three roles directly from `origin/main` with zero lost context.

## The Three Roles

| Role | Access | Prompt File | Responsibility |
|---|---|---|---|
| **Execution Lead** | Read + Write + Compute | [execution-lead.md](execution-lead.md) | Owns code, data runs, calibration, dossiers, Ishoo landings, and website updates. Updates `docs/status.json` & `RESEARCH_LEDGER.md` **before** launching runs. |
| **Project Captain** | **Read-Only** (fresh context) | [project-captain.md](project-captain.md) | Sets strategy, verifies compliance with `CW-EO-001`, and issues binding rulings (`docs/orders/CW-CR-NNN.md`) with explicit scope, kill rules, and overturn conditions. |
| **Independent Science Reviewer** | **Read-Only** (fresh context) | [science-reviewer.md](science-reviewer.md) | Skeptical astrophysics auditor. Inspects code, receipts, and plans directly to catch statistical loopholes, null-control bugs, selection bias, and low-yield compute before time is risked. |

*(The **Owner** remains final authority for public `"planet candidate"` announcements, external submissions, and strategic overrides; per Owner's 2026-12-14 directive, internal Captain and Science reviews may be delegated to fresh, read-only subagents with provenance disclosed per `CW-EO-001 §2.4`.)*

## How to Pick Up From `origin/main`

1. **Pull latest `main`:** `git fetch origin main && git checkout main && git pull`
2. **Read current state (3 files):**
   - [RESEARCH_LEDGER.md](../../RESEARCH_LEDGER.md) (top 3 entries = exact live state)
   - [docs/runs/CAPTAIN-QUEUE.md](../runs/CAPTAIN-QUEUE.md) (top entry = open question or latest ruling)
   - Latest ruling in `docs/orders/CW-CR-*.md` (currently [CW-CR-012.md](../orders/CW-CR-012.md))
3. **Wire the loop:**
   - Give the **Execution Lead** agent [execution-lead.md](execution-lead.md) and write/shell access in `/home/juno/coldworlds` (or your clone).
   - Whenever a new initiative, Tier B/C/D run, or go/no-go gate arises, the Execution Lead spawns (or calls) a **fresh, read-only** [science-reviewer.md](science-reviewer.md) agent first, then passes the plan + Science review to a **fresh, read-only** [project-captain.md](project-captain.md) agent to issue the next `CW-CR-NNN` ruling.
   - Only interrupt the Owner for real results, major strategic pivots, or approving a public planet-candidate announcement.

## Key Environment & Invariant Paths
- **Frozen `v1` pipeline lock:** [docs/orders/PIPELINE-FREEZE-V1.json](../orders/PIPELINE-FREEZE-V1.json) (verify with `python -m src.pipeline_freeze verify docs/orders/PIPELINE-FREEZE-V1.json --check-env`; never alter frozen `v1` files mid-campaign).
- **Public live dashboard:** `https://coldworlds.strangesystems.dev` (reads `docs/status.json`, `RESEARCH_LEDGER.md`, and Cloudflare KV via `python -m src.live_feed publish`).
- **Gaia DR4 live access:** ESA TAP (`https://gea.esac.esa.int/tap-server/tap/sync`) OR ESA's official static VOParquet CDN (`https://cdn.gea.esac.esa.int/Gaia/gdr4/Non-single_stars/`, 100% live even during TAP outages).
