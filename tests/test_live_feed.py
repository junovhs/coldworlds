"""The public live feed repeats the runner's progress.json and never claims a dead run is running."""
import json
import os

from src.live_feed import _ts, find_progress, newest_progress, summarize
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


def test_receipt_campaign_counts_this_launch_and_reports_running(tmp_path):
    """CAL-V writes one receipt per job and no progress.json; a resumed launch rates only its own receipts."""
    c = {"run": "CAL-V", "dir": "run", "queue": "q.txt", "launcher": "x.sh", "unit": "tests"}
    (tmp_path / "q.txt").write_text("".join(f"plain {i}\n" for i in range(10)))
    (tmp_path / "run" / "plain").mkdir(parents=True)
    (tmp_path / "run" / "started.txt").write_text("2026-12-10T10:00:00Z\n")
    for i, t in enumerate(["2026-12-10T09:00:00Z", "2026-12-10T09:30:00Z", "2026-12-10T11:00:00Z",
                           "2026-12-10T11:30:00Z", "2026-12-10T11:50:00Z", "2026-12-10T11:55:00Z", "2026-12-10T11:58:00Z"]):
        f = tmp_path / "run" / "plain" / f"{i}.json"
        f.write_text("{}")
        os.utime(f, (_ts(t), _ts(t)))
    p = newest_progress([tmp_path], [c], launcher_pid=lambda s: os.getpid())
    assert p["done"] == 5 and p["stars_before"] == 2 and p["stars_total"] == 10
    s = summarize(p, NOW, alive=lambda pid: True)
    assert s["state"] == "running" and s["stars_searched"] == 7 and s["unit"] == "tests"
    assert s["rate_per_hour"] == 2.5                       # 5 receipts since the 10:00 launch, not 7
    assert summarize(newest_progress([tmp_path], [c], launcher_pid=lambda s: None), NOW)["state"] == "stopped"
    (tmp_path / "run" / "PAUSED.json").write_text("{}")
    assert summarize(newest_progress([tmp_path], [c], launcher_pid=lambda s: None), NOW)["state"] == "halted"


def test_campaign_with_relaunch_lines_uses_the_latest_start(tmp_path):
    from src.live_feed import campaign_progress
    d = tmp_path / "run"
    (d / "inject").mkdir(parents=True)
    (d / "started.txt").write_text("2026-12-12T23:12:22Z\n2026-12-13T02:00:00Z\n")
    (d / "inject" / "1.json").write_text("{}")
    (tmp_path / "jobs.txt").write_text("inject 1\ninject 2\n")
    c = {"run": "X", "dir": "run", "queue": "jobs.txt", "launcher": "scripts/none.sh", "unit": "tests"}
    p = campaign_progress(tmp_path, c, launcher_pid=lambda s: 1)
    assert p["started_at"] == "2026-12-13T02:00:00Z" and p["stars_total"] == 2 and p["state"] == "running"
