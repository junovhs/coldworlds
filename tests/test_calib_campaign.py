import numpy as np

from src.calib_campaign import INJECT_PERIOD_DAYS, plan_injection


def fake_star(seed=1, sigma=3e-4):
    rng = np.random.default_rng(seed)
    t = np.arange(131.5, 1591.0, 0.0208333)
    keep = (t % 93) > 2            # quarterly gaps
    t = t[keep]
    return t, 1 + rng.normal(0, sigma, t.size)


def test_depth_hits_target_snr_and_is_deterministic():
    t, f = fake_star()
    for kic in range(1000, 1040):
        a = plan_injection(kic, t, f)
        assert a == plan_injection(kic, t, f)
        assert INJECT_PERIOD_DAYS[0] <= a["period_days"] <= INJECT_PERIOD_DAYS[1]
        if a["capped"] or a["in_transit_bins"] == 0:
            continue
        snr = a["depth_approx"] / a["noise_per_bin"] * np.sqrt(a["in_transit_bins"])
        assert abs(snr / a["target_snr"] - 1) < 0.15, (kic, snr, a["target_snr"])


def test_targets_are_near_threshold():
    t, f = fake_star()
    snrs = [plan_injection(k, t, f)["target_snr"] for k in range(500)]
    assert 5 <= min(snrs) and max(snrs) <= 30 and np.median(snrs) < 15


class _Q:
    def __init__(self, v):
        self.value = v


class _LC:
    def __init__(self, t, quarter, channel):
        self.time = _Q(t)
        self.flux = _Q(np.ones_like(t))
        self.meta = {"QUARTER": quarter, "CHANNEL": channel, "MODULE": 7, "OUTPUT": 2, "SEASON": quarter % 4}


def test_segment_context_records_detector_and_gaps(monkeypatch):
    import src.blind_search as bs
    import src.calib_campaign as cc
    t1 = np.concatenate([np.arange(100, 110, 0.02), np.arange(111, 120, 0.02)])
    lcs = [("q1", _LC(t1, 1, 30)), ("q2", _LC(np.arange(130, 140, 0.02), 2, 44))]
    seen = {}
    monkeypatch.setattr(cc, "_cached_lcs", lambda kic: lcs)

    def fake_plain(kic, mask=None):
        seen["lcs"] = list(bs.read_manifest_target("Kepler", kic, {}))
        return {"periodic": {"peaks": [{}]}}
    monkeypatch.setattr(cc, "run_plain", fake_plain)
    original = bs.read_manifest_target
    r = cc.run_job("plain", 123)
    assert bs.read_manifest_target is original and seen["lcs"] == lcs
    ctx = r["segment_context"]
    assert [c["channel"] for c in ctx] == [30, 44]
    assert len(ctx[0]["gaps"]) == 1 and ctx[0]["gaps"][0][0] < 110 < 111 <= ctx[0]["gaps"][0][1] + 1e-9
    assert ctx[1]["gaps"] == [] and ctx[1]["t_start"] == 130


def test_frozen_injection_replants_the_recorded_planet(monkeypatch):
    import pytest
    import src.calib_campaign as cc
    import src.control_bench as cb
    truth = {"period_days": 323.99, "epoch": 410.55, "rp_over_rs": 0.0156, "a_over_rs": 198.5, "inc_deg": 89.93}
    frozen = cc.frozen_injection({"kind": "inject", "injection": truth})
    assert frozen == {**truth, "frozen_from_receipt": True}
    with pytest.raises(ValueError):
        cc.frozen_injection({"kind": "plain"})
    seen = {}
    monkeypatch.setattr(cb, "search_host", lambda *a, inject=None, mask=None: seen.setdefault("inject", inject) and {})
    out = cc.run_inject(1, [], truth=frozen)          # no products needed: nothing is re-planned
    assert out["injection"] is frozen and seen["inject"] is frozen
