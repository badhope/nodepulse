# 开源参考项目能力覆盖矩阵（v0.23.0）

> 目标：参考仓已有的核心能力，NodePulse 要么已经覆盖、要么以更适合本站（无账户、静态发布 + GitHub Actions + Cloudflare）的方式等价实现，并保留/扩大 NodePulse 自有超出项。GPL / AGPL 项目只学习功能设计与接口行为，不复制源码。

| 参考项目 | 参考核心能力 | NodePulse 对应 | NodePulse 超出项 |
| --- | --- | --- | --- |
| beck-8/subs-check (GPL-3.0) | 订阅合并/去重、存活检测、测速、流媒体解锁、重命名、格式转换、通知渠道、Web 面板、Cron | 300+ 源合并去重、Mihomo 逐节点探测、严格 3 次延迟、10 平台解锁、下载+上传测速、重命名模板、21 种固定订阅文件（含 `shadowrocket.txt`）输出、上一轮存活 + 跨轮历史回收池（`revival-pool.json` 最多 6 轮/240 候选，每轮召回上限 80 重新体检）、Cloudflare Worker Cron 每 30 分钟、Actions 摘要；v0.18.0 新增探测顺序可复现打乱 `--probe-seed`（`shuffle-test-order`）与可选刷新 Webhook（通用 JSON/飞书/Discord） | 静态页面直接浏览/筛选节点、IP 自检、24h 节点存活与延迟历史、SSH22、EDNS DNS 区域、可分享筛选 hash、QR 码、暗色主题、节点/订阅二维码；通知/Web 管理面板按本站无账户静态定位不适用 |
| faceair/clash-speedtest (GPL-3.0) | 延迟/丢包、下载/上传速度、解锁过滤、重命名模板、输出文件、Gist/Repo 上传、fast/download/full 模式 | 3 次严格延迟 + 丢包率、单连接 1.5MB 下载 + 512KB 上传、10 平台解锁筛选、模板重命名、21 种固定订阅文件（含 `shadowrocket.txt`）输出、上传速度/丢包筛选、分流规则模板、自动发布本站与 GitHub | 每个存活节点 10 平台实际解锁、纯净度/欺诈分、SSH22/DNS 区域、历史趋势、网页筛选与 QR；Gist/Repo 上传由本站自动发布替代 |
| AirportR/fulltclash (BSD-2-Clause) | Netflix/YouTube/Disney+/Bilibili/OpenAI/Claude/Spotify/TikTok/Wikipedia 解锁、IP 欺诈度、DNS 区域、SSH22、延迟/下载、Telegram 机器人、绘图 | 10 平台实际解锁（另含 Gemini）、Scamalytics 纯净度、EDNS DNS 解析区域、SSH22、3 次延迟、下载+上传速度、Cloudflare Cron | 无需 Telegram/服务器、静态网页 + 多格式订阅 + 历史趋势 + 定制订阅；Telegram 交互/绘图按本站无账户定位不适用 |
| sub-store-org/Sub-Store (AGPL-3.0) | 多格式解析/输出、过滤/正则、重命名、排序、脚本处理、远程订阅组合 | 21 种固定订阅文件、浏览器端定制订阅可导出 12 种客户端格式（Clash、sing-box、Surge、Surfboard、Quantumult X、Loon、Shadowrocket、Stash、Egern、Xray JSON、URI 明文、v2ray / Shadowrocket Base64 分享链接；多选地区/协议/门槛/解锁/上传/丢包/SSH/DNS/采集延迟/包含排除 + 正则模式 + 7 种排序 + 13 占位符重命名模板 + 6 种分流规则模板，URI 与 Base64 输出保持原始纯链接/纯 Base64）、固定子集订阅、可选自定义 JS 过滤表达式（v0.18.0） | 无账户本地生成、预览/下载/复制、QR 码、固定公开订阅与 30 分钟自动刷新 |
| realchendahuang/sub-store-cloudflare (AGPL-3.0) | Workers + D1 后端、订阅转换托管 | 静态 Cloudflare Pages + Worker 定时调度与 `/sub` 按 UA 自动分发 + GitHub Actions 采集；无状态、不存用户数据 | 零后端依赖、无数据库维护、公开节点自动体检与页面 |
| lemonnova/free-clash-nodes (无 LICENSE，仅参考交互) | Clash/Surge/Shadowrocket/v2rayN 变体、亚洲/高速子集、二维码、分流配置、状态摘要 | `clash-asia.yaml`、`clash-fast.yaml`、`clash-asia-fast.yaml`、`shadowrocket.txt`、`shadowrocket.conf`、`surge.conf`、`v2ray.txt`、订阅与单节点 QR 码、分流规则模板、源/状态摘要 | 21 种固定订阅文件（含 `shadowrocket.txt`）（含 `clash-asia-fast.yaml` 亚洲高速联合子集）、10 平台解锁、上传/下载测速、SSH22/DNS、节点历史、IP 自检（v0.23.0 增加浏览器端本机网络复测并对照采集机均值）、源健康跨轮对比（新增失败/恢复/持续失败 + 错误摘要，v0.23.0）、定制订阅、安卓客户端；第三方转发地址按本站 CF 直连定位不采用 |
| MetaCubeX/metacubexd (MIT) | Mihomo 仪表盘：搜索、排序、筛选、延迟测试、主题、连接/日志视图 | 搜索、多选筛选、7 种排序、场景 Top3、延迟/解锁/下载/上传/丢包/SSH/DNS/采集延迟筛选、节点并排对比（15 项指标）、节点详情、IP 自检与本机复测、可分享筛选 hash、节点对比分享链接（`#nodes?cmp=...` + 复制对比链接）、亮/暗主题切换、移动端底部面板弹窗（v0.23.0） | 无需运行 Mihomo 控制端口；自动采集与体检、订阅生成、历史；实时连接/日志/规则面板不适用（本站不代理流量） |
| MetaCubeX/ClashMetaForAndroid (GPL-3.0) | 安卓客户端、订阅导入、配置管理、VPN 服务 | 轻量 WebView 安卓壳 `v0.23.0`（收纳原始功能始于 v0.14.0，版本号已随站点统一）：一键唤起 Clash、系统分享订阅、保存定制配置、返回/离线重试、固定签名升级；网页本身适配手机 | 不申请 VPN/存储权限、不内置代理内核、网页内容自动更新；不复制 GPL 代码 |
| concord-net/FlClash (GPL-3.0) | Flutter 多端客户端、订阅导入、主题、分应用代理、备份 | 安卓 WebView 壳 + 移动端响应式页面；订阅一键导入、QR 码、系统分享、离线重试、底部面板弹窗（v0.23.0） | 不打包代理内核；不复制 GPL 代码 |
| clash-verge-rev/clash-verge-rev (GPL-3.0) | 桌面配置管理、Merge/Script、可视化规则、TUN、WebDAV | 网页端定制订阅、重命名模板、分流规则模板、固定子集订阅 | 无安装包、跨平台浏览器直接使用；桌面 TUN/WebDAV 属于客户端能力，不适用 |
| 2dust/v2rayN (GPL-3.0) | 多协议订阅、分组、延迟排序、分享链接/QR | `v2ray.txt`（Base64）、`uri.txt`（明文）、`shadowrocket.txt`、订阅 QR 码、单节点分享链接/二维码、协议筛选与排序 | 网页直接浏览/体检/解锁/测速；不复制 GPL 代码 |
| tindy2013/subconverter (GPL-3.0) | 多目标格式、规则模板、按 UA 自动输出、过滤/重命名 | 复用 MIT submorph 0.1.2 输出 21 种固定订阅文件（含 `shadowrocket.txt`）、6 种分流规则模板、`/sub` Worker 按 UA 分发、定制过滤/重命名/排序与 12 种定制导出 | 不部署 subconverter 服务、无外部进程；静态站与 `/sub` 自动分发、浏览器本地生成 |
| lonelam/subconverter-rs (GPL-3.0) | Rust/WASM 订阅转换 | 采用同类 MIT 引擎 submorph 0.1.2（本地 WASM，前端按需加载） | 无 GPL 依赖；输出与 UI 一体化 |

> v0.23.0 计划收口：补齐 free-clash-nodes 暂缓的本机复测与源健康跨轮对比（`source_health` 快照字段 + 页脚/总览统计、新增失败/恢复/持续失败徽章）；移动端节点/对比/二维码弹窗改为底部面板；所有参考审计文档清除“初步/下一批”待办表述。测试 66 → 70（新增 `test_v023.py` 覆盖源健康计数、跨轮 diff 与首轮无旧快照场景）。详见 [AUDIT-v0.23.0.md](AUDIT-v0.23.0.md)。
>
> v0.19.0 审计修正：固定订阅的 7 个配置类格式（Surge / Surfboard / Quantumult X / Loon / Shadowrocket / Stash / Egern）改为从完整 Clash 配置（含 PROXY/AUTO/地区策略组与 CN 直连→PROXY 规则）转换，不再输出空策略组或 `FINAL,DIRECT`；Xray 输出带 `AUTO` 负载均衡与 `DOMAIN,cn→DIRECT` 路由；`uri.txt` 保持纯分享链接。审计细节见 [AUDIT-v0.19.0.md](AUDIT-v0.19.0.md)。
>
> v0.22.0 全量 Bug 审计：地区识别覆盖全部 CLDR 国家并消除子串误判，端口改为批量唯一分配，国内估算惩罚、历史回收池端点去重、严格 base64/字段校验等已修复；`urllib.request` 手写请求改为 `requests`，手写根域名判断改为 `tldextract`（内置 PSL 离线快照）；前端 8 模块统一快照兜底与交互/竞态修复，测试 49 → 66。详见 [AUDIT-v0.22.0.md](AUDIT-v0.22.0.md)。
>
> v0.21.1 回归修复：v0.21.0 拆分 `collector/sources.py` 时漏掉顶层 `SOURCES += load_web_sources()`，17 个手工/自动网页源未进入采集；已恢复合并并补回归测试（49 单测），源目录恢复 372 项（290 内置 + 65 自动 GitHub + 17 网页），并新增 `site/404.html` 让缺失路径返回真正的 404。线上刷新与最终数据见 [AUDIT-v0.21.1.md](AUDIT-v0.21.1.md)。
>
> v0.21.0 收口：页面脚本拆为 8 个按依赖顺序加载的 classic 模块并删除旧单文件，`index.html` 引用与页脚版本由注入阶段自动打 `?v=<快照版本>`；自检门禁新增本地资源版本查询串校验与缺失/过期失败用例；Cloudflare zone Cache Rule 纳入 `nodepulse.badhope.top/assets/*`，自定义域实测改为 60s+SWR（不再继承 4 小时静态资源 TTL）。`collector/collect.py` 二次模块化为 `regions / sources / normalize / probes / quality / history / snapshot` 七个职责模块并保留兼容门面；定制订阅新增 Base64 分享链接导出（共 12 格式）与仅流媒体/仅社交通信模板（共 6 模板），修复 URI/Base64 定制输出被注释头破坏的兼容性问题。详见 [AUDIT-v0.21.0.md](AUDIT-v0.21.0.md)。
>
> v0.20.0 收口：22 个固定产物（21 个固定订阅文件 + `proxies.json`）增加生成后自检门禁（策略组/规则/解析/真实数量/快照一致性），订阅页按快照中的真实 kept 数量展示；Worker `/sub` 补齐 `shadowrocket-txt` 直出 `shadowrocket.txt`，统一 21 种固定订阅文件口径；collector 拆分来源目录/转换客户端/产物写入/自检/版本模块，页面 CSS/JS 外置到 `site/assets/`，清理死代码与过期文案。详见 [AUDIT-v0.20.0.md](AUDIT-v0.20.0.md)。

## 明确不适用 / 不照搬

- Telegram Bot、Web 控制面板、用户账户与数据库（本站无账户、静态发布、零持久化访客数据；刷新摘要可选 Webhook 已作为轻量替代）；
- 安卓原生 VPN 服务、TUN、分应用代理、桌面托盘（NodePulse 定位是节点观测与订阅站，安卓壳只承载页面与下载）；
- GPL / AGPL 源码复制或整库搬迁；所有参考项目只做功能/接口层对照，NodePulse 仍为 MIT。

## 总计划与自主队列

剩余待办、版本队列、Definition of Done 与执行日志见 [PARITY-MASTER-PLAN.md](PARITY-MASTER-PLAN.md)。
