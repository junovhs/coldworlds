import http from "node:http";
import { readFile } from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const here = path.dirname(fileURLToPath(import.meta.url));
const repoRoot = path.resolve(here, "..", "..", "..");
const docsRoot = path.join(repoRoot, "docs");

const MIME = {
  ".html": "text/html; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".svg": "image/svg+xml",
  ".png": "image/png",
  ".woff2": "font/woff2",
  ".md": "text/plain; charset=utf-8",
};

/** Serve ColdWorlds at /coldworlds/ just like GitHub Pages, plus repo JSON/MD files. */
export async function startDocsServer(port) {
  const server = http.createServer(async (req, res) => {
    const urlPath = (req.url || "/").split("?")[0];
    let filePath = null;
    if (urlPath === "/" || urlPath === "/coldworlds" || urlPath === "/coldworlds/") {
      filePath = path.join(docsRoot, "index.html");
    } else if (urlPath.startsWith("/coldworlds/")) {
      const rel = urlPath.slice("/coldworlds/".length);
      filePath = path.join(docsRoot, rel);
    } else {
      const rel = urlPath.replace(/^\/+/, "");
      filePath = path.join(repoRoot, rel);
    }
    const resolved = path.resolve(filePath);
    if (!resolved.startsWith(repoRoot)) {
      res.writeHead(403);
      res.end();
      return;
    }
    try {
      const data = await readFile(resolved);
      const ext = path.extname(resolved).toLowerCase();
      res.writeHead(200, { "content-type": MIME[ext] || "application/octet-stream" });
      res.end(data);
    } catch {
      res.writeHead(404);
      res.end("Not found");
    }
  });
  await new Promise((resolve) => server.listen(port, "127.0.0.1", resolve));
  return server;
}
