# What passes the new rule in the unmodified pilot stars

Of 66 unmodified pilot stars (no planted signal), 8 have a periodic peak that passes the DEC-14 rule. Catalogue check against the NASA Exoplanet Archive (`cumulative` KOI table and `q1_q17_dr25_tce`), queried 2026-12-10:

| KIC | Period (d) | SDE | What it is |
|---|---|---|---|
| 4813563 | 36.5 | 22.1 | **Kepler-1026 b, a confirmed planet** (KOI-1959.01, 36.516 d). The rule keeps a real planet. |
| 10274244 | 41.1 | 66.8 | Known false positive KOI-7303.01, an eclipsing binary at 13.68 d (41.1 = 3 × 13.68). The KOI crossmatch removes it. |
| 3097891 | 372.0 | 20.2 | Kepler spacecraft-year artefact (372.5 d), vetoed in PIPE-02 |
| 4650270 | 370.9 | 12.6 | Kepler spacecraft-year artefact |
| 9159012 | 370.6 | 15.6 | Kepler spacecraft-year artefact |
| 12734905 | 325.4 | 15.1 | **Not in KOI or DR25 TCE lists.** 5 transits with data, per-transit SNR 2.6–8.3, duration 19.8 h |
| 3117123 | 461.3 | 15.4 | **Not in KOI or DR25 TCE lists.** 3 transits, SNR 2.3–6.2, duration 18.7 h |
| 8331644 | 482.2 | 12.0 | **Not in KOI or DR25 TCE lists.** 3 transits, SNR 4.0–7.3, duration 30.1 h, found on TLS pass 4 |

The last three are **unvetted signals, not candidates**. They are weak per transit, and their durations are long for dwarf hosts, so systematics are likely. They are PIPE-02's first real inputs: odd/even, shape, centroid, then triceratops. Nothing here is announced.
