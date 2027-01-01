# 更新记录

### v0.23.0 · 2026-12-31

- **NP-23-01 本机网络复测（补齐 free-clash-nodes 暂缓项）**：IP 自检新增浏览器端测速面板，直连 Cloudflare speed 公开端点，3 次小请求延迟/抖动 + 1.5MB 单连接下载 + 512KB 上传（与采集机同口径）；自动与 `quality.avg_speed_kbps` / `avg_upload_kbps` 对照并给出高于/接近/低于结论；支持复制完整结果、失败提示与重试、请求序号防竞态；开启代理/不同测速点影响已在页面明确提示。
- **NP-23-02 源健康跨轮对比**：`snapshot.build_source_health()` 生成 `source_health`（schema 1：总数/正常/失败、网页源、compared、new_failed/recovered/persistent_failed、失败源错误摘要），`collect.py` 传入上一轮快照；页脚源健康摘要条 + 源标签新增失败（加粗）/持续失败（虚线）/恢复（绿色）标注，总览事实行同步对比数字；旧快照无字段时前端实时兜底。
- **NP-23-03 移动端底部面板与文档收口**：≤620px 下节点详情/节点对比/订阅二维码弹窗统一贴底全宽、顶部圆角 20px、最大高度 88vh、正文适配安全区；清理 `docs/references/` 的“初步/下一批/暂缓待办”措辞并补齐当前状态。
- **NP-23-04 测试与验收**：新增 `collector/tests/test_v023.py`（4 测试），collector 单测 66 → 70；ruff/node check/Worker 5 测试/selfcheck OK 22/22 通过；refresh run `52973342727` success（40m14s，Cloudflare Pages 部署完成，bot `dfa2938`），快照 v0.23.0 / `2026-12-31T22:09:16+08:00`（372/372 源、17/17 网页源、alive 274、stable 183）；CI + 线上下载复跑 `selfcheck OK 22/22`；线上 Playwright 桌面+390px 全 8 视图 0 报错/0 ≥400/0 溢出，本机复测真实完成并可复制，源健康显示 `372/372 正常 · 网页源 17/17 · 与上一轮一致`，390px 弹窗贴底；六语言 README/能力矩阵/总计划/审计报告同步；三端 main 同步。

- **收尾交付（2027-01-01）**：六语言 README 重写为品牌化重点版（线上实拍动态 GIF、9 张 v0.23.0 新截图、快速入口与核心能力）；Android 壳版本统一为 v0.23.0（versionCode 2300）并重建 Release v0.23.0（APK 18,200 B，固定签名不变，SHA-256 `10ab0701e7c6d0e5a36d9bc1cacb9daacde7f0cca610fdcf0f0d7861716a75ab`）；删除 v0.4.0 / v0.5.0 / v0.8.0 / v0.11.0 / v0.14.0 旧 Release 与 tag，三端仅保留 v0.23.0；站点安卓端 / FAQ 版本文案同步 v0.23.0；GitHub description 与 topics 更新；最终 refresh run `53061354874` success（40m34s，含 CF Pages 部署，bot `471aa29`），线上快照 v0.23.0 / `2027-01-01T09:00:11+08:00`：373/373 源（17/17 网页源）、alive 275、stable 161、`source_health` 全部正常。

### v0.22.0 · 2026-12-31

- **全量 Bug 审计与修复（P0/P1）**：修复 `regions.detect_region` 只识别 33 个常用地区导致的漏判/子串误判（新增全部 CLDR 国家、长词优先、整词边界、两字母码与歧义 ISO3 处理，`Nigeria/Niger/Indonesia/Dominican Republic/Papua New Guinea` 等均正确）；修复 `probes.free_port` 连续调用可能重复导致 Mihomo 端口冲突（新增 `free_ports(count)` 一次 bind 全部分配）；修复 `quality.estimate_cn_latency` 在 `delay_ok=0` 时漏掉 3 次复测全失败的 +35ms 惩罚；修复 `history.load_revival_pool` 同 `server:port` 不同协议的历史节点重复召回；修复 `normalize.py` 的严格 base64、`server` 控制字符/空白拒绝与 `alterId` 负数 clamp。
- **依赖替换（不手写轮子）**：`regions.ip_api_batch`、`notify_webhook.post_webhook` 从手写 `urllib.request` 改用已有依赖 `requests`（Webhook 正确把 HTTP >= 400 判为失败）；`discover_web.root_domain` 改用手写后缀判断为 `tldextract>=5.1,<6`（内置 PSL 快照，离线运行，正确识别 `co.uk`/`com.cn`/`com.au` 并兼容端口/用户信息）。
- **前端全模块加固**：`nodepulse-core.js` 新增 `normalizeSnapshot()` 统一补齐残缺快照（缺 `history/quality/...` 不再崩）；修复场景切换漏清 `minEst/minSpeed/activeUnlock/favOnly`、复制节点名未走 Android 兼容 `copyText()`、对比弹窗在普通筛选 hash 下反复自动弹出、非法时间 `NaN`、IP 自检 WebRTC 异步竞态、QR 加载重试、`cf-limit` 越界、详情/卡片字段空值崩溃、纯度条宽度越界等；`status.js` 补齐 `clash-ai.yaml` / `clash-media.yaml` fallback 计数与页脚版本兜底。
- **其他修复**：`sources.resolve_web_source` 返回类型注解修正、Retry 补 429；`discover_web` 用 `hostname` 替代 `netloc`、候选 seen 顺序修正；`discover.py` 去全局；`selfcheck` 资源正则支持单引号；`outputs` v2ray 计数元数据缺失时解码兜底；`submorph_client` 管道空值保护；`.gitignore` 补齐 Python 工具缓存目录。
- **测试与静态检查**：新增 `collector/tests/test_audit_v022.py`（17 测试 / 32 subtests），collector 测试 49 → **66**；`ruff check`、`mypy`（16 文件 0 error）、`compileall`、8 个前端 `node --check`、Worker 5 测试、`selfcheck OK 22/22` 全通过；本地 Playwright 正常快照与 `{}`/缺字段快照全 8 视图 0 报错，交互回归通过。
- **线上验收**：refresh run `52918949903` success（2026-12-31 14:51→15:32 CST，refresh 39m40s + CF deploy 20s），bot `00b2312`；快照 v0.22.0 / `2026-12-31T15:31:15+08:00`：372/372 源 ok（17 网页源）、collected 202,650、alive 268、stable 159；CI 与线上下载复跑 `selfcheck OK 22/22`；线上 Playwright 桌面+390px 全 8 视图 0 报错/0 溢出，场景清筛选、对比弹窗关闭不复开、详情离开自动关闭、12 格式/6 模板校验通过；三端 main 同步。
- **文档**：新增 `docs/AUDIT-v0.22.0.md`，同步 `docs/PARITY-MASTER-PLAN.md`、`docs/REFERENCES-PARITY.md`。

### v0.21.1 · 2026-12-31

- **修复网页源漏采回归（P0，v0.21.0 线上审计发现）**：v0.21.0 拆分 `collector/sources.py` 时漏掉顶层 `SOURCES += load_web_sources()`，导致 `sources_web.json`（8 个手工源）与 `sources_web_auto.json`（9 个自动源）共 17 个网页源未进入采集目录（v0.21.0 线上快照 353 源 = 370 − 17）。已在 `load_web_sources()` 定义后恢复合并，恢复后本地 `SOURCES` 372 项（290 内置 + 65 自动 GitHub + 17 网页，URL 全部唯一），`discover_web.py` 的 `_web` 已知站点去重依据同步恢复；新增回归测试 `test_web_sources_are_merged_into_sources_catalog`（collector 单测 48 → 49）。
- **新增独立 404 页面**：`site/404.html`（无外部资源、移动端自适应、返回首页入口）；Cloudflare Pages 对不存在路径返回真正的 404 页面，不再回退 `index.html` 200，也不再对已删除旧脚本路径返回 HTML/历史 JS。
- **版本与文档**：`collector/version.py` → `v0.21.1`；新增 `docs/AUDIT-v0.21.1.md`；`docs/PARITY-MASTER-PLAN.md` 新增并勾选 NP-21-05、执行日志补记；`docs/REFERENCES-PARITY.md` 与 v0.21.0 审计文档同步补记该回归及修复；v0.21.0 的 8 模块页面、资源版本化、`/assets/*` 缓存规则、12 定制格式/6 规则模板全部沿用。
- **本地验收**：49 个 collector 单测全部通过；`ruff check collector/` 通过；仓库快照 `selfcheck OK 22/22`；真实抓取 `web/v2rayfree.cc` 返回 60 行（ok=true，yaml）。
- **线上验收**：refresh run `52892509500` success（2026-12-31 11:15→12:00 CST，refresh 43m15s + cloudflare 21s），bot `59e1c67`，Cloudflare Pages 部署 `461e6290`；快照 v0.21.1 / `2026-12-31T11:59:49+08:00`：**372/372 源全部 ok（17/17 网页源恢复）**、collected 200,986、alive 263、stable 174、history 48（new 89 / dropped 100）；quality checked 262、avg_purity 67（A125/B23/C43/D71）、mismatch 83、avg_est_cn_ms 232；speed 255（avg 2630 / max 11114 KB/s）、upload 244（avg 926 / max 7836 KB/s）、ssh22 64/262、dns 255（mismatch 73）、avg_loss 1%、revived 78；解锁 ChatGPT 251（full 244）、Claude 247、Gemini 221、YouTube 179、Netflix 246、Disney+ 231、Spotify 148、TikTok 61、Wikipedia 15、Bilibili 6。CI 日志 `singbox.json (262 nodes / 55 regions / skipped 1)`、`selfcheck: OK 22/22 outputs | ...` 与独立门禁 `selfcheck: OK 22/22 outputs validated`；线上下载全站复跑自检仍 `OK 22/22`；`/sub/formats` 21 项、`shadowrocket-txt` / `asia-fast` / `singbox` 端点 200；`/definitely-missing-np211` 返回 404 独立页面、旧 `/assets/nodepulse.js?cb=np211` 返回 404；线上 Playwright 1440×1000 与 390×844 全 8 视图 0 报错/0 >=400 请求/0 横向溢出，页脚与快照 v0.21.1，12 计数一致，12 格式/6 模板，默认 Clash 60 节点/8 地区/23.6 KB，v2ray + media-only 60 节点/8 地区/18.5 KB（18,901 字符）无注释头。三端 main 同步。

### v0.21.0 · 2026-12-31

- **页面脚本模块化 + 资源版本化（NP-21-01）**：`site/assets/nodepulse.js`（2528 行）按职责拆为 8 个按顺序加载的 classic 模块：`nodepulse-core.js` / `overview` / `nodes` / `node` / `ip` / `status` / `custom` / `shell`，旧单文件删除；`collector/snapshot.py` 新增 `stamp_asset_versions()`，`inject_snapshot()` 每次自动把页面 `assets/*` 引用重写为 `?v=<快照版本>` 并同步页脚 `#footer-version`；`selfcheck.py` 校验每个本地资源存在且版本查询串与 `data.json` 一致（新增无版本/错版本失败用例）。
- **Cloudflare 缓存治理（NP-21-01）**：zone `badhope.top` Cache Rule 仅枚举 25 个固定路径，漏掉 `/assets/*`，自定义域脚本/样式此前继承 4 小时浏览器 TTL；规则表达式追加 `starts_with(http.request.uri.path, "/assets/")`，保留 `respect_origin` + `edge_ttl=60 override_origin`，自定义域 `/assets/*` 实测改为 `public, max-age=60, stale-while-revalidate=300` 且二次请求 HIT。
- **collector 二次模块化（NP-21-02）**：`collector/collect.py` 2263 → 377 行（入口 + 兼容门面 `C.*`），拆出 `regions.py`（地区命名/定位/出口国家）、`sources.py`（源目录/抓取/网页文章源/分享链接解析）、`normalize.py`（清洗去重）、`probes.py`（Mihomo 探测/延迟）、`quality.py`（纯净度/解锁/测速/SSH/DNS 体检）、`history.py`（地区配额/回收池/48 轮历史）、`snapshot.py`（快照构建与注入）；新增 `collector/tests/test_modules.py` 验证门面与模块身份。
- **定制订阅增强与修复（NP-21-03）**：`#cf-format` 新增 `v2ray / Shadowrocket 分享链接 (.txt Base64)`，定制格式 11→12 种；分流规则拆为 `AI_RULES` / `MEDIA_RULES` / `SOCIAL_RULES` 并扩为 6 种模板（`china` / `ai-media` / `ai-only` / `media-only` / `social-only` / `global`）；修复 `buildCustomExtra()` 给 URI 与 Base64 输出错误前置 `# NodePulse` 注释头的真实缺陷（新增 `raw: true`，保持纯链接/纯 Base64）。
- **文档统一（NP-21-04）**：六语言 README、`docs/REFERENCES-PARITY.md`、`docs/references/{Sub-Store,clash-verge-rev,free-clash-nodes,subconverter}.md` 更新为 12 格式/6 模板/8 脚本模块/7 collector 模块/资源版本化；新增 `docs/AUDIT-v0.21.0.md`。
- **本地验收**：collector 48 个单测、`ruff check`、8 个 JS `node --check`、Worker 5 个路由测试、refresh workflow YAML 解析、CLI `--help` 全部通过；离线验收站点 `selfcheck: OK 22/22 outputs validated`；本地 Playwright 1440×900 与 390×844 全 8 视图 0 console 报错/0 个 >=400 请求/0 横向溢出，12 种定制格式逐一生成成功，v2ray 预览 Base64 解码 60 条链接且无注释头，6 种规则模板断言通过。
- **线上验收**：refresh run `52885188787` success（2026-12-31 10:18→11:05 CST，refresh 45m43s + cloudflare 17s），bot `816b6e2`，Cloudflare Pages 部署 `9cff88e1`；快照 v0.21.0 / `2026-12-31T11:03:45+08:00`（353 GitHub 源，collected 197,813，alive 274，stable 180）；CI 与线上拉站复跑自检均 `OK 22/22`，线上 `/sub/formats` 21 项、3 个 `/sub?format=` 端点 200；线上 Playwright 桌面+390px 0 报错/0 溢出、12 计数一致、12 格式/6 模板、v2ray+media-only 生成 60 节点 18.3 KB 无注释头。
- **验收后审计发现（转 v0.21.1 修复）**：对比 v0.20 与 v0.21 源清单发现 17 个网页源未进入本版采集（353 = 370 − 17），根因是拆分 `sources.py` 时漏掉顶层 `SOURCES += load_web_sources()`；v0.21.0 快照数据保留为历史记录，网页源恢复与 404 页面在 v0.21.1 交付。

### v0.20.0 · 2026-12-31

- **生成后自检门禁（NP-20-01）**：新增 `collector/selfcheck.py`，校验 22 个固定产物（21 个固定订阅文件 + `proxies.json`）的 JSON/YAML 可解析、策略组/规则完整（Clash/Stash/Egern 策略组与 MATCH、Surge/Surfboard/Loon/Shadowrocket `FINAL,PROXY*`、Quantumult X `static=...AUTO` 与 `final, PROXY_*`、Xray AUTO 路由、sing-box selector/urltest/路由、分享链接 Base64 解码）、实际节点/链接数量与 `data.json["outputs"]` 一致、`proxies.json` 与节点集合/版本/时间一致、页面内嵌快照与 `data.json` 一致、页面引用本地资源存在；`collect.py` 生成后自动执行并失败返回非零，refresh workflow 新增独立「Validate generated subscriptions」门禁。新增 `collector/tests/test_selfcheck.py` 9 个契约与故障注入测试。
- **真实 kept 数量写入快照并驱动页面（NP-20-02）**：`outputs.write_all_outputs()` 生成 `data.json["outputs"]`（schema 1），按固定顺序记录 22 个产物的真实 `count`/`skipped`/`total` 及地区数；订阅页 12 个计数槽与额外格式行改为读取该元数据（不再用 `SINGBOX_TYPES` 估算），额外格式显示“当前 N 个节点（M 个不兼容节点已跳过）”；旧快照缺元数据时保留估算兜底。v0.19.0 01:45 快照上 sing-box 页面估算 272 → 真实 269（跳过 3），与文件实际节点数一致。
- **代码健康与模块化（NP-20-03）**：`collector/collect.py` 3097 → 2257 行，拆出 `version.py`（版本单一真源）、`sources_builtin.json`（290 个内置 GitHub 源）、`submorph_client.py`（常驻 Node/WASM 客户端）、`outputs.py`（共享策略组/规则构建、全部固定产物写入与计数元数据）、`selfcheck.py`；`site/index.html` 4116 → 1024 行，CSS/JS 外置到 `site/assets/nodepulse.css` 与 `site/assets/nodepulse.js`，`_headers` 增加 `/assets/*` 短缓存；删除未使用的 `discover_web.page_title`，修复外置时的重复变量名，保留 `collector.collect` 旧导入兼容导出。
- **固定订阅口径统一（NP-20-04）**：Worker `/sub` 新增 `shadowrocket-txt` → `shadowrocket.txt`（21 个固定订阅文件全覆盖），`/sub/formats` 返回 21 项；新增 `ops/cloudflare-scheduler/src/index.test.mjs` 5 个 Node 路由测试并接入 refresh workflow；统一 README 六语言、`docs/REFERENCES-PARITY.md`、`docs/references/subconverter.md`、Worker README 的 21 种固定订阅文件口径，修正旧文档 19/20 种残留。
- **总计划与审计**：`docs/PARITY-MASTER-PLAN.md` 勾选 NP-20-01/02/03/04，第 4 节队列全部完成；新增 `docs/AUDIT-v0.20.0.md` 记录检查结果、真实缺陷、修复与本地验证。
- **本地验收**：collector 44 个单测全部通过（含 9 个自检/故障注入）、ruff 通过、`node --check` 与 Worker 测试 5/5 通过、refresh workflow YAML 解析通过；用 v0.19.0 线上 01:45 快照离线重生成 `/tmp/np20-site`，`selfcheck.py` 输出 `OK 22/22 outputs validated`；本地 Playwright 1440px/390px 全 8 视图 0 console 报错、12 个计数槽与输出元数据一致、额外格式 Surge 显示 270（跳过 2）、定制 Clash 生成 60 节点成功、页脚 v0.20.0、无横向溢出。**线上验收**：refresh run `52876955585` success（2026-12-31 09:15→09:54 CST，refresh + cloudflare 两个 job 均 success），bot 提交 `51fac37`；快照 v0.20.0 / `2026-12-31T09:53:57+08:00`，370/370 源、collected 198,019、alive 274、stable 179；quality 274、avg_purity 63、mismatch 81；speed 270（avg 2179 KB/s）、upload 256、ssh22 60、dns 263（mismatch 58）、avg_loss 1%、revived 80；解锁 ChatGPT 263、Claude 263、Gemini 240、YouTube 177、Netflix 261、Disney+ 252、Spotify 155、TikTok 65、Wikipedia 6、Bilibili 6。日志确认 `selfcheck: OK 22/22 outputs | ...` 与独立门禁步骤 `selfcheck: OK 22/22 outputs validated`。Worker `nodepulse-scheduler` 已重新部署为版本 `c3d4b47f-593f-4cb4-b247-46b2b944a2d5`，线上 `/sub/formats` 返回 21 项、`?format=shadowrocket-txt` 200（`X-NodePulse-File: shadowrocket.txt`）、`?format=asia-fast`/`singbox` 200。把线上 `data.json`/`index.html`/`assets` 与 22 个产物下载到本地后 `selfcheck.py` 仍为 `OK 22/22 outputs validated`；线上 Playwright 1440px/390px 全 8 视图 0 console/page error、12 个计数槽与线上 `outputs.formats` 一致（Clash 274、AI 229、流媒体 33、v2ray/Shadowrocket 252、stable 179、pure 139、lite 30、asia 16、fast 124、asia-fast 7、sing-box 273；Surge 274 跳过 0）、定制 Clash 60 节点/22.1 KB、页脚 v0.20.0、无横向溢出。三端 main 同步代码 `c99dbff`、bot `51fac37` 与本轮文档提交。

### v0.19.0 · 2026-12-31

- **修复固定订阅 7 个配置格式不可用（P0，线上产物审计发现）**：此前 `collector/collect.py` 的 `write_submorph_subscription` 只把 `{"proxies": [...]}` 传给 submorph，导致 `stash.yaml` / `egern.yaml` 的 `proxy-groups` / `policy_groups` 与 `rules` 为空，`surge.conf` / `surfboard.conf` / `loon.conf` / `shadowrocket.conf` 的 `[Proxy Group]` 为空且规则变成 `FINAL,DIRECT`，`quantumultx.conf` 的 `[policy]` 为空且 `final, direct`；导入后不会走代理。改为复用 `_clash_config(..., include_geoip=False)` 构造完整配置（`PROXY` 手动、`AUTO` 测速、各地区 url-test 分组、`DOMAIN-SUFFIX,cn,DIRECT` → `MATCH,PROXY`）再转换；`xray.json` 同步获得 `AUTO` 负载均衡与路由规则，`uri.txt` 保持纯链接。新增单测 `test_submorph_extra_formats_include_groups_and_rules` 覆盖全部 9 个目标。
- **新增亚洲高速联合订阅（对标 free-clash-nodes `asia-fast`）**：`clash-asia-fast.yaml` = 亚洲节点（HK/TW/JP/KR/SG/MO）且下载测速 ≥ 1.5 MB/s；接入 collector、refresh workflow 摘要/FILES/失败重放、`site/_headers` 缓存规则、Cloudflare Worker `/sub?format=asia-fast`（别名 `asiafast`）、订阅页下载卡片/动态计数/复制/二维码/FAQ、README 六语言；新增单测 `test_asia_fast_subset_is_intersection`。固定订阅格式增至 20 种。
- **真实状态审计与文档纠偏**：新增 `docs/AUDIT-v0.19.0.md`，记录线上产物审计证据、修复验证、剩余边界与 P2 后续；`docs/PARITY-MASTER-PLAN.md` 增加 NP-19-01/02/03 与 NP-20-01/02（生成后自检、固定格式 kept 数量展示一致性）；修正 `docs/REFERENCES-PARITY.md` 与 6 篇参考审计文档中的过期/矛盾表述（通知渠道、上传测速、SSH22、规则模板等）。
- **本地验收**：35 个 collector 单测、ruff、`node --check`、workflow YAML 解析通过；用线上 00:50 快照本地重新生成全部固定订阅并逐项校验（stash 268 节点/59 组/2 规则、egern 266/59/2、surge 356 行 `FINAL,PROXY`、surfboard 352 行、quantumultx 343 行 `final, PROXY_`、loon/shadowrocket 策略组非空、xray 262 outbounds/2 规则/44 balancers、singbox 324 outbounds final PROXY、asia-fast 2 节点/3 组/3 规则）。
- **线上验收**：push 触发 refresh run `52797256069` success（2026-12-31 00:58→01:46 CST，约 47.5 分钟；refresh 与 cloudflare deploy 两个 job 均 success，自动部署成功），bot 提交 `71c39b4`；手动 Cloudflare Pages 部署 run `52797299738` success（20s）；Worker `nodepulse-scheduler` 已重新部署并新增 `asia-fast`/`asiafast` 路由，Cloudflare Cache Rule 已加入 `/clash-asia-fast.yaml` 并清理站点 URL 缓存。快照 v0.19.0 / `2026-12-31T01:45:28+08:00`：370/370 源成功、collected 196,429、alive 272、stable 167；quality 272、avg_purity 58、mismatch 79；download 266、upload 182、ssh22 50/272、dns 263（mismatch 46）、avg_loss 1%、revived 78；解锁 ChatGPT 266、Claude 263、Gemini 227、YouTube 161、Netflix 262、Disney+ 244、Spotify 144、TikTok 62、Wikipedia 11、Bilibili 9。日志确认 `clash-asia-fast.yaml (2)`、`extra formats: surge=270 surfboard=266 qx=265 loon=272 shadowrocket=271 stash=272 egern=267 xray=265 uri=272`、`singbox.json (269 nodes / 57 regions / skipped 3)`、`refresh webhook not configured; skip`。线上逐项校验：20 个固定订阅格式均 200；stash 272 节点/61 组/2 规则、egern 267/61/2、surge/surfboard/loon/shadowrocket 策略组非空且 `FINAL,PROXY`、quantumultx `static=PROXY_…` 且 `final, PROXY_`、xray 266 outbounds/2 规则/42 balancers、singbox final PROXY；`/sub?format=asia-fast` 与 `asiafast` 返回 `X-NodePulse-File: clash-asia-fast.yaml`；线上 Playwright 桌面+390px 确认 footer 与内嵌快照均 v0.19.0、亚洲高速计数 2、定制订阅生成成功、0 console 报错、无横向溢出。

### v0.18.0 · 2026-12-30

- **体检顺序可复现打乱（对标 subs-check `shuffle-test-order`）**：`collector/collect.py` 新增 `shuffle_probe_order(proxies, seed)`，探测前按 seed 打乱候选顺序（避免同源相邻节点互相影响）；新增 `--probe-seed`（默认 `0` 表示使用当前 CST 小时 `YYYYMMDDHH` 派生，日志输出实际 seed 方便复现）；最终快照/订阅仍按严格延迟重新排序，输出语义不变。新增单测 `test_shuffle_probe_order_reproducible`（同 seed 同序、异 seed 不同、原列表不修改）。
- **定制订阅自定义过滤脚本（对标 Sub-Store 脚本过滤）**：定制订阅新增可选 JS 过滤表达式输入框（默认留空不启用）；表达式在浏览器本地以 `new Function("n", '"use strict"; return (...);')` 编译，节点对象 `n` 可读 region_code/type/delay_ms/delay_est_cn_ms/purity/grade/speed_kbps/upload_kbps/packet_loss_pct/ssh22/dns_region_mismatch/streak/unlock/svc 等字段；返回真值保留节点；只支持单条表达式，语法错误与运行时错误在生成状态中直接提示并隐藏旧结果；示例：`n.region_code === "US" && n.delay_ms <= 200`、`/HK|TW/.test(n.region_code)`。
- **可选 refresh 摘要 Webhook（对标 subs-check 通知渠道）**：新增 `collector/notify_webhook.py` 与 refresh workflow「Optional refresh webhook」步骤；配置 `REFRESH_WEBHOOK_URL` 时在刷新提交并同步三端后推送摘要（版本、快照时间、存活/稳定/采集/来源健康、纯净均值、测速/上传/SSH22/历史召回、解锁计数）；未配置时完全跳过；支持 `REFRESH_WEBHOOK_FORMAT=json|feishu|discord`，不填按 URL 自动识别（open.feishu.cn / open.larksuite.com / discord webhooks）；发送失败只写警告不阻断刷新。新增 `collector/tests/test_notify_webhook.py`（summary/text、格式检测与 payload、未配置 noop、配置发送与失败忽略）。
- **文档/FAQ**：README、`docs/REFERENCES-PARITY.md`、`docs/references/subs-check.md`、`docs/PARITY-MASTER-PLAN.md` 更新到 v0.18.0；FAQ 新增自定义过滤脚本与刷新 Webhook 两条说明。
- **本地验收**：33 个 collector 单测、ruff、`node --check` 通过；本地 Playwright 验证 US 表达式只生成 34 个美国节点、语法错误/运行时错误提示、正则表达式生效、清空表达式恢复默认 60 节点、390px 自定义订阅无溢出 0 console 报错；本地 HTTP 服务验证 webhook 未配置跳过、JSON / 飞书格式真实 POST 成功。
- **线上验收**：refresh run `52698117691` success（2026-12-30 14:49→15:37 UTC+8，约 45 分钟；含 CF Pages 自动部署成功），bot 提交 `779526f`。快照 v0.18.0 / `2026-12-30T15:37:18+08:00`：370 源、collected 201,629、alive 257、stable 166；quality checked 257、avg_purity 67、mismatch 65；speed 249（avg 2137 KB/s）、upload 225（avg 1047 KB/s）、ssh22 60/257、dns 249（mismatch 54）、avg_loss 2%、revived 68；解锁 ChatGPT 250（full 243）、Claude 248、Gemini 215、YouTube 158、Netflix 243、Disney+ 228、Spotify 142、TikTok 58、Wikipedia 9、Bilibili 4。日志确认 `probe order: shuffled 201629 candidates (seed=2026123014)`、`revival pool history: kept 240 failed/offline candidates for up to 6 rounds`、`Optional refresh webhook` 未配置输出 `refresh webhook not configured; skip`（步骤成功不阻断）。线上 Playwright 确认 footer/data 均 v0.18.0，自定义表达式 `n.region_code === "US" && n.delay_ms > 0` 生成 29 个美国节点、语法错误提示正常、清空后恢复默认 60 节点、390px 无溢出、0 console 报错。
### v0.17.1 · 2026-12-30

- **修复 ipwho.is 回退拖死刷新**：v0.17.0 首次 refresh 在 ip-api 批量接口超时后卡在 `ipwho_lookup`（沿用带重试放大的 `_HTTP` 会话，12 并发×多轮重试，66 分钟无进展直到 90 分钟 job 超时被取消）。改为 `ipwho_lookup` 使用无重试放大的直连 `requests.get`、24 并发、连接 3.5s/读取 6s 超时、整体 90s deadline，超时返回已拿到的部分结果并输出日志；`locate_ips` 结果不变。避免 ip-api 单点故障再次拖死整轮刷新。
- **线上验收**：refresh run `52679210296` success（约 50 分钟，含 CF Pages 自动部署；此前 v0.17.0 run `52666853446` 因 ip-api 超时后 ipwho 回退卡死 90 分钟被取消）。快照 v0.17.1 / `2026-12-30T13:14:12+08:00`：370 源、collected 201,255、alive 255、stable 149；quality checked 254、avg_purity 63、mismatch 68、avg_est_cn_ms 243；speed 249（avg 2288 / max 7194 KB/s）、upload 224（avg 789 / max 3160 KB/s）、ssh22 51/254、dns 246（mismatch 54）、avg_loss 1%；revived 67（排队 80）；解锁 ChatGPT 244（full 234）、Claude 241、Gemini 224、YouTube 166、Netflix 243、Disney+ 232、Spotify 143、TikTok 60、Wikipedia 11、Bilibili 3。**历史回收池落盘**：`site/revival-pool.json` 已提交并上线（HTTP 200），首轮写入 119 个掉线候选项（`missing_rounds=1`，`keep_rounds=6`），供后续轮次续召回；`refresh.yml` 提交/回放文件列表包含该文件。线上 Playwright 确认 footer/data 均 v0.17.1、节点对比 2 列×15 项与 `#nodes?cmp=...` 分享链接、`delaymax=200` 筛选、11 种定制导出（Xray JSON 30,894 字节可解析），0 console 报错。
- 本地 28 个 collector 单测（新增 ipwho 回退 deadline 部分结果测试）、ruff、`node --check` 通过。
### v0.17.0 · 2026-12-30

- **跨轮历史回收池（对标 subs-check `keep-days`）**：新增 `site/revival-pool.json` 持久化掉线候选，每轮刷新后把上一轮存活、本轮掉线的节点写入池（`missing_rounds=1`），历史候选每次未回归则 `missing_rounds+1`，最多保留 `--revival-keep-rounds`（默认 6 轮）；每轮 `--revival-limit`（默认 80）从「上一轮存活 + 历史池」合并候选中按 missing_rounds 小、连存高、纯净度高、下载速度快优先召回，重新走 3 次严格延迟、解锁、下载/上传测速、SSH 22 与 DNS 区域体检，通过才回列表并续接 streak，仍失败则继续留池到满 6 轮淘汰；池容量上限 240（`REVIVAL_POOL_MAX`）。`refresh.yml` 的提交/回放文件列表已加入 `site/revival-pool.json`；新增 `--revival-keep-rounds` 参数；单测扩展覆盖落池/跨轮续命/满轮淘汰/存活移除。
- **节点对比分享链接**：节点对比选择写入 `#nodes?cmp=...` hash；对比弹窗新增「复制对比链接」，别人打开链接自动恢复并弹出同一组两节点对比；无 `cmp` 参数时保留本机选择，切换到其它视图再回来不丢；无效或已下线节点 key 自动忽略。
- **文档**：`docs/REFERENCES-PARITY.md`、`docs/references/subs-check.md`、`README.md`、`docs/PARITY-MASTER-PLAN.md`（NP-17-01/02 勾选）同步到 v0.17.0；FAQ 补充可分享对比链接说明。
- **本地验收**：27 个 collector 单测（扩展 `test_revival_pool`）、ruff、`node --check` 通过；本地 Playwright 验证选择对比后 hash 写入、复制对比链接按钮、分享链接新开页自动弹出 2 列对比、切换视图后保留、无效 cmp 清空不弹窗、0 console 报错。
- **线上验收**：待本版 refresh 完成后补记快照、`revival-pool.json` 与执行日志。
### v0.16.0 · 2026-12-30

- **节点并排对比**：节点卡与体检弹窗新增「⇄ 对比」按钮，最多同时选 2 个节点，选满自动弹出并排对比弹窗，逐项对照 15 个指标（地区、协议/服务器、采集延迟与 3 次成功数、国内估算、纯净度、下载/上传、丢包率、SSH 22、DNS 解析区域、10 平台解锁、12 项服务连通、连存/历史召回、近 24h 存活、出口 IP、出口 ISP/ASN）；对比选择保存在本机 localStorage，可一键清空，重复点击已选节点可移出。
- **定制订阅 11 种导出格式**：定制订阅在 Clash / Mihomo YAML 与 sing-box JSON 之外，新增 Surge、Surfboard、Quantumult X、Loon、Shadowrocket、Stash、Egern、Xray JSON、URI 明文链接共 9 种导出，全部在浏览器内由 MIT submorph 引擎转换，沿用同一套地区/协议/门槛/解锁/上传/丢包/SSH/DNS/延迟/正则/重命名模板/分流规则模板筛选；下载扩展名与 MIME、复制文案按格式切换。
- **采集延迟上限筛选**：节点页与定制订阅新增「采集延迟 ≤ 100/200/300/500ms」筛选，写入可分享 hash 并支持清空/恢复。
- **文档与总计划**：新增 [docs/PARITY-MASTER-PLAN.md](docs/PARITY-MASTER-PLAN.md) 作为唯一真源计划书（已交付基线 v0.13–v0.16、剩余待办 ID/优先级/落点/验收、自主推进规则、Definition of Done、不采纳边界与执行日志），`README` 与 `docs/REFERENCES-PARITY.md` 同步链接；FAQ 增补节点对比与 11 种定制导出说明。
- **测试**：本地 Playwright 验证节点对比弹窗（2 列 × 15 行指标）、清空对比、采集延迟筛选 hash、11 种定制格式生成（Xray JSON 可解析、YAML 可解析、各格式扩展名正确）；`node --check`、ruff 与 27 个 collector 单测通过。
- **线上验收**：refresh run `52660957325` success（约 39 分钟），自动部署 Cloudflare Pages 成功；2026-12-30T10:51:47+08:00 快照 `version=v0.16.0`，370 个来源、total_collected 197,906、alive 268、stable 181；quality：speed 263（avg 2595 / max 10316 KB/s）、upload 237（avg 827 / max 4512 KB/s）、ssh22 76/267、dns 257（mismatch 78）、avg_loss 1%、revived 75、avg_purity 68、mismatch 79；解锁 ChatGPT 258（full 249）、Claude 252、Gemini 235、YouTube 186、Netflix 253、Disney+ 240、Spotify 153、TikTok 68、Wikipedia 8、Bilibili 4。线上 Playwright 复验：footer 与 `data.json` 均为 v0.16.0；节点对比弹窗 2 列 × 15 项；`#nodes?delaymax=200` hash 恢复；定制订阅 11 种格式，Surge 生成 15,852 字符、Xray JSON 60 个 outbounds；桌面 0 console error，390px 弹窗无横向溢出。
### v0.15.0 · 2026-12-30

- **智能订阅入口 `/sub`**：扩展 Cloudflare Worker `nodepulse-scheduler`（新增路由 `nodepulse.badhope.top/sub*`），按客户端 `User-Agent` 自动分发对应订阅：Clash / Mihomo / FlClash / Verge → `clash.yaml`，Surge → `surge.conf`，Surfboard → `surfboard.conf`，Shadowrocket → `shadowrocket.conf`，Stash → `stash.yaml`，Egern → `egern.yaml`，Quantumult X → `quantumultx.conf`，Loon → `loon.conf`，sing-box / Karing / NekoBox → `singbox.json`，Xray → `xray.json`，v2rayN / v2rayNG / NekoRay → `v2ray.txt`；支持 `?format=clash|lite|stable|pure|ai|media|asia|fast|singbox|v2ray|surge|surfboard|quantumultx|loon|shadowrocket|stash|egern|xray|uri` 强制指定，`/sub/formats` 列出格式，浏览器直接打开重定向到订阅页；回源 `nodepulse.pages.dev`，响应带 `X-NodePulse-Format` / `X-NodePulse-File` 与 60 秒边缘缓存。Worker 已部署并实测 6 类 UA + 5 种显式格式均正确。
- **历史回收池**：采集新增 `--revival-limit`（默认 80），在正常源探测和 `build_named_nodes` 之后，从上一轮 `site/proxies.json` / `data.json` 中取出本轮源未再给出、但上一轮仍存活的节点（优先连续存活久、纯净度高、下载速度快的）重新走 3 次严格延迟、平台解锁、下载/上传测速、SSH 22 与 DNS 区域体检；通过的保留并标记 `revived`，死掉的在严格延迟阶段淘汰；快照新增 `quality.revived`，节点卡显示「历史召回」徽章，弹窗与总览显示召回数和说明。
- **节点筛选与自定义订阅**：节点页新增上传速度、丢包率、SSH 22 可连、DNS 区域一致四项筛选（写入可分享 hash、支持清空与重置）；定制订阅同步新增上传/丢包/SSH/DNS 门槛，新增 4 种分流规则模板（国内直连默认、AI/流媒体明确走代理、仅 AI/流媒体走代理其余直连、全部走代理），重命名模板新增 `{unlock}` / `{ssh22}` / `{dns}` 占位符（共 13 个）。
- **单节点分享二维码与亮/暗主题**：节点弹窗对支持分享链接的协议新增「分享链接二维码」；顶栏新增「◐ 暗色 / ☀ 亮色」主题切换（默认亮色，localStorage 记忆），暗色主题覆盖卡片、弹窗、图表、筛选控件与表单。订阅页新增 `/sub` 智能入口行与二维码；FAQ 增补 `/sub`、暗色主题/筛选、历史召回三条说明。
- **文档与测试**：`docs/REFERENCES-PARITY.md` 升级 v0.15.0 覆盖矩阵（补 `/sub` UA 分发、历史回收池、规则模板、筛选与主题）；collector 单测扩到 27 个（回收池优先级/去重/上限/streak 续接），ruff、`node --check` 通过；Node 直接测试 Worker `pickFormat` 6 类 UA；本地 Playwright 验证新筛选/hash、回收徽章与弹窗、单节点 QR、4 种规则模板、13 占位符重命名、暗色主题（桌面与 390px）0 报错无溢出。
- **线上验收（2026-12-30 09:27）**：refresh run `52648584726` success（42m35s，含 CF Pages 自动部署），bot 提交 `2926659`。快照 v0.15.0 / `2026-12-30T09:27:23+08:00`：370/370 源正常、累计收集 197,568、`alive=268`、`stable=134`；历史回收池候选 80 个、79 个复测存活并标记 `revived`（页面共 79 个历史召回节点）；体检 267 个、平均纯净分 72、地区不一致 79、平均国内估算 231ms；下载测速 261 个（均 2919 KB/s，峰值 11,624 KB/s），上传 239 个（均 997 KB/s，峰值 8539 KB/s），SSH 22 可连 76/267，DNS 已测 261（不一致 91），平均丢包 1%；解锁：ChatGPT 256（full 250）、Claude 249、Gemini 221、YouTube 192、Netflix 251、Disney+ 235、Spotify 153、TikTok 68、Wikipedia 4、Bilibili 7。线上 `/sub` 实测 6 类 UA（ClashMetaForAndroid→clash、Surge→surge、Shadowrocket→shadowrocket、v2rayNG→v2ray、sing-box→singbox、Stash→stash）全部返回对应格式与 `X-NodePulse-Format` 头；`/sub/formats` 200；Playwright 确认 footer/快照 v0.15.0、上传/丢包/SSH/DNS 筛选与 hash、历史召回徽章、节点弹窗新字段、US-04 单节点分享二维码（vmess:// 本地生成 SVG）、`ai-only` 规则模板、暗色主题切换、桌面/390px 0 报错 0 横向溢出。
- **Worker 部署**：`nodepulse-scheduler` 新版本已部署（版本 ID `449d7c07-3d05-4072-96db-ce18e8990d4c`），新增路由 `nodepulse.badhope.top/sub*`，原定时 Cron 不变；Worker `/health`、`/status` 保持可用。
### v0.14.0 · 2026-12-30

- **开源对标补全**：新增 [`docs/REFERENCES-PARITY.md`](docs/REFERENCES-PARITY.md) 能力覆盖矩阵，13 个参考项目逐项列出「参考能力 → NodePulse 对应 → 超出项」，并明确 GPL/AGPL 只学习设计不复制代码；`docs/references/` 全部参考仓审计状态更新为 v0.14.0。
- **体检继续加厚**：每个存活节点新增 **上传测速**（单连接 512KB POST `speed.cloudflare.com/__up`）、**SSH 22 回连检测**（经节点 SOCKS5 连接出口 IP:22 并读取 SSH banner）、**EDNS DNS 解析区域**（随机子域名查询 `edns.ip-api.com` 得到节点实际使用的 DNS 解析器，再用 ip-api 批量补国家/ASN，标出与出口地区不一致）、**3 次延迟丢包率**；`quality` 汇总新增 `upload_checked/avg_upload_kbps/max_upload_kbps/ssh22_ok/ssh22_checked/dns_checked/dns_mismatch/avg_loss_pct`；`requirements.txt` 新增 `PySocks`。
- **订阅子集新增**：`clash-asia.yaml`（香港/台湾/日本/韩国/新加坡/澳门）与 `clash-fast.yaml`（下载测速 ≥ 1.5 MB/s），现共 21 个订阅/数据文件；纳入 refresh workflow `FILES`/fallback/summary、`site/_headers` 与 Cloudflare 缓存规则。
- **页面与定制订阅**：订阅页新增两个子集卡；所有固定订阅与 9 种额外格式、主订阅和轻量版都加「二维码」按钮，二维码用本地打包的 MIT `qrcode-generator` 1.4.4（`site/vendor/qrcode.js`，点击时懒加载），不请求第三方服务；定制订阅新增 7 种排序、重命名模板（`{name}/{flag}/{region}/{code}/{index}/{delay}/{est}/{speed}/{upload}/{type}/{purity}/{grade}`，重名自动加序号）与包含/排除正则表达式模式（语法错误会提示）；节点卡速度徽章同时显示下载/上传，体检弹窗新增上传速度、丢包率、SSH 22、DNS 解析区域；总览快照概况显示测速、SSH 22、DNS 统计；FAQ 与 README 六种语言同步。
- **安卓客户端 v0.14.0**：壳版本升到 0.14.0，新增 `NodePulseAndroid.shareText` 系统分享桥与订阅页「分享订阅」按钮；`nodepulse.pages.dev` 也留在 WebView 内；修复 DownloadListener 的 MIME 为空时传入 null 的问题；下载页与 FAQ 版本文案更新，固定签名与旧版迁移说明保持。
- **测试**：collector 单测扩到 26 个（上传测速、EDNS DNS 解析、SSH22、扩展质量汇总）；ruff、`node --check` 通过；本地 Playwright 验证新快照数据（上传/丢包/SSH22/DNS 行）、二维码弹窗（SVG 生成）、正则过滤（含无效正则提示）、重命名模板、sing-box 导出、7 种排序与 390px 无横向溢出、0 console 报错。
- **线上验收（2026-12-30 06:18）**：refresh run `52619791920` success（38m5s，含 CF Pages 自动部署），bot 提交 `8455276`。快照 v0.14.0 / `2026-12-30T06:18:33+08:00`：370/370 源正常、累计收集 197,738、`alive=192`、`stable=64`；体检 191 个、平均纯净分 56、地区不一致 45、平均国内估算 251ms；下载测速 184 个（均 2311 KB/s，峰值 10,712 KB/s），上传测速 122 个（均 1136 KB/s，峰值 6901 KB/s），SSH 22 可连 37/191，DNS 已测 180（与出口不一致 29），平均丢包 1%；解锁：ChatGPT 187（full 181）、Claude 185、Gemini 149、YouTube 103、Netflix 187、Disney+ 168、Spotify 104、TikTok 43、Wikipedia 4、Bilibili 1。`clash-asia.yaml` 5 节点 / 3 地区（2,462 B）、`clash-fast.yaml` 96 节点 / 12 地区（28,734 B）、`clash-ai.yaml` 148 节点（47,097 B）、`clash-media.yaml` 15 节点（5,960 B）；`vendor/qrcode.js` 200 且 1 年 immutable，两新增端点已命中 `_headers` 60s+SWR 缓存。线上 Playwright：footer/快照 v0.14.0、总览显示测速/SSH22/DNS 统计、二维码弹窗生成本地 SVG、正则+重命名+排序定制导出可被 js-yaml 解析、节点弹窗含上传速度/丢包/SSH 22/DNS 区域、桌面与 390px 全 8 视图 0 console 报错 0 横向溢出；下载页显示壳 v0.14.0。
- **Android Release v0.14.0**：tag `v0.14.0` 构建 run `52619875195` success，Release 资产 `nodepulse-android.apk` 18,196 B，SHA-256 `e0615a13f7a6167c21a4d5b0f1c550031d19c652e67edabd41d6998184ba116f`（与 `.sha256` 一致），dex 含 `NodePulseAndroid/0.14.0` 与 `shareText`；固定下载 URL `/releases/latest/download/nodepulse-android.apk` 实测 200 并指向 v0.14.0。

### v0.13.0 · 2026-12-30

- **开源参考项目对标第一批**：浅克隆审计 `beck-8/subs-check`、`faceair/clash-speedtest`、`AirportR/fulltclash`、`sub-store-org/Sub-Store`、`realchendahuang/sub-store-cloudflare`、`lemonnova/free-clash-nodes`、`MetaCubeX/metacubexd`，审计记录在 `docs/references/`；GPL/AGPL 项目只学习功能与接口行为，不复制源码。
- **平台解锁检测**：新增 `collector/unlock.py`，通过每个节点的本地 mixed 监听口实际访问 10 个平台：ChatGPT（cookies 端点 + 首页可用性 + trace 封锁区判定，区分全解锁/仅 Web）、Netflix（title 非跟随重定向区分全解锁/仅自制剧/封禁）、Disney+、YouTube Premium、Claude、Gemini、Spotify、TikTok、Wikipedia（可编辑/只读）、Bilibili（台湾/港澳台）。每个节点写入 `unlock` 字段，记录 level 与 region；质量汇总新增 `quality.unlock`（ok / full / partial），全部失败静默降级，不影响存活与严格延迟判定。
- **下载速度探测**：每个存活节点用单连接下载 1.5MB（Google Chrome 安装包 Range 请求为主、Cloudflare speed 兜底，6 秒超时）写入 `speed_kbps`，质量汇总新增 `speed_checked` / `avg_speed_kbps` / `max_speed_kbps`；仅作相对参考，不参与存活淘汰。
- **订阅格式覆盖**：复用仓库内置 submorph 0.1.2 引擎新增 `surge.conf`、`surfboard.conf`、`quantumultx.conf`、`loon.conf`、`shadowrocket.conf`、`stash.yaml`、`egern.yaml`、`xray.json`、`uri.txt`，另提供 `shadowrocket.txt`（Base64 别名）、AI 全通 `clash-ai.yaml`、流媒体全通 `clash-media.yaml`；现输出 19 个订阅/数据文件，全部纳入 refresh workflow 提交、`_headers` 与 Cloudflare 边缘缓存路径。
- **页面升级**：节点卡片显示速度徽章与平台解锁标签；体检页新增「平台解锁检测」面板（10 项进度条，点击筛选）；节点页新增平台解锁/速度筛选与速度排序、场景升级为按解锁判定并新增「高速优先」；节点弹窗新增下载速度行与平台解锁网格；定制订阅新增平台解锁与名称包含/排除关键词过滤；订阅页新增 AI/流媒体/Shadowrocket 与 9 种额外客户端格式卡片；FAQ 与 README 同步更新。
- **测试**：新增解锁解析、ChatGPT 分级、Netflix 回退、质量汇总、下载速度与未知字段兼容等单测，collector 单测 22 个全过；ruff、`node --check` 通过；本地 Playwright 用模拟解锁/速度数据验证桌面与 390px 无报错、无横向溢出；9 种 submorph 目标格式用当轮 192 个节点全量转换验证（JSON/YAML 可解析，其余非空）。
- **解锁探测修复**：首轮线上发现 ChatGPT full=0、Gemini=0、YouTube=0。查实 YouTube 2026 页面已没有旧购买按钮标记，改为 200 + INNERTUBE 地区 + 无不可用文案即通过；Gemini 改为从页面 `vXmutd` 配置提取两位地区码（旧 `,2,1,200,"USA"` 正则只作兜底）；ChatGPT 改用 cookies 端点 + 首页 + trace 组合，移除从机房返回 403 的 ios 接口、不再把首页通用 `vpn` 子串误判为失败；`UNLOCK_TIMEOUT` 调为 5 秒并补单测。
- **线上验收（2026-12-30 02:55）**：refresh run `52584273761` success（36m34s，含 CF Pages 自动部署），代码 `c734312`，刷新 bot 提交 `3182df2`。快照 v0.13.0 / `2026-12-30T02:55:55+08:00`：371 源中 370 个正常（354 GitHub + 17 网页），累计收集 197,611，alive=191、stable=60；体检 190 个、平均纯净分 58、速度检测 184 个（平均 1505 KB/s，峰值 5896 KB/s）。解锁：ChatGPT 181（full 177）、Claude 178、Gemini 166、YouTube 120、Netflix 167、Disney+ 166、Spotify 98、TikTok 35、Wikipedia 12、Bilibili 1；页面场景计数：AI 全通 163、看流媒体 7、高速优先 167。`clash-ai.yaml` 164 节点（52,302 B）、`clash-media.yaml` 8 节点（4,405 B），`shadowrocket.txt` / `surge.conf` / `surfboard.conf` / `quantumultx.conf` / `loon.conf` / `shadowrocket.conf` / `stash.yaml` / `egern.yaml` / `xray.json` / `uri.txt` 全部 200 且非空；线上 Playwright 确认 footer v0.13.0、10 项解锁条、9 个额外格式面板、0 console 报错、390px 无横向溢出。

### v0.12.1 · 2026-12-29

- **首屏网络优化（去外部字体 4.8 MB）**：原页面从 `miaoda.feishu.cn` 加载字体 CSS，实际只返回一个 Noto Sans SC Regular 的 4.79 MB TTF，移动端首屏会被这一个请求拖慢数秒。现已移除 preconnect / preload / stylesheet 全部外链字体，改用系统字体栈（PingFang SC / HarmonyOS Sans / Microsoft YaHei / Songti SC / STSong / SimSun 等），首屏不再请求任何第三方字体。
- **js-yaml 自托管**：把 `js-yaml@4.1.0` 放到 `site/vendor/js-yaml.min.js`（MIT，39 KB，命中 `/vendor/*` 一年 immutable 缓存），定制 Clash 导出优先加载同源文件，仅在失败时回退 cdnjs，不再依赖 jsdelivr。
- **首屏请求从 2 个降到 1 个**：页面已有内嵌快照，启动时不再立即用 `?ts=` + `no-store` 拉一遍 `data.json`；只有手动刷新与 5 分钟后台轮询才请求，自动轮询改为 `cache: no-cache`，走 Cloudflare 边缘缓存（max-age=60 + SWR=300），不再每次穿透源站。
- **HTML 边缘缓存**：`site/_headers` 为 `/` 与 `/index.html` 增加 `Cache-Control: public, max-age=60, stale-while-revalidate=300`，刷新后 60 秒内命中 Cloudflare 边缘，不再每次回源。
- **验收**：本地 Playwright 实测首屏仅 1 个请求（index.html）、0 第三方请求、0 console 报错、390px 无横向溢出；`loadYamlLib()` 成功加载本地 js-yaml 并输出 YAML；17 个 collector 单测通过、内联 JS `node --check` 通过。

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
