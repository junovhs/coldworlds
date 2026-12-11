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

### Paste-ready version (captain, 2026-12-11)

> ColdWorlds is a hobby-scale search for long-period (30–1,000 d) transiting planets in archival Kepler data, using wotan (biweight, 3 d window) and transitleastsquares on one 24-core machine. Our frozen periodic rule (DEC-14) needs TLS SDE ≥ 12 plus at least 3 transits that each carry their share of the signal. Measured so far: 18/20 blind recovery on a 20-planet control bench; injection completeness 30/33 on stars with ≥ 8 quarters; on reflected (sign-flipped) light curves, a false-alarm search is finishing now. Cost is about 335 s per star for the first search pass with 16 workers, and up to about 570 s for the full 6-pass search.
>
> **Plan:** search the 3,521 Kepler confirmed/candidate planet hosts that have ≥ 8 quarters (minus benchmark hosts and 4 hosts named by Hansen & Dittmann 2026) for additional long-period planets, with the known planets' transits masked. Periodic signals use DEC-14; 1–2 transit events go to a separate pair-matching route. A 32-host pilot first. At measured rates the full run is about 20–35 hours on 16 workers (tier C). Our planning yield was 2–4 new leads.
>
> **The overlap problem:** Hansen & Dittmann (2026) searched 1,605 Kepler systems for single and paired long-period events and reported 4 leads, but did not publish their target list (a cut on the Holczer 2016 TTV catalogue with a 6-day inner-planet threshold). Other long-period searches of Kepler hosts exist too (e.g. Foreman-Mackey 2016, Uehara 2016, Herman 2019, Kawahara & Masuda 2019).
>
> **Questions:** (1) Given these prior searches, is 2–4 genuinely new leads from 3,521 hosts realistic, or will nearly everything we find already be catalogued? What yield would make this a waste of ~30 hours? (2) Should we require their exact list, accept a count-validated reconstruction of their cut, or restrict to hosts their cut excluded? (3) Is a 32-host pilot, stratified by quarter count and planet multiplicity, with separate ≥3-transit and 1–2-event routes, enough to decide on the production run? What pilot result (mask leakage from known planets, false-alarm rate, runtime, fraction of signals that are already-known planets) should make us stop?

## Science review answer

Pending; no launch.
