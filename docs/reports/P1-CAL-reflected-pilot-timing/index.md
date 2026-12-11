# A closer look takes time

After the search finds a strong pattern, it hides that pattern and looks again. We checked how long that took on 32 stars in the earlier flipped-brightness pilot. Workers that searched twice took a median of about **3.2 minutes**. For those that searched six times, it was **9.5 minutes**. This helps explain why a pilot that includes difficult records matters. It does not tell us how often noise fools the search.

![Measured worker minutes for 32 stars, grouped by number of searches. The median rises from 3.2 minutes for two searches to 9.5 for six.](../../plots/p1-cal-reflected-pilot-timing.png)

**Technical details.** All 32 of the captain's pilot receipts matched the frozen list, settings and expected search sequence; all 32 copies in the larger run match byte-for-byte. Pilot worker logs were empty. We used the receipt's per-worker elapsed time, including data reads and processing: median 401.05 seconds, range 155.4–672.4 seconds, across all 32 selected reruns. These are not total wall time or a representative sample of fresh stars; the pilot specifically selected records above the first-pass cutoff. It does not set an ETA for the shuffled-year pilot. The 256-record run remains blocked; neither the missing result nor the shifted repeat was replaced or scored.

[Timing values and receipt hashes](timing.json) · [Plot code](plot.py). Replay from the original run directories with `PYTHONPATH=. python -m src.reflected_pilot_timing docs/reports/P1-CAL-NULL`.
