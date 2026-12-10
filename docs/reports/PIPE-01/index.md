# Finding the right records for the planet hunt

**What changed:** We matched the 20 known planets in our first test to telescope records and demonstrated that the search can read data from both Kepler and TESS. One test star didn't have the standard TESS light curve we expected. We found an alternate public record covering five observing sectors.

**Why it matters:** An orbiting planet can briefly dim its star. Planets that orbit farther out offer fewer chances to see that dip, and the telescope might be looking elsewhere when it happens. Before asking software to find those faint signals, we need to know which records cover each star and where the gaps are.

![Three TESS sector spans for one benchmark star](tess-sector-spans.png)

Each bar connects the first and last usable measurement in one sector for a different test star. It shows the gaps between sectors, not the shorter gaps within each sector, and it does not mark any detected transit.

**What we're doing now:** Preparing the search for planets that show up in only one or two dips. In a development test on one Kepler star, the software flagged a possible repeating pattern, but two predicted dips fell in gaps. We kept that result as a diagnostic, not a recovery.

**What comes next:** Run the full blind test on Homebox. The software will get the telescope records, not the known periods or transit times. The target is to recover at least 18 of 20. No benchmark score or new planet claim yet.

## Technical notes and evidence

- [Control target mapping](control-targets.md): 20 controls across eight Kepler and eight TESS hosts. [Mapping receipt](control-targets.json)
- [Kepler periodic smoke test](periodic-smoke.md): 65,261 cadences from 18 products; no verified recovery. [Search receipt](periodic-smoke.json)
- [TESS observing-span test](tess-ingestion.md): 48,395 usable cadences across three sectors. [Stream receipt](tess-ingestion.json)
- [TESS archive inventory](tess-coverage.md): 165 target-sector pairs with standard SPOC products in S3. [Coverage receipt](tess-coverage.json)
- [TESS alternate archive path](tess-qlp-fallback.md): 35,850 usable cadences for the last host. [QLP receipt](tess-qlp-fallback.json)
