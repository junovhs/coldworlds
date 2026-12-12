import numpy as np

from src.vetting_dio import quarter_offset, transit_images
from src.vetting_pixel_null import decide, map_epochs, pick_peaks, verdict
from tests.test_vetting_dio import COL0, NX, NY, ROW0, _cube, gauss

REC = {"year_block_old_to_new": {"0": "1", "1": "0"}, "year_length_days": 100.0,
       "segment_context": [{"quarter": 1, "t_start": 0.0, "t_end": 90.0},
                           {"quarter": 5, "t_start": 100.0, "t_end": 190.0}]}


def test_scrambled_epochs_map_back_and_edge_events_are_left_out():
    # quarter 1 (block 0) now sits at 100-190, quarter 5 (block 1) at 0-90
    mapped, unmapped = map_epochs(REC, [150.0, 40.0, 100.2, 95.0], duration=0.5)
    assert mapped == [50.0, 140.0]
    assert unmapped == [100.2, 95.0]          # within one duration of an edge; in no segment


def test_unscrambled_epochs_are_unchanged():
    assert map_epochs({"segment_context": []}, [1.0, 2.0], 0.5) == ([1.0, 2.0], [])


def test_flipped_difference_image_finds_an_on_target_brightening():
    rng = np.random.default_rng(1)
    t, flux = _cube(rng, "target", depth=-0.01, neighbour=0.0)   # a 1% brightening on the target
    diff, oot, var = transit_images(t, flux, 0.0, 0.4)
    mask = np.ones((NY, NX), bool)
    start = (COL0 + 5.5, ROW0 + 5.5)
    # unflipped, the fit chases the noise into a spurious offset: reflected nulls must be measured flipped
    bad = quarter_offset(diff, oot, var, gauss, mask, start, rng, n_mc=5)
    assert bad is None or np.hypot(bad["dcol"], bad["drow"]) > 1.0
    q = quarter_offset(-diff, oot, var, gauss, mask, start, rng, n_mc=10)
    assert abs(q["dcol"]) < 4 * q["ecol"] and abs(q["drow"]) < 4 * q["erow"]


def test_one_peak_per_star_and_the_decision_rule():
    peaks = [{"kind": "reflect", "kic": 1, "pass_number": 1, "list": "main", "class": "mirrored"},
             {"kind": "reflect", "kic": 1, "pass_number": 3, "list": "low", "class": "noise"},
             {"kind": "reflect", "kic": 1, "pass_number": 2, "list": "main", "class": "noise"},
             {"kind": "scramble", "kic": 1, "pass_number": 1, "list": "low", "class": "noise"}]
    got = pick_peaks(peaks)
    assert [(p["kind"], p["pass_number"]) for p in got] == [("reflect", 2), ("scramble", 1)]
    rows = [{"class": "noise", "list": "main", "dio_sigma": s} for s in (5.0, 4.0, 3.5, 3.0, 1.0, 0.5, None, 2.0)]
    assert [verdict(r) for r in rows[:2]] == ["rejected", "rejected"] and verdict(rows[6]) == "unmeasurable"
    assert decide(rows, lambda r: True)["decision"] == "build pixel nulls"          # 4 of 8
    assert decide(rows[4:] + rows[:1], lambda r: True)["decision"] == "in between: report"   # 1 of 5
    assert decide(rows[4:], lambda r: True)["decision"] == "drop option (c)"          # 0 of 4


def test_errors_block_the_decision():
    assert decide([{"error": "x"}, {"dio_sigma": 1.0}], lambda r: True)["decision"] == "incomplete: errors"
