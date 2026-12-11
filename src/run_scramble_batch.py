"""Dispatch the captain-cleared scramble run under finite time and worker caps."""
import argparse
from pathlib import Path
import subprocess
import sys
import time

from src.null_completion import finalize


def run(targets, output, *, workers, deadline_s):
    ids = [int(v) for v in targets.read_text().split()]
    if len(ids) != 500 or len(set(ids)) != 500 or min(ids) <= 0:
        raise ValueError("Expected exactly 500 unique valid target IDs")
    if not 1 <= workers <= 16 or deadline_s <= 0:
        raise ValueError("Worker cap or time tripwire invalid")
    active, supplied = {}, iter(ids)
    started = time.monotonic()
    failures = finished = 0
    stopped = None
    try:
        while True:
            for proc in list(active):
                result = proc.poll()
                if result is not None:
                    active.pop(proc)
                    finished += 1
                    failures += int(result != 0)
            if finished == len(ids):
                break
            if finished >= 50 and failures/finished > .05:
                stopped = f"Failure rate {failures}/{finished} exceeds 5%"
                break
            if time.monotonic() - started >= deadline_s:
                stopped = "Elapsed time exceeds 1.5 × pilot-based hours"
                break
            for _ in range(workers-len(active)):
                k = next(supplied, None)
                if k is None:
                    break
                with (output / f"{k}.log").open("w") as log:
                    proc = subprocess.Popen(
                        [sys.executable, "-X", "faulthandler", "-m", "src.sde_calibration",
                         str(k), "--full", "--transform", "scramble_years", "--out",
                         str(output/f"{k}.json")], stdout=log, stderr=subprocess.STDOUT)
                active[proc] = k
            time.sleep(1)
    finally:
        for proc in active:
            proc.terminate()
        wait_until = time.monotonic() + 5
        for proc in active:
            try:
                proc.wait(timeout=max(0,wait_until-time.monotonic()))
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
    if stopped:
        (output/"halt-reason.txt").write_text(stopped+"\n")
    return finalize(output, targets, int(bool(failures or stopped)))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("targets",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--workers",type=int,default=16)
    p.add_argument("--deadline-seconds",type=int,required=True)
    a=p.parse_args()
    raise SystemExit(0 if run(a.targets,a.output,workers=a.workers,deadline_s=a.deadline_seconds) else 1)
