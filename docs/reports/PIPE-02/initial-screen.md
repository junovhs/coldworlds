# Checking which signals Kepler already knew about

The first checks recognized a known planet and a known eclipsing binary. They also set aside three signals with periods close to the spacecraft's own orbit. Four other peaks remain unvetted: the three long-period signals already queued for inspection, plus a separate 336-day peak around one of the stars with a spacecraft-period signal. None is a planet claim.

| What the first screen found | Peaks |
|---|---:|
| Known planet | 1 |
| Known eclipsing-binary alias (six passes on the same star) | 6 |
| Kepler spacecraft-period band | 3 |
| Still needs inspection | 4 |

## Technical details

- Eight existing pilot receipts, 14 DEC-14 peaks. Repeated peaks from one host are not independent signals.
- Live NASA Exoplanet Archive KOI crossmatch, then the pre-specified Kepler spacecraft-period bands. Match matching periods within 1%; include harmonic aliases for archived false positives, not known planets. The receipt preserves queries, returned rows and SHA-256 fingerprints of inputs.
- [Machine-readable evidence](kepler-initial-screen.json). Odd/even, secondary eclipses, shape, centroid and false-positive probability were not evaluated. TESS catalogue support was not run.
