/**
 * Adapted from sibling repo `noceremony/tools/perf/stress.mjs`:
 * Worst-case 8K (7680x4320) main-thread frame budget harness.
 *
 * Gates:
 *   p95 slot   <= 8ms
 *   p99 slot   <= 16.7ms
 *   slots over 16.7ms <= 2%
 *   no long task (> 50ms)
 *   zero page errors
 */
import { chromium } from "playwright";
import { setTimeout as wait } from "node:timers/promises";
import { startDocsServer } from "./serve-docs.mjs";

if (process.argv.includes("--pixels")) {
  const { main } = await import("./pixels.mjs");
  process.exit(await main());
}

const arg = (name, fallback) => {
  const at = process.argv.indexOf(`--${name}`);
  return at > 0 ? process.argv[at + 1] : fallback;
};
const WIDTH = Number(arg("width", 7680));
const HEIGHT = Number(arg("height", 4320));
const DPR = Number(arg("dpr", 1));
const PORT = Number(arg("port", 4179));
const BUDGET_MS = Number(arg("budget", 8));
const FRAME_MS = 1000 / 60;
const LONG_TASK_MS = 50;

function analyse(events, windowInfo) {
  const main = events.find((e) => e.name === "thread_name" && e.args?.name === "CrRendererMain");
  const pid = main?.pid;
  const tid = main?.tid;
  const onMain = events.filter((e) => e.pid === pid && e.tid === tid && e.ph === "X" && e.dur);
  const kinds = {
    script: ["FunctionCall", "EvaluateScript", "TimerFire", "FireAnimationFrame", "EventDispatch", "RunMicrotasks", "V8.Execute"],
    style: ["UpdateLayoutTree", "RecalculateStyles"],
    layout: ["Layout"],
    paint: ["Paint", "PaintImage", "PrePaint", "Layerize", "UpdateLayer", "CompositeLayers"],
  };
  const totals = { script: 0, style: 0, layout: 0, paint: 0 };
  for (const [kind, names] of Object.entries(kinds)) {
    for (const e of onMain) if (names.includes(e.name)) totals[kind] += e.dur / 1000;
  }
  const WORK = new Set([
    ...kinds.script,
    ...kinds.style,
    ...kinds.layout,
    ...kinds.paint,
    "ParseHTML",
    "ParseAuthorStyleSheet",
    "HitTest",
    "Decode Image",
    "Decode LazyPixelRef",
    "MajorGC",
    "MinorGC",
    "V8.GCScavenger",
    "V8.GCFinalizeMC",
    "BlinkGC.AtomicPhase",
  ]);
  const work = onMain.filter((e) => WORK.has(e.name)).sort((a, b) => a.ts - b.ts);
  const spans = [];
  for (const e of work) {
    const end = e.ts + e.dur;
    const last = spans.at(-1);
    if (last && e.ts <= last.end) last.end = Math.max(last.end, end);
    else spans.push({ ts: e.ts, end });
  }
  const tasks = spans.map((span) => ({ ts: span.ts, dur: span.end - span.ts }));
  const start = tasks.reduce((low, e) => Math.min(low, e.ts), windowInfo.start);
  const slots = new Float64Array(Math.max(1, Math.ceil(windowInfo.ms / FRAME_MS)));
  for (const e of tasks) {
    let from = (e.ts - start) / 1000;
    const to = from + e.dur / 1000;
    while (from < to) {
      let index = Math.floor(from / FRAME_MS);
      if ((index + 1) * FRAME_MS <= from) index += 1;
      if (index >= slots.length) break;
      const edge = Math.min(to, (index + 1) * FRAME_MS);
      slots[index] += edge - from;
      from = edge;
    }
  }
  const sorted = [...slots].sort((a, b) => a - b);
  const at = (q) => sorted[Math.min(sorted.length - 1, Math.floor(sorted.length * q))];
  return {
    totals,
    slots: slots.length,
    p50: at(0.5),
    p95: at(0.95),
    p99: at(0.99),
    max: sorted[sorted.length - 1],
    overFrame: sorted.filter((v) => v > FRAME_MS).length,
    longTasks: tasks.filter((e) => e.dur / 1000 > LONG_TASK_MS).length,
    worstTask: tasks.reduce((high, e) => Math.max(high, e.dur / 1000), 0),
  };
}

async function trace(client, label, run, seconds) {
  const chunks = [];
  const onData = ({ value }) => chunks.push(...value);
  client.on("Tracing.dataCollected", onData);
  await client.send("Tracing.start", {
    categories: "devtools.timeline,disabled-by-default-devtools.timeline,toplevel,blink",
    transferMode: "ReportEvents",
  });
  const began = Date.now();
  await run();
  const left = seconds * 1000 - (Date.now() - began);
  if (left > 0) await wait(left);
  const ms = Date.now() - began;
  const done = new Promise((resolve) => client.once("Tracing.tracingComplete", resolve));
  await client.send("Tracing.end");
  await done;
  client.off("Tracing.dataCollected", onData);

  const r = analyse(chunks, { start: Infinity, ms: Math.max(ms, seconds * 1000) });
  const round = (v) => +v.toFixed(1);
  const failures = [];
  if (r.p95 > BUDGET_MS) failures.push(`p95 slot ${round(r.p95)}ms > ${BUDGET_MS}ms`);
  if (r.p99 > FRAME_MS) failures.push(`p99 slot ${round(r.p99)}ms > ${round(FRAME_MS)}ms`);
  if (r.overFrame > r.slots * 0.02) failures.push(`${r.overFrame}/${r.slots} slots over a frame`);
  if (r.longTasks) failures.push(`${r.longTasks} long task(s) > ${LONG_TASK_MS}ms`);
  return {
    label,
    pass: failures.length === 0,
    failures,
    p50: round(r.p50),
    p95: round(r.p95),
    p99: round(r.p99),
    worstTaskMs: round(r.worstTask),
    overFrame: `${r.overFrame}/${r.slots}`,
  };
}

const server = await startDocsServer(PORT);
const executablePath = process.env.CHROME_PATH || "/usr/bin/google-chrome";
const browser = await chromium.launch({
  executablePath,
  args: ["--disable-gpu-vsync", "--enable-gpu-rasterization"],
});

const pageErrors = [];
try {
  const context = await browser.newContext({ viewport: { width: WIDTH, height: HEIGHT }, deviceScaleFactor: DPR });
  const page = await context.newPage();
  page.on("pageerror", (error) => pageErrors.push(error.message));
  await page.goto(`http://127.0.0.1:${PORT}/coldworlds/`, { waitUntil: "networkidle" });
  await page.waitForSelector(".shard-cell");
  await page.evaluate(() => document.fonts.ready);
  await wait(800);

  const client = await context.newCDPSession(page);
  const results = [];

  results.push(await trace(client, "active-orrery", () => wait(2500), 2.5));
  results.push(
    await trace(
      client,
      "hover-orrery",
      async () => {
        const box = await page.locator("#orrery-viewport").boundingBox();
        if (box) {
          for (let i = 0; i < 60; i += 1) {
            await page.mouse.move(box.x + (box.width * (i % 30)) / 30, box.y + box.height * 0.5);
            await wait(16);
          }
        }
      },
      1.5,
    ),
  );
  results.push(
    await trace(
      client,
      "filter-and-search",
      async () => {
        await page.click('#shard-filters button[data-mission="Kepler"]');
        await wait(120);
        await page.click('#shard-filters button[data-mission="TESS"]');
        await wait(120);
        await page.click('#shard-filters button[data-mission="ALL"]');
        await page.fill("#ctrl-search", "KOI");
        await wait(120);
        await page.fill("#ctrl-search", "");
      },
      1.2,
    ),
  );
  results.push(
    await trace(
      client,
      "scroll",
      async () => {
        for (let i = 0; i < 24; i += 1) {
          await page.mouse.wheel(0, i < 12 ? 220 : -220);
          await wait(33);
        }
      },
      1.2,
    ),
  );

  let ok = pageErrors.length === 0;
  for (const r of results) {
    console.log(
      `${r.pass ? "PASS" : "FAIL"}  ${r.label.padEnd(20)} p50=${r.p50}ms  p95=${r.p95}ms  p99=${r.p99}ms  worst=${r.worstTaskMs}ms  over16=${r.overFrame}` +
        (r.failures.length ? `  [${r.failures.join("; ")}]` : ""),
    );
    if (!r.pass) ok = false;
  }
  if (pageErrors.length) {
    console.error("Page errors:", pageErrors);
  }
  await context.close();
  process.exitCode = ok ? 0 : 1;
} finally {
  await browser.close();
  server.close();
}
