# HOSTS-500: First 500-Host Kepler Discovery Campaign (CW-EO-001 §4.4, L14/L15)

Tier: **A** for Block 1 (50 monitored hosts + 5 embedded controls, measured ~0.4 h at 16 workers); **B** for full 500-host campaign (6 blocks + 50 embedded controls, measured ~3.6 h at 16 workers).  
Status: **Ready for launch authorization** (awaits Captain L14/L18 sign-off on Q11 and Owner L13/L19 approval; **no production star searched**).  
Authority: [CW-EO-001](../orders/CW-EO-001.md) §§4.3–4.4, 10.1–10.2; [CW-CR-001](../orders/CW-CR-001.md); [CW-CR-002](../orders/CW-CR-002.md); [CW-CR-004](../orders/CW-CR-004.md); [LAUNCH-RECORD-500](../orders/LAUNCH-RECORD-500.md).

---

## 1. Purpose and Value
Execute ColdWorlds' first production discovery search on 500 frozen Kepler planet-host systems (`400` ranked + `100` random comparison arm, drawn first from `3,278` eligible hosts with committed seed `CW-HOSTS500-v0-2026-12-13`), searching for previously unreported long-period transiting companions (`30–730 d`, primary discovery band `300–730 d`) under the Captain-approved frozen **v1 (3.0 d)** configuration ([CW-CR-004](../orders/CW-CR-004.md), [PIPELINE-FREEZE-V1.json](../orders/PIPELINE-FREEZE-V1.json)).

## 2. Inputs (Frozen, Hashed)
- **Roster & Block Order:** `docs/reports/HOSTS-500/selection-frozen.json` (`sha256 a58b912f67826530ececbabb7033bc1c9d75c3e50a283c5f2cc3a1415e42e6ed`), 6 blocks in seeded order:
  - **Block 1 (monitored):** 50 hosts (`40` ranked + `10` random) + 5 embedded recovery controls.
  - **Blocks 2–5:** 100 hosts each (`80` ranked + `20` random) + 10 embedded recovery controls each.
  - **Block 6:** 50 hosts (`40` ranked + `10` random) + 5 embedded recovery controls.
- **Frozen Pipeline (L4):** `docs/orders/PIPELINE-FREEZE-V1.json` (`sha256 6da701fb...`):
  - Search: `v1` 3.0 d wotan biweight, 6-pass TLS, DEC-14 consistency rule (`src/control_bench.py`, bench attempt 4 = `18/20`, R6 = `500/500` reproduced).
  - Stage-1 vetting: `docs/reports/CAL-V/vetting-v1-rule-1.json` (`sha256 55b9e33b...`: `dur 0.4`, `edge 0.67`, `late 13.0`) + DEC-25 tiers (`N_good >= 4` Queue A; `N_good = 3` Queue B; two-event pairs Queue C).
  - Environment: `~/.cache/coldworlds/r6-venv` (`requirements-grind.lock`, `sha256 4c0ee251...`, 93 warm numba cache files). Pre-launch check: `python -m src.pipeline_freeze verify docs/orders/PIPELINE-FREEZE-V1.json --check-env` must exit 0.

## 3. Per-Block Recovery Controls & Null Plan (L14)
- **Embedded recovery controls (10% per block, 50 total):** Each block embeds `0.10 × N_block` synthetic long-period injections (`5` in Block 1, `10` in Blocks 2–5, `5` in Block 6) drawn from the same block's hosts (separate `inject` jobs — never altering the real host light curve). Controls are scored automatically at each block's `DONE` seal.
  - **Control calibration disclosure (CW-CR-006 / CW-CR-007 / CW-CR-008):** Block 1 used `plan_injection`'s white-noise bin-scatter scaling (`3/5` recovered, halted and diagnosed in `block-1-report.md`). Per CW-CR-006, **Blocks 2–3 used red-noise-calibrated liveness controls** (`docs/reports/HOSTS-500/blocks-2-6-controls.json`), computing depths from Kepler DR25 12-hour RMS CDPP (`rrmscdpp12p0`) targeting red-noise MES = 18; Block 2 scored `7/10` (`7/7` unlocked, `3` locked by 6-pass `31–36 d` inner signals). Per CW-CR-007, **Block 3 added `--known-mask controls/novelty/catalog.json` on synthetic `inject` liveness jobs only** (`0/10` locked, `7/10` recovered; `3` shallow `274–756 ppm` controls stopped at `SDE 8.9–10.9` because DR25 `rrmscdpp12p0` is ~2× quieter than wotan 3.0 d on active stars). Per CW-CR-008, **Blocks 4–6 use unambiguous `2,000 ppm` (`R_p/R_* ≈ 0.045`) masked liveness controls** (`docs/reports/HOSTS-500/blocks-4-6-controls.json`, `sha256 9a41ab66eff6bb1ba78a3be12955388c5ad147b4b579cfba42d92b078693a3fd`, with `300–730 d` represented in every block: `4/10`, `4/10`, `2/5`) while production `plain` searches remain 100% untouched frozen v1. **Liveness ≠ completeness:** liveness-control recovery tests pipeline health only and is never reported as survey completeness (survey sensitivity remains Gate C's held-out v1 curve: `175/620` main-list, `11/190` at `300–730 d`).
  - **Control pass bar (CW-CR-004/006 overturn guard):** ≥ 80% of embedded controls recovered at search stage per block (`≥ 4/5` in Blocks 1 & 6, `≥ 8/10` in Blocks 2–5). Failure halts progression to the next block for diagnosis.
- **Null handling (DEC-29 / CW-EO-001 §9.3):** Production blocks do **not** run matched non-host null campaigns (`CAL-28` is development-only per CW-CR-001 Q2). Instead, each block's Queue A and Queue B survivor rates are monitored against v1's held-out Gate C expectations (`~0.09%` Queue A = `0.04` expected in 50 hosts; `~1.33%` Queue B = `0.67` expected in 50 hosts). A host-specific artifact surge materially exceeding held-out expectations (e.g., ≥ 3 unexplained Queue A or ≥ 6 unexplained Queue B signals in Block 1) triggers an immediate halt and investigation before Block 2 (CW-CR-004 overturn condition).

## 4. Outputs and Consumers
- Receipts: `docs/reports/HOSTS-500/block-<k>/plain/<KIC>.json` and `.../inject/<KIC>.json`, sealed by `src.calv_completion` (`DONE` with SHA-256 digests).
- Event archive: every searched host archived under frozen schema `coldworlds.event-archive.v1` (`src/event_archive.py` with `--measure --hash-products --koi-ephem controls/ephemeris/koi-ephem.json`).
- Dossiers: every novel Queue A and Queue B survivor gets a full v1 dossier (`src/dossier.py --pixels`) and stripped blind-reviewer packet (`.blind.json`) before any candidate claim.
- Block report (CW-EO-001 §10.2): emitted after every block with completion rate, failure/quarantine list, control recovery count, Queue A/B/C counts (total and by arm, without arm-driven revision), artifact/overturn check, and wall time.

## 5. Measured Cost & Pilot Basis
- **Measured per-star wall time (CAL-V, 16 workers, identical v1 3.0 d `plain` code):** median `381 s` (`6.35 min`), `0` failures in `3,766` CAL-V jobs and `500/500` R6 jobs.
- **Block 1 (50 hosts + 5 controls = 55 jobs at 16 workers):** `55 × 381 / 16 ≈ 22 min` (`0.37 h`, **Tier A**).
- **Full 500-host campaign (550 jobs across 6 blocks at 16 workers):** `550 × 381 / 16 ≈ 3.6 h` (**Tier B**).
- **Smoke stage:** First 4 hosts of Block 1 run alone before releasing the remaining 46 hosts + 5 controls; must exit 0 with 4/4 valid receipts and 0 tracebacks.

## 6. Resources, Failure Handling, and Tripwires
- **Resources:** 16 workers, 1 thread each (`OMP_NUM_THREADS=1`, `NUMBA_NUM_THREADS=1`), streaming from AWS Open Data S3 (no FITS retained on disk). Detached with `setsid nohup`. Output strictly under `/home/juno/coldworlds/docs/reports/HOSTS-500/` (never inside `.ishoo/worktrees/`).
- **Failure handling:** Relaunch skips completed receipts; transient S3/HTTP errors follow DEC-16 (archive `HALT.json`, relaunch once); 2 failures on the same KIC -> quarantine and log (no discretionary replacement, CW-EO-001 §4.2).
- **Tripwires:** 1 h per-job timeout; halt Block 1 if wall time > 1.5 h, failure rate > 2%, control recovery < 4/5, or artifact surge exceeds CW-CR-004 expectations. Block 2 does not start until Block 1's §10.2 report is verified.
