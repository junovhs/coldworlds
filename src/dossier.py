"""HOSTS-03 (CW-EO-001 §7.1-7.3, §3.3): a reproducible dossier for one signal, from photometry to disposition.

v0 chains the existing, tested tools on one search hypothesis:
  events      src.event_archive (each predicted window measured in the flux: measured / weak / gap, signed)
  consistency src.vetting_noise (per-event depth chi2, single-event share, SNR left after dropping the best event)
  binary      src.vetting_eb (secondary eclipse over phase 0.2-0.8, V-shape), TLS odd/even mismatch from the receipt
  size        src.vetting_size (implied companion radius from the DR25 stellar radius)
  pixels      src.vetting_dio / src.vetting_pixel_null (difference-image offset; nulls at their real cadences)
  novelty     src.novelty (frozen KOI, DR25 TCE and Kepler EB catalogue)
  orbits      src.alias_engine (DIAGNOSTIC ONLY until HOSTS-05's gate: never removes a period here)
  prediction  next transit windows for every surviving period (BKJD)

Disposition follows CW-EO-001 §7.1: the automatic class is at most "investigated signal". "Planet candidate"
needs a blind second review, a checkable prediction and the owner's approval (§7.1, CW-CR-001 Q5), so the
dossier lists those as missing rather than granting them. It names the strongest surviving alternative and the
observation that would separate it (§7.3), and lists every missing item instead of treating it as passed. For
development cases the answer key (planted planet, null transform, catalogue identity) is printed AFTER the
disposition and never feeds it.

  python -m src.dossier KIND KIC [--pass N] [--run docs/reports/CAL-V/run] [--pixels] [--out docs/reports/HOSTS-03]
"""
import json
import math
from pathlib import Path

import numpy as np

DOSSIER_VERSION = "dossier v1.2.1 (HOSTS-03 + CW-EO-002 Gaia + CW-CR-012 forensics, 2026-12-14)"
FORENSIC_GAP_MIN_D = 0.5                   # CW-CR-011: minimum distance (d) from nearest data gap (>0.5 d)
FORENSIC_SAP_RATIO_MIN = 0.25              # CW-CR-012: minimum |SAP_depth / PDCSAP_depth|
FORENSIC_SAP_RATIO_MAX = 3.0               # CW-CR-012: maximum |SAP_depth / PDCSAP_depth| before thermal-ramp kill
FORENSIC_QFLAG_FRAC_MAX = 0.35             # CW-CR-012: maximum in-transit SAP_QUALITY!=0 cadence fraction
CLASSES = ("search signal", "investigated signal", "planet candidate",
           "independently substantiated", "validated/confirmed")
KEPLER_CADENCE_D = 0.020434
BKJD_2027 = 2461406.5 - 2454833.0          # 2027-01-01 00:00 TDB in BKJD
PIXEL_SIGMA = 3.0                          # VET-18's provisional cut
SINGLE_SHARE_HIGH = 0.75                   # VET-19's single-event share at 1% planted loss (diagnostic here)
CHI2R_HIGH = 7.0                           # VET-19's depth chi2_red at 1% planted loss (diagnostic here)
BLIND_WITHHELD = ("answer_key_development_only", "disposition", "kind", "source_receipt", "selection_arm")
BLIND_REVIEWER_FIELDS = (
    "reviewer_class",
    "strongest_alternative",
    "decisive_next_test",
    "confidence",
    "blocking_objections",
)


def _trapezoid_flux(dt, depth, dur, ing_frac):
    """Symmetric trapezoid transit depth profile, integrated over 5-point Kepler long cadence."""
    half = max(dur / 2.0, 1e-4)
    tau = max(min(ing_frac, 0.49), 0.01) * dur
    flat = max(half - tau, 0.0)
    offsets = np.linspace(-0.5, 0.5, 5) * KEPLER_CADENCE_D
    ad = np.abs(dt[:, None] + offsets[None, :])
    frac = np.where(ad <= flat, 1.0, np.where(ad >= half, 0.0, (half - ad) / max(half - flat, 1e-6)))
    return 1.0 - depth * frac.mean(axis=1)


def alt_detrend_check(curve, dip_epochs, duration):
    """Independent local linear detrending around each measured dip window (outside wotan 3.0 d)."""
    if not dip_epochs:
        return {"status": "not applicable", "n_windows": 0}
    t, f = (np.asarray(x, float) for x in curve)
    depths, errs = [], []
    for e in dip_epochs:
        oot = (np.abs(t - e) >= 0.75 * duration) & (np.abs(t - e) <= 3.0 * duration)
        inn = np.abs(t - e) <= 0.5 * duration
        if oot.sum() < 6 or inn.sum() < 3:
            continue
        coef = np.polyfit(t[oot] - e, f[oot], 1)
        base = np.polyval(coef, t[inn] - e)
        resid_oot = f[oot] - np.polyval(coef, t[oot] - e)
        sig = float(1.4826 * np.median(np.abs(resid_oot - np.median(resid_oot))))
        if sig <= 0:
            continue
        depths.append(float(np.mean(base - f[inn])))
        errs.append(sig / math.sqrt(int(inn.sum())))
    if not depths:
        return {"status": "insufficient_oot", "n_windows": 0}
    w = np.array([1.0 / (s * s) for s in errs])
    d_mean = float(np.sum(w * np.array(depths)) / np.sum(w))
    snr = float(d_mean * math.sqrt(float(np.sum(w))))
    return {"status": "measured", "n_windows": len(depths),
            "alt_depth_ppm": round(d_mean * 1e6, 1), "alt_snr": round(snr, 2)}


def joint_trapezoid_fit(curve, dip_epochs, duration):
    """Joint phase-folded trapezoid fit with 5-point Kepler long-cadence integration."""
    from scipy.optimize import minimize
    if not dip_epochs:
        return {"status": "not applicable"}
    t, f = (np.asarray(x, float) for x in curve)
    dts, fs = [], []
    win = max(2.0 * duration, 0.5)
    for e in dip_epochs:
        sel = np.abs(t - e) <= win
        if sel.sum() >= 5:
            dts.append(t[sel] - e)
            fs.append(f[sel])
    if not dts:
        return {"status": "insufficient_data"}
    dt = np.concatenate(dts)
    fl = np.concatenate(fs)
    oot = np.abs(dt) >= 0.75 * duration
    sig = float(1.4826 * np.median(np.abs(fl[oot] - np.median(fl[oot])))) if oot.sum() >= 5 else float(np.std(fl))
    if not (sig > 0 and math.isfinite(sig)):
        return {"status": "unmeasurable"}
    d0 = max(float(1.0 - np.median(fl[np.abs(dt) <= 0.4 * duration])), 1e-5)

    def obj(p):
        depth, dur, ing, dt0 = p
        if not (1e-6 <= depth <= 0.5 and 0.05 <= dur <= 3.0 * duration and 0.02 <= ing <= 0.48 and abs(dt0) <= 0.5 * duration):
            return 1e12
        mod = _trapezoid_flux(dt - dt0, depth, dur, ing)
        return float(np.sum(((fl - mod) / sig) ** 2))

    res = minimize(obj, [d0, duration, 0.15, 0.0], method="Nelder-Mead", options={"maxiter": 600})
    depth, dur, ing, dt0 = [float(x) for x in res.x]
    dof = max(len(fl) - 4, 1)
    return {"status": "fitted", "n_points": int(len(fl)), "depth_ppm": round(depth * 1e6, 1),
            "duration_h": round(dur * 24.0, 2), "ingress_frac": round(ing, 3),
            "t0_offset_d": round(dt0, 4), "chi2_red": round(float(res.fun) / dof, 3)}


def blind_packet(dossier):
    """Strip withheld items (CW-CR-001 Q5 / L13) to produce a blind second-reviewer packet."""
    pkt = {k: v for k, v in dossier.items() if k not in BLIND_WITHHELD}
    pkt["packet_type"] = "blind_second_review_v1"
    pkt["withheld_fields"] = list(BLIND_WITHHELD)
    pkt["allowed_classes"] = list(CLASSES)
    pkt["reviewer_form"] = {f: None for f in BLIND_REVIEWER_FIELDS}
    return pkt


def pick_hypothesis(archive, search_pass=None):
    hs = archive["hypotheses"]
    if search_pass is not None:
        return next(h for h in hs if h["search_pass"] == search_pass)
    ranked = sorted(hs, key=lambda h: ({"A": 0, "B": 1, "C": 2}.get(h["queue"], 3), -h["sde"]))
    return ranked[0]


def competing(c):
    """Competing explanations with the evidence for and against each, from the measured checks (dict c)."""
    out = []
    n_meas = c["events"]["measured_dips"]
    out.append({"explanation": "Noise or a single excursion, not a repeating signal",
                "status": "favoured" if n_meas < 3 else ("open" if (c["consistency"].get("single_share") or 0) >= SINGLE_SHARE_HIGH else "disfavoured"),
                "evidence": f"{n_meas} windows hold an individually measured dip; single-event share "
                            f"{_r(c['consistency'].get('single_share'))}, SNR left after dropping the strongest event "
                            f"{_r(c['consistency'].get('drop_frac'))} of the total"})
    b = c["binary"]
    sec, ssnr, vs, oe = b.get("sec_over_primary"), b.get("sec_snr"), b.get("dchi2_v"), b.get("odd_even_mismatch")
    sz = c["size"].get("rp_rjup_lo") if c["size"] else None
    # Only the physical size bound is calibrated (VET-15); secondary and odd/even thresholds aren't frozen yet
    # (VET-06), so on their own they can only flag, never decide (CW-EO-001 §3.3).
    flag = (sec is not None and sec > 0.1 and (ssnr or 0) >= 3) or (oe is not None and oe > 3)
    out.append({"explanation": "Eclipsing binary on the target",
                "status": "favoured" if c["size"].get("size_veto") else "flagged (uncalibrated check)" if flag else "disfavoured" if sec is not None else "unresolved",
                "evidence": f"secondary/primary depth {_r(sec)} (secondary SNR {_r(ssnr)}), V-vs-flat shape preference {_r(vs)}, "
                            f"odd/even mismatch {_r(oe)} sigma, implied companion radius lower bound {_r(sz)} R_J"})
    px = c["pixels"]
    if px.get("status") == "measured":
        # VET-18's cut costs 4.3% of bright confirmed planets and is unmeasured on weak ones (VET-26): a flag only
        st = "flagged (uncalibrated check)" if px["dio_sigma"] >= PIXEL_SIGMA else "disfavoured"
        ev = f"difference-image offset {_r(px['dio_offset_arcsec'])} arcsec at {_r(px['dio_sigma'])} sigma over {px.get('dio_quarters')} quarters"
    else:
        st, ev = "unresolved", px.get("reason", "not measured")
    out.append({"explanation": "Light from another star (background or neighbour blend)", "status": st, "evidence": ev})
    out.append({"explanation": "Instrumental systematic shared across the detector (e.g. rolling band, Kepler-year)",
                "status": "unresolved", "evidence": "detector-coincidence test (VET-27) not yet built; detector and season per event are recorded"})
    foren = c.get("forensics") or {}
    if foren.get("status") == "measured":
        n_clean = int(foren.get("n_clean_dips", 0))
        n_tot = int(foren.get("n_checked_dips", 0))
        req = 3 if n_tot >= 3 else 2
        f_status = "favoured" if n_clean < req else "disfavoured"
        reasons = "; ".join(f"{w['epoch']:.2f}:{','.join(w['fail_reasons'])}" for w in foren.get("dips", []) if not w.get("clean"))
        f_ev = f"{n_clean}/{n_tot} dips pass strict SAP_QUALITY==0, SAP/PDCSAP consistency, and gap > {FORENSIC_GAP_MIN_D} d"
        if reasons:
            f_ev += f" (failed: {reasons})"
        out.append({"explanation": "Gap-edge, quality-flag, or raw-SAP thermal artifact",
                    "status": f_status, "evidence": f_ev})
    nov = c["novelty"]
    out.append({"explanation": "Already-known object (KOI, TCE or eclipsing binary)",
                "status": "favoured" if nov["status"] == "known" else "open" if nov["status"] == "partial" else "disfavoured",
                "evidence": f"catalogue match: {nov['status']}" + (f" ({nov['entry']['source']} {nov['entry']['name']}, P {nov['entry']['period']})" if nov.get("entry") else "")})
    return out


def disposition(c, comp):
    """CW-EO-001 §7.1 class (capped at investigated signal), strongest alternative, missing evidence, next test."""
    if c["events"]["measured_dips"] < 2:
        cls = "search signal"
    else:
        cls = "investigated signal"
    known = next((x for x in comp if x["explanation"].startswith("Already-known") and x["status"] == "favoured"), None)
    favoured = [x for x in comp if x["status"] == "favoured" and x is not known]
    flagged = [x for x in comp if x["status"].startswith("flagged")]
    open_ = [x for x in comp if x["status"] in ("open", "unresolved")]
    strongest = (favoured or flagged or open_ or [None])[0]
    missing = ["blind second review (owner-designated reviewer, CW-CR-001 Q5)",
               "checkable timestamped prediction approved for release",
               "TESS coverage of each surviving period (HOSTS-05)"]
    if c.get("alt_detrend", {}).get("status") != "measured" or c.get("joint_fit", {}).get("status") != "fitted":
        missing.insert(1, "alternative extraction (local detrending) and joint long-cadence trapezoid transit fit")
    if c["pixels"].get("status") != "measured":
        missing.insert(0, "pixel localization (unmeasurable or not run): source attribution unresolved")
    nxt = {
        "Noise or a single excursion, not a repeating signal": "measure the predicted windows at the surviving periods in an independent extraction; a real signal repeats there",
        "Eclipsing binary on the target": "look for the secondary eclipse and odd/even depth difference at higher precision, or radial velocities",
        "Light from another star (background or neighbour blend)": "difference images per quarter with the neighbour catalogue, or high-resolution imaging",
        "Instrumental systematic shared across the detector (e.g. rolling band, Kepler-year)": "check other stars on the same output at the same cadences (VET-27)",
        "Gap-edge, quality-flag, or raw-SAP thermal artifact": "reject signal; fewer than 3 dips survive strict SAP_QUALITY==0, raw-SAP agreement, and gap-edge checks",
        "Already-known object (KOI, TCE or eclipsing binary)": "read the catalogue entry and its disposition; reclassify novelty",
    }
    if known:
        verdict = "already catalogued, so not new: " + known["evidence"].replace("catalogue match: known ", "").strip("()")
    elif favoured:
        verdict = "not a planet: " + favoured[0]["explanation"].lower()
    elif flagged:
        verdict = "unresolved; flagged by uncalibrated checks: " + "; ".join(x["explanation"].lower() for x in flagged)
    else:
        verdict = "unresolved" if cls == "investigated signal" else "too little evidence"
    return {"class": cls, "verdict": verdict, "planet_candidate": False,
            "why_not_candidate": "a planet candidate needs a blind second review, a checkable prediction and the owner's approval (CW-EO-001 §7.1)",
            "strongest_alternative": strongest["explanation"] if strongest else None,
            "decisive_next_test": nxt.get(strongest["explanation"]) if strongest else None,
            "missing_evidence": missing}


def _r(x, nd=2):
    if x is None or (isinstance(x, float) and not math.isfinite(x)):
        return "n/a"
    return f"{x:.{nd}f}" if isinstance(x, float) else str(x)


def _kic_coords(kic, tic_path="docs/reports/HOSTS-META/tic-match.json"):
    """Return (ra, dec, gaia_id) from local tic-match.json, or query MAST TIC for non-host calibration stars."""
    p = Path(tic_path)
    if p.exists():
        entry = json.loads(p.read_text()).get("hosts", {}).get(str(int(kic)))
        if entry and entry.get("ra") is not None and entry.get("dec") is not None:
            return float(entry["ra"]), float(entry["dec"]), entry.get("gaia")
    from astroquery.mast import Catalogs
    tab = Catalogs.query_criteria(catalog="Tic", KIC=int(kic))
    if len(tab) == 0:
        return None, None, None
    r = tab[0]
    gaia = str(r["GAIA"]) if r["GAIA"] not in (None, "", "--") and not np.ma.is_masked(r["GAIA"]) else None
    return float(r["ra"]), float(r["dec"]), gaia


def gaia_check(kic, tic_path="docs/reports/HOSTS-META/tic-match.json", cache_dir="docs/reports/CW-EO-002/cache"):
    """Query and cache live ESA Gaia DR4 (or explicit DR3 fallback) astrometry, 30\" neighbours, and NSS."""
    from src.gaia_dr4 import enrich_target
    try:
        ra, dec, gaia_id = _kic_coords(kic, tic_path=tic_path)
    except Exception as e:
        return {"status": "coord_error", "error": f"{type(e).__name__}: {e}"}
    if ra is None or dec is None:
        return {"status": "no_coordinates", "error": f"KIC {kic} coordinates not found"}
    return enrich_target(ra, dec, kic=kic, expected_source_id=gaia_id, cache_dir=cache_dir)


def assess_dip_forensics(t, sap, pdc, qual, dip_epochs, dur_d,
                         gap_min_d=FORENSIC_GAP_MIN_D, sap_ratio_min=FORENSIC_SAP_RATIO_MIN,
                         sap_ratio_max=FORENSIC_SAP_RATIO_MAX, qflag_frac_max=FORENSIC_QFLAG_FRAC_MAX,
                         sign=1, min_pdc_snr=None, min_sap_snr=None, pad_d=3.5):
    """CW-CR-011/012 automated forensic checks on raw SAP_FLUX, PDCSAP_FLUX, strict SAP_QUALITY==0, and gap distance.

    sign=+1 measures dips (plain/scramble); sign=-1 measures inverted flux (reflect nulls).
    """
    t = np.asarray(t, float)
    sap = np.asarray(sap, float)
    pdc = np.asarray(pdc, float)
    qual = np.asarray(qual, int)
    good_pdc = np.isfinite(t) & np.isfinite(pdc) & (qual == 0)
    tg = np.sort(t[good_pdc])
    if tg.size < 20:
        return {"status": "unmeasurable", "reason": "too few clean SAP_QUALITY==0 cadences"}
    dt = np.diff(tg)
    gaps = np.where(dt > 0.5)[0]
    gap_edges = [float(tg[0]), float(tg[-1])]
    for g in gaps:
        gap_edges.append(float(tg[g]))
        gap_edges.append(float(tg[g + 1]))
    gap_edges = np.asarray(gap_edges, float)
    min_clean_req = max(5, int(0.5 * dur_d / KEPLER_CADENCE_D))

    def _measure(flux, tmid):
        good = np.isfinite(t) & np.isfinite(flux) & (qual == 0)
        m = good & (np.abs(t - tmid) <= pad_d)
        if m.sum() < 15:
            return {"n_clean_in": 0, "depth_ppm": None, "snr": None, "mad_ppm": None}
        tw, fw = t[m], flux[m]
        in_tr = np.abs(tw - tmid) <= 0.5 * dur_d
        out_tr = np.abs(tw - tmid) >= 0.75 * dur_d
        if in_tr.sum() < 2 or out_tr.sum() < 10:
            return {"n_clean_in": int(in_tr.sum()), "depth_ppm": None, "snr": None, "mad_ppm": None}
        c = np.polyfit(tw[out_tr] - tmid, fw[out_tr], 1)
        rel = fw / np.polyval(c, tw - tmid) - 1.0
        mad = float(1.4826 * np.median(np.abs(rel[out_tr] - np.median(rel[out_tr]))))
        d_mean = -float(sign) * float(np.mean(rel[in_tr]))
        snr = d_mean / (mad / math.sqrt(in_tr.sum())) if mad > 0 else 0.0
        return {"n_clean_in": int(in_tr.sum()), "depth_ppm": round(d_mean * 1e6, 1),
                "snr": round(snr, 2), "mad_ppm": round(mad * 1e6, 1)}

    rows = []
    n_clean = 0
    for ep in dip_epochs:
        ep = float(ep)
        mp = _measure(pdc, ep)
        ms = _measure(sap, ep)
        in_any = np.isfinite(t) & (np.abs(t - ep) <= 0.5 * dur_d)
        n_qflag = int(np.sum(qual[in_any] != 0))
        tot_in = int(np.sum(in_any))
        qflag_frac = (n_qflag / tot_in) if tot_in > 0 else 1.0
        gap_d = round(float(np.min(np.abs(gap_edges - ep))), 2)
        fails = []
        if mp["n_clean_in"] < min_clean_req or mp["depth_ppm"] is None:
            fails.append(f"low_clean_cadences({mp['n_clean_in']}<{min_clean_req})")
        if qflag_frac > qflag_frac_max:
            fails.append(f"qflag_frac({qflag_frac:.2f})")
        if gap_d <= gap_min_d:
            fails.append(f"gap_edge({gap_d}d)")
        if mp["depth_ppm"] is not None and ms["depth_ppm"] is not None:
            if mp["depth_ppm"] <= 0 or ms["depth_ppm"] <= 0:
                fails.append("sap_sign_mismatch")
            else:
                ratio = ms["depth_ppm"] / max(mp["depth_ppm"], 1.0)
                if ratio < sap_ratio_min or ratio > sap_ratio_max:
                    fails.append(f"sap_pdc_ratio({ratio:.2f}x)")
        elif ms["depth_ppm"] is None:
            fails.append("no_sap_data")
        if min_pdc_snr is not None and (mp["snr"] is None or mp["snr"] < min_pdc_snr):
            fails.append(f"pdc_snr({mp['snr']})")
        if min_sap_snr is not None and (ms["snr"] is None or ms["snr"] < min_sap_snr):
            fails.append(f"sap_snr({ms['snr']})")
        clean = (len(fails) == 0)
        if clean:
            n_clean += 1
        rows.append({
            "epoch": round(ep, 4), "n_clean_in": mp["n_clean_in"], "n_qflag_in": n_qflag,
            "qflag_frac": round(qflag_frac, 3), "gap_d": gap_d,
            "pdc_depth_ppm": mp["depth_ppm"], "pdc_snr": mp["snr"], "pdc_mad_ppm": mp["mad_ppm"],
            "sap_depth_ppm": ms["depth_ppm"], "sap_snr": ms["snr"],
            "clean": clean, "fail_reasons": fails,
        })
    return {"status": "measured", "sign": sign, "n_checked_dips": len(rows), "n_clean_dips": n_clean, "dips": rows}


def forensics_check(kic, dip_epochs, dur_d, kind="plain", rec=None, **kwargs):
    """Stream Kepler SAP_FLUX, PDCSAP_FLUX, and SAP_QUALITY from AWS S3 and run assess_dip_forensics.

    Handles kind=='reflect' (sign=-1) and kind in ('scramble', 'scramble_years') (maps epochs via map_epochs).
    """
    if not dip_epochs:
        return {"status": "unmeasurable", "reason": "no measured dips"}
    from astropy.io import fits
    from src.archive_stream import open_fits
    from src.kepler_stream import long_cadence_keys
    sign = -1 if kind == "reflect" else 1
    eval_epochs = list(dip_epochs)
    if kind in ("scramble", "scramble_years") and rec is not None:
        from src.vetting_pixel_null import map_epochs
        mapped, _ = map_epochs(rec, dip_epochs, float(dur_d))
        eval_epochs = [e for e in mapped if e is not None]
        if not eval_epochs:
            return {"status": "unmeasurable", "reason": "no scramble epochs mapped to original times"}
    try:
        keys = long_cadence_keys(int(kic))
        ts, saps, pdcs, qs = [], [], [], []
        for key in keys:
            with open_fits(key) as buf:
                with fits.open(buf) as hdul:
                    dat = hdul[1].data
                    t = np.array(dat["TIME"], dtype=float)
                    sap = np.array(dat["SAP_FLUX"], dtype=float)
                    pdc = np.array(dat["PDCSAP_FLUX"], dtype=float)
                    qual = np.array(dat["SAP_QUALITY"], dtype=int)
                    ok_s = np.isfinite(t) & np.isfinite(sap) & (qual == 0)
                    ok_p = np.isfinite(t) & np.isfinite(pdc) & (qual == 0)
                    if ok_s.sum() > 10:
                        sap = sap / np.nanmedian(sap[ok_s])
                    if ok_p.sum() > 10:
                        pdc = pdc / np.nanmedian(pdc[ok_p])
                    ts.append(t); saps.append(sap); pdcs.append(pdc); qs.append(qual)
        return assess_dip_forensics(np.concatenate(ts), np.concatenate(saps), np.concatenate(pdcs),
                                    np.concatenate(qs), eval_epochs, dur_d, sign=sign, **kwargs)
    except Exception as e:
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}


def build(kind, kic, run="docs/reports/CAL-V/run", search_pass=None, pixels=False,
          gaia=False, gaia_cache="docs/reports/CW-EO-002/cache", forensics=False):
    from src import event_archive as ea
    from src.alias_engine import judge, next_transits
    from src.novelty import load, match
    from src.vetting_eb import for_peak as eb_for_peak
    from src.vetting_noise import for_peak as noise_for_peak
    from src.vetting_size import for_peak as size_for_peak, load_stellar
    path = Path(run, kind, f"{kic}.json")
    rec = json.loads(path.read_text())
    curve = ea.searched_curve(kind, rec)
    archive = ea.build(path, curve, window_days=3.0)
    hyp = pick_hypothesis(archive, search_pass)
    peak = next(p for p in rec["periodic"]["peaks"] if p["iteration"] == hyp["search_pass"] - 1)
    wins = hyp["windows"]
    dips = [w for w in wins if w["state"] == "measured event" and w.get("sign") == "dip"]
    c = {"events": {"windows": len(wins), "measured_dips": len(dips),
                    "measured_brightenings": sum(w["state"] == "measured event" and w.get("sign") == "brightening" for w in wins),
                    "weak": sum(w["state"] == "weak measurement" for w in wins), "gaps": sum(w["state"] == "gap" for w in wins)}}
    c["consistency"] = noise_for_peak(rec, peak, curve)
    eb = eb_for_peak(rec, peak, curve)
    c["binary"] = {**{k: eb.get(k) for k in ("sec_depth", "sec_snr", "sec_over_primary", "dchi2_v", "primary_depth")},
                   "odd_even_mismatch": (peak.get("vetting") or {}).get("odd_even_mismatch")}
    try:
        c["size"] = size_for_peak(kic, peak, load_stellar())
    except Exception as e:   # recorded, never dropped
        c["size"] = {"error": f"{type(e).__name__}: {e}"}
    if not pixels:
        c["pixels"] = {"status": "not run", "reason": "pixel stage not run for this dossier"}
    elif kind == "inject":
        c["pixels"] = {"status": "not applicable", "reason": "a planted signal exists only in the light curve, not in the pixels"}
    else:
        c["pixels"] = pixel_check(kind, rec, peak)
    epochs = [w["predicted_mid_original_time"] for w in wins if w["receipt_cadences"] > 0]
    c["novelty"] = match(kic, epochs, load("controls/novelty/catalog.json"))
    orbits = {"status": "diagnostic only (HOSTS-05 gate not passed); no period is removed", "aliases": []}
    if len(dips) >= 2:
        t, f = (np.asarray(x, float) for x in curve)
        res = judge(t, f, [w["measured_mid"] for w in dips], hyp["duration_days"])
        for a in res:
            orbits["aliases"].append({"period": a["period"], "ln_bayes_factor": a["ln_bayes_factor"], "diagnostic_status": a["status"],
                                      "next_transits_bkjd": next_transits({**a, "duration": hyp["duration_days"]}, BKJD_2027, n=2)})
    c["orbits"] = orbits
    dip_epochs = [w["measured_mid"] for w in dips]
    c["alt_detrend"] = alt_detrend_check(curve, dip_epochs, hyp["duration_days"])
    c["joint_fit"] = joint_trapezoid_fit(curve, dip_epochs, hyp["duration_days"])
    c["gaia"] = gaia_check(kic, cache_dir=gaia_cache) if gaia else {"status": "not run", "reason": "Gaia stage not run for this dossier"}
    if not forensics:
        c["forensics"] = {"status": "not run", "reason": "forensic SAP/PDCSAP/gap stage not run for this dossier"}
    elif kind == "inject":
        c["forensics"] = {"status": "not applicable", "reason": "planted signal exists only in the searched PDCSAP curve"}
    else:
        c["forensics"] = forensics_check(kic, dip_epochs, hyp["duration_days"], kind=kind, rec=rec)
    comp = competing(c)
    disp = disposition(c, comp)
    key = {"kind": kind, "injection": rec.get("injection"), "transform": rec.get("transform")}
    return {"dossier_version": DOSSIER_VERSION, "kic": kic, "kind": kind, "source_receipt": str(path),
            "receipt_sha256": archive["receipt_sha256"], "hypothesis": {k: hyp[k] for k in hyp if k != "windows"},
            "windows": wins, "checks": c, "competing_explanations": comp, "disposition": disp,
            "rubric_classes": list(CLASSES), "answer_key_development_only": key}


def pixel_check(kind, rec, peak):
    """Difference-image offset; null transforms measured at their real cadences (VET-25 conventions)."""
    from src.vetting_centroid_offset import peak_epochs
    from src.vetting_dio import measure
    from src.vetting_pixel_null import map_epochs
    try:
        mapped, unmapped = map_epochs(rec, peak_epochs(peak), float(peak["duration_days"]))
        src = rec if isinstance(rec.get("segments"), list) else {**rec, "segments": rec["segment_context"]}
        res = measure(src, peak, seed=int(rec["archive_id"]), epochs=mapped, sign=-1 if kind == "reflect" else 1)
    except Exception as e:
        return {"status": "error", "reason": f"{type(e).__name__}: {e}"}
    if res.get("dio_sigma") is None:
        return {"status": "unmeasurable", "reason": f"fewer than 3 quarters with a fit ({res.get('dio_quarters')})"}
    return {"status": "measured", "dio_sigma": res["dio_sigma"], "dio_offset_arcsec": res["dio_offset_arcsec"],
            "dio_quarters": res["dio_quarters"], "unmapped_events": unmapped}


def render(d):
    h, c, disp = d["hypothesis"], d["checks"], d["disposition"]
    case_label = "Production case (HOSTS-500)." if "HOSTS-500" in str(d.get("source_receipt", "")) else "Development case."
    L = [f"# Dossier: KIC {d['kic']}, {h['period_days']:.1f}-day signal (search pass {h['search_pass']})", "",
         f"*{d['dossier_version']}. {case_label} Source receipt `{d['source_receipt']}` (sha256 `{d['receipt_sha256'][:12]}…`).*", "",
         f"## Disposition: **{disp['class']}** · {disp['verdict']}", "",
         f"- Not a planet candidate: {disp['why_not_candidate']}.",
         f"- Strongest alternative: **{disp['strongest_alternative']}**.",
         f"- Decisive next test: {disp['decisive_next_test']}.",
         "- Missing evidence: " + "; ".join(disp["missing_evidence"]) + ".", "",
         "## The events", "",
         f"Search: SDE {h['sde']:.1f}, queue {h['queue']}, N_good {h['n_good']}, duration {h['duration_days'] * 24:.1f} h. "
         f"Windows: {c['events']['windows']} predicted, {c['events']['measured_dips']} with a measured dip, "
         f"{c['events']['weak']} weak, {c['events']['gaps']} gaps, {c['events']['measured_brightenings']} brightenings.", "",
         "| Window | Predicted (BKJD) | State | Measured mid | ± | Depth (ppm) | SNR | Quarter | Channel |", "|---|---|---|---|---|---|---|---|---|"]
    for w in d["windows"]:
        det = w.get("detector") or {}
        L.append(f"| {w['window_id'].split('-')[-1]} | {w['predicted_mid_search_time']:.2f} | {w['state']}{' (' + w['sign'] + ')' if w.get('sign') else ''} | "
                 f"{_r(w.get('measured_mid'))} | {_r(w.get('measured_mid_err'))} | {_r((w.get('depth') or 0) * 1e6, 0) if w.get('depth') is not None else 'n/a'} | "
                 f"{_r(w.get('snr'), 1)} | {det.get('quarter', 'n/a')} | {det.get('channel', 'n/a')} |")
    L += ["", "## Competing explanations", "", "| Explanation | Status | Evidence |", "|---|---|---|"]
    for x in d["competing_explanations"]:
        L.append(f"| {x['explanation']} | {x['status']} | {x['evidence']} |")
    L += ["", "## Possible orbits (diagnostic only)", "", f"{c['orbits']['status']}.", ""]
    if c["orbits"]["aliases"]:
        L += ["| Period (d) | ln B vs no transits | Diagnostic status | Next transits after 2027-01-01 (BKJD ± 1σ) |", "|---|---|---|---|"]
        for a in c["orbits"]["aliases"][:8]:
            nx = ", ".join(f"{x['epoch']:.2f} ± {x['sigma']:.2f}" for x in a["next_transits_bkjd"])
            L.append(f"| {a['period']:.2f} | {a['ln_bayes_factor']:.1f} | {a['diagnostic_status']} | {nx} |")
        if len(c["orbits"]["aliases"]) > 8:
            L.append(f"| … {len(c['orbits']['aliases']) - 8} more | | | |")
    g = c.get("gaia") or {}
    if g.get("status") == "ok":
        t = g["target"]
        L += ["", "## Gaia astrometry & NSS (CW-EO-002)", "",
              f"- **Release:** `{g['release']}` (fallback: `{g['fallback_used']}`), `source_id`: `{g['source_id']}`, queried `{g['queried_utc']}`.",
              f"- **Target:** G = `{_r(t.get('phot_g_mean_mag'))}`, parallax = `{_r(t.get('parallax'))}` mas, RUWE = `{_r(t.get('ruwe'))}`, excess noise = `{_r(t.get('astrometric_excess_noise'))}` mas.",
              f"- **30\" neighbourhood:** `{g['n_neighbours_30arcsec']}` resolved neighbour(s); **NSS hit:** `{g['nss_hit']}` (`{g['nss_table_status']}`)."]
    elif g:
        L += ["", "## Gaia astrometry & NSS (CW-EO-002)", "", f"- Status: `{g.get('status')}` ({g.get('reason') or g.get('error') or ''})."]
    fr = c.get("forensics") or {}
    if fr.get("status") == "measured":
        L += ["", "## Forensic SAP/PDCSAP & gap-edge checks (CW-CR-011)", "",
              f"Clean dips: `{fr['n_clean_dips']} / {fr['n_checked_dips']}` (strict `SAP_QUALITY==0`, SAP/PDCSAP agreement, `gap > {FORENSIC_GAP_MIN_D} d`).", "",
              "| Epoch (BKJD) | Clean in | Q-flag in | Gap (d) | PDCSAP (ppm / SNR) | SAP (ppm / SNR) | Clean? |", "|---|---:|---:|---:|---|---|---|"]
        for row in fr.get("dips", []):
            L.append(f"| {row['epoch']:.2f} | {row['n_clean_in']} | {row['n_qflag_in']} | {row['gap_d']:.2f} | "
                     f"{_r(row['pdc_depth_ppm'], 0)} / {_r(row['pdc_snr'], 1)} | {_r(row['sap_depth_ppm'], 0)} / {_r(row['sap_snr'], 1)} | "
                     f"{'yes' if row['clean'] else 'NO: ' + ', '.join(row['fail_reasons'])} |")
    k = d["answer_key_development_only"]
    L += ["", "## Answer key (development only; not used above)", "",
          f"Kind `{k['kind']}`" + (f"; planted period {k['injection']['period_days']:.2f} d" if k.get("injection") else "")
          + (f"; null transform `{k['transform']}`" if k.get("transform") else "") + "."]
    return "\n".join(L) + "\n"


def main(argv=None):
    import argparse
    from src.event_archive import dumps
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("kind")
    ap.add_argument("kic", type=int)
    ap.add_argument("--pass", dest="search_pass", type=int)
    ap.add_argument("--run", default="docs/reports/CAL-V/run")
    ap.add_argument("--pixels", action="store_true")
    ap.add_argument("--gaia", action="store_true")
    ap.add_argument("--forensics", action="store_true")
    ap.add_argument("--out", default="docs/reports/HOSTS-03")
    a = ap.parse_args(argv)
    d = build(a.kind, a.kic, a.run, a.search_pass, a.pixels, gaia=a.gaia, forensics=a.forensics)
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    (out / f"{a.kind}-{a.kic}.json").write_text(dumps(d))
    (out / f"{a.kind}-{a.kic}.blind.json").write_text(dumps(blind_packet(d)))
    (out / f"{a.kind}-{a.kic}.md").write_text(render(d))
    print(out / f"{a.kind}-{a.kic}.md", d["disposition"]["class"], "|", d["disposition"]["verdict"])


if __name__ == "__main__":
    main()
