/**
 * Adapted from sibling repo `noceremony/tools/perf/pixels.mjs`:
 * Pixel-scaling, idle-rest, animation-bisect, and layer-width gates.
 */
import { chromium } from "playwright";
import { setTimeout as wait } from "node:timers/promises";
import { startDocsServer } from "./serve-docs.mjs";

const PORT = 4181;
const SIZES = [
  { width: 3072, height: 1728, dpr: 1.25, label: "3072x1728@1.25" },
  { width: 800, height: 450, dpr: 1, label: "800x450@1" },
];
const IDLE_ALLOW = 8;
const SCALE_MAX = 1.3;
const SCALE_FLOOR = 1;
const BISECT_MAIN = 30;
const TRACE_CATEGORIES = [
  "toplevel",
  "devtools.timeline",
  "disabled-by-default-devtools.timeline",
  "disabled-by-default-devtools.timeline.frame",
  "cc",
  "viz",
  "gpu",
  "benchmark",
].join(",");
const PIXEL_THREADS = ["Compositor", "VizCompositorThread", "CrGpuMain"];

function analyse(events, ms) {
  const threads = new Map();
  for (const e of events) {
    if (e.name === "thread_name") threads.set(`${e.pid}:${e.tid}`, e.args.name.replace(/\d+$/, ""));
  }
  const spans = new Map();
  for (const e of events) {
    if (e.ph !== "X" || !e.dur) continue;
    const key = `${e.pid}:${e.tid}`;
    if (!spans.has(key)) spans.set(key, []);
    spans.get(key).push([e.ts, e.ts + e.dur]);
  }
  const busy = {};
  for (const [key, list] of spans) {
    list.sort((a, b) => a[0] - b[0]);
    let merged = 0;
    let [from, to] = list[0];
    for (let i = 1; i < list.length; i += 1) {
      if (list[i][0] <= to) to = Math.max(to, list[i][1]);
      else {
        merged += to - from;
        [from, to] = list[i];
      }
    }
    merged += to - from;
    const name = threads.get(key) || key;
    busy[name] = (busy[name] ?? 0) + (merged / 1000 / ms) * 100;
  }
  const mainFrames = events.filter((e) => e.name === "BeginMainFrame" && e.ph === "I").length;
  const draws = events.filter((e) => e.name === "DrawAndSwap" && e.ph === "X").length;
  return { busy, mainFrames, draws };
}

async function record(client, run) {
  const chunks = [];
  const onData = ({ value }) => chunks.push(...value);
  client.on("Tracing.dataCollected", onData);
  await client.send("Tracing.start", { categories: TRACE_CATEGORIES, transferMode: "ReportEvents" });
  const began = Date.now();
  await run();
  const ms = Date.now() - began;
  const done = new Promise((resolve) => client.once("Tracing.tracingComplete", resolve));
  await client.send("Tracing.end");
  await done;
  client.off("Tracing.dataCollected", onData);
  return analyse(chunks, ms);
}

async function checkLayers(page, client) {
  await client.send("DOM.getDocument");
  await client.send("LayerTree.enable");
  let tree = [];
  const onChange = (e) => {
    if (e.layers) tree = e.layers;
  };
  client.on("LayerTree.layerTreeDidChange", onChange);
  await wait(700);
  client.off("LayerTree.layerTreeDidChange", onChange);
  await client.send("LayerTree.disable");

  const doc = await page.evaluate(() => ({
    scrollWidth: document.documentElement.scrollWidth,
    clientWidth: document.documentElement.clientWidth,
  }));
  const drawing = tree.filter((l) => l.drawsContent);
  let root = null;
  for (const l of drawing) {
    if (!l.backendNodeId) continue;
    try {
      const { node } = await client.send("DOM.describeNode", { backendNodeId: l.backendNodeId });
      if (node.nodeName.toLowerCase() === "#document") root = l;
    } catch {}
  }
  const unit = root ? root.width / doc.scrollWidth : 1;
  const wide = [];
  if (doc.scrollWidth > doc.clientWidth + 1) {
    wide.push(`horizontal scroll: scrollWidth ${doc.scrollWidth} > clientWidth ${doc.clientWidth}`);
  }
  for (const l of drawing) {
    if (l === root || l.width / unit <= doc.clientWidth + 2) continue;
    wide.push(`layer ${Math.round(l.width / unit)}x${Math.round(l.height / unit)} > viewport ${doc.clientWidth}`);
  }
  return { wide };
}

async function bisect(page, client) {
  await client.send("Performance.enable");
  const recalcs = async () =>
    (await client.send("Performance.getMetrics")).metrics.find((m) => m.name === "RecalcStyleCount")?.value ?? 0;
  const names = await page.evaluate(() => {
    const anims = document.getAnimations();
    window.__pxAnims = anims;
    return anims.map((a) => {
      const target = a.effect?.target;
      const cls = (target?.getAttribute?.("class") ?? "").split(/\s+/).filter(Boolean).slice(0, 2).join(".");
      return `${a.animationName ?? a.constructor.name} on ${target?.tagName?.toLowerCase() ?? "?"}${cls ? "." + cls : ""}`;
    });
  });
  await page.evaluate(() => window.__pxAnims.forEach((a) => a.pause()));
  await wait(400);
  const r0 = await recalcs();
  await wait(1200);
  const baseline = (await recalcs()) - r0;
  const rows = [];
  for (let i = 0; i < names.length; i += 1) {
    await page.evaluate((idx) => {
      window.dispatchEvent(new Event("pointermove"));
      window.__pxAnims[idx].play();
    }, i);
    await wait(250);
    const a = await recalcs();
    await wait(1200);
    const delta = (await recalcs()) - a - baseline;
    await page.evaluate((idx) => window.__pxAnims[idx].pause(), i);
    rows.push({ animation: names[i], recalcsPer1200ms: delta, thread: delta > BISECT_MAIN ? "MAIN" : "compositor" });
  }
  await page.evaluate(() => window.__pxAnims.forEach((a) => a.play()));
  await client.send("Performance.disable");
  return { rows };
}

export async function main() {
  const server = await startDocsServer(PORT);
  const executablePath = process.env.CHROME_PATH || "/usr/bin/google-chrome";
  const browser = await chromium.launch({
    executablePath,
    args: ["--headless=new"],
  });
  try {
    const results = [];
    for (const size of SIZES) {
      const context = await browser.newContext({ viewport: { width: size.width, height: size.height }, deviceScaleFactor: size.dpr });
      const page = await context.newPage();
      await page.goto(`http://127.0.0.1:${PORT}/coldworlds/`, { waitUntil: "networkidle" });
      await page.waitForSelector(".shard-cell");
      await page.evaluate(() => document.fonts.ready);
      await page.mouse.move(2, 2);
      // Wait >4s so ambient-rest.ts parks ambient motion before measuring idle.
      await wait(5000);
      const client = await context.newCDPSession(page);
      const layerTree = await checkLayers(page, client);
      const idle = await record(client, () => wait(4000));
      const scroll = await record(client, async () => {
        for (let i = 0; i < 30; i += 1) {
          await page.mouse.wheel(0, i < 15 ? 80 : -80);
          await wait(33);
        }
      });
      await page.evaluate(() => window.scrollTo(0, 0));
      const bi = await bisect(page, client);
      results.push({ size: size.label, layerTree, idle, scroll, bisect: bi });
      await context.close();
    }

    const failures = [];
    for (const r of results) {
      if (r.idle.mainFrames > IDLE_ALLOW) failures.push(`${r.size} idle: ${r.idle.mainFrames} BeginMainFrames > ${IDLE_ALLOW}`);
      if (r.idle.draws > IDLE_ALLOW) failures.push(`${r.size} idle: ${r.idle.draws} DrawAndSwaps > ${IDLE_ALLOW}`);
      for (const row of r.bisect.rows) {
        if (row.thread === "MAIN") failures.push(`${r.size} MAIN animation: ${row.animation} (${row.recalcsPer1200ms} recalcs/1.2s)`);
      }
      for (const w of r.layerTree.wide) failures.push(`${r.size} wide layer: ${w}`);
      console.log(
        `[${r.size}] idle mainFrames=${r.idle.mainFrames} draws=${r.idle.draws} anims=${r.bisect.rows.length} (main=${r.bisect.rows.filter((x) => x.thread === "MAIN").length}) wide=${r.layerTree.wide.length}`,
      );
    }

    if (results.length === 2) {
      const pixelSum = (m) => PIXEL_THREADS.reduce((acc, t) => acc + (m.busy[t] ?? 0), 0);
      const big = Math.max(SCALE_FLOOR, pixelSum(results[0].idle));
      const small = Math.max(SCALE_FLOOR, pixelSum(results[1].idle));
      const ratio = big / small;
      console.log(`idle pixel scaling (${results[0].size} / ${results[1].size}): ${ratio.toFixed(2)}x (max ${SCALE_MAX}x)`);
      if (ratio > SCALE_MAX) failures.push(`idle pixel scaling ${ratio.toFixed(2)}x > ${SCALE_MAX}x`);
    }

    if (failures.length) {
      console.error("PIXELS FAILURES:\n - " + failures.join("\n - "));
      return 1;
    }
    console.log("PIXELS GATES: ALL PASSED");
    return 0;
  } finally {
    await browser.close();
    server.close();
  }
}

if (import.meta.url === `file://${process.argv[1]}`) {
  process.exit(await main());
}
