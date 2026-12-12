# R4 (false alarms vs real finds): deep research prompt and Claude Science question, 2026-12-12 (captain → owner)

Why now: the R4 forecast ([`docs/reports/GATE-03/r4-forecast.md`](../reports/GATE-03/r4-forecast.md)) says that at the only held-out after-vetting null rate we have, false alarms would outnumber real new planets by about 113× for the full Kepler FGK search and about 19× for planet hosts. Before tuning VET-06 toward a target, and before any large fresh-null run (about 15,000 curves would be a multi-day tier-D run), we need (1) the literature benchmark for what is achievable and (2) Science's ruling on the bar, the scope and the method. Run the deep research first; paste its summary into the Science session after the question if it is ready, otherwise ask the question alone.

Numbers below were computed 2026-12-12 03:40 UTC from 1,962 CAL-V null curves (of 2,200 queued; the campaign seals about 06:00 UTC). Search-stage counts use every curve. After-vetting counts use the **tune half only**, because the held-out half must stay unseen until vetting v1 is frozen.

---

## A. Deep research prompt (paste as is)

> I need a sourced, quantitative review of **how reliable published automated transit searches have been for long-period planets (orbital periods about 30–1,000 days, 3–6 transits) in Kepler data, and how they measured that reliability.** I'm calibrating a new archival search and need realistic benchmarks.
>
> Please cover, with numbers and citations (paper, year, table or figure):
> 1. **Kepler DR25 (Thompson et al. 2018, and Coughlin, Mullally, Christiansen et al. companion papers):** how the Robovetter's reliability was measured with inverted and scrambled light curves (method, number of light curves, how they were made). What effectiveness (fraction of false alarms removed) and reliability were achieved as a function of period and MES, especially at P > 200 d and MES < 10–15? What fraction of inverted/scrambled detections survived at long periods?
> 2. **Long-period and few-transit searches since DR25:** e.g. Foreman-Mackey et al. 2016 (single transits), Uehara et al. 2016, Wang et al. 2015 (Planet Hunters), Herman et al. 2019, Kawahara & Masuda 2019, Hansen & Dittmann (Kepler long-period searches), and any 2020–2026 work. For each: search method, how false positives were estimated, false-alarm or reliability numbers, and the number of new candidates per stars searched.
> 3. **The main false-alarm mechanisms at 300–700 d in Kepler** (rolling-band pattern noise, the Kepler orbital year of 372.5 d, module and season systematics, quarter boundaries, Argabrightening), and which vetting metrics were shown to remove them (with quoted effectiveness).
> 4. **Pixel-level null tests:** has anyone built nulls by transforming the **target pixel files** (time reversal, inversion or scrambling of the pixel time series), so that pixel-level vetting (centroid or difference-image tests) can be calibrated on nulls? What did they find, and what pitfalls were reported?
> 5. **Yields:** published estimates of how many not-yet-catalogued transiting planets with P > 30 d remain in Kepler data, per 10,000 FGK dwarfs, and per known planet host (multi-planet and TTV hosts).
>
> Output: a table per question with the numbers and sources, then a short paragraph answering **"Is removing about 99% of search-stage false alarms at 300–700 d, with ≤ 5% loss of real planets, achievable with light-curve-only vetting, and has anyone shown it?"** State clearly where the literature is silent.

---

## B. Claude Science question (paste as is; one session)

> **Context.** ColdWorlds searches archival Kepler long-cadence light curves for long-period transiting planets (30–730 d). Pipeline: lightkurve → wotan biweight detrending (3-day window) → transitleastsquares (TLS), up to 6 passes masking each peak, stopping at SDE < 12. Frozen periodic rule (DEC-14): SDE ≥ 12 plus at least 3 transits that each carry their share of the signal (75% of transits with data). The readiness checklist you set (R1–R10) includes **R3: ≤ 3 after-vetting survivors in ≥ 3,000 null curves** and **R4: expected false alarms ≤ 2× expected real new planets**, both judged on frozen vetting applied to held-out data.
>
> **Measured (calibration campaign CAL-V, 1,962 of 2,200 null curves so far: reflected flux and Kepler-year-scrambled curves of fresh FGK dwarfs; stars split 50/50 into tune and held-out halves by a fixed hash).**
> - Search stage: **136/1,962 null curves (6.9%) pass DEC-14; 110 of them at 300–700 d**, 23 at 30–300 d, 7 above 700 d (a star can count in two bands).
> - Search completeness is good: 90% of planted planets at MES ≥ 10 are recovered; 18/20 known planets in a blind test.
> - Vetting so far, light-curve only. Rule 1 (frozen, DEC-20): veto if fitted duration < 0.4 of a central transit of a Sun-like star, or ≥ 67% of events within 1.5 d of a data gap, or a later-pass 300–700 d peak with SDE < 13. Judged once on a held-out set of 265 null curves: **6/265 (2.3%) still leave a main-list peak**, at a cost of 1.9% of planted planets. On the tune half of the full campaign (959 curves; partly used to tune rule 1, so optimistic): 8/959 (0.8%) leave a main-list peak and 4 more go to a low-reliability list. **The survivors have moved out of 300–700 d:** of 13 surviving peaks, 9 are at 30–300 d, 2 at 300–700 d, 2 above 700 d.
> - Further stages built, not yet tuned: secondary eclipse and V-shape (light curve), implied companion size from DR25 stellar radii (physical 2 R_Jup veto), and a difference-image PRF offset (pixel). On known Kepler false positives (tune half), these reject most eclipsing binaries and both centroid-flagged blends, with ≤ 4.3% loss of confirmed planets.
> - **Problem:** null curves are made by transforming the light curve, so their pixels carry no signal. Pixel stages therefore can't act on nulls, and R3/R4 can only credit the light-curve stages.
>
> **The R4 arithmetic.** Planning yields: about 1e-4 new P ≥ 30 d candidates per random Kepler FGK dwarf (literature check, 0–4 per 10,000), about 6e-4 to 1.2e-3 per known planet host (2–4 new among 3,521 hosts). R4 then needs an after-vetting null survival rate of about **2e-4 per star for the full 65,267-star search** (showing that at 95% needs about 15,000 fresh null curves with zero survivors; about 80 h of compute on our 16 workers at the measured 200–450 s per null curve) or about **1.2e-3 for planet hosts** (about 2,500 zero-survivor curves). Today's best held-out number (2.3%) is 19× to 113× too high. R3's bar (about 1e-3) is satisfied by the hosts target but not the full search's.
>
> **Our plan.** (a) Tune vetting v1 on the tune half (at most 5 thresholds, as you ruled), freeze it, evaluate once on the held-out half plus about 1,500 fresh nulls and 400 fresh known false positives. (b) Start the real search with the 3,521 Kepler planet hosts (TTV and multi-planet systems first). (c) Possibly build **pixel-level nulls**: apply the same reflection or year-scramble to the target pixel file time series so the pixel stages can act on nulls.
>
> **Questions.**
> 1. **Is R4's bar right for this search?** Our output is a short ranked list for archival and human follow-up, not a catalogue. Should R4 stay "false alarms ≤ 2× real", become a published purity per list (main and low-reliability), or something else? Give the bar we should be held to for (i) the 3,521-host search and (ii) the full 65,267-star search.
> 2. **Pixel-level nulls:** is transforming the pixel time series (reflection, year-scramble) a valid null for pixel vetting? What does it preserve and break (for example, a reflected dip in every pixel is a dip in the target aperture by construction, so it may always "pass" a centroid test)? If invalid, what is the right way to credit pixel vetting against false alarms: per-stage effectiveness measured on known false positives and multiplied in, or nothing?
> 3. **Scope:** given these numbers, should the first grind chunk be the planet hosts, and should the full 65,267-star search be deferred until a measured rate supports it? What measured result would justify the full search, and what would rule it out?
> 4. **Fresh-null budget:** we plan about 1,500 fresh null curves after freezing. Is that enough for the hosts scope (alongside about 1,000 held-out CAL-V curves)? Would a 15,000-curve run for the full scope be worth about 80 h, or wasted?
> 5. **The band shift:** after rule 1 most surviving nulls are at 30–300 d, not 300–700 d. What mechanism produces 30–300 d fakes that rule 1 doesn't remove (we suspect stellar variability residuals and few-event coincidences), and which light-curve-only check targets it?
> 6. **The 99% target:** is removing about 99% of search-stage null false alarms with ≤ 5% loss of real planets realistic with light-curve-only vetting for 3–6-transit Kepler signals? If not, what is, and how should the plan change?
>
> **Please answer with decision rules** I can apply without asking again ("if the measured rate ≤ X, adopt; otherwise do Y"), and say **what result would make this plan a waste** so I can check for it before spending compute.

---

## Science review answer
(Paste here.)

## Deep research summary
(Paste here.)

## Captain verification
(The captain checks each answer against live data before acting, as with STRATEGY-01.)
