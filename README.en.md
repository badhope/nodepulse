<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse logo" width="112">
</p>

<h1 align="center">NodePulse</h1>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文</a> · <b>English</b> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="Site online" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-c45a38?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="Refresh nodes" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="https://nodepulse.pages.dev/"><img alt="Cloudflare Pages" src="https://img.shields.io/badge/host-Cloudflare%20Pages-f38020?style=flat-square&logo=cloudflare&logoColor=white"></a>
</p>

**NodePulse** collects Clash nodes from 300+ public subscription sources every 30 minutes, probes each one with Mihomo, keeps only live nodes, and also checks exit IP, purity, 12-service connectivity, 10-platform unlock status, download/upload speed, SSH 22 and DNS resolver region before publishing subscriptions for Clash / Mihomo / sing-box / v2rayN / Shadowrocket / Surge / Loon / Quantumult X / Stash.

No traffic resale, no paid airport referrals, no node hosting — just the usable ones from public sources.

## Live endpoints

| Entry | URL | Notes |
| --- | --- | --- |
| Website | <https://nodepulse.badhope.top/> | Primary Cloudflare Pages site; mirror <https://nodepulse.pages.dev/> |
| Smart `/sub` | `https://nodepulse.badhope.top/sub` | Auto-selects format by client User-Agent; override with `?format=surge` etc. Also supports two-node comparison, 12 custom export formats and 6 routing rule presets. Also supports custom JS filter expressions and an optional refresh webhook. |
| Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` | Grouped by measured exit region, with `PROXY` / `AUTO` |
| Lite profile | `https://nodepulse.badhope.top/clash-lite.yaml` | 30 lowest-latency nodes |
| Stable profile | `https://nodepulse.badhope.top/clash-stable.yaml` | Alive for at least 2 consecutive rounds |
| Pure profile | `https://nodepulse.badhope.top/clash-pure.yaml` | Purity grade B or above (≥ 60) |
| AI unlock | `https://nodepulse.badhope.top/clash-ai.yaml` | ChatGPT full + Claude + Gemini |
| Media unlock | `https://nodepulse.badhope.top/clash-media.yaml` | Netflix + Disney+ full + YouTube + TikTok |
| Asia region | `https://nodepulse.badhope.top/clash-asia.yaml` | Hong Kong / Taiwan / Japan / Korea / Singapore / Macau |
| Fast profile | `https://nodepulse.badhope.top/clash-fast.yaml` | Download speed ≥ 1.5 MB/s |
| Asia fast | `https://nodepulse.badhope.top/clash-asia-fast.yaml` | Asian nodes with download speed ≥ 1.5 MB/s |
| sing-box | `https://nodepulse.badhope.top/singbox.json` | Fixed config, mixed inbound `127.0.0.1:2080` |
| Base64 links | `https://nodepulse.badhope.top/v2ray.txt` | v2rayN / Shadowrocket / NekoBox and friends |
| Smart `/sub` | Cloudflare Worker dispatches Clash / Surge / Shadowrocket / Stash / Quantumult X / Loon / sing-box / v2rayN / Xray by User-Agent, with `?format=` override; previous-round revival pool retests up to 80 nodes. |
| Android APK | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk> | Stable release signature; see the Android tab on the site |

## Screenshots

| Overview | Nodes |
| --- | --- |
| ![Overview](docs/screenshots/overview.webp) | ![Nodes](docs/screenshots/nodes.webp) |
| **Regions** | **Health check** |
| ![Regions](docs/screenshots/regions.webp) | ![Health check](docs/screenshots/check.webp) |
| **Subscriptions & custom export** | **Android client** |
| ![Subscriptions](docs/screenshots/subscribe.webp) | ![Android client](docs/screenshots/download.webp) |

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="Mobile overview" width="280">
  <br>
  <sub>Responsive mobile layout</sub>
</p>

## What makes it different

- **Actually measured**: every node is probed against `generate_204` through Mihomo; nodes whose names hide their region are checked via their real exit. Sources are not republished blindly.
- **Real health data**: each live node carries its exit IP, ISP / ASN, hosting or proxy flags, A–D purity score, 12-service connectivity, 10-platform unlock results (with region and full/partial levels), single-connection download and upload speed, SSH 22, EDNS DNS resolver region, packet loss, 48 rounds of alive and latency history, plus a mismatch flag when the claimed region differs from the exit country.
- **Hands-off automation**: a refresh every 30 minutes, new-source discovery every 8 hours, and the whole parse → probe → health-check → generate → deploy pipeline runs on GitHub Actions and publishes to Cloudflare Pages, with `main` mirrored to GitHub / Gitee / GitCode.
- **No external conversion service**: share-link parsing, sing-box outbounds and config generation run locally in both the collector and the browser via the bundled open-source [submorph](https://github.com/Juwan-Hwang/submorph) engine (Rust → WebAssembly, MIT).

## Features

| Area | What it does |
| --- | --- |
| Collection & cleanup | Concurrently pulls GitHub repos, direct web subscriptions and daily-article sources; supports Clash YAML, Base64 subscriptions and `vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic` share links; deduplicates, drops private addresses and normalizes plugin and enum fields. |
| Probing & selection | Per-node latency probing; regions come from real exit countries, not names; per-region floor and soft quota; tracks `streak` alive rounds; keeps up to 200 nodes per round. |
| Health check | Exit IP / country, ISP / ASN, IP type, purity score from a fraud score (A/B/C/D), 12-service connectivity across Google / YouTube / GitHub / ChatGPT / Claude / Gemini / Netflix / Disney+ / TikTok / Spotify / Telegram / X, single-connection 1.5 MB download, 512 KB upload, 3-sample packet loss, SSH 22, EDNS DNS resolver region and claimed-vs-exit consistency. |
| Subscriptions & export | `clash.yaml`, `clash-lite.yaml`, `clash-stable.yaml`, `clash-pure.yaml`, `clash-ai.yaml`, `clash-media.yaml`, `clash-asia.yaml`, `clash-fast.yaml`, `clash-asia-fast.yaml`, `v2ray.txt`, `shadowrocket.txt`, `surge.conf`, `surfboard.conf`, `quantumultx.conf`, `loon.conf`, `shadowrocket.conf`, `stash.yaml`, `egern.yaml`, `xray.json`, `uri.txt`, `singbox.json`, `proxies.json`; the in-page Custom Subscription builder filters by region, protocol, streak, purity, platform unlock, name include/exclude keywords (with regex mode), upload/loss/SSH 22/DNS thresholds, 7 sort modes, rename template and count, offers 6 routing presets (CN direct / AI·media·social / AI-only / media-only / social-only / global), and exports 12 client formats (Clash / Mihomo, sing-box, Surge, Surfboard, Quantumult X, Loon, Shadowrocket, Stash, Egern, Xray, URI, v2ray / Shadowrocket Base64 links) entirely in the browser; URI and Base64 exports stay raw so clients can parse them. |
| Web app | Eight views: Overview, Nodes, Regions, Check, Subscribe, IP Check, Android, FAQ; multi-select filters, scenario presets (AI assistants / streaming / social / high purity / stable / low latency / new), upload/loss/SSH 22/DNS region filters, light/dark theme toggle, node details dialog (download/upload speed, loss, SSH 22, DNS region, single-node share QR), local MIT `qrcode-generator` QR codes, 24-hour alive strips and shareable filter hashes. |
| Auto discovery | GitHub repo and code search plus non-GitHub sites, Bing results and outbound links; candidates must pass the same parser and sampled Mihomo probing; stale or broken auto-discovered article sources are pruned automatically. |
| Output self-check | Before every publish, `collector/selfcheck.py` parses all 22 fixed artifacts, verifies policy groups/rules, compares real kept node/link counts with `data.json` metadata, and checks that the embedded page snapshot equals `data.json`; any failure blocks commit and deploy. Subscription cards show actual kept counts instead of protocol estimates. |
| Local speed retest & source health | The IP Check view adds a browser-side network retest: it calls Cloudflare public speed endpoints directly for 3 latency/jitter samples, a 1.5 MB single-connection download and a 512 KB upload, compares the result with the published collector-pool average and labels it above / close to / below, with one-click copy; the footer source-health strip shows OK/web-source counts and a per-source diff against the previous snapshot (new failure / recovered / still failing) with error details on hover; mobile node, compare and QR dialogs become bottom sheets with safe-area padding. |
| Android | Standalone WebView shell v0.14.0: one-tap Clash import, Android share sheet, save custom config, offline retry and shell-update hints; fixed release signature since v0.11.0. |

## Data flow

```mermaid
flowchart LR
    A["Public sources<br/>300+ GitHub / web / daily posts"] --> B["Collect & normalize<br/>YAML · Base64 · share links"]
    B --> C["Mihomo per-node probe<br/>latency · alive"]
    C --> D["Exit region lookup<br/>Cloudflare trace"]
    D --> E["Node health check<br/>exit IP · purity · 12 services · 10 unlocks · speed"]
    E --> F["Snapshots & subscriptions<br/>data.json · clash*.yaml · singbox.json"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["GitHub Actions<br/>refresh every 30 min · 3-way mirror"]
```

## Quick start

1. Open <https://nodepulse.badhope.top/>, click **Import into Clash**, or copy the subscription URL into Clash Verge Rev / Clash Meta for Android / FlClash.
2. sing-box users can import <https://nodepulse.badhope.top/singbox.json> directly, or build a custom config on the Subscribe tab.
3. On Android, download the APK from the Android tab. The WebView shell only hosts the site and downloads; it ships no built-in node config.

## Run locally

Requires **Python 3.11+**, **Node.js 18+** (for the bundled submorph engine) and an executable **Mihomo**. `site/vendor/submorph/` is included in the repo — no `npm install` or network download for the converter.

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
python3 collector/selfcheck.py --site site
```

Useful flags:

| Flag | Default | Description |
| --- | --- | --- |
| `--project-root` | parent of the script | Project root; output goes to its `site/` |
| `--mihomo` | `MIHOMO_BIN` env var | Path to the Mihomo binary |
| `--timeout-ms` | `4000` | Per-node latency probe timeout |
| `--workers` | `256` | Concurrent probe workers |
| `--max-alive` | `200` | Maximum number of live nodes to keep |

If every source fails or no node passes probing, the script keeps the previous subscription and page snapshot and exits non-zero instead of overwriting production with empty data.

## Project layout

```text
collector/                    collection, cleanup, probing, health checks, discovery, output validation
  collect.py                  collector entry point and compatibility facade
  regions.py                  country/region names, name-based region guessing and IP geolocation
  sources.py                  source catalog loading, fetching, web/article resolution and share-link parsing
  normalize.py                proxy sanitising, field normalization and de-duplication
  probes.py                   Mihomo probe lifecycle, latency retest and exit-country check
  quality.py                  exit IP/fraud/purity, unlock, speed, SSH/DNS checks and summaries
  history.py                  region-quota selection, revival pool and 48-round node history
  snapshot.py                 snapshot building, HTML injection, asset/footer version stamping
  outputs.py                  22 fixed artifact writers, shared policy/rule builder and real-count metadata
  selfcheck.py                post-generation gate (parsing, policies/rules, counts, snapshot/asset-version consistency)
  sources_builtin.json        290 built-in GitHub source entries
  submorph_client.py          persistent Node/submorph client
  version.py                  single source of truth for the release version
  discover.py                 GitHub source discovery
  discover_web.py             web / daily-article source discovery
  submorph_bridge.mjs         persistent Node bridge to the bundled engine
  tests/                      offline unit tests (including self-check contract tests)
site/                         static site and generated output
  assets/                     page stylesheet and 8 ordered classic script modules (core/overview/nodes/node/ip/status/custom/shell); index.html references are auto-stamped with ?v=<snapshot version>
  vendor/submorph/            bundled open-source converter (MIT, WASM)
  _headers                    Cloudflare Pages cache and security headers
android/                      Android WebView client (Gradle + Java)
.github/workflows/            refresh / discover / android / cloudflare deploy
ops/cloudflare-scheduler/    Cloudflare Worker cron (refresh every 30 min, discovery 3×/day)
docs/                         source list, screenshots and brand assets
CHANGELOG.md                  release history
```

## More

- [Source list](docs/SOURCES.md)
- [Changelog](CHANGELOG.md)
- [简体中文](README.md) · [繁體中文](README.zh-TW.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md)
- [MIT License](LICENSE)

## Disclaimer

- Free public nodes are unstable and may stop working within minutes — that is normal, not a bug.
- Do not log into sensitive accounts, enter passwords or verification codes, bind cards, or make payments through these nodes.
- This project is for learning about network tooling and automation only; follow the laws and network policies of your region.

## License

[MIT](LICENSE) © 2026 badhope