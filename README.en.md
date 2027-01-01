<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse logo" width="96">
</p>

<h1 align="center">NodePulse</h1>

<p align="center"><b>Only live nodes. Every 30 minutes.</b></p>

<p align="center">
  <a href="README.md">简体中文</a> · <a href="README.zh-TW.md">繁體中文</a> · <b>English</b> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="Site online" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/releases"><img alt="Release" src="https://img.shields.io/github/v/release/badhope/nodepulse?style=flat-square&color=c45a38"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="Auto refresh every 30 min" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-17352d?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img src="docs/screenshots/demo.gif" alt="NodePulse live demo: overview, node filters, health details, subscription builder and IP check" width="880"></a>
  <br>
  <sub>Captured live: overview → node filters → health details → subscription builder → IP &amp; speed check</sub>
</p>

Every 30 minutes **NodePulse** gathers Clash nodes from **370+ public subscription sources**, probes each one through Mihomo, and keeps only what is still alive. Every survivor gets a real-exit check — IP, purity, 12-service connectivity, 10-platform unlocks, download/upload speed, SSH 22 and DNS resolver region — before it goes into **22 ready-to-import subscriptions** for popular clients.

No traffic resale, no paid airport referrals, no node hosting. Just the usable nodes from public sources, measured and organized.

## Try it now

| Entry | URL |
| --- | --- |
| 🌐 Live site | **<https://nodepulse.badhope.top/>** (mirror: <https://nodepulse.pages.dev/>) |
| ⚡ Smart subscription | `https://nodepulse.badhope.top/sub` (picks the format from your client, or pass `?format=surge`) |
| 🧩 Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` |
| 📦 sing-box | `https://nodepulse.badhope.top/singbox.json` |
| 🤖 Android app | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk> (v0.23.0, fixed signature, installs over older versions) |

<details>
<summary><b>More fixed profiles (12 formats · 6 routing templates · local in-page builder)</b></summary>

| Profile | Path | Best for |
| --- | --- | --- |
| Lite | `/clash-lite.yaml` | 30 lowest-latency nodes |
| Stable | `/clash-stable.yaml` | Alive for at least 2 consecutive rounds |
| Pure | `/clash-pure.yaml` | Purity grade B or higher (≥ 60) |
| AI-ready | `/clash-ai.yaml` | ChatGPT fully unlocked + Claude + Gemini |
| Media-ready | `/clash-media.yaml` | Netflix + Disney+ fully unlocked + YouTube + TikTok |
| Asia | `/clash-asia.yaml` | Hong Kong / Taiwan / Japan / Korea / Singapore / Macau |
| Fast | `/clash-fast.yaml` | Download speed ≥ 1.5 MB/s |
| Asia fast | `/clash-asia-fast.yaml` | Asian nodes with download speed ≥ 1.5 MB/s |
| Base64 links | `/v2ray.txt` | v2rayN / Shadowrocket / NekoBox |
| Native configs | `/surge.conf`, `/surfboard.conf`, `/quantumultx.conf`, `/loon.conf`, `/shadowrocket.conf`, `/shadowrocket.txt`, `/stash.yaml`, `/egern.yaml`, `/xray.json`, `/uri.txt`, `/proxies.json` | Import directly into the matching client |

All paths are relative to `https://nodepulse.badhope.top`. The **Subscribe** page goes further: filter by region, protocol, purity, platform unlock, speed, SSH 22, DNS region and keywords; apply one of 6 routing templates (CN direct / AI·media·social / AI only / media only / social only / global); rename nodes and export 12 formats. Everything runs locally in your browser.

</details>

## Why try it

- **Actually measured**: every node is probed against `generate_204` through Mihomo. Names that hide the real region get a real-exit check, and last round's survivors plus a 6-round revival pool are retested before they can return.
- **Health data that goes deep**: real exit IP, ISP / ASN, hosting or residential type, A–D purity, 12-service connectivity, 10-platform unlock results, single-connection 1.5 MB download and 512 KB upload, packet loss, SSH 22, EDNS DNS resolver region, 48 rounds of alive/latency history, plus a flag when the claimed region differs from the exit country.
- **Hands-off automation**: refresh every 30 minutes, new-source discovery every 8 hours. `selfcheck.py` validates the 22 artifacts (counts, policy groups, embedded snapshot) and blocks bad deploys; good runs ship to Cloudflare Pages and mirror `main` to GitHub / Gitee / GitCode.
- **Customize in the browser**: scenario presets (AI-ready / streaming / social / high purity / stable / low latency / fast / new this round), multi-select filters, two-node comparison across 15 metrics, JS filter expressions, shareable links and QR codes. No data leaves your device.
- **Complete on mobile**: light/dark themes, bottom-sheet node and compare dialogs, offline retry and shell-update hints. The v0.23.0 Android WebView app adds one-tap Clash launch, the system share sheet and saving custom configs.

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/overview.webp" alt="NodePulse overview"><br><sub><b>Overview</b> · live nodes, purity score, regions and 48-round alive trend</sub></td>
    <td width="50%"><img src="docs/screenshots/nodes.webp" alt="NodePulse node list"><br><sub><b>Nodes</b> · scenario presets, multi-select filters and a health summary on every card</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/node-detail.webp" alt="NodePulse node health details"><br><sub><b>Health details</b> · exit, purity, unlocks, speed, SSH 22, DNS and 24h trend</sub></td>
    <td><img src="docs/screenshots/subscribe.webp" alt="NodePulse subscription builder"><br><sub><b>Subscribe &amp; build</b> · 12 formats, 6 routing templates, filters and rename rules</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/ipcheck.webp" alt="NodePulse IP check and local speed test"><br><sub><b>IP check &amp; local retest</b> · compare exits, then measure real download / upload / latency</sub></td>
    <td><img src="docs/screenshots/download.webp" alt="NodePulse Android app"><br><sub><b>Android</b> · v0.23.0 lightweight WebView shell with a fixed release signature</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="NodePulse mobile overview" width="260">
  &nbsp;&nbsp;&nbsp;
  <img src="docs/screenshots/mobile-node.webp" alt="NodePulse mobile node bottom sheet" width="260">
  <br>
  <sub>Responsive mobile layout · node details as a bottom sheet</sub>
</p>

## How it works

```mermaid
flowchart LR
    A["370+ public sources<br/>GitHub / web / daily posts"] --> B["Collect &amp; clean<br/>YAML · Base64 · share links"]
    B --> C["Mihomo probe<br/>latency · alive"]
    C --> D["Real exit data<br/>region · purity · unlocks · speed"]
    D --> E["Snapshot &amp; 22 profiles<br/>data.json · formats · subsets"]
    E --> F["selfcheck gate<br/>counts · groups · snapshot"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["Refresh every 30 min<br/>GitHub / Gitee / GitCode sync"]
```

## Core capabilities

| Area | What it does |
| --- | --- |
| Collection & probing | Concurrently pulls GitHub repos, direct web links and daily-post sources; reads Clash YAML, Base64 and `vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic`; deduplicates and drops private addresses; Mihomo latency probing, real-exit regions, per-region floor and soft quotas. |
| Health check | Exit IP, region, ISP / ASN, IP type, A–D purity from a fraud score, 12-service connectivity and 10-platform unlocks (with region and full/partial level), download/upload speed, packet loss, SSH 22, EDNS DNS resolver region, region consistency and 48 rounds of history. |
| Subscriptions & export | 22 fixed artifacts plus smart `/sub` dispatch (21 client routes); in-page builder with 12 formats, 6 routing templates, 7 sort modes, 13-slot rename templates, JS filter expressions and custom counts, all client-side; URI/Base64 stay raw so clients parse them cleanly. |
| Web app | Eight views: Overview, Nodes, Regions, Check, Subscribe, IP Check, Android, FAQ; light/dark themes, scenario presets, multi-select filters, 2-node × 15-metric comparison, QR codes, shareable filter links and source-health footer. |
| Automation & gates | Refresh every 30 min, source discovery every 8 hours; all 22 artifacts must pass `selfcheck.py` (JSON/YAML parse, policy groups/rules, real counts vs metadata, embedded snapshot equality) before deploy; total-source failure keeps the last good release online. |
| Android | Lightweight WebView shell v0.23.0 (Android 8.0+): one-tap Clash launch, share sheet, save custom config to Downloads, offline retry and update hints; fixed release signature since v0.11.0 means in-place upgrades. |

## Run locally

You need **Python 3.11+**, **Node.js 18+** and an executable **Mihomo**. The open-source conversion engine is bundled in `site/vendor/submorph/` — no `npm install` needed.

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
python3 collector/selfcheck.py --site site
```

Common flags: `--mihomo` (or `MIHOMO_BIN`), `--timeout-ms 4000`, `--workers 256`, `--max-alive 200`. See the docs below for sources, architecture and the open-source parity matrix.

## Docs

- [Changelog](CHANGELOG.md)
- [Source catalog](docs/SOURCES.md)
- [Open-source reference parity & capability matrix](docs/REFERENCES-PARITY.md)
- [Autonomous execution plan](docs/PARITY-MASTER-PLAN.md)
- [MIT License](LICENSE)

## Disclaimer

Free public nodes are unstable; going offline within minutes is normal. Do not log into sensitive accounts, enter passwords or codes, add payment cards or pay through these nodes. This project is for learning network tooling and automation; follow the laws and network rules of your region.
