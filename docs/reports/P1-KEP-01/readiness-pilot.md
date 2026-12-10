# When nearly every star trips the alarm

ColdWorlds searched 96 Kepler stars to check how the search behaves before making it bigger. The starting cutoff was too permissive to use on its own: **61 of 66 stars without a planted planet crossed it**. Some flags may be real, and others may be noise or eclipsing stars. This is not a false-alarm rate or a discovery count.

![Scores for the 66 stars without planted signals](../../plots/ready01-pilot-cutoff.png)

## Technical details

- At 2026-12-10T03:58:44Z, all 96 completed target IDs matched the frozen pilot list, success log and their on-disk search receipts. The pilot had 30 planted tests and 66 unmodified stars. 53 of 96 ran all six periodic search passes. One star lacked sufficient coverage for the pilot's eight-product rule.
- The next test looks for apparent dips after reflecting brightness around its baseline. The initial eight-star check tests the procedure, not the 1% false-alarm goal.
- [Per-pass scores, source hashes and manifest digest](verified-pilot-scores.json). Development pilot only; the original production shards remain cancelled.
