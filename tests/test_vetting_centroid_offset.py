import numpy as np

from src.vetting_centroid_offset import combine, event_shift, peak_epochs

DUR = 0.4


def _event(rng, epoch, shift_col=0.0, shift_row=0.0, noise=1e-3, slope=0.01):
    t = np.arange(epoch - 2.0, epoch + 2.0, 0.0204)        # Kepler long cadence
    col = 500.0 + slope * (t - epoch) + rng.normal(0, noise, t.size)
    row = 300.0 - slope * (t - epoch) + rng.normal(0, noise, t.size)
    inside = np.abs(t - epoch) < DUR / 2
    col[inside] += shift_col
    row[inside] += shift_row
    return t, col, row


def test_target_transit_gives_no_offset_and_background_binary_does():
    rng = np.random.default_rng(1)
    clean, blended = [], []
    for q, epoch in enumerate((100.0, 190.0, 280.0, 370.0, 460.0, 550.0)):
        clean.append({**event_shift(*_event(rng, epoch), epoch, DUR), "quarter": q + 1})
        blended.append({**event_shift(*_event(rng, epoch, shift_col=2e-3), epoch, DUR), "quarter": q + 1})
    on = combine(clean, depth_frac=0.002)
    off = combine(blended, depth_frac=0.002)
    assert on["centroid_seasons"] == 4
    assert on["centroid_sigma"] < 3
    assert off["centroid_sigma"] > 5
    # 2 mpix shift at 0.2% depth: about 1 pixel = 4" from the centroid
    assert 3 < off["source_offset_arcsec"] < 5


def test_linear_drift_is_removed_and_thin_coverage_is_skipped():
    rng = np.random.default_rng(2)
    t, col, row = _event(rng, 50.0, slope=0.5)                # steep pointing drift, no shift
    ev = event_shift(t, col, row, 50.0, DUR)
    assert abs(ev["dcol"]) < 4 * ev["ecol"]
    half = t < 50.0                                            # data only before the transit
    assert event_shift(t[half], col[half], row[half], 50.0, DUR) is None


def test_red_noise_between_transits_inflates_the_error():
    rng = np.random.default_rng(3)
    evs = []
    for i, s in enumerate((3e-3, -3e-3, 3e-3, -3e-3)):        # big shifts that cancel: not a fixed offset
        t, c, r = _event(rng, 100.0 + i, shift_col=s)
        evs.append({**event_shift(t, c, r, 100.0 + i, DUR), "quarter": 1})
    assert combine(evs)["centroid_sigma"] < 3


def test_no_events_is_not_a_veto_and_epochs_need_data():
    assert combine([])["centroid_sigma"] is None
    peak = {"windows": [{"epoch": 1.0, "cadences": 0}, {"epoch": 2.0, "cadences": 9}]}
    assert peak_epochs(peak) == [2.0]


def test_rule_engine_centroid_metric_is_switchable():
    from src.vetting_rule import METRICS, decide, default_grid
    off = {m: None for m in METRICS}
    row = {"period_days": 120.0, "pass_number": 1, "n_good": 8, "sde": 30.0, "n_events": 8, "year_phase_arc": 1.0,
           "centroid_sigma": 12.0}
    assert "cent" in METRICS
    assert decide(row, off) == "main"
    assert decide(row, {**off, "cent": 10.0}) == "veto"
    assert decide({**row, "centroid_sigma": None}, {**off, "cent": 3.0}) == "main"
    assert default_grid([row])["cent"][0] is None
    assert default_grid([{}])["cent"] == [None]
