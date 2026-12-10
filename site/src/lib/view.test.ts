import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { esc, inlineMd, parseLedger, renderGate, renderLedgerList, renderLive, stepStates, STEPS } from "./view";

const repo = new URL("../../../", import.meta.url);
const ledgerMd = readFileSync(new URL("RESEARCH_LEDGER.md", repo), "utf-8");
const status = JSON.parse(readFileSync(new URL("docs/status.json", repo), "utf-8"));

describe("public site views", () => {
  it("reads every dated heading of the real research ledger, newest first", () => {
    const entries = parseLedger(ledgerMd);
    const headings = ledgerMd.split("\n").filter((l) => /^## \S+\s+[—-]\s/.test(l));
    expect(entries.length).toBe(headings.length);
    expect(entries.length).toBeGreaterThan(3);
    expect(entries.some((e) => e.correction)).toBe(true);
    expect(renderLedgerList(entries, 3).match(/<li>/g)?.length).toBe(3);
  });

  it("marks steps before the current one done and the current one now", () => {
    const states = stepStates("P1-CAL");
    expect(states.slice(0, 3)).toEqual(["done", "done", "now"]);
    expect(states.at(-1)).toBe("later");
    expect(stepStates(status.phase1_step)).toContain("now"); // status.json names a step the site knows
    expect(STEPS.map((s) => s.id)).toContain(status.phase1_step);
  });

  it("only ticks a gate box when the record backs it", () => {
    const score = { recovered: 18, total: 20, controls: [] };
    const html = renderGate({ metrics: { candidates_vetted: 2 }, gate: {} }, score);
    expect(html).toContain("1 OF 4");
    expect(html).toContain("2 of 3");
    expect(renderGate({ metrics: { candidates_vetted: 3 }, gate: { curves_calibrated: true } }, { ...score, recovered: 17 })).toContain("2 OF 4");
  });

  it("escapes ledger text and maps repository links", () => {
    expect(esc(`<b>"x"</b>`)).toBe("&lt;b&gt;&quot;x&quot;&lt;/b&gt;");
    const html = inlineMd("See [plot](docs/plots/a.png), [report](docs/reports/x.md) and `<x>`");
    expect(html).toContain('href="/plots/a.png"');
    expect(html).toContain('href="https://github.com/junovhs/coldworlds/blob/main/docs/reports/x.md"');
    expect(html).toContain("<code>&lt;x&gt;</code>");
  });
});

describe("live run feed", () => {
  const now = Date.parse("2026-12-10T12:00:00Z");
  const base = { checked_at: "2026-12-10T11:59:00Z", run: "P1-CAL", stars_total: 500, stars_searched: 196, updated_at: "2026-12-10T11:58:00Z" };
  it("shows progress only for a fresh running feed", () => {
    const html = renderLive({ ...base, state: "running", rate_per_hour: 50, eta: "2026-12-10T18:04:48Z" }, now);
    expect(html).toContain("SEARCHING NOW");
    expect(html).toContain('aria-valuenow="196"');
    expect(html).toContain("about 6 h 5 min to go");
  });
  it("says so plainly when idle or when the feed has gone quiet", () => {
    expect(renderLive({ ...base, state: "idle" }, now)).toContain("No search running");
    const stale = renderLive({ ...base, state: "running", checked_at: "2026-12-10T10:00:00Z" }, now);
    expect(stale).toContain("No signal");
    expect(stale).not.toContain("SEARCHING NOW");
    expect(renderLive(null, now)).toBe("");
  });
});

describe("research figures", () => {
  it("links the published image and escapes the accessible caption", async () => {
    const { renderResearchFigures } = await import("./view");
    const html = renderResearchFigures([
      { title: "An <audit>", src: "plots/quarters.png", caption: 'Check "usable" data.' },
      { title: "Ignore", src: "plots/../../other.svg", caption: "" },
    ]);
    expect(html).toContain('https://raw.githubusercontent.com/junovhs/coldworlds/main/docs/plots/quarters.png');
    expect(html).toContain('alt="Check &quot;usable&quot; data."');
    expect(html).toContain('An &lt;audit&gt;');
    expect(html).not.toContain('Ignore');
  });
});
