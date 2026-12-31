# v0.20.0 完成情况检查与代码健康审计

审计日期：2026-12-31（Asia/Shanghai）  
审计基线：v0.19.0 线上快照 `2026-12-31T01:45:28+08:00`、仓库 main `8401986`、13 个参考项目浅克隆（`../nodepulse-refs/`）  
审计方法：先核对总计划剩余队列与真实线上产物，再逐项读现有代码与文档；所有修复均落到代码、单测与 refresh 门禁，不把“计划勾选”当成产品无缺口。

## 1. 计划完成情况

| ID | 原优先级 | 完成情况 | 证据 |
| --- | --- | --- | --- |
| NP-20-01 | P2 | 已做完 | 新增 `collector/selfcheck.py`：校验 22 个固定产物（21 个固定订阅文件 + `proxies.json`）的 JSON/YAML 可解析、策略组/规则、实际节点/链接数与 `data.json["outputs"]` 一致、`proxies.json` 与节点集合/版本/时间一致、页面内嵌快照与 `data.json` 一致、页面引用本地资源存在；`collect.py` 生成后自动执行并失败返回非零，`.github/workflows/refresh.yml` 增加独立「Validate generated subscriptions」门禁。 |
| NP-20-02 | P2 | 已做完 | `data.json["outputs"]`（schema 1）按固定顺序记录每个产物的真实 `count`、`skipped`、`total`（及主订阅/lite/sing-box 的 `regions`）；订阅页卡片与额外格式列表改为读取该元数据渲染，不再用 `SINGBOX_TYPES` 估算。 |
| NP-20-03 | P2 | 已做完 | `collector/collect.py` 从 3097 行降到 2257 行：拆出 `version.py`、`sources_builtin.json`（290 个内置源）、`submorph_client.py`、`outputs.py`、`selfcheck.py`；`site/index.html` 从 4116 行降到 1024 行，CSS/JS 外置到 `site/assets/nodepulse.css`、`site/assets/nodepulse.js`；删除未使用的 `discover_web.page_title`，修正外置时出现的重复变量，更新 `_headers`。 |
| NP-20-04 | P2 | 已做完 | Cloudflare Worker `/sub` 新增 `shadowrocket-txt` → `shadowrocket.txt`，21 个固定订阅文件全部可分发；`/sub/formats` 返回 21 个唯一文件；新增 `ops/cloudflare-scheduler/src/index.test.mjs` 5 个路由回归测试；统一 README 六语言、能力矩阵、参考审计与 Worker README 的 21 种口径。 |

截至本版，`docs/PARITY-MASTER-PLAN.md` 第 4 节 P0/P1/P2 队列全部勾选，无未完成条目；明确不采纳边界保持不变（无 Telegram Bot / Web 管理后台 / 账户数据库 / 原生 VPN / 第三方转发订阅）。

## 2. 本轮真实审计发现

1. **固定输出口径不一致（旧内容残留）**
   - 旧 `README.md` 与 `docs/REFERENCES-PARITY.md` 称 20 种固定订阅格式，`Sub-Store` 行仍写 19 种固定输出，`docs/references/subconverter.md` 也写 20 种。
   - 实际仓库固定产物为 22 个文件：21 个固定订阅文件（9 个 Clash、9 个客户端配置、`v2ray.txt`、`shadowrocket.txt`、`singbox.json`、`uri.txt`…按完整目录核对）+ `proxies.json`；Worker `FORMAT_FILES` 只覆盖 20 个文件，缺少 `shadowrocket.txt` 的显式格式名。
   - 修复：Worker 增加 `shadowrocket-txt`，页面 `/sub/formats` 返回 21 项，文档统一写 21 种固定订阅文件；`proxies.json` 单独标为节点原始数据，不计入订阅格式。

2. **页面估算数量与实际产物不一致（NP-20-02 的真实缺陷）**
   - 旧 `renderPresetCounts()` 用 `SINGBOX_TYPES` 估算 sing-box 数量，01:45 快照估算 272 个，但实际 `singbox.json` 仅 269 个节点（submorph 跳过 3 个不兼容节点）；其它客户端格式（surge 270、surfboard 266、quantumultx 265、shadowrocket 271、stash 272、egern 267、xray 265）在页面上没有真实数量，v2ray/shadowrocket.txt 也未展示实际 249 个链接。
   - 修复：`outputs.py` 的 `write_all_outputs()` 在生成时记录每个文件实际 kept 数、跳过数、总数；页面 `renderPresetCounts()`/`renderExtraFormats()` 读取 `data.outputs.formats`，主卡片新增 5 个计数槽（Clash/AI/流媒体/v2ray/Shadowrocket 链接），额外格式行显示“当前 N 个节点（M 个不兼容节点已跳过）”。缺元数据的旧快照仍有估算兜底，但新快照一律用实际值。

3. **缺少生成后门禁（NP-20-01）**
   - v0.19.0 的 P0 空策略组问题是在发布后审计才发现的；此前 collector 只做写入，不校验产物结构与实际数量。
   - 修复：`selfcheck.py` 覆盖 22 个固定产物，校验失败即拒绝发布。对下列真实形态做了适配：Clash/Stash 的 `proxy-groups`、Egern 的 `{type: {name, policies}}` 包装、Quantumult X `protocol=..., tag=名称` 语法、Xray 单节点时 submorph 省略 `AUTO` balancer 而直接路由到节点、sing-box 节点 outbounds + endpoints（含 wireguard endpoint）计数、Base64 分享链接解码、surge/surfboard/loon/shadowrocket 的 `FINAL,PROXY*` 与 QX `final, PROXY_*`。空子集配置（`PROXY -> DIRECT` + `MATCH,DIRECT`）作为合法空名单校验。

4. **单文件过大与死代码**
   - `collector/collect.py` 3097 行混杂来源清单、submorph 进程管理、产物写入；`site/index.html` 4116 行把 CSS、HTML、内嵌快照、2500+ 行 JS 混在一起；`discover_web.page_title` 无调用。
   - 修复：按职责拆分模块并保留 `collector.collect` 兼容导出；原始 290 个内置源移到 JSON；页面 CSS/JS 移到 `site/assets/`，内嵌快照保留原位以免破坏首屏与注入逻辑；无调用的 `page_title` 删除。历史文件（如 `docs/AUDIT-v0.19.0.md`、旧 CHANGELOG 条目）作为记录有意保留，不做篡改。

## 3. 本地验证（v0.19.0 01:45 快照离线重生成）

- 单测：`python3 -m unittest discover -s collector/tests` → **44 个全部通过**（原 35 个 + 新增 `test_selfcheck.py` 9 个；覆盖完整快照/空子集通过、空策略组、`FINAL,DIRECT`、Egern/QX 策略组缺失、元数据计数不符、页面快照不一致、本地资源缺失、CLI 退出码）。
- 静态检查：`python3 -m ruff check collector/` 全部通过；`node --check site/assets/nodepulse.js`、`node --check ops/cloudflare-scheduler/src/index.js` 通过；`node --test ops/cloudflare-scheduler/src/index.test.mjs` **5/5 通过**；`refresh.yml` YAML 解析通过且含自检与 Worker 测试步骤。
- 离线重生成：把当前线上快照复制到 `/tmp/np20-site`，用新 `outputs.write_all_outputs()` 按原 `generated_at=2026-12-31T01:45:28+08:00` 重写全部产物并注入页面，耗时约 0.92s；`python3 collector/selfcheck.py --site /tmp/np20-site` 输出 `selfcheck: OK 22/22 outputs validated`。
- 真实 kept 数量（272 个存活节点）：

| 产物 | 实际 kept | 跳过 | 产物 | 实际 kept | 跳过 |
| --- | ---: | ---: | --- | ---: | ---: |
| clash.yaml | 272 | 0 | clash-lite.yaml | 30 | 242 |
| clash-stable.yaml | 167 | 105 | clash-pure.yaml | 126 | 146 |
| clash-ai.yaml | 223 | 49 | clash-media.yaml | 25 | 247 |
| clash-asia.yaml | 16 | 256 | clash-fast.yaml | 136 | 136 |
| clash-asia-fast.yaml | 2 | 270 | proxies.json | 272 | 0 |
| surge.conf | 270 | 2 | surfboard.conf | 266 | 6 |
| quantumultx.conf | 265 | 7 | loon.conf | 272 | 0 |
| shadowrocket.conf | 271 | 1 | stash.yaml | 272 | 0 |
| egern.yaml | 267 | 5 | xray.json | 265 | 7 |
| uri.txt | 272 | 0 | v2ray.txt | 249 | 23 |
| shadowrocket.txt | 249 | 23 | singbox.json | 269 | 3 |

- 页面 Playwright（本地 `/tmp/np20-site`，1440px 与 390px）：全部 8 个视图切换 0 console/page error；订阅页 12 个计数槽与 `data.outputs.formats` 全部一致（Clash 272、AI 223、流媒体 25、v2ray/Shadowrocket 链接 249、stable 167、pure 126、lite 30、asia 16、fast 136、asia-fast 2、sing-box 269）；额外格式首行显示“当前 270 个节点（2 个不兼容节点已跳过）”；定制 Clash 生成成功（60 节点、19.4 KB）；页脚 v0.20.0；无横向溢出。

## 4. 已知边界与未验证项

- `REFRESH_WEBHOOK_URL` 生产仍未配置：只验证未配置跳过与本地模拟发送，不把“可选能力”说成已在线配置。
- 固定客户端转换格式仍会按协议支持跳过节点（01:45 本地重生成快照：singbox 3、surge 2、surfboard 6、quantumultx 7、egern 5、xray 7、shadowrocket 1，v2ray/shadowrocket.txt 23；09:53 线上新快照的跳过数见第 5 节），页面现在如实显示 kept/skipped，不隐藏差异。
- Worker 线上 `shadowrocket-txt` 已部署并实测；线上新快照验收见第 5 节。自定义域 `/assets/*` 实测浏览器缓存 14400s（`pages.dev` 回源为 60s），后续更新页面资源需带版本查询串或调整 Cloudflare 缓存规则。
- 页面 JS 仍为一个约 2500 行的脚本文件（依赖共享全局状态），本轮先完成 CSS/JS 外置与重复逻辑修正，不再为拆分而拆分引入跨文件全局耦合风险。
- Android 壳仍为 v0.14.0；原生 VPN/TUN、Web 管理后台、账户系统、第三方远程订阅组合仍不采纳。

## 5. 线上验收与三端同步

- **代码与刷新**：v0.20.0 代码提交 `c99dbff` 已推送 GitHub / Gitee / GitCode，push 触发 refresh run `52876955585`：2026-12-31 09:15→09:54 CST（约 39.6 分钟），`refresh` 与 `cloudflare` 两个 job 均 success；刷新 bot 提交 `51fac37`（`chore: refresh nodes 2026-12-31 09:54`），Cloudflare Pages 自动发布。
- **CI 门禁**：日志确认单测（44 个）通过、Worker 测试（5 个）通过、`selfcheck: OK 22/22 outputs | ...`、独立步骤 `Validate generated subscriptions` 输出 `selfcheck: OK 22/22 outputs validated` 并逐项打印 22 个计数；`Collect and probe nodes` 日志 `quality: checked=277 graded=277 avg_purity=63 mismatch=81 unlock=272/280 speed=270/280 upload=258/280 ssh22=62 dns=265 revived=80/80`、`strict latency: dropped 6 nodes with <2/3 valid samples`；webhook 未配置输出 `refresh webhook not configured; skip`。
- **新线上快照**：`v0.20.0` / `2026-12-31T09:53:57+08:00`；370/370 源成功、collected 198,019、alive 274、stable 179；quality checked 274 / graded 274 / avg_purity 63 / mismatch 81；speed 270（avg 2179 KB/s / max 8639）、upload 256（avg 888 / max 5871）、ssh22 60、dns 263（mismatch 58）、avg_loss 1%、revived 80。解锁：ChatGPT 263（full 254）、Claude 263、Gemini 240、YouTube 177、Netflix 261、Disney+ 252、Spotify 155、TikTok 65、Wikipedia 6、Bilibili 6。
- **真实产物校验**：`data.json["outputs"]` 为 schema 1，含全部 22 个固定产物：clash.yaml 274、clash-lite 30、clash-stable 179、clash-pure 139、clash-ai 229、clash-media 33、clash-asia 16、clash-fast 124、clash-asia-fast 7、surge 274、surfboard 270、quantumultx 267、loon 274、shadowrocket.conf 270、stash 274、egern 273、xray 266、uri 274、v2ray 252、shadowrocket.txt 252、singbox 273、proxies 274（每个 `count+skipped==total==alive`）。把线上 `data.json`、`index.html`、`assets/nodepulse.{css,js}` 与 22 个产物原样下载到 `/tmp/np20-live-site` 后执行 `python3 collector/selfcheck.py --site /tmp/np20-live-site` → `selfcheck: OK 22/22 outputs validated`。
- **Worker `/sub` 线上**：手动部署 `nodepulse-scheduler` 版本 `c3d4b47f-593f-4cb4-b247-46b2b944a2d5`；`/sub/formats` 返回 21 个文件和含 `shadowrocket-txt` 的 hint；`/sub?format=shadowrocket-txt` 200（`X-NodePulse-Format: shadowrocket-txt`、`X-NodePulse-File: shadowrocket.txt`，75,680 bytes）；`/sub?format=asia-fast` 200；`/sub?format=singbox` 200（127,240 bytes）。
- **线上 Playwright（`https://nodepulse.badhope.top`，1440px 与 390px）**：8 个视图切换 0 console/page error、0 个 >=400 资源请求；footer 与内嵌快照均 `v0.20.0`；12 个计数槽与线上 `data.outputs.formats` 完全一致；额外格式 Surge 首行显示“当前 274 个节点（0 个不兼容节点已跳过）”；定制 Clash 生成成功（60 节点、8 个地区、22.1 KB）；无横向溢出。截图：`/tmp/np20_shots/live_desktop_subscribe.png`、`/tmp/np20_shots/live_mobile_subscribe.png`。
- **缓存实测边界**：`site/_headers` 对 `/assets/*` 声明 60s+SWR，`pages.dev` 回源实测返回 `public, max-age=60, stale-while-revalidate=300`；自定义域 `nodepulse.badhope.top/assets/nodepulse.js` 经 Cloudflare 缓存后为 `max-age=14400`（Cloudflare 静态资源浏览器 TTL 继承），不影响本次首版外置资源加载，后续页面更新应使用带版本查询串或调整缓存规则。
- **三端同步**：代码 `c99dbff`、刷新 bot `51fac37` 与本轮文档提交推送后，GitHub / Gitee / GitCode 三端 main 一致。
