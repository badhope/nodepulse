<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse logo" width="112">
</p>

<h1 align="center">NodePulse · 节点脉搏</h1>

<p align="center">
  <b>简体中文</b> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.en.md">English</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="站点在线" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-c45a38?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="Refresh nodes" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="https://nodepulse.pages.dev/"><img alt="Cloudflare Pages" src="https://img.shields.io/badge/host-Cloudflare%20Pages-f38020?style=flat-square&logo=cloudflare&logoColor=white"></a>
</p>

**NodePulse · 节点脉搏** 每 30 分钟从 300+ 个公开订阅源收集 Clash 节点，用 Mihomo 逐节点实测，只留下还在呼吸的节点；顺手做一次出口 IP、纯净度、12 项服务连通、10 项平台解锁、下载/上传速度、SSH 22 与 DNS 解析区域体检，再生成可以直接导入 Clash / Mihomo / sing-box / v2rayN / Shadowrocket / Surge / Loon / Quantumult X / Stash 等客户端的订阅。

不卖流量，没有机场推荐，也不托管节点；只整理公开源里还能用的那些。

## 在线入口

| 入口 | 地址 | 说明 |
| --- | --- | --- |
| 网站 | <https://nodepulse.badhope.top/> | Cloudflare Pages 主站；备用地址 <https://nodepulse.pages.dev/> |
| 智能订阅 `/sub` | `https://nodepulse.badhope.top/sub` | 按客户端 User-Agent 自动返回对应格式，也支持 `?format=surge` 等强制指定 |
| Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` | 按实测出口地区分组，带 `PROXY` / `AUTO` |
| 轻量订阅 | `https://nodepulse.badhope.top/clash-lite.yaml` | 延迟最低的前 30 个节点 |
| 稳定优先 | `https://nodepulse.badhope.top/clash-stable.yaml` | 连续存活 ≥ 2 轮 |
| 纯净优先 | `https://nodepulse.badhope.top/clash-pure.yaml` | 纯净度 B 级及以上（≥ 60） |
| AI 全通 | `https://nodepulse.badhope.top/clash-ai.yaml` | ChatGPT 全解锁 + Claude + Gemini 可用 |
| 流媒体全通 | `https://nodepulse.badhope.top/clash-media.yaml` | Netflix + Disney+ 全解锁 + YouTube + TikTok 可用 |
| 亚洲专线 | `https://nodepulse.badhope.top/clash-asia.yaml` | 香港 / 台湾 / 日本 / 韩国 / 新加坡 / 澳门 |
| 高速优先 | `https://nodepulse.badhope.top/clash-fast.yaml` | 下载测速 ≥ 1.5 MB/s |
| 亚洲高速 | `https://nodepulse.badhope.top/clash-asia-fast.yaml` | 亚洲节点且下载测速 ≥ 1.5 MB/s |
| sing-box | `https://nodepulse.badhope.top/singbox.json` | 固定配置，mixed 入站 `127.0.0.1:2080` |
| 通用 Base64 | `https://nodepulse.badhope.top/v2ray.txt` | v2rayN / Shadowrocket / NekoBox 等 |
| 安卓客户端 | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk> | 固定签名 APK，安装说明见页面「安卓端」 |

## 截图

| 总览 | 节点 |
| --- | --- |
| ![总览](docs/screenshots/overview.webp) | ![节点](docs/screenshots/nodes.webp) |
| **地区** | **体检** |
| ![地区](docs/screenshots/regions.webp) | ![体检](docs/screenshots/check.webp) |
| **订阅与定制导出** | **安卓端** |
| ![订阅](docs/screenshots/subscribe.webp) | ![安卓端](docs/screenshots/download.webp) |

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="移动端总览" width="280">
  <br>
  <sub>移动端自适应</sub>
</p>

## 它有什么不同

- **真测，不摆样子**：用 Mihomo 逐节点请求 `generate_204`，名字看不出地区的再用真实出口确认；不是把订阅源里写的节点原样转发。
- **真体检**：每个存活节点都有真实出口 IP、ISP / ASN、机房或代理标记、纯净度 A–D、12 项服务连通、10 项平台解锁（ChatGPT / Netflix / Disney+ / YouTube / Claude / Gemini / Spotify / TikTok / Wikipedia / Bilibili）、单连接下载与上传测速、SSH 22 回连、EDNS DNS 解析区域、丢包率、48 轮存活与延迟历史，地区不一致会单独标出来；每轮还会从上一轮存活名单和跨轮历史回收池（最多保留 6 轮、240 个掉线候选）里召回最多 80 个节点复测，通过才回归列表。
- **真自动**：每 30 分钟刷新一次（探测前按小时 seed 可复现打乱候选顺序，最终仍按严格延迟排序），每 8 小时自动发现新源并在 GitHub Actions 里走完解析、测速、体检、生成，最后同步部署到 Cloudflare Pages 与 GitHub / Gitee / GitCode；可选配置 Webhook 接收每轮摘要。
- **不依赖外部转换服务**：分享链接解析、sing-box 出站与配置生成，采集器和页面都用仓库内置的开源 [submorph](https://github.com/Juwan-Hwang/submorph)（Rust → WebAssembly，MIT）离线完成。

## 主要功能

| 模块 | 说明 |
| --- | --- |
| 采集与清洗 | 并发拉取 GitHub 仓库、网页直链与每日文章源；支持 Clash YAML、Base64 订阅、`vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic` 分享链接；去重、过滤私网地址、清洗插件与枚举字段。 |
| 实测与筛选 | 逐节点延迟探测；按出口国家归类（不是按节点名）；地区保底 + 软配额，避免单一地区刷屏；记录 `streak` 连存轮数；每轮最多保留 200 个节点。 |
| 节点体检 | 出口 IP / 地区、ISP / ASN、IP 类型、欺诈分换算的纯净度（A/B/C/D）、Google / YouTube / GitHub / ChatGPT / Claude / Gemini / Netflix / Disney+ / TikTok / Spotify / Telegram / X 共 12 项连通、ChatGPT / Netflix / Disney+ / YouTube / Claude / Gemini / Spotify / TikTok / Wikipedia / Bilibili 共 10 项实际解锁判定（含地区与全解锁/部分等级）、单连接 1.5MB 下载速度、512KB POST 上传速度、3 次延迟丢包率、SSH 22 回连检测、EDNS DNS 解析区域，以及地区一致性。 |
| 订阅与导出 | `clash.yaml`、`clash-lite.yaml`、`clash-stable.yaml`、`clash-pure.yaml`、`clash-ai.yaml`、`clash-media.yaml`、`clash-asia.yaml`、`clash-fast.yaml`、`clash-asia-fast.yaml`、`v2ray.txt`、`shadowrocket.txt`、`surge.conf`、`surfboard.conf`、`quantumultx.conf`、`loon.conf`、`shadowrocket.conf`、`stash.yaml`、`egern.yaml`、`xray.json`、`uri.txt`、`singbox.json`、`proxies.json`（固定配置格式内置 PROXY/AUTO/地区策略组与 CN 直连规则）；页面「定制订阅」可按地区、协议、连存、纯净度、平台解锁、名称包含/排除关键词（可切正则表达式）、上传/丢包/SSH 22/DNS 区域门槛、7 种排序、13 个占位符重命名模板、6 种分流规则模板（国内直连 / AI·流媒体·社交分流 / 仅 AI 类 / 仅流媒体 / 仅社交通信 / 全局）与数量组合导出 12 种客户端格式，转换在浏览器本地完成。 |
| 页面 | 8 个视图：总览、节点、地区、体检、订阅、IP 自检、安卓端、问答；多选筛选 + 平台解锁/下载/上传/丢包/SSH 22/DNS 区域筛选、场景预设（AI 全通 / 看流媒体 / 社交 / 高纯净 / 稳定 / 低延迟 / 高速优先 / 本轮新增）、亮/暗主题切换、节点弹窗（含下载/上传速度、丢包、SSH 22、DNS 解析区域、单节点分享二维码与平台解锁明细）、订阅二维码（本地打包 MIT `qrcode-generator`）、24 小时存活条、可分享筛选 hash。 |
| 自动发现 | GitHub 仓库 / 代码搜索 + 非 GitHub 站点、Bing 搜索与外链；候选源要经过同一套解析与 Mihomo 抽样实测，存活率达标才入库；停更或失效的自动网页源会自动清掉。 |
| 智能订阅 `/sub` | Cloudflare Worker 按客户端 User-Agent 自动分发 Clash / Surge / Shadowrocket / Stash / Quantumult X / Loon / sing-box / v2rayN / Xray 等 21 种固定订阅文件，支持 `?format=` 指定（含 `shadowrocket-txt` 直出 `shadowrocket.txt`）与浏览器打开重定向。 |
| 节点对比 | 节点卡/弹窗点「⇄ 对比」，最多并排对比 2 个节点的 15 项指标（延迟、纯净度、下载/上传、丢包、SSH 22、DNS 区域、解锁、出口 IP 等），保存在本机浏览器，也可复制 `#nodes?cmp=...` 对比链接分享。 |
| 定制导出 | 定制订阅支持 12 种客户端格式：Clash / Mihomo YAML、sing-box JSON、Surge、Surfboard、Quantumult X、Loon、Shadowrocket、Stash、Egern、Xray JSON、URI 明文、v2ray / Shadowrocket Base64 分享链接；URI 与 Base64 输出保持纯链接/纯 Base64，不插入注释头以免破坏客户端解析；浏览器本地转换。 |
| 自定义过滤脚本 | 定制订阅可选 JS 过滤表达式（节点对象 `n`，返回真值保留），例如 `n.region_code === "US" && n.delay_ms <= 200`；浏览器本地执行，默认留空不启用，语法/运行错误直接提示。 |
| 可选刷新 Webhook | GitHub Actions Secrets 配 `REFRESH_WEBHOOK_URL` 后，每轮刷新提交同步完推送摘要，支持通用 JSON / 飞书 / Discord；不配置零影响、发送失败不阻断刷新。 |
| 生成后自检 | 每轮发布前运行 `collector/selfcheck.py`：校验全部 22 个固定产物的 JSON/YAML 可解析、策略组与规则完整、真实节点/链接数量与 `data.json` 元数据一致、页面内嵌快照与 `data.json` 一致；异常直接阻断提交与部署。订阅页展示的是每轮实际 kept 数量，不再按协议类型估算。 |
| 本机复测与源健康 | 「IP 自检」新增浏览器端本机网络复测：直连 Cloudflare 公开端点测 3 次延迟/抖动、1.5MB 单连接下载、512KB 上传，自动换算与本站采集机节点均速的倍数并给出高于/接近/低于对照，支持复制结果；页脚「源健康」显示正常源/网页源统计，并与上一轮逐源对比新增失败/恢复/持续失败，失败源可悬停看错误原因；移动端节点/对比/二维码弹窗改为底部面板（安全区适配）。 |
| 安卓端 | 独立 WebView 客户端 v0.14.0：一键唤起 Clash、系统分享订阅、保存定制配置、离线重试与壳版本更新提示；v0.11.0 起使用固定发布签名，可直接覆盖升级。 |

完整能力覆盖矩阵与自主执行队列见 [docs/REFERENCES-PARITY.md](docs/REFERENCES-PARITY.md)、[docs/PARITY-MASTER-PLAN.md](docs/PARITY-MASTER-PLAN.md)。

## 数据流

```mermaid
flowchart LR
    A["公开订阅源<br/>300+ GitHub / 网页 / 每日文章"] --> B["采集与清洗<br/>YAML · Base64 · 分享链接"]
    B --> C["Mihomo 逐节点实测<br/>延迟 · 存活"]
    C --> D["真实出口归属<br/>Cloudflare trace"]
    D --> E["节点体检<br/>出口 IP · 纯净度 · 12 项服务 · 10 项解锁 · 下载速度"]
    E --> F["生成快照与订阅<br/>data.json · 多格式订阅 · 子集订阅"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["GitHub Actions<br/>每 30 分钟刷新 · 三端同步"]
```

## 快速使用

1. 打开 <https://nodepulse.badhope.top/>，点「一键导入 Clash」或复制订阅地址到 Clash Verge Rev / Clash Meta for Android / FlClash。
2. sing-box 用户直接导入 <https://nodepulse.badhope.top/singbox.json>，或在「订阅」页按需定制一份。
3. 安卓手机可在页面「安卓端」下载 APK；WebView 客户端只承载本站页面与下载，不内置任何节点配置。

## 本地运行

需要 **Python 3.11+**、**Node.js 18+**（运行仓库内置的 submorph 转换引擎）和可执行的 **Mihomo**。`site/vendor/submorph/` 已随仓库提供，不需要 `npm install`，也不会联网下载转换组件。

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
python3 collector/selfcheck.py --site site
```

常用参数：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--project-root` | 脚本上级目录 | 项目根目录，输出到其下的 `site/` |
| `--mihomo` | `MIHOMO_BIN` 环境变量 | Mihomo 可执行文件路径 |
| `--timeout-ms` | `4000` | 单节点延迟探测超时 |
| `--workers` | `256` | 并发探测线程数 |
| `--max-alive` | `200` | 最多保留的存活节点数 |

如果所有源都请求失败，或没有任何节点通过探测，脚本会保留上一版订阅与页面数据并返回非零，不会用空结果覆盖线上。

## 项目结构

```text
collector/                    采集、清洗、测速、体检、自动发现与产物校验
  collect.py                  采集入口与兼容门面（原单文件已按职责拆分）
  regions.py                  国家/地区命名、节点名地区推断与 IP 地理定位
  sources.py                  来源目录加载、抓取、网页/文章源解析与分享链接解析
  normalize.py                节点清洗、字段规范化与去重
  probes.py                   Mihomo 探测生命周期、延迟复测与出口国家检查
  quality.py                  出口 IP/欺诈分/纯净度、解锁、测速、SSH/DNS 体检与汇总
  history.py                  地区配额挑选、历史回收池与 48 轮节点历史
  snapshot.py                 快照构建、HTML 注入与静态资源版本查询串/页脚版本打标
  outputs.py                  22 个固定产物生成、共享策略组/规则与真实计数元数据
  selfcheck.py                生成后自检门禁（解析、策略组/规则、数量、快照/资源版本一致性）
  sources_builtin.json        290 个内置 GitHub 订阅源目录
  submorph_client.py          常驻 Node/submorph 转换客户端
  version.py                  版本号单一真源
  unlock.py                   平台解锁、下载/上传测速、DNS 区域与 SSH22 探测
  discover.py                 GitHub 新源发现
  discover_web.py             网页 / 每日文章源发现
  submorph_bridge.mjs         常驻 Node 桥（调用内置 submorph 引擎）
  tests/                      离线单测（含自检门禁与输出契约测试）
site/                         静态站点与生成产物（index.html、data.json、订阅）
  assets/                     页面样式与 8 个按顺序加载的 classic 脚本模块（core / overview / nodes / node / ip / status / custom / shell），index.html 引用自动带 ?v=<快照版本>
  vendor/submorph/            内置开源转换引擎（MIT，WASM）
  _headers                    Cloudflare Pages 缓存与安全响应头
android/                      安卓 WebView 客户端（Gradle + Java）
.github/workflows/            refresh / discover / android / cloudflare 部署
ops/cloudflare-scheduler/    Cloudflare Worker Cron（每 30 分钟触发刷新、每天 3 次触发发现）
docs/                         数据源清单、开源参考审计、截图与品牌素材
CHANGELOG.md                  更新记录
```

## 文档与更多

- [数据源清单](docs/SOURCES.md)
- [更新记录](CHANGELOG.md)
- [繁體中文](README.zh-TW.md) · [English](README.en.md) · [日本語](README.ja.md) · [한국어](README.ko.md) · [Русский](README.ru.md)
- [MIT License](LICENSE)

## 免责声明

- 免费公共节点极不稳定，可能几分钟后就失效，这是常态而不是故障。
- 不要在这些节点上登录敏感账号、输入密码或验证码、绑卡或进行支付。
- 本项目仅用于学习网络工具与自动化采集，请遵守所在地区的法律法规与网络使用约定。

## 许可证

[MIT](LICENSE) © 2026 badhope