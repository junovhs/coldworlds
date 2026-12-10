// Build-time loader: reads the project's own records from the repository.
import { readFileSync } from "node:fs";
import path from "node:path";
import type { BenchPlanet, Score, Status } from "./view";
import { parseLedger } from "./view";

// npm runs the build from site/, so the repository root is one level up.
const root = path.resolve(process.cwd(), "..");
const read = (p: string) => readFileSync(path.join(root, p), "utf-8");

export function loadAll() {
  const status = JSON.parse(read("docs/status.json")) as Status;
  const score = status.bench ? (JSON.parse(read(path.join("docs", status.bench.score))) as Score) : null;
  const bench = (JSON.parse(read("controls/benchmark_v1.json")).controls as BenchPlanet[]).map((c) => ({
    pl_name: c.pl_name,
    pl_orbper_days: c.pl_orbper_days,
    pl_rade_rearth: c.pl_rade_rearth,
  }));
  const ledger = parseLedger(read("RESEARCH_LEDGER.md"));
  return { status, score, bench, ledger };
}
