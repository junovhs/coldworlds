"""Publish what Homebox is searching right now to the public site's live feed.

Every run started with `src/shard_run.py run` keeps <out>/progress.json current.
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
    env = dict(os.environ, PATH=f"{node}:{os.environ.get('PATH', '')}")
    subprocess.run(["npx", "-y", "wrangler", "kv", "key", "put", "--remote", f"--namespace-id={_namespace_id()}",
                    KV_KEY, json.dumps(summary)], check=True, env=env, cwd="/tmp", capture_output=True, timeout=120)
    state_file.parent.mkdir(parents=True, exist_ok=True)
    state_file.write_text(json.dumps({"written": time.time(), "body": body}))
    return True


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=["show", "publish"])
    a = ap.parse_args()
    roots = [REPO, *sorted((REPO / ".ishoo" / "worktrees").glob("*"))]
    path = find_progress(roots)
    summary = summarize(json.loads(path.read_text()) if path else None, time.time())
    print(json.dumps(summary, indent=1))
    if a.cmd == "publish":
        state = Path(os.environ.get("XDG_STATE_HOME", Path.home() / ".local/state")) / "coldworlds-live.json"
        print("published" if publish(summary, state) else "unchanged", file=sys.stderr)


if __name__ == "__main__":
    main()
