+++
area = "product"
becomes = "history"
date = "2026-12-10"
evidence = ["DOC-01", "SITE-01", "SITE-02", "base:91b24e191d2b0f9626da1123d8a952387574c0b5"]
id = "DEC-11"
revised_at = "2026-12-10T03:36:24.299863461Z"
scope = ["scripts/deploy-site.sh", "scripts/wrangler.site.jsonc", "site/astro.config.mjs"]
status = "accepted"
superseded_by = []
supersedes = []
title = "Host the dashboard on a Cloudflare Worker at coldworlds.strangesystems.dev, deployed only from origin/main"

[author]
agent = "agent-2406706"
person = "junovhs"
+++

# DEC-11: Host the dashboard on a Cloudflare Worker at coldworlds.strangesystems.dev, deployed only from origin/main

## Context

The owner wanted the dashboard on Cloudflare under strangesystems.dev, like their other sites. wrangler 4.172 now routes Pages creation to Workers static assets, and its autoconfig published the working tree, gitignored pilot files included, for about 2 minutes before a clean redeploy.

## Decision

Serve docs/ as Workers static assets (Worker 'coldworlds', custom domain coldworlds.strangesystems.dev, workers.dev disabled). scripts/deploy-site.sh deploys only a git-archive export of origin/main and refuses an uncommitted Worker config. A user systemd timer on Homebox (coldworlds-deploy.timer) runs it every 10 minutes and skips the deploy when docs/ is unchanged. The site builds with Astro base '/' (Node 24). GitHub Pages is disabled.

## Why

It matches the owner's other sites. Deploying only committed content means gitignored run data can never leak again. The timer keeps the dashboard current without the Dot deploying by hand.

## Alternatives rejected

Keeping GitHub Pages behind Cloudflare DNS was rejected: the owner chose Cloudflare hosting. A GitHub Actions deploy was rejected: it would need a new Cloudflare API token, whereas the existing wrangler login on Homebox suffices. Running wrangler from the working tree was rejected because it caused the leak.

## Consequences

Never run wrangler deploy or pages commands from the working tree; use scripts/deploy-site.sh. The dashboard updates within about 10 minutes of a push.
