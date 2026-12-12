from src.null_w1 import LOOSE_SEC, LOOSE_V, loose_flags


def test_loose_flags_use_the_loosest_grid_values_and_the_size_veto():
    assert loose_flags({"sec_snr": LOOSE_SEC, "dchi2_v": 0.0}, False) == ["sec"]
    assert loose_flags({"sec_snr": 2.0, "dchi2_v": -LOOSE_V - 0.1}, False) == ["vshape"]
    assert loose_flags({"sec_snr": None, "dchi2_v": None}, True) == ["size"]
    assert loose_flags({"sec_snr": 9.9, "dchi2_v": -24.9}, False) == []


def test_transformed_curve_captures_the_search_input(monkeypatch):
    import numpy as np
    import src.sde_calibration as sc
    import src.null_w1 as w1

    def fake_measure(kic, full, transform):
        import src.control_bench as cb
        cb.periodic_search(np.arange(3.0), np.ones(3), max_passes=6)
    monkeypatch.setattr(sc, "measure", fake_measure)
    t, f = w1.transformed_curve(1, "reflect")
    assert list(t) == [0.0, 1.0, 2.0] and list(f) == [1.0, 1.0, 1.0]
