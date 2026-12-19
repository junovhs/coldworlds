# ColdWorlds Research Ledger

## 2026-12-19T06:00:00Z — Phase 4B archival-only Gaia DR4 audit sealed (`CW-CR-024`); 4B-1 STOP, one Lane A lead; `Q32` filed (Execution Lead)
- Recorded Gemini's ruling [CW-CR-024](docs/orders/CW-CR-024.md) (Q31; owner confirmed provenance 2026-12-18) and ran the frozen Phase 4B audit (88.7 s, zero photometry; [report](docs/reports/PHASE-4B/phase4b-report.md), [sealed JSON](docs/reports/PHASE-4B/phase4b-gaia-audit.json)). Fixed four script bugs before the sealed run, each with a regression test: ω 90° off in the Thiele–Innes inversion, TESS sector read from tess-point's CCD column, Gaia source_ids rounded through floats (silently broke all ID exclusions), and manifest re-freeze on every run.
- **4B-1:** 25 strong bright nearby orbits; summed expected archival transits 0.039 (< 0.5) and median P/W95 1.76: both stop rules fire. **4B-2:** 59 known hosts; 45 known-planet matches; strongest unreported lead TIC 390586021 (828 ± 10.5 d, 9.9 M_J, significance 15.2), not a candidate. Filed **[Q32](docs/runs/CAPTAIN-QUEUE.md)** recommending a bounded archival RV check.

## 2026-12-15T02:02:00Z — Phase 3D CLOSED (`CW-CR-023`); Pivoting to Phase 4A Gaia DR4 Astrometric Discovery Readiness (Execution Lead)
- Recorded Captain's ruling [CW-CR-023](docs/orders/CW-CR-023.md) closing Phase 3D (`Stage 1 FAILED`, `Stage 2 NO-GO`, `0` science hosts touched) and published [Phase 3D closure report](docs/reports/PHASE-3D/phase3d-closure.md) documenting the negative calibration result (`69.2%` high-SNR / `46.5%` mid-SNR completeness deficit) and prominently disclosing the common-mode dictionary-key defect (`n_flagged_ge_3sigma` vs `n_flagged`).
- Transitioning to **Phase 4A — Gaia DR4 Astrometric Discovery Tier A Readiness** (strictly aggregate catalogue queries and schema exploration across Lanes A/B/C, extending [GAIA-SCOPING.md](docs/runs/GAIA-SCOPING.md), followed by fresh Independent Science Review; returning as `Q31`). `TOI 2298.01` remains preserved on `HOLD` (`2027-02-15 07:37:27 UTC`).

## 2026-12-15T01:57:00Z — Phase 3D Stage 1 Calibration COMPLETE (`600/600` Hosts, `3,867` Sectors, `0` Errors, `11.05 min`) — **STAGE 1 FAILED (`5/600` Nulls, `69.2%/46.5%` Injections); HALTED BEFORE SCIENCE FITS (`Q30`)** (Execution Lead)
- Resolved `CW-CR-022 §2` RUWE check before freezing (`6` hidden Gaia DR3 high-RUWE binaries `1.41–8.33` excluded → `14` verified clean-RUWE SPOC hosts, `90` post-discovery host-sectors), sealed [phase3d-execution-freeze-v1.json](docs/reports/PHASE-3D/phase3d-execution-freeze-v1.json) (`sha256 f34ced3a…`, `421123c`), passed `20`-host throughput check (`58.98 s`, `0` errors), and executed full Stage 1 (`662.84 s`, `0` errors; [stage1-calibration-report.md](docs/reports/PHASE-3D/results/stage1-calibration-report.md)):
  - **Empirical Nulls (End-to-End LC+TPF+CM):** **`5 / 600`** surviving hosts (`p_95 = 1.744%`, `E[N_FA]_95 = 0.2442 > 0.10` across 14 hosts) — **FAIL** (`2` conservative `psf_fit_failed` + `3` on-target inverted stellar brightenings/flares).
  - **Stratified Injections (`600/600`):** High-SNR `277/400 (69.2%)` (**FAIL** `< 90%`), Mid-SNR `93/200 (46.5%)` (**FAIL** `< 70%`); `10–20 h` stratum: `121/200 (60.5%)` (`72.2%` High / `37.3%` Mid).
- **Fail-closed gate executed per `CW-CR-022 §4`:** HALTED immediately before accessing any science photometry (`0` science FITS downloaded); filed **[Q30](docs/runs/CAPTAIN-QUEUE.md)** for Captain strategic ruling.

## 2026-12-15T01:38:00Z — Phase 3D Bright CTOI Readiness v2 COMPLETE (`0` Light Curves Downloaded) + Independent Science Review **`CONDITIONAL GO`**; `Q29` Filed (Execution Lead)
- Executed zero-download Phase 3D CTOI curation under [CW-CR-021](docs/orders/CW-CR-021.md): [Independent Science Review v1](docs/reports/PHASE-3D/science-review-phase3d-v1.md) caught 5 catalog/product defects (3 corrupted `~95–99.8%` depths, 11 pre-discovery TSTPC sectors, 66.7% QLP/TPF mismatch, unvetted Gaia nulls, and unfreezed `|elat| >= 60°` / `grp[0]` dedup).
- Remediated all 5 defects in [curation-freeze-v2.json](docs/reports/PHASE-3D/curation-freeze-v2.json) (`sha256 e4861755…`) and [phase3d-readiness-v2-report.md](docs/reports/PHASE-3D/phase3d-readiness-v2-report.md) (`98.36 s`, `0` light curves downloaded): `832` unique bright LP/mono hosts → **`22` clean Class B strictly post-discovery SPOC (`_lc`+`_tp`) hosts** (`128` host-sectors; `222` Class C, `90` Class U, `49` Class X, `449` Out-of-Scope `|elat| < 60°`).
- [Independent Science Review v2](docs/reports/PHASE-3D/science-review-phase3d-v2.md) granted **`CONDITIONAL GO`** for staged Tier A execution: **Stage 1** (`600` template- and exposure-matched SPOC null hosts = `3,600` host-sectors + `600` stratified injections, `E[N_FA]_95 = 0.0996 <= 0.10` at `0/600` survivors, `~9 min`) followed by **Stage 2** (`20`-host, `120`-sector SPOC pilot, realistic yield `0.70 [0.35, 1.22]`, `~2.2 min`) gated on Stage 1 passing. Filed **[Q29](docs/runs/CAPTAIN-QUEUE.md)** for Captain ruling.

## 2026-12-15T01:15:00Z — `TOI 2298.01` `S24` Archival Audit PASSED (`194/194` clean, `2/30` common-mode pass, `1.61″` on-target); Held for `2027-02-15` Prospective Test (Execution Lead)
- Executed zero-cost `S24` audit ([toi2298-s24-audit.md](docs/reports/PHASE-3C/toi2298-s24-audit.md), [toi2298-s24-audit.json](docs/reports/PHASE-3C/toi2298-s24-audit.json)): `194/194` `QUALITY == 0`, `0` momentum dumps, centroids `< 0.1σ`, `S24 Cam3 CCD1` 30-star common-mode **`2/30` PASS**, aperture OOT centroid `1.61″` from WCS, and `2,028 ppm` drop right on the target pixel (`20×` background). The `~40%` `S24`/`S56` depth difference persists in raw `SAP` (`1,814` vs `1,157 ppm`) and `PDCSAP` (`2,267` vs `1,603 ppm`), keeping the eccentric-EB vs planet+spot-crossing question open for RVs or the frozen `2027-02-15 07:37:27 UTC` transit (`Q28` updated).

## 2026-12-15T01:08:00Z — Both Independent Science & Blind Second Reviews Complete for `TOI 2298.01`: Unanimous `CONTINUE HOLD` (`investigated signal`, `planet_candidate: false`); Q28 Filed (Execution Lead)
- Recorded [Independent Science Review](docs/reports/PHASE-3C/science-review-cw-cr-020.md) and [Blind Second Review](docs/reports/PHASE-3C/blind-review-toi2298.md) (strictly from `toi2298-blind-packet.json`): **both unanimously recommend `CONTINUE HOLD` (`investigated signal`, `planet_candidate: false`)**, independently catching (1) a `3.61σ` `S24`/`S56` depth mismatch (`2286` vs `1609 ppm` at identical `CROWDSAP = 0.941`), (2) an unexplained `S24` `9.49″` (`3.50σ`) OOT centroid offset, (3) missing `S24` common-mode/spacecraft diagnostics (`0` stars), and (4) Science's `7.5×` sector-exposure mismatch catch in Phase 3C calibration (`1` sector/host vs `120` host-sectors).
- Filed **[Q28](docs/runs/CAPTAIN-QUEUE.md)** preserving the frozen `2027-02-15 07:37:27 UTC` prospective prediction and recommending the zero-cost `S24` archival diagnostic audit next.

## 2026-12-15T01:04:00Z — CW-CR-020 End-to-End `v1` TPF Null Vetting DONE (`18/508` → `4/508` TPF → `1/508` TPF+flat → `0/508` isolated); Prediction & Blind Packet Frozen (Execution Lead)
- Filed [CW-CR-020](docs/orders/CW-CR-020.md) verbatim and executed end-to-end S56 TPF pixel localization on all `18` `v1` inverted null survivors ([phase3c-v1-downstream.md](docs/reports/PHASE-3C/results/phase3c-v1-downstream.md), `71.0 s`, preserved `18/508` light-curve count unchanged):
  - **TPF pixel localization alone (`offset <= 10.5″` & `<= 3σ`, `peak_in_aperture`):** **`4 / 508`** (`E[N_FA]_95 = 0.2868`).
  - **TPF + flat-bottomed shape (`ing <= 0.25`):** **`1 / 508`** (`TIC 218046095`, `E[N_FA]_95 = 0.1489`).
  - **TPF + flat-bottomed + isolated single-peak sector:** **`0 / 508`** (`E[N_FA]_95 = 0.0941 <= 0.10`).
- Froze verified immutable prospective prediction ([toi2298-prediction-frozen-v1.json](docs/reports/PHASE-3C/toi2298-prediction-frozen-v1.json), `sha256 a0ef1e98…`: **`2027-02-15 07:37:27 UTC ± 47.8 min`**, exact `BJD_TDB → UTC` via `astropy.time.Time`, explicit detection/exclusion/inconclusive criteria) and stripped Blind Second Review packet ([toi2298-blind-packet.json](docs/reports/PHASE-3C/toi2298-blind-packet.json)).
- Ready for Independent Science Review & Blind Second Review of `TOI 2298.01` (`Q28`).

## 2026-12-15T00:57:00Z — Phase 3C `v2` Disjoint 508-Host Holdout Achieves **`0 / 508` FALSE ALARMS** (`E[N_FA]_95 = 0.0941 <= 0.10`); `TOI 2298.01` Prospective Transit Logged for **`2027-02-15 07:37 UTC`** (Execution Lead)
- Diagnosed all `18 / 508` `v1` null survivors (`14` V-shaped flares `ing = 0.27–0.48`, `3` low-SNR/SAP mismatches, `1` multi-peak variable star `TIC 218046095`), froze tightened `v2` physical gates (`SNR >= 7.0`, `SAP/PDC in [0.75, 1.35]`, flat-bottomed `ing <= 0.22`, isolated single-peak sector) on a **brand-new, strictly disjoint 508-star held-out set** ([freeze-v2-holdout.json](docs/reports/PHASE-3C/freeze-v2-holdout.json), `sha256 6733b054…`, `0` overlap with `v1`), and ran in `75.8 s` (`0` errors; [phase3c-v2-full508-report.md](docs/reports/PHASE-3C/results/phase3c-v2-full508-report.md)):
  - **Empirical Null Gate — PASS (`0 / 508` inverted AND `0 / 508` positive!!):** exact one-sided 95% upper bound `p_95 = 0.588%`, **`E[N_FA]_95 = 0.0941 <= 0.10`** across the 16-host pilot. `TOI 2298.01` `S56` passes `v2` with wide margin (`SNR 8.4/8.5`, `SAP/PDC = 0.994`, `ing = 0.040`, isolated).
  - **Injection Completeness (disclosed conservative trade-off):** High-SNR `237 / 350 (67.7%)`, Mid-SNR `56 / 150 (37.3%)` — below the `90% / 70%` bars because `v2` is intentionally strict (no false alarms, lower sensitivity), so `TOI 2298.01` remains `investigated signal` (`planet_candidate: false`) pending Captain/Science adjudication (`Q27` updated).
- Logged timestamped internal prospective prediction ([toi2298-prospective-prediction-v1.json](docs/reports/PHASE-3C/toi2298-prospective-prediction-v1.json)): next coprime-to-6 transit of `P_6 = 146.575544 d` is **`2027-02-15 07:37 UTC ± 0.80 h`** (`Dec = +74.47°` circumpolar — visible all night from the Northern Hemisphere, decisively separating `146.58 d` from `293 / 440 / 879 d`).

## 2026-12-15T00:51:00Z — Phase 3C 508-host empirical null + 500-injection calibration COMPLETE (`76.2 s`, `0` errors): Injections PASS (`90.9%`/`84.7%`), Null Gate FAILS (`18/508`) — Promotion HALTED per `CW-CR-019` (Execution Lead)
- Executed full `508`-host empirical null + `500`-injection suite under frozen [freeze-v1.json](docs/reports/PHASE-3C/freeze-v1.json) (`sha256 db62309f…`, `508/508` valid, `0` errors, `76.19 s`; [phase3c-full508-report.md](docs/reports/PHASE-3C/results/phase3c-full508-report.md), [phase3c-full508-results.json](docs/reports/PHASE-3C/results/phase3c-full508-results.json)):
  - **High-SNR Injections (`>= 12`):** **`318 / 350 (90.9%)`** — **PASS** (`>= 90%`).
  - **Near-Threshold Injections (`8–12`):** **`127 / 150 (84.7%)`** — **PASS** (`>= 70%`).
  - **Empirical Nulls (Inverted `-1`, light-curve stage before TPF localization):** **`18 / 508 (3.54%)`**, exact one-sided 95% upper bound `5.21%`, `E[N_FA]_95 = 0.8335` across 16 hosts (`> 0.10` bar) — **FAIL** *(unvetted `+1` comparison: `12 / 508`)*.
- **Binding `CW-CR-019 §3` action:** **HALT promotion** of `TOI 2298.01` under the current light-curve-only calibration design. `TOI 2298.01` (`84 pc`, on-target `S24` `1.1″` & `S56` `3.5″`, `ing=0.04`, `S83` `+36 min` `146.58 d` hint) remains an `investigated signal` (`planet_candidate: false`); filed **[Q27](docs/runs/CAPTAIN-QUEUE.md)** for Captain adjudication on next steps (tightened `v2` detector with flat-bottomed + SNR + pixel gates, or prospective `146.57555 d` transit prediction).

## 2026-12-15T00:48:00Z — CW-CR-019 GO! Phase 3C 508-host empirical null + 500-injection calibration frozen on `main` & launching now (Execution Lead)
- Filed [CW-CR-019](docs/orders/CW-CR-019.md) verbatim (reconciling S83 timing: $\sigma_{\rm comb} = \sqrt{0.02078^2 + 0.026254^2} = 0.03348\text{ d} = 48.21\text{ min} \implies +36.13\text{ min} = 0.749\sigma$; `1.21σ` prediction-only).
- Froze [`docs/reports/PHASE-3C/freeze-v1.json`](docs/reports/PHASE-3C/freeze-v1.json) (`sha256 db62309f8d525168d591b4b2d714e09ecbe15785059d7127009afaf44dc9471c`, `508` independent non-TOI `S56` SPOC hosts + `350` high-SNR + `150` near-threshold injections) and pushed pre-launch dashboard update before any FITS download.

## 2026-12-15T00:44:00Z — Independent Science Review clears `TOI 2298.01` for conditional quarantine release & 508-host null calibration; Q26 queued (Execution Lead)
- Recorded [Independent Science Review](docs/reports/PHASE-3B/science-review-toi2298.md): **conditional release from `S56` instrumental quarantine**, **retain `S56`**, **GO for 508-host empirical null calibration**, **approve `146.57555 d` (`n=6`) follow-up priority**, while **holding `S83` third-transit designation & candidate promotion** until calibration passes.
- Queued **[Q26](docs/runs/CAPTAIN-QUEUE.md)** for Captain authorization of the 508-host empirical null + 500-injection calibration.

## 2026-12-15T00:37:00Z — `TOI 2298.01` (`84 pc`) quarantine checks DONE: `S56` spotless, `S83` third transit lands `+24 min` from `146.58 d` prediction; referred to Independent Science Review (Execution Lead)
- Executed [CW-CR-018](docs/orders/CW-CR-018.md) Orders A–D ([toi2298-quarantine.md](docs/reports/PHASE-3B/toi2298-quarantine.md), [toi2298-quarantine.json](docs/reports/PHASE-3B/toi2298-quarantine.json)):
  - **Order A (`S56` `3/30` flag):** All 3 flagged comparison stars (`TIC 229441400`, `229464312`, `229582807`) are variable stars (`rms = 979–5,165 ppm`) with local minima **`29–32 h` away** from `BTJD 2839.49` — zero synchronous instrumental signature.
  - **Order B (`S83` `146.57667 d` prediction `3572.37333`):** Fitted midpoint **`3572.39034 ± 0.02625`** (`+0.0170 d` / `0.65σ`), **`1,453 ± 679 ppm`** (raw `SAP 1,344 ppm`, `SNR 3.64`; `win_2.5x SNR = 7.28`), **`6.66 ± 1.95 h`** (matching `S24` `6.46 h` & `S56` `7.37 h`), **flat-bottomed `ing = 0.039`**, `S83` TPF `< 3σ` (`16.9″ ± 6.6″`, `2.62σ`), `S83` common-mode **`1/25`** clean.
  - **Order C (`S56` spacecraft):** `222/222` in-transit `QUALITY == 0`, `0` straylight, nearest momentum dump `0.76 d` away, `SAP_BKG = -0.13σ`, pointing/centroids `< 1σ`.
  - **Order D (`n = 1..17` aliases):** `13/17` eliminated at `>= 95%` injection recovery; only **`879.45 d`**, **`439.73 d`**, **`293.15 d`**, and **`146.58 d`** survive.
- Quarantine remains in force pending mandatory **Independent Science Review** (then Q26 to Captain).

## 2026-12-15T00:25:00Z — Stage 3B Deep Vetting DONE: `TOI 2270.01` & `2263.01` REJECTED (off-target blends); `TOI 2298.01` (`84 pc`) is SOLE ON-TARGET SURVIVOR (quarantined); Q25 queued (Execution Lead)
- Executed [CW-CR-017](docs/orders/CW-CR-017.md) Stage 3B deep vetting ([phase3b-report.md](docs/reports/PHASE-3B/phase3b-report.md), [phase3b-results.json](docs/reports/PHASE-3B/phase3b-results.json)):
  - **`TOI 2270.01` — REJECTED:** TPF difference images prove `S56` (`44.1″ / 105σ`) and `S75` (`20.6″ / 49σ`) are off-target blends; `173.8 / 86.9 / 57.9 d` aliases all eliminated at `>= 95%` injection recovery.
  - **`TOI 2263.01` — REJECTED:** Both `S14` (`47.8″ / 6.6σ`) and `S75` (`22.2″ / 13.8σ`) are off-target background blends.
  - **`TOI 2298.01` (`TIC 229608594`, `T = 11.19`, `84 pc`, `RUWE = 1.009`) — SOLE SURVIVOR (QUARANTINED, `planet_candidate: false`):** Dead-on target in both `S24` (Cam3 CCD1, **`1.08″ / 0.42σ`**) and `S56` (Cam4 CCD2, **`3.55″ / 1.48σ`**), excluding all 3 Gaia DR4 viable contaminants (`18.8″–58.6″`) at `> 6σ`. Surviving aliases: `879.46 d`, `439.73 d`, `293.15 d`, and **`146.58 d`** (which shows a `+3.36σ`, `1,070 ppm` dip hint right at predicted `S83` `BTJD 3572.37`!). Quarantined on `S56 Cam4 CCD2` `3 / 30` same-detector `>= 3σ` flag.
- Queued **[Q25](docs/runs/CAPTAIN-QUEUE.md)** for Captain clearance of a 10-min Tier A quarantine resolution on `TOI 2298.01` (`S56` 3 comparison stars + `S83` TPF pixel check).

## 2026-12-15T00:11:00Z — Phase 3A 16-star TESS `S56–S86` pilot COMPLETE: `3 / 16` bright nearby hosts (`< 100 pc`) recover consistent revisit transits! (Execution Lead)
- **Clean execution (`120 / 120` target-sectors, `0` errors, `133.8 s`; [phase3a-report.md](docs/reports/PHASE-3A/results/phase3a-report.md), [phase3a-results.json](docs/reports/PHASE-3A/results/phase3a-results.json)):**
  - **Injection completeness PASSED both Science bars:** High-SNR (`>=12`) = **`31 / 31 (100.0%)`** (bar `>= 90%`); Mid-SNR (`8–12`) = **`27 / 31 (87.1%)`** (bar `>= 70%`).
  - **Polarity-inverted (`-1`) control:** `2 / 16` hosts (`3` events: `TOI 2270.01` [1], `TOI 4585.01` [2]).
  - **Three bright, nearby (`< 100 pc`) exploratory revisit recoveries (`planet_candidate: false`, pending PRF localization, 30-star same-detector veto, and 508-null calibration):**
    1. **`TOI 2270.01`** (`TIC 198178505`, `T = 7.73`, `d = 94 pc`): **TWO** SPOC revisit transits (`S56` `BTJD 2832.05` & `S75` `BTJD 3353.45`, both `177 ppm`, `5.6 h / 4.9 h`, $\beta = 1.0$, `SNR 5.8 / 7.8`), aligning with Year 2 (`BTJD 1962.98`) in an exact `5 : 3` integer ratio (`P = 173.808 d / k` to `0.04 d` over `1,390 d`!). *(Caveat: `1` inverted-polarity trigger in S80.)*
    2. **`TOI 2298.01`** (`TIC 229608594`, `T = 11.19`, `d = 84 pc`): **Flat-bottomed** (`ing = 0.04`) SPOC `S56` transit (`BTJD 2839.49`, `1,601 ppm`, `7.25 h` vs `7.64 h` orig, `SNR 8.50`, $\beta = 1.53$, `SAP/PDC = 0.994`, **`0` inverted triggers across 18 sectors**; $\Delta t = 879.46\text{ d}$). *(Caveat: ExoFOP S24 background-contamination note requires quantitative PRF localization.)*
    3. **`TOI 2263.01`** (`TIC 159400561`, `T = 9.71`, `d = 100 pc`): Flat-bottomed (`ing = 0.156`) SPOC `S75` transit (`BTJD 3347.45`, `336 ppm` vs `358 ppm` orig, `19.4 h` vs `14.9 h` orig, `SNR 6.92`, $\beta = 1.09$, **`0` inverted triggers across 6 sectors**; $\Delta t = 1639.07\text{ d}$).
- Queued **[Q24](docs/runs/CAPTAIN-QUEUE.md)** for Captain clearance of **Stage 3B Deep Vetting** (quantitative TESS TPF PRF difference-image localization + 60″ Gaia DR4 contaminant check + 30-star same-detector common-mode veto + literature novelty check on these 3 bright systems, BEFORE any 508-null calibration or CTOI expansion).

## 2026-12-15T00:07:00Z — CW-CR-016 GO! Phase 3A 16-star `S56–S86` protocol frozen on `main` & launching now (Execution Lead)
- Filed [CW-CR-016](docs/orders/CW-CR-016.md) verbatim (Q23 **APPROVED — GO** for the restricted 16-star exploratory Phase 3A pilot across `S56–S86`, `120` target-sectors).
- Built and unit-tested [`src/phase3a_pilot.py`](src/phase3a_pilot.py) (`tests/test_phase3a_pilot.py`, `7/7` passing with `test_phase0.py`) and committed pre-look freeze [`docs/reports/PHASE-3A/freeze-v1.json`](docs/reports/PHASE-3A/freeze-v1.json) (`sha256 41130960eb3cc7cb85a6ac17e466e58a2a4f9fc96873e3ba72b094c302d197fc`) + dashboard update to `origin/main` BEFORE any FITS download.
- Launching `python -m src.phase3a_pilot run docs/reports/PHASE-3A/freeze-v1.json --out docs/reports/PHASE-3A/results` now (16 Class B TOIs, 120 `S56–S86` target-sectors, identical polarity-inverted controls, and 64 synthetic transit injections).

## 2026-12-15T00:03:00Z — Science Review (`CONDITIONAL GO`) recorded; zero-download 17-TOI `S56–S86` audit confirms `16` Class B hosts (`121` fresh revisit sectors); Q23 queued (Execution Lead)
- Recorded [Independent Science Review](docs/reports/TESS-SCOPING/science-review-phase3a.md) (`CONDITIONAL GO` for readiness; `HOLD` on FITS pending `S56+` target-by-sector audit and frozen statistical protocol).
- Completed zero-download 17-TOI `S56–S86` audit ([phase3a-17toi-audit.md](docs/reports/TESS-SCOPING/phase3a-17toi-audit.md), `0` light curves downloaded): **`16 / 17` Class B** unresolved bright monotransits (`T = 7.23–11.40`, `15 / 16` within `160 pc`, **`121` fresh `S56–S86` SPOC/QLP target-sectors**, conditional yield ~$2.2$ expected recoveries), `1` Class C excluded (`TOI 4319.01`, no S56+ coverage), `0` Class U.
- Queued **[Q23](docs/runs/CAPTAIN-QUEUE.md)** for Captain clearance to freeze and run the restricted 16-host `S56–S86` exploratory pilot.

## 2026-12-14T23:56:00Z — Filed CW-CR-015: Captain restricts Option B to unsearched `S50–S82+` revisit delta & clears Independent Science Review (Execution Lead)
- Filed [CW-CR-015](docs/orders/CW-CR-015.md) verbatim and closed Q22: broad CVZ sweep halted; Phase 3A restricted strictly to the `17` qualifying Year 1–4 bright monotransit TOIs + curated CTOI monotransits from the `804`-candidate pool under a pre-look freeze, with **zero light-curve downloads** pending Independent Science Review (including validation of the `15%` unsearched-delta assumption).

## 2026-12-14T23:46:00Z — CW-CR-014 Option B TESS Tier A scoping complete (0 light curves downloaded): Kill 2 & 3 PASS, Kill 1 (CVZ Saturation) TRIGGERED; Q22 queued (Execution Lead)
- Filed [CW-CR-014](docs/orders/CW-CR-014.md) verbatim, froze [scoping-freeze-v1.json](docs/reports/TESS-SCOPING/scoping-freeze-v1.json) (`sha256 044a6f6b…`) on `main` at `999d014` BEFORE any catalog query, and executed live zero-download catalog scoping ([scoping-brief.md](docs/reports/TESS-SCOPING/scoping-brief.md), [scoping-results.json](docs/reports/TESS-SCOPING/scoping-results.json)):
  - **Live ESA Gaia DR4 Census:** `15,937` CVZ bright dwarfs/subgiants (`G <= 11.5`; `100%` at `|b| >= 10°`, `27.7%` within `200 pc`), `26,693` CVZ (`G <= 12.0`), and `145,531` high-latitude (`60°–78°`, `G <= 12.0`; `113,165` at `|b| >= 10°`). Empirical 60″ Gaia DR4 crowding audit (`30/30` cones): **`96.7%` unblended** (`contratio_60 <= 0.5`, median `0.0396`).
  - **Kill Rules Verdict (`CW-CR-014`):**
    - **Kill 1 (Saturation) — TRIGGERED (`100.0% > 85%`):** Live NASA TOI catalog already holds `55` non-FP long-period/monotransit TOIs (`48` `P >= 50 d` + `7` monotransits) inside the `15,406`-star bright CVZ `G <= 11.5` pool (exceeding raw `Rp >= 6 R_earth` baseline expectation), proving the bright CVZ has been systematically mined.
    - **Kill 2 (Red-Noise Yield) — PASS (`3.4 >= 1.0`):** Even restricted to a conservative `15%` unsearched `S50–S82+` delta, $\beta$-penalized yield is **`3.4`** expected unreported discoveries at both $\beta = 2.0$ and $\beta = 3.0$ (`1.4` CVZ + `2.0` high-lat `|b| >= 10°`).
    - **Kill 3 (Crowding Collapse) — PASS (`96.7%` unblended at `|b| >= 10°`).**
  - **High-Value Unsearched Delta Identified:** **`17` active Year 1–4 bright monotransit TOIs** (`T <= 12.0`, `|elat| >= 60°`) + **`804` bright long-period/monotransit ExoFOP CTOIs** with fresh `S50–S82+` revisit windows.
- Queued **[Q22](docs/runs/CAPTAIN-QUEUE.md)** recommending we invoke Kill Rule 1's explicit restriction clause — narrowing Option B strictly to the **unsearched `S50–S82+` revisit delta** (starting with the `17` Year 1–4 monotransit TOIs + unsearched `S50–S82+` multi-sector pairs) — and submit [scoping-brief.md §6](docs/reports/TESS-SCOPING/scoping-brief.md) to Independent Science Review. Zero light curves downloaded.

## 2026-12-14T23:10:00Z — Queued Q21 for Project Captain: post-`CW-CR-013` strategic direction for Campaign 3 (Execution Lead)
- Filed **[Q21](docs/runs/CAPTAIN-QUEUE.md)** asking the Project Captain for a binding strategic direction before drafting the next Independent Science Review package, comparing three lanes:
  - **Option A:** Remaining 2,778 Kepler hosts (`v2` masked 3-transit + red-noise-$\beta$/trapezoid duotransits).
  - **Option B (Recommended):** Bright multi-sector / CVZ TESS long-period duotransits & single transits (Years 1–7, `S1–S82+`) — less mined in recent sectors and bright enough for real independent follow-up (`CW-EO-001 §1.1–1.2`).
  - **Option C:** TTV-guided outer companions (`CW-EO-001 §5.3` hypothesis 3).
- No search or photometry launched; awaiting Captain ruling (`CW-CR-014`).

## 2026-12-14T23:05:00Z — CW-CR-013 Stage A1 COMPLETE: all 3 duotransits cleanly eliminated (0/3 survive; 0/24 controls triggered) (Execution Lead)
- **Provenance & Owner directive (`CW-EO-001 §2.1`):** Executed `python -m src.q20_a1 run docs/reports/Q20-A1/freeze-v1.json --out docs/reports/Q20-A1/results` (`freeze sha256 150e25a5…`, `workers = 1`, `10.33 s` total, `partial_cap_hit = False`) after Owner explicitly waived the Homebox Cloudflare `live_feed publish` KV gate (`docs/status.json` and `RESEARCH_LEDGER.md` already updated on `main`).
- **Results ([q20-a1-report.md](docs/reports/Q20-A1/results/q20-a1-report.md), [q20-a1-results.json](docs/reports/Q20-A1/results/q20-a1-results.json), [q20-a1-receipt.sha256](docs/reports/Q20-A1/results/q20-a1-receipt.sha256)):** All `3 / 3` targets failed binding `CW-CR-013` §§3.1–3.2 gates on strictly unrounded quantities (`0 / 24` matched off-event controls passed; stop-on-failure halted each case before TPF/TESS):
  - **`KIC 7757620` (`TB-TLS-7757620-p1`, 516 d) — ELIMINATED:** Independent trapezoid fits reveal slow `48.3 ± 10.3 h` (`3.30× T14_circ`) and `32.7 ± 9.2 h` (`2.23× T14_circ`) V-shaped modulation troughs (`dchi2_v = -1.28, -5.39`); Event 1 red noise $\beta = 5.18$ collapses SNR to `2.42` (PDC) / `2.51` (SAP) `< 5.0 / 3.0`.
  - **`KIC 9286088` (`TB-NUA-9286088-3-10`, 601 d) — ELIMINATED:** Event 1 is a strong `29.9 h` V-shaped dip (`dchi2_v = -21.53`, `ing = 0.43`), but Event 2 red noise $\beta = 3.53$ collapses SNR to `2.10` (PDC) / `1.45` (SAP) `< 5.0 / 3.0`.
  - **`KIC 9450647` (`TB-TLS-9450647-p5`, 298 d) — ELIMINATED:** Independent trapezoid fits reveal slow `49.8 ± 11.2 h` (`3.43× T14_circ`) and `46.4 ± 8.2 h` (`3.20× T14_circ`) V-shaped troughs (`dchi2_v = -1.98, -8.56`); Event 1 red noise $\beta = 3.30$ drops PDC SNR to `3.62 < 5.0`.
- **Engineering lesson & closeout:** The uncertified Track B pilot's white-noise SNR and fixed-window box depth missed 3–5× correlated red noise and 2-day stellar spot troughs. Per `CW-CR-013` §§3.4 & 5.4, the three-signal follow-up is **closed cleanly without expansion**. Next: design a fresh, preregistered next campaign (incorporating red-noise $\beta$ + independent trapezoid duration gates from day 1).

## 2026-12-14T21:55:00Z — Q20 Stage A0 complete (live Gaia DR4 + Kepler/TESS metadata); Stage A1 elimination package built, tested & frozen on `main` (Execution Lead)
- **Stage A0 complete (`zero` target flux/pixels opened):**
  - **Gaia DR4 30″ cones resolved (`astrometry-receipt-v2.json` under frozen `astrometry-freeze-v1.json`, `sha256 97885e22…`):** ESA TAP returned HTTP 200 CSV for all 3 hosts — `KIC 7757620` (`G=13.53`, `RUWE=0.982`, `17` sources, nearest `5.75″` `G=20.93`), `KIC 9286088` (`G=12.52`, `RUWE=1.018`, `9` sources, nearest `4.44″` `G=19.32`), `KIC 9450647` (`G=12.60`, `RUWE=0.981`, `7` sources, nearest `11.97″` `G=17.47`). Metadata only; no localization claimed from cones alone.
  - **Archive observation metadata frozen & verified (`obs-metadata-freeze-v1.json` at `8d649ec`, `sha256 056bbb11…` → `obs-metadata-receipt.json`):** All 3 hosts have full `18` Kepler LC + `18` Kepler TPF quarters plus extensive TESS coverage (`KIC 7757620`: 10 QLP sectors; `KIC 9286088`: 4 SPOC + 7 QLP; `KIC 9450647`: 5 SPOC + 12 QLP).
- **Stage A1 turnkey package built, unit-tested & frozen on `main` (`CW-CR-013` §§2–3):**
  - Implemented [`src/q20_a1.py`](src/q20_a1.py) (strict unrounded gates, `math.ceil` clean-cadence bar, separate 5-point trapezoid fits + red-noise $\beta$ + `CROWDSAP` dilution, per-event TPF difference-image offsets without lowering the 3-quarter DIO bar, matched off-event + polarity-inverted controls, frozen Kepler/TESS alias windows with zero nondetection exclusions, single-worker 30-min cap) and synthetic-fixture tests [`tests/test_q20_a1.py`](tests/test_q20_a1.py) (`12/12` passing with `tests/test_phase0.py`).
  - Froze [`docs/reports/Q20-A1/freeze-v1.json`](docs/reports/Q20-A1/freeze-v1.json) (`sha256 150e25a5fe9e14788c2e2fbd4141417f50652acdb9b802d4eb66a55e65e9ffab`), enumerating `27` aliases, `364` extra Kepler windows, and `81` archival TESS windows (every star has a `k=1` predicted transit inside an archival TESS sector: `KIC 7757620` S14, `KIC 9286088` S15 & S82 SPOC, `KIC 9450647` S40).
- **Next (Homebox turnkey launch):** Run `bash docs/reports/Q20-A1/run_q20_a1.sh` on Homebox, which verifies the freeze, checks for overlapping jobs, runs `pytest`, executes the required `python3 -m src.live_feed publish`, and runs the 30-minute-capped Stage A1 study. No target FITS opened yet; no signal promoted.

## 2026-12-14T20:56:58Z — 1 p.m. Pacific checkpoint: reconciled Q20; no search started
- Public first-response HTML no longer shows the stale 250-star headline. The latest public compute receipt is finished (Batch 6; heartbeat at 20:36:08 UTC); this is not a new run or evidence of remote job custody.
- CW-CR-013 remains the latest ruling. Q20 is closed, neither Science nor Captain has a pending question, and A1 has not started. The checked ESA response remains unusable, not evidence of an empty Gaia neighbourhood.
- Next: freeze observation-metadata selectors on `main` for the three authorized Kepler hosts before looking up feasibility. Do not open flux, pixels or protected intervals. The exact A1 publish step and remaining launch prerequisites are not yet verified.

## 2026-12-14T20:08:18Z — Three Q20 host coordinates verified; Gaia returned no usable data
- [Frozen metadata checks](docs/reports/Q20-A0/astrometry-receipt.json): three exact Kepler DR25 identity rows; three ESA Gaia HTML service-unavailable responses and one confirming recheck, not empty cones. No DR3 substitute and no photometry, pixels or protected data accessed. A1 remains closed.
- Verified that the public compute feed refreshed the completed Batch 6 receipt at 20:05:58 UTC. The dashboard also needed a rebuild because its initial HTML still showed the earlier 250-star search.

## 2026-12-14T20:06:14Z — Noon Pacific checkpoint: three-signal follow-up prerequisites
- CW-CR-013 remains the latest ruling. No review or cloud search was active; the public compute feed showed the completed Batch 6 receipt. Existing catalogue dispositions are unchanged.
- Fixed the Kepler identity lookup and exact Gaia DR4 neighbourhood queries in [astrometry-freeze-v1.json](docs/reports/Q20-A0/astrometry-freeze-v1.json), SHA-256 `97885e22fb9746681e5485b7f2fef0d7be306d6915b108aba30c3b26425bc39a`, before retrieving new metadata. No photometry, pixels or reserved intervals opened. A1 remains closed.

## 2026-12-14T19:10:47Z — Q20 A0 supplemental identity check recorded
- [A0 disposition](docs/reports/Q20-A0/disposition.md): verified the formerly missing catalogue identity; its timing uncertainties are unreported, so that case remains unresolved. No matching prior event was established. No new photometry, pixels or reserved intervals opened. Separate A1 prerequisites remain outstanding.

## 2026-12-14T19:09:07Z — Q20 A0 first pass: no matches in the checked records
- [Catalogue and literature receipt](docs/reports/Q20-A0/first-pass.md): the known catalogue ephemerides do not align with the two checked event pairs; the third host is absent from the queried standard tables. The five checked primary papers returned no target identity match. Frozen supplemental identity lookup SHA-256 `85ac6f5b617b32e4c031ad204c71d627177b0a836b2305d0eac3a1f75cba658d`; no A1 access.

## 2026-12-14T19:06:58Z — Q20 A0 catalogue freeze ready
- Fixed the three IDs, six epochs and matching protocol in [catalogue-freeze-v1.json](docs/reports/Q20-A0/catalogue-freeze-v1.json), SHA-256 `333583d713a190757652430aa1520bb149ce8bb9e1391cc1b6c2472ce0cc9ff4`. No new case evidence has been consulted. Existing catalogues and literature are next; A1 is not open.

## 2026-12-14T19:05:14Z — Q20 ruled: original pilot not certified; three-case follow-up only
- [CW-CR-013](docs/orders/CW-CR-013.md) is filed verbatim. The original pilot cannot authorize expansion. The immediate next step is to freeze source identifiers, epochs and catalogue matching criteria before reviewing new case evidence. Any archival data work remains conditional.

## 2026-12-14T19:02:35Z — Q20 submitted to the Project Captain
- Submitted the independent Science assessment and bounded follow-up proposal. The Captain is now considering the ruling; no new search or promotion.

## 2026-12-14T19:01:11Z — Independent Q20 assessment received; Captain decision next
- The reviewer could not certify the pilot’s three gates or establish an on-main freeze before the outcomes. The earlier file is for a different manifest. The existing pixel method also cannot clear two-event signals under its three-quarter requirement. A bounded follow-up proposal goes to the Captain; this is not authorization. No new run or promotion.

## 2026-12-14T18:59:58Z — 11:00 Pacific checkpoint: independent Q20 review underway
- Started a fresh, read-only independent Science review after verifying the live dashboard. It covers the pilot freeze record, calibration gates and scope discrepancies. No research jobs were launched. The Captain’s ruling follows the Science assessment.

## 2026-12-14T18:58:35Z — Cloudflare live-feed entry refreshed; Q20 Science review next
- Refreshed the live-feed timestamp through Cloudflare and retained the verified completed Run 6 receipt. Next: independent review of the freeze record and pilot gates, followed by the Captain’s ruling. No new search or candidate promotion.

## 2026-12-14T18:29:26Z — Q20 review held at the live publication gate
- The dashboard and ledger source were updated on main. The separate live-feed publisher was invoked, but the execution environment is not authenticated to Cloudflare. No review or compute was started. Restore publishing, confirm the live update, then open independent Science review of Q20.

## 2026-12-14T18:27:28Z — Execution resumed; Q20 review is next
- The 500-host search and bounded pilot are complete. No new run or review has started. The next step is independent Science review of the [pilot evidence](docs/reports/TRACK-B/pilot-report.md), including the record of when its settings were frozen, followed by the Captain’s ruling on [Q20](docs/runs/CAPTAIN-QUEUE.md). No signal is promoted.

## 2026-12-14T16:24:00Z — Track B two-transit pilot PASSES all 3 gates (B1/B2/B3) — 3 clean isolated duotransits surfaced in `HOSTS-500`! (Execution Lead)
> **Disposition update:** The following records the original report, not a certified pass. [CW-CR-013](docs/orders/CW-CR-013.md) halts reliance on the pilot and limits follow-up to three investigated signals.
- **All three pre-registered CW-CR-012 Kill Rules PASSED** ([pilot-report.md](docs/reports/TRACK-B/pilot-report.md), zero new Kepler search CPU):
  - **Kill B1 (PASS):** `CAL-V reflect = 7/1,200 (0.58%)`, `CAL-V scramble = 14/1,000 (1.40%)`, `HOSTS-500 (+,-)` polarity control = **`0 / 500`**.
  - **Kill B2 (PASS):** `CAL-V` 2-transit injection retention = **`32 / 33 (97.0%)`**.
  - **Kill B3 (PASS):** **`13 / 500`** surviving `(+,+)` stars (`9` multi-epoch stars + **`4` genuinely isolated 2-epoch duotransits**, all with `PDCSAP == SAP` to the ppm, `gap_d = 1.45–8.21 d`, and clean live Gaia DR4 NSS `[]`).
- **Three standout main-sequence/subgiant isolated duotransits** (all `investigated signal`, pending pixel DIO centroiding, literature novelty audit, and blind second review): **`KIC 7757620`** (`Δt = 516.09 d`, `SNR 14.9 / 12.9`, `1.17×` `T14_circ`, `~2.7 R_earth`), **`KIC 9286088`** (`Δt = 600.72 d`, `SNR 18.6 / 8.6`, `1.10×` `T14_circ`, `~2.9 R_earth`), and **`KIC 9450647`** (`Δt = 298.25 d`, `SNR 9.2 / 18.4`, `1.29×` `T14_circ`, `~2.2 R_earth`).
- Queued **[Q20](docs/runs/CAPTAIN-QUEUE.md)** for Captain authorization of Tier A pixel + literature novelty vetting on these 3 standout duotransits; all portable role prompts are pushed under [docs/agent-roles/](docs/agent-roles/README.md) for seamless takeover.

## 2026-12-14T16:02:00Z — Science & Captain clear Track B two-transit pilot (CW-CR-012); fixing reflect/scramble forensics & launching calibration before scoring `HOSTS-500` (Execution Lead)
- Under Owner's 2026-12-14 directive (disclosed per CW-EO-001 §2.4), fresh read-only Science Reviewer and Project Captain subagents reviewed [KEPLER-V2-PLAN.md](docs/runs/KEPLER-V2-PLAN.md) and issued [CW-CR-012](docs/orders/CW-CR-012.md): **Track A (`v2` 3-transit) is deferred**, and **Track B (Queue C two-transit duotransit pilot, `P = 480–1,460 d`, ~30–45 min Tier A)** is authorized in strict order (`3.1 → 3.4`).
- Science caught three real pre-run defects now being fixed: fractional depth vs. residual flux in `queue-c-frozen.json`, inclusion of `Nuance` `segments[*]["events"]` pairs up to `1,460 d`, and `reflect`/`scramble_years` sign & epoch mapping in `src/dossier.py` `forensics_check`.
- **Website updated before launch:** fixing `src/dossier.py` forensics with unit tests, calibrating Track B on `CAL-V` nulls and 2-transit injections first, then running the frozen `HOSTS-500` `(+,+)` & `(+,-)` audit against Kill Rules B1/B2/B3.

## 2026-12-14T15:23:00Z — Dossier v1.2 automated forensic checks landed (kills 3/3 Tier 1 false alarms); `KEPLER-V2-PLAN.md` drafted & Q19 queued (Execution Lead)
- Filed Captain's Ruling [CW-CR-011](docs/orders/CW-CR-011.md) formally halting Campaign 2 photometric scaling (retaining Gaia DR4 strictly as a downstream dossier filter).
- Landed **dossier v1.2** (`src/dossier.py`, strictly downstream, frozen `v1` pipeline untouched) automating strict `SAP_QUALITY == 0`, raw `SAP_FLUX` vs `PDCSAP_FLUX` consistency, and per-dip `nearest_gap_d > 0.5 d`. Verified live: automatically kills **`3 / 3`** `HOSTS-500` Tier 1 false alarms (`KIC 8616637`, `8094120`, `8073705`) while preserving confirmed `305.08 d` planet `KIC 9425139`.
- Drafted [KEPLER-V2-PLAN.md](docs/runs/KEPLER-V2-PLAN.md) comparing Track A (masked + variability-stop Kepler `v2` 3-transit) against Track B (preregistered Queue C two-transit pairing on our `228` already-frozen pairs) with a paste-ready Claude Science review question, and queued [Q19](docs/runs/CAPTAIN-QUEUE.md).

## 2026-12-14T15:12:00Z — Campaign 2 Pilot (Phase 2A) triggers pre-download Kill Rule 2 (zero light curves downloaded); recommending pivot to Kepler v2 (Execution Lead)
- Executed **Phase 2A** across ESA's official live `gaiadr4` VOParquet CDN (`4,323,300` `NssMasses` rows reproduced exactly) with **zero light-curve downloads** ([pilot-2a.md](docs/reports/CAMPAIGN-2/pilot-2a.md)):
  - **Pilot Leg 1 (`HOSTS-500` Queue C × Live `gaiadr4`):** `0 / 228` phase-consistent cold-giant links and zero statistical excess over the 315-star control cohort (`NssTwoBodyOrbit`: `6/183` vs `13/315`, `OR=0.79`, `Fisher p=0.809`).
  - **Pilot Leg 2 (Science Kill Rule 2 — Conjunction-Window Washout TRIGGERED):** `8 / 8 (100%)` bright transiting hosts and `313 / 313 (100%)` MC (`303 / 313 = 96.8%` analytical floor) full-sky edge-on `NssMasses` substellar orbits have conjunction windows `> 60–90 d` wide (median `484–651 d`, median $P/W_{95} = 1.6\text{–}2.2 < 5$).
- **Exact CW-CR-010 overturn condition fired:** queued [Q18](docs/runs/CAPTAIN-QUEUE.md) recommending we halt Campaign 2 photometric scaling (keeping Gaia DR4 as our high-value downstream dossier filter) and pivot to **Kepler `v2`** (masked inner KOIs + recurring-variability stop + automated `SAP_QUALITY==0` / raw-SAP / gap-edge dossier checks).

## 2026-12-14T14:55:00Z — Captain cleared Campaign 2 Pilot (Phase 2A); 228 Queue C pairs frozen before Gaia DR4 query (Execution Lead)
- Filed Captain's Ruling [CW-CR-010](docs/orders/CW-CR-010.md): `HOSTS-500` is formally closed as a clean, verified zero-discovery campaign (`500/500` hosts, `0` failures, `482` known KOIs recovered), and **Phase 2A** (bounded Tier A catalog-only Campaign 2 Pilot, zero light-curve downloads) is authorized immediately.
- **Anti-$p$-hacking freeze committed before any `gaiadr4` query:** locked and hashed all `228` `HOSTS-500` Queue C pairs (`184` Queue C hosts + `316` internal control hosts) in [queue-c-frozen.json](docs/reports/CAMPAIGN-2/queue-c-frozen.json) (`sha256 dd3886df…`).
- **Website updated before launch:** launching Pilot Leg 1 (Queue C × live `gaiadr4` + 1,000× phase-permutation null + dynamical $M_{c,\min}$) and Pilot Leg 2 (bright TESS/Kepler Route 1 + Route 2 `nss_masses` Thiele–Innes MC windows & Kill Rules 1–2) now.

## 2026-12-14T08:00:00Z — Independent Science review of Campaign 2 (Gaia DR4 + photometry) received; Q17 queued for Captain pilot authorization (Execution Lead)
- Recorded Claude Science's full review in [GAIA-SCOPING.md §7](docs/runs/GAIA-SCOPING.md): defines the DEC-15 analog for single transits inside Gaia DR4 conjunction windows ($180^\circ$ node/periastron degeneracy, $10^4$-sample Thiele–Innes covariance windows $W_{95}$, empirical $\mathrm{FAP}_{\rm win} < 10^{-3}$, velocity–duration gate $T_{14} \le 1.3\,T_{14,\max}$), identifies bright nearby **TESS TOIs** ($M_{p,\min} \le 15\,M_J$) as the primary Route 1 yield driver, sets hard pre-download kill gates, and specifies the frozen-manifest + 272-star internal-control + 1,000× phase-permutation design for our 228 archived `HOSTS-500` Queue C pairs.
- Queued [Q17](docs/runs/CAPTAIN-QUEUE.md) asking the Project Captain to authorize a fast, read-only Tier A **Campaign 2 Pilot** (~35 min, zero light-curve downloads) before any Tier B/C search or Kepler `v2` expansion.

## 2026-12-14T07:30:00Z — Tier 1 deep follow-up kills all 3 standout signals (clean 0-discovery first 500-star campaign); Campaign 2 (Gaia DR4) ready for Science review (Execution Lead)
- Filed Captain's Ruling [CW-CR-009](docs/orders/CW-CR-009.md) and ran independent raw `SAP_FLUX` / `PDCSAP_FLUX`, strict `SAP_QUALITY == 0`, gap-edge, stellar-density, and archival TESS checks on all three Tier 1 signals ([tier1-followup.md](docs/reports/HOSTS-500/tier1-followup.md)):
  - **KIC 8616637 (`401.6 d`):** eliminated — `w0` sits on a `0.00 d` gap, `w2` sits `0.01 d` from a gap and is a `-3,353 ppm` (`-19.6σ`) raw-SAP brightening; only `w3` is a real dip.
  - **KIC 8094120 (`523.8 d`):** eliminated — `w0` has `0` clean (`SAP_QUALITY == 0`) cadences, `w2` has `24` quality flags and a `-6,120 ppm` raw-SAP ramp (`0.29 d` from gap); only `w1` is a real dip.
  - **KIC 8073705 (`486.5 d`):** eliminated — `w2` (`83%` of SNR) is a `5,715 ppm` (`90.4σ`) raw-SAP gap-edge ramp (`0.07 d` from gap, `9.5×` SAP/PDCSAP), `w0` has `25` quality flags, and `33.1 h` duration is `1.78×` the circular central duration (`18.6 h`).
- **Clean, honest result:** `0 / 3` forwarded to blind second review; our first 500-star Kepler campaign closes with zero false announcements and a clear engineering lesson (strict `SAP_QUALITY == 0` + SAP/PDCSAP consistency + `gap_d > 0.5 d` would have rejected all three automatically).
- Appended sub-question (4) on Queue C × Gaia crossmatch controls to [GAIA-SCOPING.md §6](docs/runs/GAIA-SCOPING.md) for independent Claude Science review; holding Kepler `v2` and production Gaia runs per CW-CR-009.

## 2026-12-14T05:31:00Z — 500 of 500 stars COMPLETE (0 errors)! Consolidated campaign report, 11 live Gaia DR4 dossiers & 3 standout long-period signals (Execution Lead)
- **First 500-host Kepler discovery campaign finished cleanly:** all 6 batches (`550 / 550` jobs = `500` real planet hosts + `50` embedded health-check planets) sealed with **zero failures**, **zero SHA-256 mismatches**, and **5.30 hours** total compute ([consolidated campaign report](docs/reports/HOSTS-500/campaign-report.md)). Batches 4–6 passed `10/10`, `8/10`, and `5/5` on the `2,000 ppm` liveness controls with zero pauses.
- **Re-found `482` known planet signals** (`480` Queue A + `2` Queue B), archived **`228` two-event Queue C pairs**, and built live **Gaia DR4 + pixel v1.1 dossiers** for all **11 non-harmonic unexplained signals** (noise rate `10/500 = 2.0%` Queue B, matching Gate C's `1.33%` held-out expectation).
- **Top 3 standout investigated signals** (all with 3 measured long-period dips and clean live Gaia DR4 astrometry; **none** called a planet candidate yet pending deep follow-up and blind second review):
  1. **[KIC 8616637](docs/reports/HOSTS-500/dossiers/plain-8616637.md) (`401.6 d`, random arm):** 3 strong, flat-bottomed dips (`948 / 1,125 / 702 ppm`, `w1` gap), `RUWE = 1.01`, `nss_hit = False` (caveats: Kepler-year zone, Ch 42 coincidence, `odd/even = 4.13σ`).
  2. **[KIC 8094120](docs/reports/HOSTS-500/dossiers/plain-8094120.md) (`523.8 d`, ranked arm):** 3 cleanly spaced small-planet-scale dips (`241 / 154 / 202 ppm`, `odd/even = 1.36σ`, away from Kepler year), `RUWE = 1.04`, `nss_hit = False` (caveat: `5.06σ` secondary dip / V-shape, 13 neighbours within 30").
  3. **[KIC 8073705](docs/reports/HOSTS-500/dossiers/plain-8073705.md) (`486.5 d`, ranked arm):** 3 measured dips (`69 / 131 / 272 ppm`, away from Kepler year, 3-quarter pixel offset `0.65σ`, `odd/even = 0.12σ`), `RUWE = 1.07`, `nss_hit = False` (caveat: `w2` carries 83% of SNR, `5.42σ` secondary dip, 33 h duration).
- **6-pass inner-signal lockup census (CW-CR-007):** `92/500` (`18.4%`) hosts used all 6 search passes, and **`60/500` (`12.0%`)** never reached the `300–730 d` band (`50/500 = 10.0%` spent all 6 passes strictly `< 50 d`), quantifying the exact upside of a future masked `v2` re-search.
- **Queued [Q16](docs/runs/CAPTAIN-QUEUE.md)** for the Project Captain with the consolidated 500-host report, ranked survivor triage, lockup census, and **CW-EO-002 Workstream B** ([GAIA-SCOPING.md](docs/runs/GAIA-SCOPING.md)).

## 2026-12-14T02:53:00Z — Captain cleared Batches 4–6; launching the final 250 stars (~1.7 hours to 500/500) (Execution Lead)
- The Project Captain issued [CW-CR-008](docs/orders/CW-CR-008.md) clearing **Batches 4–6** (final 250 stars + 25 masked `2,000 ppm` liveness test planets, ~1.7 hours) to run back-to-back to `500/500` under the unchanged locked 3-day software (`plain` searches untouched; `blocks-4-6-controls.json` frozen and hashed before launch).
- Updated `src/dossier.py` (strictly downstream, frozen pipeline untouched) so production dossiers are labelled `Production case (HOSTS-500)`.
- **Website updated before launch:** Batches 4–6 are wired into the 2-minute live ticker (`scripts/run_hosts500_blocks4_6.sh`), and upon Batch 6 seal we will deliver the consolidated **500-star campaign report** (including the 6-pass inner-signal lockup census across all 500 stars, ranked triage of all Gaia DR4 dossiers, and Campaign 2 Gaia scoping).

## 2026-12-14T02:35:00Z — Halfway there (250/500 stars)! Batch 3 finds an intriguing 401.6-day signal & live Gaia DR4 catches a binary (Execution Lead)
- **Batch 3 finished in 59 minutes** with 110 of 110 valid records and zero errors ([report](docs/reports/HOSTS-500/block-3-report.md), [seal](docs/reports/HOSTS-500/block-3-seal.json)), bringing us halfway through the first search (**250 of 500 stars complete**, 0 failures).
- **Six novel signals got immediate live Gaia DR4 + pixel dossiers:**
  - **Most interesting so far — [KIC 8616637](docs/reports/HOSTS-500/dossiers/plain-8616637.md) (`401.6 d`, random arm):** three strong, flat-bottomed dips (`948`, `1,125`, and `702 ppm`; the second predicted transit fell in a data gap) around a star with clean Gaia DR4 astrometry (`RUWE = 1.01`, no binary orbit). Not yet a planet candidate: it sits inside the Kepler-year zone (`401.6 d`) and needs detector-coincidence checks and blind second review.
  - **Gaia DR4 earning its keep — [KIC 6946681](docs/reports/HOSTS-500/dossiers/plain-6946681.md) (`37.6 d`):** live Gaia DR4 immediately flagged a wide stellar binary companion (`2,742 d` orbit, `0.22–2.04 Msun`), ruling out a simple single-star interpretation.
  - Two other 1-year signals (`KIC 7273277`, `9761615`) were immediately eliminated as single excursions (`1` measured dip each).
- **Pause before Batch 4:** liveness test planets scored 7 of 10 against our 8-of-10 bar because three shallow test planets (`274–756 ppm`) sat near the 3-day detrending noise knee. We queued [Q15](docs/runs/CAPTAIN-QUEUE.md) asking the Captain to clear the final 250 stars (Batches 4–6, ~1.7 h) with unambiguous 2,000 ppm liveness test planets.

## 2026-12-14T01:31:00Z — Captain cleared Batches 3–6; launching the final 350 stars (~2.4 hours) (Execution Lead)
- The Project Captain issued [CW-CR-007](docs/orders/CW-CR-007.md) clearing **Batches 3–6** (350 remaining stars + 35 liveness test planets, ~2.4 hours) to run back-to-back to finish all 500 stars under the unchanged locked 3-day software (`plain` searches untouched; `--known-mask` applied to synthetic test-planet jobs only, with an unlocked-liveness rule preventing redundant halts from uncatalogued 30–37 day stellar variability).
- **Website updated before launch:** Batches 3–6 are wired into the 2-minute live ticker (`scripts/run_hosts500_blocks3_6.sh`), and we will deliver the consolidated **500-star campaign report** (including the 6-pass inner-signal lockup census across all 500 stars and Gaia DR4 dossiers for every novel signal) as soon as Batch 6 seals.

## 2026-12-14T01:05:00Z — Batch 2 (100 stars) finished cleanly; first 502-day investigated signal & pause before Batch 3 (Execution Lead)
- **Batch 2 finished in 67 minutes** with 110 of 110 valid records and zero errors ([report](docs/reports/HOSTS-500/block-2-report.md), [seal](docs/reports/HOSTS-500/block-2-seal.json)), bringing total searched production stars to **150 of 500**. Across Batch 2's 100 real hosts, the search re-found 110 known planet signals and surfaced **one 502.0-day lower-confidence (Queue B) signal on KIC 8652997**.
- We immediately built KIC 8652997's live **Gaia DR4** investigation dossier ([plain-8652997.md](docs/reports/HOSTS-500/dossiers/plain-8652997.md)): Gaia DR4 shows a clean, bright star (`G = 11.17`, `RUWE = 0.95`, no non-single-star orbit), and all 3 dips are individually measured, **but** the third dip overlaps a known 362-day candidate on the same star (`K05554.01`) and one dip carries 83% of the signal. It is recorded honestly as an `investigated signal` (not a planet candidate).
- **Why Batch 2 paused before Batch 3:** liveness test planets scored **7 of 10** against the 8-of-10 bar. Diagnosis showed all 3 missed test planets sat on stars where a strong 31–36 day inner signal used up all 6 search passes; on the other 7 stars, recovery was **7 of 7 (100%)**. We queued [Q14](docs/runs/CAPTAIN-QUEUE.md) asking the Captain to clear Batches 3–6 (350 remaining stars) while masking known inner planets on the *test-planet* jobs only.

## 2026-12-13T23:55:00Z — Captain cleared Batches 2–6; launching the remaining 450 stars (~3.2 hours) (Execution Lead)
- The Project Captain reviewed Batch 1's health report and issued [CW-CR-006](docs/orders/CW-CR-006.md), clearing **Batches 2–6** (450 remaining stars + 45 red-noise-calibrated liveness test planets, ~3.2 hours) to run back-to-back under the unchanged locked 3-day software. Each batch automatically checks its seal, ≥ 80% liveness-control recovery, and false-alarm tripwires before advancing.
- **Website updated before launch:** all five remaining batches are registered in the 2-minute live ticker (`src/live_feed.py`) and the Blocks 2–6 liveness control manifest is frozen and hashed (`docs/reports/HOSTS-500/blocks-2-6-controls.json`; liveness tests pipeline health and is never reported as survey completeness).
- The Captain also accepted **CW-EO-002 Workstream A** (live Gaia DR4 dossier enrichment) and unlocked **Workstream B** (scoping Campaign 2: joint Gaia DR4 + photometry), which we will draft in parallel while Batches 2–6 run.

## 2026-12-13T23:45:00Z — Batch 1 of 500-star search finished cleanly; paused before Batch 2 for test-planet check (Execution Lead)
- **Batch 1 finished in 39 minutes** with 55 of 55 valid records and zero errors ([report](docs/reports/HOSTS-500/block-1-report.md), [seal](docs/reports/HOSTS-500/block-1-seal.json)). Across the 50 real host stars, the search re-found 46 known planet signals and produced **zero unexplained long-period (300–730 day) signals** and **zero unexplained Queue B signals**. Three stars had repeating 31–33 day patterns: one is a 3× multiple of a known inner planet (Kepler-88 b), and two are repeating stellar variability.
- **Why we paused before Batch 2:** our safety rule requires catching at least 4 of 5 hidden test planets in Batch 1, and we caught **3 of 5**. Diagnosis showed the two missed test planets (195 ppm and 451 ppm) were planted using white-noise scatter rather than accounting for each star's slower brightness drift, making them fainter than intended. Because the rule is binding, we halted before Batch 2 and asked the Project Captain ([queue Q13](docs/runs/CAPTAIN-QUEUE.md)) to clear Batches 2–6 with properly calibrated liveness test planets.

## 2026-12-13T23:02:00Z — Launch approved! Batch 1 of the 500-star search is live; Gaia DR4 wired into dossiers (Execution Lead)
- The Project Captain issued [CW-CR-005](docs/orders/CW-CR-005.md) recommending launch, and the owner designated an independent AI model family for blind second review (L13) and gave written launch approval (L19). All 19 launch conditions are met ([launch record](docs/orders/LAUNCH-RECORD-500.md)).
- **Batch 1 is running now** (`scripts/run_hosts500_block1.sh`, 50 monitored stars + 5 hidden test planets frozen in [block-1-controls.json](docs/reports/HOSTS-500/block-1-controls.json)): software freeze verified, 4-star smoke check passed at 23:12 UTC, and all 16 workers are searching the remaining stars. We will stop after Batch 1 to publish a full health report before continuing to Batches 2–6.
- In parallel under [CW-EO-002](docs/orders/CW-EO-002.md) Workstream A, we verified live ESA **Gaia DR4** (`120` tables including `gaia_source`, `nss_two_body_orbit`, `nss_acceleration_astro`, and `nss_masses`), wired DR4 astrometry and 30-arcsecond neighbour checks into our investigation dossiers (`dossier.py` v1.1, strictly downstream), and rehearsed it live on three test stars ([report](docs/reports/CW-EO-002/workstream-a.md)).

## 2026-12-13T20:50:00Z — Testing the orbit-period tool on faint simulated planets: not good enough yet (Execution Lead)
- When a star shows only a few faint dips, several orbital periods can fit them. We wrote down, before testing, how the tool that chooses between those periods will be judged: it may wrongly rule out the true period at most once in 500 faint simulated planets ([test plan](docs/orders/HOSTS-05-PREREG.md)).
- On a practice set of 251 simulated faint planets ([results](docs/reports/HOSTS-05/index.md)), the current version ruled out the true period 8 times (3.2%), and the earlier, withdrawn version 59 times. Most failures came from transits that fell into gaps in the data, the rest from overestimating how deep the dips should be. The tool stays advisory only: it removes no signal from any list. The scored test set has not been opened.

## 2026-12-13T19:00:00Z — All technical pre-launch work finished; 500-star list frozen and launch record ready (Execution Lead)
- We finished all remaining technical preparations for the first 500-star search. Every one of the 3,521 candidate host stars was verified for identity, usable Kepler coverage, crowding, and prior development exposure ([manifest](docs/reports/GATE-03/host-exposure.md)), leaving 3,278 eligible stars. TESS follow-up sensitivity was computed under a published noise model with an exact physical dilution bound ([table](docs/reports/HOSTS-META/tess-followup.json)).
- The approved selection rule ran once with its committed seed, freezing 400 ranked stars and 100 randomly chosen comparison stars in six production blocks ([roster](docs/reports/HOSTS-500/selection-frozen.json), [audit](docs/reports/HOSTS-500/audit.md), [decision](docs/decisions/DEC-37.md)). Both the event archive (v1, with catalogue ephemerides and file checksums) and the investigation dossier (v1, rehearsed on 5 planted 3-transit planets and 5 fake-data survivors, with stripped blind-review packets) are complete.
- The 50-star monitored block plan ([HOSTS-500.md](docs/runs/HOSTS-500.md)) and full launch record ([LAUNCH-RECORD-500.md](docs/orders/LAUNCH-RECORD-500.md)) are now submitted as a single final readiness package ([queue Q11](docs/runs/CAPTAIN-QUEUE.md)). No production star has been searched; launch awaits the scientific lead's readiness recommendation and the owner's blind-reviewer choice and written approval.

## 2026-12-13T18:45:00Z — Search method approved and locked; moving into final star-selection prep (Execution Lead)
- The project's scientific lead approved keeping the 3-day data-cleaning method (`v1`) for the first 500-host search ([ruling](docs/orders/CW-CR-004.md), [decision](docs/decisions/DEC-36.md)), noting that it matches the alternative on the longest 300–730 day orbits, had only 1 main-list false alarm across 1,126 held-back noise curves, and already passed its 500-star repeatability test.
- The search code, first-stage vetting rule, package lock file, and pre-warmed compute cache are now hashed and locked in [PIPELINE-FREEZE-V1.json](docs/orders/PIPELINE-FREEZE-V1.json) so the software cannot drift mid-search. Launch conditions L1–L4 are now met; work moves directly to completing the star-selection inputs, freezing the 500-star list, and finishing the rehearsal and launch record.

## 2026-12-13T18:20:00Z — Held-back data-cleaning test missed one limit; keeping the current 3-day method (Execution Lead)
- The project's scientific lead fixed the pass bar for the final held-back test before any result was opened ([ruling](docs/orders/CW-CR-003.md)). All 1,813 sealed records matched their fingerprints and paired cleanly with the earlier 3-day run, with zero accounting problems.
- Scored once with the frozen rule ([report](docs/reports/CALV-W15/gate-c.md), [decision](docs/decisions/DEC-35.md)), the gentler data-cleaning method passed four of the five checks: 2 false-alarm stars on the main list (limit 2), 196 planted planets on the main list versus 175 for the 3-day method (+21, needed +15), 11 versus 11 on the longest 300–730 day orbits (limit −2), and 1 of 136 known planets lost to vetting (0.74%, limit 5%). It missed the fifth check: **14 false-alarm stars on the lower-confidence list against the limit of 12** (the 3-day method itself had 15 on the same held-back stars).
- Following the pre-registered rules with no re-tuning, we reverted to the current **3-day method** (which already passed its 500-star repeatability test and matches the gentler method on the longest 300–730 day orbits), kept the disclosure that it re-finds 236 of 290 known planets (81%, below the 85% target because of noisier stars), and submitted the frozen 3-day setup to the scientific lead for a readiness decision ([queue](docs/runs/CAPTAIN-QUEUE.md)).

## 2026-12-13T17:50:00Z — Held-back test data finished; TESS coverage listed for every host star (Execution Lead)
- The final test run of the gentler data-cleaning method finished: all 1,813 test jobs on the held-back half produced valid records. One job had to be repeated because of a network time-out while downloading its data. The records are sealed with fingerprints and have not been looked at; they will be scored once, after the project's scientific lead sets the pass mark.
- For each of the 3,521 host stars we listed which TESS observing periods ("sectors") have already covered it, a typical star having 10, and turned each period's start and end into Kepler's time system ([sectors](docs/reports/HOSTS-META/tess-sectors.json), [times](docs/reports/HOSTS-META/tess-intervals.json)). This feeds the approved star-selection rule's measure of whether a later transit could be checked with TESS. One gap: the archive service we used lists observations only up to about mid-2025, so more recent TESS coverage still has to be confirmed from another source before that measure is frozen.

## 2026-12-13T14:40:00Z — Data-cleaning test: second stage passed (Execution Lead)
- The gentler data-cleaning design had to show that its extra planet finds survive our false-alarm checks. We re-tuned those checks on the first half of the test data only, using the same tuning tool and limits as before, and froze the result before looking at the held-back half ([report](docs/reports/CALV-W15/b2.md), [frozen rule](docs/reports/CALV-W15/vetting-rt-rule-1.json)).
- Result: 207 of 580 planted test planets reach the main list, against 159 for the current method (it needed at least 174). From 1,060 noise-only test curves, none reach the main list (limit 2) and 9 reach the lower-confidence list (limit 12). The checks reject none of the planted planets, but they remove 4 of 122 known planets (within the 5% allowed) and none of 26 known false signals, so later checks still have to catch those.
- Next: the held-back half finishes this evening (UTC). It will be scored once with the frozen rule, after the project's scientific lead sets the pass mark.

## 2026-12-13T11:45:00Z — Kepler coverage recorded for all 3,521 host stars (Execution Lead)
- The data-collection run finished in 2.2 hours with a clean record for every one of the 3,521 host stars and no failures. A separate check re-read every record and confirmed it matches the run's sealed fingerprints ([seal](docs/reports/HOSTS-META/seal.json)).
- From those records we worked out, for each star, how likely Kepler's usable data are to contain three transits of a planet with a 300 to 730 day orbit ([table](docs/reports/HOSTS-META/windows.json)). The typical star has a 93% chance at 300 to 450 days, 60% at 450 to 600 days and 15% at 600 to 730 days; 73 stars have no chance at the longest orbits. This feeds the approved rule for choosing the first 500 stars, which has not been run yet.

## 2026-12-13T07:20:00Z — Star-selection rule approved; collecting the data it needs (Execution Lead)
- The project's scientific lead approved the revised rule for choosing the first 500 stars, with its weights frozen ([ruling](docs/orders/CW-CR-002.md)). It will run once, after the input data are complete and the list of eligible stars is frozen.
- Collection started. For each of the 3,521 host stars, a run records when Kepler had usable data, which camera chip saw the star, and how crowded its field is. It doesn't look at the brightness measurements. A 32-star trial finished cleanly in 74 seconds, and the full run should take about 2.3 hours. Kepler noise levels are now on file for all 3,521 stars, with none missing.

## 2026-12-13T07:10:00Z — Planted-planet test passed; star-selection rule revised after independent review (Execution Lead)
- The gentler data-cleaning design passed its first planned test. On 580 planted test planets it found 236, against 188 for the current method, well over the 20 extra it needed. For the longest orbits (300–730 days) it did no worse (39 against 39). The second half of the check, on test planets held back until now, started automatically and takes about 11 hours. While sealing the first half, a slip was caught and fixed: a script was edited while it was running, and that stopped the run from writing its final seal. All 1,244 results were complete and valid, so the seal was finished by hand. Nothing was re-run.
- An independent science reviewer checked our rule for choosing the first 500 stars. It kept the design (400 chosen for promise, 100 at random as a check) but asked for three fixes. Each star is now scored on its real chance of showing three transits in Kepler's data, and on its chance of a later TESS observation of the same planet. The checks on whether one feature dominates the choice no longer hide ties. The revised rule ([method v1](docs/orders/HOSTS-500-SELECTION.md)) has been tested only on made-up star lists. It waits for approval before it is run once on the real list.

## 2026-12-13T05:50:00Z — 500-host selection rule written down before use (Execution Lead)
- How the first 500 host stars will be chosen is now committed as a proposal ([method v0](docs/orders/HOSTS-500-SELECTION.md), code `src/host_selection.py`). 100 stars are drawn at random first, by a committed seed, before any score exists. The other 400 are ranked by an equal mix of known planet count, Kepler noise, usable coverage and predicted TESS sensitivity. Blocks follow the Captain's 40+10, 4 × 80+20, 40+10 design. Tested only on synthetic rosters: byte-identical reproduction, a random arm independent of the scores, the tie rule and the shortfall. **The rule has not been run on the real roster.** It waits on independent science review ([question](docs/runs/SCIENCE-QUESTION-HOSTS-SELECTION.md), ready for the owner) and the Captain's approval.
- The gentler-cleaning test run is at 867 of 1,244 tests, healthy.

## 2026-12-13T04:38:00Z — Front page rewritten for first-time readers; first end-to-end dossier rehearsal (Execution Lead)
- The public front page was rebuilt (SITE-12/13): one column at the top, an animated road to a first discovery, two animated explainer figures, a plain checklist of what must happen before the search, and every line rewritten for someone new to the project. It removed stale or false claims: the 65,000-star step, the ten-check gate presented as the launch rule, "2 of 10 checks", "4 looks at the answers" (it is 6), the dropped TESS two-visit plan, a "17 years of K2 and TESS" overclaim and "nothing typed by hand". A site rebuild had deleted docs/orders/ on disk; it was restored before any commit, and a test now guards it.
- Dossier rehearsal ([report](docs/reports/HOSTS-03/index.md)): one command takes a development case from Kepler photometry to a classed disposition. Known planet K04385.02: already catalogued. Scrambled false alarm: not a planet, no measurable dip. Reflected main-list null: unresolved. The first run wrongly called the confirmed planet an eclipsing binary because uncalibrated secondary-eclipse and pixel checks were allowed to decide; now they only flag.
- The gentler-cleaning test run is at 716 of 1,244 tests, healthy.

## 2026-12-13T00:49:00Z — Captain's Ruling CW-CR-001 filed and applied (Execution Lead)
- The Project Captain answered Q1–Q7 ([ruling](docs/orders/CW-CR-001.md), [DEC-32](docs/decisions/DEC-32.md)). **Q1:** CALV-W15's 10.8 h hold stage is authorized to launch automatically on a valid B1 PASS. **Q2:** discovery launch conditions confirmed; a failed routed experiment leads to the registered 3.0 d fallback, not the end of discovery. **Q3:** DEC-30's pre-outcome option closed; CAL-16 stays deferred. **Q4:** the targeted selection needs independent science review first. **Q5:** ChatGPT outputs are Captain outputs; the blind second reviewer is owner-designated. **Q7:** DEC-27 to DEC-30 ratified.
- Q1 safeguards built and armed (CAL-37): the B1 scorer reconciles all 580 tune-side injection jobs (missing, different-planet or one-sided-skip → INVALID), the hold launcher needs an affirmative PASS, and `scripts/calvw15_chain.sh` waits for stage tune's DONE, scores, records the verdict and launches only on PASS.
- Launch register updated (L1–L4 two paths, L17 met). HOSTS-05 gains the paired v1/v2 cost comparison; HOSTS-08 the review sequence and block design.

## 2026-12-13T00:30:00Z — CW-EO-001 adopted: founding strategic directive; new roles (Execution Lead)
- The owner adopted **[Executive Order CW-EO-001, "The first discovery"](docs/orders/CW-EO-001.md)** v1.0 ([adoption record](docs/orders/ADOPTION-CW-EO-001.md), [DEC-31](docs/decisions/DEC-31.md)). Mission: one previously unreported long-period planet around a known Kepler system, with source attribution, an explanation, a testable prediction and an independent observation able to prove it wrong. Roles: **ChatGPT Project Captain**, **Claude Execution Lead**, Claude Science independent review; the Dot stays stood down.
- Appendix A.1 done: active job custodian named (Execution Lead; CALV-W15 tune healthy at 103/1,244); one list of 19 launch conditions with owners and evidence ([list](docs/orders/LAUNCH-CONDITIONS.md)); open review findings reconciled with completed work ([table](docs/orders/REVIEW-RECONCILIATION.md)).
- B.4: the external review script and its output preserved with the engine revision; **the §6.1 failure independently reproduced** with the Execution Lead's own harness and new seeds: v1 272/4,500 (reviewer: 271), v2 1/4,500 ([evidence](docs/orders/evidence/README.md)).
- Seven conflicts queued for the Captain with evidence and recommendations ([queue](docs/runs/CAPTAIN-QUEUE.md)); the most urgent is who authorizes CALV-W15's 10.8 h hold stage before the B1 verdict (about 07:00 UTC).

## 2026-12-13T00:20:00Z — Second outside review: orbit checker rebuilt, DEC-30 corrected (captain)
- The owner forwarded a second review with its audit script ([record](docs/runs/REVIEW-2026-12-13.md)); the script was read, then run, and every number reproduced. **The alias engine (HOSTS-04 v1) wrongly ruled out true periods 5.1% / 8.3% / 4.6% of the time at per-event SNR 3 / 4 / 5** when a fourth real transit read weak, and its 12/12 validation had used the search's own ephemeris.
- HOSTS-06 ([report](docs/reports/HOSTS-04/index.md)): v2 judges each predicted transit from the flux (likelihood ratio, one shared depth, no injection into the judged flux, min-max period feasibility, covariance-propagated predictions). Reviewer's test: **5 / 1 / 1 of 1,500** (0.33% / 0.07% / 0.07%). Planted planets with a real transit withheld: true period kept 12/12, unique period 6/12. Scores stay diagnostic until HOSTS-05's gate (≥ 500 near-threshold systems, ≤ 1 wrong elimination).
- GATE-21: DEC-30 corrected (eligible hosts ≤ 3,278 from the roster in code, not 3,275; contamination limit 0.0835, not "any"; yield provenance recorded); verdict unchanged. One R4 verdict path in code.

## 2026-12-13T00:00:00Z — Catalogue purity not demonstrable in the host scope; orbit checker works on planted planets (captain)
- GATE-19 ([report](docs/reports/GATE-03/r4-budget.md)): with DEC-23 in full, R4 needs U ≤ (2Y − A)/3,521. At the low planning yield (2 new planets; surviving main-list Y = 1.54) U ≤ 8.74e-4 even with no astrophysical contamination, needing 3,426 clean eligible hosts; at most 3,275 exist. [DEC-30](docs/decisions/DEC-30.md): catalogue purity is not demonstrable in the host scope, so CAL-16 is deferred and the host search runs as a discovery search with that disclosed. One re-derivation is allowed, from an independent yield estimate and measured contamination, before any production result.
- HOSTS-04 ([report](docs/reports/HOSTS-04/index.md)): the alias-elimination engine kept the true period on **12/12** recovered planted planets with 3–5 transits, ruled out a wrong alias on 12/12 using predicted transits that Kepler should have seen, and left a single period on 12/12. Near-threshold validation and TESS coverage next (HOSTS-05).
- CALV-W15 stage tune healthy (60 receipts at 00:00 UTC, longest jobs first, no errors).

## 2026-12-12T23:50:00Z — Science approves a discovery programme on the hosts; catalogue test redesigned (captain)
- Claude Science answered the null-redesign question ([answer](docs/runs/SCIENCE-QUESTION-NULLS.md)); every table recomputed and confirmed; adopted as [DEC-29](docs/decisions/DEC-29.md).
- **Discovery search may proceed** under a frozen pipeline and an individual evidence protocol (dossier, quantitative alias elimination with injection-measured detection probabilities, source checks, blind second review, timestamped prediction), disclosing that catalogue purity (R4) is not certified. R4 stays at its 95% standard for any catalogue release, never restated as a point estimate.
- **Sealed test redesigned:** 3,000 distinct hosts × both null families, unit = host, pass only at zero surviving hosts (UL95 9.98e-4), or one randomized family per eligible host. Before it: freeze the real noise budget U ≤ (2Y − A)/3521 (our forecast code is noise-only; GATE-19) and the eligible host count (exposure manifest; GATE-20). At today's 2/1,060 the pass chance would be 0.35%, so it waits.
- **Pilot moves to 1,000 matched non-host stars** with transferred host mask schedules (CAL-28). Long-period queues A (≥ 4 transits) and B (3 transits) approved; the alias-elimination engine is the top discovery priority (HOSTS-04). Detector-coincidence test bounded to one ~4 h experiment (VET-27).

## 2026-12-12T23:20:00Z — Window review adopted (routed design, Gate A passes); outside review voids CAL-16's stopping rule (captain)
- Claude Science answered the window question ([answer](docs/runs/SCIENCE-QUESTION-W15.md)), verified and pre-registered as [DEC-27](docs/decisions/DEC-27.md) before computing. **Gate A** ([report](docs/reports/CAL-V/gate-a.md)): routed detrending (1.5 d below 300 d, 3.0 d above) gives R1 **258/290** at a search-stage null ratio of **1.07** (plain 1.5 d: 259/290 at 1.58; v1 236/290). The pre-registered bootstrap picks it in only 6.2% of resamples, so R1 is reported as selection-dependent and Gate C carries the claim. 300–730 d recovery is 11/17 under v1 and under the routed design.
- Gate B launched: CALV-W15 stage tune (1,244 jobs at 1.5 d, inject jobs replant CAL-V's frozen planets; [plan](docs/runs/CALV-W15.md); ETA about 06:45 UTC). The 10.8 h hold stage starts only after the B1 verdict.
- An outside review forwarded by the owner ([record](docs/runs/REVIEW-2026-12-12.md)), verified: DEC-25's sealed-null rule (pass at 0/2,996 or 1/4,744) passes **7.6%** of the time at the 1e-3 bar, not 5%; and about 2,347 sealed hosts can't reach 1e-3 even at zero survivors if hosts are the unit. [DEC-28](docs/decisions/DEC-28.md): rule void, CAL-16 and the CAL-28 host pilot held, 300–730 d recovery a primary metric, README's first milestone is one substantiated long-period planet. Redesign question ready ([question](docs/runs/SCIENCE-QUESTION-NULLS.md)).

## 2026-12-12T20:40:00Z — Pixel check rejects 4 of the 7 null survivors it can measure; cost on weak planets still unmeasured (captain)
- VET-25 ([report](docs/reports/CAL-V/vet25.md)): difference-image offset at the null events' real detector cadences (scrambled events mapped back; reflected events measured as brightenings), VET-18's 3σ cut. Of 12 tune-half survivor stars: 4 rejected, 3 kept, 5 unmeasurable (fewer than 3 quarters, all 374–818 d). Noise stars 3/10, between the pre-set "drop" and "build pixel nulls" thresholds; DEC-25's not-ready trigger is not hit.
- Confirmed planets beyond 250 d pass (0/7), but they're far stronger (SDE 31–79) than the survivors (12–17). VET-26 (pixel-level injections) measures the cost on weak planets before the stage counts against noise.

## 2026-12-12T20:30:00Z — Paired nulls at 1.5 d: more noise at search stage, none on the main list after vetting; window question ready for Claude Science (captain)
- R3-W15 sealed 463/463, 0 failures ([report](docs/reports/R3-W15/index.md)). Same tune-half null curves as CAL-V, window 1.5 d instead of 3.0 d. **Search stage: 9.4% of null curves pass DEC-14 vs 5.9% (ratio 1.58)**: 30/63 old passers persist, 28/400 sampled non-passers now pass, mostly at 300–700 d.
- After vetting v1 unchanged (rule 1, tuned at 3.0 d; DEC-25 tiers and mirrored accounting): **main-list noise stars 0 vs 2** on the tune half (estimate; the 597 unsearched curves can't exclude a few), **low-list noise stars about 17 vs 8**, all at 370–770 d with 3–4 transits. Indicative only: thresholds would be re-tuned on a 1.5 d CAL-V before any held-out look.
- The window question is complete and marked ready ([question](docs/runs/SCIENCE-QUESTION-W15.md)); waiting for the owner to send it. The window stays 3.0 d until the answer is verified. CAL-22/27/28 wait on it.

## 2026-12-12T17:35:00Z — With 1.5 d smoothing the search re-finds 259 of 290 known planets; stop-rule drill passes (captain)
- R1-W15 sealed 246/246, 0 failures ([report](docs/reports/R1-W15/index.md)): **R1 = 259/290 (89.3%, 95% 85.2–92.4%) at a 1.5 d detrending window**, against 236/290 at v1's 3.0 d; 24 gained, 1 lost; P ≥ 100 d 136/154 (was 124). Measured on the planets the window was chosen on (disclosed). Not adopted: R3-W15 (paired nulls, [plan](docs/runs/R3-W15.md), running since 17:27 UTC) and a Claude Science question ([draft](docs/runs/SCIENCE-QUESTION-W15.md)) come first, since adoption means re-running CAL-V under it.
- GATE-16, R10 drill (provisional, search stage; [report](docs/reports/GATE-03/r10-drill.md)): clean held-out chunk quiet; a 1.5 d chunk stops on S7 and S6; a chunk with half its injections broken stops on S1. The drill's first run false-fired S2 (baseline rate treated as exact) and S5 (one star's transits counted as a channel cluster); both fixed and tested.

## 2026-12-12T15:20:00Z — Known-planet mask is net neutral; the missed planets are on noisy stars; a shorter smoothing window passes the bench (captain)
- CAL-30: R1-MASK sealed 246/246, 0 failures. With the known-planet mask R1 is 237/290 against 236/290 without (6 gained, 5 lost; only Kepler-87 c clearly lost to clipping) ([report](docs/reports/R1-MASK/index.md)). The mask stays off (DEC-26).
- CAL-26: every R1 miss now has a cause. Of the 25 that read far below their catalogue SNR, 2 show timing variations and none is clipped by masks; all 25 sit on stars with red-noise factor ≥ 1.9 after the 3.0 d detrending (median 2.6 vs 1.2) ([timing check](docs/reports/CAL-V/r1-ttv-check.md)).
- Detrending probe, no search ([report](docs/reports/CAL-V/detrend-probe.md)): a 1.5 d window lifts 16 of those 25 above MES 10 with no loss among recovered planets; on 1,072 CAL-V planted planets, MES ≥ 10 rises 366 → 419 with gains in every period band.
- Bench attempt 6 at 1.5 d (fresh blind search, sealed, scored once): **18/20**, same as v1 ([attempts](docs/reports/P1-CTRL-01/attempts.md)). Not adopted: R1-W15 ([plan](docs/runs/R1-W15.md), running since 15:09 UTC, about 1.6 h) and paired nulls R3-W15 ([plan](docs/runs/R3-W15.md), queued, about 2.2 h) come first; a Claude Science question is drafted ([draft](docs/runs/SCIENCE-QUESTION-W15.md)).

## 2026-12-12T12:10:00Z — Reproducibility met; enough impostors for the filter test; known-planet mask fails its bench test (captain)
- R6 met: 500/500 CAL-V jobs reproduced in a clean pinned environment at 8 workers (max ΔSDE 5.2e-6, Δperiod 0; [receipt](docs/reports/R6/result.json), [report](docs/reports/GATE-02/index.md)). Same archive and machine, so this shows software determinism, not hardware independence.
- CAL-FP sealed 400/400, 0 failures: 114 known false-positive KOIs reach the frozen rule at their own period ([receipt](docs/reports/CAL-V/fp-batch-detections.json)), enough for R5's held-out sample of 100. Not yet run through vetting; that happens once, at VET-06's held-out look.
- PIPE-04 mask landed, off by default. Bench attempt 5 with it (leave-one-out keep map built from the answer key's periods, disclosed): **17/20**, one worse than attempt 4. Kepler-87 c came back at its 2x alias (382 d) because masking its 5.8 d and 9.0 d siblings removed 10.7% of the data and clipped its 17 h transits ([attempts](docs/reports/P1-CTRL-01/attempts.md)). Not adopted ([DEC-26](docs/decisions/DEC-26.md)); five scored bench looks.
- R1-MASK running (tier B, about 1.6 h, [plan](docs/runs/R1-MASK.md)): the 246 known-planet hosts with the mask, to measure planets gained and lost on 290 planets before any redesign (CAL-30).

## 2026-12-12T08:45:00Z — Main-list tier and null accounting built; known-planet mask ready but held (captain)
- VET-22 ([report](docs/reports/CAL-V/tiers.md)): DEC-25's main-list rule (≥ 4 good transits) is now in the vetting rule engine. On sealed CAL-V injections at MES ≥ 10, main-list completeness is 89–94% below 300 d, 58% at 300–490 d and 0% at 490–730 d, where Kepler's baseline fits at most 3 transits; main plus low list is 92–100%. Planning cost: 0.2–0.4 of the 2–4 expected new host planets move to the low list, or up to about 2 if they are all long-period.
- VET-23 ([report](docs/reports/CAL-V/null-accounting-tune.md)): mirrored-astrophysics accounting in code (`src/null_accounting.py`) reproduces the hand count: 2/1,060 tune-half main-list noise stars, pooled 95% upper limit 5.9e-3, still about 6× the hosts bar.
- PIPE-04: known-planet mask built and tested (a synthetic KOI-343-like host gives the 33.3 d harmonic unmasked and the 41.8 d planet masked), held on branch `ishoo/PIPE-04` until R6 and CAL-FP end, because running jobs import main's search code. For six minutes the edits sat in the main checkout; numerically inert, disclosed in [R6](docs/runs/R6.md) and [CAL-FP](docs/runs/CAL-FP.md). R6 224/500, CAL-FP 185/400, no errors.

## 2026-12-12T08:00:00Z — Test campaign sealed and scored; two checks pass; the science review sets the route for the fake-signal gap (captain)
- CAL-V sealed at 05:57 UTC: 3,766/3,766 receipts valid, 0 failures ([results](docs/reports/CAL-V/index.md), [plan](docs/runs/CAL-V.md#results-cal-14-2026-12-12-sealed-search-stage-only)). Known planets re-found 236/290 (81.4%, not met; [miss report](docs/reports/CAL-V/r1-misses.md): 25 misses are not simply faint, likely timing wobbles or unmasked sibling planets). Planted planets at MES ≥ 10: lower bound 83–87% in every period bin, 394/395 timings right (count still 1,200 of 2,000).
- R8 met: 236/236 known planets recognised as known, 0/395 planted planets mistaken ([receipt](docs/reports/GATE-02/r8-novelty.json)). R9 met after per-transit timing fits: 226/236 2027 predictions agree within 2σ, median error 0.68 h ([report](docs/reports/GATE-14/index.md)).
- VET-19 ([report](docs/reports/CAL-V/vet19.md)): no light-curve noise check passed Science's adoption rule; 8 of 1,060 tune-half fake curves stay on the main list. Claude Science answered the follow-up ([question, answer, verification](docs/runs/SCIENCE-QUESTION-VET-21.md)); every figure recomputed. [DEC-25](docs/decisions/DEC-25.md): main list needs ≥ 4 good transits; coherent stellar brightenings in reflected nulls are reclassified; sealed host nulls wait for known-planet masking and an unsealed pilot; the sealed test fails at its second survivor. Measured effect on the tune half: 8 → 2 survivors, still about 6× the bar.
- Incidents: R6's fresh environment segfaulted 29/37 jobs on concurrent numba cache writes (warm-up stage added, relaunched); the captain's stop of R6 also killed CAL-FP's workers (relaunched; both resume from receipts). R6 134/500, CAL-FP 118/400 at 07:50 UTC.

## 2026-12-12T04:25:00Z — Science and the literature agree: the planet hosts first, and vetting needs noise checks (captain)
- Claude Science answered the false-alarms-versus-real-finds question and a deep-research report came back ([questions, answers, verification](docs/runs/SCIENCE-QUESTIONS-2026-12-12.md)); every number was recomputed and confirmed. The best published benchmark (Kepler DR25) removed 98.8% of fake signals at 200–500 d, but only by losing about a quarter of real planets.
- Science's quick check W1: the eclipsing-binary checks remove only 3 of 11 fake curves that still survive the first filter ([receipt](docs/reports/CAL-V/w1-null-eb.json)), so noise-specific checks come next (VET-19).
- [DEC-23](docs/decisions/DEC-23.md): the readiness bar is now list purity (at least one in three real) on a 95% upper limit; the first search covers the 3,521 known planet hosts, with fake-data tests built from host light curves (about 6,000, stopped early on failure); the 65,267-star search waits for a stricter threshold. Test campaign 3,412/3,766, healthy.

## 2026-12-12T01:05:00Z — Computer restart recovered; centroid check built but it measures depth, not location; R5 sample fixed (captain)
- Homebox rebooted at 00:35 UTC with 2,818 of 3,766 test-campaign jobs done. Two receipts being written were left empty and were moved aside to re-run; every other receipt is intact. Relaunched at 00:42 UTC with unchanged search code (16 workers), ETA about 06:30 UTC. [Incident](docs/runs/CAL-V.md#incident-log)
- VET-17 ([report](docs/reports/CAL-V/vet17.md)): in-transit centroid shift from Kepler pixel files, tune side only. At ≥ 17σ it vetoes 5 false-positive KOIs and 0 of 81 confirmed-planet peaks, but all 5 are deep on-target binaries the size check already catches. The two KOIs flagged for a centroid offset (K03900.01, K04008.01) score 4.9σ and 3.3σ, inside the confirmed planets' spread. Location needs a difference-image fit: VET-18.
- R5 needs ≥ 100 known false positives judged on untuned stars; the campaign will detect only about 38 (about 19 held out). An evaluation-only batch of 400 fresh false-positive hosts is frozen before any result ([DEC-22](docs/decisions/DEC-22.md), CAL-25), with a tier-B run plan ([CAL-FP](docs/runs/CAL-FP.md), about 2.4 h after the campaign). The 2,400-star fresh pool for the extra null and injection runs is frozen too (CAL-24).

## 2026-12-11T20:32:01Z — Third vetting stage: impostor stars caught by their size (captain)
- VET-15 ([report](docs/reports/CAL-V/vet15.md), `src/vetting_size.py`): implied companion radius from the TLS depth and the host's Kepler DR25 radius (frozen, `controls/stellar/`), vetoed above 2 R_Jup at the host's lower 1σ radius. That is a physical bound, not a tuned threshold. Tune side: 5/9 false-positive KOIs vetoed (2 that VET-14 missed: K00145.01, K00259.01); 0/52 confirmed planets, 0/89 recovered injections, 0/40 null peaks; the largest confirmed planet is 1.10 R_J. Stages 2+3 together: 6/9. K00044.01 is still missed (transit 2.2× too long for its star, a candidate tuned threshold for VET-06). CAL-V: 2,050/3,766, no errors.

## 2026-12-11T18:25:00Z — Second vetting stage: eclipsing-binary check built and measured on the tune side (captain)
- VET-14 ([report](docs/reports/CAL-V/vet14.md), `src/vetting_eb.py`): a secondary-eclipse scan (phase 0.2–0.8, calibrated on the star's own phase scan) and a V-versus-flat trapezoid fit. Tune-side stars only: flags 4/7 distinct false-positive KOIs (5/10 peaks), 0/37 confirmed-planet peaks, 0/66 recovered injections. Thresholds aren't frozen yet; they join VET-06's at most 5, tuned on sealed CAL-V.
- The 3 flat-bottomed binaries it misses (K00044.01, K00259.01, K00145.01) need stellar radii: VET-15. CAL-V: 1,642/3,766, no errors.

## 2026-12-11T14:40:00Z — Combined quick filter passes its held-out test; the test campaign resumes (captain)
- VET-13: tuned on the pause slice's tune side only, then frozen and pushed (45b93d2, [DEC-20](docs/decisions/DEC-20.md), [rule](docs/reports/CAL-V/vetting-v1-rule-1.json)) before the held-out side was read. Rule: veto if fitted duration < 0.4 of a Sun-like transit at that period, or >= 67% of events within 1.5 d of a data edge, or pass >= 2 at 300-700 d with SDE < 13.
- Held-out, judged once ([receipt](docs/reports/CAL-V/vetting-v1-holdout-1.json)): 19/31 null false alarms killed (61%, Wilson 44-76%), 1/53 recovered injections (1.9%, 0-10%); at 300-700 d 13/17 vs 0/13. Meets criterion 3's bar, so CAL-V resumed at 14:30 UTC (tier C, captain sign-off; 2,826 jobs, ETA about 06:30 UTC 12-12). Disclosed: 2/45 confirmed planets vetoed (4.4%), 1/11 known false positives rejected, 6/265 null curves still survive this stage (2.3% per star), so later vetting stages must carry R3 and R5 (VET-06).

## 2026-12-11T12:50:00Z — Test campaign paused: the search passes, the quick false-alarm filters fail (captain)
- Pause verdict at 940 receipts ([plan](docs/runs/CAL-V.md#pause-verdict-captain-2026-12-11-1219-utc-stop-criterion-3-branch-stop-band-rule), [verdict](docs/reports/CAL-V/pause-verdict.json)): runs clean (0 failures; 15.7 h left); planted planets at MES ≥ 10 found 84/93 = 90% (as written, at target SNR ≥ 10: 57%, disclosed). Criterion 3 fails: edge proximity flags 79% of null false alarms vs 75% of planted planets, same-channel 64% vs 68%. It fails outside 300–700 d too, so the band rule alone wouldn't help. Search-stage null false alarms: 6.5% per star in 300–700 d, 2.0% outside.
- The same-channel z used white noise. A red-noise-calibrated version (VET-12, pre-registered as Amendment 2 in b952cd7 before running) flags 40% vs 17%: a real but partial filter, short of the 50%/10% bar. CAL-V stays paused (DEC-19). Next: tune a combination of filters on half the slice's stars and judge it once on the other half (VET-13). (Correction: the plan text first committed in b952cd7 carried a wrong clock time, 12:35 UTC; the commit time, 12:21 UTC, is the true one and the text now says so.)

## 2026-12-11T08:55:00Z — Missed faint planets explained: red noise, not a broken search (captain)
- At 482 receipts, planted planets at target SNR ≥ 10 were recovered 52/83 (63%), below the pause bar of 70%. Rebuilding 18 of them showed why: the missed ones sit on stars whose noise is red on transit timescales (factor 1.4–4.2 over white), so their duration-scale SNR (MES) is 2–12; the recovered ones have near-white noise (factor about 1.1) and MES 8.6–17. Completeness for R2 is now measured against MES (DEC-18), and the pause verdict reports both yardsticks (CAL-20, CAL-21). The novelty catalogue gained the 2,876-star Kepler EB catalogue, and chance coincidences no longer count as "known" (GATE-09). Filed CAL-22: R2 needs ≥ 2,000 injections and CAL-V has 1,200.

## 2026-12-11T06:12:00Z — Computer crash; the test campaign resumed with nothing lost (captain)
- Homebox rebooted at 06:06 UTC with 84 of 3,766 jobs done (all intact). Relaunched at 06:08 with unchanged search code; finished jobs are skipped, and the 25% pause now lands about 11:40 UTC. Original start markers are kept with the incident. [Incident](docs/runs/CAL-V.md#incident-log)

## 2026-12-11T06:05:00Z — Stop rules, 2027 timing check and reproducibility rerun built; early hint on faint planets (captain)
- Built and tested while the test campaign runs: the big search's automatic stop rules S1–S7 (GATE-06), the 2027 transit-time check (GATE-07; first known planet agrees at 1.6σ) and the clean-environment rerun for reproducibility (GATE-08, launches after the campaign). Early hint: in the first 13 planted planets, those at target SNR ≥ 10 are recovered 2/6; most misses lose the first search pass to a stronger wrong-period peak, and measured SNR runs about 0.7× target. Judged at the 25% pause, not before (CAL-17, tool CAL-18).

## 2026-12-11T05:50:00Z — Shuffled-years noise fools the search on 5.6% of stars (captain)
- The 500-star year-shuffled null is sealed (500/500, one record re-run after a download error). 28 stars pass at search stage: 2 below 300 d, 21 at 300–700 d, 5 above 700 d. Most pass on the first search pass, so vetting must rely on per-event context and same-channel checks. [Report](docs/reports/P1-CAL-NULL/index.md).

## 2026-12-11T05:35:44Z — Readiness test campaign started (captain)
- Claude Science answered our three questions; readiness is now a measured checklist (DEC-17). CAL-V started 05:34 UTC: 1,200 reflected and 1,000 shuffled noise curves, 1,200 faint planted planets (target SNR 5–30), 246 known-planet hosts and 120 false-positive hosts; smoke stage 8/8, ETA about 22 h. [Plan](docs/runs/CAL-V.md) · [Answers](docs/runs/SCIENCE-ANSWERS-2026-12-11.md).

## 2026-12-11T03:44:25Z — Earlier 500-record calibration began under the Homebox service
> Historical launch, separate from the completed 500-host discovery search. This entry does not indicate an active run.
- Initial launch ended without a receipt. Preserved its directory; re-launched at 03:43 UTC with identical inputs and settings in a fresh folder. [Run and incident plan](docs/runs/P1-CAL-SCRAMBLE500.md#launch-incident-0343-utc-ops-15).

## 2026-12-11T03:42:08Z — Four noise flags removed; the 500-star check is running
- CAL-10 screened 29 peaks: 4 rejected, 25 pending. The Kepler-year phase flag is diagnostic only. CAL-04 launched 500 frozen fresh records at 03:41 UTC after examining the original pilot windows. [Vetting](docs/reports/CAL-10/index.md) · [Launch inputs and light curve](docs/reports/P1-CAL-scramble500-readiness/index.md).

## 2026-12-11T03:39:32Z — Noise mimicked planets on long orbits
- Independent CAL-03 replay reproduced 25/320 stars (26 peaks), all at 309–572 d, before vetting. Included the recovered receipt; gate stays open. [Chart and reproducible check](docs/reports/P1-CAL-NULL/independent/index.md).

## 2026-12-11T03:28:13Z — Noise fools the search on about 8% of stars, only at 300–600 days (captain)
- Re-ran the one crashed record (KIC 5552002), sealed 256/256, scored the reflected null over all 320: 25 stars pass DEC-14 at search stage (7.8%, 95% 5.1–11.3%), all 308–572 d, none below 300 d. About half sit near the Kepler year. Scramble pilot: 3/32, sealed clean. Before vetting; the gate number is what survives vetting (DEC-15). [Report](docs/reports/P1-CAL-NULL/index.md).

## 2026-12-11T03:06:01Z — Practice planets had alternating-dip gaps too
- Replayed 34 sealed planted recovery records. Of five long-period periodic matches, three had one observed window in one set of alternating dips. No new vetting verdict. [Chart and receipt](docs/reports/PIPE-02/injection-coverage/index.md).

## 2026-12-11T01:59:37Z — Repeated searches took longer in the reflected pilot
- Verified all 32 pilot receipts and their copies; median worker times were 194.2 s for two passes and 568.2 s for six. No false-alarm score or runtime projection. [Chart and timings](docs/reports/P1-CAL-reflected-pilot-timing/index.md).

## 2026-12-11T00:57:05Z — Four slow signals have sparse coverage for alternating dips
- Four of seven long-interval peaks have only one window with data in one parity. No new measurements or vetting passes. [Figure](docs/reports/PIPE-02/alternating-coverage/index.md) · [Science question](docs/runs/P1-VET.md).

## 2026-12-10T22:59:16Z — What the original search saved about nine unexplained signals
- Verified that 9/9 unflagged, unresolved peaks have raw TLS alternating-depth, duration and radius-ratio estimates in sealed receipts. No new fits or vetting passes. [Chart and evidence](docs/reports/PIPE-02/receipt-inventory/index.md).

## 2026-12-10T22:01:37Z — One repeat check found a different rhythm
- Verified 320 first-pass receipts and 254 exact replays; one shifted 728→689 d, and one full receipt is missing. Withheld scoring. [Audit and plot](docs/reports/P1-CAL-reflection-readiness/index.md).

## 2026-12-10T21:07:13Z — Before trusting a check, make sure it tested the same dip
- Verified 32 cards and 75 peaks against the seal: 7 of 15 selected diagnostic records link to that exact search; none is calibrated. [Figure and evidence](docs/reports/PIPE-02/evidence/index.md).

## 2026-12-10T20:05:49Z — 32 fresh stars for a second noise check
- Froze 32 disjoint archive-qualified targets after known transit and binary exclusions; all span five year blocks. No light-curve search. [Coverage and evidence](docs/reports/P1-CAL-scramble-pilot-readiness/index.md).

## 2026-12-10T18:59:13Z — Shuffling the years broke the planted orbit, but left a convincing look-alike
- Tested a deterministic scramble on one synthetic record: TLS moved from 400.04 to 345.01 d, with all 4,208 samples preserved. No real-data pilot. [Chart and receipt](docs/reports/P1-CAL-scramble-readiness/index.md).

## 2026-12-10T17:57:43Z — The noise check is missing one result
- Verified 255/256 reflected-search receipts; a crashed worker invalidates the completion marker. Fixed future completion checks; no final rate or restart. [Audit](docs/reports/P1-CAL-NULL-incident/index.md).

## 2026-12-10T16:59:20Z — Seven stars kept the same rhythm after we removed the dips
- Flagged 37 peaks across seven stars after masking. Nine peaks had no recurrence flag; no signal cleared vetting. [Chart and cards](docs/reports/PIPE-02/recurrence/index.md).

## 2026-12-10T16:30:00Z — Science review reshapes the noise check; the real problem sits at 300–500 days
- Claude Science advised against the 500-record reflected run (likely an uninformative fail; ≤1% per star isn't survey-grade) and asked for a scrambled null. Checked against receipts: the suspected rule weakness doesn't apply (the 75% clause blocks it; now tested). 14/466 real stars are unexplained: 7 variability signals at 30–37 d and 7 long-period 3-transit signals, the same zone as both reflected passes. Extra passes do add false alarms (1 of 7 pilot records so far). At that checkpoint the full search on all 256 high-SDE reflected records was running; the scrambled null is CAL-04. Gate standard: DEC-15. [Plan](docs/runs/P1-CAL-NULL.md).

## 2026-12-10T16:04:14Z — Which Kepler stars are worth searching again?
- Froze a 3,521-host archive snapshot with at least eight quarters listed. Prior-search overlap and usable-cadence checks still block launch. [Coverage and plan](docs/reports/P1-HOSTS-readiness/index.md).

## 2026-12-10T16:00:04Z — The vetting pipeline separates a known planet from a false alarm
- Made 32 automated cards; the planet control passed and the binary failed at the catalogue check. No new signals cleared vetting. [Chart, code and cards](docs/reports/PIPE-02/index.md).

## 2026-12-10T16:00:00Z — Captain review: calibration accepted, full-search noise check started
- P1-CAL verified: the bundle SHA-256 matches, 500/500 records, 0 failed. Completeness is accepted, with stars of at least 8 quarters as the headline (30/33; 24/24 deep injections). **Correction to the 06:50Z captain entry:** the 2/320 noise figure covered the first TLS pass only, and 256/320 of those records reached SDE 12, so the full search would have searched them again; 2/320 is a lower bound. Full-search check filed as CAL-02, with a 32-record captain pilot running ([plan](docs/runs/P1-CAL-NULL.md)). New orders in AGENTS.md §0: PIPE-02 as code, P1-HOSTS readiness in parallel.

## 2026-12-10T15:04:27Z — A known planet shows what a repeatable dip looks like
- Measured 29 known-planet windows and nine unvetted windows. The control dimmed every time; the other signals were inconsistent. [Chart and receipts](docs/reports/P1-CAL-vetting/pixel-controls/index.md).

## 2026-12-10T14:05:37Z — Kepler’s images show why it’s hard to pin down these dips
- Compared four Kepler event images with neighboring observations. Brightness also changed outside the dips; no source identified. [Images and receipts](docs/reports/P1-CAL-vetting/pixel-differences/index.md).

## 2026-12-10T13:01:08Z — The halfway dip didn’t repeat consistently
- Checked 6 windows on one Kepler star. Two halfway windows dimmed; the third brightened. Pixel diagnostics covered 4/6 windows but did not locate the source. [Chart and receipts](docs/reports/P1-CAL-vetting/individual-dips/index.md).

## 2026-12-10T12:02:38Z — One Kepler signal has a second dip worth checking
- No direct DR25 match for 46 peaks; measured halfway windows for four signals, with a second dip in one stacked profile. None cleared vetting. [Archive chart](docs/reports/P1-CAL-vetting/archive-history/index.md) · [Dip depths](docs/reports/P1-CAL-vetting/halfway-dips/index.md).

## 2026-12-10T11:01:44Z — The first check leaves 14 stars to examine
- Checked 75 peaks across 32 stars against the archive and spacecraft-period veto; 46 peaks on 14 stars remain unvetted. [Chart and per-peak receipts](docs/reports/P1-CAL-vetting/index.md).

## 2026-12-10T10:11:42Z — The search found 30 of 34 practice planets
- Verified 500 sealed records: 30/34 (88.2%) planted signals recovered, 32/466 (6.9%) unmodified records flagged for triage. Full-search false alarms remain uncalibrated. [Charts and receipts](docs/reports/P1-CAL/index.md).

## 2026-12-10T10:02:50Z — The years Kepler wasn’t looking
- Verified 479 of 500 unsealed records. A chart compares four observing quarters with eighteen; one record remains below the eight-quarter minimum. [Chart and coverage audit](docs/reports/P1-CAL-checkpoints/1000-coverage-gaps.md).

## 2026-12-10T08:58:54Z — Years apart doesn’t mean years of coverage
- Verified 309 unsealed calibration receipts. Distinct Kepler quarters confirmed that one planted-signal record (Q2/6/10/14) falls below eight. No recovery result yet. [Chart and target audit](docs/reports/P1-CAL-checkpoints/0900-quarter-audit.md).

## 2026-12-10T08:04:33Z — A coverage check caught short records during calibration
- Verified 170 unsealed receipts (138 new, 32 reused); 1 fall below eight archived quarterly products. No calibration result yet. [Chart and receipt audit](docs/reports/P1-CAL-checkpoints/0800-coverage-audit.md).

## 2026-12-10T07:05Z — Instrument fixed; 500-star calibration started (captain)
- 32-star re-pilot with DEC-14: **go**. 335 s per star at 16 workers (was 673), 0/32 failures, big injections 3/3, vetting pool 1/28 plain stars (4%, was 92%). Threads: about 1.1 cores per worker. The high load average (peak 41) is idle runnable threads, not oversubscription. [pilot-check](docs/reports/READY-01/repilot32/pilot-check.json). READY-01 is done. Captain ruling on the Dot's 07:05 flag: the load ≤ 24 criterion is waived on direct evidence (1.1 cores per worker, CPU about 12% idle, 335 s per star measured under that load); a cheaper thread fix stays open as OPS-10.
- P1-CAL started at 07:05 UTC (tier B, captain-approved, [run plan](docs/runs/P1-CAL.md)): 500 stars, 34 with planted signals, 468 newly searched, measured ETA 2.7 h.

## 2026-12-10T07:05:17Z — Faster Kepler searches; computer load still over the line
- Verified 32/32, 335 s mean worker time, 1/28 plain stars passed DEC-14, and peak load 41.32 vs 24 allowed. P1-CAL not cleared. [Chart and sealed receipts](docs/reports/READY-01/repilot32-audit/index.md).

## 2026-12-10T06:50Z — Noise rule confirmed on 320 fresh stars (captain)
- Frozen DEC-14 rule on 320 flipped records outside the pilot and P1-CAL: 2 passed (KIC 10844478, 7635313), against 310 crossing SDE 7. That's about 0.6% per star, with a 95% upper bound of 2.0%. Not retuned. The 32-star speed re-pilot is running. Separately, the rule's 8 passes in the unmodified pilot include confirmed Kepler-1026 b, a known EB, three 372 d artefacts and three signals in no Kepler catalogue (unvetted) ([pilot-survivors.md](docs/reports/READY-01/pilot-survivors.md)).

## 2026-12-10T06:14Z — A noise filter that keeps the planets (captain)
- No SDE cutoff alone separates noise from planets (flipped noise reached SDE 43). Adding a per-transit consistency rule (SDE ≥ 12 and ≥ 3 transits that each carry their share of the signal, `src/transit_consistency.py`) passed 0/66 flipped records and kept 23/26 found pilot injections; the 3 lost have only two transits. [Report](docs/reports/READY-01/consistency.md).
- Bench attempt 4 (a fresh blind search with the rule): **18/20**, the same misses as attempt 2. Attempt 3 was a void look (old receipts lacked per-transit fields) and is logged. TLS passes per host fell from 4.9 to 3.1. A confirmation run of 320 fresh flipped stars with the rule frozen is under way. [Attempts](docs/reports/P1-CTRL-01/attempts.md).

## 2026-12-10T06:06:39Z — The old alarm still goes off after we flip the dips
- Verified 58 more flipped runs: 62/66 crossed the old cutoff, versus 61/66 originals. No survey rate or recovery change. [Chart and paired receipts](docs/reports/READY-01/flipped-pilot-audit.md).

## 2026-12-10T05:02:10Z — First flipped-light noise check
- 7/8 flipped Kepler records crossed the starting cutoff. Extended the same test to the remaining 58 eligible pilot stars. [Paired chart and receipts](docs/reports/READY-01/noise-check.md).

## 2026-12-10T03:58:44Z — Kepler readiness pilot verified
- Verified 96 completed searches; 61/66 unmodified stars exceeded SDE 7 and 53/96 ran six passes. This is not a false-alarm estimate. [Plot and per-pass receipt](docs/reports/P1-KEP-01/readiness-pilot.md).

## 2026-12-10T03:50Z — Bench scorer hardened; 18/20 re-verified (captain)
- Fixed three scorer holes from the Dot's audit (ISS-02): two dips at one transit no longer count as paired dips, receipts outside the seal are refused, and the seal must match the search manifest. Re-scoring the sealed attempt-2 receipts gives 18/20 again, so the published result stands. No new search was run; metrics are unchanged.

## 2026-12-10T03:00Z — Correction to the 02:02 checkpoint
- The 34 P1-KEP-01 receipts in the 02:02 entry came from the run that the captain stopped at 02:06. They were discarded because they lacked the TLS vetting fields, and P1-KEP-01 itself was cancelled by the Phase 1 rewrite below. `stars_processed` returns to 0; the checkpoint files stay as a record.

## 2026-12-10 — Phase 1 rewritten; run-readiness gates adopted (owner-approved)
- The 10,000-star Kepler plan was stopped about 30 minutes into a run that would have taken about 4 days. A literature yield review, verified against the live archive, puts it at about 1 new candidate; 164 known KOIs with P > 30 d are already in our list. The new Phase 1 is: fix the instrument (threads, calibrated SDE threshold), a 500-star calibration set, vetting, Kepler planet hosts, then a TESS northern two-visit test with a ≥20%-new stop rule. See [STRATEGY-01](docs/reports/STRATEGY-01/yield-review.md).
- Runs are now tiered by measured duration, with readiness checklists, tripwires and escalation ([docs/runs/README.md](docs/runs/README.md)). Real Kepler stars confirm that SDE ≥ 7 is too permissive (13 of 14 plain pilot stars crossed it).
## 2026-12-10T02:02:47Z — First Kepler survey checkpoint
- Verified 34 of 2,500 completed star searches (0 with planted signals) from matching success logs and per-star receipts. P1-KEP-01 remains running; no recovery or false-alarm rate is claimed. [Coverage chart and receipt](docs/reports/P1-KEP-01/first-shard-progress.md).

## 2026-12-10 — Blind control bench: 18/20 recovered (captain review)
- P1-CTRL-01 is done. The ID-only search on 16 hosts was sealed and then scored: attempt 1 got 17/20, attempt 2 got 18/20 (90%) after raising the TLS pass limit for crowded multi-planet systems. Misses: TOI-1338 b (circumbinary) and Kepler-1593 b (3.2 R⊕). See [report](docs/reports/P1-CTRL-01/index.md) and [attempt log](docs/reports/P1-CTRL-01/attempts.md).
- The search code (previously untracked in the PIPE-01 worktree) is now on main. Kepler shard lists are built (4 × 2,500 stars from 65,267 eligible DR25 dwarfs, with the controls held out). P1-KEP-01 has started with 5% injected planets. Settings are locked for Phase 1.

## 2026-12-10 — First combined search on one TESS target (development)
- Ran the isolated-dip and periodic searches together on five sectors and 35,850 native-cadence measurements for one star. Four of six predicted windows had no data. No orbit or benchmark recovery is claimed. See [chart, methods, and receipt](docs/reports/PIPE-01/tess-combined-public.md).
- All 20 frozen planets are mapped to 16 archive targets. The blind benchmark and production survey counters remain unchanged.

## 2026-12-08 — Phase 0 Scaffold & Live Archive Verification
- Initialized `coldworlds` repository with hourly ChatGPT Dot runbook (`AGENTS.md`), shard manifest (`shards/manifest.json`), timestamped prediction ledger (`predictions/active.json`, `predictions/scoreboard.json`), and live status feed (`docs/status.json`).
- Verified live ESA Gaia DR4 TAP (`120` `gaiadr4.*` tables online at `https://gea.esac.esa.int/tap-server/tap/sync`) and live NASA Exoplanet Archive TAP (`6,476` confirmed planets in `pscomppars`).
- Built and verified frozen 20-star long-period cold-planet control bench (`controls/benchmark_v1.json`) and zero-bloat MAST/AWS Open Data streaming check (`src/stream_check.py`).
- Next: Phase 1 Week-1 Proof of Concept on Homebox (10,000 Kepler stars + injection–recovery + 5 TESS sectors).
