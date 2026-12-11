import json

from src.calv_diag import diagnose


def pk(period, sde, snrs):
    return {"period_days": period, "epoch": 150.0, "sde": sde, "vetting": {"snr_per_transit": snrs}}


def inj(kic, target, peaks, n=4, period=200.0):
    return {"status": "ok", "archive_id": kic, "periodic": {"peaks": peaks},
            "injection": {"period_days": period, "target_snr": target, "transits_with_data": n}}


def test_found_below_cut_is_told_apart_from_lost_and_recovered(tmp_path):
    d = tmp_path / "inject"
    d.mkdir()
    cases = [inj(1, 16.0, [pk(200.5, 8.5, [6.0, 6.0, 6.0, 6.0])]),          # at period, SDE too low
             inj(2, 12.0, [pk(55.0, 14.0, [9.0] * 4)]),                     # wrong period only
             inj(3, 25.0, [pk(55.0, 9.0, [1.0] * 4), pk(199.0, 30.0, [9.0, 9.0, 9.0, 9.0])]),
             inj(4, 20.0, [pk(200.0, 40.0, [9.0] * 2)], n=2)]               # < 3 transits: not counted
    for c in cases:
        (d / f"{c['archive_id']}.json").write_text(json.dumps(c))
    out = diagnose(tmp_path)
    assert {r["kic"]: r["outcome"] for r in out["rows"]} == {1: "below cut", 2: "lost", 3: "recovered"}
    assert out["criterion2"]["n"] == 3 and out["criterion2"]["recovered"] == 1
    row1 = next(r for r in out["rows"] if r["kic"] == 1)
    assert abs(row1["measured_snr"] - 12.0) < 1e-9
    assert out["by_measured_snr"]["10-15"]["below_cut"] == 1


def test_mes_criterion_counts_only_injections_at_or_above_mes_10(tmp_path):
    d = tmp_path / "inject"
    d.mkdir()
    cases = [inj(1, 18.0, [pk(55.0, 9.0, [1.0] * 4)]),                       # lost, but red noise: MES 4
             inj(2, 12.0, [pk(200.0, 30.0, [9.0] * 4)]),                    # recovered at MES 11
             inj(3, 15.0, [pk(55.0, 9.0, [1.0] * 4)])]                      # no MES measured yet
    for c in cases:
        (d / f"{c['archive_id']}.json").write_text(json.dumps(c))
    mes = {"1": {"mes": 4.0, "beta": 3.0}, "2": {"mes": 11.0, "beta": 1.1}}
    out = diagnose(tmp_path, mes)
    assert out["criterion2"]["recovered"] == 1 and out["criterion2"]["n"] == 3
    c = out["criterion2_mes"]
    assert (c["n"], c["recovered"], c["rows_without_mes"]) == (1, 1, 1)
    assert "criterion2_mes" not in diagnose(tmp_path)
