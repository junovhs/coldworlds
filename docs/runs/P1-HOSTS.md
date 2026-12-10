# P1-HOSTS: Search Kepler stars already known to host planets

Tier: not yet measured; readiness only. **Status: awaiting-science-review**. No pilot or production run is authorized.

## Purpose and value

Search Kepler stars with at least one confirmed or candidate transiting planet for overlooked, much longer orbits. A known transit makes alignment for a second planet more plausible; it is not a detection. The project previously expected 2–4 new leads, not confirmed planets. Revisit the yield after accounting for prior searches and usable data gaps, without extrapolating from the current catalogue counts alone.

## Inputs and readiness

- The [frozen metadata-qualified host snapshot](../../shards/P1-HOSTS-targets.json) is not a runnable manifest. It contains unique confirmed/candidate KOI host KIC IDs, excludes Kepler benchmark hosts and four hosts explicitly identified in [Hansen & Dittmann 2026](https://arxiv.org/abs/2608.23425), and requires at least eight distinct Kepler long-cadence quarters in AWS public archive metadata. No FITS was read. Usable quality-filtered cadences still need a preflight check before the executable manifest can be frozen.
- The exact 1,605-host Hansen & Dittmann sample was not published in the paper, which describes a cut on the [Holczer catalogue](https://arxiv.org/abs/1606.01744). Four explicit exclusions are only a verified lower bound; remaining overlap is unknown. The final frozen target list must subtract an authoritative or review-approved reconstructed sample, or use a separately justified target restriction. No launch with the present overlap uncertainty.
- CAL-02 and PIPE-02 both need to clear before a pilot. Freeze the search code and environment, quarter/cadence verification, available ephemerides for known planets and the exact mask; preserve notes for TTV planets whose observed crossings can differ from linear predictions. Use only established tools. No per-star time estimate without a representative Homebox pilot, including total archive bytes, median/tail wall time, receipt/failure counts, and the actual throughput at planned concurrency.
- Use the frozen DEC-14 periodic route for three or more consistent windows. One or two events go through separately validated single/paired vetting; do not relax DEC-14. Before a batch, test known-planet masks against preserved synthetic and known-planet controls, including overlapping windows where masking can hide a second planet.
- Require a documented measured tier, passing pilot, plan and sign-offs as applicable. Freeze new-run hashes only after Science review, use existing failure tripwires, publish compact sealed receipts outside any Ishoo worktree, and route survivors through PIPE-02 before publishing any prediction or candidate count.

## Success and stop rule

A successful run yields sealed coverage and throughput receipts, a de-duplicated pool with known crossing times masked or annotated, and individual confirmed vetoes or surviving vetting records. Report periodic, single and paired outcomes separately. Stop before production if target overlap is unresolved, real data fail the quarter minimum, the pilot cannot distinguish known crossings from new leads, the residual sample is too small to justify material compute, or the captain/readiness tripwires fail. The predicted yield is a planning hypothesis, not an acceptance gate.

## Science review question

Given 3,521 archive-qualified hosts (3,611 distinct host IDs minus 78 with fewer than eight product quarters, eight benchmark hosts and four explicitly known prior-search hosts), is a second search among these Kepler hosts likely to turn up previously unreported long-period signals? Hansen & Dittmann searched 1,605 systems for single and paired events and reported four leads. Their paper describes a cut using Holczer 2016 and a six-day inner-planet threshold but does not publish the exact KIC list. Would you require the authors' exact target list, accept a count-validated catalogue reconstruction, or prefer a disjoint restriction (e.g. specifically target systems their period cut excluded)? For an approved cohort, would a 32-host measured pilot, stratified by quarter count and multiplicity, with catalogued-crossing masks and separate three-or-more versus one/two-event routes be sufficient? Specify which mask completeness, residual overlap, false-alarm rate, runtime or expected-yield result would make production a waste, and which evidence would satisfy the bar.

## Science review answer

Pending; no launch.
