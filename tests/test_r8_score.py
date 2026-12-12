import json

from src.r8_score import score


def test_known_planet_known_and_injection_new(tmp_path):
    run = tmp_path / "run"
    for k in ("plain", "inject"):
        (run / k).mkdir(parents=True)
    pk = lambda P, e: {"iteration": 0, "period_days": P, "epoch": e, "duration_days": 0.2, "sde": 20.0,
                       "windows": [{"epoch": e + k * P, "cadences": 9} for k in range(3)],
                       "vetting": {"snr_per_transit": [8.0, 8.0, 8.0]}}
    (run / "plain" / "4.json").write_text(json.dumps({"status": "ok", "archive_id": 4, "periodic": {"peaks": [pk(54.4, 150.0)]}}))
    (run / "inject" / "5.json").write_text(json.dumps({"status": "ok", "archive_id": 5, "injection": {"period_days": 80.0},
                                                        "periodic": {"peaks": [pk(80.0, 140.0)]}}))
    koi = tmp_path / "koi.csv"
    koi.write_text("kepid,kepoi_name,koi_disposition,koi_period\n4,K1.01,CONFIRMED,54.4\n")
    import hashlib
    rows = [{"kepid": 4, "source": "koi", "name": "K1.01 (CONFIRMED)", "period": 54.4, "t0": 150.0, "duration_days": 0.2}]
    cat = tmp_path / "cat.json"
    cat.write_text(json.dumps({"rows": rows, "rows_sha256": hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()}))
    s = score(run, koi, cat)
    assert s["known_matched_correctly"] == 1 and s["injections_matched_known"] == 0 and s["passes"]
