// Sofia's weather card Worker.
// Hands the card to the Feather, but only when it sends the secret key.
//
//   GET  /status.json   which day the current card is for, when it was built
//   GET  /card.pwg      the card, ready for the printer
//   GET  /card.png      a picture of the card (open on a phone: /card.png?key=YOUR_KEY)
//   POST /build         start a new build on GitHub right now (needs GITHUB_TOKEN)
//
// Settings in Cloudflare (Worker → Settings):
//   Binding  CARDS         → KV namespace "weather-card"
//   Secret   FEATHER_KEY   → the Feather's key (same value as in its settings.toml)
//   Secret   GITHUB_TOKEN  → (optional) GitHub token allowed to start the build workflow

const FILES = {
  "/status.json": "application/json",
  "/card.pwg": "image/pwg-raster",
  "/card.png": "image/png",
};

const GITHUB_BUILD =
  "https://api.github.com/repos/SethT89/weather_report/actions/workflows/build.yml/dispatches";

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
      const reply = await fetch(GITHUB_BUILD, {
        method: "POST",
        headers: {
          Authorization: `Bearer ${env.GITHUB_TOKEN}`,
          Accept: "application/vnd.github+json",
          "X-GitHub-Api-Version": "2022-11-28",
          "User-Agent": "weather-card-worker",
        },
        body: JSON.stringify({ ref: "main", inputs: { target: "auto" } }),
      });
      return reply.ok
        ? new Response("Build started", { status: 202 })
        : new Response(`GitHub said ${reply.status}`, { status: 502 });
    }

    return new Response("Not found", { status: 404 });
  },
};
