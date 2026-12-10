"""AnimeHub / Karanime clean scraper + REST API.

A zero-dependency (stdlib only) wrapper around the public WordPress REST API
behind the AnimeHub (Karanime) Android app. Exposes a small, cache-backed JSON
API for catalog browsing, search, series detail, episode lists and direct
stream URLs (mp4 batch links + iframe embeds).

Data model (verified live):
  - series  = CPT `animes`  -> meta_box.ab_cdngroup[]  = direct mp4 batch links
  - episode = CPT `posts`   -> meta_box.ab_embedgroup[] = iframe player,
                               meta_box.ero_seri        = parent series id

Usage:
    python3 server.py                 # serve on 0.0.0.0:8787
    python3 server.py --port 9000     # custom port
    python3 server.py --selftest      # run a live smoke test, then exit
"""
import argparse
import json
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

# --------------------------------------------------------------------------- #
# Config
# --------------------------------------------------------------------------- #
WP = "https://karanime.com/wp-json/wp/v2"
UA = {"User-Agent": "Mozilla/5.0 (animehub-api; +https://github.com/ImKhinne/animehub-api)"}
FIELDS = "id,type,slug,title,link,meta_box"

STATUS = {"ongoing": "2872", "completed": "2883"}
TYPE = {"tv": "2900", "movie": "2916"}

DEFAULT_PORT = 8787
CACHE_TTL = 300  # seconds (5 minutes) — keeps upstream load low


# --------------------------------------------------------------------------- #
# Upstream fetch + in-memory TTL cache
# --------------------------------------------------------------------------- #
_cache = {}  # url -> (expires_at, data)


def _get(path, **params):
    """GET a WP REST resource.

    Returns (json, x_wp_total). Results are memoised for CACHE_TTL seconds so a
    busy API caller does not hammer the upstream WordPress instance.
    """
    url = f"{WP}/{path}"
    if params:
        url += "?" + urllib.parse.urlencode(params)

    now = time.time()
    hit = _cache.get(url)
    if hit and hit[0] > now:
        return hit[1]

    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.loads(r.read())
        total = int(r.headers.get("X-WP-Total") or 0)

    _cache[url] = (now + CACHE_TTL, (data, total))
    return data, total


# --------------------------------------------------------------------------- #
# Shapers: raw WP objects -> clean API payloads
# --------------------------------------------------------------------------- #
def _series(a):
    """Shape a `animes` CPT object into a public series record."""
    mb = a.get("meta_box") or {}
    streams = []
    for i, g in enumerate(mb.get("ab_cdngroup") or [], 1):
        link = g.get("ab_linkcdn")
        if not link:
            continue
        ext = link.split("?")[0].rsplit(".", 1)[-1].lower()
        streams.append({
            "number": g.get("ab_namaep") or str(i),
            "url": link,
            "format": ext if ext in ("mp4", "m3u8", "webm") else "mp4",
        })
    return {
        "id": a["id"],
        "slug": a.get("slug"),
        "title": a.get("title", {}).get("rendered"),
        "url": a.get("link"),
        "poster": mb.get("ero_image") or None,
        "type": mb.get("ero_type"),
        "status": mb.get("ero_status"),
        "episode_count": mb.get("ero_episode"),
        "score": mb.get("ero_skor"),
        "year": mb.get("ero_tayang"),
        "duration": mb.get("ero_durasi"),
        "trailer": mb.get("ero_trailer"),
        "genres": [g.strip() for g in (mb.get("ero_genreapp") or "").split(",") if g.strip()],
        "streams": streams,
    }


# --------------------------------------------------------------------------- #
# Public API functions
# --------------------------------------------------------------------------- #
def catalog(list_type="ongoing", page=1, per_page=20):
    params = {"orderby": "date", "order": "desc", "page": page,
              "per_page": per_page, "_fields": FIELDS}
    if list_type in STATUS:
        params["animestatus"] = STATUS[list_type]
    elif list_type in TYPE:
        params["animetype"] = TYPE[list_type]
    elif list_type == "popular":
        params["animetop"] = "2901"
    data, total = _get("animes", **params)
    return {"total": total, "page": page,
            "results": [_series(a) for a in data if a.get("type") == "anime"]}


def search(q, page=1, per_page=20):
    """`animes?search=` is broken upstream (returns posts); search posts then
    resolve each `ero_seri` back to its parent series."""
    if not q:
        return {"total": 0, "results": []}
    posts, _ = _get("posts", search=q, page=page, per_page=per_page * 2,
                    _fields="id,meta_box")
    seen, results = set(), []
    for p in posts:
        sid = (p.get("meta_box") or {}).get("ero_seri")
        if not sid or sid in seen or len(results) >= per_page:
            continue
        seen.add(sid)
        try:
            a, _ = _get(f"animes/{sid}", _fields=FIELDS)
            if a.get("type") == "anime":
                results.append(_series(a))
        except urllib.error.URLError:
            continue
    return {"total": len(results), "page": page, "results": results}


def detail(series_id):
    a, _ = _get(f"animes/{series_id}", _fields=FIELDS)
    return _series(a)


def episodes(series_id, page=1, per_page=50):
    """Episodes are derived from the series' own `ab_cdngroup` batch list."""
    streams = detail(series_id)["streams"]
    start = (page - 1) * per_page
    return {"total": len(streams), "page": page,
            "results": streams[start:start + per_page]}


def genres():
    data, _ = _get("animegenre", per_page=100)
    return [{"id": t["id"], "name": t["name"], "slug": t["slug"]} for t in data]


# --------------------------------------------------------------------------- #
# HTTP layer
# --------------------------------------------------------------------------- #
ROUTES = {"service": "animehub-api", "routes": [
    "/catalog?type=ongoing|completed|popular|tv|movie&page=1&per_page=20",
    "/search?q=naruto&page=1&per_page=20",
    "/anime/<series_id>",
    "/anime/<series_id>/episodes?page=1&per_page=50",
    "/genres"]}


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass  # quiet; keeps stdout clean in long-running use

    def _send(self, code, obj):
        body = json.dumps(obj, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self._send(204, {})

    def do_GET(self):
        u = urllib.parse.urlparse(self.path)
        p, qs = u.path.rstrip("/") or "/", urllib.parse.parse_qs(u.query)
        try:
            if p == "/":
                return self._send(200, ROUTES)
            if p == "/catalog":
                return self._send(200, catalog(
                    qs.get("type", ["ongoing"])[0],
                    int(qs.get("page", ["1"])[0]),
                    int(qs.get("per_page", ["20"])[0])))
            if p == "/search":
                return self._send(200, search(
                    qs.get("q", [""])[0],
                    int(qs.get("page", ["1"])[0]),
                    min(int(qs.get("per_page", ["20"])[0]), 50)))
            if p == "/genres":
                return self._send(200, genres())
            parts = p.split("/")
            if len(parts) >= 3 and parts[1] == "anime":
                sid = int(parts[2])
                if len(parts) == 4 and parts[3] == "episodes":
                    return self._send(200, episodes(
                        sid,
                        int(qs.get("page", ["1"])[0]),
                        min(int(qs.get("per_page", ["50"])[0]), 100)))
                return self._send(200, detail(sid))
            self._send(404, {"error": "not found"})
        except (urllib.error.URLError, ValueError) as e:
            self._send(502, {"error": str(e)})


# --------------------------------------------------------------------------- #
# Self test (live smoke test against upstream)
# --------------------------------------------------------------------------- #
def selftest():
    c = catalog("ongoing", per_page=3)
    assert c["results"] and c["results"][0]["title"], "catalog kosong"
    assert c["total"] > 0
    s = search("tensei", per_page=3)
    assert s["results"], "search kosong"
    sid = s["results"][0]["id"]
    d = detail(sid)
    assert d["id"] == sid and "streams" in d, "detail gagal"
    e = episodes(sid, per_page=5)
    print("OK: catalog", c["total"], "| search", len(s["results"]),
          "| detail", d["title"], "| streams", len(d["streams"]),
          "| episodes", e["total"])
    print("genres:", len(genres()))


# --------------------------------------------------------------------------- #
# Entry point
# --------------------------------------------------------------------------- #
def main():
    ap = argparse.ArgumentParser(description="Clean AnimeHub REST API (stdlib only)")
    ap.add_argument("--port", type=int, default=DEFAULT_PORT, help="listen port")
    ap.add_argument("--selftest", action="store_true", help="run live smoke test then exit")
    args = ap.parse_args()

    if args.selftest:
        selftest()
        return

    print(f"animehub-api listening on http://0.0.0.0:{args.port}")
    ThreadingHTTPServer(("0.0.0.0", args.port), H).serve_forever()


if __name__ == "__main__":
    main()
