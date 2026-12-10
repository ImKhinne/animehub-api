<div align="center">

<img src="https://capsule-render.vercel.app/api?type=waving&color=0:020c1b,50:0077b6,100:00b4d8&height=200&section=header&text=animehub-api&fontSize=70&fontColor=00e5ff&animation=fadeIn&fontAlignY=35&desc=Zero-dependency%20full-media%20Anime%20REST%20API&descAlignY=55&descAlign=50" width="100%" alt="animehub-api banner" />

<a href="https://github.com/ImKhinne/animehub-api">
  <img src="https://readme-typing-svg.demolab.com?font=Fira+Code&weight=600&size=22&pause=1000&color=00B4D8&center=true&vCenter=true&width=600&lines=Clean+REST+API+for+AnimeHub+(Karanime);Direct+MP4+%2B+iframe+embed+streams;Zero+dependencies+-+pure+Python+stdlib;Catalog+%7C+Search+%7C+Detail+%7C+Episodes" alt="typing" />
</a>

<br/>

![Python](https://img.shields.io/badge/Python-3.8+-0077b6?style=for-the-badge&logo=python&logoColor=00e5ff)
![Zero Dependencies](https://img.shields.io/badge/Zero_Dependencies-stdlib_only-00b4d8?style=for-the-badge&logo=python&logoColor=020c1b)
![Direct MP4](https://img.shields.io/badge/Direct_Stream-MP4_%2B_iframe-00e5ff?style=for-the-badge&logo=files&logoColor=020c1b)
![No Ads](https://img.shields.io/badge/No_Ads_%2F_No_Bloat-clean-0077b6?style=for-the-badge&logo=adblock&logoColor=00e5ff)
![License](https://img.shields.io/badge/License-MIT-00b4d8?style=for-the-badge&logo=opensourceinitiative&logoColor=020c1b)

<br/>

<img src="https://skillicons.dev/icons?i=python,linux,git,github,bash&theme=dark" alt="tech stack" />

</div>

---

## Overview

`animehub-api` is a small, dependency-free REST wrapper around the **public WordPress REST API**
that powers the *AnimeHub / Karanime* Android app. It strips out every ad SDK, tracker,
analytics event, Firebase RTDB sync and billing hook, and exposes only the media path:

- **Catalog** — ongoing / completed / popular / tv / movie
- **Search** — resolve series from episode posts via `ero_seri`
- **Detail** — full series metadata + poster
- **Episodes** — direct **MP4** batch streams (and iframe embeds where present)

Everything runs on the Python standard library. No `pip install`. No `.env`. No secrets.

> Recon notes, upstream quirks and bugfixes live in [`docs/RECON.md`](docs/RECON.md).

---

## Project Structure

```text
animehub-api/
├── server.py          # Scraper + REST API (stdlib only, ~300 lines)
├── docs/
│   └── RECON.md       # Endpoint recon, CPT map, upstream bugfixes
├── LICENSE            # MIT © ImKhinne
├── .gitignore
└── README.md
```

---

## Quick Start

**Requirements:** Python **3.8+**. That's it — nothing else.

### Linux / macOS

```bash
git clone https://github.com/ImKhinne/animehub-api.git
cd animehub-api
python3 server.py            # serves on http://0.0.0.0:8787
```

### Termux (Android)

```bash
pkg install python git -y
git clone https://github.com/ImKhinne/animehub-api.git
cd animehub-api
python3 server.py --port 8787
```

### Options

```bash
python3 server.py --port 9000    # custom port
python3 server.py --selftest     # run a live smoke test, then exit
```

Then open `http://127.0.0.1:8787/` for the route index.

---

## API Reference

All responses are `application/json; charset=utf-8`. CORS is wide-open (`*`).
Responses are cached in-memory for **5 minutes** to keep upstream load low.

| Route | Method | Parameters | Description |
|-------|--------|------------|-------------|
| `/` | GET | — | Route index / service metadata |
| `/catalog` | GET | `type` = `ongoing`\|`completed`\|`popular`\|`tv`\|`movie`, `page` (default 1), `per_page` (default 20) | Paginated series catalog |
| `/search` | GET | `q` (required), `page`, `per_page` (max 50) | Search series by title |
| `/anime/<id>` | GET | — | Series detail incl. all `streams[]` |
| `/anime/<id>/episodes` | GET | `page` (default 1), `per_page` (max 100) | Paged episode / stream list |
| `/genres` | GET | — | All anime genres (`id`, `name`, `slug`) |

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
      "title": "Tensei shitara Ken deshita II",
      "poster": "https://cdn.myanimelist.net/images/anime/1539/159559.jpg",
      "status": "Ongoing",
      "score": "7.51",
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

## How it works (short)

- **Series** = WP CPT `animes` → `meta_box.ab_cdngroup[]` holds every episode's **direct MP4** URL.
- **Episode** = WP CPT `posts` → `meta_box.ab_embedgroup[]` holds an iframe player; `meta_box.ero_seri` points back to the series.
- `animes?search=` is broken upstream (returns `posts`), so `/search` queries `posts` then resolves each `ero_seri` to its parent series.
- `posts?filter[meta_key]` is ignored by the host, so episode lists are derived from the series' own `ab_cdngroup`.

Full details in [`docs/RECON.md`](docs/RECON.md).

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
