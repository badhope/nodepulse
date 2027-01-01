# NodePulse 开源对标总计划与自主执行队列

> 唯一真源：能力覆盖矩阵见 [REFERENCES-PARITY.md](REFERENCES-PARITY.md)，本文件记录已经交付的基线、未完成待办、版本队列与完成判定。每次推进先取本文件第一个未勾选的 P0/P1 项直接开工，完成后更新勾选、版本号、提交与线上验收，再继续下一项。

## 0. 结论

- 13 个参考项目已在功能/交互层面完成吸收，核心可落地能力覆盖矩阵见 [REFERENCES-PARITY.md](REFERENCES-PARITY.md)；**计划勾选不等于产品完全无缺口**，每批以线上产物审计为准（见 [AUDIT-v0.19.0.md](AUDIT-v0.19.0.md)、[AUDIT-v0.20.0.md](AUDIT-v0.20.0.md)、[AUDIT-v0.21.0.md](AUDIT-v0.21.0.md)）。
- 不照搬 GPL/AGPL 源码；Telegram Bot、Web 管理后台、原生 VPN/TUN、桌面客户端与数据库账户系统属于明确不采纳边界。
- 当前基线：**v0.23.0**（2026-12-31）；已完成 v0.13.0 至 v0.23.0 十二个批次；第 4 节 NP-13..NP-23 已全部勾选（v0.22.0 全量 Bug 审计、依赖替换与前端/采集稳健性加固；v0.23.0 计划收口：本机网络复测、源健康跨轮对比、移动端底部面板与参考文档清理）。

## 1. 已交付基线

- [x] v0.13.0：10 平台解锁、下载测速、19 种订阅/数据输出、解锁/速度筛选与 UI 升级
- [x] v0.14.0：上传测速、SSH 22、EDNS DNS 区域、丢包率、Asia/Fast 订阅、二维码、正则/重命名/排序定制、Android 壳 v0.14.0（分享+固定签名）
- [x] v0.15.0：Worker `/sub` 按 UA 自动分发、历史回收池（上一轮 80 候选复测）、上传/丢包/SSH/DNS 筛选、4 种分流规则模板、13 占位符重命名、单节点分享二维码、亮/暗主题
- [x] v0.16.0：节点并排对比（15 项指标，最多 2 个）、定制订阅 11 种导出格式（Clash/sing-box + 9 种 extra）、采集延迟上限筛选
- [x] v0.17.0：跨轮历史回收池（`revival-pool.json`，6 轮/240 候选，80 召回上限）、对比分享链接（`#nodes?cmp=...` + 复制链接）
- [x] v0.18.0：探测顺序可复现打乱 `--probe-seed`、定制订阅自定义 JS 过滤表达式、可选刷新 Webhook（通用 JSON/飞书/Discord）
- [x] v0.19.0：真实产物审计修复固定客户端格式策略组/规则（P0）、新增 `clash-asia-fast.yaml` 亚洲高速子集、参考文档纠偏与审计报告
- [x] v0.20.0：生成后自检门禁（22 个固定产物解析/策略组/规则/真实数量/快照一致性）、真实 kept 数量写入快照并驱动页面动态展示、collector 模块化拆分（sources_builtin / submorph_client / outputs / selfcheck / version）、页面 CSS/JS 外置到 `site/assets/`、Worker 补齐 `shadowrocket-txt` 并统一 21 种固定订阅文件口径、清理死代码与过期文案
- [x] v0.21.0：页面脚本拆成 8 个有序模块 + 自动资源版本查询串/页脚版本 + Cloudflare `/assets/*` 缓存治理；collector 二次拆分为 regions/sources/normalize/probes/quality/history/snapshot；定制订阅补 v2ray Base64 导出（12 格式）与 6 种分流模板；修复 URI/Base64 定制输出注释头污染
- [x] v0.21.1：修复拆分遗漏导致 17 个网页源未进入采集目录的回归（恢复 `SOURCES += load_web_sources()` + 回归测试），新增 `site/404.html` 让缺失路径返回 404，补线上刷新验收
- [x] v0.22.0：全量 bug 排查与修复（地区识别、端口分配、估算惩罚、回收池去重、严格校验、前端残缺快照与交互竞态）；`requests`/`tldextract` 替换手写实现；测试 49 → 66
- [x] v0.23.0：计划收口——本机网络复测、`source_health` 源健康跨轮对比、移动端底部面板、参考审计文档清理；测试 66 → 70

## 2. 自主推进规则

1. 每轮直接取「第 4 节队列」第一个未勾选条目开工，不再等用户回复“继续”。
2. 每个版本必须满足 Definition of Done（第 5 节）后才能勾选并写执行日志。
3. 只把能落到代码、测试与线上验收的条目放进队列；明确不做的写入第 6 节边界。
4. 只有缺少账号、凭据、权限等真实阻塞才请求用户介入。

## 3. 参考项目覆盖矩阵

见 [REFERENCES-PARITY.md](REFERENCES-PARITY.md)（13 个参考项目 × 核心能力 × NodePulse 对应 × 超出项）。

## 4. 待办队列（按优先级顺序）

| ID | 优先级 | 参考来源 | 能力 | 落点 | 验收标准 | 状态 |
| --- | --- | --- | --- | --- | --- | --- |
| NP-16-01 | P0 | 本轮增强 | 节点并排对比（15 项指标、最多 2 个、localStorage 保存、可清空） | `site/index.html` | 两张卡加入对比→自动弹窗；桌面/390px 截图正常；清空后无残留 | [x] v0.16.0 |
| NP-16-02 | P0 | subconverter / Sub-Store | 定制订阅导出 11 种客户端格式（Clash、sing-box、Surge、Surfboard、Quantumult X、Loon、Shadowrocket、Stash、Egern、Xray JSON、URI） | `site/index.html` | 11 种格式生成成功、文件名/扩展名/复制文案正确、Xray JSON 可解析、YAML 可解析 | [x] v0.16.0 |
| NP-16-03 | P0 | clash-speedtest `--max-latency` | 节点页与定制订阅新增采集延迟上限筛选 | `site/index.html` | 选择 100ms 时卡片全部 ≤100ms；写入 hash 并可恢复 | [x] v0.16.0 |
| NP-17-01 | P1 | subs-check `keep-days` | 多轮历史回收池 `site/revival-pool.json`：跨轮保留掉线候选最多 6 轮/240 个，每轮最多召回 80 个，按 missing_rounds/连存/纯净/速度优先，存活即回归，满 6 轮淘汰 | `collector/collect.py` + `refresh.yml` + 单测 | 单测覆盖落池/续命/淘汰/存活移除；线上 `revival-pool.json` 生成且 refresh <60 分钟 | [x] v0.17.0 |
| NP-17-02 | P1 | 站点增强 | 节点对比可分享链接 `#nodes?cmp=...` 与弹窗「复制对比链接」 | `site/index.html` | 打开分享链接自动恢复并弹出两节点对比；切换视图后选择保持；无效 cmp 优雅忽略 | [x] v0.17.0 |
| NP-17-03 | P2 | subs-check `shuffle-test-order` | 探测前按 seed 可复现打乱候选顺序（`shuffle_probe_order`，`--probe-seed` 默认按 CST 小时派生并输出日志），输出仍按严格延迟排序 | `collector/collect.py` | 单测固定 seed 可复现；线上数据不劣化 | [x] v0.18.0 |
| NP-17-04 | P2 | Sub-Store 脚本过滤 | 定制订阅可选 JS 过滤表达式（`n` 节点对象、返回真值保留、受限单表达式、浏览器本地执行） | `site/index.html` | 示例表达式生效、语法/运行错误提示清晰、默认不启用 | [x] v0.18.0 |
| NP-18-01 | P2 | subs-check 通知渠道 | 可选 refresh 摘要 Webhook（`REFRESH_WEBHOOK_URL`，支持通用 JSON/飞书/Discord，文档/FAQ，失败不阻断刷新） | `collector/notify_webhook.py` + `refresh.yml` | 单测覆盖未配置 noop/格式与 payload/失败忽略；本地 HTTP 实测收到摘要 | [x] v0.18.0 |
| NP-19-01 | P0 | 线上产物审计 | 固定订阅 7 个配置格式改用完整 Clash 配置（策略组 + CN 直连 → PROXY 规则）转换；Xray 带 AUTO 均衡与路由规则 | `collector/collect.py` | 重新生成的 stash/egern 有策略组与规则、surge/surfboard/loon/shadowrocket 为 `FINAL,PROXY`、qx 为 `final, PROXY_`、xray 有 balancer/规则；单测覆盖 9 目标 | [x] v0.19.0 |
| NP-19-02 | P2 | free-clash-nodes `asia-fast` | 新增 `clash-asia-fast.yaml`（亚洲节点且下载 ≥ 1.5 MB/s）接入 collector/workflow/headers/Worker/页面/README | `collector/collect.py`、`ops/cloudflare-scheduler/src/index.js`、`site/index.html`、`.github/workflows/refresh.yml` | 非空/空子集均生成合法 Clash；`?format=asia-fast` 可用；页面卡片计数与 QR；单测覆盖交集逻辑 | [x] v0.19.0 |
| NP-19-03 | P2 | 真实状态审计 | 新增 `docs/AUDIT-v0.19.0.md`，修正能力矩阵与参考文档过期表述 | `docs/` | 审计报告含真实缺陷、证据、修复验证、剩余边界与下一步 | [x] v0.19.0 |
| NP-20-01 | P2 | 生成后自检 | 新增生成后自检：校验固定订阅策略组/规则、节点/链接数量、JSON/YAML 可解析，并作为 refresh 门禁运行 | `collector/` + `refresh.yml` | 自检脚本单测通过；线上 refresh 日志出现自检结果；异常能让 job 失败 | [x] v0.20.0 |
| NP-20-02 | P2 | 展示一致性 | 各固定格式真实 kept 数量写入快照/产物并在订阅页动态展示，避免页面估算数量与实际跳过后的数量不一致 | `collector/outputs.py` + `site/index.html` + `site/assets/nodepulse.js` | 页面显示的 Surge/sing-box/Egern 等数量与实际文件节点数一致；桌面/390px 验收通过 | [x] v0.20.0 |
| NP-20-03 | P2 | 代码健康审计 | 全面检查现有代码：拆分巨型单文件，移除死代码/过期内容，统一版本单一真源；collector 拆出 `version.py` / `sources_builtin.json` / `submorph_client.py` / `outputs.py` / `selfcheck.py`，站点样式与脚本外置到 `site/assets/` | `collector/`、`site/assets/`、`site/index.html` | 单测/ruff/node --check 通过；`collect.py`、`site/index.html` 显著瘦身；页面本地和线上行为无回归 | [x] v0.20.0 |
| NP-20-04 | P2 | 固定订阅口径一致性 | Worker `/sub` 补齐 `shadowrocket-txt` → `shadowrocket.txt`（21 个固定订阅文件全覆盖），统一 README / 能力矩阵 / 参考文档 / Worker README 的 21 种口径 | `ops/cloudflare-scheduler/`、`README*.md`、`docs/` | Worker 单测覆盖 21 文件表/UA/别名/未知格式；三端与线上 `/sub/formats` 返回 21 项 | [x] v0.20.0 |
| NP-21-01 | P1 | 缓存治理 / 资源版本化 | 页面脚本拆成 8 个有序 classic 模块并删除旧 `nodepulse.js`；`inject_snapshot` 自动给 `index.html` 的 `assets/*` 引用打 `?v=<快照版本>` 并同步页脚版本；selfcheck 校验资源存在且版本查询串与快照一致；Cloudflare Cache Rule 纳入 `nodepulse.badhope.top/assets/*`，自定义域实测 60s+SWR | `site/assets/`、`site/index.html`、`collector/snapshot.py`、`collector/selfcheck.py`、Cloudflare zone cache rule | 8 模块 `node --check` 通过；自检缺失/无版本/错版本用例通过；线上自定义域 `/assets/*` 返回 `max-age=60`；桌面+390px Playwright 0 报错/0 溢出 | [x] v0.21.0 |
| NP-21-02 | P1 | 代码健康 / 模块化 | `collector/collect.py` 二次拆分为 `regions / sources / normalize / probes / quality / history / snapshot` 七个职责模块，`collect.py` 仅保留入口与兼容门面，原有 `C.*` 调用面（tests/discover*.py）保持兼容 | `collector/`、`collector/tests/` | 48 单测 + ruff 通过；`collect`/`discover`/`discover_web`/`selfcheck` CLI 启动正常；refresh 线上完整跑通 | [x] v0.21.0 |
| NP-21-03 | P1 | subconverter / Sub-Store | 定制订阅新增 v2ray Base64 分享链接导出（共 12 种客户端格式）；规则模板 4→6（新增仅流媒体、仅社交通信），拆分 AI/媒体/社交规则集；修复 URI/Base64 定制输出带注释头导致客户端解析失败的问题 | `site/index.html`、`site/assets/nodepulse-custom.js` | 12 格式全部生成成功；v2ray 预览解码 60 条链接且无注释头；URI 纯链接；6 模板规则断言通过 | [x] v0.21.0 |
| NP-21-04 | P2 | 文档 / 真实状态审计 | 六语言 README、能力矩阵、参考审计、CHANGELOG、AUDIT-v0.21.0 同步 12 格式/6 模板/模块化结构/缓存治理；线上刷新、站点自检、Worker 与 Playwright 验收、三端同步 | `README*.md`、`docs/`、GitHub/Gitee/GitCode | 文档无过期口径（历史审计除外）；线上快照 v0.21.0、CI 自检通过、三端 main 一致 | [x] v0.21.0 |
| NP-21-05 | P0 | v0.21.0 线上审计回归修复 | 恢复 `collector/sources.py` 顶层 `SOURCES += load_web_sources()`，让 17 个手工/自动网页源重新进入采集目录；新增 `test_web_sources_are_merged_into_sources_catalog` 回归测试；新增 `site/404.html` 让 Cloudflare Pages 对缺失路径返回 404 而非 `index.html` 200；版本 v0.21.1 | `collector/sources.py`、`collector/tests/test_modules.py`、`collector/version.py`、`site/404.html` | 49 单测 + ruff + 自检通过；刷新后线上源清单恢复 17 个网页源（无 `web/` 名称则失败）、全部 ok；`selfcheck OK 22/22`；缺失路径返回 404；线上 Playwright 桌面+390px 通过 | [x] v0.21.1 |
| NP-22-01 | P0 | 全量代码审计（用户指令） | 扫描 collector / 前端 / Worker / Android / workflows 全部代码，修复真实 bug，能用成熟库替代手写的直接替换；补回归测试与残缺快照 Playwright | `collector/`、`site/assets/`、`collector/tests/test_audit_v022.py`、`docs/AUDIT-v0.22.0.md` | 66 单测 + ruff + mypy + bandit 无 High + node check + Worker 5 测试 + selfcheck OK；本地 Playwright 正常/残缺快照 0 报错；刷新后线上 v0.22.0 与 selfcheck/Playwright 通过 | [x] v0.22.0 |
| NP-23-01 | P1 | free-clash-nodes「本机复测」暂缓项 | IP 自检新增浏览器端本机网络复测：直连 Cloudflare speed 公开端点，3 次小请求延迟/抖动 + 1.5MB 单连接下载 + 512KB 上传（与采集机同口径），自动换算相对本站节点均速倍数并给出高于/接近/低于结论，支持复制结果 | `site/index.html`、`site/assets/nodepulse-ip.js`、`site/assets/nodepulse-shell.js`、`site/assets/nodepulse.css` | 桌面/390px 真实在线点击复测成功并生成 4 张指标卡与对照结论；复制内容完整；失败场景有提示并可重试；0 console/page error、无横向溢出 | [x] v0.23.0 |
| NP-23-02 | P1 | free-clash-nodes `status.json` / 源健康 | 快照新增 `source_health`：正常/失败/网页源统计、与上一轮逐源对比新增失败/恢复/持续失败名单与失败错误摘要；页脚与总览展示，源标签按新增失败/持续失败/恢复标注，旧快照无字段时前端实时兜底 | `collector/snapshot.py`、`collector/collect.py`、`site/assets/nodepulse-status.js`、`site/assets/nodepulse-overview.js`、`site/assets/nodepulse.css`、`collector/tests/test_v023.py` | 单测覆盖计数、跨轮 diff、首轮无旧快照、旧调用兼容；自检 22/22；本地 Playwright 徽章/摘要/兜底通过；线上快照含 `source_health` 且展示正确 | [x] v0.23.0 |
| NP-23-03 | P2 | metacubexd / FlClash 移动端交互 | 移动端（≤620px）节点详情、节点对比、订阅二维码弹窗改为底部面板并适配安全区；同步清理参考审计文档的“初步/下一批”待办表述 | `site/assets/nodepulse.css`、`docs/references/` | 390×844 弹窗贴底、宽度 390、无横向溢出；桌面布局不回归；参考文档无未完成措辞 | [x] v0.23.0 |
| NP-23-04 | P2 | 文档与验收收口 | 版本升至 v0.23.0；六语言 README、能力矩阵、CHANGELOG、AUDIT-v0.23.0 与本计划同步；三端推送、refresh 自动生成线上快照并完成线上验收 | `collector/version.py`、`README*.md`、`docs/` | 70 单测 + ruff + mypy + node check + Worker 5 测试 + selfcheck OK；线上快照 v0.23.0、`source_health` 正确、本机复测/底部面板 Playwright 通过、三端 main 一致 | [x] v0.23.0 |
| NP-23-05 | P0 | 用户收尾指令 | 项目完结与品牌化交付：六语言 README 重写为重点版（动态演示 GIF、9 张线上实拍截图、快速入口）；Android 壳统一 v0.23.0 并重建 Release v0.23.0；删除全部旧 Release / tag；站点与文档清理旧版本文案；仓库 description / topics 更新 | `README*.md`、`docs/screenshots/`、`site/index.html`、`site/assets/nodepulse-core.js`、`android/app/build.gradle`、GitHub Release | 六语言 README 图片路径全部有效、GitHub 渲染动态图；Release v0.23.0 为 Latest（APK 18,200 B、versionCode 2300、固定签名 `bc68…30d1`、SHA-256 `10ab…75ab`），旧 Release/tag 清空，三端仅 v0.23.0；refresh run `53061354874` success，线上 v0.23.0 / 09:00 快照 373/373 源、alive 275；线上 HTML 0 处 v0.14.0 | [x] v0.23.0 |

## 5. Definition of Done

- 代码落到对应文件，错误场景有提示/降级；
- collector 单测、ruff、`node --check` 全过；前端改动有本地+线上 Playwright 桌面与 390px 截图检查，0 console 报错、0 横向溢出；
- 版本号语义化更新；CHANGELOG、README/翻译、能力矩阵同步；
- 独立 commit 推送 GitHub / Gitee / GitCode 三端；线上检查新版本与快照生效；
- 更新本文件勾选与执行日志。

## 6. 明确不采纳边界

- Telegram Bot / Web 管理后台 / 数据库账户系统（本站无账户、静态发布、不存访客数据）；
- 原生 VPN/TUN、分应用代理、桌面托盘、WebDAV 等客户端功能（NodePulse 只做节点观测、体检、订阅生成与轻量 Android WebView 壳）；
- 复制 GPL/AGPL 源码；整库搬迁参考项目。

## 7. 执行日志

| 日期 | 版本/提交 | 内容 | 验收 |
| --- | --- | --- | --- |
| 2026-12-30 | v0.13.0 `c734312` | 第一批对标：10 平台解锁、下载测速、19 输出、UI 升级 | refresh run `52584273761` success，线上 Playwright 通过 |
| 2026-12-30 | v0.14.0 `0fe84c7` | 上传/SSH22/DNS/丢包、新订阅、QR、正则/重命名/排序、Android v0.14.0 | run `52619791920` success，Android Release v0.14.0 校验通过 |
| 2026-12-30 | v0.15.0 `5f33513` | `/sub` UA 分发、历史回收池、筛选/规则模板/主题/单节点 QR | run `52648584726` success，alive 268、历史召回 79，线上验收通过 |
| 2026-12-30 | v0.16.0 `400bab7` | 节点对比、11 种定制导出、采集延迟上限、总计划 | run `52660957325` success，快照 v0.16.0（alive 268 / stable 181 / collected 197,906），手动部署 `52660973631` + 自动部署成功，线上 Playwright 验收通过 |
| 2026-12-30 | v0.17.0 `19ded65` | 跨轮历史回收池、对比分享链接 | 手动 CF 部署成功、线上对比分享链接验收通过；refresh `52666853446` 因 ip-api 超时后 ipwho.is 回退卡死，90 分钟被取消，转 v0.17.1 修复重跑 |
| 2026-12-30 | v0.17.1 `f5daa8a` | ipwho.is 回退直连+24并发+90s deadline 修复 | run `52679210296` success（约 50min，含 CF deploy），快照 v0.17.1（alive 255 / stable 149 / collected 201,255），`site/revival-pool.json` 119 候选落盘，线上 Playwright 验收通过 |
| 2026-12-30 | v0.18.0 `e47fdde` | 探测顺序可复现打乱、定制 JS 过滤表达式、可选刷新 Webhook | run `52698117691` success（约 45min，含 CF deploy），快照 v0.18.0（alive 257 / stable 166 / collected 201,629）；日志确认 shuffle seed=2026123014、revival pool 240、webhook 未配置跳过；线上 Playwright 验收通过 |
| 2026-12-31 | v0.19.0 `cfe71d5`（bot `71c39b4`） | 线上产物审计：修复固定 7 个配置格式空策略组/`FINAL,DIRECT`（P0）；新增 `clash-asia-fast.yaml`；参考文档纠偏与审计报告 | 本地 35 单测/ruff/node check 通过；refresh run `52797256069` success（约 47.5min，含 CF deploy），快照 v0.19.0 / `2026-12-31T01:45:28+08:00`（alive 272 / stable 167 / collected 196,429）；线上 20 格式校验、`/sub?format=asia-fast`、Playwright 桌面+390px 通过 |
| 2026-12-31 | v0.20.0 `c99dbff`（bot `51fac37`） | 生成后自检门禁（`selfcheck.py`，22 产物/计数/页面快照/资源）；真实 kept 数量写入 `data.json["outputs"]` 并驱动页面 12 计数槽；collector/site 模块化拆分（`version.py`/`sources_builtin.json`/`submorph_client.py`/`outputs.py`/`selfcheck.py`，CSS/JS 外置 `site/assets/`）；Worker `/sub` 补 `shadowrocket-txt` 并统一 21 个固定订阅文件口径；审计报告 `docs/AUDIT-v0.20.0.md` | 本地 44 单测 + ruff + Worker 5 测试全过；refresh run `52876955585` success（约 39.6min，含 CF deploy），快照 v0.20.0 / `2026-12-31T09:53:57+08:00`（370 源 / collected 198,019 / alive 274 / stable 179），CI 自检 `OK 22/22 outputs validated`，线上下载站点复跑自检 `OK 22/22`，`/sub/formats` 21 项、`shadowrocket-txt` 200，线上 Playwright 桌面+390px 0 报错/0 溢出/计数一致 |
| 2026-12-31 | v0.21.0 `bdde460`（bot `816b6e2`） | 页面脚本拆 8 模块 + 资源版本化/页脚版本 + Cloudflare `/assets/*` 缓存规则；collector 二次拆 7 模块；定制订阅 12 格式 / 6 规则模板并修复 URI/Base64 注释头污染；文档统一 v0.21 口径 | 本地 48 单测 + ruff + Worker 5 测试通过；refresh run `52885188787` success（45m43s，含 CF deploy `9cff88e1`），快照 v0.21.0 / `2026-12-31T11:03:45+08:00`，CI + 线上下载复跑 `OK 22/22`；线上 8 脚本 `?v=v0.21.0`、`/assets/*` 60s+SWR、`/sub/formats` 21 项、Playwright 桌面+390px 0 报错/0 溢出/12 格式/6 模板/v2ray 定制通过；**验收发现 17 个网页源因拆分漏合并未采集，转 v0.21.1 修复** |
| 2026-12-31 | v0.21.1 `a46ef7d`（bot `59e1c67`） | **线上审计回归修复**：恢复 `collector/sources.py` 顶层 `SOURCES += load_web_sources()`（v0.21.0 漏合并导致 17 个网页源未采集），新增 `test_web_sources_are_merged_into_sources_catalog`（49 单测）；新增 `site/404.html` 让 Pages 对缺失路径返回真 404；版本 v0.21.1 | 本地 49 单测 + ruff + `selfcheck OK 22/22` + 网页源 smoke（web/v2rayfree.cc 60 行）；refresh run `52892509500` success（43m15s + CF deploy `461e6290`），快照 v0.21.1 / `2026-12-31T11:59:49+08:00`：**372/372 源 ok，17/17 网页源恢复**，collected 200,986 / alive 263 / stable 174；CI + 线上下载复跑 `OK 22/22`；`/definitely-missing-np211` 与旧 `/assets/nodepulse.js?cb=np211` 均 404；`/sub/formats` 21 项 + 3 个 `/sub?format=` 200；线上 Playwright 1440/390 0 报错/0 溢出/12 格式/6 模板/v2ray 18.5 KB 无注释头；文档 `AUDIT-v0.21.1.md` |
| 2026-12-31 | v0.22.0 `51837eb`（bot `00b2312`） | 全量 bug 审计与依赖替换：regions 全 CLDR/防误判、free_ports 批量唯一、估算 0/3 惩罚、回收池端点去重、normalize 严格校验、requests/tldextract 替代手写、前端 8 模块残缺快照兜底与交互/竞态修复、测试 49→66 | 本地 66 单测 + ruff + mypy + node check + Worker 5 测试 + selfcheck OK 22/22；本地 Playwright 正常+`{}`/缺字段快照全 8 视图 0 报错；refresh run `52918949903` success（39m40s），快照 v0.22.0 / `2026-12-31T15:31:15+08:00`：372/372 源、alive 268、stable 159；CI+线上下载复跑 `OK 22/22`；线上 Playwright 桌面+390px 0 报错/0 溢出、交互回归通过；文档 `AUDIT-v0.22.0.md` |
| 2026-12-31 | v0.23.0 `a1de18c`（bot `dfa2938`） | 计划收口：IP 自检本机网络复测（Cloudflare 公开端点 3 次延迟/抖动 + 1.5MB 下载 + 512KB 上传并对照采集机均值/复制结果）；`source_health` 源健康跨轮对比与失败/恢复/持续失败徽章；≤620px 节点/对比/二维码弹窗底部面板；参考审计文档清理；测试 66→70 | 本地 70 单测 + ruff + node check + Worker 5 测试 + selfcheck OK 22/22；refresh run `52973342727` success（40m14s，CF Pages 部署完成），快照 v0.23.0 / `2026-12-31T22:09:16+08:00`：372/372 源（17/17 网页源）、alive 274、stable 183、`source_health` 对比字段正常；CI+线上下载复跑 `OK 22/22`；线上 Playwright 1440+390 全 8 视图 0 报错/0 ≥400/0 溢出、本机复测真实完成/复制成功、源健康 `372/372`、390 弹窗贴底；文档 `AUDIT-v0.23.0.md` |
| 2027-01-01 | v0.23.0 收尾（docs `d62f54d`，bot `471aa29`） | 六语言 README 品牌化 + `docs/screenshots/demo.gif` + 9 张新截图；Android 壳升 v0.23.0 重建 Release v0.23.0；删除 v0.4.0–v0.14.0 旧 Release/tag；站点安卓文案同步 v0.23.0；GitHub description/topics 更新 | refresh run `53061354874` success（40m34s，CF deploy 成功），快照 `2027-01-01T09:00:11+08:00`：373/373 源（17/17 网页源）、alive 275、stable 161；APK v0.23.0 versionCode 2300、固定签名 `bc68…30d1`、SHA-256 `10ab…75ab`、latest URL 302 正常；三端仅保留 v0.23.0 tag；线上 HTML 0 处 v0.14.0；`selfcheck` 22/22 通过 |
