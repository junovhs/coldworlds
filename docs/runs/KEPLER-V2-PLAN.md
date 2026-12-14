# Kepler `v2` Design, Calibration Plan & Post-`HOSTS-500` Yield Comparison

**Status:** Draft for Captain and independent Claude Science review (per [CW-CR-011](../orders/CW-CR-011.md) §2.2). **No Tier B/C `v2` calibration run and no production `v2` or Queue C search is authorized here.**  
**Date:** 2026-12-14 UTC  
**Authority:** [CW-EO-001](../orders/CW-EO-001.md) §§1.3, 5.2–5.3, 10.1 and A.5; [CW-CR-007](../orders/CW-CR-007.md); [CW-CR-011](../orders/CW-CR-011.md).

---

## 1. Context After `HOSTS-500` (`0 / 500`) and Campaign 2 Halt

1. **`HOSTS-500` closed cleanly as a verified zero-discovery campaign** (`500/500` hosts, `0` failures, `482` known KOIs recovered, `228` Queue C two-event pairs archived; all 3 Tier 1 periodic signals eliminated by raw `SAP_FLUX` / `SAP_QUALITY == 0` / gap-edge checks in [tier1-followup.md](../reports/HOSTS-500/tier1-followup.md)).
2. **Campaign 2 (Gaia DR4 + photometry) halted** for photometric scaling on Science Kill Rule 2 window washout (`97–100%` of conjunction windows `> 60 d`, median `484–651 d`, [pilot-2a.md](../reports/CAMPAIGN-2/pilot-2a.md)). Gaia DR4 stays our downstream dossier filter.
3. **Dossier v1.2 is now landed** (`src/dossier.py`), automating the 3 forensic checks (`SAP_QUALITY == 0`, raw `SAP` vs `PDCSAP`, `gap_d > 0.5 d`) and killing `3 / 3` `HOSTS-500` Tier 1 false alarms automatically while preserving known confirmed long-period planets.
4. **Key `HOSTS-500` diagnostic finding (CW-CR-007):** **`60 / 500` (`12.0%`)** of production hosts exhausted all 6 TLS passes on inner KOIs or recurring `< 50 d` variability and **never reached the `300–730 d` band** (`50 / 500 = 10.0%` spent all 6 passes strictly `< 50 d`).

---

## 2. Proposed Kepler `v2` Upgrades & Lean Validation Gate (Track A)

### 2.1 Search & Vetting Changes (`v1` → `v2`)
1. **Known-KOI masking (`--known-mask controls/novelty/catalog.json`):** Already implemented and tested in `src/calib_campaign.py` (used on Blocks 3–6 liveness controls with `0/35` KOI lockups). Masks confirmed/candidate inner KOIs *before* Pass 1 so they cannot consume search passes.
2. **Recurring-variability stop rule:** If two consecutive TLS passes return the same period ($\pm 1\%$) below `50 d` (unmasked stellar rotation / spot modulation), mask a wider `2×` harmonic window once or stop repeating that period rather than burning passes 3–6.
3. **Where strict `SAP_QUALITY == 0` and gap-edge masking belong:**
   - **Vetting / dossier stage (already in dossier v1.2):** Keeps the TLS search light curve clean and avoids introducing artificial gaps that create new window-edge artifacts inside `wotan`.
   - **Optional search-stage hygiene:** Mask cadences within `0.5 d` of `> 0.5 d` data gaps *only* when scoring individual transit windows (preventing gap-edge thermal ramps from entering Queue B in the first place), rather than altering `wotan` detrending.

### 2.2 Lean `v2` Validation Gate (Tier B, ~2.5 h total before any production `v2` run)
Per CW-EO-001 §10.1 and AGENTS.md §1.3, `v2` must pass three frozen gates before replacing `v1`:
1. **Blind control bench (`controls/benchmark_v1.json`):** Fresh blind run must score **`>= 18 / 20`** (matching or beating `v1` attempt 4).
2. **Masked `R1` recovery check:** Re-measure on the `290` confirmed-KOI host set (masking *other* known KOIs, not the target KOI) to verify `300–730 d` recovery is **`>= 11 / 17`** and overall recovery improves over `v1`'s `236 / 290` (`81.4%`).
3. **Bounded paired null check:** Run `v2` on `256` paired held-out null curves (128 reflected + 128 scrambled) + dossier v1.2 forensics to verify Queue A noise stays `<= 0.2%` and Queue B noise drops below `v1`'s `1.33%`.

---

## 3. Honest Post-`HOSTS-500` Yield-per-Effort Comparison (CW-EO-001 A.5)

With `HOSTS-500` yielding **`0` new 3-transit planets across `440` unlocked hosts** (95% Poisson upper bound on per-star discovery rate under `v1`: **`3.0 / 440 = 0.68%`** per host), we must compare two competing Kepler paths honestly before spending Tier B/C compute:

| Dimension | **Track A: Masked `v2` 3-Transit Expansion** (`60` locked + next `500–1,000` hosts) | **Track B: Preregistered Queue C Two-Event Pairing** (`228` archived `HOSTS-500` pairs first, then scale) |
|---|---|---|
| **Physical discovery space** | `P = 30–730 d` (`>= 3` transits). Heavily mined by NASA DR25 + Wang+2015 / Foreman-Mackey+2016 / Kawahara & Masuda 2019; main untapped niche is the `12%` inner-locked hosts + shallow/multi-host outer planets. | **`P = 480–1,460 d` (2 transits, duotransits).** Physically **impossible** to find with any `>= 3`-transit periodic search for `P > 730 d`, and `2–3×` higher geometric coverage at `480–730 d`. Much less thoroughly mined on faint/multi-planet Kepler hosts. |
| **Compute cost to first test** | **~2.5 h** `v2` validation gate + **~3.8–7.0 h** production search (`560–1,060` hosts) = **~6–9.5 h** (Tier B/C). | **~20 min (Tier A)** to run dossier v1.2 forensics + depth/duration matching on the **`228` already-archived `HOSTS-500` Queue C pairs** + paired `CAL-V` null pairs (zero new search compute!). |
| **False-alarm risk** | Low and already calibrated (`~0.09%` Queue A; `< 0.5%` Queue B after dossier v1.2 forensics). | **Higher without strict controls:** 2-event coincidences have a much higher chance-alignment rate than 3-event signals, requiring strict `SAP_QUALITY == 0`, raw-SAP agreement, `gap_d > 0.5 d`, depth/duration match ($\Delta \delta / \sigma < 3$, $\Delta T_{14} / T_{14} < 0.25$), and a calibrated reflected/scrambled Queue C null (DEC-15 analog). |
| **Expected yield (honest)** | **~0–2** new 3-transit candidates per `500–1,000` hosts (high risk of another clean `0` if unreported 3-transit rate is `< 0.1%`). | **~1–3** genuine 2-transit candidates across `500–1,500` hosts *if* the Queue C false-alarm rate can be held to `< 1–2%` per star after v1.2 forensics + Gaia DR4. |
| **Follow-up / confirmation** | Period is uniquely known (`>= 3` transits), enabling exact next-transit predictions. | Period has discrete integer aliases $P_n = \Delta t / n$ (resolved by `HOSTS-05` / `HOSTS-23` alias engine + archival TESS + stellar density). |

**Execution Lead Recommendation:** Run **Track B's Tier A Queue C Pilot first** (~20 min on the already-frozen `228` `HOSTS-500` Queue C pairs + `CAL-V` null Queue C pairs using dossier v1.2 forensics) *before* committing ~6–9.5 hours of Tier B/C compute to Track A (`v2` 3-transit expansion). If Track B controls false alarms cleanly and surfaces real clean 2-dip candidates, it opens the much less mined `P = 480–1,460 d` regime; if Queue C false alarms remain too high, we have an empirical basis to invest in Track A (`v2` masked 3-transit) instead.

---

## 4. Science Review Question (Paste-Ready for Claude Science)

> **Goal:** Decide the highest yield-per-effort next step for ColdWorlds' Kepler planet-host search after our first 500-host 3-transit search (`HOSTS-500`, frozen `v1`) closed cleanly with **0 new 3-transit discoveries** (`440` unlocked hosts searched in `300–730 d`, `60/500 = 12.0%` locked out of `300–730 d` by 6-pass inner KOIs/variability, `228` Queue C two-event pairs archived, and Campaign 2 Gaia DR4 + TESS halted on Kill Rule 2 window washout).  
> **Two Options Under Consideration:**  
> - **Track A (Kepler `v2` 3-transit):** Add `--known-mask` + recurring-variability stop rule (unlocking the `12%` locked hosts) + automated dossier v1.2 forensics (`SAP_QUALITY == 0`, raw `SAP` vs `PDCSAP`, `gap_d > 0.5 d`), validate on `benchmark_v1` + masked `R1` + `256` nulls (~2.5 h), and search the `60` locked + next `500–1,000` eligible Kepler hosts (~4–7 h).  
> - **Track B (Preregistered Queue C Two-Event Pairing):** Mine our `228` already-archived `HOSTS-500` Queue C pairs (and later the remaining `2,778` hosts) for `P = 480–1,460 d` duotransits (which `>= 3`-transit searches physically miss), gated by dossier v1.2 forensics, depth/duration matching, Gaia DR4 NSS, and a calibrated reflected/scrambled Queue C null.  
> **Questions for Science:**  
> 1. Given `0 / 440` new 3-transit discoveries in `HOSTS-500`, what is the realistic remaining unreported yield of Track A (3-transit Kepler hosts) vs. Track B (2-transit duotransits on Kepler hosts) — and which has better discovery yield per unit effort?  
> 2. For Track B (Queue C duotransits), what exact minimum dip-matching, null-control (reflected/scrambled), and stellar-density/duration gates are required to keep false alarms manageable without killing real long-period planets?  
> 3. For Track A (`v2`), is masking `0.5 d` around data gaps better done at vetting/dossier stage (our current v1.2 design) or inside the search itself, and is our lean `v2` gate (`benchmark_v1` `>= 18/20`, masked `R1`, `256` paired nulls) sufficient?  
> 4. What pilot result on either track should tell us to stop Kepler host searches altogether and pivot to a different dataset (e.g., K2 or TESS multi-sector)?


---

## 5. Independent Science Review Answer (Fresh Read-Only Subagent, 2026-12-14 UTC)

*Provenance disclosure (CW-EO-001 §2.4): Conducted by a fresh, read-only Science Reviewer subagent (`Model: pro`) per Owner directive on 2026-12-14.*

**Executive Verdict:** Do **not** authorize Track A's ~6–9.5 h `v2` compute yet. Run **Track B's Tier A pilot first**, after fixing three verified defects: (1) `queue-c-frozen.json` contains only TLS `n_transits_min=2` (`P <= 1,000 d`) peaks, omits `Nuance` (`segments[*]["events"]`) pairs up to `1,460 d`, and stores residual flux (`~999,700 ppm`) instead of transit depth `(1 - depth)*1e6`; (2) the `228` TLS pairs cluster at synchronous Kepler gap/quarter-edge epochs (`132, 184, 232, 442, 504, 568, 630, 907, 1127, 1183, 1232, 1274, 1306, 1337, 1405, 1472, 1559`); and (3) `dossier.py` v1.2's `forensics_check` does not invert `SAP` for `reflect` or map `scramble` epochs via `to_original_times`, which would falsely give `0%` null leakage.

1. **Yield & Effort:** `HOSTS-500` ranked stars were cherry-picked quietest/brightest (`cdpp = 37.7 vs 96.5 ppm`, `0/351` ranked, `0/440` unlocked). `CAL-30` showed `--known-mask` was net neutral (`236 → 237/290`) and net negative at `P >= 100 d`. Track A realistic yield: `~0.1–0.7` planets in `560–1,060` hosts (`~0.02–0.08` planets/compute-hr). Track B realistic yield: `~0.1–0.6` planets in `HOSTS-500` (`~1–3` across `3,278` hosts if `Nuance` `480–1,460 d` pairs are included) at zero new search CPU (~30–45 min Tier A), conditional on `<= 1–2%` per-star false alarms.
2. **Track B Gates & Nulls:** Require `2/2` dips passing KOI/TCE/EB ephemeris non-collision, strict `SAP_QUALITY == 0` (`n_clean_in >= max(5, 0.5*T14/0.020434)`, `qflag_frac <= 0.35`), `gap_d > 0.5 d`, raw `SAP`/`PDCSAP` (`PDCSAP SNR >= 4.5–5.0`, `SAP SNR >= 3.0`, `0.25 <= |d_SAP/d_PDC| <= 3.0`), Skye cross-host coincidence veto (`>= 3` stars within `±0.5 d`), undiluted red-noise depth match (`<= 3σ`, 10% floor), trapezoid duration match (`ratio <= 1.6`, `<= 3σ`), host-scaled stellar-density duration bounds (`0.35×` to `1.6×/2.2× T14_circ`), `R_p,lo <= 2.0 R_Jup`, and Gaia DR4 check. Calibrate against `>= 500–1,000` `CAL-V` `reflect` + `scramble_years` nulls (`<= 1.0%` target, `<= 2.0%` kill), `CAL-V` 2-transit `MES >= 10` injections (`>= 75%` retention), and real `HOSTS-500` `(+,-)` polarity-mismatch controls.
3. **Track A Gap Masking & Gate:** Keep `0.5 d` gap-edge masking at vetting/dossier stage (not inside search). If `v2` is ever built, replace `< 50 d` repeat masking with raising `period_min = 50.0` on remaining passes, and validate on `620` paired `CAL-V` hold injections + `1,126` `CAL-V` hold nulls (not `256`).
4. **Stop/Kill Rules & Pivot:** Track B kills: B1 (`null > 2.0%` or `(+,-) >= 50%` of `(+,+)`), B2 (`> 25%` loss of `CAL-V` 2-transit injections), B3 (`0` novel survivors in `HOSTS-500`). Master stop: if Track B `HOSTS-500` (and optional `60`-host `v2` unlock) yields `0`, halt Kepler host searches and pivot to **TESS multi-year separated-sector duotransits** (North CVZ / Cycles 2+4+6+8 bright stars `Tmag < 12`, not `K2`).
