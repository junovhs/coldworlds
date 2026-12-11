# The shuffled orbit did not repeat on the original timeline

On one practice star, moving whole years around lined up three dips that looked like an orbit. We put those windows back where Kepler originally saw them. The first is part of a steady slide in brightness that ends at a gap. The second is flat or slightly brighter, with a gap right in the predicted window. The third fades through the window, then comes back after a gap. These don't look like three well-observed, matching eclipses. We can't establish what caused the individual changes from this light curve alone. The star is not a planet candidate.

![Three original-time Kepler light curves. The first trends downward to a gap, the second is near baseline around a gap, and the third drops gradually into a gap.](../../plots/p1-cal-original-windows.png)

**Technical details.** KIC 10139448, first scramble pass, using the exact inverse of the pilot's year permutation (372.53 d per block). BKJD centers shown in scramble order: 628.56878 (Q6/ch66), 1404.44734 (Q15/ch26), and 1062.73590 (Q11/ch26). Original native Kepler SAP and PDCSAP cadences were streamed through Lightkurve with default quality flags; percent changes refer to a linear local baseline between available sideband medians. Q6 lacks a post-event sideband, so the baseline is one-sided and its apparent depth is not a transit measurement. Q11 and Q15 share a detector channel; changing brightness, different shape and gaps are compatible with trends or systematics but do not diagnose the cause. Nothing here tests pixel localization or proves a real isolated transit.

- [Original-window receipt](original-windows.json) (cadences shown in figure, archive keys and transformations)
- [Frozen cohort and exclusions](../../../shards/P1-CAL-scramble500-metadata.json) · [Run plan](../../runs/P1-CAL-SCRAMBLE500.md)
