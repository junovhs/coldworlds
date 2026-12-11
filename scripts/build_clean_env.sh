#!/usr/bin/env bash
# R6 (DEC-17): build a clean venv from the exact lock, with no pip cache, for the reproducibility rerun.
# Usage: scripts/build_clean_env.sh <venv dir>   (refuses an existing directory)
set -euo pipefail
cd "$(dirname "$0")/.."
DIR=${1:?usage: build_clean_env.sh <venv dir>}
[ -e "$DIR" ] && { echo "$DIR exists; a clean environment must be new" >&2; exit 1; }
/usr/bin/python3.10 -m venv "$DIR"
"$DIR/bin/pip" install --no-cache-dir --no-deps -r requirements-grind.lock
"$DIR/bin/pip" check
"$DIR/bin/pip" freeze | grep -v '^#' | diff <(grep -v '^#' requirements-grind.lock) - && echo "clean env matches the lock"
