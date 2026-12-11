import json

from src.vetting_tune import collect, side

CTX = [{"key": "k", "quarter": 1, "channel": 5, "season": 1, "t_start": 100.0, "t_end": 1500.0, "gaps": []}]


def peak(it, period, sde=20.0):
    return {"iteration": it, "period_days": period, "epoch": 150.0, "duration_days": 0.4, "sde": sde,
            "windows": [{"epoch": 150.0 + k * period, "cadences": 10} for k in range(3)],
            "vetting": {"snr_per_transit": [8.0, 8.0, 8.0]}}


def test_labels_and_star_level_split(tmp_path):
    run = tmp_path / "run"
    for kind in ("reflect", "inject", "plain"):
        (run / kind).mkdir(parents=True)
    w = lambda kind, kic, d: (run / kind / f"{kic}.json").write_text(json.dumps(d))
    w("reflect", 11, {"status": "ok", "archive_id": 11, "segment_context": CTX, "periodic": {"peaks": [peak(0, 400.0)]}})
    w("inject", 11, {"status": "ok", "archive_id": 11, "segment_context": CTX,
                     "injection": {"period_days": 200.0, "target_snr": 9.0},
                     "periodic": {"peaks": [peak(0, 201.0), peak(1, 333.0)]}})
    w("plain", 22, {"status": "ok", "archive_id": 22, "segment_context": CTX, "periodic": {"peaks": [peak(0, 54.4)]}})
    koi = tmp_path / "koi.csv"
    koi.write_text("kepid,kepoi_name,koi_disposition,koi_period\n22,K1.01,CONFIRMED,54.42\n")
    rows = collect(run, koi)
    labels = sorted((r["kind"], r["label"]) for r in rows)
    assert labels == [("inject", "inj_recovered"), ("plain", "known"), ("reflect", "null")]
    assert {r["side"] for r in rows if r["kic"] == 11} == {side(11)}
    assert sum(side(k) == "tune" for k in range(2000)) in range(900, 1100)
