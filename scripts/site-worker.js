// The public site's Worker. Static files come from docs/ (assets); only /live.json runs
// this code (run_worker_first), returning what Homebox is searching right now, which
// src/live_feed.py stores in the LIVE KV namespace every 2 minutes.
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/live.json") {
      const body = (await env.LIVE.get("live")) ?? JSON.stringify({ state: "unknown" });
      return new Response(body, {
        headers: {
          "content-type": "application/json; charset=utf-8",
          "cache-control": "no-store",
          "access-control-allow-origin": "*",
          "x-content-type-options": "nosniff",
          "x-frame-options": "DENY",
          "referrer-policy": "strict-origin-when-cross-origin",
          "permissions-policy": "camera=(), microphone=(), geolocation=(), payment=(), usb=()",
        },
      });
    }
    return env.ASSETS.fetch(request);
  },
};
