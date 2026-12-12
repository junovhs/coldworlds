"""CAL-V calibration campaign: one job = (kind, KIC). Every job writes exactly one receipt, success or skip.

Kinds
  reflect   full release search on the median-reflected flattened light curve (null; src.sde_calibration)
  scramble  full release search on the Kepler-year-block derangement (null; src.sde_calibration)
  inject    full release search (src.control_bench.search_host, frozen) with one planted planet whose
            depth is set from the star's own noise to hit a drawn target SNR (log-uniform 5-30), so the
            completeness curve can be fitted against SNR near the detection threshold (Science, 2026-12-11)
  plain     full release search on the real light curve (known planets R1, known false positives R5)

A star that the frozen pipeline refuses (for example fewer than 8 usable products) gets a "skipped" receipt
with the reason, so completion is checkable without treating a refusal as a crash.
"""
import argparse
import hashlib
import json
import time
import traceback
from pathlib import Path

import numpy as np

INJECT_SEED = "coldworlds-calv-inject-v1"
INJECT_PERIOD_DAYS = (30.0, 730.0)   # log-uniform; 3 transits are impossible above ~735 d in Kepler
INJECT_SNR = (5.0, 30.0)             # log-uniform target SNR over all in-transit binned cadences
INJECT_IMPACT = (0.0, 0.9)
MAX_RP_RS = 0.3


def _rng(kic):
    h = hashlib.sha256(f"{INJECT_SEED}:{kic}".encode()).digest()
    return np.random.default_rng(int.from_bytes(h[:8], "big"))


def _geometry(period, k, impact):
    from src.injection import AU_IN_R_SUN
    a = (period / 365.25) ** (2 / 3) * AU_IN_R_SUN
    inc = float(np.degrees(np.arccos(impact / a)))
    dur = period / np.pi * np.arcsin(np.sqrt((1 + k) ** 2 - impact ** 2) / (a * np.sin(np.radians(inc))))
    return a, inc, float(dur)


def plan_injection(kic, t_binned, flat_binned):
    """Draw period/epoch/impact/target SNR, then solve the depth from this star's own scatter."""
    rng = _rng(kic)
    period = float(np.exp(rng.uniform(*np.log(INJECT_PERIOD_DAYS))))
    impact = float(rng.uniform(*INJECT_IMPACT))
    target = float(np.exp(rng.uniform(*np.log(INJECT_SNR))))
    t0 = float(t_binned.min() + rng.uniform(0, period))
    good = np.isfinite(flat_binned)
    sigma = float(1.4826 * np.median(np.abs(flat_binned[good] - np.median(flat_binned[good]))))
    k = 0.02
    for _ in range(4):
        a, inc, dur = _geometry(period, k, impact)
        phase = ((t_binned - t0 + 0.5 * period) % period) - 0.5 * period
        n_in = int(np.count_nonzero(np.abs(phase) <= dur / 2))
        if n_in == 0:
            break
        depth = target * sigma / np.sqrt(n_in)
        k = float(min(np.sqrt(depth), MAX_RP_RS))
    a, inc, dur = _geometry(period, k, impact)
    epochs = t0 + period * np.arange(np.ceil((t_binned.min() - t0) / period),
                                     np.floor((t_binned.max() - t0) / period) + 1)
    with_data = int(sum(np.any(np.abs(t_binned - e) <= dur / 2) for e in epochs))
    return {"period_days": period, "epoch": t0, "rp_over_rs": k, "a_over_rs": a, "impact": impact,
            "inc_deg": inc, "duration_hours": dur * 24, "depth_approx": k ** 2,
            "target_snr": target, "noise_per_bin": sigma, "in_transit_bins": n_in,
            "transits_with_data": with_data, "capped": k >= MAX_RP_RS, "seed": INJECT_SEED}


def _cached_lcs(kic):
    from src.blind_search import read_manifest_target
    return list(read_manifest_target("Kepler", kic, {}))


def frozen_injection(receipt):
    """CAL-34: replant exactly the planet an earlier inject receipt planted (depth is solved from the scatter
    after detrending, so a different window would otherwise plant a different planet)."""
    if receipt.get("kind") != "inject" or not isinstance(receipt.get("injection"), dict):
        raise ValueError("not an inject receipt")
    return dict(receipt["injection"], frozen_from_receipt=True)


def run_inject(kic, lcs, mask=None, truth=None):
    """truth: a frozen injection (frozen_injection) to replant instead of planning one from this window's scatter."""
    if truth is not None:
        from src.control_bench import search_host
        return {"injection": truth, **search_host("Kepler", kic, {}, inject=truth, mask=mask)}
    from wotan import flatten
    from src.control_bench import TLS_BIN_DAYS, _bin, search_host, wotan_window
    ts, fs = [], []
    for _, lc in lcs:
        t, f = np.asarray(lc.time.value, float), np.asarray(lc.flux.value, float)
        good = np.isfinite(t) & np.isfinite(f) & (f > 0)
        if np.count_nonzero(good) < 30:
            continue
        t, f = t[good], f[good] / np.median(f[good])
        tb, fb = _bin(t, f, TLS_BIN_DAYS)
        flat = flatten(tb, fb, method="biweight", window_length=wotan_window(), break_tolerance=0.5)
        ts.append(tb)
        fs.append(flat)
    if not ts:
        raise ValueError("No usable products")
    tb, fb = np.concatenate(ts), np.concatenate(fs)
    truth = plan_injection(kic, tb, fb)
    return {"injection": truth, **search_host("Kepler", kic, {}, inject=truth, mask=mask)}


def run_plain(kic, mask=None):
    from src.control_bench import search_host
    return search_host("Kepler", kic, {}, mask=mask)


GAP_DAYS = 0.25


def segment_context(lcs):
    """Per product: quarter, detector channel/module/output, time span and internal gaps > GAP_DAYS.
    Vetting uses this for event-to-gap distances and same-channel neighbours without re-downloading."""
    out = []
    for key, lc in lcs:
        m = lc.meta
        t = np.asarray(lc.time.value, float)
        t = np.sort(t[np.isfinite(t)])
        if t.size < 2:
            continue
        d = np.diff(t)
        gaps = [[float(t[i]), float(t[i + 1])] for i in np.flatnonzero(d > GAP_DAYS)]
        out.append({"key": str(key), "quarter": m.get("QUARTER"), "channel": m.get("CHANNEL"),
                    "module": m.get("MODULE"), "output": m.get("OUTPUT"), "season": m.get("SEASON"),
                    "t_start": float(t[0]), "t_end": float(t[-1]), "gaps": gaps})
    return out


def run_job(kind, kic, mask=None, truth=None):
    """mask: optional src.known_mask.load_entries result (PIPE-04); None keeps CAL-V's unmasked search."""
    import src.blind_search as bs
    lcs = _cached_lcs(kic)
    original = bs.read_manifest_target
    bs.read_manifest_target = lambda *a, **k: iter(lcs)   # every mode reads the same products, downloaded once
    try:
        if kind in ("reflect", "scramble"):
            from src.sde_calibration import measure
            result = measure(kic, full=True, transform="reflect" if kind == "reflect" else "scramble_years", mask=mask)
        elif kind == "inject":
            result = run_inject(kic, lcs, mask=mask, truth=truth)
        elif kind == "plain":
            result = run_plain(kic, mask=mask)
        else:
            raise ValueError(kind)
    finally:
        bs.read_manifest_target = original
    result["segment_context"] = segment_context(lcs)
    return result


SKIP_MARKERS = ("require at least 8", "No usable products", "Year scrambling requires")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("kind")
    p.add_argument("kic", type=int)
    p.add_argument("--out", type=Path, required=True)
    p.add_argument("--known-mask", type=Path, help="frozen novelty catalogue: mask every KOI on the star (PIPE-04)")
    p.add_argument("--keep-koi", action="append", default=[], help="KOI left in the curve (R1 leave-one-out)")
    p.add_argument("--injection-from", type=Path,
                   help="inject only: replant the planet recorded in this earlier receipt (CAL-34, paired windows)")
    a = p.parse_args()
    started = time.monotonic()
    truth = None
    if a.injection_from:
        src = json.loads(a.injection_from.read_text())
        if a.kind != "inject" or int(src.get("archive_id", -1)) != a.kic:
            raise SystemExit("--injection-from needs kind inject and a receipt for the same star")
        truth = frozen_injection(src)
    mask = None
    if a.known_mask:
        from src.known_mask import load_entries
        mask = load_entries(a.known_mask, a.kic, keep_names=a.keep_koi)
    try:
        result = {"status": "ok", "kind": a.kind, **run_job(a.kind, a.kic, mask=mask, truth=truth)}
    except Exception as exc:   # a refusal by the frozen pipeline is a skip; anything else re-raises
        if not any(m in str(exc) for m in SKIP_MARKERS):
            traceback.print_exc()
            raise
        result = {"status": "skipped", "kind": a.kind, "archive_id": a.kic, "reason": str(exc)}
    result["wall_s"] = round(time.monotonic() - started, 1)
    a.out.parent.mkdir(parents=True, exist_ok=True)
    tmp = a.out.with_suffix(".tmp")
    tmp.write_text(json.dumps(result, allow_nan=False, indent=1, default=float) + "\n")
    tmp.replace(a.out)


if __name__ == "__main__":
    main()
