// Pure data → HTML views shared by the build (Astro) and the browser refresh (live.ts).
// Every number on the public site is computed here from project files; none is typed in page copy.

export const REPO = "https://github.com/junovhs/coldworlds";
export const RAW = "https://raw.githubusercontent.com/junovhs/coldworlds/main";

export interface Status {
  observed_at?: string;
  metrics?: { stars_processed?: number; candidates_vetted?: number; controls_verified?: number };
  phase1_step?: string;
  now?: { title: string; detail: string; started?: string };
  /** The big picture in plain words, for a reader with no context: a few question-and-answer lines. */
  summary?: Array<{ q: string; a: string }>;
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

// ---------- Phase 1 steps (copy lives here; which one is current comes from status.json) ----------
export const STEPS = [
  { id: "P1-CTRL", label: "Prove the instrument", detail: "With the answers hidden, the search had to find 20 planets that are already known. Every look at the answer key is counted.", done: "It finds at least 18 of the 20." },
  { id: "P1-READY", label: "Set the detection bar", detail: "Our first bar was crossed by almost every star, planet or not. We are setting a new one from real stars and from copies of their data with every dip flipped into a bump, which keeps the noise but removes real planets. Then the 20 test planets are scored again.", done: "No more than 1 in 100 empty stars crosses the bar, and the test planets still hold up." },
  { id: "P1-CAL", label: "Calibrate on 500 stars", detail: "Search 500 Kepler stars, 5% of them with fake planets planted in the data, and publish how often each size and orbit is found and how often noise fools us.", done: "Published charts of what we can and cannot find, with the files behind them." },
  { id: "P1-VET", label: "Vet candidates", detail: "Cheap checks first: is it already a known object, do alternate dips match, is there a second eclipse, is the shape right? Then a statistical test of how likely it is to be something else.", done: "Every candidate passes the same written checks, in the same order." },
  { id: "P1-HOSTS", label: "Search Kepler planet hosts", detail: "Stars already known to have planets often have more. We search them for long-period companions the original surveys could miss. Expected: 2 to 4 new candidates.", done: "Each new candidate is vetted and has a predicted next transit." },
  { id: "P1-TDUO", label: "TESS stars seen twice", detail: "About 140,000 stars that TESS watched in 2019–20 and again years later. We look for one dip in each visit and match the pairs.", done: "At least 20% of what we find is new. If not, we stop and say so." },
  { id: "PHASE2", label: "Phase 2 survey", detail: "A large survey across many more stars, run only once every gate condition below holds and the plan, with a measured cost per star, is approved.", done: "All four gate conditions hold." },
] as const;

export type StepState = "done" | "now" | "next" | "later";

export function stepStates(current: string | undefined): StepState[] {
  const at = STEPS.findIndex((s) => s.id === current);
  return STEPS.map((s, i) => (s.id === "PHASE2" && i !== at ? "later" : at < 0 ? "next" : i < at ? "done" : i === at ? "now" : "next"));
}

/** The pipeline row: every step, numbered 1..n, clickable to bring it into focus. */
export function renderPipe(current: string | undefined, selected?: number): string {
  const states = stepStates(current);
  const sel = selected ?? Math.max(0, states.indexOf("now"));
  return STEPS.map((s, i) => {
    const st = states[i];
    const arrow = i < STEPS.length - 1 ? `<span class="arrow" aria-hidden="true">→</span>` : "";
    return `<li><button type="button" class="step ${st}" data-step="${i}" aria-pressed="${i === sel}"><span class="n">${i + 1}</span>${esc(s.label)}${st === "done" ? `<span class="ok" aria-label="done">✓</span>` : ""}</button>${arrow}</li>`;
  }).join("");
}

/** The step in focus: what it is, what "done" means, and its figure when it has one. */
export function renderFocus(current: string | undefined, selected?: number, figures: Record<string, string> = {}): string {
  const states = stepStates(current);
  const sel = selected ?? Math.max(0, states.indexOf("now"));
  const cur = STEPS[sel], st = states[sel];
  const tag = { done: "DONE", now: "NOW", next: "NEXT", later: "LATER" }[st];
  const fig = figures[cur.id];
  return `<div class="focus-text"><div class="kicker"><span class="chip ${st === "now" ? "red" : "ink"}">${tag}</span> / ${String(sel + 1).padStart(2, "0")} — ${st === "now" ? "IN FOCUS" : "THE PLAN"}</div><h3>${esc(cur.label)}</h3><p>${esc(cur.detail)}</p><p class="done-when"><span class="kicker">DONE WHEN</span> ${esc(cur.done)}</p></div>${fig ? `<figure class="focus-fig">${fig}<figcaption>Schematic, not measured data.</figcaption></figure>` : ""}`;
}

// ---------- Counters, right-now box, gate ----------
export function renderCounters(st: Status, score: Score | null): string {
  const m = st.metrics ?? {};
  const cells: Array<[string, string, string]> = [
    ["TEST PLANETS FOUND", score ? num(`${score.recovered}/${score.total}`, `${st.bench?.score ?? "score file"}`) : "—", "known planets, answers hidden"],
    ["STARS SEARCHED", num(m.stars_processed ?? 0, "status.json · metrics.stars_processed"), "survey starts after calibration"],
    ["NEW CANDIDATES", num(m.candidates_vetted ?? 0, "status.json · metrics.candidates_vetted"), "vetted, not yet announced"],
    ["CIRCULARS", num((st.circulars ?? []).length, "status.json · circulars"), "announcements issued"],
  ];
  return cells.map(([l, v, s]) => `<div class="cell"><div class="kicker">${l}</div><div class="big">${v}</div><div class="sub">${s}</div></div>`).join("");
}

export function renderNow(st: Status): string {
  const at = stepStates(st.phase1_step).indexOf("now");
  const started = st.now?.started ? new Date(st.now.started + "T00:00:00Z").toUTCString().slice(5, 16) : "—";
  return `<div class="kicker row"><span><i class="sq"></i>RIGHT NOW</span><span>updated <span data-ago="${esc(st.observed_at ?? "")}">${ago(st.observed_at)}</span><span class="cur">▌</span></span></div>
<p class="now-title">${esc(st.now?.title ?? "Status not reported.")}</p>
<p class="now-detail">${esc(st.now?.detail ?? "")}</p>
<div class="now-meta"><div><div class="kicker">STARTED</div>${esc(started)}</div><div><div class="kicker">STEP</div>${at >= 0 ? `${at + 1} of ${STEPS.length}` : "—"} · <a href="#progress">the plan</a></div></div>`;
}

export function renderSummary(st: Status): string {
  const rows = st.summary ?? [];
  if (!rows.length) return "";
  return `<div class="kicker">WHERE THINGS STAND · IN PLAIN WORDS</div><dl class="qa">${rows
    .map((r) => `<div><dt>${esc(r.q)}</dt><dd>${esc(r.a)}</dd></div>`)
    .join("")}</dl>`;
}

export function renderGate(st: Status, score: Score | null): string {
  const cands = st.metrics?.candidates_vetted ?? 0;
  const rows: Array<[boolean, string, string]> = [
    [!!score && score.recovered / score.total >= 0.9, "At least 90% of the known test planets found blind", score ? `${score.recovered}/${score.total}` : "—"],
    [!!st.gate?.curves_calibrated, "Detection rates measured on 500 calibration stars", ""],
    [cands >= 3, "At least 3 new vetted candidates, each with a predicted next transit", `${cands} of 3`],
    [!!st.gate?.phase2_plan_approved, "A Phase 2 plan with a measured cost per star, approved", ""],
  ];
  const met = rows.filter((r) => r[0]).length;
  return `<div class="kicker">PHASE 2 STARTS WHEN ALL FOUR HOLD (${met} OF 4)</div><ul class="gate">${rows
    .map(([ok, t, v]) => `<li class="${ok ? "ok" : ""}"><span class="box" aria-label="${ok ? "met" : "not yet"}">${ok ? "✓" : ""}</span><span>${esc(t)}${v ? ` <span class="v">${esc(v)}</span>` : ""}</span></li>`)
    .join("")}</ul>`;
}

// ---------- Blind-test grid ----------
const ORDER = { periodic: 0, paired_dips: 1, single_dip: 2, null: 3 } as const;
const LABEL = { periodic: "full orbit", paired_dips: "two dips", single_dip: "one dip", null: "missed" } as const;
const WHY = { periodic: "repeating signal matched the known period", paired_dips: "two dips at predicted times", single_dip: "one dip at the predicted time", null: "not found" } as const;

export function renderGrid(score: Score, bench: BenchPlanet[]): string {
  const info = new Map(bench.map((b) => [b.pl_name, b]));
  const key = (r: ScoreRow) => String(r.recovered_by) as keyof typeof ORDER;
  const rows = [...score.controls].sort((a, b) => ORDER[key(a)] - ORDER[key(b)] || b.transits_observed - a.transits_observed);
  const W = 620, x0 = 112, pitch = 7.6, rh = 15, top = 22, H = top + rh * rows.length + 8;
  const mono = `font-family="Courier Prime,monospace"`;
  const out = [
    `<svg viewBox="0 0 ${W} ${H}" width="100%" role="img" aria-label="Blind test: ${score.recovered} of ${score.total} known planets recovered. Each row is a planet; squares are transits inside the data, filled where a telescope observed it.">`,
    `<text x="${x0}" y="12" font-size="10" fill="#555" ${mono}>transits inside the data (■ observed  □ missed by the telescope)</text>`,
    `<text x="${W}" y="12" font-size="10" fill="#555" text-anchor="end" ${mono}>found as</text>`,
  ];
  rows.forEach((r, i) => {
    const y = top + i * rh, col = r.recovered ? "#111" : "#c2410c", b = info.get(r.pl_name);
    const sde = r.periodic_match ? `, SDE ${Math.round(r.periodic_match.sde)}` : "";
    const tip = `${r.pl_name}${b ? ` · ${b.pl_orbper_days.toFixed(1)}-day orbit · ${b.pl_rade_rearth.toFixed(1)}× Earth's size` : ""} · ${r.transits_observed} of ${r.transits_in_baseline} transits observed · ${WHY[key(r)]}${sde}`;
    const g = [`<g class="pr"><title>${esc(tip)}</title><rect class="bg" x="-4" y="${y - 1}" width="${W + 8}" height="${rh}"/><text x="0" y="${y + 9.5}" font-size="11.5" fill="${col}" font-family="STIX Two Text,serif">${esc(r.pl_name)}</text>`];
    for (let k = 0; k < r.transits_in_baseline; k++) {
      const x = x0 + k * pitch;
      g.push(k < r.transits_observed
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

export function fmtWhen(when: string): string {
  const d = new Date(when.length === 10 ? when + "T00:00:00Z" : when);
  if (Number.isNaN(d.getTime())) return when;
  const day = d.toUTCString().slice(5, 16);
  return when.length > 10 ? `${day} · ${d.toISOString().slice(11, 16)} UTC` : day;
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
  const total = live.stars_total ?? 0, done = live.stars_searched ?? 0;
  const pct = total ? Math.min(100, (done / total) * 100) : 0;
  const what = esc(live.run ?? "unnamed run");
  const unit = live.unit === "tests" ? "tests" : "stars";
  const one = unit === "tests" ? "test" : "star";
  if (live.state === "idle") return head("idle", "LIVE") + `<p class="live-line">No search running on our computer right now.</p>`;
  if (live.state === "running") {
    const pace = live.rate_per_hour
      ? `About ${Math.round(live.rate_per_hour)} ${unit} an hour${live.eta ? `, about ${duration(Date.parse(live.eta) - now)} to go` : ""}.`
      : "Measuring the pace…";
    return head("on", `LIVE · SEARCHING NOW · ${what}`)
      + `<p class="live-big"><b>${num(done.toLocaleString("en-US"), "src/live_feed.py → /live.json: receipts written so far")}</b> of ${total.toLocaleString("en-US")} ${unit === "tests" ? "tests done" : "stars searched"}</p>`
      + `<div class="meter" role="progressbar" aria-valuemin="0" aria-valuemax="${total}" aria-valuenow="${done}" aria-label="${unit === "tests" ? "Tests done" : "Stars searched"}"><i style="width:${pct.toFixed(1)}%"></i></div>`
      + `<p class="live-line">${pace} Last ${one} finished <span data-ago="${esc(live.updated_at ?? "")}">${ago(live.updated_at, now)}</span>.${live.failed ? ` ${live.failed} ${one}${live.failed > 1 ? "s" : ""} could not be read so far.` : ""}</p>`;
  }
  const how = live.state === "finished" ? "finished" : live.state === "halted" ? "was paused by an automatic safety check" : "stopped";
  return head("idle", "LIVE") + `<p class="live-line">No search running right now. The last one (${what}) ${how} <span data-ago="${esc(live.updated_at ?? "")}">${ago(live.updated_at, now)}</span>, at ${done.toLocaleString("en-US")} of ${total.toLocaleString("en-US")} ${unit}.</p>`;
}
