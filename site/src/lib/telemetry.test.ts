import { describe, expect, it } from "vitest";
import {
  computeGates,
  escHtml,
  filterControls,
  filterShards,
  formatCountdown,
  normalizeOrbitRadius,
  parseResearchLedger,
} from "./telemetry";

describe("ColdWorlds telemetry helpers", () => {
  it("escapes HTML safely without mangling plain text", () => {
    expect(escHtml(`<script>"alert"&</script>`)).toBe("&lt;script&gt;&quot;alert&quot;&amp;&lt;/script&gt;");
  });

  it("computes T-minus transit countdowns and flags due windows", () => {
    const now = Date.UTC(2026, 11, 8, 12, 0, 0);
    expect(formatCountdown("2026-12-11T17:00:00Z", now)).toBe("T-3d 5h");
    expect(formatCountdown("2026-12-08T11:59:00Z", now)).toBe("WINDOW DUE");
    expect(formatCountdown(null, now)).toBe("—");
  });

  it("evaluates Week-1 Go/No-Go gate thresholds accurately", () => {
    const idle = computeGates({ metrics: { shards_verified: 0, shards_total_phase1: 10, candidates_vetted: 0 } });
    expect(idle.controlState).toBe("pending");
    expect(idle.injectionState).toBe("pending");
    expect(idle.candidateState).toBe("pending");

    const blocked = computeGates({ control_recovery_pct: 65, metrics: { shards_verified: 2, shards_total_phase1: 10, candidates_vetted: 3 } });
    expect(blocked.controlState).toBe("blocked");
    expect(blocked.injectionState).toBe("running");
    expect(blocked.candidateState).toBe("running");

    const passed = computeGates({ control_recovery_pct: 95, metrics: { shards_verified: 10, shards_total_phase1: 10, candidates_vetted: 12 } });
    expect(passed.controlState).toBe("pass");
    expect(passed.injectionState).toBe("pass");
    expect(passed.candidateState).toBe("pass");
  });

  it("filters shards by mission and controls by name or Gaia DR4 source id", () => {
    const shards = [
      { id: "P1-KEP-01", mission: "Kepler", scope: "Q1-Q17", target_stars: 2500, status: "verified" },
      { id: "P1-TESS-S01", mission: "TESS", scope: "Sector 1", target_stars: 20000, status: "pending" },
    ];
    expect(filterShards(shards, "ALL")).toHaveLength(2);
    expect(filterShards(shards, "TESS").map((s) => s.id)).toEqual(["P1-TESS-S01"]);

    const controls = [
      { pl_name: "KOI-351 h", disc_facility: "Kepler", pl_orbper_days: 331.6, pl_rade_rearth: 11.25, pl_trandur_hr: 14.4, tmag: 13.34, gaia_dr4_source_id: "2132193431285570304" },
      { pl_name: "Kepler-87 c", disc_facility: "Kepler", pl_orbper_days: 191.2, pl_rade_rearth: 6.14, pl_trandur_hr: 16.9, tmag: 14.08, gaia_dr4_source_id: "2086306584816171392" },
    ];
    expect(filterControls(controls, "213219")).toHaveLength(1);
    expect(filterControls(controls, "kepler-87")[0]?.pl_name).toBe("Kepler-87 c");
  });

  it("parses RESEARCH_LEDGER.md entries cleanly and maps log orbital radii monotonically", () => {
    const md = `# Ledger\n\n## 2026-12-08 — Phase 0\n- Verified Gaia DR4.\n- Built control bench.\n`;
    const sections = parseResearchLedger(md);
    expect(sections).toHaveLength(1);
    expect(sections[0]?.heading).toBe("2026-12-08 — Phase 0");
    expect(sections[0]?.items).toEqual(["Verified Gaia DR4.", "Built control bench."]);

    expect(normalizeOrbitRadius(331.6, 26, 140)).toBeGreaterThan(normalizeOrbitRadius(60, 26, 140));
  });
});
