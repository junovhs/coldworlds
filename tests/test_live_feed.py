"""The public live feed repeats the runner's progress.json and never claims a dead run is running."""
import json
import os

from src.live_feed import _ts, find_progress, summarize
from src.shard_run import _progress

NOW = _ts("2026-12-10T12:00:00Z")


def _p(**kw):
    return {"shard": "P1-CAL", "pid": os.getpid(), "state": "running", "started_at": "2026-12-10T10:00:00Z",
            "updated_at": "2026-12-10T11:59:00Z", "stars_total": 500, "stars_before": 96,
            "stars_this_run": 404, "done": 100, "failed": 0} | kw


def test_running_run_reports_progress_rate_and_eta():
    s = summarize(_p(), NOW, alive=lambda pid: True)
    assert s["state"] == "running" and s["stars_searched"] == 196 and s["stars_total"] == 500
    assert s["rate_per_hour"] == 50.0                      # 100 stars in 2 h
    assert s["eta"] == "2026-12-10T18:04:48Z"               # 304 left at 50/h


def test_dead_process_is_stopped_not_running():
    s = summarize(_p(), NOW, alive=lambda pid: False)
    assert s["state"] == "stopped" and "rate_per_hour" not in s


def test_no_progress_is_idle_and_too_few_stars_give_no_rate():
    assert summarize(None, NOW)["state"] == "idle"
    assert "rate_per_hour" not in summarize(_p(done=3), NOW, alive=lambda pid: True)


def test_runner_progress_file_is_what_the_feed_reads(tmp_path):
    out = tmp_path / "docs" / "reports" / "P1-CAL"
    out.mkdir(parents=True)
    _progress(out, **{k: v for k, v in _p().items() if k != "updated_at"})
    _progress(out, done=101, state="finished")
    path = find_progress([tmp_path])
    data = json.loads(path.read_text())
    assert data["done"] == 101 and data["stars_total"] == 500 and data["updated_at"]
    assert summarize(data, NOW)["state"] == "finished"
