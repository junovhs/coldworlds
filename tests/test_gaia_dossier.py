import requests

import src.gaia_dr4 as gd
from src.dossier import BLIND_WITHHELD, blind_packet


def test_gaia_enrichment_records_release_provenance_neighbours_and_missing_nss(tmp_path, monkeypatch):
    def fake_adql(adql, timeout=30):
        if "gaia_source" in adql:
            return [
                {"source_id": "1001", "ra": "290.0", "dec": "44.0", "parallax": "3.2", "parallax_error": "0.02",
                 "pmra": "-2.1", "pmdec": "4.5", "phot_g_mean_mag": "12.5", "ruwe": "1.02",
                 "astrometric_excess_noise": "0.0", "astrometric_excess_noise_sig": "0.0", "sep_arcsec": "0.1"},
                {"source_id": "1002", "ra": "290.002", "dec": "44.001", "parallax": "1.1", "parallax_error": "0.05",
                 "pmra": "0.5", "pmdec": "-1.0", "phot_g_mean_mag": "16.0", "ruwe": "1.05",
                 "astrometric_excess_noise": "0.1", "astrometric_excess_noise_sig": "0.5", "sep_arcsec": "6.5"},
            ]
        return []  # missing NSS entries -> clean empty list, status ok

    monkeypatch.setattr(gd, "query_adql", fake_adql)
    res = gd.enrich_target(290.0, 44.0, kic=3645438, cache_dir=tmp_path)
    assert res["status"] == "ok"
    assert res["release"] == "gaiadr4" and res["fallback_used"] is False
    assert res["source_id"] == "1001" and res["queried_utc"].endswith("Z")
    assert res["n_neighbours_30arcsec"] == 1 and res["neighbours_30arcsec"][0]["delta_g"] == 3.5
    assert res["nss_hit"] is False
    assert all(v == "ok" for v in res["nss_table_status"].values())
    assert (tmp_path / "3645438.json").exists()

    # Objective Gaia measurements stay in blind_packet while withheld fields are stripped
    pkt = blind_packet({"kic": 3645438, "kind": "plain", "disposition": {"class": "investigated signal"},
                        "checks": {"gaia": res}})
    assert pkt["checks"]["gaia"]["release"] == "gaiadr4"
    for w in BLIND_WITHHELD:
        assert w not in pkt


def test_gaia_explicit_dr3_fallback_never_silent_and_handles_timeouts(monkeypatch):
    def dr4_down_dr3_ok(adql, timeout=30):
        if "gaiadr4." in adql:
            raise requests.exceptions.HTTPError("503 Service Unavailable")
        if "gaiadr3.gaia_source" in adql:
            return [{"source_id": "2002", "ra": "290.0", "dec": "44.0", "parallax": "2.0", "parallax_error": "0.03",
                     "pmra": "1.0", "pmdec": "1.0", "phot_g_mean_mag": "13.0", "ruwe": "1.1",
                     "astrometric_excess_noise": "0.0", "astrometric_excess_noise_sig": "0.0", "sep_arcsec": "0.2"}]
        raise requests.exceptions.Timeout("NSS timed out")

    monkeypatch.setattr(gd, "query_adql", dr4_down_dr3_ok)
    res = gd.enrich_target(290.0, 44.0)
    assert res["status"] == "ok"
    assert res["release"] == "gaiadr3" and res["fallback_used"] is True
    assert "gaiadr4 unavailable" in res["fallback_reason"]
    assert all(v == "timeout" for v in res["nss_table_status"].values())

    def always_timeout(adql, timeout=30):
        raise requests.exceptions.Timeout("TAP timeout")

    monkeypatch.setattr(gd, "query_adql", always_timeout)
    res_to = gd.enrich_target(290.0, 44.0)
    assert res_to["status"] == "timeout" and res_to["release"] == "gaiadr4"
