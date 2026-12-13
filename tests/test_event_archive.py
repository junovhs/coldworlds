import json

import numpy as np

from src.event_archive import SCHEMA, build, dumps, measure_window, queue_of

DUR = 0.4


def _receipt(tmp_path, epochs, cadences, kind="plain", kic=1234, isolated_dips=None):
    pk = {"iteration": 0, "period_days": 400.0, "epoch": epochs[0], "duration_days": DUR, "depth": 0.999,
          "sde": 15.0, "windows": [{"epoch": e, "cadences": c} for e, c in zip(epochs, cadences)],
          "vetting": {"snr_per_transit": [5.0] * len(epochs), "snr": 9.0}}
    rec = {"status": "ok", "kind": kind, "archive_id": kic, "periodic": {"peaks": [pk]},
           "segment_context": [{"key": "k1", "quarter": 3, "season": 1, "channel": 5, "module": 2, "output": 1,
                                "t_start": 0.0, "t_end": 1500.0}]}
    if isolated_dips is not None:
        rec["isolated_dips"] = isolated_dips
    p = tmp_path / "r.json"
    p.write_text(json.dumps(rec))
    return p


def test_a_predicted_window_with_cadences_is_never_an_observed_transit(tmp_path):
    # CW-EO-001 §5.1: without a flux measurement every window stays "predicted window", whatever its cadences
    rec = build(_receipt(tmp_path, [100.0, 500.0, 900.0], [40, 40, 40]))
    states = {w["state"] for h in rec["hypotheses"] for w in h["windows"]}
    assert states == {"predicted window"} and rec["measured"] is False
    assert rec["schema"] == SCHEMA


def test_measured_weak_gap_and_brightening_are_kept_apart(tmp_path):
    rng = np.random.default_rng(3)
    t = np.arange(0.0, 1200.0, 0.0204)
    t = t[(t < 880) | (t > 920)]                              # a gap at the third window
    f = 1 + rng.normal(0, 1e-4, t.size)
    f[np.abs(t - 100.3) <= DUR / 2] -= 2e-3                  # a real dip, 0.3 d late
    f[np.abs(t - 1100.0) <= DUR / 2] += 2e-3                 # a brightening
    rec = build(_receipt(tmp_path, [100.0, 500.0, 900.0, 1100.0], [40, 40, 40, 40]), curve=(t, f))
    w = rec["hypotheses"][0]["windows"]
    assert w[0]["state"] == "measured event" and w[0]["sign"] == "dip"
    assert abs(w[0]["measured_mid"] - 100.3) < 0.05 and w[0]["measured_mid_err"] < 0.2
    assert not w[0]["within_timing_tolerance"] and not w[0]["fit_at_window_edge"]
    assert w[1]["state"] == "weak measurement" and "snr" in w[1]
    assert w[2]["state"] == "gap"
    assert w[3]["state"] == "measured event" and w[3]["sign"] == "brightening" and w[3]["snr"] < 0
    assert w[0]["detector"]["channel"] == 5


def test_v1_adds_catalogue_koi_hypotheses_product_hashes_and_isolated_pairs(tmp_path):
    p = _receipt(
        tmp_path, [100.0, 500.0, 900.0], [40, 40, 40], kic=7303287,
        isolated_dips=[{"epoch": 200.0, "duration_days": 0.4}, {"epoch": 650.0, "duration_days": 0.4}],
    )
    rec = build(p, koi_ephem_path="controls/ephemeris/koi-ephem.json",
                product_checksums={"k1": "a" * 64})
    assert rec["products"][0]["product_sha256"] == "a" * 64
    koi_hyps = [h for h in rec["hypotheses"] if h["source"] == "catalogue_koi"]
    assert any(h["koi_name"] == "K01353.03" and abs(h["period_days"] - 330.071558) < 1e-4 for h in koi_hyps)
    pair_hyps = [h for h in rec["hypotheses"] if h["source"] == "isolated_pair"]
    assert len(pair_hyps) == 1 and pair_hyps[0]["queue"] == "C" and pair_hyps[0]["period_days"] == 450.0


def test_rebuild_is_byte_identical(tmp_path):
    p = _receipt(tmp_path, [100.0, 500.0, 900.0], [40, 40, 0])
    assert dumps(build(p)) == dumps(build(p))


def test_queues():
    assert queue_of(True, 4, 4) == "A" and queue_of(True, 3, 3) == "B"
    assert queue_of(False, 1, 2) == "C" and queue_of(False, 2, 3) == "below rule"
