import json

import pytest

from src.calv_pause import criterion1, criterion3


def rows(n_null, null_edge, n_inj, inj_edge):
    near, far = {"min_edge_days": 0.4}, {"min_edge_days": 20.0}
    return ([{"label": "null", **(near if i < null_edge else far)} for i in range(n_null)]
            + [{"label": "inj_recovered", **(near if i < inj_edge else far)} for i in range(n_inj)])


@pytest.mark.parametrize("args,branch", [
    ((20, 12, 30, 2), "PASS"),            # 60% of nulls, 7% of injections
    ((20, 4, 30, 1), "STOP-BAND-RULE"),   # 20% of nulls: edge proximity can't clean the band
    ((20, 12, 30, 9), "STOP-BAND-RULE"),  # 30% of injections flagged: too costly
    ((20, 8, 30, 2), "UNCLEAR"),          # 40% of nulls: neither pass nor clear failure
    ((10, 10, 30, 0), "EXTEND"),          # fewer than 15 null false alarms
])
def test_criterion3_branches(args, branch):
    assert criterion3(rows(*args))["branch"] == branch


def test_same_channel_check_can_carry_criterion3_when_edges_cannot():
    rs = rows(20, 2, 30, 0)
    flags = {id(r): (r["label"] == "null" and i < 15) for i, r in enumerate(rs)}
    assert criterion3(rs)["branch"] == "STOP-BAND-RULE"
    assert criterion3(rs, flags)["branch"] == "PASS"


def test_criterion1_counts_crashes_but_not_network_errors_or_in_flight_jobs(tmp_path):
    run = tmp_path / "run"
    (run / "plain").mkdir(parents=True)
    (run / "smoke-passed.txt").write_text("2026-12-11T05:34:00Z\n")
    (run / "PAUSED.json").write_text(json.dumps({"paused_at_utc": "2026-12-11T06:34:00Z"}))
    import os
    smoke = 1796967240.0                                     # 2026-12-11T05:34:00Z
    for i in range(98):
        (run / "plain" / f"{i}.json").write_text(json.dumps({"status": "ok"}))
        os.utime(run / "plain" / f"{i}.json", (smoke + 60, smoke + 60))
    for i in range(98, 120):                                  # written before a restart: not in the rate
        (run / "plain" / f"{i}.json").write_text(json.dumps({"status": "ok"}))
        os.utime(run / "plain" / f"{i}.json", (smoke - 600, smoke - 600))
    (run / "plain/500.log").write_text("Traceback ...\nrequests.exceptions.SSLError: EOF\n")
    (run / "plain/501.log").write_text("Traceback ...\nValueError: shapes do not match\n")
    for i in range(16):
        (run / "plain" / f"{600 + i}.log").write_text("running\n")
    q = tmp_path / "q"
    q.write_text("".join(f"plain {i}\n" for i in range(120 + 200)))
    c = criterion1(run, q)
    assert (c["failed"], c["network"], c["in_flight"]) == (1, 1, 16)
    assert abs(c["projected_hours"] - 200 / 98) < 1e-6 and c["pass"]
    (run / "plain/502.log").write_text("Traceback ...\nKeyError: 'flux'\n")
    (run / "plain/503.log").write_text("Traceback ...\nKeyError: 'flux'\n")
    assert not criterion1(run, q)["pass"]       # 3 crashes in 123 jobs > 2%


def test_criterion2_is_judged_on_mes_when_given_and_needs_every_mes(tmp_path):
    import json
    from src.calv_pause import criterion2
    d = tmp_path / "inject"
    d.mkdir()

    def inj(kic, target, period_found, snrs, sde):
        return {"status": "ok", "archive_id": kic,
                "periodic": {"peaks": [{"period_days": period_found, "epoch": 150.0, "sde": sde,
                                        "vetting": {"snr_per_transit": snrs}}]},
                "injection": {"period_days": 200.0, "target_snr": target, "transits_with_data": 4}}
    cases = [inj(1, 18.0, 55.0, [1.0] * 4, 9.0),       # lost on a red-noise star
             inj(2, 12.0, 200.0, [9.0] * 4, 30.0),     # recovered
             inj(3, 14.0, 55.0, [1.0] * 4, 8.0)]       # lost on a red-noise star
    for c in cases:
        (d / f"{c['archive_id']}.json").write_text(json.dumps(c))
    assert not criterion2(tmp_path)["pass"]                              # as written: 1/3
    mes = {"1": {"mes": 4.0, "beta": 3.0}, "2": {"mes": 11.0, "beta": 1.1}, "3": {"mes": 5.0, "beta": 2.5}}
    c = criterion2(tmp_path, mes)
    assert c["pass"] and c["n"] == 1 and not c["as_written"]["pass"]
    del mes["3"]
    assert not criterion2(tmp_path, mes)["pass"]                         # an unmeasured injection blocks it


def test_pooled_neighbour_check_matches_sequential(tmp_path, monkeypatch):
    import src.calv_pause as cp
    import src.vetting_neighbours as vn
    for kind, kic in (("reflect", 11), ("inject", 22), ("scramble", 33)):
        (tmp_path / kind).mkdir()
        (tmp_path / kind / f"{kic}.json").write_text(json.dumps({
            "status": "ok", "kind": kind, "archive_id": kic,
            "periodic": {"peaks": [{"iteration": 0, "period_days": 400.0 + kic}]}}))
    monkeypatch.setattr(vn, "build_index", lambda receipts: {})
    # deterministic stub: star 22 gets a two-neighbour hit, the others don't
    monkeypatch.setattr(vn, "coincidence", lambda kic, r, peak, index: {"events": [
        {"checked": 2, "hits": 2 if kic == 22 else 0}]})
    rows = [{"label": "null", "kind": k, "kic": c, "pass_number": 1, "period_days": 400.0 + c}
            for k, c in (("reflect", 11), ("inject", 22), ("scramble", 33))]
    seq_detail, pool_detail = [], []
    seq = cp.neighbour_flags(tmp_path, rows, workers=1, detail=seq_detail)
    pool = cp.neighbour_flags(tmp_path, rows, workers=2, detail=pool_detail)
    assert [seq[id(r)] for r in rows] == [pool[id(r)] for r in rows] == [False, True, False]
    assert seq_detail == pool_detail
