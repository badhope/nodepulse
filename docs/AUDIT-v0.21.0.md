# v0.21.0 完成情况检查与代码健康审计

审计日期：2026-12-31（Asia/Shanghai）  
审计基线：v0.20.0 线上快照 `2026-12-31T09:53:57+08:00`、仓库 main `a6ba2fc`、v0.20 代码 `c99dbff`、13 个参考项目（`../nodepulse-refs/`）  
审计方法：先读现有代码与线上真实响应，确认“计划勾选 ≠ 产品完成”；本轮针对单文件过大、自定义域资源缓存、定制导出兼容性与文档口径做了真实修复，并以本地 + 线上验收双重验证。

## 1. 计划完成情况

| ID | 优先级 | 完成情况 | 证据 |
| --- | --- | --- | --- |
| NP-21-01 | P1 | 已做完 | 页面 `site/assets/nodepulse.js`（2528 行）按职责拆为 8 个有序 classic 模块：`core` / `overview` / `nodes` / `node` / `ip` / `status` / `custom` / `shell`，旧单文件删除；`index.html` 引用顺序加载、共享 classic 全局作用域，内联事件无需重写。`collector/snapshot.py` 新增 `stamp_asset_versions()`，`inject_snapshot()` 每次自动把 `assets/...` 引用重写为 `?v=<快照版本>` 并同步页脚 `#footer-version`；`collector/selfcheck.py` 校验所有本地资源存在且版本查询串与 `data.json` 一致；`site/assets` 自检失败用例覆盖缺失/无版本/错版本。Cloudflare zone `badhope.top` 的 Cache Rule 表达式加入 `starts_with(http.request.uri.path, "/assets/")`，自定义域 `/assets/*` 实测 60s+SWR。 |
| NP-21-02 | P1 | 已做完 | `collector/collect.py` 从 2263 行降到 377 行（入口 + 兼容门面），拆出 7 个职责模块：`regions.py`（国家/地区命名、名称猜地区、IP 地理定位）、`sources.py`（源目录、抓取、网页/文章源解析、分享链接解析）、`normalize.py`（节点清洗/去重）、`probes.py`（Mihomo 探测与出口国家检查）、`quality.py`（出口/欺诈分/纯净度/解锁/测速/SSH/DNS 体检与汇总）、`history.py`（地区配额挑选、回收池、48 轮历史）、`snapshot.py`（快照构建与注入）。保留原 `collect` 兼容导出面（`tests`/`discover*.py` 的 `C.*` 调用无需改动）。**验收后审计发现回归**：拆分时漏掉顶层 `SOURCES += load_web_sources()`，导致 17 个网页源未进入采集目录；已在 v0.21.1 修复并补回归测试，见 [AUDIT-v0.21.1.md](AUDIT-v0.21.1.md)。 |
| NP-21-03 | P1 | 已做完 | 定制订阅新增 `v2ray` Base64 分享链接导出（客户端格式 11→12，选项名“v2ray / Shadowrocket 分享链接”）；分流规则拆为 AI / 媒体 / 社交三组并扩到 6 种模板（国内直连 / AI·流媒体·社交 / 仅 AI 类 / 仅流媒体 / 仅社交通信 / 全局）；修复 `buildCustomExtra()` 给 URI 与 Base64 输出错误添加 `# NodePulse` 注释头的问题（`raw` 标记，保持纯链接/纯 Base64 输出）。 |
| NP-21-04 | P2 | 已做完 | 六语言 README、能力矩阵、参考审计更新为 12 种定制格式 / 6 种规则模板 / 模块化结构 / 资源版本化；新增本审计报告、CHANGELOG 与总计划执行日志；三端 main 同步并在线上验证快照与缓存头。 |

截至本版，`docs/PARITY-MASTER-PLAN.md` 第 4 节 NP-21-01..04 全部勾选；明确不采纳边界保持不变（无 Telegram Bot / Web 管理后台 / 账户数据库 / 原生 VPN / TUN / 第三方远程订阅转发）。

## 2. 本轮真实审计发现

1. **自定义域静态资源仍按 4 小时缓存（真实线上问题）**
   - `site/_headers` 对 `/assets/*` 声明 `public, max-age=60, stale-while-revalidate=300`，`nodepulse.pages.dev` 回源确为 60s；但 `https://nodepulse.badhope.top/assets/nodepulse.js` 实测 `cache-control: public, max-age=14400, stale-while-revalidate=300`（`cf-cache-status: HIT`）。
   - 根因：zone `badhope.top` 的 Cache Rule（ruleset `618598a9fe2846a99860c63f187cfe78`，rule `7a1ea709269e4a64877da5c0156cd853`）只枚举了 25 个页面/产物路径，未包含 `/assets/*`；Cloudflare 默认静态资源浏览器 TTL 覆盖了 origin 60s。
   - 修复：规则表达式追加 `starts_with(http.request.uri.path, "/assets/")`，保留 `browser_ttl: respect_origin`、`edge_ttl: {default: 60, mode: override_origin}` 与 `cache: true`。PATCH 后自定义域请求实测：`/assets/nodepulse.css?cachetest=v021` 首次 `MISS` → 再请求 `HIT` 且 `age: 6`，响应头变为 `public, max-age=60, stale-while-revalidate=300`；旧 `/assets/nodepulse.js` 也变为 `REVALIDATED` + 60s。
   - 配套：每次发版 HTML 中脚本/样式引用自动打 `?v=<快照版本>`，即使 CDN/浏览器缓存未及时失效也不会继续使用旧脚本；自检门禁阻止“未带版本/版本过期”的页面发布。

2. **页面脚本仍为 2528 行单文件，发版缓存不可控**
   - 原 `site/assets/nodepulse.js` 同时包含常量/状态/路由、总览/地区、节点/体检、单节点导出、IP 自检、新鲜度/渲染、定制订阅、二维码/壳更新/启动；任何一处改动都改变同一 URL，且自定义域缓存 4h 会让用户拿到旧 JS。
   - 修复：按功能拆为 8 个 classic 模块并在 `index.html` 底部按顺序加载（共享全局词法/函数作用域，不改变原调用方式与弹窗逻辑）；新增模块头部职责注释；页脚版本由运行时 `data.version` 与构建期 `inject_snapshot` 双重同步。旧 `nodepulse.js` 删除，避免双份代码并存。

3. **`collector/collect.py` 仍是 2263 行超大文件**
   - v0.20 已拆出 `version / sources_builtin / submorph_client / outputs / selfcheck`，但采集主流程仍混有地区/geo、来源解析、清洗、探测、体检、回收池、快照与 CLI main。
   - 修复：按职责拆出 7 个模块，`collect.py` 只保留 CLI main、两个入口常量与兼容 re-export（带 `from ... import` 门面，`tests`、`discover.py`、`discover_web.py` 原有 `C.*` 调用面保持不变）。拆分过程中发现并补齐 `regions` 对 `outputs.REGION_ORDER`、`normalize` 对 `json/hashlib`、`probes` 对 `SSH22_TIMEOUT` 的依赖，48 个单测与 ruff 全过。历史审计/CHANGELOG 中旧 `nodepulse.js` 与旧行数描述属于历史记录，不篡改。

4. **定制导出两个真实兼容性缺陷**
   - `buildCustomExtra()` 对所有非 JSON 格式都前置 `# NodePulse 定制订阅...` 注释头：URI 明文链接被注释行污染，v2ray Base64 输出更会直接解码失败。
   - 修复：`CUSTOM_FORMATS` 为 `uri` 与新增 `v2ray` 标记 `raw: true`，只输出 submorph 原始结果；同时把固定格式已有但定制缺失的 Base64 分享链接补齐为第 12 种定制导出，并新增“仅流媒体 / 仅社交通信”规则模板与独立 `SOCIAL_RULES`（telegram/t.me/whatsapp/x/twitter/facebook/instagram/discord）。

5. **文档与口径过期**
   - 六语言 README 仍写 `assets/` 只有 `nodepulse.css / nodepulse.js`、主 README 写定制 11 格式/4 规则模板；能力矩阵与参考审计（clash-verge-rev / free-clash-nodes / subconverter / Sub-Store）同样停在 11/4。
   - 修复：统一 12 种定制格式、6 种规则模板、8 个页面脚本模块、collector 拆分模块与资源版本化说明；历史版本审计文档保持原样。

## 3. 本地验证

- 单测：`python3 -m unittest discover -s collector/tests` → **48 个全部通过**（原 44 个 + 新增 2 个自检用例 + 2 个模块拆分门面用例；覆盖本地资源缺失、无版本查询串、错误版本、注入自动打标/多脚本/页脚版本）。
- 静态检查：`python3 -m ruff check collector/` 通过；8 个 `site/assets/nodepulse-*.js` 与 `node --check ops/cloudflare-scheduler/src/index.js` 全部通过；`node --test ops/cloudflare-scheduler/src/index.test.mjs` **5/5 通过**；`refresh.yml` YAML 解析通过（jobs：`refresh`、`cloudflare`）；`collect.py`、`discover.py`、`discover_web.py`、`selfcheck.py` 的 `--help` 均正常。
- 仓库当前快照自检：`python3 collector/selfcheck.py --site site` → `OK 22/22 outputs validated`；离线验收副本 `/tmp/np21-site`（v0.21.0 版本注入）同样 `OK 22/22`。
- 页面 Playwright（本地 `http://127.0.0.1:8211`，1440×900 与 390×844）：
  - 8 个视图全部切换通过，0 console/page error、0 个 >=400 资源请求、0 横向溢出；
  - 页脚版本 `v0.21.0`（来自快照/注入）；8 个模块通过 `?v=v0.21.0` 加载；
  - 订阅页格式下拉 12 项、规则模板 6 项；12 种格式逐一生成成功（Clash / sing-box / Surge / Surfboard / QuantumultX / Loon / Shadowrocket / Stash / Egern / Xray / URI / v2ray）；
  - 定制 v2ray：60 节点、8 个地区、16.8 KB，预览无 `# NodePulse` 头，Base64 解码得到 60 条含 `://` 的分享链接；定制 URI 同样为纯链接无注释头；
  - `buildCustomBase` 规则断言：`media-only` 含 netflix 不含 openai；`social-only` 含 telegram 不含 netflix；`ai-media` 同时含 openai 与 telegram；`CUSTOM_RULE_PRESETS` 6 项、`CUSTOM_FORMATS` 10 项（加 Clash/sing-box 共 12 项）。
- Cloudflare 规则更新后先行实测（部署新页面之前）：自定义域 `/assets/nodepulse.css?cachetest=v021` MISS→HIT、`age: 6`、`cache-control: public, max-age=60, stale-while-revalidate=300`；`pages.dev` 仍为 60s+SWR；旧 `/assets/nodepulse.js` 变为 `REVALIDATED` 60s。

## 4. 已知边界与未验证项

- `REFRESH_WEBHOOK_URL` 生产仍未配置：只验证未配置跳过与本地模拟，不宣称已在线配置。
- Android 壳仍为 v0.14.0；原生 VPN/TUN、Web 管理后台、账户系统、第三方远程订阅组合仍不采纳。
- Cloudflare Cache Rule 是通过 zone ruleset API 更新的（非仓库内文件）；若未来有人重建该 rule，需要保留 `starts_with(http.request.uri.path, "/assets/")` 或改用自定义规则文件管理。
- 页面模块改为 8 个 classic script 顺序加载，HTTP/2+ 下并行请求开销可忽略；模块间仍共享全局词法绑定，未改成 ESM 打包，以保持零构建、无 npm 依赖的静态发布边界。
- 线上新快照、线上 Playwright 与三端同步结果见第 5 节。
- 旧 `assets/nodepulse.js` 已从仓库、页面引用与部署产物中删除；验收时发现 Cloudflare 边缘仍会继续返回部署前缓存的旧副本（自定义域 `UPDATING`、`pages.dev` `HIT`），且 Pages 对不存在的路径默认回退 `index.html`（200）而不是 404。新页面不再请求该路径，所有新脚本均带 `?v=v0.21.0` 且为 60s 缓存头；已清理自定义域旧路径缓存。后续版本可增加 `site/404.html` 让 Pages 对缺失路径返回 404，彻底消除旧路径残留。

## 5. 线上验收与三端同步

- **刷新与部署**：refresh run [`52885188787`](https://github.com/badhope/nodepulse/actions/runs/52885188787) **success**（2026-12-31 10:18→11:05 CST，refresh job 45m43s，cloudflare job 17s）；刷新 bot 提交 `816b6e2`，期间自动发现提交 `0da7407` 新增 GitHub 源 `kilib1k/Sabkivpnfree`（`subscription.txt`）。**验收中发现回归**：本版快照只有 353 个 GitHub 源、0 个网页源（v0.20 为 353 GitHub + 17 网页 = 370），根因是 NP-21-02 拆分 `sources.py` 时漏掉顶层 `SOURCES += load_web_sources()`；已在 v0.21.1 修复并补回归测试（见 [AUDIT-v0.21.1.md](AUDIT-v0.21.1.md)），v0.21.1 刷新后的快照才作为最终线上数据；Cloudflare Pages 自动部署 `9cff88e1`（commit `816b6e2`，`Uploaded 33 files (13 already uploaded)`），自定义域 `nodepulse.badhope.top` 生效。
- **CI 门禁**：日志确认 `singbox.json (272 nodes / 56 regions / skipped 2)`、`selfcheck: OK 22/22 outputs | clash.yaml=274 ...`、独立门禁步骤 `selfcheck: OK 22/22 outputs validated`；Webhook 未配置按预期输出 `refresh webhook not configured; skip`（不阻断）。
- **线上快照（v0.21.0，存在网页源回归，最终数据以 v0.21.1 为准）**：`data.json` 版本 `v0.21.0` / `2026-12-31T11:03:45+08:00`；353/353 个 GitHub 源成功（17 个网页源因拆分回归漏采）、collected 197,813、alive 274、stable 180、history 48（上一轮 new 94 / dropped 94）。quality checked/graded 273、avg_purity 67（A127/B22/C51/D73）、mismatch 91、avg_est_cn_ms 230；下载测速 265（avg 3125 / max 12170 KB/s）、上传 244（avg 1052 / max 9219 KB/s）、SSH22 73/273、DNS 266（mismatch 80）、avg_loss 0%、历史召回 79。解锁：ChatGPT 265（full 250 / partial 15）、Claude 260、Gemini 238、YouTube 183、Netflix 259、Disney+ 248、Spotify 162、TikTok 73、Wikipedia 13、Bilibili 6。
- **线上产物真实计数**（每项 `count + skipped == total == alive`）：clash 274、lite 30、stable 180、pure 149、ai 228、media 42、asia 34、fast 135、asia-fast 16、surge 274、surfboard 272、quantumultx 267、loon 274、shadowrocket.conf 273、stash 274、egern 272、xray 269、uri 274、v2ray 256、shadowrocket.txt 256、singbox 272、proxies 274。把线上 `data.json`、首页 HTML、全部 9 个本地引用资源（1 CSS + 8 JS）与 22 个产物下载到 `/tmp/np21-live-site` 后复跑 `collector/selfcheck.py` 仍为 `selfcheck: OK 22/22 outputs validated`。
- **线上页面**：首页 8 个脚本引用均为 `assets/nodepulse-*.js?v=v0.21.0`、样式 `nodepulse.css?v=v0.21.0`、页脚 `NodePulse · v0.21.0`，HTML 中 0 处引用旧 `assets/nodepulse.js`；两份域名的 `data.json` 版本均为 v0.21.0。`/assets/nodepulse-core.js?v=v0.21.0` 与 `/assets/nodepulse.css?v=v0.21.0` 在自定义域和 `pages.dev` 均返回 `cache-control: public, max-age=60, stale-while-revalidate=300`，自定义域二次请求 `cf-cache-status: HIT`。
- **Worker `/sub` 未回归**：线上 `/sub/formats` 返回 21 项（含 `shadowrocket.txt` 与 `shadowrocket-txt` hint）；`/sub?format=shadowrocket-txt` 200（`X-NodePulse-Format: shadowrocket-txt`、`X-NodePulse-File: shadowrocket.txt`、79,052 B）、`/sub?format=asia-fast` 200（`clash-asia-fast.yaml`、6,512 B）、`/sub?format=singbox` 200（`singbox.json`、129,169 B）；本轮未改 Worker，运行版本仍为 `c3d4b47f-593f-4cb4-b247-46b2b944a2d5`。
- **线上 Playwright（1440×1000 与 390×844，`ignore_https_errors=True`）**：8 视图全部切换，0 console/page error、0 个 >=400 请求、无横向溢出；页脚与内嵌快照均为 v0.21.0；12 个固定计数槽与 `outputs.formats` 完全一致，额外格式首行显示“当前 274 个节点”；定制区下拉 12 种格式 / 6 种规则模板，默认 Clash 生成 60 节点/7 地区/24.2 KB；切换 `v2ray` + `media-only` 生成 60 节点/7 地区/18.3 KB（18,693 字符），状态提示“生成完成（v2ray / Shadowrocket 分享链接），可下载 .txt 或复制全文。”，预览无 `# NodePulse` 注释头，下载按钮为“下载 .txt”。
- **截图**：线上桌面 `/tmp/np21_shots/live_desktop_subscribe.png`、手机 `/tmp/np21_shots/live_mobile_subscribe.png`、桌面定制 v2ray `/tmp/np21_shots/live_desktop_custom_v2ray.png`；本地离线 `/tmp/np21_desktop_subscribe.png`、`/tmp/np21_mobile_subscribe.png`。
- **三端同步**：代码 `bdde460`、刷新 bot `816b6e2` 与本轮文档提交在 GitHub / Gitee / GitCode 的 `main` 对齐；docs-only 提交不触发 refresh。
