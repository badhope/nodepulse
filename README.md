<p align="center">
  <img src="docs/assets/logo.svg" alt="NodePulse · 节点脉搏" width="96">
</p>

<h1 align="center">NodePulse · 节点脉搏</h1>

<p align="center"><b>每 30 分钟，只留下还活着的节点。</b></p>

<p align="center">
  <b>简体中文</b> · <a href="README.zh-TW.md">繁體中文</a> · <a href="README.en.md">English</a> · <a href="README.ja.md">日本語</a> · <a href="README.ko.md">한국어</a> · <a href="README.ru.md">Русский</a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img alt="站点在线" src="https://img.shields.io/badge/site-online-17352d?style=flat-square"></a>
  <a href="https://github.com/badhope/nodepulse/releases"><img alt="Release" src="https://img.shields.io/github/v/release/badhope/nodepulse?style=flat-square&color=c45a38"></a>
  <a href="https://github.com/badhope/nodepulse/actions/workflows/refresh.yml"><img alt="每 30 分钟自动刷新" src="https://img.shields.io/github/actions/workflow/status/badhope/nodepulse/refresh.yml?branch=main&style=flat-square&label=refresh"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-17352d?style=flat-square"></a>
</p>

<p align="center">
  <a href="https://nodepulse.badhope.top/"><img src="docs/screenshots/demo.gif" alt="NodePulse 实拍演示：总览、节点筛选、体检详情、订阅定制与 IP 自检" width="880"></a>
  <br>
  <sub>线上实拍：总览 → 节点筛选 → 体检详情 → 订阅定制 → IP 与网速自检</sub>
</p>

**NodePulse** 每 30 分钟从 **370+ 个公开订阅源**收集 Clash 节点，用 Mihomo 逐个实测，只留下还活着的那些；再给出真实出口、纯净度、12 项服务连通、10 项平台解锁、下载/上传测速、SSH 22 与 DNS 解析区域体检，最后生成 **22 份**可直接导入常见客户端的订阅。

不卖流量，不推机场，也不托管节点。只把公开源里真正还能用的节点整理出来。

## 立即试试

| 入口 | 地址 |
| --- | --- |
| 🌐 在线体验 | **<https://nodepulse.badhope.top/>**（备用：<https://nodepulse.pages.dev/>） |
| ⚡ 智能订阅 | `https://nodepulse.badhope.top/sub`（按客户端自动选格式，也可用 `?format=surge` 指定） |
| 🧩 Clash / Mihomo | `https://nodepulse.badhope.top/clash.yaml` |
| 📦 sing-box | `https://nodepulse.badhope.top/singbox.json` |
| 🤖 安卓客户端 | <https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk>（v0.23.0，固定签名可直接覆盖升级） |

<details>
<summary><b>更多固定订阅（12 种格式 · 6 套分流模板 · 页面内本地定制）</b></summary>

| 订阅 | 地址 | 适合谁 |
| --- | --- | --- |
| 轻量 | `/clash-lite.yaml` | 延迟最低的前 30 个节点 |
| 稳定优先 | `/clash-stable.yaml` | 连续存活 ≥ 2 轮 |
| 纯净优先 | `/clash-pure.yaml` | 纯净度 B 级及以上（≥ 60） |
| AI 全通 | `/clash-ai.yaml` | ChatGPT 全解锁 + Claude + Gemini 可用 |
| 流媒体全通 | `/clash-media.yaml` | Netflix + Disney+ 全解锁 + YouTube + TikTok 可用 |
| 亚洲专线 | `/clash-asia.yaml` | 香港 / 台湾 / 日本 / 韩国 / 新加坡 / 澳门 |
| 高速优先 | `/clash-fast.yaml` | 下载测速 ≥ 1.5 MB/s |
| 亚洲高速 | `/clash-asia-fast.yaml` | 亚洲节点且下载测速 ≥ 1.5 MB/s |
| 通用 Base64 | `/v2ray.txt` | v2rayN / Shadowrocket / NekoBox |
| 固定客户端配置 | `/surge.conf`、`/surfboard.conf`、`/quantumultx.conf`、`/loon.conf`、`/shadowrocket.conf`、`/shadowrocket.txt`、`/stash.yaml`、`/egern.yaml`、`/xray.json`、`/uri.txt`、`/proxies.json` | 对应客户端直接导入 |

以上地址都接在 `https://nodepulse.badhope.top` 后面。网页「订阅」页还能按地区、协议、纯净度、平台解锁、测速、SSH 22、DNS 区域和关键词自由筛选，套用 6 种分流规则模板（国内直连 / AI·流媒体·社交分流 / 仅 AI / 仅流媒体 / 仅社交 / 全局），重命名并导出 12 种格式；转换全部在浏览器本地完成。

</details>

## 为什么值得一试

- **真测，不玩虚的**：每个节点都由 Mihomo 请求 `generate_204`，名字看不出地区的再查真实出口；上一轮存活名单和 6 轮历史回收池还会复测召回，通过才回到列表。
- **体检项拉满**：真实出口 IP、ISP / ASN、机房或住宅、A–D 纯净度、12 项服务连通、10 项平台解锁、单连接 1.5MB 下载与 512KB 上传、丢包、SSH 22、EDNS DNS 区域、48 轮存活与延迟历史，地区与出口不一致会单独标出。
- **全自动无人值守**：每 30 分钟刷新、每 8 小时自动发现新源；生成后由 `selfcheck.py` 校验 22 份产物数量与策略组，失败直接阻断提交；通过后自动部署 Cloudflare Pages 并同步 GitHub / Gitee / GitCode。
- **浏览器里就能定制**：场景预设（AI 全通 / 看流媒体 / 社交 / 高纯净 / 稳定 / 低延迟 / 高速 / 本轮新增）、多选筛选、节点对比（2 个节点 × 15 项指标）、JS 过滤表达式、分享链接与二维码；数据不上传服务器。
- **手机端也完整**：亮 / 暗主题、节点与对比底部面板、离线重试、壳版本更新提示；安卓 WebView 客户端 v0.23.0 支持一键唤起 Clash、系统分享和保存定制订阅。

## 实拍截图

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/overview.webp" alt="NodePulse 总览"><br><sub><b>总览</b> · 存活节点、纯净分、地区分布与 48 轮存活趋势</sub></td>
    <td width="50%"><img src="docs/screenshots/nodes.webp" alt="NodePulse 节点列表"><br><sub><b>节点</b> · 场景预设、多选筛选与每个节点的体检摘要</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/node-detail.webp" alt="NodePulse 节点体检详情"><br><sub><b>体检详情</b> · 出口、纯净度、解锁、测速、SSH 22、DNS 与 24h 趋势</sub></td>
    <td><img src="docs/screenshots/subscribe.webp" alt="NodePulse 订阅与定制导出"><br><sub><b>订阅与定制</b> · 12 种格式、6 套规则模板、筛选与重命名</sub></td>
  </tr>
  <tr>
    <td><img src="docs/screenshots/ipcheck.webp" alt="NodePulse IP 自检与本机网速复测"><br><sub><b>IP 自检与本机复测</b> · 出口对照，真实测下载 / 上传 / 延迟</sub></td>
    <td><img src="docs/screenshots/download.webp" alt="NodePulse 安卓客户端"><br><sub><b>安卓端</b> · v0.23.0 轻量 WebView 壳，固定签名覆盖升级</sub></td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/mobile.webp" alt="NodePulse 手机端总览" width="260">
  &nbsp;&nbsp;&nbsp;
  <img src="docs/screenshots/mobile-node.webp" alt="NodePulse 手机端节点底部面板" width="260">
  <br>
  <sub>手机端自适应 · 节点详情底部面板</sub>
</p>

## 它是怎么工作的

```mermaid
flowchart LR
    A["370+ 公开订阅源<br/>GitHub / 网页 / 每日文章"] --> B["采集与清洗<br/>YAML · Base64 · 分享链接"]
    B --> C["Mihomo 逐节点实测<br/>延迟 · 存活"]
    C --> D["真实出口归属<br/>地区 · 纯净度 · 解锁 · 测速"]
    D --> E["生成快照与 22 份订阅<br/>data.json · 多格式 · 子集"]
    E --> F["selfcheck 门禁<br/>数量 · 策略组 · 快照一致性"]
    F --> G["Cloudflare Pages<br/>nodepulse.badhope.top"]
    F --> H["每 30 分钟自动刷新<br/>GitHub / Gitee / GitCode 同步"]
```

## 核心能力

| 模块 | 说明 |
| --- | --- |
| 采集与实测 | 并发拉取 GitHub 仓库、网页直链和每日文章源；支持 Clash YAML、Base64、`vless` / `vmess` / `trojan` / `ss` / `hysteria2` / `tuic`；去重、过滤私网地址；Mihomo 延迟探测，按真实出口归类，地区保底 + 软配额。 |
| 节点体检 | 出口 IP、地区、ISP / ASN、IP 类型、由欺诈分换算的 A–D 纯净度、12 项服务连通与 10 项平台解锁（含地区与全解锁 / 部分等级）、下载 / 上传测速、丢包、SSH 22、EDNS DNS 解析区域、地区一致性、48 轮历史。 |
| 订阅与导出 | 22 份固定产物 + `/sub` 智能分发（21 种客户端分流）；页面内定制支持 12 种格式、6 种分流模板、7 种排序、13 个占位符重命名、JS 过滤表达式和自定义数量，全部浏览器本地完成；URI / Base64 输出保持纯链接，避免客户端解析失败。 |
| 页面体验 | 8 个视图：总览、节点、地区、体检、订阅、IP 自检、安卓端、问答；亮 / 暗主题、场景预设、多选筛选、2 节点 × 15 项对比、二维码与可分享筛选链接、页脚源健康对比。 |
| 自动化与门禁 | 每 30 分钟刷新、每 8 小时发现新源；22 份产物先过 `selfcheck.py`（JSON / YAML 可解析、策略组 / 规则完整、真实数量与元数据一致、内嵌快照一致），异常阻断提交与部署；全源失败时保留上一版不覆盖线上。 |
| 安卓客户端 | 轻量 WebView 壳 v0.23.0（Android 8.0+）：一键唤起 Clash、系统分享订阅、保存定制配置到下载目录、离线重试、壳版本更新提示；v0.11.0 起固定发布签名，可直接覆盖升级。 |

## 本地运行

需要 **Python 3.11+**、**Node.js 18+** 和可执行的 **Mihomo**；`site/vendor/submorph/` 已内置开源转换引擎，无需 `npm install`。

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
python3 -m unittest discover -s collector/tests -v
python3 collector/selfcheck.py --site site
```

常用参数：`--mihomo`（或 `MIHOMO_BIN`）、`--timeout-ms 4000`、`--workers 256`、`--max-alive 200`。更完整的数据源、架构与开源参考对标见下方文档。

## 文档

- [更新记录 CHANGELOG](CHANGELOG.md)
- [数据源清单](docs/SOURCES.md)
- [开源参考对标与能力矩阵](docs/REFERENCES-PARITY.md)
- [自主执行计划](docs/PARITY-MASTER-PLAN.md)
- [MIT License](LICENSE)

## 免责声明

免费公共节点极不稳定，几分钟后失效是常态。请不要在这些节点上登录敏感账号、输入密码或验证码、绑卡或支付。本项目仅用于学习网络工具与自动化采集，请遵守所在地区的法律法规与网络使用约定。
