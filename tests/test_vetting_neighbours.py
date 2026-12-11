import numpy as np

import src.kepler_stream as ks
from src.vetting_neighbours import build_index, coincidence, window_z


class _Q:
    def __init__(self, v):
        self.value = v


class _LC:
    def __init__(self, t, f):
        self.time, self.flux = _Q(t), _Q(f)


def _quarter(dip_at=None, depth=0.0, seed=0):
    rng = np.random.default_rng(seed)
    t = np.arange(200.0, 290.0, 0.0204)
    f = 1 + rng.normal(0, 2e-4, t.size)
    if dip_at is not None:
        f[np.abs(t - dip_at) < 0.25] -= depth
    return t, f


def test_window_z_sees_a_dip_and_ignores_noise():
    t, f = _quarter(250.0, 2e-3)
    assert window_z(t, f, 250.0, 0.5) < -10
    t, f = _quarter()
    assert abs(window_z(t, f, 250.0, 0.5)) < 4


def test_coincidence_counts_neighbours_with_the_same_event(monkeypatch):
    ctx = [{"key": "k", "quarter": 3, "channel": 40, "t_start": 200.0, "t_end": 290.0, "gaps": []}]
    receipts = [{"archive_id": n, "segment_context": [dict(ctx[0], key=f"n{n}")]} for n in range(1, 6)]
    shared = {"n1", "n2", "n3"}                  # three neighbours dip at 250 (a systematic)
    monkeypatch.setattr(ks, "read_quarter",
                        lambda key: _LC(*_quarter(250.0 if key in shared else None, 2e-3, seed=hash(key) % 100)))
    idx = build_index(receipts)
    peak = {"iteration": 0, "duration_days": 0.5, "windows": [{"epoch": 250.0, "cadences": 20}]}
    r = coincidence(99, {"segment_context": ctx}, peak, idx)
    assert r["events_checked"] == 1 and r["events"][0]["checked"] == 5
    assert r["events"][0]["hits"] == 3 and abs(r["max_hit_fraction"] - 0.6) < 1e-9


def _red_quarter(seed, dip_at=None, depth=0.0):
    """Correlated noise with a ~0.5 d coherence: the white-noise z overstates every window."""
    rng = np.random.default_rng(seed)
    t = np.arange(200.0, 290.0, 0.0204)
    w = rng.normal(0, 1, t.size)
    k = np.ones(25) / 25
    f = 1 + 1e-3 * np.convolve(w, k, mode="same") * 5
    if dip_at is not None:
        f[np.abs(t - dip_at) < 0.25] -= depth
    return t, f


def test_window_p_is_calibrated_on_red_noise_where_window_z_is_not():
    from src.vetting_neighbours import window_p
    zs, ps = [], []
    for seed in range(20):
        t, f = _red_quarter(seed)
        zs.append(abs(window_z(t, f, 250.0, 0.5)))
        z, p, n = window_p(t, f, 250.0, 0.5)
        assert n >= 99
        ps.append(p)
    assert np.mean(np.asarray(zs) >= 3) > 0.2        # white-noise z cries wolf on red noise
    assert np.mean(np.asarray(ps) <= 0.01) <= 0.1      # the empirical p does not
    t, f = _red_quarter(1, 250.0, 5e-3)                # a real, strong coincident dip still ranks first
    assert window_p(t, f, 250.0, 0.5)[1] <= 0.01


def test_coincidence_with_p_cut_counts_only_real_coincidences(monkeypatch):
    ctx = [{"key": "k", "quarter": 3, "channel": 40, "t_start": 200.0, "t_end": 290.0, "gaps": []}]
    receipts = [{"archive_id": n, "segment_context": [dict(ctx[0], key=f"n{n}")]} for n in range(1, 7)]
    shared = {"n1", "n2"}
    monkeypatch.setattr(ks, "read_quarter",
                        lambda key: _LC(*_red_quarter(int(key[1:]), 250.0 if key in shared else None, 5e-3)))
    idx = build_index(receipts)
    peak = {"iteration": 0, "duration_days": 0.5, "windows": [{"epoch": 250.0, "cadences": 20}]}
    r = coincidence(99, {"segment_context": ctx}, peak, idx, p_cut=0.01)
    e = r["events"][0]
    assert e["checked"] == 6 and len(e["p"]) == 6 and e["hits"] == 2
