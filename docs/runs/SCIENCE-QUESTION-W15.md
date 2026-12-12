# CAL-31: Claude Science question on the detrending window (captain → owner, drafted 2026-12-12)

Status: **READY TO PASTE (2026-12-12 20:50 UTC).** R1-W15 and R3-W15 are both sealed and scored; every number below is from their receipts (`docs/reports/R1-W15/index.md`, `docs/reports/R3-W15/index.md`). Owner: paste the quoted block into Claude Science and put the answer under `## Answer` at the bottom of this file.

---

> **Context.** ColdWorlds searches archival Kepler long-cadence light curves for long-period transiting planets (30–730 d). Pipeline: lightkurve → 30-min bins → wotan biweight (window 3.0 d) → transitleastsquares, up to 6 passes, stop at SDE < 12; frozen periodic rule DEC-14 (SDE ≥ 12 plus ≥ 3 transits each carrying its share). The readiness checklist (R1–R10) needs known-planet recovery R1 ≥ 85% of 290 confirmed 30–730 d KOIs at search stage.
>
> **The problem.** R1 is 236/290 (81.4%) with v1, 237/290 with a known-planet mask (net neutral, not adopted). 25 misses measure duration-scale MES below 0.4× their catalogue SNR. Only 2 of them show timing variations (per-transit alignment beats a null); none is clipped by sibling masks. **All 25 have red-noise factor β ≥ 1.9 at the transit duration (median 2.63; the other 265 planets 1.18)**, and MES × β is close to the catalogue SNR. The 3.0 d biweight leaves stellar variability in.
>
> **What we measured (no search, catalogue or planted ephemeris, MES on the flattened curve):**
> - Window grid 0.5 / 0.75 / 1.0 / 1.5 / 3.0 d on the 290 R1 planets. At 1.5 d: 16/25 of the red-noise misses reach MES ≥ 10 (0 at 3.0 d); other misses 17 → 22; recovered planets at MES ≥ 10 unchanged (228). Median MES ratio to 3.0 d for transits over 12 h: 1.01.
> - Same grid on 1,072 CAL-V planted planets (other stars, independent of the choice): MES ≥ 10 rises 366 → 419 at 1.5 d (+73 / −20): 30–100 d 159 → 192, 100–300 d 137 → 152, 300–730 d 70 → 75. 1.0 d gains more overall (431) but loses at 300–730 d (70 → 69).
> - Bench (20 controls, fresh blind search, attempt 6 of 6 scored looks): 18/20 at 1.5 d, the same as v1 (same two misses).
> - **R1-W15 (full search, 246 hosts, sealed 246/246, no mask): R1 at 1.5 d = 259/290 (89.3%, Wilson 95% 85.2–92.4%) against 236/290 at 3.0 d; 24 gained, 1 lost.** By period: 30–100 d 112 → 123/136, 100–300 d 113 → 124/137, 300–730 d 11 → 12/17. Nine gains are among the 25 red-noise misses; the loss (232 d, 12 h transits) went to a 36.7 d signal on all passes.
> - **R3-W15 (paired tune-half nulls, same curves and transforms, 1.5 d, sealed 463/463):** of the 63 null jobs passing DEC-14 at 3.0 d, 30 still pass (95% 35–61%); of 400 random jobs (from 997) that did not pass, 28 now pass (4.7–10.0%). Estimated search-stage rate **9.4% vs 5.9% at 3.0 d (ratio 1.58)**; 26 of the 30 passing peaks in those 28 jobs are at 300–700 d. **After vetting v1 unchanged (tuned at 3.0 d):** main-list noise stars on the tune half 0 (estimated) vs 2 at 3.0 d, both old ones gone, none new in the sample; low-list noise stars about 17 vs 8, all at 370–770 d with 3–4 transits. Thresholds would be re-tuned at 1.5 d before any held-out look.
>
> **Cost of adopting.** A window change is a v2 search change. Every calibration receipt (CAL-V: 3,766 jobs, about 16 h at 16 workers) was made at 3.0 d, and vetting v1's thresholds were tuned on CAL-V's tune half. Adopting 1.5 d means re-running CAL-V under it (tier C, about 16 h) and re-tuning the vetting stages before the held-out look, R6 reproducibility on the new code path, and the planned injection top-up and host null pilot under the new window. Not adopting means R1 stays about 10 planets short with misses that are explained but not fixed, which DEC-25 counts toward "not ready".
>
> **Questions.**
> 1. Is a fixed 1.5 d biweight a sound choice for a 30–730 d search, given transits up to about 24 h? Would you instead use a duration-matched scheme (for example, several windows each searched with a matched duration range), or a different detrender (GP, cosine/CBV), and would that change the decision?
> 2. Is choosing the window on the 290 R1 planets (one parameter, five-value grid, independently confirmed on planted planets and the bench) acceptable for claiming R1, or must R1 be re-measured on a planet set not used in the choice? If so, which?
> 3. Given the cost above, should we adopt and re-run CAL-V, or keep 3.0 d and report R1 as missed with the red-noise explanation (a narrower "ready" statement)?
> 4. **What result would make the window change a waste?** Give decision rules I can apply without asking again ("if R1-W15 ≥ X and the null ratio ≤ Y, adopt; else …").


## Answer

(owner: paste Claude Science's answer here)
