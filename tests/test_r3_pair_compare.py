import json

from src.r3_pair_compare import compare, render


def pk(period, epoch=150.0):
    return {"iteration": 0, "period_days": period, "epoch": epoch, "sde": 20.0,
            "windows": [{"epoch": epoch + k * period, "cadences": 9} for k in range(3)],
            "vetting": {"snr_per_transit": [8.0, 8.0, 8.0]}}


def write(d, kind, kic, peaks):
    (d / kind).mkdir(parents=True, exist_ok=True)
    (d / kind / f"{kic}.json").write_text(json.dumps({"status": "ok", "kind": kind, "archive_id": kic,
                                                       "periodic": {"peaks": [pk(p) for p in peaks]}}))


def test_paired_counts_and_estimate(tmp_path):
    new, old = tmp_path / "new", tmp_path / "old"
    write(old, "reflect", 1, [400.0]); write(new, "reflect", 1, [400.0])      # persists
    write(old, "scramble", 2, [500.0]); write(new, "scramble", 2, [])         # removed
    for k in range(3, 7):
        write(old, "reflect", k, []); write(new, "reflect", k, [200.0] if k == 3 else [])
    sel = tmp_path / "sel.json"
    sel.write_text(json.dumps({"passing_at_3d": ["reflect 1", "scramble 2"],
                               "random_non_passing": [f"reflect {k}" for k in range(3, 7)], "tune_non_passing_total": 8}))
    s = compare(new, old, sel)
    assert (s["persist"], s["passing_at_3d"], s["new"], s["sample"]) == (1, 2, 1, 4)
    assert abs(s["rate_new_estimate"] - (1 + 1 * 8 / 4) / 10) < 1e-12 and abs(s["rate_3d"] - 0.2) < 1e-12
    assert "**1/2**" in render(s)
