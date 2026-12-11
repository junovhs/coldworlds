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
