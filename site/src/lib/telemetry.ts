export interface ShardEntry {
  id: string;
  mission: string;
  scope: string;
  target_stars: number;
  status: string;
  receipt_sha256?: string | null;
}

export interface ControlStar {
  pl_name: string;
  hostname?: string;
  disc_facility: string;
  pl_orbper_days: number;
  pl_rade_rearth: number;
  pl_tranmid_bjd?: number;
  pl_trandur_hr: number;
  ra?: number;
  dec?: number;
  tmag: number;
  gaia_dr4_source_id: string;
  gaia_dr4_sep_arcsec?: number;
  gaia_dr4_ruwe?: number;
}

export interface PredictionEntry {
  target_id: string;
  missions: string;
  periods_days: string;
  next_transit_utc: string;
  gaia_dr4_note?: string;
  status?: string;
}

export interface StatusFeed {
  state?: string;
  observed_at?: string;
  active_agents?: number;
  control_recovery_pct?: number | null;
  metrics?: {
    stars_processed?: number;
    shards_verified?: number;
    shards_total_phase1?: number;
    controls_frozen?: number;
    candidates_vetted?: number;
    predictions_active?: number;
    predictions_confirmed?: number;
    control_recovery_pct?: number | null;
  };
  data_feeds?: {
    gaia_dr4_tap?: string;
    nasa_exoplanet_archive?: string;
    mast_aws_open_data?: string;
  };
  workstreams?: Array<{ title: string; state: string; detail: string }>;
  results?: Array<{ title: string; detail: string; href?: string; at?: string }>;
  plots?: Array<{ title: string; src: string; caption?: string }>;
}

export interface LedgerSection {
  heading: string;
  items: string[];
}

export interface GateSummary {
  controlPct: number | null;
  controlState: "pass" | "blocked" | "pending";
  injectionPct: number;
  injectionState: "pass" | "running" | "pending";
  candidateCount: number;
  candidatePct: number;
  candidateState: "pass" | "running" | "pending";
}

export function escHtml(value: unknown): string {
  return String(value ?? "").replace(/[&<>"]/g, (ch) => {
    if (ch === "&") return "&amp;";
    if (ch === "<") return "&lt;";
    if (ch === ">") return "&gt;";
    return "&quot;";
  });
}

export function formatUtcShort(iso: string | undefined | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return iso;
  return d.toLocaleString("en-US", {
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
    timeZone: "UTC",
    hour12: false,
  }) + " UTC";
}

export function formatCountdown(iso: string | undefined | null, nowMs: number = Date.now()): string {
  if (!iso) return "—";
  const target = new Date(iso).getTime();
  if (!Number.isFinite(target)) return "—";
  const diff = target - nowMs;
  if (diff <= 0) return "WINDOW DUE";
  const days = Math.floor(diff / 86_400_000);
  const hours = Math.floor((diff % 86_400_000) / 3_600_000);
  return `T-${days}d ${hours}h`;
}

export function filterShards(shards: readonly ShardEntry[], mission: string): ShardEntry[] {
  if (!mission || mission.toUpperCase() === "ALL") return [...shards];
  const want = mission.toLowerCase();
  return shards.filter((s) => (s.mission || "").toLowerCase() === want);
}

export function filterControls(controls: readonly ControlStar[], query: string): ControlStar[] {
  const q = query.trim().toLowerCase();
  if (!q) return [...controls];
  return controls.filter(
    (c) =>
      c.pl_name.toLowerCase().includes(q) ||
      c.gaia_dr4_source_id.toLowerCase().includes(q) ||
      c.disc_facility.toLowerCase().includes(q),
  );
}

export function computeGates(status: StatusFeed): GateSummary {
  const m = status.metrics ?? {};
  const rawCtrl = status.control_recovery_pct ?? m.control_recovery_pct ?? null;
  const controlPct = rawCtrl === null || rawCtrl === undefined ? null : Math.min(100, Math.max(0, Number(rawCtrl)));
  const controlState: GateSummary["controlState"] =
    controlPct === null ? "pending" : controlPct >= 90 ? "pass" : controlPct < 70 ? "blocked" : "pending";

  const verified = m.shards_verified ?? 0;
  const total = Math.max(1, m.shards_total_phase1 ?? 10);
  const injectionPct = Math.min(100, Math.round((verified / total) * 100));
  const injectionState: GateSummary["injectionState"] =
    injectionPct >= 100 ? "pass" : injectionPct > 0 ? "running" : "pending";

  const candidateCount = m.candidates_vetted ?? 0;
  const candidatePct = Math.min(100, Math.round((candidateCount / 10) * 100));
  const candidateState: GateSummary["candidateState"] =
    candidateCount >= 10 ? "pass" : candidateCount > 0 ? "running" : "pending";

  return {
    controlPct,
    controlState,
    injectionPct,
    injectionState,
    candidateCount,
    candidatePct,
    candidateState,
  };
}

export function parseResearchLedger(markdown: string): LedgerSection[] {
  const parts = markdown.split(/^## /m).slice(1);
  return parts.map((chunk) => {
    const lines = chunk.trim().split(/\r?\n/);
    const heading = (lines[0] ?? "").trim();
    const items = lines
      .slice(1)
      .map((l) => l.trim())
      .filter((l) => l.startsWith("- "))
      .map((l) => l.slice(2).trim());
    return { heading, items };
  });
}

export function normalizeOrbitRadius(periodDays: number, minR: number, maxR: number): number {
  const p = Math.max(20, Number(periodDays) || 100);
  const norm = Math.min(1, Math.max(0, (Math.log10(p) - 1.55) / (2.6 - 1.55)));
  return minR + norm * (maxR - minR);
}
