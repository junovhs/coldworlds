# A coverage check caught short records during calibration

The 500-star calibration is underway. We checked 170 completed searches, including 32 carried over from the speed test. 1 of those stars have fewer than eight archived observing products, so they cannot meet the requirement for eight quarters of coverage. We're flagging them now so they don't silently enter the final sensitivity measurements.

![Search progress and the distribution of archive products per star. In orange are records with fewer than eight products.](../../plots/p1-cal-0800-coverage.png)

## Technical details

- 138 new successful log entries and 32 reused pilot receipts were matched to the frozen target list; no terminal failures recorded at this checkpoint. The run is unsealed. No recovery or false-alarm rate has been reported.
- For example, KIC 8878085 had only four quarterly long-cadence products even though its observations span about 1,200 days. This check identifies definite shortfalls; it does not assume eight products always imply eight quarters.
- [Per-target SHA-256 and product counts](0800-coverage-audit.json). These are calibration searches, not new planets or vetted candidates.
