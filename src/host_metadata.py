"""Per-host observing metadata for the 500-host selection (HOSTS-08, CW-CR-002) and roster checks (L5).

`fetch KIC --out f.json` reads every Kepler long-cadence product the search reads (PDCSAP flux
through Lightkurve's default quality mask, NaN cadences removed, as in src.kepler_stream) and keeps
only metadata:
  - the usable cadences as contiguous segments [start, end, count] (BKJD days);
  - SHA-256 and byte size of every FITS product;
  - per quarter: MODULE, OUTPUT, CROWDSAP and FLFRCSAP from the headers.
Flux values are never stored or examined.

`seal DIR QUEUE` writes DONE (every queued KIC has a valid receipt) or HALT.json listing failures.
`segments_to_times` rebuilds the cadence timestamps that src.host_selection.kepler_window scores.
"""

import argparse
import hashlib
import json
import sys
from pathlib import Path

import numpy as np

SCHEMA = "coldworlds.host-metadata.v1"
CADENCE_D = 0.0204336  # Kepler long cadence, 29.4244 min
GAP_FACTOR = 1.5


def segments(times, cadence=CADENCE_D):
    """Contiguous runs of usable cadences: [[start, end, count], ...]."""
    t = np.sort(np.asarray(times, dtype=float))
    if t.size == 0:
        return []
    breaks = np.flatnonzero(np.diff(t) > GAP_FACTOR * cadence)
    starts = np.r_[0, breaks + 1]
    ends = np.r_[breaks, t.size - 1]
    return [[round(float(t[a]), 6), round(float(t[b]), 6), int(b - a + 1)] for a, b in zip(starts, ends)]


def segments_to_times(segs):
    """Rebuild timestamps from segments (evenly spaced within each run)."""
    parts = [np.linspace(a, b, n) if n > 1 else np.array([a]) for a, b, n in segs]
    return np.concatenate(parts) if parts else np.array([])


def _quarter(key):
    from lightkurve.io.kepler import read_kepler_lightcurve
    from src.archive_stream import open_fits
    with open_fits(key) as buf:
        raw = buf.getvalue()
        lc = read_kepler_lightcurve(buf).remove_nans()
        meta = lc.meta
        info = {"key": key, "sha256": hashlib.sha256(raw).hexdigest(), "bytes": len(raw),
                "quarter": meta.get("QUARTER"), "module": meta.get("MODULE"), "output": meta.get("OUTPUT"),
                "crowdsap": meta.get("CROWDSAP"), "flfrcsap": meta.get("FLFRCSAP"), "cadences": len(lc)}
        return info, np.asarray(lc.time.value, dtype=float)


def fetch(kic):
    from src.kepler_stream import long_cadence_keys
    keys = long_cadence_keys(int(kic))
    products, times = [], []
    for key in keys:
        info, t = _quarter(key)
        products.append({k: (float(v) if isinstance(v, (np.floating,)) else v) for k, v in info.items()})
        times.append(t)
    allt = np.concatenate(times) if times else np.array([])
    return {"schema": SCHEMA, "kic": int(kic), "status": "ok", "products": products,
            "n_cadences": int(allt.size), "segments": segments(allt)}


def valid(path, kic):
    try:
        d = json.loads(Path(path).read_text())
        return d["schema"] == SCHEMA and d["kic"] == int(kic) and d["status"] == "ok" and d["products"] \
            and sum(s[2] for s in d["segments"]) == d["n_cadences"]
    except (OSError, ValueError, KeyError, TypeError):
        return False


def seal(out, queue):
    out = Path(out)
    kics = [int(x) for x in Path(queue).read_text().split()]
    digests, bad = {}, []
    for k in kics:
        p = out / f"{k}.json"
        if valid(p, k):
            digests[str(k)] = hashlib.sha256(p.read_bytes()).hexdigest()
        else:
            bad.append(k)
    report = {"schema": SCHEMA, "jobs": len(kics), "valid": len(digests), "bad": bad,
              "queue_sha256": hashlib.sha256(Path(queue).read_bytes()).hexdigest(), "receipts": digests}
    if (out / "DONE").exists() or (out / "HALT.json").exists():
        raise ValueError("Final marker exists")
    (out / ("HALT.json" if bad else "DONE")).write_text(json.dumps(report, indent=1) + "\n")
    return not bad


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="cmd", required=True)
    f = sub.add_parser("fetch")
    f.add_argument("kic", type=int)
    f.add_argument("--out", required=True)
    s = sub.add_parser("seal")
    s.add_argument("out")
    s.add_argument("queue")
    a = ap.parse_args()
    if a.cmd == "fetch":
        res = fetch(a.kic)
        tmp = Path(a.out + ".tmp")
        tmp.write_text(json.dumps(res, separators=(",", ":")) + "\n")
        tmp.rename(a.out)
    else:
        sys.exit(0 if seal(a.out, a.queue) else 1)


if __name__ == "__main__":
    main()
