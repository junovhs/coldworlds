# Claude Science questions, 2026-12-11 (captain → owner)

Three questions, one per Claude Science session. Each is self-contained. The owner pastes them in and brings the answers back. After that the captain acts on the answers alone, so each one asks for **decision rules**, not discussion.

---

## Q1. Vetting: how do we kill 300–700-day false alarms without killing real planets?

> **Context.** ColdWorlds searches archival Kepler long-cadence light curves for long-period transiting planets (30–1,000 d). Pipeline: lightkurve → wotan biweight detrending (3-day window) → transitleastsquares (TLS), 30–1,000 d. Up to 6 passes, each masking the previous peak at 2× its duration, stopping when SDE < 12. A peak passes our frozen periodic rule (DEC-14) if SDE ≥ 12 and at least 3 transits are "good", meaning each has per-transit SNR ≥ 0.5× its expected share; at least 75% of transits with data must be good.
>
> **Measured.**
> - Blind recovery of 18/20 known Kepler planets.
> - Injection completeness 30/33 on stars with ≥ 8 quarters (planted 2–15 R⊕ planets, log-uniform 30–700 d).
> - Null test 1: the full search on 320 ordinary stars with flux reflected about the median, so every "dip" is fake. **25/320 stars (7.8%, 95% 5.1–11.3%) pass DEC-14, every one at 308–572 d, 0/320 below 300 d.** Most passes appear on search passes 2–6. Transit counts with data: 3 (11 stars), 4 (13), 5 (1).
> - Null test 2: Kepler years swapped between each other on 32 fresh stars. 3/32 pass (398 d, 438 d, 776 d).
> - 14/26 reflected false alarms have periods within 10% of the Kepler orbital year (372.5 d). 15/29 null peaks have all their data-bearing transits within a quarter-year of the same Kepler-year phase, so they land on the same detector module and season. None of 26 recovered planted planets triggers that phase flag, but only 5 of those were at 300–700 d.
> - Our cheap automated screen (±3% Kepler-year period veto, KOI/EB catalogue match, "period returns after masking") removes only **4 of 29** null false alarms. The other 25 have no verdict. We have code for odd/even depth, secondary eclipse, per-transit shape, difference-image pixel centroids and TRICERATOPS, but none of it is calibrated on long-period, 3–5-transit, gappy Kepler data.
> - Scale: the next search covers about 3,500 stars, so expect about 270 search-stage false alarms at 300–700 d, against a planning yield of 2–4 real new signals.
>
> **Questions.**
> 1. What is the mechanism behind reflected/scrambled noise making 3–5-transit signals at 300–600 d in Kepler: seasonal/module systematics, quarter-boundary ramps, focus drift, or something else? Which diagnostics target that mechanism most directly?
> 2. Is a **Kepler-year phase veto** (all data-bearing transits in the same quarter-of-year phase, so on the same CCD module) scientifically sound? Specify the injection test that would prove it safe: number of planted planets, period and depth distribution, and the maximum acceptable fraction of real planets wrongly vetoed. Should it veto outright or only require extra evidence?
> 3. Rank the remaining checks (odd/even, secondary, per-transit shape and duration consistency, pixel centroid/difference image, module/season consistency of individual events, TRICERATOPS, DR25 Robovetter-style metrics, comparison with neighbouring stars on the same module and quarter) by how much they separate these fakes from real planets **with only 3–5 transits**. Which are uninformative at this transit count and should be skipped?
> 4. What surviving false-alarm rate (per star searched, after vetting) is acceptable for a search whose output is a short list of candidates for human and archival follow-up? Give a number. If we can't reach it at 300–700 d, should we drop the band, demand more transits there, or keep it with a published false-alarm rate?
> 5. How do we calibrate vetting without overfitting to 29 null peaks? Give the minimum sizes of the null and injected panels and the split between tuning and held-out data.
>
> **Please answer with decision rules** I can apply without asking again, in the form "if measured X ≤ threshold, adopt; otherwise do Y", plus what result would make this whole vetting approach a waste.

---

## Q2. Kepler planet hosts: is this the right first long search, and what pilot result means go?

> **Context.** Same pipeline and measurements as above. Search-stage false-alarm rate is 7.8% per star, all at 300–600 d; injection completeness is 30/33; cost is about 170–570 s per star with 16 parallel workers on one 24-core machine.
>
> **Plan.** Search the **3,521 Kepler confirmed and candidate planet hosts** that have ≥ 8 quarters (benchmark hosts and 4 hosts named by Hansen & Dittmann 2026 removed) for additional long-period transiting planets, with the known planets' transits masked. 3+ transits go through our periodic rule; 1–2 transit events go to a separate single-event and pair-matching route. Estimated 20–35 hours of compute. Rationale: a star with one transiting planet makes a second, aligned, outer planet more likely. Planning yield: 2–4 new leads.
>
> **Prior work we know of.** Hansen & Dittmann 2026 (1,605 systems, single and paired events, 4 leads; their exact target list isn't published, only a cut on the Holczer 2016 TTV catalogue with a 6-day inner-planet threshold). Earlier single-transit searches of Kepler include Wang et al. 2015 (Planet Hunters), Foreman-Mackey et al. 2016, Uehara et al. 2016, Herman et al. 2019 and Kawahara & Masuda 2019, plus the Kepler DR25 pipeline itself, which searched every star to about 700 d.
>
> **Questions.**
> 1. Given those searches, what is a realistic count of **genuinely new**, vettable long-period signals among these 3,521 hosts? Is 2–4 optimistic? Where would new ones most likely be: periodic 3+ transits at 300–700 d where DR25 is incomplete, single events that earlier searches missed, or hosts excluded by Hansen & Dittmann's cut?
> 2. Must we reconstruct Hansen & Dittmann's exact list, or is masking every catalogued planet and cross-matching survivors against all published single-transit catalogues enough to prove novelty?
> 3. How do we mask known planets safely, including those with transit-timing variations, without hiding a second planet whose transit overlaps theirs?
> 4. What 32-host pilot result means **go** and what means **stop**? Consider mask leakage (known planets re-detected), false-alarm rate, runtime, and the fraction of flags that turn out to be already-known objects.
> 5. If this is not the best first long search for finding **new** long-period planets with this pipeline, what is? Name the target set and the reason.
>
> **Please answer with go/stop thresholds** I can apply on my own, and the yield below which this 20–35-hour run is a waste.

---

## Q3. What must be true before we commit to a long, open-ended search?

> **Context.** Same pipeline and measurements as above. Our current Phase 2 entry gate requires:
> - ≥ 90% blind recovery on 20 known planets (we have 18/20);
> - completeness and false-alarm curves published (completeness done; search-stage false alarms done; after-vetting false alarms pending);
> - **≥ 3 new vetted candidates** from the Kepler-host search plus a TESS "two-visit" test, each with predicted next-transit times;
> - the TESS test showing ≥ 20% of its two-visit candidates are new;
> - a costed Phase 2 run plan.
>
> The TESS test means about 140,000 SPOC full-frame-image dwarfs (Tmag ≤ 13.5) seen in Cycle 2 and again in Cycle 4 or 6: single-event search, then pair matching. Its download volume and rate are unmeasured. Phase 2 would be a multi-day to multi-week search on one 24-core machine.
>
> **Questions.**
> 1. Is this gate the right test of "we can grind with confidence"? Is anything missing (for example a blind injection campaign at the production scale, or a reproducibility rerun) or unnecessary? Should requiring 3 new candidates *before* the grind be replaced by measured completeness and after-vetting false-alarm rates?
> 2. Is the TESS two-visit test worth doing before Phase 2, or is it a Phase 2 activity? What is a realistic new fraction, given TOI, CTOI, Planet Hunters TESS and published duo-transit work (for example the TESS "duotransit" programmes and NGTS/TESS follow-up)?
> 3. For a long grind with this pipeline, which data set gives the most genuinely new long-period candidates per CPU-hour? Options: (a) the remaining ~190,000 Kepler stars, (b) K2, (c) TESS full-frame images, (d) Kepler planet hosts only. Explain why.
> 4. What stop rules should a long grind carry? Give a false-alarm budget, a minimum new-candidate yield per N stars, and the systematics that would invalidate results already produced.
>
> **Please answer with a concrete, testable definition of "ready to grind"**: a short checklist where every item is a measurement with a threshold. When all are met, I start the grind.
