import json

import numpy as np

from src.r1_mask_compare import clipped_fraction, compare, render


def pk(period, epoch=150.0):
    return {"iteration": 0, "period_days": period, "epoch": epoch, "sde": 20.0,
            "windows": [{"epoch": epoch + k * period, "cadences": 9} for k in range(3)],
            "vetting": {"snr_per_transit": [8.0, 8.0, 8.0]}}


def rec(kic, peaks, masked=(), kept=()):
    return {"status": "ok", "kind": "plain", "archive_id": kic, "coverage": [[100.0, 1500.0]],
            "periodic": {"peaks": [pk(p) for p in peaks]},
            "known_mask": {"masked": list(masked), "kept_in_curve": list(kept), "masked_fraction": 0.1}}


def test_clipped_fraction_counts_only_the_planets_own_transit():
    t = np.arange(0.0, 400.0, 0.02)
    sib = [{"name": "K9.01", "period": 100.0, "t0": 50.0, "duration_days": 0.5}]
    assert clipped_fraction(t, 100.0, 50.0, 0.5, sib) == 1.0
    assert clipped_fraction(t, 100.0, 80.0, 0.5, sib) == 0.0


def test_states_and_counts(tmp_path):
    m, u = tmp_path / "m", tmp_path / "u"
    for d in (m, u):
        (d / "plain").mkdir(parents=True)
    # host 4: K1.01 kept, K1.02 gained, K1.03 lost, K1.04 missed
    (m / "plain" / "4.json").write_text(json.dumps(rec(4, [54.4, 120.0], masked=["K1.05 (CONFIRMED)"],
                                                      kept=["K1.01", "K1.02", "K1.03", "K1.04"])))
    (u / "plain" / "4.json").write_text(json.dumps(rec(4, [54.4, 200.0])))
    koi = tmp_path / "koi.csv"
    koi.write_text("kepid,kepoi_name,koi_disposition,koi_period\n4,K1.01,CONFIRMED,54.42\n4,K1.02,CONFIRMED,120.0\n"
                   "4,K1.03,CONFIRMED,200.0\n4,K1.04,CONFIRMED,300.0\n4,K1.06,FALSE POSITIVE,77.0\n")
    cat = tmp_path / "cat.json"
    rows = [{"kepid": 4, "source": "koi", "name": f"K1.0{i} (CONFIRMED)", "period": p, "t0": 150.0,
             "duration_days": 0.3} for i, p in ((1, 54.42), (2, 120.0), (3, 200.0), (4, 300.0), (5, 5.0))]
    cat.write_text(json.dumps({"rows": rows, "rows_sha256": "x"}))
    s = compare(m, u, koi, cat)
    assert s["planets"] == 4 and s["states"] == {"kept": 1, "gained": 1, "lost": 1, "missed": 1}
    assert s["masked"]["recovered"] == 2 and s["unmasked"]["recovered"] == 2
    lost = [r for r in s["rows"] if r["state"] == "lost"][0]
    assert lost["koi"] == "K1.03" and lost["clipped"] is not None and lost["clipped"] > 0.9   # 5 d sibling shares t0
    md = render(s)
    assert "kept 1, gained 1, lost 1, missed both ways 1" in md and "| 4 | K1.03 |" in md and "this run against CAL-V" in md
