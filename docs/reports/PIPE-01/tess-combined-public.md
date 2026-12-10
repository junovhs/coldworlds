# Why two glimpses don't settle an orbit

ColdWorlds looks for planets whose orbits take months or years. When one crosses in front of its star, the star briefly dims. Even if a computer finds a repeating pattern, the telescope may not have been watching when some dips were supposed to happen.

This time, both of our search methods ran together on one star. They used five sectors of TESS records. The strongest repeating pattern predicted six dips, but TESS had usable measurements near only two of them. Those two windows alone don't confirm that the pattern is real.

![Six predicted dip times and the TESS observing windows](tess-periodic-window.png)

Two circles mark predictions with nearby data; four crosses mark predictions without it. A circle means the telescope was observing, not that it saw a planet cross.

**What's next:** The team has matched all 20 planets in the blind test to their telescope records. The software still has to find those planets without being given the answers. This was one development target; the full test hasn't started.

## Methods and evidence

- [Full combined-search receipt](tess-combined-pilot.json): TIC 453147896, five MIT QLP S3 products, 35,850 measurements passed to Wotan/TLS and 5,755 binned samples passed to Nuance. TLS reported 28 and 27 measurements in the two covered windows, and none in the other four. The normalized mean flux warning (1.0401) was retained. No expected transit times entered the scan.
- [Search settings and reproduction notes](nuance-evaluation.md), [initial periodic search and window diagnostic](tess-periodic-smoke.md), [TESS input provenance](tess-qlp-fallback.md).
- [What has been built so far](index.md). No benchmark or survey counts were changed.

The command in the preparation notes refers to the development pipeline, which has not landed on main. The receipt and archive object keys are public now.
