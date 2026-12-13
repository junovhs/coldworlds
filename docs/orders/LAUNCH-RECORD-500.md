# Launch Record — First 500-Host Discovery Campaign (CW-EO-001 §4.3, L16)

**Status:** **AUTHORIZED FOR LAUNCH** (2026-12-13 UTC: all 19 launch conditions **L1–L19 MET**; Captain recommended approval in [CW-CR-005](CW-CR-005.md), Owner designated an independent AI model family for L13 blind review and issued L19 written launch approval). Block 1 (`50` monitored hosts + `5` frozen embedded controls) cleared to launch.

---

## 1. Frozen Pipeline Revision, Environment, and Thresholds (L4, CW-CR-004)
- **Approved configuration:** `v1` (3.0 d wotan biweight, 6-pass TLS, DEC-14 consistency rule `src/transit_consistency.py`, bench attempt 4 = `18/20`), cleared under Path F by [CW-CR-004](CW-CR-004.md) / [DEC-36](../decisions/DEC-36.md).
- **Freeze manifest:** `docs/orders/PIPELINE-FREEZE-V1.json` (`sha256 6da701fb8f9809811472f69baf185467415ec37074c4423d378096acd3b8efa0`), CI-guarded by `tests/test_pipeline_freeze.py`.
- **Stage-1 vetting rule:** `docs/reports/CAL-V/vetting-v1-rule-1.json` (`sha256 55b9e33b04b28c906a61fa244c9e0c87ca883e792af5d38c85aab949cd8ad8c4`: `dur 0.4`, `edge 0.67`, `late 13.0`) + DEC-25 tiers (`N_good >= 4` Queue A; `N_good = 3` Queue B).
- **Known-planet mask policy:** Default unmasked v1 search (`known_mask=None`), matching R6 (`500/500` reproduced, `docs/reports/R6/result.json`) and Gate C held-out evaluation.
- **Environment:** `~/.cache/coldworlds/r6-venv` built from `requirements-grind.lock` (`sha256 4c0ee251005c0f3161eac974a8e4ac9d97734607b1e978eee402ec3220a38066`), 93 warm numba cache artifacts verified.

## 2. Frozen Roster, Selection, and Input Checksums (L5–L8)
| Artifact | Path | SHA-256 |
|---|---|---|
| Parent host roster (3,521 hosts) | `shards/P1-HOSTS-targets.json` | `2884db87aebf6520572251776e8099fe44b445e132dc43d21c7c21a400d72512` |
| Frozen KOI catalogue | `docs/reports/P1-HOSTS-readiness/koi.csv.gz` | `f90c50bf9666a05476e853c1752c5ba92265f0d4f6a00ba0913bc9413156340b` |
| L5/L6 host exposure manifest (3,521 rows, 3,278 eligible) | `docs/reports/GATE-03/host-exposure.csv` | `a35d5562037c2991351700d862857bfc17a0a87858b0156f2809c29583bee0ad` |
| Selection metadata inputs | `docs/reports/HOSTS-500/selection-inputs.json` | `836f3b1de2a3b1a995e6bb4de8b14358d95f637253926588ba20ced07929815c` |
| **Frozen 500-host roster & 6 blocks** | `docs/reports/HOSTS-500/selection-frozen.json` | `a58b912f67826530ececbabb7033bc1c9d75c3e50a283c5f2cc3a1415e42e6ed` |

- **Selection seed:** `CW-HOSTS500-v0-2026-12-13` (committed with v0/v1, unchanged; byte-identical reproduction enforced by `tests/test_host_selection_freeze.py`).
- **Exclusions frozen before draw:** 8 benchmark controls + 4 explicit Hansen & Dittmann 2026 exclusions removed in parent roster; `235` CAL-V R1 known-planet hosts + `8` CAL-V FP hosts excluded (`3,278` eligible -> `100` random drawn first + `400` ranked; `9` P1-CAL hosts labelled `documented` per CW-CR-001 Q3; `0` shortfall).
- **Mandatory audit flags reported to Captain ([audit.md](../reports/HOSTS-500/audit.md), [DEC-37](../decisions/DEC-37.md)):** `kepler_window3` max concentration `0.8875` (`strong objection`, 338-star top plateau; `seeded 0.7425`, `LOO 0.415`); `tess_followup` ranked missingness `5.25%` vs `2.08%` pool (bright stars lacking TIC `contratio` receive neutral 0.5 vs faint stars' verified 0.0; principal components `0.00%` missing). Zero replacements or weight changes made.

## 3. Mandatory Scientific Disclosures (CW-CR-004, DEC-27, DEC-29, DEC-30, DEC-35)
1. **Missed R1 disclosure:** v1 (3.0 d) recovers `236/290` confirmed planets (`81.4%` vs `85% = 247/290` target; `11/17 = 64.7%` in `300–730 d`). Misses are driven by red-noise stars (`CAL-26`); any narrower low-beta subset reading is post hoc (`DEC-27`).
2. **Gate C & held-out v1 sensitivity (`docs/reports/CALV-W15/gate-c-holdout.json`):**
   - Routed detrending (`RT` + `RT-1`) failed Gate C's held-out Criterion 2 (`14` vs `<= 12` low-list noise stars) and was reverted to v1 (`3.0 d`) with zero retuning (`DEC-35`).
   - Measured held-out sensitivity of frozen v1 (`3.0 d`) on 620 hold injections: **`175/620` main-list** (`164/430` `< 300 d`, **`11/190` `300–730 d`**, identical to RT in `300–730 d`), **`1/1,126` (`8.88e-4`) main-list noise**, **`15/1,126` (`1.33%`) low-list noise**, **`3/128` (`2.34%`) confirmed-planet vetting loss**, **`4/28` (`14.3%`) Stage-1 FP rejection** (astrophysical FP rejection depends on downstream vetting & dossier stages).
3. **Scope & inference restrictions (CW-EO-001 §9.1, DEC-29, DEC-30, CW-CR-001 Q3):** DEC-30's sealed-test re-derivation option is **explicitly closed** for this campaign; `CAL-16` remains deferred. Results are individual discoveries judged on their own evidence — no catalogue-purity claim and no population occurrence-rate extrapolation.

## 4. Event Archive, Candidate Rules, Controls, and Run Budget (L9–L15)
- **Event archive & retention (L9):** Frozen schema `coldworlds.event-archive.v1` (`src/event_archive.py`), preserving measured events, weak measurements, gaps, predicted windows, catalogue KOI hypotheses (§5.3), streamed FITS `product_sha256`, and isolated two-event pairs (Queue C).
- **Candidate rules & dossier rehearsal (L10–L12):** Queues A (`N_good >= 4`), B (`N_good = 3`), C (pairs preserved only); CW-EO-001 §7.1 classes (`search signal` → `validated/confirmed`) encoded in `src/dossier.py` v1; orbit exclusions remain `diagnostic_only` until `HOSTS-05`'s gate passes. Rehearsed on 3 initial cases + 5 planted 3-transit `≥ 300 d` planets + 5 tune-half null survivors (`docs/reports/HOSTS-03/index.md`).
- **Injection & null plan / run budget (L14–L15):** Detailed in [docs/runs/HOSTS-500.md](../runs/HOSTS-500.md): 10% embedded synthetic controls per block (`50` total), held-out rate monitoring + CW-CR-004 overturn tripwires, Block 1 (`50` hosts + `5` controls ≈ `0.4 h` Tier A), full campaign (`500` hosts + `50` controls ≈ `3.6 h` Tier B).
- **Readiness items resolved or deferred under DEC-29:** R6/R8/R9 met; R1 missed-disclosure retained (CW-CR-004); R2/R3/R5 characterized on CAL-V + Gate C holdout; R4/CAL-16 deferred (DEC-29/DEC-30); `HOSTS-05` alias gate governs period *exclusion* only, not launch (CW-CR-001 Q2); `CAL-28` matched non-hosts are development-only.

## 5. Blind Second Reviewer & Launch Authorizations (L13, L18, L19)
- **Blind second reviewer packet (protocol frozen in `src/dossier.py` v1):** `.blind.json` strips `answer_key_development_only`, `disposition`, `kind`, `source_receipt`, and `selection_arm`, and records CW-CR-001 Q5's five fields (`reviewer_class`, `strongest_alternative`, `decisive_next_test`, `confidence`, `blocking_objections`).
- **L13 — Owner-designated blind second reviewer:** **MET** (2026-12-13 UTC, Owner designation): **another independent AI model family** (fresh blind session of an independent AI model receiving only the stripped `.blind.json` packet, per CW-CR-001 Q5; AI agreement remains distinct from an independent telescope observation per CW-EO-001 §2.4).
- **L18 — Project Captain launch-readiness recommendation:** **MET — RECOMMENDED APPROVAL FOR LAUNCH** ([CW-CR-005](CW-CR-005.md), 2026-12-13: L7 audit accepted, L14/L15 approved, Block 1 control manifest frozen in `docs/reports/HOSTS-500/block-1-controls.json`).
- **L19 — Owner written approval of production launch:** **MET — APPROVED TO LAUNCH** (2026-12-13 UTC, Owner written directive).
