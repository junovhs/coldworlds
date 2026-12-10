import glob
import json
from pathlib import Path

from src.transit_consistency import passes

ROOT = Path(__file__).resolve().parents[1]


def peak(sde, snrs):
    return {"sde": sde, "vetting": {"snr_per_transit": snrs}}


def test_one_strong_event_plus_empty_windows_fails():
    # Typical flipped-noise peak: SDE 17, one big event, two windows carrying nothing.
    assert not passes(peak(17.3, [30.0, 0.4, 0.2]))


def test_even_transits_with_data_gaps_pass():
    # Zeros are windows without data and must not count against a real signal.
    assert passes(peak(40.0, [9.0, 0.0, 11.0, 10.0, 0.0]))


def test_two_transit_signals_are_left_to_the_two_dip_route():
    assert not passes(peak(35.0, [70.0, 72.0]))


def test_receipts_without_vetting_fields_are_refused():
    import pytest
    with pytest.raises(ValueError):
        passes({"sde": 50.0, "windows": []})


def test_recorded_flipped_noise_and_injections():
    """Regression on the receipts the rule was chosen from (consistency.md)."""
    rep = ROOT / "docs/reports/READY-01"
    noise = [json.loads(Path(f).read_text())["periodic"]["peaks"][0]
             for f in glob.glob(str(rep / "inverted-extension/*.json"))]
    noise += [t["periodic"]["peaks"][0] for t in
              json.loads((rep / "inverted-smoke-results.json").read_text())["trials"]]
    assert len(noise) == 66
    assert sum(passes(p) for p in noise) == 0
    inputs = json.loads((rep / "consistency-inputs.json").read_text())
    kept = sum(any(abs(p["period_days"] / e["injected"]["period_days"] - 1) < 0.01 and passes(p)
                   for p in e["peaks"]) for e in inputs["injections"])
    assert kept == 23


def test_one_strong_dip_among_many_noise_transits_fails():
    """DEC-15: the 75% good-fraction clause is what stops one strong event plus many noise transits."""
    import random
    from src.transit_consistency import passes
    rng = random.Random(7)
    for n in (48, 100):
        snrs = [25.0] + [rng.gauss(0, 1) or 1e-9 for _ in range(n - 1)]
        peak = {"sde": 20.0, "vetting": {"snr_per_transit": snrs}}
        assert not passes(peak)
        if n == 100:  # without the clause, the >=3-good count alone lets it through
            assert passes(peak, min_fraction=0.0)
