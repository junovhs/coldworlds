import { wireAmbientRest } from "../lib/ambient-rest";
import {
  computeGates,
  escHtml,
  filterControls,
  filterShards,
  formatCountdown,
  formatUtcShort,
  normalizeOrbitRadius,
  parseResearchLedger,
  type ControlStar,
  type PredictionEntry,
  type ShardEntry,
  type StatusFeed,
} from "../lib/telemetry";

const RAW = "https://raw.githubusercontent.com/junovhs/coldworlds/main";

const byId = <T extends HTMLElement>(id: string): T => document.getElementById(id) as T;

async function fetchJson<T>(urls: string[]): Promise<T> {
  for (const url of urls) {
    try {
      const res = await fetch(url, { cache: "no-store" });
      if (res.ok) return (await res.json()) as T;
    } catch {}
  }
  throw new Error(`Unable to fetch ${urls[0]}`);
}

async function fetchText(urls: string[]): Promise<string> {
  for (const url of urls) {
    try {
      const res = await fetch(url, { cache: "no-store" });
      if (res.ok) return await res.text();
    } catch {}
  }
  throw new Error(`Unable to fetch ${urls[0]}`);
}

function setScaleBar(id: string, fraction: number): void {
  const el = document.getElementById(id);
  if (el) el.style.transform = `scaleX(${Math.min(1, Math.max(0, fraction))})`;
}

/* ── One-time static spectral starfield (zero 60fps full-viewport repaints) ── */
function initStaticStarfield(): void {
  const canvas = document.getElementById("cosmos-bg") as HTMLCanvasElement | null;
  if (!canvas) return;
  const ctx = canvas.getContext("2d");
  if (!ctx) return;
  const spectral = ["#cceeff", "#ffffff", "#fff2d6", "#ffd7a6", "#a8d8ff", "#d8c8ff"];

  const draw = () => {
    const w = (canvas.width = window.innerWidth);
    const h = (canvas.height = window.innerHeight);
    ctx.clearRect(0, 0, w, h);
    let seed = 42019;
    const rand = () => {
      seed = (seed * 1664525 + 1013904223) >>> 0;
      return seed / 0xffffffff;
    };
    const count = Math.min(240, Math.floor((w * h) / 7200));
    for (let i = 0; i < count; i += 1) {
      const x = rand() * w;
      const y = rand() * h;
      const r = rand() * 1.45 + 0.35;
      ctx.globalAlpha = 0.28 + rand() * 0.62;
      ctx.fillStyle = spectral[Math.floor(rand() * spectral.length)] ?? "#fff";
      ctx.beginPath();
      ctx.arc(x, y, r, 0, Math.PI * 2);
      ctx.fill();
    }
    ctx.globalAlpha = 1;
  };
  window.addEventListener("resize", draw, { passive: true });
  draw();
}

/* ── Interactive 20-Planet Orbital Transit Radar (100% GPU-Compositor SVG) ── */
function createOrrery() {
  const tracksEl = document.getElementById("orrery-tracks");
  const planetsEl = document.getElementById("orrery-planets");
  const inspectEl = document.getElementById("orrery-inspect");
  const dipEl = document.getElementById("scope-dip");
  if (!tracksEl || !planetsEl || !inspectEl) {
    return { setWorlds: (_worlds: ControlStar[]) => {} };
  }

  let built = false;

  const showWorld = (w: ControlStar, activeBtn?: HTMLElement | null) => {
    planetsEl.querySelectorAll(".planet-node.active").forEach((el) => el.classList.remove("active"));
    if (activeBtn) activeBtn.classList.add("active");
    inspectEl.innerHTML =
      `<b>${escHtml(w.pl_name)}</b>` +
      `P = ${Number(w.pl_orbper_days).toFixed(1)} d · R = ${Number(w.pl_rade_rearth).toFixed(2)} R⊕<br>` +
      `Dur = ${Number(w.pl_trandur_hr).toFixed(1)} hr · Tmag ${Number(w.tmag).toFixed(2)}<br>` +
      `Gaia DR4 RUWE ${Number(w.gaia_dr4_ruwe ?? 1).toFixed(3)}`;
    if (dipEl) {
      const approxPpm = Math.round(Math.pow(Math.max(1, w.pl_rade_rearth) / 11, 2) * 9500);
      dipEl.textContent = `${w.pl_name} · ~${approxPpm.toLocaleString()} PPM DIP`;
    }
  };

  return {
    setWorlds: (incoming: ControlStar[]) => {
      if (built || !incoming.length) return;
      built = true;

      // Render crisp vector orbit tracks in SVG coordinate space (center 240,150, maxR 132).
      tracksEl.innerHTML = incoming
        .map((p) => {
          const r = normalizeOrbitRadius(p.pl_orbper_days, 28, 130);
          return `<circle cx="240" cy="150" r="${r.toFixed(1)}" />`;
        })
        .join("");

      // Render compositor-rotated planet arms (pure CSS transform, 0ms main-thread JS).
      planetsEl.innerHTML = incoming
        .map((p, idx) => {
          const rPx = normalizeOrbitRadius(p.pl_orbper_days, 24, 118);
          const dur = (12 + Math.pow(Math.max(20, p.pl_orbper_days) / 35, 0.72) * 9).toFixed(1);
          const delay = (-(idx / Math.max(1, incoming.length)) * Number(dur)).toFixed(2);
          const sz = Math.min(11, Math.max(5.5, Math.sqrt(Math.max(1, p.pl_rade_rearth)) * 2.9)).toFixed(1);
          const cls = p.pl_rade_rearth >= 8 ? "planet-node giant" : "planet-node";
          return (
            `<div class="planet-arm" style="--dur:${dur}s;--delay:${delay}s">` +
            `<button type="button" class="${cls}" data-idx="${idx}" style="--r:${rPx.toFixed(1)}px;--sz:${sz}px" aria-label="${escHtml(p.pl_name)}"></button>` +
            `</div>`
          );
        })
        .join("");

      const onSelect = (e: Event) => {
        const btn = (e.target as HTMLElement).closest<HTMLButtonElement>(".planet-node");
        if (!btn) return;
        const w = incoming[Number(btn.dataset.idx)];
        if (w) showWorld(w, btn);
      };
      planetsEl.addEventListener("pointerover", onSelect);
      planetsEl.addEventListener("click", onSelect);

      const firstBtn = planetsEl.querySelector<HTMLButtonElement>(".planet-node");
      if (incoming[0]) showWorld(incoming[0], firstBtn);
    },
  };
}

export function bootObservatory(): void {
  initStaticStarfield();
  wireAmbientRest();
  const orrery = createOrrery();

  let allShards: ShardEntry[] = [];
  let activeMission = "ALL";
  let allControls: ControlStar[] = [];
  let secondsToSync = 60;

  const renderShards = () => {
    const filtered = filterShards(allShards, activeMission);
    byId("shard-matrix").innerHTML = filtered
      .map((s) => {
        const status = s.status || "pending";
        const color =
          status === "verified"
            ? "var(--emerald)"
            : status === "running"
              ? "var(--cyan)"
              : status === "failed"
                ? "var(--crimson)"
                : "var(--amber)";
        return (
          `<div class="shard-cell ${escHtml(status)}" title="${escHtml(s.id)}: ${escHtml(s.scope)}">` +
          `<span class="shard-cell-id">${escHtml(s.id)}</span>` +
          `<span class="shard-cell-meta">${escHtml(s.mission)} · ${(s.target_stars ?? 0).toLocaleString()}★</span>` +
          `<span class="shard-cell-meta" style="text-transform:uppercase;color:${color}">${escHtml(status)}</span>` +
          `</div>`
        );
      })
      .join("");

    byId("s-shards").innerHTML = filtered.length
      ? filtered
          .map(
            (s) =>
              `<tr>` +
              `<td><code>${escHtml(s.id)}</code></td>` +
              `<td>${escHtml(s.mission)}</td>` +
              `<td style="color:var(--muted)">${escHtml(s.scope)}</td>` +
              `<td class="num">${(s.target_stars ?? 0).toLocaleString()}</td>` +
              `<td>${s.receipt_sha256 ? `<span class="sha">${escHtml(s.receipt_sha256.slice(0, 12))}…</span>` : `<span style="color:var(--dim)">—</span>`}</td>` +
              `<td><span class="pill ${escHtml(s.status || "pending")}">${escHtml(s.status || "pending")}</span></td>` +
              `</tr>`,
          )
          .join("")
      : `<tr><td colspan="6" style="color:var(--muted)">No shards matching filter.</td></tr>`;
  };

  const renderControls = () => {
    const input = byId<HTMLInputElement>("ctrl-search");
    const rows = filterControls(allControls, input.value || "");
    byId("s-controls").innerHTML = rows.length
      ? rows
          .map((c) => {
            const rPct = Math.min(100, Math.round(((Number(c.pl_rade_rearth) || 0) / 14) * 100));
            const ruwe = Number(c.gaia_dr4_ruwe ?? 0);
            const ruweColor = ruwe > 1.4 ? "var(--amber)" : "var(--emerald)";
            return (
              `<tr>` +
              `<td><code>${escHtml(c.pl_name)}</code></td>` +
              `<td>${escHtml(c.disc_facility)}</td>` +
              `<td class="num">${Number(c.pl_orbper_days).toFixed(2)}</td>` +
              `<td><div class="rad-cell"><span>${Number(c.pl_rade_rearth).toFixed(2)}</span><span class="rad-track"><i style="width:${rPct}%"></i></span></div></td>` +
              `<td class="num">${Number(c.pl_trandur_hr).toFixed(1)} hr</td>` +
              `<td class="num">${Number(c.tmag).toFixed(2)}</td>` +
              `<td><span class="sha">${escHtml(c.gaia_dr4_source_id)}</span></td>` +
              `<td class="num" style="color:${ruweColor}">${ruwe.toFixed(3)}</td>` +
              `</tr>`
            );
          })
          .join("")
      : `<tr><td colspan="8" style="color:var(--muted)">No matching control stars.</td></tr>`;
  };

  byId("shard-filters").addEventListener("click", (e) => {
    const btn = (e.target as HTMLElement).closest<HTMLButtonElement>(".filter-btn");
    if (!btn) return;
    activeMission = btn.dataset.mission || "ALL";
    document.querySelectorAll("#shard-filters .filter-btn").forEach((b) => b.classList.toggle("active", b === btn));
    renderShards();
  });
  byId("ctrl-search").addEventListener("input", renderControls);

  const loadAll = async (manual = false) => {
    const btn = byId("sync-btn");
    if (manual) btn.classList.add("spinning");
    const bust = "?t=" + Math.floor(Date.now() / 15000);

    try {
      const st = await fetchJson<StatusFeed>(["status.json" + bust, RAW + "/docs/status.json" + bust]);
      const state = st.state || "idle";
      byId("s-state").className = `status-beacon ${state}`;
      byId("s-state-text").textContent = state.replace(/_/g, " ");
      byId("s-observed").textContent = formatUtcShort(st.observed_at);
      byId("s-agents").textContent = String(st.active_agents ?? 0);

      const feeds = st.data_feeds ?? {};
      byId("f-gaia").textContent = (feeds.gaia_dr4_tap || "live").replace(/_/g, " ");
      byId("f-nasa").textContent = (feeds.nasa_exoplanet_archive || "live").replace(/_/g, " ");
      byId("f-aws").textContent = (feeds.mast_aws_open_data || "live").replace(/_/g, " ");

      const m = st.metrics ?? {};
      const stars = m.stars_processed ?? 0;
      const shardsDone = m.shards_verified ?? 0;
      const shardsTotal = m.shards_total_phase1 ?? 10;
      const controls = m.controls_frozen ?? 20;
      const cands = m.candidates_vetted ?? 0;
      const preds = m.predictions_active ?? 0;
      const hits = m.predictions_confirmed ?? 0;

      byId("m-stars").textContent = stars.toLocaleString();
      byId("m-shards").textContent = `${shardsDone} / ${shardsTotal}`;
      byId("m-controls").textContent = controls.toLocaleString();
      byId("m-cands").textContent = cands.toLocaleString();
      byId("m-preds").textContent = preds.toLocaleString();
      byId("m-hits").textContent = hits.toLocaleString();

      setScaleBar("bar-stars", stars / 10000);
      setScaleBar("bar-shards", shardsDone / Math.max(1, shardsTotal));
      setScaleBar("bar-controls", 1);
      setScaleBar("bar-cands", cands / 10);
      setScaleBar("bar-preds", preds / 10);
      setScaleBar("bar-hits", hits > 0 ? 1 : 0);

      const gates = computeGates(st);
      if (gates.controlPct !== null) {
        setScaleBar("g-ctrl-bar", gates.controlPct / 100);
        const p = byId("g-ctrl-pill");
        p.textContent = `${gates.controlPct.toFixed(0)}%`;
        p.className = `pill ${gates.controlState}`;
      }
      setScaleBar("g-inj-bar", gates.injectionPct / 100);
      const injPill = byId("g-inj-pill");
      injPill.textContent = gates.injectionPct >= 100 ? "Calibrated" : `${gates.injectionPct}%`;
      injPill.className = `pill ${gates.injectionState}`;

      setScaleBar("g-cand-bar", gates.candidatePct / 100);
      const candPill = byId("g-cand-pill");
      candPill.textContent = `${gates.candidateCount} / 10`;
      candPill.className = `pill ${gates.candidateState}`;

      const plots = Array.isArray(st.plots) ? st.plots : [];
      const plotsSec = byId("plots-sec");
      if (plots.length) {
        plotsSec.style.display = "block";
        byId("plots-grid").innerHTML = plots
          .map(
            (pl) =>
              `<div class="panel plot-card"><h3>${escHtml(pl.title)}</h3><img src="${escHtml(pl.src)}" alt="${escHtml(pl.title)}" loading="lazy">${pl.caption ? `<p>${escHtml(pl.caption)}</p>` : ""}</div>`,
          )
          .join("");
      } else {
        plotsSec.style.display = "none";
      }

      const results = st.results ?? [];
      byId("s-results").innerHTML = results.length
        ? results
            .map(
              (r) =>
                `<li class="feed-item"><div class="feed-item-head"><a class="feed-item-title" href="${escHtml(r.href || "#")}" target="_blank" rel="noopener">${escHtml(r.title)}</a><span class="feed-item-time">${escHtml(formatUtcShort(r.at))}</span></div><p>${escHtml(r.detail)}</p></li>`,
            )
            .join("")
        : `<li class="feed-item"><p>No checkpoints published yet.</p></li>`;

      const works = st.workstreams ?? [];
      byId("s-work").innerHTML = works.length
        ? works
            .map(
              (w) =>
                `<li class="feed-item"><div class="feed-item-head"><span class="feed-item-title">${escHtml(w.title)}</span><span class="pill ${escHtml(w.state)}">${escHtml(w.state)}</span></div><p>${escHtml(w.detail)}</p></li>`,
            )
            .join("")
        : `<li class="feed-item"><p>No active workstreams listed.</p></li>`;
    } catch {
      byId("s-state-text").textContent = "FEED OFFLINE";
      byId("s-state").className = "status-beacon blocked";
    }

    try {
      const man = await fetchJson<{ detector_version?: string; shards?: ShardEntry[] }>([
        "../shards/manifest.json" + bust,
        RAW + "/shards/manifest.json" + bust,
      ]);
      if (man.detector_version) byId("s-detector").textContent = man.detector_version;
      allShards = man.shards ?? [];
      renderShards();
    } catch {}

    try {
      const sc = await fetchJson<{ summary?: Record<string, number> }>([
        "../predictions/scoreboard.json" + bust,
        RAW + "/predictions/scoreboard.json" + bust,
      ]);
      const s = sc.summary ?? {};
      byId("sc-total").textContent = String(s.total_scored ?? 0);
      byId("sc-hits").textContent = String(s.confirmed_hits ?? 0);
      byId("sc-alias").textContent = String(s.aliases_ruled_out ?? 0);
      byId("sc-pending").textContent = String(s.pending ?? 0);
    } catch {}

    try {
      const pr = await fetchJson<{ predictions?: PredictionEntry[] }>([
        "../predictions/active.json" + bust,
        RAW + "/predictions/active.json" + bust,
      ]);
      const rows = pr.predictions ?? [];
      byId("s-preds").innerHTML = rows.length
        ? rows
            .map(
              (p) =>
                `<tr>` +
                `<td><code>${escHtml(p.target_id)}</code></td>` +
                `<td>${escHtml(p.missions)}</td>` +
                `<td class="num">${escHtml(p.periods_days)}</td>` +
                `<td class="num">${escHtml(formatUtcShort(p.next_transit_utc))}</td>` +
                `<td class="num" style="color:var(--cyan)">${escHtml(formatCountdown(p.next_transit_utc))}</td>` +
                `<td>${escHtml(p.gaia_dr4_note || "—")}</td>` +
                `<td><span class="pill ${escHtml((p.status || "pending").toLowerCase().replace(/\s+/g, "_"))}">${escHtml(p.status || "pending")}</span></td>` +
                `</tr>`,
            )
            .join("")
        : `<tr><td colspan="7" style="color:var(--muted)">No active predictions yet — Phase 1 control bench (<code>P1-CTRL-01</code>) runs first.</td></tr>`;
    } catch {}

    try {
      const ctrl = await fetchJson<{ controls?: ControlStar[] }>([
        "../controls/benchmark_v1.json" + bust,
        RAW + "/controls/benchmark_v1.json" + bust,
      ]);
      allControls = ctrl.controls ?? [];
      orrery.setWorlds(allControls);
      renderControls();
    } catch {}

    try {
      const md = await fetchText(["../RESEARCH_LEDGER.md" + bust, RAW + "/RESEARCH_LEDGER.md" + bust]);
      const sections = parseResearchLedger(md);
      byId("s-ledger").innerHTML = sections.length
        ? sections
            .map(
              (sec) =>
                `<div class="ledger-entry"><h3>${escHtml(sec.heading)}</h3><ul>${sec.items
                  .map((item) => `<li>${escHtml(item).replace(/`([^`]+)`/g, "<code>$1</code>")}</li>`)
                  .join("")}</ul></div>`,
            )
            .join("")
        : `<p style="color:var(--muted);margin:0;">No ledger entries yet.</p>`;
    } catch {}

    if (manual) window.setTimeout(() => btn.classList.remove("spinning"), 550);
  };

  byId("sync-btn").addEventListener("click", () => {
    secondsToSync = 60;
    void loadAll(true);
  });

  const tickClock = () => {
    byId("utc-clock").textContent = "UTC " + new Date().toISOString().slice(11, 19);
    secondsToSync -= 1;
    if (secondsToSync <= 0) {
      secondsToSync = 60;
      void loadAll();
    }
    byId("sync-countdown").textContent = `${secondsToSync}s`;
  };
  byId("utc-clock").textContent = "UTC " + new Date().toISOString().slice(11, 19);
  window.setInterval(tickClock, 1000);

  void loadAll();
}
