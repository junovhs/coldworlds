"""Manual synthetic smoke check for the isolated, compatibility-pinned MonoTools env."""
import json

from astropy.coordinates import SkyCoord
from MonoTools.lightcurve import multilc
from MonoTools.search import target
import batman
import numpy as np

np.random.seed(20261209)
t = np.arange(0., 4., 120. / 86400.)
params = batman.TransitParams()
params.t0, params.per, params.rp, params.a = 2., 60., 0.10, 65.
params.inc, params.ecc, params.w = 90., 0., 90.
params.u, params.limb_dark = [0.3, 0.2], "quadratic"
y = batman.TransitModel(params, t).light_curve(params)
lc = multilc(0, "tess", radec=SkyCoord(0, 0, unit="deg"), load=False, do_search=False, flx_system="norm0")
lc.time = t
lc.flux = y - 1 + np.random.normal(0, .0005, len(t))
lc.flux_err = np.full_like(t, .0005)
lc.mask = np.ones(len(t), dtype=bool)
lc.cadence = np.full(len(t), "ts_120_0001")
lc.cadence_list = ["ts_120_0001"]
lc.timeseries = ["flux"]
search = target(0, "tess", lc=lc, save=False)
search.init_starpars()
search.search_monos(n_oversamp=5, n_durs=3, use_binned=False, plot=False)
times = [float(search.detns[key]["tcen"]) for key in search.monos]
print(json.dumps({"synthetic_epoch":params.t0,"detections":times,"cadences":len(t)}))
assert any(abs(x - params.t0) < .05 for x in times), times
