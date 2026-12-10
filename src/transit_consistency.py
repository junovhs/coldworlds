"""Per-transit consistency check for a TLS peak (READY-01, candidate rule v1-rc).

A real periodic transit dims the star every time it passes. Noise that TLS stitches
into a "periodic" signal usually rests on one or two strong events plus windows
that carry nothing. This check reads the per-transit SNR TLS already reports
(`vetting.snr_per_transit`) and asks that enough transits each carry their share.

Transits with SNR exactly 0 have no data in the window (TLS's convention) and are
ignored. A transit is "good" when its SNR is at least `share` times the SNR an
equal split of the total would give it.

Settings below were chosen on the 66 flipped pilot stars and the 26 recovered
pilot injections (docs/reports/READY-01/consistency.md), so they are tuned, not
validated: a fresh, larger flipped sample has to confirm them.
"""
import math

MIN_SDE = 12.0
MIN_GOOD_TRANSITS = 3
SHARE = 0.5
MIN_GOOD_FRACTION = 0.75


def transit_snrs(peak):
    """Per-transit SNRs with data (finite and nonzero)."""
    if "snr_per_transit" not in (peak.get("vetting") or {}):
        # Receipts made before OPS-02 lack TLS vetting fields; treating that as "no transits"
        # silently rejected every bench planet in attempt 3. Refuse instead.
        raise ValueError("Peak has no vetting.snr_per_transit; re-search with current code")
    values = peak["vetting"]["snr_per_transit"] or []
    return [float(x) for x in values if x is not None and math.isfinite(x) and x != 0.0]


def consistency(peak, share=SHARE):
    """Return counts used by the rule: transits with data, good transits, fraction."""
    snrs = transit_snrs(peak)
    if not snrs:
        return {"with_data": 0, "good": 0, "fraction": 0.0}
    total = math.sqrt(sum(max(x, 0.0) ** 2 for x in snrs))
    expected = total / math.sqrt(len(snrs))
    good = sum(1 for x in snrs if x >= share * expected)
    return {"with_data": len(snrs), "good": good, "fraction": good / len(snrs)}


def passes(peak, min_sde=MIN_SDE, min_good=MIN_GOOD_TRANSITS, min_fraction=MIN_GOOD_FRACTION):
    """True when a periodic TLS peak clears SDE and the per-transit consistency rule.

    Peaks with fewer than `min_good` consistent transits fail here by design; two-transit
    signals go through the separate two-dip route, not this periodic rule.
    """
    sde = peak.get("sde")
    if sde is None or not sde >= min_sde:
        return False
    c = consistency(peak)
    return c["good"] >= min_good and c["fraction"] >= min_fraction
