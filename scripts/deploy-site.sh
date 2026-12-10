#!/usr/bin/env bash
# Deploy the dashboard (docs/ on origin/main) to Cloudflare Pages project "coldworlds".
# It deploys exactly what is committed on origin/main (git archive), never the working
# tree, so gitignored run artifacts can't leak. It skips the deploy if docs/ is unchanged
# since the last successful deploy. Usage: scripts/deploy-site.sh [--force]
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
state="${XDG_STATE_HOME:-$HOME/.local/state}/coldworlds-deployed-tree"
export PATH="$HOME/.nvm/versions/node/v24.22.0/bin:$PATH"

git -C "$repo" fetch -q origin main
tree="$(git -C "$repo" rev-parse origin/main:docs)"
if [[ "${1:-}" != "--force" && -f "$state" && "$(cat "$state")" == "$tree" ]]; then
  exit 0
fi
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
git -C "$repo" archive origin/main docs | tar -x -C "$tmp"
commit="$(git -C "$repo" rev-parse --short origin/main)"
npx -y wrangler pages deploy "$tmp/docs" --project-name coldworlds --branch main \
  --commit-hash "$commit" --commit-message "origin/main $commit" --commit-dirty=false
mkdir -p "$(dirname "$state")"; echo "$tree" > "$state"
echo "deployed docs tree $tree (commit $commit)"
