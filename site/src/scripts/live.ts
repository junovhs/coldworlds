// Browser side: re-reads the project's records after load and every few minutes, so an
// open page never drifts from origin/main. Same views as the build (lib/view.ts).
import type { BenchPlanet, Live, Score, Status } from "../lib/view";
import { RAW, ago, parseLedger, renderCounters, renderGrid, renderLaunch, renderLedgerFull, renderLedgerList, renderResearchFigures, renderLive, renderNow, renderRoad } from "../lib/view";

const REFRESH_MS = 3 * 60 * 1000;
const LIVE_MS = 30 * 1000;   // the feed itself changes at most every 2 minutes

async function getText(urls: string[]): Promise<string | null> {
  for (const url of urls) {
    try {
      const res = await fetch(`${url}?t=${Date.now()}`, { cache: "no-store" });
      if (res.ok) return await res.text();
    } catch { /* try the next source */ }
  }
  return null;
}
const getJson = async <T>(urls: string[]) => { const t = await getText(urls); try { return t ? (JSON.parse(t) as T) : null; } catch { return null; } };

const set = (id: string, html: string) => { const el = document.getElementById(id); if (el && el.innerHTML !== html) el.innerHTML = html; };

function tickAgo() {
  document.querySelectorAll<HTMLElement>("[data-ago]").forEach((el) => { el.textContent = ago(el.dataset.ago); });
}

/** Explanatory figures animate once when they scroll into view (final state shown at once with reduced motion). */
function wireAnimations() {
  const els = document.querySelectorAll<HTMLElement>("[data-anim]");
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reduce || !("IntersectionObserver" in window)) { els.forEach((el) => el.classList.add("in")); return; }
  const io = new IntersectionObserver((entries) => {
    for (const e of entries) if (e.isIntersecting) { e.target.classList.add("in"); io.unobserve(e.target); }
  }, { threshold: 0.35 });
  els.forEach((el) => io.observe(el));
  document.querySelectorAll<HTMLButtonElement>(".replay").forEach((b) => b.addEventListener("click", () => {
    const fig = b.closest("[data-anim]");
    if (!fig) return;
    fig.classList.remove("in");
    void (fig as HTMLElement).offsetWidth;   // restart the CSS animations
    fig.classList.add("in");
  }));
}

export function boot() {
  const build = JSON.parse(document.getElementById("build-data")?.textContent ?? "{}") as { bench: BenchPlanet[]; scorePath: string | null };
  wireAnimations();
  async function refresh() {
    // GitHub main first (the newest commit), then the copy this deploy shipped.
    const st = await getJson<Status>([`${RAW}/docs/status.json`, "/status.json"]);
    // A feed missing the site's fields (an older commit) never overwrites what the build rendered.
    if (st && st.now && st.bench) {
      const scorePath = st.bench?.score ?? build.scorePath;
      const score = scorePath ? await getJson<Score>([`${RAW}/docs/${scorePath}`, `/${scorePath}`]) : null;
      set("now", renderNow(st));
      set("road", renderRoad(st));
      set("launch", renderLaunch(st));
      set("counters", renderCounters(st, score));
      if (score) set("grid", renderGrid(score, build.bench));
    }
    const md = await getText([`${RAW}/RESEARCH_LEDGER.md`]);
    if (md) set("ledger", renderLedgerList(parseLedger(md), 5));
  }
  // What Homebox is searching right now: served by the site's Worker from Cloudflare KV.
  async function refreshLive() {
    const live = await getJson<Live>(["/live.json"]);
    const el = document.getElementById("live");
    if (!el) return;
    const html = renderLive(live);
    if (el.innerHTML !== html) el.innerHTML = html;
    el.hidden = !html;
  }
  refresh();
  refreshLive();
  setInterval(() => { if (!document.hidden) refresh(); }, REFRESH_MS);
  setInterval(() => { if (!document.hidden) refreshLive(); }, LIVE_MS);
  document.addEventListener("visibilitychange", () => { if (!document.hidden) refreshLive(); });
  setInterval(tickAgo, 30_000);
}

export function bootNotebook() {
  async function refresh() {
    const [md, status] = await Promise.all([
      getText([`${RAW}/RESEARCH_LEDGER.md`]),
      getJson<Status>([`${RAW}/docs/status.json`, "/status.json"]),
    ]);
    if (md) set("ledger-full", renderLedgerFull(parseLedger(md)));
    if (Array.isArray(status?.plots)) set("research-figures", renderResearchFigures(status.plots));
  }
  refresh();
  setInterval(() => { if (!document.hidden) refresh(); }, REFRESH_MS);
}
