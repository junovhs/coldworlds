"""L4 / CW-CR-004: machine-verifiable freeze of the v1 (3.0 d) discovery pipeline and environment.

Locks the exact SHA-256 digests of the R6- and Gate-C-verified search-path modules, Stage-1 vetting rule
(docs/reports/CAL-V/vetting-v1-rule-1.json), requirements-grind.lock, and default 3.0 d wotan window.
Any unintended edit to a frozen file fails verify_freeze() and CI (tests/test_pipeline_freeze.py).

  python -m src.pipeline_freeze write docs/orders/PIPELINE-FREEZE-V1.json
  python -m src.pipeline_freeze verify docs/orders/PIPELINE-FREEZE-V1.json [--check-env]
"""
import argparse
import hashlib
import json
import os
import subprocess
from pathlib import Path

from src.control_bench import WOTAN_WINDOW_DAYS

FREEZE_SCHEMA = "coldworlds.pipeline-freeze.v1"
DEFAULT_FREEZE_PATH = "docs/orders/PIPELINE-FREEZE-V1.json"
DEFAULT_VENV = Path.home() / ".cache/coldworlds/r6-venv"

FROZEN_FILES = (
    "src/control_bench.py",
    "src/transit_consistency.py",
    "src/calib_campaign.py",
    "src/sde_calibration.py",
    "src/vetting_rule.py",
    "src/vetting_v1.py",
    "src/null_accounting.py",
    "src/known_mask.py",
    "requirements-grind.lock",
    "docs/reports/CAL-V/vetting-v1-rule-1.json",
    "docs/reports/R6/result.json",
)


def sha256_file(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _git_sha(root):
    try:
        return subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=root, text=True).strip()
    except Exception:
        return None


def numba_cache_count(venv_path=DEFAULT_VENV):
    p = Path(venv_path)
    if not p.exists():
        return 0
    return sum(1 for f in p.rglob("*") if f.suffix in (".nbc", ".nbi"))


def build_manifest(root=".", venv_path=DEFAULT_VENV):
    root = Path(root)
    files = {rel: sha256_file(root / rel) for rel in FROZEN_FILES}
    return {
        "schema": FREEZE_SCHEMA,
        "authority": "CW-CR-004 (Q10, L3 Path F) / DEC-36",
        "configuration": "v1 (3.0 d wotan biweight, 6-pass TLS, DEC-14 consistency, vetting-v1-rule-1 + DEC-25 tiers)",
        "git_sha": _git_sha(root),
        "r6_verified_git_sha": "c302ec9ad3d07e339e6b3f1239bccc1f6e1f1957",
        "wotan_window_days": WOTAN_WINDOW_DAYS,
        "bench_score": "18/20 (attempt 4)",
        "r6_receipt": "docs/reports/R6/result.json",
        "gate_c_receipt": "docs/reports/CALV-W15/gate-c-holdout.json",
        "vetting_rule": "docs/reports/CAL-V/vetting-v1-rule-1.json",
        "lock_file": "requirements-grind.lock",
        "venv_path": str(venv_path),
        "warm_numba_cache_files": numba_cache_count(venv_path),
        "files": files,
    }


def verify_freeze(manifest_path=DEFAULT_FREEZE_PATH, root=".", check_env=False):
    """Return list of mismatch strings (empty list means freeze is intact)."""
    root = Path(root)
    doc = json.loads(Path(manifest_path).read_text())
    problems = []
    if doc.get("schema") != FREEZE_SCHEMA:
        problems.append(f"unexpected schema: {doc.get('schema')}")
    if doc.get("wotan_window_days") != 3.0 or WOTAN_WINDOW_DAYS != 3.0:
        problems.append(f"wotan_window_days mismatch: manifest={doc.get('wotan_window_days')} code={WOTAN_WINDOW_DAYS}")
    env_win = os.environ.get("COLDWORLDS_WOTAN_WINDOW")
    if env_win is not None and float(env_win) != 3.0:
        problems.append(f"COLDWORLDS_WOTAN_WINDOW={env_win} != 3.0")
    for rel, expected in doc.get("files", {}).items():
        p = root / rel
        if not p.exists():
            problems.append(f"missing frozen file: {rel}")
            continue
        actual = sha256_file(p)
        if actual != expected:
            problems.append(f"hash mismatch on {rel}: {actual[:12]} != {expected[:12]}")
    if check_env:
        venv = Path(doc.get("venv_path", DEFAULT_VENV))
        if not (venv / "bin/python").exists():
            problems.append(f"missing frozen venv python: {venv / 'bin/python'}")
        n_cache = numba_cache_count(venv)
        if n_cache == 0:
            problems.append(f"numba cache is cold (0 .nbc/.nbi files in {venv})")
    return problems


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    w = sub.add_parser("write")
    w.add_argument("out", nargs="?", default=DEFAULT_FREEZE_PATH)
    v = sub.add_parser("verify")
    v.add_argument("manifest", nargs="?", default=DEFAULT_FREEZE_PATH)
    v.add_argument("--check-env", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "write":
        doc = build_manifest()
        Path(a.out).write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n")
        print(json.dumps({"written": a.out, "files": len(doc["files"]),
                          "warm_numba_cache_files": doc["warm_numba_cache_files"]}, indent=1))
    else:
        probs = verify_freeze(a.manifest, check_env=a.check_env)
        print(json.dumps({"ok": not probs, "problems": probs}, indent=1))
        if probs:
            raise SystemExit(1)


if __name__ == "__main__":
    main()
