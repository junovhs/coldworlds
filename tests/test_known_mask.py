import json
from types import SimpleNamespace

import numpy as np
import pytest

from src.known_mask import Tally, keep_mask, load_entries

INNER = {"name": "K00001.01 (CONFIRMED)", "period": 4.76, "t0": 1.3, "duration_days": 0.12}


def _box(t, P, t0, d, dep):
    ph = (t - t0 + P / 2) % P - P / 2
    return np.where(np.abs(ph) < d / 2, dep, 0.0)


def _fake_lcs(kic):
    rng = np.random.default_rng(1)
    t = np.arange(0, 260, 0.0208333)
    f = 1 + rng.normal(0, 3e-4, t.size) - _box(t, 4.76, 1.3, 0.12, 3e-3) - _box(t, 41.8, 10.0, 0.3, 1.2e-3)
    out = []
    for i, (a, b) in enumerate([(0, 90), (90, 175), (175, 260)]):
        k = (t >= a) & (t < b)
        out.append((f"q{i}", SimpleNamespace(meta={"TARGETID": kic}, time=SimpleNamespace(value=t[k], format="bkjd"),
                                             flux=SimpleNamespace(value=f[k] * 1000.0))))
    return out


def test_keep_mask_drops_two_durations_around_each_transit():
    t = np.array([1.3, 1.3 + 0.11, 1.3 + 0.13, 1.3 + 4.76, 3.0])
    assert keep_mask(t, [INNER]).tolist() == [False, False, True, False, True]


def test_load_entries_masks_kois_only_and_supports_leave_one_out(tmp_path):
    rows = [{"kepid": 7, "source": "koi", "name": "K00001.01 (CONFIRMED)", "period": 4.76, "t0": 1.3, "duration_days": 0.12},
            {"kepid": 7, "source": "koi", "name": "K00001.02 (FALSE POSITIVE)", "period": 41.8, "t0": 10.0, "duration_days": 0.3},
            {"kepid": 7, "source": "tce", "name": "TCE 7-01", "period": 4.76, "t0": 1.3, "duration_days": 0.12},
            {"kepid": 8, "source": "koi", "name": "K00002.01 (CONFIRMED)", "period": 9.0, "t0": 1.0, "duration_days": 0.1}]
    p = tmp_path / "cat.json"
    p.write_text(json.dumps({"rows": rows, "rows_sha256": "abc"}))
    m = load_entries(p, 7)
    assert [e["name"] for e in m["entries"]] == ["K00001.01 (CONFIRMED)", "K00001.02 (FALSE POSITIVE)"]
    loo = load_entries(p, 7, keep_names=["K00001.02"])
    assert [e["name"] for e in loo["entries"]] == ["K00001.01 (CONFIRMED)"] and loo["kept_in_curve"] == ["K00001.02"]
    assert m["catalog_rows_sha256"] == "abc"


def test_tally_records_masked_fraction():
    tl = Tally({"entries": [INNER], "catalog_rows_sha256": "abc", "width_x_duration": 2.0})
    t = np.linspace(0, 4.76, 1000)
    tl.apply(t, np.ones_like(t))
    r = tl.receipt()
    assert r["masked"] == [INNER["name"]] and r["masked_fraction"] == pytest.approx(0.24 / 4.76, abs=0.01)
    assert Tally(None).receipt() is None


def test_inner_planet_harmonic_wins_without_mask_and_outer_planet_wins_with_it(monkeypatch):
    """PIPE-04 check: KOI-343-like host, 4.76 d inner planet and 41.8 d outer planet."""
    pytest.importorskip("jax")   # search_host imports src.isolated_dips (jax); CI has no jax
    import functools
    import src.blind_search as bs
    import src.control_bench as cb
    from src.control_bench import search_host
    monkeypatch.setattr(bs, "read_manifest_target", lambda m, a, k: iter(_fake_lcs(a)))
    monkeypatch.setattr(cb, "periodic_search", functools.partial(cb.periodic_search, max_passes=1))  # pass 1 is the check
    import src.isolated_dips as dips
    monkeypatch.setattr(dips, "find_dips", lambda t, f: {})                 # the single-dip route is not under test
    mask = {"entries": [INNER], "catalog_rows_sha256": "abc", "width_x_duration": 2.0}
    plain = search_host("Kepler", 7, {})["periodic"]["peaks"][0]["period_days"]
    r = search_host("Kepler", 7, {}, mask=mask)
    assert abs(plain / 41.8 - 1) > 0.01                    # unmasked: a harmonic of the inner planet wins
    assert abs(r["periodic"]["peaks"][0]["period_days"] / 41.8 - 1) <= 0.01
    assert r["known_mask"]["masked"] == [INNER["name"]] and 0.04 < r["known_mask"]["masked_fraction"] < 0.06


def test_bench_keep_map_keeps_each_control_and_refuses_an_unmatched_one(tmp_path):
    import json
    import pytest
    from src.known_mask import bench_keep_map, load_entries
    cat = {"rows_sha256": "x", "rows": [
        {"kepid": 1, "source": "koi", "name": "K00001.01 (CONFIRMED)", "period": 100.0, "t0": 1.0, "duration_days": 0.2},
        {"kepid": 1, "source": "koi", "name": "K00001.02 (CONFIRMED)", "period": 4.76, "t0": 1.0, "duration_days": 0.1},
        {"kepid": 1, "source": "tce", "name": "TCE", "period": 9.0, "t0": 1.0, "duration_days": 0.1}]}
    bench = {"controls": [{"pl_name": "X b", "pl_orbper_days": 100.4}, {"pl_name": "T b", "pl_orbper_days": 50.0}]}
    targets = {"targets": [{"mission": "Kepler", "archive_id": 1, "control_rows": [0]},
                           {"mission": "TESS", "archive_id": 9, "control_rows": [1]}]}
    for name, doc in (("c", cat), ("b", bench), ("t", targets)):
        (tmp_path / name).write_text(json.dumps(doc))
    keep = bench_keep_map(tmp_path / "b", tmp_path / "t", tmp_path / "c")
    assert keep == {"1": ["K00001.01 (CONFIRMED)"]}
    assert [e["name"] for e in load_entries(tmp_path / "c", 1, keep["1"])["entries"]] == ["K00001.02 (CONFIRMED)"]
    bench["controls"][0]["pl_orbper_days"] = 300.0
    (tmp_path / "b").write_text(json.dumps(bench))
    with pytest.raises(ValueError):
        bench_keep_map(tmp_path / "b", tmp_path / "t", tmp_path / "c")
