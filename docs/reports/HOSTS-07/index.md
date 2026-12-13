# HOSTS-07: event archive v0 (CW-EO-001 §5)

Code: [`src/event_archive.py`](../../../src/event_archive.py) (tests `tests/test_event_archive.py`). Records: [`archive/`](archive/), one JSON per development star, built with `python -m src.event_archive build KIND KIC --measure` from sealed CAL-V receipts (3.0 d detrending, v1 search). **Development data only; no production star.**

**What a record holds.** Every search hypothesis (each TLS pass's peak) with its DEC-14 outcome, N_good and queue: A (passes, N_good ≥ 4), B (passes, N_good = 3), C (exactly two windows with data, pair preserved), otherwise below rule. Under each hypothesis, every transit window it predicts, in one of four states that are never merged:
- **predicted window**: receipt only, nothing measured;
- **gap**: too little data;
- **weak measurement**: signed, |SNR| < 3, kept;
- **measured event**: a dip or brightening found in the flux, with a fitted mid-time, its uncertainty, the offset from the prediction and whether it lies inside the hypothesis' timing tolerance.

Each record also carries detector context (quarter, season, channel, module, output, product key), the original detector time for scrambled nulls, the receipt sha256, the time standard (BKJD), the detrending window and the archive version. A predicted window with cadences never becomes an observed transit without a flux measurement (test `test_a_predicted_window_with_cadences_is_never_an_observed_transit`). Rebuilds are byte-identical (checked by re-streaming two stars: same sha256).

**The 10 development records (2026-12-13):**

| Star | Role | Best A/B hypothesis | Window states |
|---|---|---|---|
| inject 3838436 | planted 285.5 d | 285.5 d, **A**, N_good 5 | 5/5 measured |
| inject 5394235 | planted 311.4 d | 311.4 d, **A**, N_good 4 | 4/4 measured |
| inject 6544944 | planted 494.1 d | 494.1 d, **B**, N_good 3 (plus a 662 d B alias) | 3/3 measured |
| inject 8098396 | planted 352.1 d | 352.1 d, **B**, N_good 3 | 3 measured, 1 gap |
| plain 3634051 | known K06103.01, 453.5 d | 453.6 d, **B** | 3/3 measured |
| plain 3645438 | known K04385.02, 386.4 d | 386.4 d, **B** | 3/3 measured |
| plain 7303287 | known K01353.03, 330.1 d (missed by v1) | 125.9 d **A** (a sibling); nothing at 330 d | n/a |
| reflect 8934235 | null survivor (main list at 3.0 d) | 246.5 d, **A**, N_good 4 | 4 measured, 1 weak, 1 gap |
| scramble 7017186 | null survivor (main list at 3.0 d) | 296.2 d, **A**, N_good 4 | 3 measured, 2 weak, 2 gaps |
| scramble 8547972 | null survivor (low list) | 370.9 d, **A**, N_good 4 | **0 measured**, 4 weak, 1 gap |

**First thing the archive shows:** the search's per-transit SNRs gave the scrambled null KIC 8547972 four "good" transits, but measured in the flux with red-noise-aware noise, none of its windows holds an individually measurable event. Every planted planet's covered windows do. Per-window flux evidence separates this noise survivor from real signals. It isn't a vetting rule yet: any use as one goes through DEC-25's adoption rule (planted-planet loss measured first). The two main-list null survivors still show 3–4 measured events each, so they need the dossier checks (detector coincidence, pixels).

**Limits of v0 (resolved in v1, HOSTS-10, 2026-12-13):**
- **Schema freeze:** `schema: "coldworlds.event-archive.v1"`, `archive_version: "event-archive v1 (HOSTS-10, 2026-12-13)"`. All v0 fields are preserved; v1 adds `source` (`"tls_peak" | "catalogue_koi" | "isolated_pair"`) on every hypothesis.
- **Known-planet catalogue ephemerides (§5.3):** `--koi-ephem controls/ephemeris/koi-ephem.json` adds every known KOI's catalogue ephemeris as a `source: "catalogue_koi"` hypothesis (`queue: "catalogue"`) so weak predicted transits of missed planets (e.g., K01353.03 at 330.07 d on KIC 7303287) are measured and retained.
- **Product checksums:** `--hash-products` streams each FITS product via `src.archive_stream.open_fits` and records its exact `product_sha256` (non-null).
- **Isolated two-event pairs (§5.2 queue C):** pairs from `isolated_dips` separated by `30–730 d` are preserved as `source: "isolated_pair"`, `queue: "C"`.
- **Remaining scope note:** box shape stands in for a joint transit fit in the archive; full transit fits, pixel diagnostics, and neighbour checks live in the dossier stage (`HOSTS-03`).
