// Pure data → HTML views shared by the build (Astro) and the browser refresh (live.ts).
// Every number on the public site is computed here from project files; none is typed in page copy.

export const REPO = "https://github.com/junovhs/coldworlds";
export const RAW = "https://raw.githubusercontent.com/junovhs/coldworlds/main";

export interface Status {
  observed_at?: string;
  metrics?: { stars_processed?: number; candidates_vetted?: number; controls_verified?: number };
  now?: { title: string; detail: string; started?: string };
  /** CW-EO-001 B.4: preparation > prepared search > authorized run > investigated signal > independently supported result. */
  discovery_stage?: { stage: string };
  /** Plain-words steps before the first search of new stars (full list: docs/orders/LAUNCH-CONDITIONS.md). */
  launch?: LaunchStep[];
  bench?: { score: string; attempts: number; scored?: string };
  gate?: { curves_calibrated?: boolean; phase2_plan_approved?: boolean };
  plots?: Array<{ title: string; src: string; caption: string }>;
  circulars?: Array<{ number: string; title: string; issued: string; href: string }>;
}

export interface ScoreRow {
  pl_name: string;
  transits_in_baseline: number;
  transits_observed: number;
  periodic_match: { sde: number } | null;
  recovered_by: "periodic" | "paired_dips" | "single_dip" | null;
  recovered: boolean;
}
export interface Score { recovered: number; total: number; seal_sha256?: string; controls: ScoreRow[] }
export interface BenchPlanet { pl_name: string; pl_orbper_days: number; pl_rade_rearth: number }

export interface LedgerEntry { when: string; title: string; body: string; correction: boolean }

export function esc(value: unknown): string {
  return String(value ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]!);
}

/** Serialize JSON safely for embedding inside a <script type="application/json"> tag. */
export function safeJsonForScript(data: unknown): string {
  return JSON.stringify(data)
    .replace(/</g, "\\u003c")
    .replace(/>/g, "\\u003e")
    .replace(/&/g, "\\u0026")
    .replace(/\u2028/g, "\\u2028")
    .replace(/\u2029/g, "\\u2029");
}

function finiteNonNeg(value: unknown): number {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 ? value : 0;
}

function safeLaunchState(state: unknown): LaunchStep["state"] {
  return state === "done" || state === "doing" ? state : "todo";
}

/** Hover-to-see-source number. */
export function num(value: unknown, src: string): string {
  return `<span class="r" tabindex="0" data-src="${esc(src)}">${esc(value)}</span>`;
}

export function ago(iso: string | undefined, now = Date.now()): string {
  if (!iso) return "unknown";
  const m = Math.round((now - Date.parse(iso)) / 60000);
  if (!Number.isFinite(m)) return "unknown";
  if (m < 1) return "just now";
  if (m < 60) return `${m} min ago`;
  if (m < 2880) return `${Math.round(m / 60)} h ago`;
  return `${Math.round(m / 1440)} days ago`;
}

// ---------- Where we are: the road to a first discovery (CW-EO-001 §7, B.4) ----------
// Wording lives here; which stage is current comes from status.json (discovery_stage, circulars).
export const ROAD = [
  { label: "Getting ready", sub: "testing the search on planets we already know" },
  { label: "Searching 500 stars", sub: "stars already known to have planets" },
  { label: "Checking each signal", sub: "is it really a planet, and which star?" },
  { label: "Independent check", sub: "another observation that could prove us wrong" },
  { label: "Announcing", sub: "with a date anyone can check" },
] as const;

export interface LaunchStep { label: string; state: "done" | "doing" | "todo" }

export const CAMPAIGN_STARS_TARGET = 500;

export function roadIndex(st: Status): number {
  if ((st.circulars ?? []).length) return 4;
  const s = st.discovery_stage?.stage ?? "preparation";
  if (s === "independently supported result") return 3;
  const searched = st.metrics?.stars_processed ?? 0;
  if (s === "preparation" && searched === 0) return 0;
  // Never mark "Searching 500 stars" as finished until all 500 stars are actually searched.
  if (searched < CAMPAIGN_STARS_TARGET) return 1;
  return ({ "prepared search": 1, "authorized run": 1, "investigated signal": 2 } as Record<string, number>)[s] ?? 2;
}

export function renderRoad(st: Status): string {
  const at = roadIndex(st);
  const items = ROAD.map((r, i) => `<li class="${i < at ? "done" : i === at ? "here" : "next"}"><span class="pin" aria-hidden="true"></span><b>${esc(r.label)}</b><span class="sub">${esc(r.sub)}</span>${i === at ? `<span class="you kicker">we are here</span>` : ""}</li>`).join("");
  return `<ol class="road" style="--at:${at}" aria-label="The road to a first discovery: step ${at + 1} of ${ROAD.length}, ${esc(ROAD[at].label)}">${items}</ol>`;
}

/** What has to happen before the search of new stars can start (status.json launch; full list in docs/orders). */
export function renderLaunch(st: Status): string {
  const steps = st.launch ?? [];
  if (!steps.length) return "";
  const mark = { done: "✓", doing: "…", todo: "" } as const;
  const word = { done: "done", doing: "under way", todo: "to do" } as const;
  const left = steps.filter((s) => safeLaunchState(s.state) !== "done").length;
  return `<p class="launch-head kicker">${left} of ${steps.length} still to do</p><ol class="launch">${steps
    .map((s) => {
      const state = safeLaunchState(s.state);
      return `<li class="${state}"><span class="box" aria-label="${word[state]}">${mark[state]}</span><span>${esc(s.label)} <span class="v">${word[state]}</span></span></li>`;
    })
    .join("")}</ol>`;
}

// ---------- Counters, right-now box ----------
export function renderCounters(st: Status, score: Score | null): string {
  const m = st.metrics ?? {};
  const searched = m.stars_processed ?? 0;
  const nCirc = (st.circulars ?? []).length;
  const left = (st.launch ?? []).filter((s) => s.state !== "done").length;
  const searchedSub = searched === 0
    ? "the search hasn't started yet"
    : searched < CAMPAIGN_STARS_TARGET
      ? `of ${CAMPAIGN_STARS_TARGET} in the first search`
      : `first ${CAMPAIGN_STARS_TARGET}-star search complete`;
  const circSub = nCirc === 0 ? "none yet" : `${nCirc} published`;
  const leftSub = left === 0 ? "all launch checks passed" : "see the list below";
  const cells: Array<[string, string, string]> = [
    ["KNOWN PLANETS FOUND", score ? num(`${score.recovered} of ${score.total}`, `${st.bench?.score ?? "score file"}`) : "—", "in a blind test, answers hidden"],
    ["STARS SEARCHED FOR NEW PLANETS", num(searched, "status.json · metrics.stars_processed"), searchedSub],
    ["NEW PLANETS ANNOUNCED", num(nCirc, "status.json · circulars"), circSub],
    ["STEPS LEFT BEFORE THE SEARCH", num(left, "status.json · launch"), leftSub],
  ];
  return cells.map(([l, v, s]) => `<div class="cell"><div class="kicker">${l}</div><div class="big">${v}</div><div class="sub">${s}</div></div>`).join("");
}

export function renderNow(st: Status): string {
  return `<div class="kicker row"><span><i class="sq"></i>RIGHT NOW</span><span>updated <span data-ago="${esc(st.observed_at ?? "")}">${ago(st.observed_at)}</span></span></div>
<p class="now-title">${esc(st.now?.title ?? "Status not reported.")}</p>
<p class="now-detail">${esc(st.now?.detail ?? "")}</p>`;
}

// ---------- Blind-test grid ----------
const ORDER = { periodic: 0, paired_dips: 1, single_dip: 2, null: 3 } as const;
const LABEL = { periodic: "full orbit", paired_dips: "two dips", single_dip: "one dip", null: "missed" } as const;
const WHY = { periodic: "repeating signal matched the known period", paired_dips: "two dips at predicted times", single_dip: "one dip at the predicted time", null: "not found" } as const;

export function renderGrid(score: Score, bench: BenchPlanet[]): string {
  const info = new Map(bench.map((b) => [b.pl_name, b]));
  const key = (r: ScoreRow): keyof typeof ORDER => {
    const k = String(r.recovered_by);
    return k === "periodic" || k === "paired_dips" || k === "single_dip" ? k : "null";
  };
  const recoveredCount = Math.trunc(finiteNonNeg(score.recovered));
  const totalCount = Math.trunc(finiteNonNeg(score.total));
  const rows = [...score.controls].sort((a, b) => ORDER[key(a)] - ORDER[key(b)] || finiteNonNeg(b.transits_observed) - finiteNonNeg(a.transits_observed));
  const W = 620, x0 = 112, pitch = 7.6, rh = 15, top = 22, H = top + rh * rows.length + 8;
  const mono = `font-family="Courier Prime,monospace"`;
  const out = [
    `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="${esc(`Blind test: ${recoveredCount} of ${totalCount} known planets recovered. Each row is a planet; squares are transits inside the data, filled where a telescope observed it.`)}">`,
    `<text x="${x0}" y="12" font-size="10" fill="#555" ${mono}>transits inside the data (■ observed  □ missed by the telescope)</text>`,
    `<text x="${W}" y="12" font-size="10" fill="#555" text-anchor="end" ${mono}>found as</text>`,
  ];
  rows.forEach((r, i) => {
    const y = top + i * rh, col = r.recovered ? "#111" : "#c2410c", b = info.get(r.pl_name);
    const baseline = Math.min(200, Math.trunc(finiteNonNeg(r.transits_in_baseline)));
    const observed = Math.min(200, Math.trunc(finiteNonNeg(r.transits_observed)));
    const sdeVal = r.periodic_match ? finiteNonNeg(r.periodic_match.sde) : 0;
    const sde = r.periodic_match ? `, SDE ${Math.round(sdeVal)}` : "";
    const tip = `${r.pl_name}${b ? ` · ${b.pl_orbper_days.toFixed(1)}-day orbit · ${b.pl_rade_rearth.toFixed(1)}× Earth's size` : ""} · ${observed} of ${baseline} transits observed · ${WHY[key(r)]}${sde}`;
    const g = [`<g class="pr"><title>${esc(tip)}</title><rect class="bg" x="-4" y="${y - 1}" width="${W + 8}" height="${rh}"/><text x="0" y="${y + 9.5}" font-size="11.5" fill="${col}" font-family="STIX Two Text,serif">${esc(r.pl_name)}</text>`];
    for (let k = 0; k < baseline; k++) {
      const x = x0 + k * pitch;
      g.push(k < observed
        ? `<rect x="${x.toFixed(1)}" y="${y + 1.5}" width="5.6" height="8" fill="${col}"/>`
        : `<rect x="${(x + 0.5).toFixed(1)}" y="${y + 2}" width="4.6" height="7" fill="none" stroke="${col}" stroke-opacity=".45"/>`);
    }
    g.push(`<text x="${W}" y="${y + 9.5}" font-size="10.5" fill="${col}" text-anchor="end" font-style="italic" font-family="STIX Two Text,serif">${LABEL[key(r)]}</text></g>`);
    out.push(g.join(""));
    const next = rows[i + 1];
    if (next && ORDER[key(next)] !== ORDER[key(r)]) out.push(`<line x1="0" x2="${W}" y1="${y + rh - 1.5}" y2="${y + rh - 1.5}" stroke="#999" stroke-width=".6" stroke-dasharray="2 2"/>`);
  });
  out.push("</svg>");
  return out.join("");
}

export function misses(score: Score): string[] {
  return score.controls.filter((r) => !r.recovered).map((r) => r.pl_name);
}

// ---------- Lab notebook (RESEARCH_LEDGER.md) ----------
export function parseLedger(md: string): LedgerEntry[] {
  const out: LedgerEntry[] = [];
  for (const block of md.split(/^## /m).slice(1)) {
    const [head, ...rest] = block.split("\n");
    const m = head.match(/^(\S+)\s+[—-]\s+(.*)$/);
    if (!m) continue;
    const body = rest.filter((l) => l.startsWith("- ")).map((l) => l.slice(2).trim()).join("\n");
    out.push({ when: m[1], title: m[2].trim(), body, correction: /correction/i.test(m[2]) });
  }
  return out;
}

const pacificDate = new Intl.DateTimeFormat("en-GB", {
  timeZone: "America/Los_Angeles", day: "2-digit", month: "short", year: "numeric",
});
const pacificTime = new Intl.DateTimeFormat("en-US", {
  timeZone: "America/Los_Angeles", hour: "numeric", minute: "2-digit", timeZoneName: "short",
});

export function fmtWhen(when: string): string {
  const dateOnly = /^\d{4}-\d{2}-\d{2}$/.test(when);
  const d = new Date(when);
  if (Number.isNaN(d.getTime())) return when;
  if (dateOnly) return d.toUTCString().slice(5, 16);
  return `${pacificDate.format(d)} · ${pacificTime.format(d)}`;
}

function href(url: string): string {
  if (/^https?:/.test(url)) return url;
  if (url.startsWith("docs/") && !url.endsWith(".md")) return "/" + url.slice(5);
  return `${REPO}/blob/main/${url}`;
}

export function inlineMd(text: string): string {
  return esc(text)
    .replace(/\[([^\]]+)\]\(([^)\s]+)\)/g, (_, t, u) => `<a href="${esc(href(u.replace(/&amp;/g, "&")))}">${t}</a>`)
    .replace(/`([^`]+)`/g, "<code>$1</code>")
    .replace(/\*\*([^*]+)\*\*/g, "<b>$1</b>");
}

/** Show published figures, not arbitrary HTML or remote embed URLs from the feed. */
export function renderResearchFigures(plots: Status["plots"]): string {
  if (!Array.isArray(plots)) return "";
  const valid = plots.filter((p) => p && typeof p.title === "string" && typeof p.caption === "string"
      && typeof p.src === "string" && /^plots\/[A-Za-z0-9_-]+\.(png|svg|webp|jpe?g)$/.test(p.src));
  return valid.map((p) => {
    const src = `${RAW}/docs/${p.src}`;
    return `<figure><a href="${esc(src)}"><img src="${esc(src)}" alt="${esc(p.caption)}" loading="lazy" decoding="async" /></a><figcaption><strong>${esc(p.title)}</strong><p>${esc(p.caption)}</p></figcaption></figure>`;
  }).join("");
}

export function renderLedgerList(entries: LedgerEntry[], limit: number): string {
  return entries.slice(0, limit).map((e) => `<li><span class="when">${esc(fmtWhen(e.when).split(" · ")[0].slice(0, 6))}</span><span>${e.correction ? `<span class="tag">CORRECTION</span>` : ""}${esc(e.title)}</span></li>`).join("");
}

export function renderLedgerFull(entries: LedgerEntry[]): string {
  return entries.map((e) => `<article class="entry"><div class="when">${esc(fmtWhen(e.when))}</div><div><h2>${e.correction ? `<span class="tag">CORRECTION</span>` : ""}${esc(e.title)}</h2>${e.body.split("\n").filter(Boolean).map((l) => `<p>${inlineMd(l)}</p>`).join("")}</div></article>`).join("");
}

// ---------- Live run feed (/live.json, written by src/live_feed.py on Homebox) ----------
export interface Live {
  state: "idle" | "running" | "finished" | "stopped" | "halted" | "unknown";
  checked_at?: string; run?: string; started_at?: string; updated_at?: string;
  stars_total?: number; stars_searched?: number; failed?: number; unit?: string;
  this_run?: { done: number; of: number }; rate_per_hour?: number; eta?: string;
}

/** The feed is checked every 2 min and refreshed at least every 30 min; older than this means Homebox has gone quiet. */
export const LIVE_STALE_MIN = 45;

function duration(ms: number): string {
  const m = Math.max(1, Math.round(ms / 60000));
  if (m < 60) return `${m} min`;
  const h = Math.floor(m / 60), r = m % 60;
  return h < 48 ? `${h} h${r ? ` ${r} min` : ""}` : `${Math.round(h / 24)} days`;
}

export function renderLive(live: Live | null, now = Date.now()): string {
  if (!live || live.state === "unknown" || !live.checked_at) return "";
  const head = (dot: string, text: string) =>
    `<div class="kicker live-head"><span class="dot ${dot}"></span>${text}<span class="live-ago">checked <span data-ago="${esc(live.checked_at)}">${ago(live.checked_at, now)}</span></span></div>`;
  if ((now - Date.parse(live.checked_at)) / 60000 > LIVE_STALE_MIN)
    return head("off", "LIVE FEED") + `<p class="live-line">No signal from our computer since ${ago(live.checked_at, now)}. The numbers above are from the last record.</p>`;
  const total = Math.trunc(finiteNonNeg(live.stars_total));
  const done = Math.trunc(finiteNonNeg(live.stars_searched));
  const failed = Math.trunc(finiteNonNeg(live.failed));
  const rate = finiteNonNeg(live.rate_per_hour);
  const pct = total > 0 ? Math.min(100, Math.max(0, (done / total) * 100)) : 0;
  const what = esc(live.run ?? "unnamed run");
  const unit = live.unit === "tests" ? "tests" : "stars";
  const one = unit === "tests" ? "test" : "star";
  if (live.state === "idle") return head("idle", "LIVE") + `<p class="live-line">Nothing is running on our computer right now.</p>`;
  if (live.state === "running") {
    const eta = Date.parse(live.eta ?? "");
    const remaining = live.eta && eta > now
      ? `, about ${duration(eta - now)} to go (estimated finish ${esc(fmtWhen(live.eta))})`
      : "";
    const pace = rate > 0
      ? `About ${Math.round(rate)} ${unit} an hour${remaining}.`
      : "Measuring the pace…";
    return head("on", `RUNNING NOW · ${what}`)
      + `<p class="live-big"><b>${num(done.toLocaleString("en-US"), "src/live_feed.py → /live.json: receipts written so far")}</b> of ${total.toLocaleString("en-US")} ${unit === "tests" ? "tests done" : "stars searched"}</p>`
      + `<div class="meter" role="progressbar" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${done}" aria-label="${unit === "tests" ? "Tests done" : "Stars searched"}"><i style="width:${pct.toFixed(1)}%"></i></div>`
      + `<p class="live-line">${pace} Last ${one} finished <span data-ago="${esc(live.updated_at ?? "")}">${ago(live.updated_at, now)}</span>.${failed > 0 ? ` ${failed} ${one}${failed > 1 ? "s" : ""} could not be read so far.` : ""}</p>`;
  }
  const how = live.state === "finished" ? "finished" : live.state === "halted" ? "was paused by an automatic safety check" : "stopped";
  return head("idle", "LIVE") + `<p class="live-line">Nothing is running right now. The last run (${what}) ${how} <span data-ago="${esc(live.updated_at ?? "")}">${ago(live.updated_at, now)}</span>, at ${done.toLocaleString("en-US")} of ${total.toLocaleString("en-US")} ${unit}.</p>`;
}
