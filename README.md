<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:020c1b,50:0077b6,100:00b4d8&height=200&section=header&text=animehub-api&fontSize=70&fontColor=00e5ff&animation=fadeIn&fontAlignY=35&desc=Zero-dependency%20full-media%20Anime%20REST%20API&descAlignY=55&descAlign=50" width="100%" alt="animehub-api banner" />

<a href="https://github.com/ImKhinne/animehub-api">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=00B4D8&center=true&vCenter=true&width=600&lines=Zero-dependency+Node.js+ESM+REST+API;Direct+MP4+%2B+iframe+embed+streams;HTTP+server+or+importable+library;Catalog+%7C+Search+%7C+Detail+%7C+Episodes" alt="typing" />
</a>

<br/>

![JavaScript](https://img.shields.io/badge/JavaScript-ESM-f7df1e?style=for-the-badge&logo=javascript&logoColor=020c1b)
![Node.js](https://img.shields.io/badge/Node.js-18+-339933?style=for-the-badge&logo=nodedotjs&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/Zero_Dependencies-native_only-00b4d8?style=for-the-badge&logo=nodedotjs&logoColor=020c1b)
![Direct MP4](https://img.shields.io/badge/Direct_Stream-MP4_%2B_embed-00e5ff?style=for-the-badge&logo=files&logoColor=020c1b)
![License](https://img.shields.io/badge/License-MIT-00b4d8?style=for-the-badge&logo=opensourceinitiative&logoColor=020c1b)

<br/>

<img src="https://skillicons.dev/icons?i=javascript,nodejs,git,github,bash&theme=dark" alt="tech stack" />

</div>

---

## Overview

`animehub-api` is a dependency-free REST wrapper around the **public WordPress REST API**
that powers the *AnimeHub / Karanime* Android app. It strips out ad SDKs, trackers,
analytics, Firebase RTDB sync and billing hooks, and exposes only the media path:

- **Catalog** — ongoing / completed / popular / tv / movie
- **Search** — resolve series from episode posts via `ero_seri`
- **Detail** — full series metadata + poster
- **Episodes / Streams** — direct **MP4** batch links (plus iframe embed extraction helper)
- **Genres** — taxonomy list

Everything runs on **Node.js built-ins only** (`node:http`, `node:url`, native `fetch`).
No `npm install`. No `node_modules`. No `.env`. No secrets.

> Recon notes, upstream quirks and data model live in [`docs/RECON.md`](docs/RECON.md).

---

## Project Structure

```text
animehub-api/
├── server.js          # Primary runtime: HTTP server + ESM library (zero dependency)
├── package.json       # "type": "module", exports ./server.js
├── .gitattributes     # Marks server.py as non-primary for GitHub linguist
├── server.py          # LEGACY fallback only (Python stdlib prototype)
├── docs/
│   └── RECON.md       # Endpoint recon, CPT map, upstream quirks
├── LICENSE            # MIT © ImKhinne
├── .gitignore
└── README.md
```

---

## Quick Start

**Requirements:** Node.js **18+**. Nothing else.

### Run the HTTP server

```bash
git clone https://github.com/ImKhinne/animehub-api.git
cd animehub-api
node server.js              # http://0.0.0.0:3000
PORT=8787 node server.js    # custom port
npm start                   # same as node server.js
```

### Termux (Android)

```bash
pkg install nodejs git -y
git clone https://github.com/ImKhinne/animehub-api.git
cd animehub-api
PORT=3000 node server.js
```

Open `http://127.0.0.1:3000/` for the route index.

> `server.py` is kept only as a **legacy fallback** for old Python deployments.
> New integrations must use `server.js`.

---

## HTTP API Reference

All responses are `application/json; charset=utf-8`. CORS is wide-open (`*`).
Upstream responses are cached in-memory for **5 minutes**. Upstream requests time out after 30 seconds.

| Route | Method | Parameters | Description |
|-------|--------|------------|-------------|
| `/` | GET | — | Route index / service metadata |
| `/catalog` | GET | `type` = `ongoing`\|`completed`\|`popular`\|`tv`\|`movie`, `page` (default 1), `per_page` (default 20) | Paginated series catalog |
| `/search` | GET | `q` (required), `page`, `per_page` (max 50) | Search series by title |
| `/anime/<id>` | GET | — | Series detail incl. all `streams[]` |
| `/anime/<id>/episodes` | GET | `page` (default 1), `per_page` (max 100) | Paged episode / stream list |
| `/genres` | GET | — | All anime genres (`id`, `name`, `slug`) |

Errors return `404 {"error":"not found"}` for unknown routes and
`502 {"error":"..."}` for upstream/network or invalid integer parameters.

### `fetch` examples per endpoint

```js
const BASE = "http://127.0.0.1:3000";
const get = (path) => fetch(`${BASE}${path}`).then((r) => r.json());

// GET /
await get("/");

// GET /catalog
await get("/catalog?type=ongoing&page=1&per_page=5");

// GET /search
await get("/search?q=tensei&page=1&per_page=5");

// GET /anime/<id>
await get("/anime/75922");

// GET /anime/<id>/episodes
await get("/anime/75922/episodes?page=1&per_page=2");

// GET /genres
await get("/genres");
```

### Example: `GET /anime/75922`

```json
{
  "id": 75922,
  "slug": "tensei-shitara-ken-deshita-ii",
  "title": "Tensei shitara Ken deshita II",
  "url": "https://karanime.com/anime/tensei-shitara-ken-deshita-ii/",
  "poster": "https://cdn.myanimelist.net/images/anime/1539/159559.jpg",
  "type": "TV",
  "status": "Ongoing",
  "episode_count": "12",
  "score": "7.51",
  "year": "2026",
  "duration": "23 min.",
  "trailer": "F52klEJUT5A",
  "genres": ["Action", "Adventure", "Fantasy", "Isekai", "Reincarnation"],
  "streams": [
    {
      "number": "1",
      "url": "https://r2.umum.work/TENKEN S2/TENKEN S2 - 01 [720p].mp4",
      "format": "mp4"
    }
  ]
}
```

### Example: `GET /catalog?type=ongoing&per_page=1`

```json
{
  "total": 85,
  "page": 1,
  "results": [
    {
      "id": 75922,
      "slug": "tensei-shitara-ken-deshita-ii",
      "title": "Tensei shitara Ken deshita II",
      "url": "https://karanime.com/anime/tensei-shitara-ken-deshita-ii/",
      "poster": "https://cdn.myanimelist.net/images/anime/1539/159559.jpg",
      "type": "TV",
      "status": "Ongoing",
      "episode_count": "12",
      "score": "7.51",
      "year": "2026",
      "duration": "23 min.",
      "trailer": "F52klEJUT5A",
      "genres": ["Action", "Adventure", "Fantasy", "Isekai", "Reincarnation"],
      "streams": [{ "number": "1", "url": "…", "format": "mp4" }]
    }
  ]
}
```

### Example: `GET /anime/75922/episodes?per_page=2`

```json
{
  "total": 11,
  "page": 1,
  "results": [
    { "number": "1", "url": "https://r2.umum.work/TENKEN S2/TENKEN S2 - 01 [720p].mp4", "format": "mp4" },
    { "number": "2", "url": "https://r2.umum.work/TENKEN S2/TENKEN S2 - 02 [720p].mp4", "format": "mp4" }
  ]
}
```

---

## ES Module Library Usage

Import `server.js` directly in another Node.js project (for example `nobar-musik-app`).
Importing does **not** start the HTTP server.

```js
import {
  catalog,
  search,
  detail,
  episodes,
  genres,
  extractStreams,
  extractEmbeds,
  createServer,
} from "./server.js";

// Catalog
const ongoing = await catalog("ongoing", 1, 20);

// Search
const found = await search("tensei", 1, 5);

// Detail
const anime = await detail(75922);

// Episodes / direct MP4 streams
const eps = await episodes(75922, 1, 50);

// Genres
const allGenres = await genres();

// Extract MP4 batch links from a raw WP meta_box
const streams = extractStreams(rawMetaBox); // [{ number, url, format }]

// Extract iframe/embed links from a raw episode meta_box
const embeds = extractEmbeds(rawMetaBox);   // [{ host, embed, url }]
```

Reuse the HTTP handler programmatically:

```js
import { createServer } from "./server.js";

const server = createServer().listen(3000);
```

### Exported API

| Export | Shape | Purpose |
|--------|-------|---------|
| `catalog(type, page, perPage)` | `Promise<{total,page,results}>` | Series catalog |
| `search(q, page, perPage)` | `Promise<{total,page,results}>` | Search + resolve parent series |
| `detail(seriesId)` | `Promise<Series>` | Series detail with `streams[]` |
| `episodes(seriesId, page, perPage)` | `Promise<{total,page,results}>` | Paged streams |
| `genres()` | `Promise<{id,name,slug}[]>` | Genre taxonomy |
| `extractStreams(metaBox)` | `Stream[]` | Direct MP4/M3U8/WebM extraction |
| `extractEmbeds(metaBox)` | `{host,embed,url}[]` | Iframe/embed extraction |
| `shapeSeries(raw)` | `Series` | Normalize raw WP `animes` object |
| `createServer()` | `http.Server` | HTTP server with CORS + routes |

---

## How it works (short)

- **Series** = WP CPT `animes` → `meta_box.ab_cdngroup[]` holds every episode's **direct MP4** URL.
- **Episode** = WP CPT `posts` → `meta_box.ab_embedgroup[]` holds an iframe player; `meta_box.ero_seri` points back to the series.
- `animes?search=` is broken upstream (returns `posts`), so `/search` queries `posts` then resolves each `ero_seri` to its parent series.
- `posts?filter[meta_key]` is ignored by the host, so episode lists are derived from the series' own `ab_cdngroup`.

Full details in [`docs/RECON.md`](docs/RECON.md).

---

## Legacy Python Fallback

`server.py` is the original stdlib-only prototype and remains runnable with Python 3.8+
(`python3 server.py --port 8787`), but it is **deprecated** and receives no new features.
Use `server.js` for all new deployments and imports.

---

## Legal

Provided **as-is** for educational / interoperability use only. All media, metadata and
trademarks belong to their respective owners. This project stores no content and hosts no
files — it only reshapes a public API. Respect the upstream site's terms and local law.

---

## License

Released under the [MIT License](LICENSE) © ImKhinne.

<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:00b4d8,50:0077b6,100:020c1b&height=120&section=footer" width="100%" alt="footer wave" />

</div>
