import { cpSync, existsSync, mkdirSync, readdirSync, rmSync, writeFileSync } from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const siteDir = path.resolve(here, "..");
const distDir = path.join(siteDir, "dist");
const docsDir = path.resolve(siteDir, "..", "docs");

// Preserve live data artifacts and Ishoo rulebook/decisions inside docs/.
const KEEP = new Set(["status.json", "plots", "reports", "decisions", "rules", "runs", "orders", "agent-roles"]);

mkdirSync(docsDir, { recursive: true });
for (const entry of readdirSync(docsDir)) {
  if (KEEP.has(entry)) continue;
  rmSync(path.join(docsDir, entry), { recursive: true, force: true });
}

cpSync(distDir, docsDir, { recursive: true });
// Required so GitHub Pages serves Astro's `_astro/` assets directory.
writeFileSync(path.join(docsDir, ".nojekyll"), "");
if (!existsSync(path.join(docsDir, "index.html"))) {
  throw new Error("publish-docs: missing docs/index.html after copy");
}
console.log(`Published ${distDir} -> ${docsDir} (preserved: ${[...KEEP].join(", ")})`);
