from src.gate_b1 import band_of, score_job

PLANET = {"period_days": 120.0, "epoch": 5.0, "rp_over_rs": 0.02, "a_over_rs": 100.0, "inc_deg": 89.9}


def _rec(periods, planet=PLANET, status="ok"):
    # one peak per period, each passing DEC-14 (SDE >= 12 and >= 3 transits carrying their share)
    peaks = [{"period_days": p, "sde": 20.0, "windows": [{"epoch": i, "cadences": 50, "snr": 5.0} for i in range(4)],
              "vetting": {"consistency": {"passes": True}}} for p in periods]
    return {"status": status, "injection": dict(planet), "periodic": {"peaks": peaks}}


def test_rt_uses_short_peaks_below_the_cut_and_long_above(monkeypatch):
    import src.gate_b1 as g
    monkeypatch.setattr(g, "passing_periods", lambda r: [pk["period_days"] for pk in r["periodic"]["peaks"]])
    per, res = score_job(_rec([]), _rec([120.5]))          # found only at 1.5 d, below 300 d
    assert per == 120.0 and res == {"v1": False, "W15": True, "RT": True}
    long_planet = dict(PLANET, period_days=400.0)
    per, res = score_job(_rec([400.0], long_planet), _rec([], long_planet))   # only at 3.0 d, above the cut
    assert res == {"v1": True, "W15": False, "RT": True}
    per, res = score_job(_rec([], long_planet), _rec([401.0], long_planet))   # 1.5 d above the cut is not used
    assert res == {"v1": False, "W15": True, "RT": False}


def test_mismatched_or_skipped_jobs_are_excluded():
    assert score_job(_rec([]), _rec([], dict(PLANET, epoch=6.0))) == (None, "different planet")
    assert score_job(_rec([], status="skipped"), _rec([])) == (None, "skipped one side")
    assert score_job(_rec([], status="skipped"), _rec([], status="skipped")) == (None, "skipped both")
    assert score_job(_rec([]), None) == (None, "missing")


def test_bands():
    assert [band_of(p) for p in (30, 99.9, 100, 299, 300, 729)] == ["30-100", "30-100", "100-300", "100-300",
                                                                    "300-730", "300-730"]


def test_accounting_makes_missing_or_mismatched_jobs_invalid(tmp_path, monkeypatch):
    import json
    import src.gate_b1 as g
    monkeypatch.setattr(g, "passing_periods", lambda r: [pk["period_days"] for pk in r["periodic"]["peaks"]])
    import src.vetting_tune as vt
    monkeypatch.setattr(vt, "side", lambda kic: "tune")
    calv, w15 = tmp_path / "calv", tmp_path / "w15"
    (calv / "inject").mkdir(parents=True)
    w15.mkdir()
    for kic in (1, 2, 3):
        (calv / "inject" / f"{kic}.json").write_text(json.dumps(dict(_rec([120.0]), kind="inject")))
    for kic in (1, 2):
        (w15 / f"{kic}.json").write_text(json.dumps(dict(_rec([120.0]), kind="inject")))
    jobs = tmp_path / "jobs.txt"
    jobs.write_text("inject 1\ninject 2\ninject 3\nreflect 9\n")
    s = g.score(str(calv), str(w15), jobs_file=str(jobs))
    assert s["verdict"] == "INVALID" and any("missing" in p for p in s["accounting_problems"])
    (w15 / "3.json").write_text(json.dumps(dict(_rec([120.0], dict(PLANET, epoch=9.0)), kind="inject")))
    assert g.score(str(calv), str(w15), jobs_file=str(jobs))["verdict"] == "INVALID"   # different planet
    (w15 / "3.json").write_text(json.dumps(dict(_rec([120.0]), kind="inject")))
    s = g.score(str(calv), str(w15), jobs_file=str(jobs))
    assert s["accounting_problems"] == [] and s["verdict"] == "FAIL"     # complete, but no gain over v1
