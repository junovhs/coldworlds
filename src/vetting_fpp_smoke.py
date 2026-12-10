"""Run a TRICERATOPS integration smoke on the known Kepler control, not a verdict."""
import argparse
from contextlib import redirect_stdout
import gzip
import hashlib
from importlib.metadata import version
import json
from pathlib import Path
import sys

import numpy as np
from astropy.io import fits
from astropy.coordinates import SkyCoord
from lightkurve import KeplerTargetPixelFile
from triceratops.triceratops import target

from src.archive_stream import open_fits


def run(fold_path, tpf_key, cache):
    ramdisk = Path("/dev/shm")
    if not (cache.resolve().is_relative_to(ramdisk) and Path.cwd().resolve().is_relative_to(ramdisk)):
        raise ValueError("Run from a RAM-backed working directory with a RAM-backed cache")
    raw = fold_path.read_bytes()
    data = json.loads(raw)
    if (data["kic"], data["iteration"]) != (4813563, 0):
        raise ValueError("Smoke is restricted to the confirmed Kepler-1026 b control")
    profile = data["folded_profile"]
    # The public Kepler example supplies the mean formal flux error (not a
    # correlation-aware error model). Use that here for integration only.
    phase, flux, errors = (np.asarray(profile[key], float)
                          for key in ("delta_days", "relative_flux", "formal_flux_error"))
    if (phase.shape != flux.shape or flux.shape != errors.shape
            or len(phase) == 0 or not np.all(np.isfinite([phase, flux, errors]))
            or np.any(errors <= 0)):
        raise ValueError("Invalid folded profile")
    with open_fits(tpf_key) as block, gzip.GzipFile(fileobj=block) as gz, fits.open(gz, memmap=False) as hdus:
        tpf = KeplerTargetPixelFile(hdus)
        if int(tpf.targetid) != data["kic"]:
            raise ValueError("Pixel host mismatch")
        quarter = int(tpf.quarter)
        rows, columns = np.nonzero(tpf.pipeline_mask)
        aperture = np.column_stack((columns + tpf.column, rows + tpf.row))
        ra, dec = float(tpf.ra), float(tpf.dec)
    if not len(aperture):
        raise ValueError("No pipeline aperture")
    field = target(data["kic"], np.array([quarter]), mission="Kepler", ra=ra, dec=dec,
                   lightkurve_cache_dir=str(cache))
    if len(field.pix_coords) != 1 or not field.trilegal_fname or not Path(field.trilegal_fname).is_file():
        raise RuntimeError("Pixel or Gaia DR3 background data missing; no FPP/NFPP output")
    if field.stars.empty or not np.isfinite(field.stars.iloc[0][["mass", "rad", "Teff"]].to_numpy(float)).all():
        raise RuntimeError("Host stellar parameters unavailable")
    host = field.stars.iloc[0]
    sep_arcsec = SkyCoord(ra, dec, unit="deg").separation(
        SkyCoord(host["ra"], host["dec"], unit="deg")).arcsec
    if not np.isfinite(sep_arcsec) or sep_arcsec > 1.0:
        raise RuntimeError("TIC first row does not match the known pixel host to within one arcsecond")
    depth = data["fixed_ephemeris_bls"]["depth"]["depth_ppm"] * 1e-6
    draws = 10000
    np.random.seed(1026)
    field.calc_depths(tdepth=depth, all_ap_pixels=[aperture], dilution_corrected=True)
    field.calc_probs(phase, flux, float(errors.mean()), float(data["period_days"]),
                     N=draws, parallel=False, exptime=0.0204336, dilution_corrected=True)
    fpp, nfpp = float(field.FPP), float(field.NFPP)
    prob = field.probs["prob"].to_numpy(float)
    if not (np.isfinite([fpp, nfpp]).all() and 0 <= nfpp <= fpp <= 1
            and np.isfinite(prob).all() and np.isclose(prob.sum(), 1)
            and {"TP", "EB", "EBx2P", "BTP", "BEB"} <= set(field.probs["scenario"])):
        raise RuntimeError("Incomplete or invalid scenario output; no FPP/NFPP verdict")
    return dict(status="known_control_integration_smoke_only", kic=data["kic"],
                fold_sha256=hashlib.sha256(raw).hexdigest(), tpf=tpf_key,
                quarter=quarter, aperture=aperture.tolist(), band="Kepler", exptime_days=.0204336,
                stellar_source="MAST TIC; TRICERATOPS background uses Gaia DR3, not DR4",
                matched_tic=int(host["ID"]), tic_offset_arcsec=float(sep_arcsec),
                n_cadences=len(phase), circumstances="One aperture, formal flux errors, no convergence study.",
                monte_carlo_draws=draws, seed=1026, fpp=fpp, nfpp=nfpp,
                triceratops=version("triceratops"),
                scenarios=field.probs[["ID", "scenario", "prob"]].to_dict("records"))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("fold", type=Path)
    p.add_argument("pixel_s3_key")
    p.add_argument("cache", type=Path)
    a = p.parse_args()
    with redirect_stdout(sys.stderr):
        result = run(a.fold, a.pixel_s3_key, a.cache)
    print(json.dumps(result, indent=2, allow_nan=False))
