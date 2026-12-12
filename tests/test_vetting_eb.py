import numpy as np

from src.vetting_eb import _trapezoid, mask_prior, measure

PERIOD, EPOCH, DUR = 120.0, 200.0, 0.4


def _curve(seed, primary, g, sec_depth=0.0, sec_phase=0.5, noise=3e-4):
    rng = np.random.default_rng(seed)
    t = np.arange(130.0, 1590.0, 0.0208333)
    t = t[(t % 93) > 3]                      # quarter-like gaps
    dt = ((t - EPOCH + 0.5 * PERIOD) % PERIOD) - 0.5 * PERIOD
    f = 1 - primary * _trapezoid(dt, DUR, g)
    ds = ((t - EPOCH - sec_phase * PERIOD + 0.5 * PERIOD) % PERIOD) - 0.5 * PERIOD
    f -= sec_depth * _trapezoid(ds, DUR, g)
    return t, f + rng.normal(0, noise, t.size)


def test_eclipsing_binary_is_flagged_and_planet_is_not():
    eb = measure(*_curve(1, 0.02, 0.5, sec_depth=0.004), PERIOD, EPOCH, DUR)
    pl = measure(*_curve(2, 0.004, 0.1), PERIOD, EPOCH, DUR)
    assert abs(eb["sec_phase"] - 0.5) < 0.01
    assert eb["sec_snr"] > 10 and eb["sec_vs_bump"] > 2
    assert eb["g_best"] >= 0.4 and eb["dchi2_v"] < 0
    assert pl["sec_snr"] < 6 and pl["sec_vs_bump"] < 2
    assert pl["g_best"] <= 0.25 and pl["dchi2_v"] > 0


def test_eccentric_secondary_found_off_half_phase():
    eb = measure(*_curve(3, 0.01, 0.3, sec_depth=0.003, sec_phase=0.31), PERIOD, EPOCH, DUR)
    assert abs(eb["sec_phase"] - 0.31) < 0.01 and eb["sec_snr"] > 10


def test_prior_pass_transits_are_masked():
    t = np.linspace(0, 100, 1000)
    f = np.ones_like(t)
    rec = {"periodic": {"peaks": [{"iteration": 0, "period_days": 10.0, "epoch": 5.0, "duration_days": 0.5}]}}
    t2, _ = mask_prior(t, f, rec, 1)
    assert t2.size < t.size and not np.any(np.abs(((t2 - 5.0 + 5) % 10) - 5) <= 0.5)
    assert mask_prior(t, f, rec, 0)[0].size == t.size


def test_later_pass_masked_only_at_a_different_period():
    t = np.linspace(0, 400, 40000)
    f = np.ones_like(t)
    pk = lambda i, P, e: {"iteration": i, "period_days": P, "epoch": e, "duration_days": 0.5}
    sibling = {"periodic": {"peaks": [pk(0, 40.0, 5.0), pk(1, 20.0, 15.0)]}}
    own_secondary = {"periodic": {"peaks": [pk(0, 40.0, 5.0), pk(1, 40.0, 25.0)]}}
    assert mask_prior(t, f, sibling, 0)[0].size < t.size
    assert mask_prior(t, f, own_secondary, 0)[0].size == t.size


def test_rule_engine_vetoes_secondary_and_v_shape_only_when_switched_on():
    from src.vetting_rule import METRICS, decide
    off = {m: None for m in METRICS}
    base = {"label": "fp", "kind": "plain", "kic": 1, "side": "tune", "pass_number": 1, "n_good": 6, "period_days": 60.0,
            "sde": 30.0, "n_events": 20, "year_phase_arc": 0.9}
    eb = {**base, "sec_snr": 400.0, "dchi2_v": -5000.0}
    planet = {**base, "sec_snr": 3.0, "dchi2_v": 120.0}
    assert decide(eb, off) == "main"
    assert decide(eb, {**off, "sec": 50.0}) == "veto" and decide(eb, {**off, "vshape": 100.0}) == "veto"
    assert decide(planet, {**off, "sec": 50.0, "vshape": 100.0}) == "main"
    assert decide(base, {**off, "sec": 50.0, "vshape": 100.0}) == "main"   # unmeasured never vetoes
