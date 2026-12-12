"""R10: each grind stop rule S1-S7 stays quiet on a nominal chunk and fires on a chunk broken its way."""
import json

import pytest

from src.stop_rules import check, fingerprint

SETTINGS = {"iterations": 6, "stop_below_sde": 12.0, "wotan": {"method": "biweight", "window_length": 3.0}}
VERSIONS = {"wotan": "2.1.1", "transitleastsquares": "2.3.0"}


def peak(period, epoch, sde=20.0, n=4):
    return {"period_days": period, "epoch": epoch, "sde": sde, "vetting": {"snr_per_transit": [9.0] * n},
            "windows": [{"epoch": epoch + i * period, "cadences": 30} for i in range(n)]}


def receipt(kic, kind, peaks=(), channel=None, settings=SETTINGS, **extra):
    ch = channel if channel is not None else kic % 80 + 1
    return {"status": "ok", "kind": kind, "archive_id": kic, "periodic": {
        "settings": settings, "versions": VERSIONS, "peaks": list(peaks)},
        "segment_context": [{"channel": ch, "t_start": 130.0, "t_end": 1600.0}], **extra}


def injected(kic, hit):
    inj = {"period_days": 200.0, "epoch": 300.0, "target_snr": 12.0, "transits_with_data": 4}
    return receipt(kic, "inject", [peak(200.0, 300.0)] if hit else [peak(55.0, 140.0, sde=8.0)], injection=inj)


CONTROLS = {str(9000 + i): [{"period_days": 50.0 + i, "sde": 30.0}] for i in range(20)}
BASE = {"design_snr": 10.0, "completeness": 0.9, "null_survival_rate": 0.003,
        "forecast_per_star": {"real_new": 2e-4, "false_alarms": 1e-4},
        "fingerprint": fingerprint(receipt(1, "plain")), "controls": CONTROLS, "env": {"python": "3.12.3"}}


def chunk(tmp_path, inject_hits=40, null_pass=0, cands=(), control_sde=None, odd_settings=False, env=None):
    files = {}
    for i in range(40):
        files[f"inject/{100 + i}"] = injected(100 + i, i < inject_hits)
    for i in range(100):
        pk = [peak(410.0, 200.0 + i, n=3)] if i < null_pass else []
        files[f"reflect/{200 + i}"] = receipt(200 + i, "reflect", pk)
    for i in range(100):
        files[f"plain/{1000 + i}"] = receipt(1000 + i, "plain", [], channel=i % 20 + 1)
    for i, (period, epoch, ch) in enumerate(cands):
        files[f"plain/{1000 + i}"] = receipt(1000 + i, "plain", [peak(period, epoch, n=3)], channel=ch)
    for kic, ref in CONTROLS.items():
        sde = control_sde if control_sde is not None and kic == "9003" else ref[0]["sde"]
        files[f"control/{kic}"] = receipt(int(kic), "control", [peak(ref[0]["period_days"], 150.0, sde=sde)])
    if odd_settings:
        files["plain/1050"] = receipt(1050, "plain", settings={**SETTINGS, "wotan": {"method": "biweight",
                                                                                      "window_length": 1.0}})
    for name, r in files.items():
        p = tmp_path / f"{name}.json"
        p.parent.mkdir(exist_ok=True)
        p.write_text(json.dumps(r))
    (tmp_path / "env.json").write_text(json.dumps(env or BASE["env"]))
    return tmp_path


def fired(out):
    return {r["rule"] for r in out["rules"] if r["fired"]}


SPREAD = [(61.0, 150.0, 1), (97.0, 410.0, 5), (143.0, 620.0, 9), (233.0, 830.0, 13), (311.0, 170.0, 17)]


def test_nominal_chunk_fires_nothing(tmp_path):
    out = check(chunk(tmp_path), BASE)
    assert fired(out) == set() and not out["stop"]


@pytest.mark.parametrize("rule,broken,base,history", [
    ("S1", {"inject_hits": 25}, {}, []),
    ("S2", {"null_pass": 5}, {}, []),
    ("S3", {"cands": SPREAD}, {}, []),
    ("S4", {}, {}, [{"plain_n": 30000, "candidates": []}]),
    ("S5", {"cands": [(61.0 + 7 * i, 400.0, 1 + 4 * i) for i in range(5)]},
     {"forecast_per_star": {"real_new": 2e-4, "false_alarms": 0.05}}, []),
    ("S5", {"cands": [(372.0 + i, 150.0 + 40 * i, 1 + 4 * i) for i in range(4)]},
     {"forecast_per_star": {"real_new": 2e-4, "false_alarms": 0.05}}, []),
    ("S6", {"control_sde": 30.5}, {}, []),
    ("S7", {"odd_settings": True}, {}, []),
    ("S7", {"env": {"python": "3.13.0"}}, {}, []),
])
def test_each_rule_fires_alone_on_its_broken_chunk(tmp_path, rule, broken, base, history):
    out = check(chunk(tmp_path, **broken), {**BASE, **base}, history)
    assert fired(out) == {rule} and out["stop"], [r["why"] for r in out["rules"]]


def test_a_missing_or_failed_control_trips_determinism(tmp_path):
    d = chunk(tmp_path)
    (d / "control/9007.json").write_text(json.dumps({"status": "failed", "archive_id": 9007}))
    assert fired(check(d, BASE)) == {"S6"}


def test_baseline_counts_absorb_sampling_noise(tmp_path):
    """The R10 drill's clean chunk: 9 of 100 null curves pass against a baseline measured at 6/100 must not stop
    the grind once the baseline's own counts are known, but a large excess still does."""
    d = chunk(tmp_path, null_pass=9)
    assert "S2" in fired(check(d, BASE))                                       # rate treated as exact
    assert "S2" not in fired(check(d, {**BASE, "null_survival_rate": 0.06, "null_n": 100}))
    (tmp_path / "b").mkdir()
    d2 = chunk(tmp_path / "b", null_pass=30)
    assert "S2" in fired(check(d2, {**BASE, "null_survival_rate": 0.06, "null_n": 100}))


def test_channel_cluster_counts_stars_not_events(tmp_path):
    base = {**BASE, "forecast_per_star": {"real_new": 2e-4, "false_alarms": 0.05}}
    one_star = chunk(tmp_path, cands=[(61.0, 150.0, 4)])                       # 3 events, one star, channel 4
    assert "S5" not in fired(check(one_star, base))
    (tmp_path / "m").mkdir()
    many = chunk(tmp_path / "m", cands=[(61.0 + 13 * i, 150.0 + 17 * i, 4) for i in range(5)])
    assert "S5" in fired(check(many, base))
