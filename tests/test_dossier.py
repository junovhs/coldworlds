import numpy as np

from src.dossier import (
    BLIND_REVIEWER_FIELDS,
    BLIND_WITHHELD,
    alt_detrend_check,
    assess_dip_forensics,
    blind_packet,
    competing,
    disposition,
    joint_trapezoid_fit,
)


def _checks(**over):
    c = {"events": {"measured_dips": 3}, "consistency": {"single_share": 0.6, "drop_frac": 0.8},
         "binary": {"sec_over_primary": 0.3, "sec_snr": 3.5, "dchi2_v": 1.0, "odd_even_mismatch": 0.4},
         "size": {"rp_rjup_lo": 0.3, "size_veto": False},
         "pixels": {"status": "measured", "dio_sigma": 5.0, "dio_offset_arcsec": 1.5, "dio_quarters": 3},
         "novelty": {"status": "new", "entry": None}}
    c.update(over)
    return c


def test_uncalibrated_checks_flag_but_never_dismiss():
    # the rehearsal case: a confirmed planet with a noise-level "secondary" and an uncalibrated pixel offset
    d = disposition(_checks(), competing(_checks()))
    assert not d["verdict"].startswith("not a planet") and d["verdict"].startswith("unresolved; flagged")
    assert d["planet_candidate"] is False


def test_physical_size_bound_can_decide_and_known_objects_read_as_not_new():
    big = _checks(size={"rp_rjup_lo": 3.0, "size_veto": True})
    assert disposition(big, competing(big))["verdict"] == "not a planet: eclipsing binary on the target"
    known = _checks(novelty={"status": "known", "entry": {"source": "koi", "name": "K04385.02", "period": 386.37}})
    assert disposition(known, competing(known))["verdict"].startswith("already catalogued")


def test_too_few_measured_events_stay_a_search_signal():
    few = _checks(events={"measured_dips": 0})
    d = disposition(few, competing(few))
    assert d["class"] == "search signal" and "noise" in d["verdict"]


def test_alt_detrend_joint_fit_and_blind_packet_strip_withheld_fields():
    rng = np.random.default_rng(7)
    t = np.arange(0.0, 1200.0, 0.020434)
    f = 1.0 + rng.normal(0, 1e-4, t.size)
    epochs = [200.0, 600.0, 1000.0]
    for e in epochs:
        f[np.abs(t - e) <= 0.25] -= 1.5e-3
    alt = alt_detrend_check((t, f), epochs, 0.5)
    fit = joint_trapezoid_fit((t, f), epochs, 0.5)
    assert alt["status"] == "measured" and alt["alt_depth_ppm"] > 1200 and alt["alt_snr"] > 10
    assert fit["status"] == "fitted" and 1200 <= fit["depth_ppm"] <= 1800 and fit["chi2_red"] < 2.0

    fake_dossier = {
        "kic": 1234, "kind": "inject", "source_receipt": "x.json", "selection_arm": "ranked",
        "disposition": {"class": "investigated signal"}, "answer_key_development_only": {"kind": "inject"},
        "windows": [], "checks": {},
    }
    pkt = blind_packet(fake_dossier)
    for w in BLIND_WITHHELD:
        assert w not in pkt
    assert set(pkt["reviewer_form"].keys()) == set(BLIND_REVIEWER_FIELDS)


def test_dossier_v12_forensics_passes_clean_planet_and_kills_gap_sap_artifacts():
    rng = np.random.default_rng(11)
    t = np.arange(0.0, 1200.0, 0.020434)
    pdc = 1.0 + rng.normal(0, 1e-4, t.size)
    sap = 1.0 + rng.normal(0, 1.2e-4, t.size)
    qual = np.zeros(t.size, dtype=int)
    epochs = [200.0, 600.0, 1000.0]
    for e in epochs:
        m = np.abs(t - e) <= 0.25
        pdc[m] -= 1.0e-3
        sap[m] -= 1.05e-3

    # 1. Clean 3-dip planet passes all 3 forensic checks
    fr_ok = assess_dip_forensics(t, sap, pdc, qual, epochs, 0.5)
    assert fr_ok["status"] == "measured" and fr_ok["n_clean_dips"] == 3
    d_ok = disposition(_checks(forensics=fr_ok), competing(_checks(forensics=fr_ok)))
    assert not d_ok["verdict"].startswith("not a planet")

    # 2. Corrupt dip 0 with SAP_QUALITY!=0, dip 1 with a raw-SAP brightening, dip 2 with a 0.1 d data gap
    qual_bad = qual.copy()
    qual_bad[np.abs(t - 200.0) <= 0.3] = 16
    sap_bad = sap.copy()
    sap_bad[np.abs(t - 600.0) <= 0.25] += 3.0e-3  # raw SAP brightening
    keep = ~((t > 1000.1) & (t < 1002.0))         # gap 0.1 d from dip 2
    fr_bad = assess_dip_forensics(t[keep], sap_bad[keep], pdc[keep], qual_bad[keep], epochs, 0.5)
    assert fr_bad["n_clean_dips"] == 0
    d_bad = disposition(_checks(forensics=fr_bad), competing(_checks(forensics=fr_bad)))
    assert d_bad["verdict"] == "not a planet: gap-edge, quality-flag, or raw-sap thermal artifact"


def test_dossier_v121_forensics_reflect_sign_and_qflag_frac():
    rng = np.random.default_rng(19)
    t = np.arange(0.0, 1200.0, 0.020434)
    pdc = 1.0 + rng.normal(0, 1e-4, t.size)
    sap = 1.0 + rng.normal(0, 1.1e-4, t.size)
    qual = np.zeros(t.size, dtype=int)
    epochs = [200.0, 600.0, 1000.0]
    # Brightening events (which look like dips when reflected with sign=-1)
    for e in epochs:
        m = np.abs(t - e) <= 0.25
        pdc[m] += 1.0e-3
        sap[m] += 1.05e-3
    # Under sign=+1 they fail; under sign=-1 (reflect) all 3 pass!
    fr_plain = assess_dip_forensics(t, sap, pdc, qual, epochs, 0.5, sign=1)
    fr_refl = assess_dip_forensics(t, sap, pdc, qual, epochs, 0.5, sign=-1)
    assert fr_plain["n_clean_dips"] == 0 and fr_refl["n_clean_dips"] == 3

    # Partial quality-flagging (>35% flagged inside dip 0) fails even when >5 clean cadences remain
    qual_part = qual.copy()
    in0 = np.where(np.abs(t - 200.0) <= 0.25)[0]
    qual_part[in0[: int(0.45 * len(in0))]] = 16
    fr_q = assess_dip_forensics(t, sap, pdc, qual_part, epochs, 0.5, sign=-1)
    assert fr_q["n_clean_dips"] == 2 and any("qflag_frac" in r for r in fr_q["dips"][0]["fail_reasons"])
