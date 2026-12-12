import json

from src.calv_tiers import classify, score


def _rec(kic, period, snrs, found=True, with_data=None):
    peaks = [{"iteration": 0, "sde": 20.0, "period_days": period * (1.002 if found else 1.5),
              "vetting": {"snr_per_transit": snrs}}]
    return {"archive_id": kic, "status": "ok", "periodic": {"peaks": peaks},
            "injection": {"period_days": period, "transits_with_data": with_data or len(snrs)}}


def test_three_good_transits_land_low_and_four_land_main():
    assert classify(_rec(1, 520.0, [8.0, 8.0, 8.0]))[1:] == ("low", 3)
    assert classify(_rec(2, 350.0, [8.0, 8.0, 8.0, 8.0]))[1:] == ("main", 4)
    assert classify(_rec(3, 350.0, [8.0, 8.0, 8.0, 8.0], found=False))[1] == "missed"
    assert classify(_rec(4, 350.0, [8.0, 8.0], with_data=2)) is None   # < 3 transits: not counted


def test_score_tables_and_mes_subset(tmp_path):
    d = tmp_path / "inject"
    d.mkdir()
    for r in (_rec(1, 520.0, [8.0] * 3), _rec(2, 350.0, [8.0] * 4), _rec(3, 60.0, [8.0] * 9, found=False)):
        (d / f"{r['archive_id']}.json").write_text(json.dumps(r))
    s = score(tmp_path, mes={"1": {"mes": 12.0}, "2": {"mes": 8.0}, "3": {"mes": 15.0}})
    a = s["all"]
    assert (a["injections"], a["recovered"], a["low"]) == (3, 2, 1)
    assert a["low_share_300_730_counts"] == [1, 2]
    b = {r["period_bin"]: r for r in a["bins"]}
    assert b["490-730"]["main_low_completeness"] == 1.0 and b["490-730"]["main_completeness"] == 0.0
    assert s["mes_ge_10"]["injections"] == 2 and s["mes_ge_10"]["recovered"] == 1
