# The first check leaves 14 stars to examine

We compared the possible repeating dips on 32 stars with known signals and the spacecraft’s own repeating patterns. 18 stars had nothing left after that first check. The other 14 still need vetting. A star can produce more than one plausible pattern, and a dip can come from something other than a planet. This is a shorter list to investigate, not a discovery list.

![First screening outcomes for 75 search peaks. 46 peaks on 14 stars are still unvetted.](../../plots/p1-cal-initial-vetting.png)

## Technical details

The input was the 32 unmodified stars that passed DEC-14 in [P1-CAL](../P1-CAL/index.md). The verifier matched every input to the compressed run bundle and that target’s receipt hash. Of the 75 qualifying TLS peaks, 4 matched a published Kepler signal, 13 matched a catalogued false positive or its period alias, and 12 fell within 3% of Kepler’s orbital period or half that period. The remaining 46 peaks occur on 14 stars. Catalog checks used NASA Exoplanet Archive cumulative KOIs (±1% period match; allowed harmonics for catalogued false positives). A catalog non-match does not establish novelty.

Next: inspect the individual dips and compare their depths and shapes; then check whether the dimming comes from the target star. No peak has passed the complete vetting pipeline. The separate false-alarm review remains open.

[Query and per-peak receipts](initial-screen.json) · [Verification and screening code](https://github.com/junovhs/coldworlds/blob/0ac73fadad6459e9cd7af46391be9e83dd9a8be7/src/vetting_cal.py) · [Plot script](plot_screen.py)
