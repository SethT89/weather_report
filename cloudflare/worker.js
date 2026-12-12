// Sofia's weather card Worker.
// Hands the card to the Feather, but only when it sends the secret key.
//
//   GET  /status.json   which day the current card is for, when it was built
//   GET  /card.pwg      the card, ready for the printer
//   GET  /card.png      a picture of the card (open on a phone: /card.png?key=YOUR_KEY)
//   POST /build         start a new build on GitHub right now (needs GITHUB_TOKEN)
//
// Timer: the Worker's Cron Triggers start the scheduled builds on time (GitHub's own
// schedule can run late or skip). Set them in Worker -> Settings -> Trigger events (UTC):
//   30 10,11 * * *     ~5:30 AM Central (winter and summer)
//   0 11,12 * * *      ~6:00 AM backup
//   0 21,22 * * *      ~4:00 PM (tomorrow's card)
// The build itself skips the times that aren't a build time in Arlington right now.
//
// Settings in Cloudflare (Worker → Settings):
//   Binding  CARDS         → KV namespace "weather-card"
//   Secret   FEATHER_KEY   → the Feather's key (same value as in its settings.toml)
//   Secret   GITHUB_TOKEN  → GitHub token allowed to start the build workflow
//                           (fine-grained, repo weather_report, Actions: read and write)

const FILES = {
  "/status.json": "application/json",
  "/card.pwg": "image/pwg-raster",
  "/card.png": "image/png",
};

const GITHUB_BUILD =
  "https://api.github.com/repos/SethT89/weather_report/actions/workflows/build.yml/dispatches";

async function startBuild(env, scheduled) {
  return fetch(GITHUB_BUILD, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${env.GITHUB_TOKEN}`,
      Accept: "application/vnd.github+json",
      "X-GitHub-Api-Version": "2022-11-28",
      "User-Agent": "weather-card-worker",
    },
    body: JSON.stringify({
      ref: "main",
      inputs: { target: "auto", scheduled: scheduled ? "true" : "false" },
    }),
  });
}

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const key = request.headers.get("X-Feather-Key") || url.searchParams.get("key");
    if (!env.FEATHER_KEY || key !== env.FEATHER_KEY) {
      return new Response("Not allowed", { status: 403 });
    }

    if (request.method === "GET" && FILES[url.pathname]) {
      const file = await env.CARDS.get(url.pathname.slice(1), { type: "arrayBuffer" });
      if (file === null) {
        return new Response("No card yet", { status: 404 });
      }
      return new Response(file, {
        headers: { "Content-Type": FILES[url.pathname], "Cache-Control": "no-store" },
      });
    }

    if (request.method === "POST" && url.pathname === "/build") {
      if (!env.GITHUB_TOKEN) {
        return new Response("Build button isn't set up yet", { status: 501 });
      }
      const reply = await startBuild(env, false);
      return reply.ok
        ? new Response("Build started", { status: 202 })
        : new Response(`GitHub said ${reply.status}`, { status: 502 });
    }

    return new Response("Not found", { status: 404 });
  },

  // Runs on the Cron Triggers (the timer).
  async scheduled(event, env, ctx) {
    if (env.GITHUB_TOKEN) {
      ctx.waitUntil(startBuild(env, true));
    }
  },
};
