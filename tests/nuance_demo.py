"""Standalone synthetic feasibility check; no project data."""
import json
import jax
import numpy as np
from tinygp import kernels, GaussianProcess
from nuance import core
from nuance.linear_search import linear_search

jax.config.update("jax_enable_x64", True)
times = np.linspace(0, 1, 320)
expected = .43
width = .075
gp = GaussianProcess(kernels.quasisep.SHO(10., 200., .005), times, diag=.0005**2)
flux = 1. + .003 * core.transit(times, period=10, epoch=expected, duration=width)
flux += gp.sample(jax.random.PRNGKey(93))
grid = np.linspace(.02, .18, 12)
ll, depth, variance = map(np.asarray, linear_search(times, flux, gp=gp)(times, grid))
score = np.where(depth > 0., ll, -np.inf)
i, j = np.unravel_index(np.argmax(score), score.shape)
print(json.dumps(dict(injected_epoch=expected,recovered_epoch=float(times[i]),injected_duration=width,estimated_duration=float(grid[j]),cadences=len(times),seed=93)))
assert abs(times[i]-expected) < .03
