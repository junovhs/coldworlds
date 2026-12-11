import json
from pathlib import Path

import pytest

from src.null_completion import finalize
from src.reflected_noise_score import SETTINGS, TRANSFORM, VERSIONS, preflight, score


def peak(it, period, sde, snrs):
    return dict(iteration=it, period_days=period, epoch=300., sde=sde,
                vetting={"snr_per_transit": snrs})


def cohort(root):
    f, r = root/"first", root/"full"
    f.mkdir()
    r.mkdir()
    a, b = root/"first-ids", root/"full-ids"
    a.write_text("1\n2\n3\n")
    b.write_text("1\n2\n")
    def write(folder, n, peaks, full=False):
        d = dict(archive_id=n, transform=TRANSFORM, segments=12, periodic={
            "settings": SETTINGS | {"iterations": 6 if full else 1},
            "versions": VERSIONS, "cadences": 50_000, "peaks": peaks})
        if full:
            d["search"] = "full"
        (folder / f"{n}.json").write_text(json.dumps(d))
    p = peak(0, 400., 18., [10, 11, 10])
    q = peak(0, 720., 17., [18, 1, 1])
    write(f, 1, [p])
    write(f, 2, [q])
    write(f, 3, [peak(0, 300., 9., [5, 6, 5])])
    write(r, 1, [p, peak(1, 715., 15., [10, 9, 0, 10]), peak(2, 90., 5., [1])], True)
    write(r, 2, [q, peak(1, 220., 11., [7, 5, 8])], True)
    return a, f, b, r


def test_count_stars_once_across_passes_and_keep_outside_band(tmp_path):
    args = cohort(tmp_path)
    assert finalize(args[3], args[2], 0)
    out = score(*args, sizes=(3, 2))
    assert out["all_stars"]["stars_with_a_pass"] == 1
    assert out["all_stars"]["stars_searched"] == 3
    assert out["all_stars"]["exact_95pct_interval"] == pytest.approx([0.00840376, .90570068])
    assert [p["pass_number"] for p in out["passing_peaks"]] == [1, 2]
    assert out["passing_peaks"][1]["transit_snrs"] == [10, 9, 0, 10]
    assert out["period_bands"]["outside 30–700"]["stars_with_a_pass"] == 1
    assert out["calibrated_gate"] is False


def test_missing_receipt_or_shifted_first_peak_never_gets_a_score(tmp_path):
    args = cohort(tmp_path)
    r = args[3] / "1.json"
    raw = r.read_bytes()
    r.unlink()
    (args[3] / "DONE").write_text("done")
    with pytest.raises(ValueError, match="not releasable"):
        score(*args, sizes=(3, 2))
    (args[3] / "DONE").unlink()
    obj = json.loads(raw)
    obj["periodic"]["peaks"][0]["period_days"] = 701
    r.write_text(json.dumps(obj))
    assert finalize(args[3], args[2], 0)
    result = preflight(*args, sizes=(3, 2))[0]
    assert result["first_peak_differences"][0]["kic"] == 1
    assert result["first_peak_differences"][0]["changes_routing"] is False
    out = score(*args, sizes=(3, 2))  # a period shift that keeps routing is reported, not blocking
    assert out["audit"]["first_peak_differences"][0]["kic"] == 1


def test_first_peak_difference_that_changes_routing_never_gets_a_score(tmp_path):
    args = cohort(tmp_path)
    r = args[3] / "1.json"
    obj = json.loads(r.read_bytes())
    obj["periodic"]["peaks"][0]["sde"] = 11.
    obj["periodic"]["peaks"] = obj["periodic"]["peaks"][:1]
    r.write_text(json.dumps(obj))
    assert finalize(args[3], args[2], 0)
    assert preflight(*args, sizes=(3, 2))[0]["first_peak_differences"][0]["changes_routing"] is True
    with pytest.raises(ValueError, match="not releasable"):
        score(*args, sizes=(3, 2))


def test_frozen_first_pass_routing_replays_without_full_run(tmp_path):
    base = Path(__file__).resolve().parents[1] / "docs/reports"
    first = base / "READY-01"
    full = base / "P1-CAL-NULL"
    d = preflight(first/"flipped-confirm-targets.txt", first/"flipped-confirm",
                  full/"full256-targets.txt", tmp_path)[0]
    assert (d["first_pass_count"], d["above_threshold"], d["stopped_after_one"]) == (320, 256, 64)
    assert d["full_receipts_available"] == 0
