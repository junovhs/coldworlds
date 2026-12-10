# 3,521 Kepler stars have enough archived quarters for a closer look

We checked how often Kepler recorded stars already known or suspected to host a planet. Most have at least eight observing quarters in the archive, enough to keep on a preliminary list. This is a map of where we could look, not a search result. We still need to check which observations are usable and which stars a previous team already searched.

![Distribution of archive observing quarters across 3,611 stars. Seventy-eight fall below eight quarters.](../../plots/p1-hosts-readiness.png)

## Technical details

On 2026-12-10 the [NASA Exoplanet Archive cumulative KOI table](https://exoplanetarchive.ipac.caltech.edu/docs/API_kepcandidate_columns.html) provided 4,725 rows marked confirmed or candidate, covering 3,611 distinct KIC IDs. We listed stpubdata public long-cadence Kepler light-curve keys once per host (124.46 s total, no failed listings, no FITS read). Counted unique DR25 quarters from the [MAST timestamp mapping](https://archive.stsci.edu/kepler/cbv.html), counting the header-verified duplicate Q4 suffix only once. This establishes product presence; it does not guarantee good-quality flux cadences. Of 3,611 stars, 78 had fewer than eight product quarters. Excluding the eight Kepler benchmark hosts and four KICs explicitly listed as hosts for published signals in [Hansen & Dittmann 2026](https://arxiv.org/abs/2608.23425) left 3,521 metadata-qualified IDs. Their exact 1,605-host search roster was not located in the paper or its data availability statement; do not treat this count as disjoint or launch-ready. Their methods refer to the Holczer 2016 table and a six-day period cut. We did not substitute a current-database period cut for the authors' historical sample or contact the authors.

The current snapshot has launch_ready set to false. Resolve overlap and cadence usability, obtain Science review, then satisfy CAL-02, PIPE-02 and pilot readiness before any long run. [Draft plan](../../runs/P1-HOSTS.md) · [Frozen IDs and exclusions](../../../shards/P1-HOSTS-targets.json) · [NASA KOI input snapshot](koi.csv.gz) · [Per-ID product quarter snapshot](coverage.json.gz) · [Code](../../../src/hosts_readiness.py).

To reproduce selection from Git without network or FITS:

    p=docs/reports/P1-HOSTS-readiness
    PYTHONPATH=. python -m src.hosts_readiness "$p/koi.csv.gz" /tmp/hosts.json --freeze-from "$p/coverage.json.gz" --control-targets docs/reports/PIPE-01/control-targets.json --benchmark controls/benchmark_v1.json
    cmp /tmp/hosts.json shards/P1-HOSTS-targets.json
