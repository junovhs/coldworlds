import { readFileSync } from "node:fs";
import { describe, expect, it } from "vitest";
import { esc, fmtWhen, inlineMd, parseLedger, renderCounters, renderGrid, renderLaunch, renderLedgerList, renderLive, renderRoad, roadIndex, ROAD, safeJsonForScript } from "./view";

const repo = new URL("../../../", import.meta.url);
const ledgerMd = readFileSync(new URL("RESEARCH_LEDGER.md", repo), "utf-8");
const status = JSON.parse(readFileSync(new URL("docs/status.json", repo), "utf-8"));

describe("public site views", () => {
  it("uses Pacific time across date and daylight saving boundaries", () => {
    expect(fmtWhen("2026-12-12T06:30:00Z")).toBe("11 Dec 2026 · 10:30 PM PST");
    expect(fmtWhen("2026-07-12T06:30:00Z")).toBe("11 Jul 2026 · 11:30 PM PDT");
    expect(fmtWhen("2026-12-12")).toBe("12 Dec 2026");
  });

  it("reads every dated heading of the real research ledger, newest first", () => {
    const entries = parseLedger(ledgerMd);
    const headings = ledgerMd.split("\n").filter((l) => /^## \S+\s+[—-]\s/.test(l));
    expect(entries.length).toBe(headings.length);
    expect(entries.length).toBeGreaterThan(3);
    expect(entries.some((e) => e.correction)).toBe(true);
    expect(renderLedgerList(entries, 3).match(/<li>/g)?.length).toBe(3);
  });

  it("puts us on the road at the stage status.json names, and at announcing once a circular exists", () => {
    expect(roadIndex({ discovery_stage: { stage: "preparation" } })).toBe(0);
    expect(roadIndex({ discovery_stage: { stage: "authorized run" } })).toBe(1);
    expect(roadIndex({ discovery_stage: { stage: "preparation" }, circulars: [{ number: "1", title: "x", issued: "", href: "" }] })).toBe(ROAD.length - 1);
    const html = renderRoad(status);
    expect((html.match(/<li/g) ?? []).length).toBe(ROAD.length);
    expect((html.match(/we are here/g) ?? []).length).toBe(1);
  });

  it("counts launch steps left and never mentions the retired gates", () => {
    const html = renderLaunch({ launch: [{ label: "A", state: "done" }, { label: "B", state: "doing" }, { label: "C", state: "todo" }] });
    expect(html).toContain("2 of 3 still to do");
    expect(renderLaunch(status)).toContain("still to do");            // the live status.json renders
    const counters = renderCounters(status, null);
    expect(counters).not.toMatch(/65,000|ten readiness|R1/);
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
    expect(html).toContain("RUNNING NOW");
    expect(html).toContain('aria-valuenow="196"');
    expect(html).toContain("about 6 h 5 min to go");
    expect(html).toContain("estimated finish 10 Dec 2026 · 10:04 AM PST");
  });
  it("says so plainly when idle or when the feed has gone quiet", () => {
    expect(renderLive({ ...base, state: "idle" }, now)).toContain("Nothing is running");
    const stale = renderLive({ ...base, state: "running", checked_at: "2026-12-10T10:00:00Z" }, now);
    expect(stale).toContain("No signal");
    expect(stale).not.toContain("RUNNING NOW");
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

describe("untrusted feed XSS defense", () => {
  const now = Date.parse("2026-12-10T12:00:00Z");

  it("rejects malicious launch step states instead of interpolating into class attributes", () => {
    const evil = { launch: [{ label: "Step", state: 'done" onclick="alert(1)' as never }] };
    const html = renderLaunch(evil);
    expect(html).not.toContain("onclick=");
    expect(html).toContain('<li class="todo">');
  });

  it("escapes and validates benchmark counts and labels in renderGrid", () => {
    const evilScore = {
      recovered: '18" onload="alert(1)' as unknown as number,
      total: '20"><script>alert(1)</script>' as unknown as number,
      controls: [{
        pl_name: 'Kepler-1" <img src=x>',
        transits_in_baseline: 3,
        transits_observed: 3,
        periodic_match: { sde: 15 },
        recovered_by: 'periodic"><script>' as never,
        recovered: true,
      }],
    };
    const html = renderGrid(evilScore, []);
    expect(html).not.toContain("<script>");
    expect(html).not.toContain("onload=");
    expect(html).not.toContain("<img");
  });

  it("validates numeric live-feed fields against injected strings", () => {
    const evilLive = {
      state: "running" as const,
      checked_at: "2026-12-10T11:59:00Z",
      run: '<img src=x onerror=alert(1)>',
      stars_total: '500" onmouseover="alert(1)' as unknown as number,
      stars_searched: '10" autofocus onfocus="alert(1)' as unknown as number,
      failed: '1<script>x</script>' as unknown as number,
      rate_per_hour: 10,
      updated_at: "2026-12-10T11:58:00Z",
    };
    const html = renderLive(evilLive, now);
    expect(html).not.toContain("onmouseover=");
    expect(html).not.toContain("onfocus=");
    expect(html).not.toContain("<script>");
    expect(html).not.toContain("<img ");
    expect(html).toContain('aria-valuemax="0" aria-valuenow="0"');
  });

  it("escapes closing script tags in embedded JSON", () => {
    const out = safeJsonForScript({ payload: "</script><script>alert(1)</script>" });
    expect(out).not.toContain("</script>");
    expect(JSON.parse(out)).toEqual({ payload: "</script><script>alert(1)</script>" });
  });
});
