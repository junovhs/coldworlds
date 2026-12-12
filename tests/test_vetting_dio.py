import numpy as np
from astropy.wcs import WCS

from src.vetting_dio import combine_sky, quarter_offset, sky_offset, transit_images

NY, NX, COL0, ROW0 = 9, 9, 500, 300


def gauss(c, r, f, width=0.8):
    yy, xx = np.mgrid[0:NY, 0:NX]
    return f / (2 * np.pi * width ** 2) * np.exp(-((xx + COL0 + 0.5 - c) ** 2 + (yy + ROW0 + 0.5 - r) ** 2)
                                               / (2 * width ** 2))


def _cube(rng, dip_at, depth, n=400, dur=0.4, drift=0.0, neighbour=2e4):
    """Long-cadence pixel cube: a bright target at the stamp centre, a fainter neighbour 2 pixels away,
    and a dip on whichever star `dip_at` names."""
    t = np.arange(-2.0, 2.0, 0.0204)[:n]
    target, other = gauss(COL0 + 5.0, ROW0 + 5.0, 1e5), gauss(COL0 + 7.0, ROW0 + 5.0, neighbour)
    flux = np.empty((t.size, NY, NX))
    for i, ti in enumerate(t):
        scale = 1 - depth if abs(ti) < dur / 2 else 1.0
        tgt = target * (scale if dip_at == "target" else 1.0)
        oth = other * (scale if dip_at == "other" else 1.0)
        flux[i] = (tgt + oth) * (1 + drift * ti) + 10 + rng.normal(0, 3, (NY, NX))
    return t, flux


def _offset(dip_at, depth=0.01, seed=0, drift=0.0, neighbour=2e4):
    rng = np.random.default_rng(seed)
    t, flux = _cube(rng, dip_at, depth, drift=drift, neighbour=neighbour)
    diff, oot, var = transit_images(t, flux, 0.0, 0.4)
    mask = np.ones((NY, NX), bool)
    return quarter_offset(diff, oot, var, gauss, mask, (COL0 + 5.5, ROW0 + 5.5), rng, n_mc=10)


def test_dip_on_the_neighbour_moves_the_difference_image_and_on_target_does_not():
    on = _offset("target", neighbour=0.0)
    off = _offset("other", depth=0.05)
    assert abs(on["dcol"]) < 4 * on["ecol"] and abs(on["drow"]) < 4 * on["erow"]
    # disclosed limit: an unmodelled bright neighbour pulls the out-of-transit fit, a small fixed offset
    pulled = _offset("target")
    assert -0.3 < pulled["dcol"] < 0
    # the difference image sits on the neighbour, about 2 pixels east of the blended light centre's fit
    assert off["dcol"] > 1.0 and abs(off["dcol"]) > 10 * off["ecol"]


def test_linear_drift_cancels_and_thin_coverage_is_skipped():
    q = _offset("target", drift=0.02, neighbour=0.0)
    assert abs(q["dcol"]) < 4 * q["ecol"]
    t = np.arange(-2.0, 0.0, 0.0204)
    assert transit_images(t, np.ones((t.size, 3, 3)), 0.0, 0.4) is None


def _wcs(angle_deg):
    w = WCS(naxis=2)
    a = np.radians(angle_deg)
    s = 3.98 / 3600
    w.wcs.ctype = ["RA---TAN", "DEC--TAN"]
    w.wcs.crval = [290.0, 44.0]
    w.wcs.crpix = [5, 5]
    w.wcs.cd = [[-s * np.cos(a), s * np.sin(a)], [s * np.sin(a), s * np.cos(a)]]
    return w


def _quarter(wcs, sky_east, sky_north, q, err=0.02, pixel_shift=(0.0, 0.0)):
    """A quarter whose difference image sits at a given sky offset (arcsec) from the out-of-transit fit,
    plus an optional fixed pixel-frame systematic."""
    oc, orow = COL0 + 4.0, ROW0 + 4.0
    sc = wcs.pixel_to_world(oc - COL0, orow - ROW0)
    from astropy.coordinates import SkyCoord
    import astropy.units as u
    target = SkyCoord(sc.ra + sky_east / np.cos(np.radians(sc.dec.deg)) * u.arcsec, sc.dec + sky_north * u.arcsec)
    x, y = wcs.world_to_pixel(target)
    rec = {"oot_col": oc, "oot_row": orow, "diff_col": float(x) + COL0 + pixel_shift[0],
           "diff_row": float(y) + ROW0 + pixel_shift[1], "ecol": err, "erow": err}
    rec.update(sky_offset(wcs, rec, COL0, ROW0))
    rec["quarter"] = q
    return rec


def test_fixed_sky_offset_survives_the_roll_and_a_pixel_systematic_does_not():
    blend = [_quarter(_wcs(90 * (q % 4)), 2.5, 0.0, q) for q in range(2, 10)]
    c = combine_sky(blend)
    assert abs(c["dio_east_arcsec"] - 2.5) < 0.05 and abs(c["dio_north_arcsec"]) < 0.05
    assert c["dio_sigma"] > 10
    rng = np.random.default_rng(4)
    syst = [_quarter(_wcs(90 * (q % 4)), *rng.normal(0, 0.05, 2), q, pixel_shift=(0.6, 0.0)) for q in range(2, 10)]
    assert combine_sky(syst)["dio_sigma"] < 3


def test_one_tiny_error_outlier_quarter_cannot_carry_the_veto():
    w = _wcs(0)
    qs = [_quarter(w, 0.0, 0.0, q, err=0.2) for q in range(2, 9)]
    qs.append(_quarter(w, 0.0, -2.4, 9, err=0.005))      # one bad fit with a tiny formal error
    assert combine_sky(qs)["dio_sigma"] < 3


def test_fewer_than_three_quarters_reports_but_never_vetoes():
    w = _wcs(0)
    c = combine_sky([_quarter(w, 10.0, 0.0, 2), _quarter(w, 10.0, 0.0, 3)])
    assert c["dio_sigma"] is None and abs(c["dio_offset_arcsec"] - 10.0) < 0.1
    assert combine_sky([])["dio_sigma"] is None


def test_rule_engine_dio_metric_is_switchable():
    from src.vetting_rule import METRICS, decide, default_grid
    off = {m: None for m in METRICS}
    row = {"period_days": 120.0, "pass_number": 1, "n_good": 8, "sde": 30.0, "n_events": 8, "year_phase_arc": 1.0,
           "dio_sigma": 6.0}
    assert "dio" in METRICS
    assert decide(row, off) == "main"
    assert decide(row, {**off, "dio": 4.0}) == "veto"
    assert decide({**row, "dio_sigma": None}, {**off, "dio": 3.0}) == "main"
    assert default_grid([row])["dio"][0] is None
    assert default_grid([{}])["dio"] == [None]
