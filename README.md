# NodePulse · 节点脉搏

把公开订阅源里的 Clash 节点收集起来，筛掉沉睡的，留下还在呼吸的。

NodePulse 是一个自动刷新的免费节点站：每 30 分钟从 55 个公开 GitHub 订阅源拉取节点，合并去重，用 Mihomo 逐节点测延迟，只发布存活的节点，并顺手给每个存活节点做一次体检（出口 IP、纯净度、服务连通），同时生成一份可以直接导入 Clash / Mihomo 的订阅文件。

- 站点：https://badhope.github.io/nodepulse/
- Clash 订阅：https://badhope.github.io/nodepulse/clash.yaml
- 轻量订阅（延迟最低的前 30 个）：https://badhope.github.io/nodepulse/clash-lite.yaml
- 版本：v0.1.0

## 它做什么

1. 并发拉取 55 个公开订阅源（含几个聚合仓库），兼容 Clash YAML、Base64 编码的订阅，以及 `vless://` / `vmess://` / `trojan://` / `ss://` / `hysteria2://` / `tuic://` 分享链接（含 Base64 包裹的链接列表），链接会先转换成 Clash 节点再统一去重。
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
9. 另写一份轻量订阅 `clash-lite.yaml`：只取延迟最低的前 30 个节点，分组与规则同上。
10. 写入 `site/clash.yaml`、`site/clash-lite.yaml` 与 `site/data.json`（含地区分布、协议分布、连续存活轮数、体检汇总和最近 96 次存活历史），同时把快照嵌入 `site/index.html`，页面即使不能 `fetch` 也能先显示上一轮结果。
11. 刷新时钟：只用 GitHub Actions 自带的 `schedule`（cron `7,37 * * * *`，每 30 分钟一轮），把运行摘要写进 Actions 页面并把 `site/` 发布到 GitHub Pages；不占用任何外部服务器。GitHub 免费调度在高峰期可能延迟或跳过，页面顶部会如实显示上次刷新时间；每次刷新提交后 workflow 会用仓库 Secrets 把 `main` 自动镜像到 Gitee / GitCode。

## 页面

- 纸色与墨绿、衬线标题的单文件静态页面，不依赖任何前端框架；整理成「平台」布局：吸顶顶栏 + 六个视图（`#overview` 总览 / `#nodes` 节点 / `#regions` 地区 / `#check` 体检 / `#subscribe` 订阅 / `#faq` 问答），用 hash 路由切换，移动端页签横向滚动。
- 顶栏常驻品牌、页签、自动采集状态（上次刷新相对时间，超过 2 小时标红）与「↻ 刷新」按钮；每 5 分钟自动重新读取 `data.json`。
- 总览：五张 KPI（当前存活 + 存活率/累计收集、连存 2 轮+、平均纯净分、覆盖地区、平均延迟）、常用操作（一键导入 Clash / 复制订阅 / 下载 clash.yaml / 复制轻量订阅 / 查看体检）、存活趋势条（最近 96 次采集，悬停看时间与数量）、地区分布胶囊（点一下直接跳到节点视图并带上该地区筛选，右上角「按地区看 →」进地区视图）、纯净度分布（A/B/C/D 横条，点击按等级筛选）、服务连通胶囊（点一下按服务筛选）、最干净的 6 个节点、快照概况。
- 节点：搜索（名称 / 地区 / IP / ASN / 协议 / 服务）、地区 / 协议 / 纯净度 / 稳定度筛选与排序；当前筛选汇总条可一键清空；卡片显示「连存 N 轮」与纯净度徽章、「可通 8/12 · Google / YouTube …」摘要，点击卡片或「体检详情」弹出体检弹窗（出口 IP、出口地区、IP 类型、ISP / ASN、欺诈分、纯净度、延迟、连存轮数、协议与服务器、12 项服务连通明细，地区不一致时单独提示）。
- 地区：四张概况卡（覆盖地区 / 节点最多 / 延迟最低 / 纯净分最高），可按节点数、平均延迟、平均纯净分、名称排序；每张地区卡片展示节点数、平均延迟、最低延迟、平均纯净分、平均可通服务数、A 级与地区不一致数量，点卡片直接跳到节点视图并带上该地区筛选。
- 体检：已测出口 / 平均纯净分 / A 级纯净 / 地区不一致四项指标，12 项服务连通进度条（点击按服务筛选排行），纯净度排行（可按纯净度从高到低 / 从低到高 / 延迟从低到高 / 可通服务从多到少排序，可按等级、服务、只看地区不一致筛选，分页 50 条），以及「节点名与出口地区对不上」清单（点胶囊看体检）。
- 视图筛选状态写入 hash 查询串，可分享、可收藏、可前进后退：`#nodes?region=美国&grade=A&service=chatgpt&streak=2&sort=purity&q=…`、`#check?grade=A&service=netflix&sort=delay&mismatch=1`、`#regions?sort=delay`；点页签本身会回到默认筛选。
- 订阅：固定订阅地址与「一键导入 Clash」（`clash://install-config?url=…`，支持 Clash Verge Rev / Clash Meta for Android / FlClash 等）及复制 / 下载按钮、轻量订阅（同样可一键导入）、三步导入说明、分组说明。
- 问答：8 条常见问题（刷新来源、存活波动、分组、延迟、安全、纯净度算法、服务连通、地区不一致）。
- 点击节点名可复制名称；所有视图移动端自适应。

## 本地运行

需要 Python 3.11+ 与可执行的 Mihomo。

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
| `--skip-quality` | 关闭 | 跳过出口 IP / 纯净度 / 服务连通体检（本地调试用） |

如果所有订阅源都请求失败，或者没有任何节点通过探测，脚本会保留上一版 `clash.yaml` 与页面数据并返回非零，不会用空结果覆盖线上订阅。

## 目录

```
collector/collect.py          采集、去重、Mihomo 探测与写出
collector/requirements.txt    Python 依赖
site/index.html               静态页面（内联样式与脚本）
site/data.json                最近一次采集快照（自动生成，含历史）
site/clash.yaml               Clash / Mihomo 订阅（自动生成）
site/clash-lite.yaml          轻量订阅：前 30 个最低延迟节点（自动生成）
.github/workflows/refresh.yml 定时采集与 Pages 部署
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

0.0.7（2026-12-25）新增的 13 个源都是核过仍在每天/每小时更新、且原始文件是 Clash YAML 的仓库；0.0.13 新增的 12 个源里，前 8 个是 Clash YAML，后 4 个是分享链接订阅，用 0.0.13 新增的链接解析器转换；0.0.17 新增的 20 个源里 16 个是分享链接订阅（多数是每条链接都带完整体验参数的 vless/vmess/trojan/ss/hysteria2 列表）、4 个是 Clash YAML（Diversan313/apex-parser、lanzm/MetaFetch、share-daily/node、LeilaoMi/AutoMergePublicNodes-Optimized，其中 LeilaoMi 为聚合去重后的 YAML）。聚合仓库会和其它源有重叠，由去重逻辑合并。

这些节点来自公开网络，不属于本项目，也不保证长期可用。NodePulse 只做收集、去重与延迟探测，不托管、不运营任何节点。

## 更新记录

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