import http from "node:http";
import { pathToFileURL } from "node:url";

const WP = "https://karanime.com/wp-json/wp/v2";
const UA = "Mozilla/5.0 (animehub-api; +https://github.com/ImKhinne/animehub-api)";
const FIELDS = "id,type,slug,title,link,meta_box";

const STATUS = { ongoing: "2872", completed: "2883" };
const TYPE = { tv: "2900", movie: "2916" };

export const DEFAULT_PORT = Number(process.env.PORT) || 3000;
export const CACHE_TTL = 300;

const cache = new Map();

export class UpstreamError extends Error {}

async function wpGet(path, params = {}) {
  const url = new URL(`${WP}/${path}`);
  for (const [k, v] of Object.entries(params)) url.searchParams.set(k, String(v));

  const now = Date.now();
  const hit = cache.get(url.href);
  if (hit && hit.expires > now) return hit.value;

  let res;
  try {
    res = await fetch(url, { headers: { "User-Agent": UA }, signal: AbortSignal.timeout(30_000) });
  } catch (err) {
    throw new UpstreamError(err?.message || String(err));
  }
  if (!res.ok) throw new UpstreamError(`HTTP Error ${res.status}: ${res.statusText}`);
  const data = await res.json();
  const total = Number.parseInt(res.headers.get("x-wp-total") || "0", 10) || 0;
  const value = [data, total];
  cache.set(url.href, { expires: now + CACHE_TTL * 1000, value });
  return value;
}

export function extractStreams(metaBox = {}) {
  const streams = [];
  for (const [i, g] of (metaBox?.ab_cdngroup || []).entries()) {
    const link = g?.ab_linkcdn;
    if (!link) continue;
    const ext = link.split("?")[0].split(".").pop().toLowerCase();
    streams.push({
      number: g.ab_namaep || String(i + 1),
      url: link,
      format: ["mp4", "m3u8", "webm"].includes(ext) ? ext : "mp4",
    });
  }
  return streams;
}

export function extractEmbeds(metaBox = {}) {
  return (metaBox?.ab_embedgroup || [])
    .filter((g) => g?.ab_embed)
    .map((g) => ({
      host: g.ab_hostname ?? null,
      embed: g.ab_embed,
      url: g.ab_embed.match(/(?:src|link)="([^"]+)"/)?.[1] ?? null,
    }));
}

export function shapeSeries(a) {
  const mb = a.meta_box || {};
  return {
    id: a.id,
    slug: a.slug ?? null,
    title: a.title?.rendered ?? null,
    url: a.link ?? null,
    poster: mb.ero_image || null,
    type: mb.ero_type ?? null,
    status: mb.ero_status ?? null,
    episode_count: mb.ero_episode ?? null,
    score: mb.ero_skor ?? null,
    year: mb.ero_tayang ?? null,
    duration: mb.ero_durasi ?? null,
    trailer: mb.ero_trailer ?? null,
    genres: (mb.ero_genreapp || "").split(",").map((g) => g.trim()).filter(Boolean),
    streams: extractStreams(mb),
  };
}

export async function catalog(listType = "ongoing", page = 1, perPage = 20) {
  const params = {
    orderby: "date",
    order: "desc",
    page,
    per_page: perPage,
    _fields: FIELDS,
  };
  if (listType in STATUS) params.animestatus = STATUS[listType];
  else if (listType in TYPE) params.animetype = TYPE[listType];
  else if (listType === "popular") params.animetop = "2901";

  const [data, total] = await wpGet("animes", params);
  return {
    total,
    page,
    results: data.filter((a) => a.type === "anime").map(shapeSeries),
  };
}

export async function search(q, page = 1, perPage = 20) {
  if (!q) return { total: 0, results: [] };

  const [posts] = await wpGet("posts", {
    search: q,
    page,
    per_page: perPage * 2,
    _fields: "id,meta_box",
  });
  const seen = new Set();
  const results = [];
  for (const p of posts) {
    const sid = p.meta_box?.ero_seri;
    if (!sid || seen.has(sid) || results.length >= perPage) continue;
    seen.add(sid);
    try {
      const [a] = await wpGet(`animes/${sid}`, { _fields: FIELDS });
      if (a.type === "anime") results.push(shapeSeries(a));
    } catch (err) {
      if (err instanceof UpstreamError) continue;
      throw err;
    }
  }
  return { total: results.length, page, results };
}

export async function detail(seriesId) {
  const [a] = await wpGet(`animes/${seriesId}`, { _fields: FIELDS });
  return shapeSeries(a);
}

export async function episodes(seriesId, page = 1, perPage = 50) {
  const { streams } = await detail(seriesId);
  const start = (page - 1) * perPage;
  return {
    total: streams.length,
    page,
    results: streams.slice(start, start + perPage),
  };
}

export async function genres() {
  const [data] = await wpGet("animegenre", { per_page: 100 });
  return data.map((t) => ({ id: t.id ?? null, name: t.name ?? null, slug: t.slug ?? null }));
}

export const ROUTES = {
  service: "animehub-api",
  routes: [
    "/catalog?type=ongoing|completed|popular|tv|movie&page=1&per_page=20",
    "/search?q=naruto&page=1&per_page=20",
    "/anime/<series_id>",
    "/anime/<series_id>/episodes?page=1&per_page=50",
    "/genres",
  ],
};

function toInt(value) {
  const s = String(value).trim();
  if (!/^[+-]?\d+$/.test(s)) {
    throw new TypeError(`invalid literal for int() with base 10: '${value}'`);
  }
  return Number(s);
}

function send(res, code, obj) {
  const body = code === 204 ? "" : JSON.stringify(obj);
  res.writeHead(code, {
    "Content-Type": "application/json; charset=utf-8",
    "Content-Length": Buffer.byteLength(body),
    "Access-Control-Allow-Origin": "*",
    "Access-Control-Allow-Methods": "GET, OPTIONS",
    "Access-Control-Allow-Headers": "Content-Type",
  });
  res.end(body);
}

export function createServer() {
  return http.createServer(async (req, res) => {
    if (req.method === "OPTIONS") return send(res, 204, {});
    if (req.method !== "GET") return send(res, 405, { error: "method not allowed" });

    const url = new URL(req.url, "http://localhost");
    const p = url.pathname.replace(/\/+$/, "") || "/";
    const qs = (key, fallback) => url.searchParams.get(key) || fallback;

    try {
      if (p === "/") return send(res, 200, ROUTES);
      if (p === "/catalog") {
        return send(res, 200, await catalog(
          qs("type", "ongoing"),
          toInt(qs("page", "1")),
          toInt(qs("per_page", "20")),
        ));
      }
      if (p === "/search") {
        return send(res, 200, await search(
          qs("q", ""),
          toInt(qs("page", "1")),
          Math.min(toInt(qs("per_page", "20")), 50),
        ));
      }
      if (p === "/genres") return send(res, 200, await genres());

      const parts = p.split("/");
      if (parts.length >= 3 && parts[1] === "anime") {
        const sid = toInt(parts[2]);
        if (parts.length === 4 && parts[3] === "episodes") {
          return send(res, 200, await episodes(
            sid,
            toInt(qs("page", "1")),
            Math.min(toInt(qs("per_page", "50")), 100),
          ));
        }
        return send(res, 200, await detail(sid));
      }
      return send(res, 404, { error: "not found" });
    } catch (err) {
      return send(res, 502, { error: err?.message || String(err) });
    }
  });
}

const isMain = process.argv[1] && import.meta.url === pathToFileURL(process.argv[1]).href;
if (isMain) {
  const port = Number(process.env.PORT) || 3000;
  createServer().listen(port, "0.0.0.0", () => {
    console.log(`animehub-api listening on http://0.0.0.0:${port}`);
  });
}
