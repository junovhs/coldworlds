import json
from pathlib import Path

from src.vetting_evidence import attach, attach_fpp, audit


def test_provenance_requires_exact_parent_and_fold_and_never_calibrates_smoke():
    peaks = {(111, 2): {"period_days": 330., "epoch": 200., "input_sha256": "sealed"}}
    row = dict(kic=111, iteration=2, period_days=330., epoch_bkjd=200.,
               receipt_sha256="older")
    def fold(r):
        return attach(r, "foldhash", peaks, kind="fold", source="fold.json",
                      ephemeris_field="epoch_bkjd")
    assert fold(row)["state"] == "different_search_receipt"
    assert fold(row | {"receipt_sha256": "sealed", "epoch_bkjd": 201.})["state"] == "different_peak"
    bound = fold(row | {"receipt_sha256": "sealed"})
    assert bound["state"] == "sealed_diagnostic_only"
    smoke = dict(kic=111, fold_sha256="foldhash", status="known_control_integration_smoke_only",
                 fpp=0.0, nfpp=0.0)
    assert attach_fpp(smoke, "result", {"foldhash": bound}, source="smoke.json")[
        "calibrated_stage3_evidence"] is False
    assert attach_fpp(smoke | {"kic": 112}, "result", {"foldhash": bound}, source="smoke.json")[
        "state"] == "missing_or_mismatched_fold"


def test_replay_stage3_evidence_from_the_seal_keeps_controls_and_no_passes():
    root = Path(__file__).resolve().parents[1]
    expected = json.loads((root / "docs/reports/PIPE-02/evidence/audit.json").read_text())
    result = audit(root, expected["observed_at"])
    assert result == expected
    assert result["cards_checked"] == 32 and result["peaks_checked"] == 75
    assert result["calibrated_diagnostics"] == result["stage3_passes"] == 0
    assert any(x["kic"] == 4813563 and x["outcome"] == "known_control_pass" for x in result["peaks"])
    assert any(x["kic"] == 10274244 and x["outcome"] == "known_false_positive" for x in result["peaks"])
