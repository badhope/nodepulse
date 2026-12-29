# NodePulse · 节点脉搏

把公开订阅源里的 Clash 节点收集起来，筛掉沉睡的，留下还在呼吸的。

NodePulse 是一个自动刷新的免费节点站：每 30 分钟从 300+ 个公开订阅源拉取节点（GitHub 仓库 + 非 GitHub 节点站/每日文章；GitHub 自动发现任务每天补充通过探测的新源），合并去重，用 Mihomo 逐节点测延迟，只发布存活的节点，并顺手给每个存活节点做一次体检（出口 IP、纯净度、服务连通），同时生成可以直接导入 Clash / Mihomo / 通用分享链接客户端的订阅文件。

- 站点：https://nodepulse.badhope.top/ （旧地址 https://badhope.github.io/nodepulse/ 自动跳转）
- Cloudflare Pages 镜像：https://nodepulse.pages.dev/ （2026-12-29 起，与 GitHub Pages 同源同一份 `site/`）
- Clash 订阅：https://nodepulse.badhope.top/clash.yaml
- 轻量订阅（延迟最低的前 30 个）：https://nodepulse.badhope.top/clash-lite.yaml
- 稳定优先订阅（连存 ≥ 2 轮）：https://nodepulse.badhope.top/clash-stable.yaml
- 纯净优先订阅（纯净度 B 级及以上）：https://nodepulse.badhope.top/clash-pure.yaml
- 通用链接订阅（Base64，v2rayN / Shadowrocket / NekoBox 等）：https://nodepulse.badhope.top/v2ray.txt
- sing-box 固定配置：https://nodepulse.badhope.top/singbox.json
- 安卓客户端 APK：https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk （v0.11.0，说明见页面「安卓端」）
- 版本：v0.12.0

## 它做什么

1. 并发拉取 300+ 个公开订阅源（GitHub 仓库 + 非 GitHub 节点站/每日文章），支持 Clash YAML、Base64 编码的订阅，以及 `vless://` / `vmess://` / `trojan://` / `ss://` / `hysteria2://` / `tuic://` 分享链接（含 Base64 包裹的链接列表），链接会先转换成 Clash 节点再统一去重。
2. 清洗节点名称，过滤私网/本机地址，按协议指纹去重，并保证节点名唯一。
3. 生成临时 Mihomo 配置，通过本地控制接口逐节点探测 `https://www.gstatic.com/generate_204`；个别格式有问题的节点会让 Mihomo 拒绝启动，脚本会自动剔除错误日志里点名的节点后重试。
4. 名字里看不出地区的存活节点，取延迟最低的前 300 个用服务器 IP 通过 ip-api.com 批量归属补全地区；ip-api 超时或限流时自动回退到 ipwho.is（HTTPS、免密钥）逐个查询，地区名统一用中文。只查前 300 个是因为存活节点可能有几千个，全查会撞 ipwho.is 的限流、连带出口体检也查不到归属。
5. 地区按「真实出口」算：扩源后发现节点名里的地区经常是订阅源随手标的（实测七成对不上），于是挑选前先给每个「自称地区」里最快的 25 个存活节点（最多约 800 个）各开本地监听口访问 Cloudflare trace，测出真实出口国家；之后的地区保底、配额、地区视图与订阅分组都按出口国家，节点名里标的地区只记在 `claimed_region` 里用来判断「地区不一致」。
6. 选出存活节点（默认最多 200 个）：先给每个地区留 2 个保底名额，其余按延迟排序、每地区不超过软配额（20 个），避免单一国家刷屏、也避免扩源后小地区被全部挤掉；同一 `server:port` 只保留延迟最低的一个，「其他/未知」不占名额（除非命名地区不足 200 个）；并按 `type|server|port` 指纹对比上一轮快照，记录每个节点连续存活的轮数 `streak`。
7. 给每个存活节点做一次「体检」：
   - 每 50 个节点起一个临时 Mihomo，并为每个节点开一个本地 mixed 监听口，固定走该节点访问 Cloudflare trace，取真实出口 IP 与出口国家；
   - 用出口 IP 查 ip-api（ISP、ASN、机房 `hosting` / 代理 `proxy` / 移动 `mobile` 标记）；
   - 抓 Scamalytics 公开页面的欺诈分（0–100，越低越干净），换算成 `纯净度 = 100 − 欺诈分`，分 A（≥80）/ B（≥60）/ C（≥40）/ D 四档；抓不到分数时按机房 −35、代理 −25 粗估；
   - 通过 Mihomo 的 delay 接口让节点依次请求 Google、YouTube、GitHub、ChatGPT、Claude、Gemini、Netflix、Disney+、TikTok、Spotify、Telegram、X，返回 200 / 204 记为可通（只说明能打开，不代表会员或全区解锁）；
   - 对比出口国家与节点名里标的地区（`claimed_region`），记录「地区不一致」标记；弹窗里会写明节点名标的是哪、实测出口在哪。
8. 重命名成 `US-01`、`DE-01` 这样的短名，并写出一份按地区分组的 `clash.yaml`：
   - `PROXY`：手动总入口，含 `AUTO`、各地区分组与 `DIRECT`
   - `AUTO`：全部节点自动测速
   - `🇺🇸 美国`、`🇩🇪 德国`……：每个地区一个 url-test 分组
   - 规则：国内域名 / `GEOIP,CN` 直连，其余走 `PROXY`
9. 另写多份订阅与导出文件：
   - `clash-lite.yaml`：延迟最低的前 30 个节点；
   - `clash-stable.yaml`：只保留连续存活 ≥ 2 轮的节点；
   - `clash-pure.yaml`：只保留纯净度 B 级及以上（≥60 分）的节点；
   - `v2ray.txt`：Base64 编码的通用分享链接（vless / vmess / trojan / ss / hysteria2 / tuic，跳过 wireguard 与裸 http/socks）；
   - `singbox.json`：固定地址的 sing-box JSON 配置（PROXY selector / AUTO 与各地区 urltest / mixed 入站 127.0.0.1:2080 / 国内域名直连 + final PROXY；由仓库内置的开源 submorph 引擎生成，支持 vless / vmess / trojan / ss / hysteria2 / tuic / http / socks / anytls / wireguard / snell 等，无法转换的节点自动跳过）；
   - `proxies.json`：仅页面「定制订阅」按需读取的原始节点配置（不在首页内嵌）。
10. 写入 `site/data.json`（含源状态、节点明细、连续存活轮数、节点级 `hist` 48 轮存活与 `lat` 48 轮延迟历史、体检汇总和最近 48 次 / 24 小时存活历史），同时把快照嵌入 `site/index.html`，页面即使不能 `fetch` 也能先显示上一轮结果。
11. 刷新时钟：只用 GitHub Actions 自带的 `schedule`（cron `7,37 * * * *`，每 30 分钟一轮），把运行摘要写进 Actions 页面，并把 `site/` 同时发布到 GitHub Pages 与 Cloudflare Pages（`nodepulse.pages.dev`，refresh 中的 `cloudflare` job；也可手动触发 `Deploy Cloudflare Pages`）；不占用任何外部服务器。GitHub 免费调度在高峰期可能延迟或跳过，页面顶部会如实显示上次刷新时间；每次刷新提交后 workflow 会用仓库 Secrets 把 `main` 自动镜像到 Gitee / GitCode。
12. 自动发现新源：`collector/discover.py` + `collector/discover_web.py` + `.github/workflows/discover.yml` 每 8 小时（北京时间约 10:23 / 18:23 / 02:23）跑一次：
   - **GitHub 源**：仓库搜索（常见中英文关键词/topic，最近 60 天推送）+ 代码搜索（常见订阅文件名），跳过已有源；对候选仓库抓树挑最多 3 个订阅文件，用同一套解析器清洗，再把每份文件的抽样 30 个节点交给 Mihomo 实测；有效节点 ≥ 15 且抽样存活 ≥ 2（存活率 ≥ 5% 或存活 ≥ 5）的文件才写入 `collector/sources_auto.json`。
   - **非 GitHub 网页源**：从 `collector/web_candidates.json` 站点种子、Bing 公开搜索结果和现有网页源的外链里收集候选站点，自动识别「固定订阅直链」或「每日带日期文章 + 当日订阅链接」并反推 `article_pattern` / `sub_pattern`，走与采集器相同的解析/去重/Mihomo 抽样探活门槛后写入 `collector/sources_web_auto.json`；停更（文章超 3 天）、文章失效或 404/410 的自动网页源会被自动清理。当前自动发现并通过门槛的新站：NodeToolbox（`nodetoolbox.net/free-nodes/`）、ClashSuburl（`clashsuburl.com/free-nodes/`）。
   - 发现流程的变更会自动提交、镜像三端并派发一次 refresh；总源数由 `site/data.json` 与页面动态展示（审计时已从 352 增至 367 = 291 内置 + 59 GitHub 自动 + 8 手工网页 + 9 自动网页，自动发现会继续补充）。

## 页面

- 纸色与墨绿、衬线标题的单文件页面，不依赖前端框架（「定制订阅」导出 Clash YAML 时按需加载 `js-yaml@4.1.0`，失败回退 cdnjs；分享链接 / sing-box 导出按需加载仓库自带的 `submorph` WASM 引擎，离线可用）；整理成「平台」布局：吸顶顶栏 + 八个视图（`#overview` 总览 / `#nodes` 节点 / `#regions` 地区 / `#check` 体检 / `#subscribe` 订阅 / `#ipcheck` IP 自检 / `#download` 安卓端 / `#faq` 问答），用 hash 路由切换，移动端页签横向滚动，安卓手机访问时顶部会提示下载安卓客户端。
- 顶栏常驻品牌、页签、自动采集状态（上次刷新相对时间，超过 2 小时标红）与「↻ 刷新」按钮；每 5 分钟自动重新读取 `data.json`。
- 总览：五张 KPI（当前存活 + 存活率/累计收集/本轮新增与掉线、连存 2 轮+、平均纯净分、覆盖地区、平均延迟）、源健康（正常/失败源数量）、常用操作（一键导入 Clash / 复制订阅 / 下载 clash.yaml / 复制轻量订阅 / 查看体检）、存活趋势条（最近 24 小时 / 48 次采集，悬停看时间与数量）、地区分布胶囊（点一下直接跳到节点视图并带上该地区筛选，右上角「按地区看 →」进地区视图）、纯净度分布（A/B/C/D 横条，点击按等级筛选）、服务连通胶囊（点一下按服务筛选）、最干净的 6 个节点、快照概况。
- 节点：地区与协议筛选改为多选菜单（勾选多个地区/协议、显示计数、可一键清空，菜单内即选即筛，hash 用逗号拼接如 `region=美国,日本&type=vless,vmess`）；顶部「按场景直接选」（AI 助手 / 看流媒体 / 社交通 / 高纯净 / 稳字优先 / 低延迟 / 本轮新增，点一下筛出对应节点并给出 Top 3 推荐卡，可复制节点名或打开体检）；搜索（名称 / 地区 / IP / ASN / 协议 / 服务）、地区 / 协议 / 纯净度 / 稳定度 / 国内估算上限筛选与排序、单节点本地收藏（☆/★，仅 localStorage）与「只看收藏」；当前筛选汇总条可一键清空；卡片显示「连存 N 轮」/「本轮新增」、纯净度徽章、近 24 小时 48 格存活小竖条（悬停看存活轮数/百分比）、「可通 8/12 · Google / YouTube …」摘要，点击卡片或「体检详情」弹出体检弹窗（出口 IP、出口地区、IP 类型、ISP / ASN、欺诈分、纯净度、延迟、连存轮数、近 24 小时存活条、近 24 小时延迟趋势、协议与服务器、单节点「复制分享链接 / 复制 Clash 单节点配置 / 复制 sing-box 单节点配置」、12 项服务连通明细，地区不一致时单独提示）。
- 地区：四张概况卡（覆盖地区 / 节点最多 / 国内估算最低 / 纯净分最高），地区卡片额外显示本轮新增数，可按节点数、平均延迟、平均纯净分、名称排序；每张地区卡片展示节点数、平均延迟、最低延迟、平均纯净分、平均可通服务数、A 级与地区不一致数量，点卡片直接跳到节点视图并带上该地区筛选。
- 体检：已测出口 / 平均纯净分 / A 级纯净 / 地区不一致四项指标，12 项服务连通进度条（点击按服务筛选排行），纯净度排行（可按纯净度从高到低 / 从低到高 / 延迟从低到高 / 可通服务从多到少排序，可按等级、服务、只看地区不一致筛选，分页 50 条），以及「节点名与出口地区对不上」清单（点胶囊看体检）。
- 视图筛选状态写入 hash 查询串，可分享、可收藏、可前进后退：`#nodes?region=美国,日本&type=vless,vmess&grade=A&service=chatgpt&streak=2&sort=purity&q=…`、`#check?grade=A&service=netflix&sort=delay&mismatch=1`、`#regions?sort=delay`；点页签本身会回到默认筛选。
- 订阅：固定订阅地址与「一键导入 Clash」（`clash://install-config?url=…`，支持 Clash Verge Rev / Clash Meta for Android / FlClash 等）及复制 / 下载按钮、轻量订阅（同样可一键导入）、三步导入说明、分组说明；新增更多订阅格式（stable / pure / v2ray.txt / singbox.json 的复制与下载）、浏览器端「定制订阅」（按地区/协议/连存/纯净度/数量筛选后，可选导出 Clash / Mihomo YAML 或 sing-box JSON：sing-box 版自动生成 selector（PROXY）、urltest（AUTO + 各地区）、mixed 入站 127.0.0.1:2080 与国内域名直连规则，支持 vless / vmess / trojan / ss / hysteria2 / tuic / http / socks / anytls / wireguard / snell 等，无法转换的节点提示跳过数量，下载对应文件或复制全文，不经过服务器；转换由内置的开源 submorph 引擎离线完成（WASM 首次按需加载））、按客户端分组的导入教程（安卓优先：FlClash / Clash Meta / 安卓客户端，其次桌面、iOS 与常见故障）。
- IP 自检：浏览器直连 `ipwho.is`（限流/失败时回退 `ipapi.is`），显示当前出口 IP、国家/地区（含中文名和国旗）、城市、ISP/ASN、IP 类型与检测来源；可选一个页面节点做对照，判断代理是否生效、出口地区是否一致；附带 WebRTC 出口泄露提示；说明本站不中转、不保存。
- 安卓端：独立的下载页（不是下载订阅文件），提供固定下载地址 `https://github.com/badhope/nodepulse/releases/latest/download/nodepulse-android.apk`、版本/大小/兼容说明、三步安装教程、客户端做什么/不做什么与更新方式；壳内（v0.11.0 起固定发布签名）通过 `appVersion()` 桥与 UA 版本号检测新壳版本，发现过期时在页面底部弹出更新提示条（可跳外部浏览器下载 APK / 稍后；v0.8.0 及更早版本会提示先卸载旧版再安装），并支持保存 `.json` 定制订阅；与「一键导入 Clash」「定制订阅保存」「IP 自检」串联。
- 问答：20 条常见问题（新增多选筛选与 Clash/sing-box 导出、自动发现与每日文章源新鲜度保护、收藏与本轮新增、24 小时存活条与单节点分享、IP 自检、安卓客户端、自动抓取频率与门槛、延迟口径与本地差异）。
- 点击节点名可复制名称；所有视图移动端自适应。

## 本地运行

需要 Python 3.11+、Node.js 18+（运行仓库内置的开源 submorph WebAssembly 转换引擎）与可执行的 Mihomo。首次安装 Python 依赖后即可运行；`site/vendor/submorph/` 已随仓库提供，无需 `npm install` 或联网下载转换组件。

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 200
```

常用参数：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--project-root` | 脚本上级目录 | 项目根目录，输出到其下的 `site/` |
| `--mihomo` | `MIHOMO_BIN` 环境变量 | Mihomo 可执行文件路径 |
| `--timeout-ms` | `4000` | 单节点延迟探测超时 |
| `--workers` | `256` | 并发探测线程数（7 万级候选需要更高并发，实测 64 → 192 → 256 逐级提速） |
| `--max-alive` | `200` | 最多保留的存活节点数 |

如果所有订阅源都请求失败，或者没有任何节点通过探测，脚本会保留上一版 `clash.yaml` 与页面数据并返回非零，不会用空结果覆盖线上订阅。

## 目录

```
collector/collect.py          采集、去重、Mihomo 探测与写出
collector/submorph_bridge.mjs 常驻 Node 桥：调用内置 submorph 引擎做分享链接解析/导出与 sing-box 转换
collector/discover.py         自动发现 GitHub 新订阅源并抽样探测（写入 sources_auto.json）
collector/discover_web.py     自动发现非 GitHub 网页源：搜索/种子/外链 → 自动识别模式 → 抽样探测（写入 sources_web_auto.json）
collector/web_candidates.json 非 GitHub 候选站点种子（搜索与现有源外链之外的补充入口）
collector/sources_auto.json   自动发现通过门槛的 GitHub 源（提交进仓库，采集时与内置 SOURCES 合并）
collector/sources_web.json    手工维护的非 GitHub 网页源：direct 固定订阅 / article 每日文章解析
collector/sources_web_auto.json 自动发现通过门槛的非 GitHub 网页源（采集时自动并入）
collector/requirements.txt    Python 依赖
site/index.html               静态页面（内联样式与脚本）
site/vendor/submorph/          内置的开源 submorph 0.1.2（MIT，WASM + 浏览器 bundle，离线转换引擎）
site/data.json                最近一次采集快照（自动生成，含历史）
site/clash.yaml               Clash / Mihomo 订阅（自动生成）
site/clash-lite.yaml          轻量订阅：前 30 个最低延迟节点（自动生成）
site/clash-stable.yaml        稳定优先订阅：连存 ≥ 2 轮（自动生成）
site/clash-pure.yaml          纯净优先订阅：纯净度 ≥ 60（自动生成）
site/v2ray.txt                通用分享链接 Base64 订阅（自动生成）
site/singbox.json             sing-box JSON 固定订阅配置（自动生成）
site/proxies.json             定制订阅导出用的原始节点配置（自动生成）
android/                      安卓 WebView 客户端工程（Gradle，Java）
.github/workflows/refresh.yml 定时采集与 Pages 部署
.github/workflows/discover.yml 每 8 小时自动发现新源
.github/workflows/android.yml 构建 APK 并在 tag 发布 GitHub Release
```

本地跑一次自动发现（需要 `GITHUB_TOKEN` 与 Mihomo）：

```bash
GITHUB_TOKEN=... python3 collector/discover.py --mihomo /path/to/mihomo --max-candidates 20 --dry-run
python3 collector/discover_web.py --mihomo /path/to/mihomo --max-candidates 30 --dry-run
```

## 数据来源

- [ermaozi/get_subscribe](https://github.com/ermaozi/get_subscribe)
- [anaer/Sub](https://github.com/anaer/Sub)
- [ripaojiedian/freenode](https://github.com/ripaojiedian/freenode)
- [chengaopan/AutoMergePublicNodes](https://github.com/chengaopan/AutoMergePublicNodes)
- [peasoft/NoMoreWalls](https://github.com/peasoft/NoMoreWalls)
- [zhangkaiitugithub/passcro](https://github.com/zhangkaiitugithub/passcro)
- [ermaozi01/free_clash_vpn](https://github.com/ermaozi01/free_clash_vpn)
- [mahdibland/V2RayAggregator](https://github.com/mahdibland/V2RayAggregator)
- [ts-sf/fly](https://github.com/ts-sf/fly)
- [free18/v2ray](https://github.com/free18/v2ray)
- [Barabama/FreeNodes](https://github.com/Barabama/FreeNodes)（聚合）
- [Au1rxx/free-vpn-subscriptions](https://github.com/Au1rxx/free-vpn-subscriptions)
- [VPN-Subcription-Links/ClashX-V2Ray-TopFreeProxy](https://github.com/VPN-Subcription-Links/ClashX-V2Ray-TopFreeProxy)（聚合）
- [Ruk1ng001/freeSub](https://github.com/Ruk1ng001/freeSub)
- [shaoyouvip/free](https://github.com/shaoyouvip/free)
- [kooker/FreeSubsCheck](https://github.com/kooker/FreeSubsCheck)
- [haiwanai/free-nodes](https://github.com/haiwanai/free-nodes)
- [xyfqzy/free-nodes](https://github.com/xyfqzy/free-nodes)
- [lemonnova/free-clash-nodes](https://github.com/lemonnova/free-clash-nodes)
- [awesome-vpn/awesome-vpn](https://github.com/awesome-vpn/awesome-vpn)
- [zhuhaiuk/free-nodes](https://github.com/zhuhaiuk/free-nodes)
- [ghostLL/free-nodes](https://github.com/ghostLL/free-nodes)
- [sunmiao4458/free-proxy-airport](https://github.com/sunmiao4458/free-proxy-airport)
- [looomix/Node-Configs](https://github.com/looomix/Node-Configs)
- [0xRadikal/Free-v2ray-Configs](https://github.com/0xRadikal/Free-v2ray-Configs)
- [igareck/vpn-configs-for-russia](https://github.com/igareck/vpn-configs-for-russia)
- [rekt0ro/ProxyRift](https://github.com/rekt0ro/ProxyRift)
- [4n0nymou3/multi-proxy-config-fetcher](https://github.com/4n0nymou3/multi-proxy-config-fetcher)
- [cbusifabcap/daily_free_vpn](https://github.com/cbusifabcap/daily_free_vpn)
- [SnapdragonLee/SystemProxy](https://github.com/SnapdragonLee/SystemProxy)
- [freenodess/freenodess](https://github.com/freenodess/freenodess)
- [MustafaBaqer/VestraNet-Nodes](https://github.com/MustafaBaqer/VestraNet-Nodes)（`hysteria2://` 链接）
- [Alirewa/V2ray-Configs](https://github.com/Alirewa/V2ray-Configs)（分享链接）
- [mfuu/FreeProxies](https://github.com/mfuu/FreeProxies)（Base64 分享链接）
- [Firmfox/Proxify](https://github.com/Firmfox/Proxify)（`vless://` 链接）
- [jagger235711/V2rayCollector](https://github.com/jagger235711/V2rayCollector)（混合分享链接，约 9,600 条）
- [kort0881/vpn-vless-configs-russia](https://github.com/kort0881/vpn-vless-configs-russia)（`vless://` 链接）
- [nikita29a/FreeProxyList](https://github.com/nikita29a/FreeProxyList)（分享链接聚合）
- [ALIILAPRO/v2rayNG-Config](https://github.com/ALIILAPRO/v2rayNG-Config)（Base64 分享链接）
- [AmazingCoderA/PypsCFG](https://github.com/AmazingCoderA/PypsCFG)（分享链接）
- [pog7x/vpn-configs](https://github.com/pog7x/vpn-configs)（分享链接）
- [mirrorrepomagic/free-v2ray-public-list](https://github.com/mirrorrepomagic/free-v2ray-public-list)（`trojan://` 链接）
- [R3ZARAHIMI/tg-v2ray-configs-every2h](https://github.com/R3ZARAHIMI/tg-v2ray-configs-every2h)（分享链接）
- [kasesm/Free-Config](https://github.com/kasesm/Free-Config)（分享链接）
- [mehrdadmb2/V2ray_Sub](https://github.com/mehrdadmb2/V2ray_Sub)（分享链接）
- [Diversan313/apex-parser](https://github.com/Diversan313/apex-parser)（Clash YAML（存活筛选））
- [MahanKenway/Freedom-V2Ray](https://github.com/MahanKenway/Freedom-V2Ray)（分享链接）
- [svinakraft-maker/FlareFeed](https://github.com/svinakraft-maker/FlareFeed)（分享链接）
- [lanzm/MetaFetch](https://github.com/lanzm/MetaFetch)（Clash YAML）
- [share-daily/node](https://github.com/share-daily/node)（Clash YAML）
- [hamedcode/port-based-v2ray-configs](https://github.com/hamedcode/port-based-v2ray-configs)（`vless://` 链接）
- [myominn062-svg/mk-studio-vpn-service](https://github.com/myominn062-svg/mk-studio-vpn-service)（`ss://` 链接）
- [F0rc3Run/F0rc3Run](https://github.com/F0rc3Run/F0rc3Run)（分享链接）
- [MohammadBahemmat/V2ray-Collector](https://github.com/MohammadBahemmat/V2ray-Collector)（分享链接）
- [LeilaoMi/AutoMergePublicNodes-Optimized](https://github.com/LeilaoMi/AutoMergePublicNodes-Optimized)（Clash YAML）

<details>
<summary>v0.2.0 全量补漏新增的 238 个源（按去重后新增节点数从高到低）</summary>

- [happ-tmn/happ-tmn-subscriptions](https://github.com/happ-tmn/happ-tmn-subscriptions)（分享链接）
- [ovmvo/FreeSub](https://github.com/ovmvo/FreeSub)（Clash YAML）
- [ericyj23-pixel/clash-config](https://github.com/ericyj23-pixel/clash-config)（Clash YAML）
- [hamedmoradi70701-dotcom/Free-v2ray-Configs](https://github.com/hamedmoradi70701-dotcom/Free-v2ray-Configs)（Clash YAML）
- [596012613lzq-afk/node-sub](https://github.com/596012613lzq-afk/node-sub)（Clash YAML）
- [HotDrify/drifyconfigs](https://github.com/HotDrify/drifyconfigs)（分享链接）
- [clashfreenodecom/clashfreenode.com](https://github.com/clashfreenodecom/clashfreenode.com)（Clash YAML）
- [Egor09390/all-vpn-sub](https://github.com/Egor09390/all-vpn-sub)（分享链接）
- [SoliSpirit/v2ray-configs](https://github.com/SoliSpirit/v2ray-configs)（分享链接）
- [OlenniyPenis/ChaiVPN](https://github.com/OlenniyPenis/ChaiVPN)（分享链接）
- [zhiweide/clash-nodes](https://github.com/zhiweide/clash-nodes)（Clash YAML）
- [twj0/subseek](https://github.com/twj0/subseek)（分享链接）
- [nexterade/hikari-clash](https://github.com/nexterade/hikari-clash)（分享链接）
- [Andy181-github/Autoscrapefreenodes](https://github.com/Andy181-github/Autoscrapefreenodes)（Clash YAML）
- [cheshi888/freesub-v2](https://github.com/cheshi888/freesub-v2)（Clash YAML）
- [qjlxg/agg](https://github.com/qjlxg/agg)（Clash YAML）
- [idtheo/V2Ray-CleanIPs-Servers](https://github.com/idtheo/V2Ray-CleanIPs-Servers)（分享链接）
- [histeenn/VLESS-PO-GRIBI](https://github.com/histeenn/VLESS-PO-GRIBI)（分享链接）
- [guhaoxin123/dsh-vpn](https://github.com/guhaoxin123/dsh-vpn)（分享链接）
- [Faer888/node-aggregator](https://github.com/Faer888/node-aggregator)（Clash YAML）
- [Billow001/free-nodes-sub](https://github.com/Billow001/free-nodes-sub)（Clash YAML）
- [pmvmoscow777-cpu/jupiter-vpn](https://github.com/pmvmoscow777-cpu/jupiter-vpn)（分享链接）
- [zz-want2sleep/daily-gist](https://github.com/zz-want2sleep/daily-gist)（Clash YAML）
- [such757/freeip](https://github.com/such757/freeip)（Clash YAML）
- [Authreponse/free-cv-nodes](https://github.com/Authreponse/free-cv-nodes)（Clash YAML）
- [yijigu783/free-nodes](https://github.com/yijigu783/free-nodes)（Clash YAML）
- [jostar1101/free-clash-sub](https://github.com/jostar1101/free-clash-sub)（Clash YAML）
- [billkit/vanic-mix-subs](https://github.com/billkit/vanic-mix-subs)（Clash YAML）
- [ali-moghadam/v2ray-sub](https://github.com/ali-moghadam/v2ray-sub)（分享链接）
- [rzhy1/mihomo-warp](https://github.com/rzhy1/mihomo-warp)（Clash YAML）
- [muks999/Clash-Vless-convert](https://github.com/muks999/Clash-Vless-convert)（分享链接）
- [llcvds/gh-nodes](https://github.com/llcvds/gh-nodes)（Clash YAML）
- [SoulBoy-01/free-nodes-clash](https://github.com/SoulBoy-01/free-nodes-clash)（Clash YAML）
- [GuanmingLu/ScheduledTaskTest](https://github.com/GuanmingLu/ScheduledTaskTest)（Clash YAML）
- [tvbs8366-glitch/all-sub](https://github.com/tvbs8366-glitch/all-sub)（分享链接）
- [vien97/Hi](https://github.com/vien97/Hi)（分享链接）
- [yanyuol/33ai-nodes](https://github.com/yanyuol/33ai-nodes)（Clash YAML）
- [2OTT/Free-Nodes](https://github.com/2OTT/Free-Nodes)（Clash YAML）
- [EmotionalRonan/proxy-pipeline](https://github.com/EmotionalRonan/proxy-pipeline)（Clash YAML）
- [dalazhi/v2ray](https://github.com/dalazhi/v2ray)（Clash YAML）
- [deakintsang/vanic-clash-subscription](https://github.com/deakintsang/vanic-clash-subscription)（Clash YAML）
- [sun9426/sun9426.github.io](https://github.com/sun9426/sun9426.github.io)（分享链接）
- [Berlinye555/vpn-node-crawler](https://github.com/Berlinye555/vpn-node-crawler)（Clash YAML）
- [dongchengjie/airport](https://github.com/dongchengjie/airport)（Clash YAML）
- [clashconfig/online](https://github.com/clashconfig/online)（Clash YAML）
- [jackrun123/v2ray_configs](https://github.com/jackrun123/v2ray_configs)（分享链接）
- [payne0502/aggregator-](https://github.com/payne0502/aggregator-)（分享链接）
- [ILuer/clash_yaml](https://github.com/ILuer/clash_yaml)（Clash YAML）
- [iaabedi1984-creator/mihomo-config](https://github.com/iaabedi1984-creator/mihomo-config)（Clash YAML）
- [imaex/free-sub](https://github.com/imaex/free-sub)（Clash YAML）
- [hezhanleiok/freesub](https://github.com/hezhanleiok/freesub)（Clash YAML）
- [liuweicool77-maker/free-node-hub](https://github.com/liuweicool77-maker/free-node-hub)（Clash YAML）
- [lang999/clash](https://github.com/lang999/clash)（Clash YAML）
- [ceylan23/clash-agg](https://github.com/ceylan23/clash-agg)（Clash YAML）
- [shabane/kamaji](https://github.com/shabane/kamaji)（分享链接）
- [xiaomaoJT/clash](https://github.com/xiaomaoJT/clash)（Clash YAML）
- [wangyingbo/YBSubCrawler](https://github.com/wangyingbo/YBSubCrawler)（Clash YAML）
- [samur005/free-subs](https://github.com/samur005/free-subs)（分享链接）
- [worldmarketing02-design/proxy-master-list](https://github.com/worldmarketing02-design/proxy-master-list)（分享链接）
- [breezee8/clash-sub](https://github.com/breezee8/clash-sub)（Clash YAML）
- [vien97/jubilant-train](https://github.com/vien97/jubilant-train)（分享链接）
- [fdzzxzxx/gist-sub](https://github.com/fdzzxzxx/gist-sub)（Clash YAML）
- [xiaxiamu876-prog/FreeProxyHub](https://github.com/xiaxiamu876-prog/FreeProxyHub)（Clash YAML）
- [MahanKenway/Pusheen-V2Ray](https://github.com/MahanKenway/Pusheen-V2Ray)（分享链接）
- [itxve/fetch-clash-node](https://github.com/itxve/fetch-clash-node)（Clash YAML）
- [mingzzzz-qq/clash-subscriptions](https://github.com/mingzzzz-qq/clash-subscriptions)（Clash YAML）
- [Premium-404/warp-plus](https://github.com/Premium-404/warp-plus)（Clash YAML）
- [vien97/CONFIG-v2ray](https://github.com/vien97/CONFIG-v2ray)（分享链接）
- [wuge0/free-nodes](https://github.com/wuge0/free-nodes)（Clash YAML）
- [yangxiaohuij-beep/v2ray-subscription-harvest](https://github.com/yangxiaohuij-beep/v2ray-subscription-harvest)（分享链接）
- [Ashollii/SubHarvest](https://github.com/Ashollii/SubHarvest)（分享链接）
- [ID-10086/freenode](https://github.com/ID-10086/freenode)（Clash YAML）
- [TopChina/proxy-list](https://github.com/TopChina/proxy-list)（Clash YAML）
- [Gektor66/fastK](https://github.com/Gektor66/fastK)（Clash YAML）
- [wlunlocker/vpn-configs](https://github.com/wlunlocker/vpn-configs)（分享链接）
- [Kefat/Scripts](https://github.com/Kefat/Scripts)（Clash YAML）
- [zyxusan/IPTV](https://github.com/zyxusan/IPTV)（分享链接）
- [lx9009/veless](https://github.com/lx9009/veless)（Clash YAML）
- [amirhosseinawaw/zargari-sub](https://github.com/amirhosseinawaw/zargari-sub)（Clash YAML）
- [tianshifeixiang/iptv](https://github.com/tianshifeixiang/iptv)（分享链接）
- [SeyedZellollahi/V2ray-Collector](https://github.com/SeyedZellollahi/V2ray-Collector)（分享链接）
- [Abolfazlrwm/ProxyHunter](https://github.com/Abolfazlrwm/ProxyHunter)（分享链接）
- [WilliamQXZ/free-nodes-sr](https://github.com/WilliamQXZ/free-nodes-sr)（Clash YAML）
- [NKvSKY/nkvsky-sub](https://github.com/NKvSKY/nkvsky-sub)（Clash YAML）
- [Phirisyyds/sysu-clash-sub](https://github.com/Phirisyyds/sysu-clash-sub)（Clash YAML）
- [chaoranzhi/crzproaction](https://github.com/chaoranzhi/crzproaction)（Clash YAML）
- [q31r/Qode-free-v2ray-proxy](https://github.com/q31r/Qode-free-v2ray-proxy)（分享链接）
- [imanbarati/free2config](https://github.com/imanbarati/free2config)（Clash YAML）
- [rezamahandiz-byte/V2RAY-SUBSCRIPTION](https://github.com/rezamahandiz-byte/V2RAY-SUBSCRIPTION)（分享链接）
- [vpnclashfa-backup/subconverter](https://github.com/vpnclashfa-backup/subconverter)（Clash YAML）
- [Jeffrey-done/CATVPN](https://github.com/Jeffrey-done/CATVPN)（Clash YAML）
- [GGBoom0123/clashforlinux](https://github.com/GGBoom0123/clashforlinux)（Clash YAML）
- [WL12234L/free-nodes-sub](https://github.com/WL12234L/free-nodes-sub)（Clash YAML）
- [AlirezaGh1993/Clash](https://github.com/AlirezaGh1993/Clash)（Clash YAML）
- [wuhanvpn/wuhanvpn.github.io](https://github.com/wuhanvpn/wuhanvpn.github.io)（分享链接）
- [dong2308/tansuo-sub](https://github.com/dong2308/tansuo-sub)（Clash YAML）
- [asgharkapk/Sub-Config-Extractor](https://github.com/asgharkapk/Sub-Config-Extractor)（Clash YAML）
- [AzadNetCH/Clash](https://github.com/AzadNetCH/Clash)（分享链接）
- [vastguo/clash-nodes](https://github.com/vastguo/clash-nodes)（Clash YAML）
- [splatedk-web/splatevpn-xray-client](https://github.com/splatedk-web/splatevpn-xray-client)（分享链接）
- [oversizexl/FreeSubsCheck](https://github.com/oversizexl/FreeSubsCheck)（分享链接）
- [huajiacike888/chatgpt-bot](https://github.com/huajiacike888/chatgpt-bot)（Clash YAML）
- [hkwgit2024/TVBOXZD2](https://github.com/hkwgit2024/TVBOXZD2)（Clash YAML）
- [233mawile/subtrans](https://github.com/233mawile/subtrans)（Clash YAML）
- [lza6/YoloBase-VPN-Family-Reverse](https://github.com/lza6/YoloBase-VPN-Family-Reverse)（分享链接）
- [DTQHYW/Automatic_cawling_mibei_Nodes](https://github.com/DTQHYW/Automatic_cawling_mibei_Nodes)（Clash YAML）
- [tglaoshiji/nodeshare](https://github.com/tglaoshiji/nodeshare)（Clash YAML）
- [ShatakVPN/ConfigForge-V2Ray](https://github.com/ShatakVPN/ConfigForge-V2Ray)（分享链接）
- [jiuzihe36/free-vpn-sub](https://github.com/jiuzihe36/free-vpn-sub)（分享链接）
- [wa3duck/freenodes](https://github.com/wa3duck/freenodes)（Clash YAML）
- [flaafix/AetrisVPN](https://github.com/flaafix/AetrisVPN)（分享链接）
- [V2MA-VPN-CONFIGS/V2MA-vpn-v2ray-configs](https://github.com/V2MA-VPN-CONFIGS/V2MA-vpn-v2ray-configs)（分享链接）
- [codelabhq/clash-warp-config](https://github.com/codelabhq/clash-warp-config)（Clash YAML）
- [farshid78/Free-v2ray-Configs](https://github.com/farshid78/Free-v2ray-Configs)（Clash YAML）
- [ReaJason/Clash-Butler](https://github.com/ReaJason/Clash-Butler)（Clash YAML）
- [aviamastersgh/vpn-free-russia](https://github.com/aviamastersgh/vpn-free-russia)（分享链接）
- [wjl110/sure_subscribe-main](https://github.com/wjl110/sure_subscribe-main)（Clash YAML）
- [MatinGhanbari/v2ray-configs](https://github.com/MatinGhanbari/v2ray-configs)（分享链接）
- [aivey565/free-nodes](https://github.com/aivey565/free-nodes)（Clash YAML）
- [farzadradin7/v22fr](https://github.com/farzadradin7/v22fr)（Clash YAML）
- [mary20050218/aws-sub](https://github.com/mary20050218/aws-sub)（Clash YAML）
- [wzt20081/yaml](https://github.com/wzt20081/yaml)（Clash YAML）
- [kitewright-dev/Panther-VPN](https://github.com/kitewright-dev/Panther-VPN)（分享链接）
- [proco2024/channel](https://github.com/proco2024/channel)（Clash YAML）
- [FereydoonEisapour/Server-Tester](https://github.com/FereydoonEisapour/Server-Tester)（分享链接）
- [suduwuxiantop/vpn-guide](https://github.com/suduwuxiantop/vpn-guide)（Clash YAML）
- [maomao94/auto-subscribe](https://github.com/maomao94/auto-subscribe)（Clash YAML）
- [2530ZZZ/free](https://github.com/2530ZZZ/free)（Clash YAML）
- [starkiller43/sublist](https://github.com/starkiller43/sublist)（Clash YAML）
- [VOID-Anonymity/V.O.I.D-VPN_Bypass](https://github.com/VOID-Anonymity/V.O.I.D-VPN_Bypass)（分享链接）
- [lutfiatuln/node-pool](https://github.com/lutfiatuln/node-pool)（Clash YAML）
- [mehrasraziii/Mehrasrazi](https://github.com/mehrasraziii/Mehrasrazi)（Clash YAML）
- [reasw/permalink](https://github.com/reasw/permalink)（Clash YAML）
- [hugohhuang/ql](https://github.com/hugohhuang/ql)（Clash YAML）
- [Abdulhossein/V2RayCFGDumper](https://github.com/Abdulhossein/V2RayCFGDumper)（分享链接）
- [davudsedft/purvpn](https://github.com/davudsedft/purvpn)（分享链接）
- [YCHDDZZ/free-proxy](https://github.com/YCHDDZZ/free-proxy)（分享链接）
- [user001-RGB/sub-pool](https://github.com/user001-RGB/sub-pool)（分享链接）
- [shihun1597/shihun1597](https://github.com/shihun1597/shihun1597)（Clash YAML）
- [xifan001-lab/clash-sub](https://github.com/xifan001-lab/clash-sub)（Clash YAML）
- [DukeMehdi/FreeList-V2ray-Configs](https://github.com/DukeMehdi/FreeList-V2ray-Configs)（分享链接）
- [dostmehdi/v2ray-configs](https://github.com/dostmehdi/v2ray-configs)（分享链接）
- [MohsenReyhani/vless-subscriptions](https://github.com/MohsenReyhani/vless-subscriptions)（分享链接）
- [737656204-png/clash-meta-config](https://github.com/737656204-png/clash-meta-config)（Clash YAML）
- [lorenzazy7kenyon/free-vpn-subscriptions](https://github.com/lorenzazy7kenyon/free-vpn-subscriptions)（Clash YAML）
- [Strongmiao168/Clash](https://github.com/Strongmiao168/Clash)（Clash YAML）
- [zhangph7/clash-sub](https://github.com/zhangph7/clash-sub)（Clash YAML）
- [yjj798/free-hiddify-sub](https://github.com/yjj798/free-hiddify-sub)（分享链接）
- [sfyyes92/ziyuanfenxiangshi](https://github.com/sfyyes92/ziyuanfenxiangshi)（Clash YAML）
- [saadati-mohammad/proxy-subscription](https://github.com/saadati-mohammad/proxy-subscription)（Clash YAML）
- [liketolivefree/kobabi](https://github.com/liketolivefree/kobabi)（Clash YAML）
- [arista-project/Arista-Panel](https://github.com/arista-project/Arista-Panel)（Clash YAML）
- [xiaoxishui123/clash](https://github.com/xiaoxishui123/clash)（Clash YAML）
- [sunshinehome/zidong](https://github.com/sunshinehome/zidong)（Clash YAML）
- [lq707904686/free-nodes](https://github.com/lq707904686/free-nodes)（分享链接）
- [meroseem/acaesub](https://github.com/meroseem/acaesub)（Clash YAML）
- [cfen24713-debug/clash-merged-subscription](https://github.com/cfen24713-debug/clash-merged-subscription)（Clash YAML）
- [vomw/sakha1370-OpenRay](https://github.com/vomw/sakha1370-OpenRay)（Clash YAML）
- [BarqDev1/vless-aggregator](https://github.com/BarqDev1/vless-aggregator)（分享链接）
- [Realmec21/Xer0x-vless-hub](https://github.com/Realmec21/Xer0x-vless-hub)（Clash YAML）
- [zhangguanxi/VPN](https://github.com/zhangguanxi/VPN)（Clash YAML）
- [ResistalProxy/V2Ray](https://github.com/ResistalProxy/V2Ray)（分享链接）
- [moneyfly1/jichangnodes](https://github.com/moneyfly1/jichangnodes)（Clash YAML）
- [peacefish/nodefree](https://github.com/peacefish/nodefree)（Clash YAML）
- [alpinebuster/continual-flowcrawl](https://github.com/alpinebuster/continual-flowcrawl)（Clash YAML）
- [ches2010/free-sub](https://github.com/ches2010/free-sub)（Clash YAML）
- [lyy00702/clash-node-aggregator](https://github.com/lyy00702/clash-node-aggregator)（Clash YAML）
- [sjq11111/clash-config](https://github.com/sjq11111/clash-config)（Clash YAML）
- [EZI-JAN/mashti-vpn](https://github.com/EZI-JAN/mashti-vpn)（分享链接）
- [shunfengziyuan/DY-Clash](https://github.com/shunfengziyuan/DY-Clash)（Clash YAML）
- [LoneKingCode/free-proxy-db](https://github.com/LoneKingCode/free-proxy-db)（分享链接）
- [xituimao/spider-clash](https://github.com/xituimao/spider-clash)（分享链接）
- [hzfsls/cfl](https://github.com/hzfsls/cfl)（Clash YAML）
- [flymyd/mydblog-next](https://github.com/flymyd/mydblog-next)（Clash YAML）
- [auuuu4/clash-sub-auto](https://github.com/auuuu4/clash-sub-auto)（Clash YAML）
- [skxxxkx666/freeport-manifest](https://github.com/skxxxkx666/freeport-manifest)（Clash YAML）
- [ssnn20012001-bot/v2ray-sub](https://github.com/ssnn20012001-bot/v2ray-sub)（分享链接）
- [fanqiang123com/free-nodes](https://github.com/fanqiang123com/free-nodes)（Clash YAML）
- [haishen121/haishen121.github.io](https://github.com/haishen121/haishen121.github.io)（Clash YAML）
- [xiaobao1980/airport-hub](https://github.com/xiaobao1980/airport-hub)（Clash YAML）
- [chhjb/free-sub](https://github.com/chhjb/free-sub)（Clash YAML）
- [g-hunter-g/awesome-vpn](https://github.com/g-hunter-g/awesome-vpn)（Clash YAML）
- [Lnkxx/Lnkx-test](https://github.com/Lnkxx/Lnkx-test)（Clash YAML）
- [kzeng/free-proxy-airport](https://github.com/kzeng/free-proxy-airport)（Clash YAML）
- [xzm1219311/node-pipeline](https://github.com/xzm1219311/node-pipeline)（Clash YAML）
- [teknovpnhub/v2ray-subscription](https://github.com/teknovpnhub/v2ray-subscription)（Clash YAML）
- [mahdisandughdaran-sys/vless-reality-sub](https://github.com/mahdisandughdaran-sys/vless-reality-sub)（分享链接）
- [jctaoo/ClashConfig](https://github.com/jctaoo/ClashConfig)（Clash YAML）
- [getpower668/kuaiji-vpn](https://github.com/getpower668/kuaiji-vpn)（分享链接）
- [nostalume/FreeNodes](https://github.com/nostalume/FreeNodes)（Clash YAML）
- [atomhb/Auto_Update_Sub](https://github.com/atomhb/Auto_Update_Sub)（Clash YAML）
- [Z-ikko/ZikkO-Vpn-configs](https://github.com/Z-ikko/ZikkO-Vpn-configs)（分享链接）
- [Stream-L/rss_school](https://github.com/Stream-L/rss_school)（Clash YAML）
- [owenlee3/my-nodes](https://github.com/owenlee3/my-nodes)（分享链接）
- [lumia-1270/proxy-subscription](https://github.com/lumia-1270/proxy-subscription)（Clash YAML）
- [mary20050218/fengniao-sub](https://github.com/mary20050218/fengniao-sub)（Clash YAML）
- [YangLang116/auto_gen](https://github.com/YangLang116/auto_gen)（Clash YAML）
- [iboxz/free-v2ray-collector](https://github.com/iboxz/free-v2ray-collector)（分享链接）
- [flaafix/AetrisVPN-black-list](https://github.com/flaafix/AetrisVPN-black-list)（分享链接）
- [hermanb001/ProxyTest](https://github.com/hermanb001/ProxyTest)（Clash YAML）
- [iii6/clash](https://github.com/iii6/clash)（Clash YAML）
- [LalatinaHub/LatinaSub](https://github.com/LalatinaHub/LatinaSub)（Clash YAML）
- [AkitaFI/config](https://github.com/AkitaFI/config)（分享链接）
- [baittt122/clash-cn-subscription](https://github.com/baittt122/clash-cn-subscription)（Clash YAML）
- [zengzhenhao8-hub/jp-fast-clean-sub](https://github.com/zengzhenhao8-hub/jp-fast-clean-sub)（Clash YAML）
- [mahdisandughdaran-sys/xhttp-sub](https://github.com/mahdisandughdaran-sys/xhttp-sub)（分享链接）
- [kaneki649717/free-nodes-sub](https://github.com/kaneki649717/free-nodes-sub)（Clash YAML）
- [sicenl67-create/clash-nodes](https://github.com/sicenl67-create/clash-nodes)（Clash YAML）
- [mahdisandughdaran-sys/vless-ws-tls-sub](https://github.com/mahdisandughdaran-sys/vless-ws-tls-sub)（分享链接）
- [DrMinh-cpac/vless](https://github.com/DrMinh-cpac/vless)（Clash YAML）
- [Daey886/warp-nodes](https://github.com/Daey886/warp-nodes)（Clash YAML）
- [saTrx/config](https://github.com/saTrx/config)（分享链接）
- [loss-and-quick/Kasumi-Proxy](https://github.com/loss-and-quick/Kasumi-Proxy)（分享链接）
- [leolong365/clashmgr](https://github.com/leolong365/clashmgr)（Clash YAML）
- [lucas8864/freesub](https://github.com/lucas8864/freesub)（Clash YAML）
- [xiaomai299/DY-Clash](https://github.com/xiaomai299/DY-Clash)（Clash YAML）
- [zxcursedzxc0721/vless-subscriptions](https://github.com/zxcursedzxc0721/vless-subscriptions)（分享链接）
- [st0rer/proxy-sub](https://github.com/st0rer/proxy-sub)（Clash YAML）
- [splatedk-web/vless-splate-configs-country](https://github.com/splatedk-web/vless-splate-configs-country)（Clash YAML）
- [yuhaoliang25/wula_reg](https://github.com/yuhaoliang25/wula_reg)（Clash YAML）
- [imnocrew/vpn-configs](https://github.com/imnocrew/vpn-configs)（分享链接）
- [alirezaghta-cpu/config-boost-bot](https://github.com/alirezaghta-cpu/config-boost-bot)（分享链接）
- [clashv2ray-hub/clashv2rayshare](https://github.com/clashv2ray-hub/clashv2rayshare)（分享链接）
- [VieNchikkk/VieNLink](https://github.com/VieNchikkk/VieNLink)（分享链接）
- [7Sageer/sublink-worker](https://github.com/7Sageer/sublink-worker)（分享链接）
- [ziaistan-official/v2ray-configs](https://github.com/ziaistan-official/v2ray-configs)（分享链接）
- [oxi-proxy/clash-rs](https://github.com/oxi-proxy/clash-rs)（Clash YAML）
- [357071618/PicGo](https://github.com/357071618/PicGo)（Clash YAML）
- [fgeeuu3u3u/CSST-TDA-CNN](https://github.com/fgeeuu3u3u/CSST-TDA-CNN)（Clash YAML）
- [elvisl8/sub-collector](https://github.com/elvisl8/sub-collector)（Clash YAML）
- [evangrubb/sub-speedtest](https://github.com/evangrubb/sub-speedtest)（Clash YAML）
- [lwq6504/DY-Clash](https://github.com/lwq6504/DY-Clash)（Clash YAML）
- [sakha1370/OpenRay](https://github.com/sakha1370/OpenRay)（Clash YAML）
- [AzurePath749/tvbox-subscription](https://github.com/AzurePath749/tvbox-subscription)（Clash YAML）
- [hulibuld/free-nodes-daily](https://github.com/hulibuld/free-nodes-daily)（Clash YAML）
- [karingnode/karingnode.github.io](https://github.com/karingnode/karingnode.github.io)（分享链接）
- [awwy1222/node-checker-sub](https://github.com/awwy1222/node-checker-sub)（Clash YAML）
- [telegeam/freenode](https://github.com/telegeam/freenode)（Clash YAML）

</details>

0.0.7（2026-12-25）新增的 13 个源都是核过仍在每天/每小时更新、且原始文件是 Clash YAML 的仓库；0.0.13 新增的 12 个源里，前 8 个是 Clash YAML，后 4 个是分享链接订阅，用 0.0.13 新增的链接解析器转换；0.0.17 新增的 20 个源里 16 个是分享链接订阅（多数是每条链接都带完整体验参数的 vless/vmess/trojan/ss/hysteria2 列表）、4 个是 Clash YAML（Diversan313/apex-parser、lanzm/MetaFetch、share-daily/node、LeilaoMi/AutoMergePublicNodes-Optimized，其中 LeilaoMi 为聚合去重后的 YAML）。v0.2.0 全量补漏新增的 238 个源来自 3,400+ 个 GitHub 仓库的系统性评估（38 组关键词 + 主题 + 文件名代码搜索），按去重后新增节点数排序、全部接入。聚合仓库会和其它源有重叠，由去重逻辑合并。

这些节点来自公开网络，不属于本项目，也不保证长期可用。NodePulse 只做收集、去重与延迟探测，不托管、不运营任何节点。

## 更新记录

### v0.12.0 · 2026-12-29

- **手写协议转换整体换成开源引擎 submorph**：把采集器和前端各自维护的分享链接解析/序列化（vless / vmess / trojan / ss / hysteria2 / tuic）、SS 插件参数、sing-box 出站与配置生成全部改为调用 MIT 许可的 submorph 0.1.2（Rust → WebAssembly，离线运行、无依赖）。引擎随仓库放在 `site/vendor/submorph/`（1.8 MB，含 LICENSE），不走外部 CDN；采集器通过常驻 Node 桥 `collector/submorph_bridge.mjs` 调用，前端使用 4.7 KB 的 esbuild 打包脚本 + WASM，首次复制分享链接/导出 sing-box 时按需加载（首屏请求为 0，实测加载约 150 ms）。采集器 `collect.py` 3101 → 2583 行、页面 `index.html` 3303 → 3101 行，净减约 720 行手写转换代码。
- **能力与行为**：sing-box 导出（固定 `singbox.json`、定制导出、单节点复制）改由 submorph 生成，新增支持 wireguard（endpoint）与 snell，无法转换的节点（如 XHTTP 传输）自动跳过并计入跳过数量；输出保持 PROXY selector / AUTO 与地区 urltest / mixed 入站 127.0.0.1:2080 / DOMAIN-SUFFIX,cn 直连 + final PROXY，并带 DNS、sniff、hijack-dns 等完整规则。`v2ray.txt` 与分享链接仍按既有约定只发 vless / vmess / trojan / ss / hysteria2 / tuic 六类（跳过 wireguard 与裸 http/socks）。
- **解析切换与清洗加固**：`fetch_source` 不再手写 base64 探测和二次 YAML 分支，非 YAML 源统一交给 submorph 自动识别分享链接 / Base64 / Base64 YAML；`normalize_proxies` 针对引擎保真解析出的新字段补齐清洗：非法 ECH config 的 `ech-opts`、hysteria2 非 `salamander`/缺密码的 obfs、SS obfs 非 http/tls 模式、VLESS 带尾空白的 `encryption`/`flow`、SS-2022 非法或未补全的 base64 密钥、WireGuard 未补 `=` 的 32 字节 key，以及枚举字段空白与 `client-fingerprint` 规范化。首次 run `52415446517` 正是因这些新字段让 Mihomo 拒绝启动；本地用 351 个 GitHub 源 + 16 个网页源（清洗后 197,881 个节点）验证 `mihomo -t` 0 剔除后，正式 run 一次通过。
- **其余清理**：`discover_web.py` 的 Bing 结果解析从手写正则改为 BeautifulSoup；前端地区胶囊与 WebRTC 摘要从 innerHTML 拼接改为 DOM/textContent，避免外部字段进入 HTML；submorph 首次加载失败会清理半初始化状态以便重试；`refresh.yml` / `discover.yml` 增加 Node 20 设置，`refresh.yml` 的 push 触发路径包含 `site/vendor/**` 并在采集前执行 `ensure_submorph()` 预检；README 本地运行要求改为 Python 3.11+、Node.js 18+ 与 Mihomo。
- **测试**：`collector/tests/test_collect.py` 扩到 17 个离线用例（六类协议解析、SS 插件、Base64 源、TUIC 非法值拒绝、v2ray 往返与跳过不支持协议、submorph 生成的 sing-box 结构/空配置、ECH/枚举/SS-2022/WireGuard 清洗、历史对齐、快照注入），本地与 GitHub Actions 全过；`ruff check` 通过；本地集成测试（3 个真实源）跑通 `main()` 全流程。
- **浏览器验收**：本地与线上 Playwright 验证：首屏不加载 WASM；体检弹窗复制分享链接、复制 sing-box 单节点、订阅页定制 sing-box / Clash 均可生成，单节点与定制 sing-box 通过 `sing-box check`（v1.14.11），定制 Clash 通过 `mihomo -t`（v1.19.35）；桌面 1440 与 390px 全 8 视图 0 报错、0 横向溢出。
- **线上验收（2026-12-29 09:50）**：refresh run `52423926751` success（33m45s，含镜像与 Pages 部署），bot 提交 `ef79c9d`。快照 v0.12.0 / `2026-12-29T09:50:55+08:00`：369 源中 368 个正常（291 内置 + 59 GitHub 自动 + 8 手工网页 + 9 自动网页；1 个 GitHub 源 `kasesm/Free-Config` 404），alive=196、stable=77、55 地区、累计收集 198,025；体检 195 个、平均纯净分 63、地区不一致 81、平均国内估算 225ms；全部节点 `hist`/`lat` 48 项且都有整数国内估算。`clash.yaml`（67,022 B）/ `clash-lite.yaml`（11,515 B）/ `clash-stable.yaml`（26,404 B）/ `clash-pure.yaml`（38,411 B）全部通过 `mihomo -t`；`singbox.json` 249 outbounds + 2 个 wireguard endpoints 通过 `sing-box check`（v1.14.11）；`v2ray.txt` 189 条；`proxies.json` 196 个节点；7 个公开订阅端点与 `vendor/submorph` 两个资源全部 200，WASM MIME 为 `application/wasm`。线上 Playwright：footer / data.json / 内嵌快照均 v0.12.0、`src-count`=369，首屏 0 次 vendor 请求；线上复制分享链接（HK-01 vmess）与单节点 sing-box、定制 sing-box（35,737 B）均通过 `sing-box check`，定制 Clash（25,411 B）通过 `mihomo -t`，桌面与 390px 全 8 视图 0 报错 0 横向溢出。

### v0.11.0 · 2026-12-28

- **安卓壳 v0.11.0 与固定发布签名**：审计已发布的 v0.4.0 / v0.5.0 / v0.8.0 三个 APK，发现证书 SHA-256 互不相同——旧版 workflow 每次都在新 runner 上用临时 debug keystore 签名，用户无法直接覆盖升级。现在生成并托管固定 release keystore（alias `nodepulse`，RSA 4096），通过仓库 Secrets（`ANDROID_KEYSTORE_BASE64` / `ANDROID_KEYSTORE_PASSWORD` / `ANDROID_KEY_ALIAS` / `ANDROID_KEY_PASSWORD`）注入：`android/app/build.gradle` 读取 `ANDROID_KEYSTORE_PATH` 等环境变量启用 release 签名（本地未配置时仍退回 debug，仅调试用），`android.yml` 构建后强制用 `apksigner verify --print-certs` 校验证书 SHA-256 `bc68c7048c5b19419f536ca5a32ea6977212f2a033ec85a612901d50e69130d1` 与 v2 签名方案。v0.11.0 起后续版本可直接覆盖安装；v0.8.0 及更早版本首次升级需先卸载旧版再安装（旧包签名不同，App 内本地收藏会清空），下载页、FAQ、壳内更新提示条和 Release 说明都已写明。
- **安卓壳修复**：`saveFile()` 写 MediaStore（API 29+）改为先写 `IS_PENDING=1`，`openOutputStream` 返回 null、写入失败或收尾 update 失败都会删除已插入的 URI，不再留下 0 字节空记录；`APP_VERSION` 改读 `BuildConfig.VERSION_NAME`，与 `build.gradle` 单一来源；新增 `onReceivedHttpError` 处理主文档 5xx，GitHub Pages 偶发 503 时显示自定义重试页；Android 8/9 无权限分支保持应用专属下载目录并把 toast 改为「应用下载目录」，JS 不再重复弹保存 toast。
- **站点与更新提示**：页面版本升到 v0.11.0；壳内更新提示的“稍后”记忆键改为 `nodepulse:update-skip:<当前版本>:<目标版本>`，旧版跳过后遇到下一个新壳版本仍会提示；旧壳（< v0.11.0）的底部更新条、壳内下载提示和下载页都会明确提示「先卸载旧版再安装」。
- **Android 构建验收**：`workflow_dispatch` 预构建 run `52318727613` success（1m18s，产物 17,852 B，dex 含 `NodePulseAndroid/0.11.0`、`onReceivedHttpError`、`MediaStore` 错误分支）；tag `v0.11.0` Release run `52319029095` success（1m12s），GitHub Release `v0.11.0` 资产 `nodepulse-android.apk`（17,852 B，SHA-256 `2a2736447da847569bec208281bdcb4d1ebcd6c85e5bbf1dea148428327aae79`）与 `.sha256`；固定下载 URL 实测 200 且与资产一致，签名证书与 v2 方案校验通过。
- **站点刷新与线上验收（2026-12-28 23:28）**：push 触发 refresh run `52318725607` success（41m5s，含镜像与 Pages 部署），bot 提交 `01f9249`。快照 v0.11.0 / `2026-12-28T23:28:00+08:00`：367/367 源全部 ok（291 内置 + 59 GitHub 自动 + 8 手工网页 + 9 自动网页，17 个网页源全 ok），alive=197、stable=84、55 地区、累计收集 187,098；体检 197 个、平均纯净分 55、地区不一致 52、平均国内估算 252ms；全部节点 `hist`/`lat` 48 项且都有整数国内估算。`clash.yaml`（59,992 B）/ `clash-lite.yaml`（9,402 B）/ `clash-stable.yaml`（29,346 B）/ `clash-pure.yaml`（30,108 B）全部通过 `mihomo -t`；`singbox.json` 252 outbounds 通过 `sing-box check`；`v2ray.txt` 182 条（hysteria2 / ss / vless / vmess）；`proxies.json` 197 个节点且端点互不重复；7 个公开订阅端点全部 200。线上 Playwright：footer / data.json / 内嵌快照均 v0.11.0、`src-count`=367；桌面 1440 与 390px 全 8 视图 0 报错 0 横向溢出；下载页 v0.11.0 与旧签名迁移提示、FAQ 固定签名说明齐全；UA `NodePulseAndroid/0.8.0` 触发带“先卸载旧版”的更新条且“稍后”可持久化，UA `0.11.0` 不触发且显示正常覆盖升级文案；线上定制 Clash 导出 20,494 字符通过 `mihomo -t`。

### v0.10.0 · 2026-12-28

- **全仓质量审计与收口**：从头到尾检查采集器、自动发现、前端单页、workflow、安卓源码与文档，按“能合并就合并、该补就补、该删就删、手写通用逻辑换生态”的原则修复真实问题，不保留无意义的旧兼容。
- **采集器修复**：`clash-stable.yaml` / `clash-pure.yaml` 在筛选结果为空时写入合法的空 Clash 配置（仅 `PROXY → DIRECT`，`MATCH,DIRECT`），不再残留上一轮旧节点；`build_snapshot()` 的 `generated_unix` 改为从 `generated_at` 派生；`inject_snapshot()` 支持 `<script>` 属性任意顺序，并在标记缺失时硬失败，避免 `data.json` 已更新而页面内嵌快照仍是旧版。
- **解析与导出补全**：`ss://` 支持 `plugin=obfs-local / v2ray-plugin` 转成 Mihomo `plugin/plugin-opts`，分享链接按规范 SIP003 输出（`obfs-local;obfs=http;obfs-host=…` / `v2ray-plugin;mode=websocket;tls;…`）；`hysteria2://` 补齐 `obfs` / `obfs-password` / `alpn`；`tuic://` 补齐 `congestion_control` / `udp_relay_mode` / `alpn` 并校验非法值回退；`vless://` 支持 `type=http` 映射为 `h2`；Python 与前端 JS 的分享链接、sing-box 节点输出逐项对齐。
- **手写 YAML 序列化器换成成熟生态**：删除前端约 50 行自写 `toYaml`（会把空对象写成 YAML null，审计时的 178 个节点里有 2 个 vmess 的 `http-opts` / `h2-opts` 语义被破坏），改为按需加载 `js-yaml@4.1.0`（fastly.jsdelivr 失败后回退 cdnjs），`noRefs`、`forceQuotes`、`lineWidth:-1` 输出；审计时的 178 个节点导出 YAML 与 `proxies.json` 语义完全一致并通过 `mihomo -t`，同时修复弹窗复制按钮未 `await` 异步构建器的问题。
- **发现流程修复**：`discover.py` 候选排序从“有 hints 反而靠后”改为真正优先有 hints 的仓库；`discover_web.py` 去掉 `__import__("shutil")` 改为正常 `import shutil`；`discover.yml` 推送失败后 `git pull --rebase` 不再因无暂存差异而丢掉待推提交。
- **文案与清理**：FAQ 残留静态计数 304 改为“300+”并由脚本按 `data.json` 实时更新（审计时 367）；非 GitHub 源说明改为“手工 8 个 + 自动发现持续增加”并列出当前已探活的 9 个自动网页源；安卓下载页修正“右上角刷新 / 直接是节点页 / Nodes 场景”等陈旧说法。安卓壳版本仍为 v0.8.0（本轮不改 APK）。
- **工程化**：`collector/requirements.txt` 增加主版本上界，避免无界升级；新增 `collector/tests/test_collect.py` 9 个离线单测（分享链接、插件解析、空子集、快照时间戳、快照注入、历史对齐）并接入 `refresh.yml`；refresh / discover 两个 workflow 对 Mihomo v1.19.35 下载增加 SHA-256 校验。
- **本地验证**：`py_compile` / `ruff` / `python3 -m unittest discover -s collector/tests -v`（9 项）全过；`node --check` / `shot.py` OK；本地 Playwright 桌面 1440 与 390px 全 8 视图 0 报错 0 横向溢出；定制导出与空对象节点导出均通过 `mihomo -t`；JS 与 Python 六类分享链接、sing-box 输出逐项一致；全量当前节点经 js-yaml 导出与 `proxies.json` 语义一致。
- **线上验收（2026-12-28 22:35）**：refresh run 52310621552 success（32m59s，含镜像与 Pages 部署），bot 提交 `db185e9`，三端 main 均 `db185e9`。快照 v0.10.0 / `2026-12-28T22:35:11+08:00`：367/367 源全部 ok，alive=197、stable=66、56 地区、累计收集 187,053；所有节点 `hist`/`lat` 48 项、国内估算齐全；`singbox.json` 254 outbounds 过 `sing-box check`（v1.14.11），4 个 Clash 订阅全过 `mihomo -t`（v1.19.35），`v2ray.txt` 180 条，7 个公开订阅端点全 200。线上 Playwright：footer/data.json/内嵌快照均 v0.10.0、`src-count`=367、FAQ 无 304 残留、桌面与 390px 全 8 视图 0 报错 0 横向溢出；线上定制 Clash 导出生成了 60 节点/7 组并经 js-yaml 通过 `mihomo -t`，SG-01 单节点 Clash 通过 `mihomo -t`，下载页文案已更新；安卓壳保持 v0.8.0。

### v0.9.0 · 2026-12-28

- **节点级延迟趋势**：`attach_node_history()` 在原有 48 轮 `hist` 存活位串之外新增对齐的 48 项 `lat` 延迟历史数组（0 表示当轮未存活或无采样；旧快照没有 `lat` 时从 0 开始，绝不伪造历史，随每轮刷新补齐）；体检弹窗新增「近 24h 延迟趋势」48 柱迷你图（按延迟分 fast / mid / slow 配色，悬停看时间与延迟，显示采样点/最低/平均/最高；不足 8 个点时提示从 v0.9.0 起记录）。
- **固定 sing-box 配置订阅**：`collect.py` 新增 `singbox_outbound()` / `write_singbox_config()` 每轮生成 `site/singbox.json`，与浏览器端定制构建器同构：`selector` PROXY、`AUTO` + 各地区 `urltest`、mixed 入站 127.0.0.1:2080、`domain_suffix:["cn"]` 直连 + final PROXY，支持 9 类协议并跳过 wireguard / snell；订阅页新增固定地址卡片（复制地址 / 下载，显示可用协议节点数），`refresh.yml` 提交文件与 fallback 同步包含 `singbox.json`。线上地址 `https://nodepulse.badhope.top/singbox.json`。
- **单节点配置复制**：体检弹窗按钮升级为动作组：除标准分享链接（6 类协议）外新增「复制 Clash 单节点配置」（所有协议，完整最小可用 Clash 配置）与「复制 sing-box 单节点配置」（sing-box 支持协议，完整最小可用 sing-box JSON），沿用 `proxies.json` 按需加载，原复制/分享行为保留。
- **验证**：Python 历史连续性单测（旧 hist/lat 对齐、旧快照补 0、新节点 47×0+当前）；`write_singbox_config` 186 个存活节点生成 185 个（跳过 1 个 wireguard）/ 53 地区，`sing-box check` 通过；合成 9 类协议配置通过；本地 Playwright 验证新订阅卡片/数量/下载链接、延迟趋势 48 柱、三个单节点复制按钮且复制出的 Clash 配置过 `mihomo -t`、sing-box 配置过 `sing-box check`，桌面/390px 无溢出 0 报错。
- **线上验收**：push 触发 refresh run 52141335689 success（01:26 快照，190 存活 / 338 源，`singbox.json` 243 outbounds 通过 `sing-box check`）；随后定时 Discover run 52141578948 自动新增 7 个 GitHub 源 + 7 个网页源（web/nodeclash.com、clashnode.cc、freeclash.cc、nodefree.cc、freev2ray.net、v2rayfree.org、clashfree.cc），总源 352（291 内置 + 44 GitHub 自动 + 8 手工网页 + 9 自动网页）；其触发的 refresh run 52142203550 success（33m12s，02:00 快照，183 存活 / 352 源全部 ok / 17 个网页源全部 ok，web/nodeclash.com 等自动源解析出数千条候选）。线上 Playwright：footer/data.json v0.9.0、352 源、183 存活、全部节点 `lat` 为 48 项（1–2 个非零采样，随轮次补齐）、`singbox.json` 236 outbounds（180 个支持节点 + 55 个分组 + DIRECT）通过 `sing-box check`、弹窗延迟趋势 48 柱（首条 2 亮 46 暗）与单节点 Clash/sing-box 复制按钮可用、桌面与 390px 全视图 0 报错 0 横向溢出；Android 壳保持 v0.8.0。三端 main 均同步。

### v0.8.0 · 2026-12-27

- **多选筛选**：节点页的地区与协议筛选由单选下拉改为多选菜单：菜单项带计数、复选框即选即筛、支持一键清空；地区胶囊可逐个加入/移除；筛选摘要与地址栏 hash 支持逗号分隔多值（`region=美国,日本&type=vless,vmess`），刷新/分享链接可恢复多选状态；`applyHashState` 改为原地清空/填充 Set，避免哈希切换后菜单闭包指向旧集合。
- **sing-box 自定义订阅导出**：订阅页「定制订阅」新增导出格式选择：Clash / Mihomo YAML（原有）与 sing-box JSON。sing-box 配置生成 `log`、`mixed` 入站（127.0.0.1:2080）、`selector` 策略组 PROXY、`urltest` AUTO 与各地区分组、`direct` 直连，以及 `domain_suffix: ["cn"]` 直连 + final `PROXY` 规则；由仓库内置的开源 submorph 引擎生成，支持 vless / vmess / trojan / ss / hysteria2 / tuic / http / socks / anytls / wireguard / snell 等，无法转换的节点自动跳过 等并提示跳过数量；JSON 校验全部 9 类协议合成配置与当前线上节点导出均通过 `sing-box check`（v1.14.11），Clash 配置继续通过 `mihomo -t`。
- **安卓客户端壳 v0.8.0**：`MainActivity` 新增 `appVersion()` 与 `openExternal()` JS 桥（保存文件支持 `.json` MIME）；`build.gradle` versionCode 800 / versionName 0.8.0，UA 为 `NodePulseAndroid/0.8.0`。站内新增底部壳更新提示条：通过 UA 或桥读取当前壳版本，低于 `ANDROID_SHELL_VERSION` 时提示下载新版 APK（可外部浏览器打开或稍后关闭），旧版 v0.5.0 也能靠 UA 命中；安卓下载页版本标签同步为 v0.8.0。
- **非 GitHub 新站自动发现**：新增 `collector/discover_web.py`、`collector/web_candidates.json`、`collector/sources_web_auto.json`，并在 `discover.yml` 接入定时执行：Bing 公开搜索（如 `"free clash nodes"`）、候选站点种子和现有网页源外链共同提供候选域名；自动识别固定订阅直链或每日带日期文章并反推 `article_pattern` / `sub_pattern`，经同一套 `resolve_web_source` + 解析去重 + Mihomo 抽样探活（有效 ≥ 15、抽样存活 ≥ 2 且达标率）后写入自动网页源；自动清理停更/失效/404 的自动网页源，过滤指向 GitHub Raw 的平台直链。首轮实测从搜索发现并收录 `nodetoolbox.net/free-nodes/`（39 有效 / 30 抽样存活 16）与 `clashsuburl.com/free-nodes/`（23 有效 / 23 抽样存活 10），`collect.py` 自动合并手工 8 个 + 自动 2 个网页源，总源数 338（291 内置 + 37 GitHub 自动 + 10 网页：8 手工 + 2 自动）。
- **验证**：本地 Playwright 验证多选地区（美国+日本 34/191）与叠加协议（vmess 11/191）、菜单标题/摘要/hash、地区胶囊移除、清空按钮；验证 sing-box 实时导出 `95.0 KB` 与 `sing-box check` 通过、合成 9 协议配置通过；Android 更新提示按 UA 0.5.0 触发、0.8.0 不触发；`discover_web.py --dry-run` 与落盘实测通过；ruff / py_compile / node --check 通过；待 Actions 刷新与 Android tag 构建发布线上验收。

### v0.7.0 · 2026-12-27

- **节点级 24 小时可用历史**：采集器 `NODE_HISTORY_LEN=48`（每 30 分钟一轮，48 轮 = 24 小时），`attach_node_history()` 用 `type|server|port` 对应上一轮节点，在其 `hist` 48 位串后追加当前轮的 `1` 并左补齐；首次上线时旧快照没有 `hist`，按旧 `streak` 重建尾部，新节点为 47 个 0 + 1。节点卡片显示 48 格小竖条 + `N/48 轮存活`，体检弹窗新增「近 24 小时存活」行与完整条。
- **单节点分享**：体检弹窗新增「复制分享链接」（仅 vless / vmess / trojan / ss / hysteria2 / tuic 显示），浏览器端复用 `proxies.json` 按 Python `proxy_to_share_link` 同逻辑序列化生成标准链接；实测 184 个可导出节点与 Python 参考输出逐字节一致，其余 14 个 http/socks/wireguard 节点跳过。
- **自动源清理**：`discover.py` 新增 `prune_dead_auto_sources()`，每轮自动探测 `sources_auto.json`，仅永久 404/410 的源会移除（503/403 等瞬时失败保留）；同时移除内置 SOURCES 里两个 404 死源 `suduwuxiantop/vpn-guide`、`nostalume/FreeNodes`，总源数 324 → 322（291 内置 + 23 自动 + 8 网页）。
- **修复**：网页安卓端版本标签误跟网站版本变成 v0.6.1，实际 APK 仍 v0.5.0；现安卓端页准确显示 v0.5.0，页脚显示网站 v0.7.0。
- 验证：ruff / pyflakes / node --check / shot.py 通过；本地 Playwright 验证 60 张卡片各 48 格（2880 格）、首条 `1/48 轮存活`、弹窗 48 格与「复制分享链接」按钮→「已复制分享链接」；JS/Python 分享链接 184/184 完全一致；手机 390px 无横向溢出、0 报错；Actions 刷新部署与线上验收。

### v0.6.1 · 2026-12-27

- **失败源重试**：v0.6.0 的 10:33 刷新遇到 GitHub raw 对共享出口的瞬时 `503 Backend.max_conn reached`，324 源中有 81 个一次失败。现在主流程首轮结束后会对失败源按顺序间隔 0.6s 重试一次（`collect_source` 复用），并加强 `_HTTP` Retry（total/status=3、backoff 1.2）；既保留源健康透明，也不把瞬时 503 当成死源。

### v0.6.0 · 2026-12-27

- **产品功能补全（深挖一轮）**：
  - **节点变化（新增/掉线）**：采集器按 `type|server|port` 与上一轮快照对比，在历史记录写入 `new` / `dropped`；总览 KPI、趋势条 tooltip/摘要、本轮新增场景都展示变化。新增「本轮新增」场景（连续存活第 1 轮）与节点卡片「本轮新增」徽标；地区卡片新增本轮新增数量。
  - **筛选补全**：节点工具栏新增「国内估算上限」（100/150/200/300 ms），写入 hash `estmax`，清空/重置同步；场景选择与搜索等既有筛选保持。
  - **节点收藏**：节点卡片与体检弹窗都有星标（☆/★），按协议+服务器+端口记在浏览器 `localStorage`（键 `nodepulse:favs:v1`），支持「只看收藏」（hash `fav=1`）、计数与清空；不上传、不跨设备，换名仍可识别。
  - **源健康可视化**：总览快照概况增加「源健康 N / M 正常（K 个失败）」；页脚源胶囊悬停可看失败原因、解析出的订阅数与最新文章日期。
  - **每日文章源新鲜度保护**：`resolve_web_source` 从文章 URL 提取日期（`YYYYMMDD`/`YYYY-MM-DD`），超过 `max_age_days`（默认 3 天，8 个网页源已显式配置）判定停更并返回错误跳过，避免停更站点反复喂旧节点；`collect_source` 在源信息中记录 `article_date`。
- 验证：`ruff`、`pyflakes`、内联 JS `node --check`、`shot.py`、桌面 1440px + 手机 390px 八视图 Playwright（新场景/收藏/只看收藏/国内估算上限/hash/地区新增/源健康/0 报错 0 溢出）及 Actions 刷新部署、线上验收。

### v0.5.0 · 2026-12-27

- **全仓审计与旧兼容清理**：删除采集器中已不再收录的 `hysteria(1)` / `ssr` 分支和无消费者的 `page` 网页源类型；删除快照里前端从未读取的 `by_region` / `by_type` / `lite_count` / `subscription_path` / `lite_subscription_path` / `probe_error` / `note` 字段，地区统计改由前端从节点明细单源头计算。
- **修复**：`collect_quality` 在节点缺少复测样本时会提前 `continue`，导致该节点没有国内估算字段；现在所有存活节点都一定带 3 次复测统计与国内估算。严格延迟淘汰改为“3 次中至少 2 次成功才保留，全部失败才保留上一版”，不再因存活数 < 50 而整批跳过淘汰。存活历史裁剪修正为 48 条（24 小时），与页面标签一致。`_host_header` / `_path_of` 补齐 `h2-opts` 支持。`copyText` 接入 Android 原生桥，去掉 `document.execCommand` 旧回退。
- **移除旧兼容**：网页 JS 删除旧快照字段回退（`by_region` 重算、`computeQuality` 重算、`cnEstMs` 回退 `delay_ms`、`generated_unix` 回退解析、`dialog` 的 `open` 属性回退等），页面只接受当前快照契约；Android 壳删除 `badhope.github.io/nodepulse` 旧域名留 WebView 分支、未使用的 `appVersion` 桥和已废弃的 `setDatabaseEnabled`；Android 壳版本升至 0.5.0（versionCode 500）。
- **保留的必要兼容**：多种上游订阅格式（Clash YAML、Base64、分享链接）解析与清洗、api 归属服务回退、Android 8/9（API 26–28）存储分支、IP 自检接口回退。
- 验证：`ruff`、`pyflakes`、内联 JS `node --check`、`shot.py`、本地核心函数用例与 Actions 刷新/部署通过（见本轮验收记录）。

### v0.4.5 · 2026-12-27

- **继续扩充非 GitHub 每日文章源（6 → 8 个）**：新增 `web/v2rayfree.net`（列表 `https://v2rayfree.net/free-node/`，最新文章内 3 个当日 YAML + 2 个 TXT，本轮共 2684 条）与 `web/clashnodes.com`（列表 `https://clashnodes.com/free-node/`，最新文章内当日 YAML/TXT，本轮 3270 条）；两者与 FreeClashNode/ClashNode 同为“每日文章 + 日期文件名”结构，接入后由每轮刷新自动跟进最新文章。
- `sources_web.json` 共 8 个网页源（3 个固定订阅 + 5 个每日文章），总源数 304（293 内置 + 3 GitHub 自动 + 8 网页）；FAQ/首页文案同步更新。

### v0.4.4 · 2026-12-27

- **接入非 GitHub 网页源**：新增 `collector/sources_web.json`（6 个持续更新的站点/每日文章源）以及 `collect.py` 的 `resolve_web_source()` / `collect_source()`，每轮刷新时自动解析：
  - `direct`（固定订阅地址）：`v2rayfree.cc`（每日 60 节点）、`leidahub.top`（免费节点雷达，约每 6 小时，500 推荐节点）、`xrayvip.com`（每日 18 节点）；
  - `article`（每日文章）：`freenodesub.com/freenode/`（抓最新日期文章→文章内当日 `nodesub.freenodesub.com/YYYY/MM/...` YAML/TXT）、`freeclashnode.com/free-node/` 与 `clashnode.net/free-node/`（抓最新日期文章→文章内 5 个当日 `node.*.com/uploads/YYYY/MM/...` YAML）；
  - `page`（单页内每天变化订阅链接）已支持解析，保留给后续源；
  - 文章列表按 URL 中日期取最新；订阅 URL 优先 `.yaml/.yml` 再 `.txt`；单源失败不影响其它源，信息里带 `via: web`、`resolved` 和 `article` 方便排查。
- 依赖加入 `beautifulsoup4>=4.12`；`collector/requirements.txt` 更新；FAQ/首页文案同步更新为 300+ 源并解释网页源机制。实测 6 个源全部 ok：60 / 500 / 18 / 95 / 3023 / 3023 条（两个每日文章站为镜像站点，去重后不重复计入）。
- **评估后未纳入**：`nodefree.me`（首页最新文章停在 2026-12-16，已停更）、`tizilab.cc`（71 天未更新）、`vfast.life` / `so.xfxssr.me`（页面 503，无法自动取最新链接）、Telegram `t.me/s/*`（503 不可达）、`43.207.145.186:8080` proxypool 演示（页面更新停在 12-24）、GitLab `avencores/goida-vpn-configs`（单文件可达 10 万条/100MB，体积不适合每小时拉取）。

### v0.4.3 · 2026-12-27

- **延迟说明补全**：明确「国内≈」不是把海外实测值做加减，而是按出口地区独立估的绝对值——亚洲节点离海外采集机远、离国内近（如马来西亚：海外实测 230ms → 国内≈117ms，反而更低）；美国/欧洲节点离采集机近、离国内远（如美国：海外实测 7ms → 国内≈190ms，更高）。同步修正 FAQ 里“通常是美国机房”的过窄表述为海外机房（美区/欧区由 GitHub 调度决定）。页面/采集器版本 v0.4.3。

### v0.4.2 · 2026-12-26

- **为国内用户增加「国内≈」估算延迟**：采集机在海外，真实国内延迟无法直接测得；现在对每个节点按「出口地区经验区间」+ 复测波动/失败次数修正生成估算值，写入 `delay_est_cn_ms`、`delay_est_cn_range`（如香港/澳门约 55ms、台湾约 75ms、日本约 95ms、新加坡约 90ms、东南亚约 115ms、美国约 190ms、欧洲约 250ms，区间见 `CN_EST_GROUPS`；抖动 +`jitter×1.2` 封顶 70ms，3 次中有失败 +35ms，海外实测 >300ms 再上浮）；所有估算在页面上都明确标「≈ / 估算 / 非本地实测」，不冒充实测值。
- **页面/排序/地区视图接入估算值**：节点卡片在海外实测延迟旁显示 `国内≈Nms`，体检弹窗新增「国内估算延迟」（区间 + 方法说明）；新增排序「国内估算延迟从低到高（推荐）」并设为默认；场景「低延迟」改为国内估算 ≤ 200ms；地区页新增「国内估算最低」概况与「国内估算」指标，地区排序支持「国内估算从低到高」；总览 KPI 脚注显示国内估算均值，说明条与 FAQ 解释估算公式与局限。`quality` 增加 `avg_est_cn_ms`。
- `VERSION`/页脚升至 v0.4.2（安卓壳仍 v0.4.0 未变）。

### v0.4.1 · 2026-12-26

- **严格延迟复测**：存活节点体检时对同一节点连续测 3 次 `https://www.gstatic.com/generate_204`，取中位数作为 `delay_ms`，同时记录 `delay_samples`、`delay_min`、`delay_max`、`delay_jitter`、`delay_ok`/`delay_tries`；3 次里少于 2 次成功的节点直接淘汰，并按 3 次中位延迟重新排序后写出所有订阅（`clash-lite.yaml` 的 30 个也按复测值排序）。体检汇总新增 `latency_samples=3` 与 `latency_retested`。原因是原先只用单次 Mihomo 探测值，偶发低值/抖动会被当成真实延迟。
- **延迟口径透明化**：页面明确标注延迟由 **GitHub Actions 海外采集机**测得，只适合横向比较，不等于国内用户本地到节点的延迟（海外机到美国节点 6–7ms、国内实测数百毫秒并非数据造假，而是测量点不同）；总览 KPI 改为「采集机延迟（3 次中位）」，节点卡片/排行/弹窗/场景 Top3 显示波动 `±jitter` 与 3 次样本，弹窗新增完整样本与成功次数；FAQ 新增「为什么页面延迟只有几毫秒，我本地测却是几百毫秒？」并说明订阅 `AUTO` 分组会在客户端本地测速。
- 页面版本页脚 v0.4.1；采集器 `VERSION=v0.4.1`。

### v0.4.0 · 2026-12-26

- **网页功能**：新增「按场景直接选」与 Top 3 推荐（AI 助手 / 看流媒体 / 社交通 / 高纯净 / 稳字优先 / 低延迟），筛选写入 hash 可分享；新增「IP 自检」视图（浏览器直连 ipwho.is → ipapi.is 回退，节点对照、WebRTC 泄露提示，不经过本站服务器）；订阅页新增 stable / pure / v2ray.txt 三种格式与纯前端「定制订阅」生成器（下载或复制 YAML，不经过服务器）；新增按客户端分组的导入教程（安卓优先）。
- **安卓客户端**：新增 `android/` 原生 WebView 客户端（Java，minSdk 26，仅 INTERNET 权限；加载 `nodepulse.badhope.top`，支持 `clash://` 唤起外部客户端、在应用内保存定制 YAML 到手机下载目录、断网重试页、返回键后退、状态栏配色）；页面新增「安卓端」下载页与安卓 UA 顶部提示，APK 固定下载地址指向 GitHub Releases 的 `nodepulse-android.apk`；`.github/workflows/android.yml` 在推送 `v*` tag 时构建签名 release APK 并发布 Release（同时上传 `.sha256` 校验文件）。
- **自动发现新源**：新增 `collector/discover.py` 与 `.github/workflows/discover.yml`（每 8 小时一次 + 手动触发）：GitHub 仓库搜索 26 组关键词/topic + 代码搜索 7 组文件名，最近 60 天推送过滤，最多评估 60 个候选仓库、每仓最多 3 个订阅文件；复用现有解析/清洗逻辑，Mihomo 批量抽样 30 个节点实测，有效节点 ≥ 15 且存活 ≥ 2（存活率 ≥ 5% 或 ≥ 5）才自动写入 `collector/sources_auto.json` 并提交、镜像、派发刷新。`collector/collect.py` 启动时自动合并该文件，无需手改内置 SOURCES。
- **采集器输出**：`collect.py` 新增写出 `clash-stable.yaml`、`clash-pure.yaml`、`v2ray.txt`、`proxies.json`（`proxy_to_share_link` 支持 vless/vmess/trojan/ss/hysteria2/tuic）；刷新 workflow 的提交与冲突重放同步覆盖这些文件；`VERSION` 升至 v0.4.0。
- 版本 v0.4.0；页脚、README、数据快照同步；网页内所有订阅/导入链接仍指向 `https://nodepulse.badhope.top`。

### v0.3.1 · 2026-12-26

- 绑定自定义域名 **https://nodepulse.badhope.top/**（DNSPod 里 `nodepulse` CNAME → `badhope.github.io.`，GitHub Pages 自定义域名 + 强制 HTTPS）：页面标题、一键导入链接、订阅地址、`site/index.html` 内的 `SUB_URL`/`LITE_URL`、README 与 `site/CNAME` 全部切到新域名；旧 `badhope.github.io/nodepulse` 由 GitHub Pages 自动 301 跳转。

### v0.3.0 · 2026-12-26

- 按「通用能力不重复造轮子」做了一次依赖与代码审计，替换掉 4 处手写通用逻辑：
  1. **国家/地区表**：删掉手写的 `CODE_NAMES` / `EXTRA_CODE_NAMES` / `REGIONS`（118 个中文名 + 31 组别名），改用 `babel`（CLDR 中文名）+ `pycountry`（ISO 3166 alpha-2 / alpha-3）自动生成；只保留 6 个界面短名覆盖（香港、澳门、阿联酋、波黑、多米尼加、印尼）和少量城市补充词。`region_from_code()` 现在能给全部 249 个 ISO 国家/地区中文名，`flag_from_name()` 可识别全部国旗（原来只认 31 国）；31 个常用地区用节点名检测的行为与旧版 200 个线上节点逐一比对无差异。
  2. **YAML 序列化**：`_SafeDumper` 从纯 Python `SafeDumper` 改为优先使用 PyYAML 自带的 libyaml C 实现 `CSafeDumper`（没有 libyaml 时自动回退），保留给「看起来像数字/布尔」的字符串加引号的 representer；166,503 个节点的探测配置 dump 从 60.9 秒降到 25.1 秒（约 2.4 倍）。
  3. **HTTP 重试与连接复用**：`fetch_source()` 手写的「3 次循环 + 1.5s/3s 退避」改为 `requests.Session` + `urllib3.Retry`（500/502/503/504、GET、backoff_factor=1.5、连接池复用），`ipwho_lookup()` 共用同一会话；404/503 报错行为保持一致。
  4. **依赖声明**：`collector/requirements.txt` 增加 `babel>=2.15`、`pycountry>=24.6`。
- 评估后**保留**手写的部分：① 分享链接解析（vmess/vless/trojan/ss/hysteria2/tuic）——实测 `subconverter-py` 只支持 4 种协议、不含 REALITY/hysteria2/tuic 且要求 Python≥3.13，`tindy2013/subconverter` 是额外转换服务二进制，接入更重还会丢新协议；现有解析器紧贴 Mihomo 字段（293 个源实测零失败），继续保留；② 前端继续原生 `<dialog>`、`URLSearchParams`、CSS 与零依赖，不引框架；③ Scamalytics 欺诈分没有免费官方 API，保留公开页抓取 + 启发式兜底。
- 页脚与 `data.json` 的版本号同步为 v0.3.0。

### v0.2.0 · 2026-12-26

- **GitHub 全量补漏**：这次做了系统性扫库——38 组中英文关键词与主题（`topic:clash`、`topic:v2ray`、`topic:vless`、`topic:shadowsocks` 等）按 updated 翻页到 GitHub 搜索上限，再用 GitHub 代码搜索按文件名（`filename:clash.yaml`、`proxies filename:sub.txt` 等 14 组）补漏，共登记 **11,223 个仓库**；过滤后对 **2,804** 个名称相关仓库（2026-11-01 后仍有推送）与 **817** 个代码搜索补漏仓库逐个抓树、试解析（合计 3,400+ 个仓库），得到 1,151 个可用订阅文件；相对现有 55 个源去重后，新增 ≥25 个唯一节点的订阅源共 **238 个**，全部接入，公开源 **55 → 293**，去重后候选约 **6.9 万 → 19.1 万**（实测 191,294 个）。
- `normalize_proxies` 默认上限 90,000 → 230,000；workflow `timeout-minutes` 35 → 60（全量 19 万级候选实测一轮 25.5 分钟：alive 1339s、quality 1484s；GitHub `schedule` 仍每 30 分钟触发，上一轮未跑完时排队顺延）。
- 全量扩源踩到并修掉的兼容问题（均会让 Mihomo 整体拒绝启动）：① 节点名全局唯一——原节点名本身可能就叫「xxx · 2」，与自动冲突后缀撞名，现改为 while 递增直到不重复；② vmess 缺 `alterId` 自动补 0；③ 老源把浏览器指纹写在 `fingerprint`（Mihomo 里那是证书 pin 字段）→ 迁移到 `client-fingerprint`，不像浏览器指纹的直接丢弃该字段；④ hysteria(1) 缺 `up` / `down` 自动补 `10 Mbps` / `50 Mbps`；⑤ 缺 `uuid` 的 vless、缺 `private-key` 的 wireguard 提前剔除。
- 页面副标题 / FAQ / 页脚同步 293 源与 v0.2.0。

### v0.1.0 · 2026-12-26

- **撤掉放在香港野草云机（Astra 那台）上的外部心跳**：`nodepulse-dispatch.timer` / `nodepulse-dispatch.service` 已停止并删除，`/opt/nodepulse-dispatch/` 已整目录删除，该机不留 NodePulse 的任何单元、脚本或 token 副本；NodePulse 不再借用其它项目的服务器。
- 刷新时钟改回纯 GitHub Actions 自带的 `schedule`（cron `7,37 * * * *`，每 30 分钟一轮）；不承诺精确到分钟——GitHub 免费调度在高峰期会延迟，页面顶部按实际快照时间显示「上次 X 分钟前」。
- 保留 0.0.18 里与服务器无关的加固：`Checkout` 的 `ref: main` + 全量历史、push 被抢先时的快照重放（只重放 `data.json` / `clash*.yaml` 并把快照重新注入最新的 `index.html`，不再整份覆盖页面模板，避免冲掉并发提交的文案与版本号）、体检未应答节点补测、以及每次刷新后自动镜像推送 Gitee / GitCode（用仓库 Secrets `GITEE_TOKEN` / `GITCODE_TOKEN`）。
- 版本号从 0.0.18 起改用语义化版本，本版记为 v0.1.0（代码里的 `VERSION`、`data.json` 与页脚同步）。

### 0.0.18 · 2026-12-26（其中外部心跳部分已在 v0.1.0 移除）

- 修「每 30 分钟刷新」名不副实：GitHub Actions 的 `schedule` 在个人公开仓会延迟数小时（0.0.17 上线后 13:41→21:41 之间 8 小时没有一次定时触发，实际只跑了 21:41 / 05:42 / 13:31 三轮）。现在由香港机上的 systemd 定时器 `nodepulse-dispatch.timer` 每 30 分钟调一次 GitHub `workflow_dispatch` 当主时钟（脚本与 token 放在 `/opt/nodepulse-dispatch/`，不依赖其它项目的服务）；workflow 的 `schedule` 改成每 6 小时一次的兜底，cron 表达式同步写进 README。每次刷新提交后 workflow 还会用仓库 Secrets 里的 Gitee / GitCode token 自动把 `main` 镜像推到两端（失败只打 warning，不阻塞 Pages 部署），三端不再依赖手动补推。
- workflow 并发竞态加固：`Checkout` 固定 `ref: main`，避免 `schedule` 排队较久后 checkout 停留在旧 SHA 导致 push 被拒（0.0.17 的 05:42 定时 run 失败就是这个问题）；「Commit refreshed snapshot」在 push 被抢先时把本次快照文件重新盖到最新 `origin/main` 上再提交推送，不依赖 rebase 解冲突。
- 体检补测：`collect_quality` 对第一遍 trace 没应答的节点（0.0.17 有 15/200 个）单独换新监听口再补测一次，trace 超时放宽到 15 秒；未能补测的才会保持「未知」。

### 0.0.17 · 2026-12-25

- 订阅源从 35 个扩到 55 个：用 22 组关键词重新检索 GitHub（1,024 个候选仓库，排除已有源与旧候选后对 224 个新仓库逐个抓树、试解析、算去重后新增量），再叠加此前评估过但未接入的候选做贪心增量挑选，最终接入 20 个活跃源：jagger235711/V2rayCollector、kort0881/vpn-vless-configs-russia、nikita29a/FreeProxyList、ALIILAPRO/v2rayNG-Config、AmazingCoderA/PypsCFG、pog7x/vpn-configs、mirrorrepomagic/free-v2ray-public-list、R3ZARAHIMI/tg-v2ray-configs-every2h、kasesm/Free-Config、mehrdadmb2/V2ray_Sub、Diversan313/apex-parser、MahanKenway/Freedom-V2Ray、svinakraft-maker/FlareFeed、lanzm/MetaFetch、share-daily/node、hamedcode/port-based-v2ray-configs、myominn062-svg/mk-studio-vpn-service、F0rc3Run/F0rc3Run、MohammadBahemmat/V2ray-Collector、LeilaoMi/AutoMergePublicNodes-Optimized。
- 去重后的候选规模从约 3.1 万提到约 7.2 万（新增约 4.2 万唯一节点）；`normalize_proxies` 默认上限 40,000 → 90,000，探测并发默认 192 → 256，避免大名单被截断或探测超时。
- 页面副标题、页脚版本与问答里的源数同步为 55 / 0.0.17。

### 0.0.16 · 2026-12-25

- 订阅页新增「一键导入 Clash」：按钮指向 `clash://install-config?url=…&name=NodePulse` 深链，装了 Clash Verge Rev、Clash Meta for Android、FlClash 等客户端的设备点一下就会唤起客户端并新建订阅（客户端需自己支持该协议，打不开时仍可复制链接手动导入）；轻量订阅也加了「一键导入轻量版」，总览常用操作栏同步放了一键导入按钮。
- 点击后弹一条提示：没反应就说明本机没有支持 `clash://` 的客户端，可改用复制订阅链接；同时补充问答「一键导入 Clash 是怎么工作的？打不开怎么办？」与「客户端怎么保持最新？」（把客户端自动更新间隔设为 30–60 分钟即可，网页本身每 5 分钟自动重读 `data.json`）。
- 导入步骤说明改为「一键导入 Clash / 或者手动导入 / 选组使用」三步。

### 0.0.15 · 2026-12-25

- 地区改为按「实测出口国家」归属：0.0.14 那轮体检发现 186 个存活节点里 133 个（72%）的节点名地区和真实出口对不上——20 个写着「乌克兰」的节点全部出口在加拿大，19 个「英国」出口在美国，18 个「德国」出口在美国；地区视图、地区筛选和按地区订阅分组此前都按节点名，等于把大半节点分错了区。现在挑选前先给每个自称地区里最快的 25 个存活节点（最多约 800 个）测一次真实出口国家（`check_exit_countries`，约 1–2 分钟），之后地区保底、配额、地区视图、订阅分组全部按真实出口；节点名里标的地区存进 `claimed_region`，体检弹窗会写明「节点名标的是 X，实测出口在 Y，本页地区按出口归属」，总览和地区卡的「地区不一致」仍按自称地区 vs 出口统计。
- 体检阶段（`collect_quality`）如果出口国家和当前地区仍不同，同样把地区改成出口国家，保证数据一致。
- 补上 `CN → 中国` 的中文名（之前 REALITY/出口为 CN 的节点地区会直接显示 `CN`）。

### 0.0.14 · 2026-12-25

- 修复扩源后总览冒出的 20 个「其他」地区节点：地区挑选的第 2 步（按延迟补齐）此前没跳过「其他/未知」，比命名地区快得多的未知节点就占掉了 20 个配额；现在第 1、2 步都跳过「其他」，只有命名地区凑不满 200 个时才用它们兜底。
- 同一 `server:port` 不再重复占名额：0.0.13 首轮 200 个存活里有 44 个是同一端点的不同配置（实际只有 156 个不同端点，如 `173.232.201.15:11371` 出现了 4 次）；挑选时同一端点只留延迟最低的一个，空出的名额还给其它节点。
- 地区归属查询限量到前 300 个：3 万候选里名字看不出地区的存活节点有 2,500 多个，全部去查 ipwho.is 撞了限流（只回了 1,019 个），连出口 IP 的归属都查不到，导致 200 个存活全部显示 `ip_kind=未知`；现在只查延迟最低的前 300 个未知地区服务器，出口归属恢复正常。

### 0.0.13 · 2026-12-25

- 订阅源从 23 个扩到 35 个：新增 looomix/Node-Configs、0xRadikal/Free-v2ray-Configs、igareck/vpn-configs-for-russia、rekt0ro/ProxyRift、4n0nymou3/multi-proxy-config-fetcher、cbusifabcap/daily_free_vpn、SnapdragonLee/SystemProxy、freenodess/freenodess（Clash YAML），以及 MustafaBaqer/VestraNet-Nodes、Alirewa/V2ray-Configs、mfuu/FreeProxies、Firmfox/Proxify（分享链接订阅）；单轮去重后的候选节点从约 10,500 个增加到约 31,000 个，去重上限从 16,000 提到 40,000。
- 新增分享链接解析器：支持 `vless://`（含 REALITY）、`vmess://`、`trojan://`、`ss://`（SIP002 与旧版整段 Base64）、`hysteria2://` / `hy2://`、`tuic://`，Base64 包裹的链接列表也能自动解码后解析，再转成 Clash 节点参与去重与探测。
- 兼容性清洗：SS 的 `chacha20-poly1305` 等写法自动改成 Mihomo 认可的 `chacha20-ietf-poly1305`；SS-2022 密钥长度不对、VLESS 的旧版 `xtls-rprx-direct` 流控、REALITY short-id 非法的节点在探测前直接剔除或修正，避免个别坏节点让 Mihomo 拒绝启动。
- 修复 YAML 写出：PyYAML 会把 `09` 这类纯数字字符串裸写成数字，Mihomo 读回时报 `invalid REALITY short ID`；现在导出配置时给「看起来像数字/布尔」的字符串自动加引号。
- 探测并发默认从 64 提到 192（3 万级候选时 64 并发要跑近 20 分钟，192 并发约 6–8 分钟），并每 20 秒在日志里打印 `probing 已完成/总数 alive=…` 进度；`client-fingerprint` 写成 `unsafe` 等非法值的节点自动改成 `chrome`。

### 0.0.12 · 2026-12-25

- 订阅源拉取加容错：单个源失败时按 1.5s / 3s 退避重试，最多 3 次；订阅源并发从 6 降到 4。起因是 0.0.11 那轮 `raw.githubusercontent.com` 对并发拉取回 `503 Backend.max_conn reached`，Barabama/FreeNodes、Au1rxx、VPN-Subcription-Links、xyfqzy 四个大源同时失败，候选节点从 10,537 掉到 4,319；重试后这种瞬时 503 不会再让整轮候选缩水。

### 0.0.11 · 2026-12-25

- 地区名统一：新增 `EXTRA_CODE_NAMES` 补充中文名表（爱尔兰、比利时、卢森堡、尼泊尔、斯里兰卡等 70 多个国家/地区），`REGIONS` 之外的国家也用固定中文名；修复 ip-api 对同一国家偶尔给出两种写法（如 IE 的「爱尔兰」与「爱尔兰共和国」）导致总览「覆盖地区」与地区视图卡数相差 1 的问题。出口地区的中文名也走同一张表。

### 0.0.10 · 2026-12-25

- 地区保底名额从 4 个（`max(3, max-alive / 50)`）调回 2 个（`max(2, max-alive / 100)`）：0.0.9 那轮地区归属恢复后有 63 个地区有存活节点，4 个保底直接把 200 个名额全占满，平均延迟被抬到 121 ms；改成 2 个后既能保住 60+ 个地区的覆盖，又把剩余名额还给低延迟节点。

### 0.0.9 · 2026-12-25

- 地区归属与出口 IP 归属增加兜底：`ip-api.com` 批量接口每块重试一次、连续两块失败即判定不可用并提前结束（不再为每块干等 25 秒）；没拿到结果的 IP 自动改用 `ipwho.is`（HTTPS、免密钥）逐个补查，地区名仍用中文映射，出口 ISP / ASN / 机房标记也一并补齐。
- 起因：0.0.8 那轮 GitHub Actions 上 ip-api 批量接口全部超时，导致 20 个节点被归进「其他」、出口 ISP / IP 类型全部变成「未知」；加入兜底后这类单点故障不会再拖垮整轮数据。

### 0.0.8 · 2026-12-25

- 存活节点挑选加入「地区保底」：每个地区先留 `max(3, max-alive / 50)` 个名额（默认 4 个，取该地区延迟最低的节点），剩余名额再按延迟全局排序、受每地区 20 个的软配额约束；扩源到 10,500 个候选后地区覆盖从 19 个回升，香港、韩国等小地区不再被全部挤掉。

### 0.0.7 · 2026-12-25

- 订阅源从 10 个扩到 23 个：新增 Barabama/FreeNodes、Au1rxx/free-vpn-subscriptions、VPN-Subcription-Links/ClashX-V2Ray-TopFreeProxy、Ruk1ng001/freeSub、shaoyouvip/free、kooker/FreeSubsCheck、haiwanai/free-nodes、xyfqzy/free-nodes、lemonnova/free-clash-nodes、awesome-vpn/awesome-vpn、zhuhaiuk/free-nodes、ghostLL/free-nodes、sunmiao4458/free-proxy-airport，均核实仍在每日/每小时更新。
- 单轮去重后的候选节点从约 3,250 个增加到约 10,500 个；去重上限从 6,000 提到 16,000，订阅源并发拉取从 4 提到 6。
- 页面「公开订阅源」数量改为按数据动态显示（首屏副标题与问答），页脚来源胶囊随当轮结果列出 23 个源各自贡献的节点数。
- Actions 运行超时从 25 分钟放宽到 35 分钟，运行摘要增加采集源成功数。

### 0.0.6 · 2026-12-25

- 新增「地区」视图：四张概况卡（覆盖地区 / 节点最多 / 延迟最低 / 纯净分最高）、地区排序（节点数 / 平均延迟 / 平均纯净分 / 名称）与地区卡片网格（节点数、平均延迟、最低延迟、平均纯净分、平均可通服务数、A 级与地区不一致数量），点卡片跳到节点视图并带上地区筛选。
- 「体检」视图的纯净度排行新增排序：纯净度从高到低（默认）、从低到高、延迟从低到高、可通服务从多到少。
- 视图筛选状态写入 hash 查询串（`#nodes?region=…&grade=…&service=…&streak=…&sort=…&q=…`、`#check?grade=…&service=…&mismatch=1&sort=…`、`#regions?sort=…`），可分享、可收藏，点页签回到默认筛选；总览地区分布面板加「按地区看 →」入口。

### 0.0.5 · 2026-12-25

- 页面重构为「平台」布局：吸顶顶栏 + 五个视图（总览 / 节点 / 体检 / 订阅 / 问答）hash 路由切换，顶部常驻自动采集状态与刷新按钮。
- 总览新增五张 KPI（存活 / 连存 2 轮+ / 平均纯净分 / 覆盖地区 / 平均延迟）、常用操作条、最干净的 6 个节点与快照概况；地区胶囊、纯净度横条、服务连通胶囊点击后直接跳到节点视图并带上筛选。
- 新增「体检」视图：四项体检指标、12 项服务连通进度条、纯净度排行（等级 / 服务 / 地区不一致筛选，分页 50 条）与「节点名与出口地区对不上」清单。
- 新增「订阅」视图（订阅卡片 / 轻量订阅 / 三步导入 / 分组说明）与「问答」视图（8 条常见问题）。
- 节点视图新增当前筛选汇总条与一键清空；页面每 5 分钟自动重新读取 `data.json`。

### 0.0.4 · 2026-12-25

- 新增「节点体检」：对全部存活节点实测出口 IP（每节点一个临时 mixed 监听口 + Cloudflare trace）、ip-api 归属（ISP / ASN / 机房 / 代理 / 移动标记）和 Scamalytics 欺诈分，换算成 0–100 的纯净度并分 A / B / C / D 四档。
- 新增 12 项服务连通测试（Google、YouTube、GitHub、ChatGPT、Claude、Gemini、Netflix、Disney+、TikTok、Spotify、Telegram、X），通过 Mihomo delay 接口逐节点实测。
- 记录出口国家与节点名地区是否不一致 `mismatch`；快照新增 `quality` 汇总与节点级体检字段（`exit_ip`、`exit_isp`、`exit_asn`、`ip_kind`、`fraud`、`purity`、`grade`、`svc`、`mismatch` 等）。
- 页面新增纯净度分布、服务连通胶囊、纯净度筛选与「纯净优先」排序；节点卡片加纯净度徽章与服务摘要，点击卡片弹出体检详情。
- 采集脚本新增 `--skip-quality` 开关；Actions 运行摘要补充体检汇总，超时放宽到 25 分钟。

### 0.0.3 · 2026-12-25

- 新增连续存活轮数 `streak`：按 `type|server|port` 与上一轮快照对比，连存节点在页面显示「连存 N 轮」徽章，可按稳定度筛选、按稳定优先排序。
- 名字里看不出地区（其他）的存活节点，按服务器 IP 用 ip-api.com 批量归属补全地区。
- 新增轻量订阅 `clash-lite.yaml`（延迟最低的前 30 个）与对应的下载/复制入口。
- 页面列表改为分页渲染（每次 60 个 + 显示更多），工具栏改为自适应换行，移动端更整齐。
- 快照新增 `stable`、`lite_count`、`lite_subscription_path`，历史采样附带 `stable`。

### 0.0.2 · 2026-12-25

- 订阅源从 4 个增加到 10 个，单轮唯一节点从约 2,860 个提升到约 3,240 个。
- 默认最多保留 200 个存活节点：每个地区先留 `max(2, max-alive / 100)` 个保底名额（取该地区延迟最低的），其余按延迟排序、每个地区不超过 `max(8, max-alive / 10)` 的软配额。
- `clash.yaml` 增加按地区划分的 url-test 分组，`PROXY` 里可以直接挑地区；补上国内直连规则。
- 探测阶段遇到无法解析的节点时自动剔除并重试，不再因为一个坏节点丢掉整轮。
- 快照新增地区分布（`by_region`）、协议分布（`by_type`）与最近 96 次存活历史（`history`）。
- 页面新增存活趋势、地区分布胶囊、排序下拉、节点名复制、数据新鲜度提示、使用步骤与常见问题。
- Actions 增加运行摘要（`GITHUB_STEP_SUMMARY`）。

### 0.0.1 · 2026-12-25

- 首个版本：4 个订阅源、Mihomo 探测、GitHub Pages 自动刷新。

## 免责声明

- 免费公共节点极不稳定，可能几分钟后就失效，这是常态而不是故障。
- 不要在这些节点上登录敏感账号、输入密码/验证码、绑卡或进行支付。
- 本项目仅用于学习网络工具与自动化采集，请遵守所在地区的法律法规与网络使用约定。

## 许可证

[MIT](LICENSE)