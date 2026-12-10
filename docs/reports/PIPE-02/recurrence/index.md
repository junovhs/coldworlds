# Seven stars kept the same rhythm after we removed the dips

If a planet crosses a star only at predictable times, removing those crossings should weaken the pattern. For seven stars, the search found nearly the same rhythm anyway. These are worth flagging as possible repeating brightness changes rather than isolated crossings. It does not clear the remaining signals or rule out every astrophysical explanation.

![Search pass and period for 46 unvetted peaks. Thirty-seven recurring peaks are at roughly 30–37 days.](../../../plots/pipe02-post-mask-recurrence.png)

## Technical details

Checks the frozen P1-CAL periodic search receipts, not reprocessed photometry. With the original twice-duration transit mask recorded, both members of a higher-pass pair within 1% of the earlier period are flagged. The catalogue and spacecraft-period checks still run first. Of 46 unvetted peaks across 14 stars, 37 on seven stars flagged; nine peaks on nine stars did not (including two distinct short periods on stars that also had recurrence flags). This is a review flag, not a star-level rejection, a completeness correction, a measured false-alarm rate, or a Stage 3 clearance. The known Kepler-1026 b and KOI-7303.01 control outcomes are unchanged.

[Batch receipt](summary.json) · [Example card](3003991.json) · [Plot code](plot.py) · [Filter source](../../../../src/vetting.py).
