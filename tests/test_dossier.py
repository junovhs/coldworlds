from src.dossier import competing, disposition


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
