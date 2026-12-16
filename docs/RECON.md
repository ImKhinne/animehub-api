# AnimeHub (Karanime) — Recon Map

Sumber: APK `com.nalgroup.animehub` (Flutter). Backend = WordPress REST API publik `karanime.com`. Auth tidak wajib, semua GET publik.

## Base
`https://karanime.com/wp-json/wp/v2` (hidup; `X-WP-Total` terisi). Domain mati: `free./new./node1./vip./eropa.karanime.com`.

## Data model (KRITIS — terverifikasi live)
Ada dua CPT:
- **series** = CPT `animes` (2399 item). `meta_box.ab_cdngroup[]` = array SEMUA episode dgn link **mp4 langsung**.
- **episode** = CPT `posts` (2413 item). `meta_box.ab_embedgroup[]` = iframe player (KaraCDN, `player.karanime.com/v5/embed.php`), `meta_box.ero_seri` = id series induk.

⚠️ `animes?search=` rusak: WordPress mengembalikan `posts` (episode) bukan series. Search benar: `posts?search=` → ambil `ero_seri` → `animes/<id>`.

⚠️ Filter meta `posts?filter[meta_key]` diabaikan (protected meta). Karena itu daftar episode diambil dari `ab_cdngroup` series, bukan query posts.

## Katalog (CPT animes)
- ongoing:   `/animes?animestatus=2872` (85)
- completed: `/animes?animestatus=2883` (2309)
- popular:   `/animes?animetop=2901` (590)
- movie:     `/animes?animetype=2916` (331) · tv=`2900`
- genre/seson/studio: `?animegenre=<id>` / `?animeseason=<id>` / `?Studio=<id>`
- sort/limit: `?orderby=date&order=desc&per_page=N&page=N`

## Search
`/posts?search=<q>&per_page=N&_fields=id,meta_box` → dedup `ero_seri` → `animes/<seri>`

## Detail series
`/animes/<id>?_fields=id,type,slug,title,link,meta_box`
- poster `meta_box.ero_image` (MAL CDN) atau `_embed=wp:featuredmedia`
- meta: ero_japanese, ero_genreapp, ero_status, ero_type, ero_durasi, ero_skor, ero_tayang, ero_episode, ero_trailer, ero_sub, ero_censor, ero_mature

## Episode + Stream
`meta_box.ab_cdngroup[]` = `{ab_namaep:"1", ab_linkcdn:"https://r2.umum.work/.../... [720p].mp4"}`
- Format teramati: **mp4** langsung (HTTP 200 `video/mp4`, Content-Length terisi). Contoh Naruto: 489 ep mp4.
- Episode `posts` (legacy) juga ada: `ab_embedgroup = [{ab_hostname, ab_embed}]` = iframe/embed player.
- Embed helper: `extractEmbeds(metaBox)` mengekstrak `{host, embed, url}` dari `ab_embedgroup` (`<iframe src>` atau `[gdp link]`).

## Taxonomies
`animegenre`(100+), `animestatus`(ongoing/completed), `animetype`(tv/movie), `animetop`(ya/tidak), `animeseason`, `Studio`, `jadwalrilis`

## TESTED live (2026-12)
| endpoint | status |
|---|---|
| /wp-json/ | 200 |
| /animes?animestatus=2872 | 200 total 85 |
| /animes?animestatus=2883 | 200 total 2309 |
| /animes?animetop=2901 | 200 total 590 |
| /animes?animetype=2916 | 200 total 331 |
| /animes/75922 ab_cdngroup | 200, 11 ep mp4 |
| /animes/2352 ab_cdngroup | 200, 489 ep mp4 |
| /posts?search=naruto | 200, ero_seri resolve |
| video mp4 (HEAD) | 200 video/mp4 |

## DIBUANG
- AppLovin/AdMob/Unity ads + tracker (banyak URL applovin.* di APK)
- Firebase RTDB `animehub-bb38d` (favorit/history/notif user), Firebase Analytics/App Measurement
- Billing/subscription (Google Play), donate, notifikasi, login Firebase (opsional)

## REST API bersih
`server.js` — **Node.js ESM, zero-dependency** (`node:http`, `node:url`, native `fetch`, tanpa `node_modules`). Jalankan `node server.js` atau `PORT=8787 node server.js` (default `:3000`). Bisa juga di-import sebagai library:

```js
import { catalog, search, detail, episodes, genres, extractStreams, extractEmbeds } from "./server.js";
```

Endpoint HTTP (respons JSON identik dengan legacy `server.py`):
- `GET /` — route index
- `GET /catalog?type=ongoing|completed|popular|tv|movie&page=&per_page=`
- `GET /search?q=<q>&page=&per_page=`
- `GET /anime/<id>` (termasuk `streams[]` mp4)
- `GET /anime/<id>/episodes?page=&per_page=` (dari `ab_cdngroup`)
- `GET /genres`

Cache in-memory 300 detik, timeout upstream 30 detik, error upstream/parsing integer → `502 {"error":...}`, rute tak dikenal → `404 {"error":"not found"}`.

> `server.py` (Python stdlib) hanya **legacy fallback** dan tidak lagi menjadi runtime utama.
