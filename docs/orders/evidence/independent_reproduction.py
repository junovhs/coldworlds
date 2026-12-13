"""Independent reproduction of CW-EO-001 §6.1 (Execution Lead's own harness, not the reviewer's script):
the same design (400 d planet, transits at 100/500/900/1300 d, first three supplied, fourth left in the flux,
0.4 d box, Kepler cadence, white noise, 20% depth error, p_min 300) with independent random seeds,
run against v1 (HOSTS-04, commit f2214f7) and v2 (HOSTS-06)."""
import importlib.util, json, math, sys
import numpy as np
sys.path.insert(0, ".")
spec = importlib.util.spec_from_file_location("v1", sys.argv[1]); v1 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v1)
import src.alias_engine as v2

def trial_set(mod, snr, n, seed):
    dur, dt, sig = 0.4, 0.0204, 1e-4
    obs = [100.0, 500.0, 900.0]; cen = np.array(obs + [1300.0])
    depth = snr * sig / math.sqrt(dur / dt); rng = np.random.default_rng(seed); bad = 0
    for i in range(n):
        t = np.arange(96.0, 1304.0, dt) + rng.uniform(0, dt)
        f = 1 + rng.normal(0, sig, t.size)
        for c in cen:
            f[np.abs(t - c) <= dur / 2] -= depth
        a = next(a for a in mod.judge(t, f, obs, dur, depth, depth / 5, seed=i, p_min=300) if abs(a["period"] - 400) < 1e-6)
        bad += a["status"] == "disfavoured"
    return bad

out = {}
for name, mod in (("v1", v1), ("v2", v2)):
    out[name] = {str(s): trial_set(mod, s, 1500, 20261213 + int(s)) for s in (3.0, 4.0, 5.0)}
print(json.dumps(out))
