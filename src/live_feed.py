"""Publish what Homebox is searching right now to the public site's live feed.

Every run started with `src/shard_run.py run` keeps <out>/progress.json current; campaigns
listed in CAMPAIGNS (CAL-V) are read from their receipts and queue instead.
This script finds the newest one (in the main checkout or any Ishoo worktree), turns it
into a small public summary, and stores it in Cloudflare KV, where the site's Worker
serves it as /live.json. A systemd user timer runs it every 2 minutes on Homebox
(scripts/systemd/coldworlds-live.*).

The feed only ever repeats what the runner wrote to disk. A run whose process has died
without saying so is reported as "stopped", never as running.

  python3 -m src.live_feed show      print the summary
  python3 -m src.live_feed publish   store it in KV (skips unchanged writes)
"""
import argparse
import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
KV_KEY = "live"
# Cloudflare KV free tier allows 1,000 writes a day. Running: one write per 2-minute tick
# at most (720/day). Idle: refresh once every 30 minutes so the page can tell the feed is alive.
IDLE_REFRESH_S = 30 * 60


def _ts(s):
    return datetime.strptime(s, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc).timestamp()


def _iso(t):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t))


def _alive(pid):
    try:
        os.kill(int(pid), 0)
        return True
    except (OSError, TypeError, ValueError):
        return False


def find_progress(roots):
    """Newest progress.json under <root>/docs/reports/*/ for each root."""
    found = [p for r in roots for p in Path(r).glob("docs/reports/*/progress.json")]
    return max(found, key=lambda p: p.stat().st_mtime, default=None)


# Campaigns that write one receipt per job instead of a progress.json (CAL-V, run by its own launcher).
CAMPAIGNS = [{"run": "the big test campaign", "dir": "docs/reports/CAL-V/run", "queue": "docs/reports/CAL-V/queue.txt",
              "launcher": "scripts/run_calv.sh", "unit": "tests"},
             # DEC-27 Gate B: CAL-V's jobs again at a 1.5 d window, two sealed stages (docs/runs/CALV-W15.md)
             {"run": "a test of the gentler cleaning step (part 1 of 2)", "dir": "docs/reports/CALV-W15/tune",
              "queue": "docs/reports/CALV-W15/jobs-tune.txt", "launcher": "scripts/run_calvw15.sh", "unit": "tests"},
             {"run": "a test of the gentler cleaning step (part 2 of 2)", "dir": "docs/reports/CALV-W15/hold",
              "queue": "docs/reports/CALV-W15/jobs-hold.txt", "launcher": "scripts/run_calvw15.sh", "unit": "tests"},
             # First 500-host discovery campaign (CW-EO-001 / CW-CR-005 / CW-CR-006, docs/runs/HOSTS-500.md)
             {"run": "the first 500-star planet search (Batch 1 of 6)", "dir": "docs/reports/HOSTS-500/block-1",
              "queue": "docs/reports/HOSTS-500/jobs-block-1.txt", "launcher": "scripts/run_hosts500_block1.sh", "unit": "stars"},
             {"run": "the first 500-star planet search (Batch 2 of 6)", "dir": "docs/reports/HOSTS-500/block-2",
              "queue": "docs/reports/HOSTS-500/jobs-block-2.txt", "launcher": "scripts/run_hosts500_blocks2_6.sh", "unit": "stars"},
             {"run": "the first 500-star planet search (Batch 3 of 6)", "dir": "docs/reports/HOSTS-500/block-3",
              "queue": "docs/reports/HOSTS-500/jobs-block-3.txt", "launcher": "scripts/run_hosts500_blocks3_6.sh", "unit": "stars"},
             {"run": "the first 500-star planet search (Batch 4 of 6)", "dir": "docs/reports/HOSTS-500/block-4",
              "queue": "docs/reports/HOSTS-500/jobs-block-4.txt", "launcher": "scripts/run_hosts500_blocks4_6.sh", "unit": "stars"},
             {"run": "the first 500-star planet search (Batch 5 of 6)", "dir": "docs/reports/HOSTS-500/block-5",
              "queue": "docs/reports/HOSTS-500/jobs-block-5.txt", "launcher": "scripts/run_hosts500_blocks4_6.sh", "unit": "stars"},
             {"run": "the first 500-star planet search (Batch 6 of 6)", "dir": "docs/reports/HOSTS-500/block-6",
              "queue": "docs/reports/HOSTS-500/jobs-block-6.txt", "launcher": "scripts/run_hosts500_blocks4_6.sh", "unit": "stars"}]


def _launcher_pid(script):
    """PID of a live `bash <script>` launcher (anchored, so a shell merely mentioning it doesn't count)."""
    r = subprocess.run(["pgrep", "-f", f"^bash {script}"], capture_output=True, text=True)
    pids = r.stdout.split()
    return int(pids[0]) if pids else None


def campaign_progress(root, c, launcher_pid=_launcher_pid):
    """A progress.json-shaped dict for a receipt-per-job campaign, or None if it never started.

    Receipts written before the latest launch (a resume) count as already searched, so the rate
    and ETA come only from this launch."""
    d, q = Path(root) / c["dir"], Path(root) / c["queue"]
    if not (d / "started.txt").exists() or not q.exists():
        return None
    lines = [x for x in (d / "started.txt").read_text().splitlines() if x.strip()]
    if not lines:
        return None
    started = lines[-1].strip()       # some launchers append one line per (re)launch: the latest counts
    t0 = _ts(started)
    times = [p.stat().st_mtime for p in d.glob("*/*.json")]
    before = sum(t < t0 for t in times)
    total = sum(1 for line in q.read_text().splitlines() if line.strip())
    if (d / "DONE").exists():
        state = "finished"
    elif (d / "HALT.json").exists() or (d / "PAUSED.json").exists():
        state = "halted"
    else:
        state = "running"
    return {"shard": c["run"], "unit": c.get("unit"), "pid": launcher_pid(c["launcher"]), "state": state,
            "started_at": started, "updated_at": _iso(max(times)) if times else started, "stars_total": total,
            "stars_before": before, "stars_this_run": total - before, "done": len(times) - before, "failed": 0,
            "_mtime": max(times + [t0])}


def newest_progress(roots, campaigns=CAMPAIGNS, launcher_pid=_launcher_pid):
    """The most recently updated run: a shard_run progress.json or a receipt-per-job campaign."""
    found = []
    path = find_progress(roots)
    if path:
        found.append(json.loads(path.read_text()) | {"_mtime": path.stat().st_mtime})
    for r in roots:
        for c in campaigns:
            p = campaign_progress(r, c, launcher_pid)
            if p:
                found.append(p)
    if not found:
        return None
    best = max(found, key=lambda p: p["_mtime"])
    return {k: v for k, v in best.items() if k != "_mtime"}


def summarize(progress, now, alive=_alive):
    """The public summary of one run's progress.json (dict or None)."""
    base = {"checked_at": _iso(now)}
    if not progress:
        return base | {"state": "idle"}
    p = progress
    state = p.get("state", "running")
    if state == "running" and not alive(p.get("pid")):
        state = "stopped"
    done, failed = int(p.get("done", 0)), int(p.get("failed", 0))
    out = base | {
        "state": state, "run": p.get("shard"), "started_at": p.get("started_at"), "updated_at": p.get("updated_at"),
        "stars_total": p.get("stars_total"), "stars_searched": int(p.get("stars_before", 0)) + done,
        "failed": failed, "this_run": {"done": done, "of": p.get("stars_this_run")},
    }
    if p.get("unit"):
        out["unit"] = p["unit"]
    if state == "running" and p.get("started_at"):
        hours = max(now - _ts(p["started_at"]), 1) / 3600
        rate = (done + failed) / hours
        left = int(p.get("stars_this_run") or 0) - done - failed
        if done + failed >= 5 and rate > 0:   # too few stars for a fair rate before that
            out["rate_per_hour"] = round(rate, 1)
            out["eta"] = _iso(now + left / rate * 3600)
    return out


def _namespace_id():
    cfg = (REPO / "scripts" / "wrangler.site.jsonc").read_text()
    m = re.search(r'"binding":\s*"LIVE",\s*"id":\s*"([0-9a-f]+)"', cfg)
    if not m:
        raise SystemExit("no LIVE kv namespace in scripts/wrangler.site.jsonc")
    return m.group(1)


def publish(summary, state_file):
    """Write to KV unless nothing changed (ignoring checked_at) and the last write is fresh."""
    body = {k: v for k, v in summary.items() if k != "checked_at"}
    last = json.loads(state_file.read_text()) if state_file.exists() else {}
    age = time.time() - last.get("written", 0)
    if last.get("body") == body and age < (100 if summary["state"] == "running" else IDLE_REFRESH_S):
        return False
    node = Path.home() / ".nvm/versions/node/v24.22.0/bin"
    wrangler = REPO / "site" / "node_modules" / ".bin" / "wrangler"
    if not wrangler.is_file():
        raise FileNotFoundError(f"pinned wrangler not found at {wrangler} (run: npm --prefix site ci)")
    env = dict(os.environ, PATH=f"{node}:{os.environ.get('PATH', '')}")
    subprocess.run([str(wrangler), "kv", "key", "put", "--remote", f"--namespace-id={_namespace_id()}",
                    KV_KEY, json.dumps(summary)], check=True, env=env, cwd="/tmp", capture_output=True, timeout=120)
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps({"written": time.time(), "body": body}))
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["show", "publish"])
    a = ap.parse_args()
    roots = [REPO, *sorted((REPO / ".ishoo" / "worktrees").glob("*"))]
    summary = summarize(newest_progress(roots), time.time())
    print(json.dumps(summary, indent=1))
    if a.cmd == "publish":
        state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "coldworlds-live.json"
        print("published" if publish(summary, state) else "unchanged", file=sys.stderr)


if __name__ == "__main__":
    main()
