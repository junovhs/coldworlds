"""CAL-17/CAL-18: why near-threshold CAL-V injections are or are not recovered.

`target_snr` is set when the planet is planted: the full box depth k^2 over every in-transit bin, against the
star's white scatter. Limb darkening, grazing impacts and ingress/egress make the real mean depth smaller, and
red noise and detrending cost more, so the SNR the search actually measures is lower. This splits two failure
modes the Staging criterion 2 can't tell apart:

  lost        no peak at the planted period (within 1%) at any SDE: the pipeline missed the signal
  below cut   a peak at the planted period exists but DEC-14 rejects it (SDE < 12 or too few good transits)

Measured SNR is the root sum of squares of TLS's per-transit SNRs (transits with data) of the planted-period
peak. Bins are by target SNR and by measured SNR. DEC-14 is read, never changed.
With --mes <file> (src.calv_mes output) each row also gets the duration-scale SNR, completeness is binned by it,
and `criterion2_mes` reports recovery at MES >= 10 with >= 3 transits (DEC-18; R2's SNR is MES, not target SNR).
Usage: python -m src.calv_diag <run_dir> [out.json] [--mes mes.json]
"""
import json
import math
import sys
from pathlib import Path
from statistics import median

from src.calv_score import wilson
from src.transit_consistency import passes, transit_snrs

BINS = [0, 5, 7, 10, 15, 20, 30, 1e9]


def _bin(x):
    for lo, hi in zip(BINS, BINS[1:]):
        if lo <= x < hi:
            return f"{lo:g}-{hi:g}" if hi < 1e9 else f">={lo:g}"
    return None


def classify(r):
    """One injection receipt -> row, or None if it has fewer than 3 transits with data."""
    inj = r["injection"]
    if inj["transits_with_data"] < 3:
        return None
    at = [pk for pk in r["periodic"]["peaks"] if abs(pk["period_days"] / inj["period_days"] - 1) <= 0.01]
    best = max(at, key=lambda pk: pk["sde"], default=None)
    measured = math.sqrt(sum(max(x, 0.0) ** 2 for x in transit_snrs(best))) if best else 0.0
    return {"kic": int(r["archive_id"]), "period_days": inj["period_days"], "target_snr": inj["target_snr"],
            "measured_snr": measured, "sde": best["sde"] if best else None,
            "outcome": "recovered" if best and any(passes(pk) for pk in at) else "below cut" if best else "lost"}


def _table(rows, key):
    out = {}
    for b in [_bin(x) for x in BINS[:-1]]:
        sel = [r for r in rows if _bin(r[key]) == b]
        if not sel:
            continue
        k = sum(r["outcome"] == "recovered" for r in sel)
        found = [r for r in sel if r["outcome"] != "lost"]
        out[b] = {"n": len(sel), "recovered": k, "wilson95": wilson(k, len(sel)),
                  "below_cut": sum(r["outcome"] == "below cut" for r in sel),
                  "lost": len(sel) - len(found),
                  "median_measured_over_target": median(r["measured_snr"] / r["target_snr"] for r in found) if found else None,
                  "median_sde_at_period": median(r["sde"] for r in found) if found else None}
    return out


MES_CRITERION = 10.0   # DEC-18


def diagnose(run_dir, mes=None):
    rows = []
    for p in sorted((Path(run_dir) / "inject").glob("*.json")):
        r = json.loads(p.read_text())
        if r.get("status") == "ok" and (row := classify(r)):
            if mes is not None:
                m = mes.get(str(row["kic"]))
                row["mes"] = m["mes"] if m else None
                row["beta"] = m["beta"] if m else None
            rows.append(row)
    ge10 = [r for r in rows if r["target_snr"] >= 10]
    k = sum(r["outcome"] == "recovered" for r in ge10)
    return {"n": len(rows), "criterion2": {"n": len(ge10), "recovered": k, "wilson95": wilson(k, len(ge10))},
            "by_target_snr": _table(rows, "target_snr"), "by_measured_snr": _table(rows, "measured_snr"),
            **(_mes_tables(rows) if mes is not None else {}), "rows": rows}


def _mes_tables(rows):
    have = [r for r in rows if r.get("mes") is not None]
    ge = [r for r in have if r["mes"] >= MES_CRITERION]
    k = sum(r["outcome"] == "recovered" for r in ge)
    return {"criterion2_mes": {"mes_min": MES_CRITERION, "n": len(ge), "recovered": k, "wilson95": wilson(k, len(ge)),
                               "rows_with_mes": len(have), "rows_without_mes": len(rows) - len(have)},
            "by_mes": _table(have, "mes")}


def main(argv):
    mes = None
    if "--mes" in argv:
        i = argv.index("--mes")
        mes = json.loads(Path(argv[i + 1]).read_text())
        argv = argv[:i] + argv[i + 2:]
    out = diagnose(argv[0], mes)
    text = json.dumps(out, indent=1)
    if len(argv) > 1:
        Path(argv[1]).write_text(text + "\n")
    print(json.dumps({k: v for k, v in out.items() if k != "rows"}, indent=1))


if __name__ == "__main__":
    main(sys.argv[1:])
