# Stack the dips to see their shape

When we line up each predicted dip by its midpoint, the brightness changes become easier to compare. Here we show one confirmed planet and all three unvetted signals from the pilot. The three are not candidates: dips of similar shape can come from eclipsing stars, blended light or other causes.

![Phase-folded Kepler measurements for the known control and three unvetted signals.](../../../plots/pipe02-fold-shape.png)

## Technical details

- Inputs: the respective [Kepler-1026 b profile and receipt](4813563.json) and the profiles and receipts for [KIC 12734905](12734905.json), [KIC 3117123](3117123.json), and [KIC 8331644](8331644.json), derived by streaming the same Kepler long-cadence files listed in each original search receipt. Period, midpoint and duration were fixed by the original search; there was no new fit. For KIC 8331644, earlier TLS events were masked before folding.
- Lightkurve stacked native measurements by time from predicted midpoint, and the flux was normalized to the out-of-transit median. No interpolation or rebinning was applied to the saved profiles. The gold markers show medians in 30 display-only bins. See [plot code](plot.py).
- Inside the predicted dip there were 225 cadences for the known control and 149, 82 and 144 for the signals in order of KIC ID. Those are individual brightness measurements, not separate transits. Formal errors do not account for time-correlated noise.

### Does the known planet get through the probability check?

On the known planet only, TRICERATOPS returned low false-positive scores in two integration checks. That tells us the software can run end to end with Kepler inputs. It does not tell us how reliable those scores are for a signal that repeats only every few hundred days.

- [Initial result](known-fpp-first.json): FPP 0.000257; apparent NFPP zero. [Repeat, with independently checked TIC host coordinates](known-fpp-checked.json): FPP 0.0000740; apparent NFPP zero. The TIC offset was 0.038 arcsec. These are repeat checks, not a convergence study; the difference between runs with the nominally identical seed means the observed scores are not exactly reproducible under this setup. A returned zero is not proof that no possible contaminant exists.
- TRICERATOPS 1.1.0, 10,000 samples per scenario, 906 native-cadence measurements, 29.4-minute exposures, one six-pixel pipeline aperture (quarter 7), PDCSAP dilution correction, and formal flux uncertainties, following the [upstream Kepler example](https://triceratops.readthedocs.io/en/latest/tutorials/kepler_example.html). The software estimated some stellar parameters and used Gaia DR3 for its background population. The independent Gaia DR4 host match is recorded in [the prior receipt](../fixed-ephemeris.json).
- [Driver](../../../../src/vetting_fpp_smoke.py). All files temporarily required by the upstream archive client stayed in memory-backed storage and were removed. The other signals still have no false-positive probability or Stage 3 verdict. A scientifically validated check would need representative long-period controls, tests of aperture and noise sensitivity, and enough draws to resolve the threshold.
