#!/usr/bin/env bash
# Deploy the public site (docs/ plus scripts/site-worker.js on origin/main) to the Cloudflare Worker "coldworlds",
# served at https://coldworlds.strangesystems.dev (custom domain set in scripts/wrangler.site.jsonc).
# It deploys exactly what is committed on origin/main (git archive), never the working
# tree, so gitignored run artifacts can't leak. It skips the deploy if docs/ is unchanged
# (and the Worker unchanged) since the last successful deploy. Usage: scripts/deploy-site.sh [--force]
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
state="${XDG_STATE_HOME:-$HOME/.local/state}/coldworlds-deployed-tree"
export PATH="$HOME/.nvm/versions/node/v24.22.0/bin:$PATH"
wrangler="$repo/site/node_modules/.bin/wrangler"
if [[ ! -x "$wrangler" ]]; then
  echo "error: pinned wrangler not found at $wrangler (run: npm --prefix site ci)" >&2
  exit 1
fi

git -C "$repo" fetch -q origin main
# Redeploy when docs/, the Worker or its config changed on origin/main.
tree="$(git -C "$repo" rev-parse origin/main:docs origin/main:scripts/site-worker.js origin/main:scripts/wrangler.site.jsonc | sha1sum | cut -c1-40)"
if [[ "${1:-}" != "--force" && -f "$state" && "$(cat "$state")" == "$tree" ]]; then
  exit 0
fi
tmp="$(mktemp -d)"; trap 'rm -rf "$tmp"' EXIT
# Stage only intentionally published website assets and public data (never operational runbooks,
# agent prompts, decisions, rules, or raw receipt directories under docs/).
git -C "$repo" archive origin/main \
  docs/index.html docs/_headers docs/_astro docs/circulars docs/notebook docs/status.json docs/plots \
  scripts/site-worker.js scripts/wrangler.site.jsonc | tar -x -C "$tmp"
# Also include the single public benchmark score JSON referenced by docs/status.json (if present).
score_rel="$(python3 -c 'import json, sys; s=json.load(open(sys.argv[1])); p=s.get("bench",{}).get("score",""); print(p if isinstance(p,str) and p.startswith("reports/") and ".." not in p and p.endswith(".json") else "")' "$tmp/docs/status.json")"
if [[ -n "$score_rel" ]]; then
  git -C "$repo" archive origin/main "docs/$score_rel" | tar -x -C "$tmp"
fi
commit="$(git -C "$repo" rev-parse --short origin/main)"
mv "$tmp/scripts/wrangler.site.jsonc" "$tmp/wrangler.jsonc"; mv "$tmp/scripts/site-worker.js" "$tmp/"
(cd "$tmp" && "$wrangler" deploy --config wrangler.jsonc --message "origin/main $commit")
mkdir -p "$(dirname "$state")"; echo "$tree" > "$state"
echo "deployed docs tree $tree (commit $commit)"
