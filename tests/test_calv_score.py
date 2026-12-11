import json

from src.calv_score import score, wilson


def pk(period, epoch=150.0):
    return {"iteration": 0, "period_days": period, "epoch": epoch, "sde": 20.0,
            "windows": [{"epoch": epoch + k * period, "cadences": 9} for k in range(3)],
            "vetting": {"snr_per_transit": [8.0, 8.0, 8.0]}}


def test_scores_each_population(tmp_path):
    run = tmp_path
    for k in ("reflect", "inject", "plain"):
        (run / k).mkdir()
    (run / "reflect" / "1.json").write_text(json.dumps({"status": "ok", "kind": "reflect", "archive_id": 1, "wall_s": 400, "periodic": {"peaks": [pk(400.0)]}}))
    (run / "reflect" / "2.json").write_text(json.dumps({"status": "skipped", "kind": "reflect", "archive_id": 2, "wall_s": 5}))
    inj = {"period_days": 200.0, "epoch": 150.05, "target_snr": 8.0, "transits_with_data": 3}
    (run / "inject" / "3.json").write_text(json.dumps({"status": "ok", "kind": "inject", "archive_id": 3, "wall_s": 300, "injection": inj, "periodic": {"peaks": [pk(200.5)]}}))
    (run / "plain" / "4.json").write_text(json.dumps({"status": "ok", "kind": "plain", "archive_id": 4, "wall_s": 300, "periodic": {"peaks": [pk(54.4)]}}))
    koi = tmp_path / "koi.csv"
    koi.write_text("kepid,kepoi_name,koi_disposition,koi_period\n4,K1.01,CONFIRMED,54.42\n4,K1.02,CONFIRMED,120.0\n")
    s = score(run, koi)
    assert s["R3_nulls_search_stage"]["reflect"]["with_pass"] == 1 and s["R7_cost"]["reflect"]["skipped"] == 1
    assert s["R2_completeness"][0]["recovered"] == 1 and s["R2_completeness"][0]["epoch_ok"] == 1
    assert s["R1_known"]["planets"] == 2 and s["R1_known"]["recovered"] == 1


def test_wilson():
    lo, hi = wilson(18, 20)
    assert 0.69 < lo < 0.70 and 0.97 < hi < 0.98
