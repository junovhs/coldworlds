"""Measure TLS scores on transformed Kepler light curves.

Default is the first pass only (READY-01). --full runs the release multi-pass search
(same stop rule as control_bench.periodic_search) for the P1-CAL-NULL check."""
import argparse
import json
import time
from pathlib import Path


def invert_flux(flux):
    """Reflect normalized flux about its median, retaining cadence and gaps."""
    import numpy as np
    flux = np.asarray(flux, dtype=float)
    return 2 * np.median(flux) - flux


KEPLER_YEAR_DAYS = 372.53


def scramble_years(archive_id, quarters):
    """Permute occupied Kepler years and leave intra-quarter samples intact."""
    import numpy as np

    if not quarters:
        raise ValueError("No quarters")
    years = sorted({q // 4 for q, _, _ in quarters})
    if len(years) < 2:
        raise ValueError("Year scrambling requires at least two occupied blocks")
    rng = np.random.Generator(np.random.PCG64(archive_id))
    while True:
        destinations = rng.permutation(years).tolist()
        if all(old != new for old, new in zip(years, destinations)):
            break
    permutation = dict(zip(years, destinations))
    shifted = []
    for q, times, flux in quarters:
        times, flux = np.asarray(times, float), np.asarray(flux, float)
        if (times.ndim != 1 or times.shape != flux.shape or not times.size or
                not np.isfinite(times).all() or not np.isfinite(flux).all() or
                np.any(np.diff(times) <= 0)):
            raise ValueError("Each quarter segment must have aligned, ordered finite samples")
        old = q // 4
        new = permutation[old]
        shifted.append((q + 4 * (new-old), times+(new-old)*KEPLER_YEAR_DAYS, flux))
    return shifted, permutation


def measure(archive_id, full=False, transform="reflect", mask=None):
    import numpy as np
    from wotan import flatten
    from src.blind_search import read_manifest_target
    from src.control_bench import TLS_BIN_DAYS, TLS_ITERATIONS, _bin, periodic_search, wotan_window

    if transform not in ("reflect", "scramble_years"):
        raise ValueError("Unknown transform")
    from src.known_mask import Tally
    started = time.monotonic()
    tally = Tally(mask)          # PIPE-04: catalogued KOIs masked in original time, before reflect or scramble
    parts, quarters = [], []
    for key, lc in read_manifest_target("Kepler", archive_id, {}):
        if int(lc.meta["TARGETID"]) != archive_id:
            raise ValueError(f"Target ID mismatch: {key}")
        t, f = np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float)
        good = np.isfinite(t) & np.isfinite(f) & (f > 0)
        order = np.argsort(t[good])
        t, ix = np.unique(t[good][order], return_index=True)
        f = f[good][order][ix]
        t, f = tally.apply(t, f)
        if len(t) < 30:
            continue
        t, f = _bin(t, f / np.median(f), TLS_BIN_DAYS)
        f = flatten(t, f, method="biweight", window_length=wotan_window(), break_tolerance=0.5)
        good = np.isfinite(f) & (f > 0)
        parts.append((t[good], f[good]))
        if transform == "scramble_years" and np.count_nonzero(good) >= 30:
            quarters.append((int(lc.meta["QUARTER"]), t[good], f[good]))
    if len(parts) < 8:
        raise ValueError(f"Only {len(parts)} usable products; require at least 8")
    metadata = {}
    if transform == "scramble_years":
        n_quarters = len({q for q, _, _ in quarters})
        if n_quarters < 8:
            raise ValueError(f"Only {n_quarters} distinct usable quarters; require at least 8")
        shifted, permutation = scramble_years(archive_id, quarters)
        parts = [(t, f) for _, t, f in shifted]
        metadata = {"distinct_quarters": n_quarters, "year_blocks": len(permutation),
                    "year_block_old_to_new": permutation, "year_length_days": KEPLER_YEAR_DAYS,
                    "rng_seed": archive_id, "rng_algorithm": "PCG64"}
    t = np.concatenate([p[0] for p in parts])
    f = np.concatenate([p[1] for p in parts])
    order = np.argsort(t)
    t, ix = np.unique(t[order], return_index=True)
    if transform == "scramble_years":
        if len(t) != len(f):
            raise ValueError("Year shift creates duplicate timestamps; do not drop cadences")
        transformed = f[order][ix]
        label = "season_preserving_year_block_derangement"
    else:
        transformed = invert_flux(f[order][ix])
        label = "reflect_flattened_flux_about_median"
    if not np.all(transformed > 0):
        raise ValueError("Transform produced nonpositive normalized flux")
    result = periodic_search(t, transformed, max_passes=TLS_ITERATIONS if full else 1)
    if not result["peaks"] or result["peaks"][0]["sde"] is None:
        raise ValueError("No finite TLS score")
    return {"archive_id": archive_id, "transform": label, **metadata,
            "search": "full" if full else "first_pass",
            "segments": len(parts), "periodic": result, "runtime_s": round(time.monotonic()-started, 1),
            **({"known_mask": tally.receipt()} if mask else {})}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive_id", type=int)
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--full", action="store_true", help="run every pass of the release search")
    parser.add_argument("--transform", choices=["reflect", "scramble_years"], default="reflect",
                        help="Scrambling requires a separately vetted, frozen target list")
    args = parser.parse_args()
    result = measure(args.archive_id, full=args.full, transform=args.transform)
    tmp = args.out.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, allow_nan=False, indent=2) + "\n")
    tmp.replace(args.out)


if __name__ == "__main__":
    main()
