import numpy as np
import pytest

from src.vetting_photometry import event_depths


def test_halfway_depth_uses_bracketed_local_baseline_and_preserves_missing():
    period, epoch, duration = 20., 10., .4
    local = np.linspace(-.79, .79, 81)
    t = np.concatenate([epoch+local, epoch+period/2+local,
                        epoch+period+local, epoch+1.5*period+local[local<=0]])
    flux = np.concatenate([np.ones(len(local)),
                           np.where(abs(local)<duration/2, .999, 1.),
                           np.ones(len(local)), np.ones((local<=0).sum())])
    rows = event_depths(t,flux,np.full(len(t),.0001),period,epoch,duration)
    second = [r for r in rows if r["kind"]=="halfway"]
    assert second[0]["depth_ppm"] == pytest.approx(1000, abs=1e-5)
    assert second[1]["depth_ppm"] is None
