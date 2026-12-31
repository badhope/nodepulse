# v0.21.1 线上回归修复审计

审计日期：2026-12-31（Asia/Shanghai）  
审计基线：v0.21.0 线上快照 `2026-12-31T11:03:45+08:00`（refresh run `52885188787` success，bot `816b6e2`）  
审计方法：在做 v0.21.0 线上验收时，把线上 `data.json.sources` 与 v0.20.0 逐项对比，发现源清单数量从 370 降至 353；继续按类别拆分后确认 17 个网页源全部消失，而 GitHub 源数量一致。按“计划勾完 ≠ 产品完成”“真实数据核对优先”的原则，立即定位、修复、补回归测试并重新刷新。

## 1. 真实回归与根因

- **现象**：v0.21.0 线上源清单只有 353 个 `raw.githubusercontent.com` 源，非 GitHub 源 0 个；v0.20.0 为 353 个 GitHub 源 + 17 个网页源（`sources_web.json` 8 个手工源 + `sources_web_auto.json` 9 个自动源）= 370 个，全部 `ok: true`。
- **根因**：NP-21-02 把 `collector/collect.py` 拆到 `collector/sources.py` 时，迁移了 `load_auto_sources()` 与 `load_web_sources()` 定义，也保留了顶层 `SOURCES += load_auto_sources()`，但漏掉了紧随其后的顶层语句 `SOURCES += load_web_sources()`。因此 `collect.py` 采集时遍历的 `SOURCES` 只有内置 + GitHub 自动源，`sources_web*.json` 虽在仓库内且解析函数正常，却从未进入源目录。
- **影响**：v0.21.0 快照缺少 17 个网页源贡献的节点（不是这些站点失效）；`discover_web.py` 的 `known_roots` 也因 `C.SOURCES` 无 `_web` 条目而失去一部分已知站点去重依据。
- **为什么旧测试没发现**：原 44 个单测 + v0.21 新增的 2 个模块门面测试只检查函数/常量是否存在与身份一致，没有断言 `SOURCES` 必须包含网页源。属于“拆分保函数、未保顶层副作用”的盲区。

## 2. 修复内容

1. **恢复顶层合并（`collector/sources.py`）**：`load_web_sources()` 定义之后补回 `SOURCES += load_web_sources()`（带注释说明必须位于函数定义之后）。修复后本地 `SOURCES` 共 **372** 个：290 内置 + 65 自动 GitHub 源 + 17 网页源，URL 全部唯一；`load_web_sources()` 对 `SOURCES` 的 `_web: True` 标记恢复，`discover_web.py` 的 `known_roots` 与旧行为一致。
2. **补回归测试（`collector/tests/test_modules.py`）**：新增 `test_web_sources_are_merged_into_sources_catalog`，断言合并目录无重复 URL、`_web` 条目不少于 10 个、`sources_web.json` 与 `sources_web_auto.json` 中每个 URL 都出现在 `SOURCES`、包含已知 `web/nodetoolbox.net`。测试数 48 → **49**。
3. **补齐 404 页面（`site/404.html`）**：v0.21.0 验收发现 Cloudflare Pages 对不存在路径（例如已删除的旧 `/assets/nodepulse.js`）默认回退 `index.html` 并返回 200；新增独立 404 页面，缺失资源/失效路径返回真正的 404 页面，不再把 HTML 当作 JS 返回；页面无外部资源、移动端自适应、提供返回首页入口。
4. **版本**：`collector/version.py` → `v0.21.1`；`CHANGELOG.md` 新增 v0.21.1；v0.21.0 的审计文档、总计划与能力矩阵同步补记该回归及修复指向。

## 3. 本地验证

- 单测：`python3 -m unittest discover -s collector/tests` → **49 个全部通过**（新增网页源合并回归用例）。
- 静态检查：`python3 -m ruff check collector/` → `All checks passed!`。
- 源目录核对：`len(sources.SOURCES) == 372`，其中 `_web` 17 个，URL 去重后 372 个；包含 `web/v2rayfree.cc`、`web/nodetoolbox.net` 等；`collect.py --help` 正常。
- 仓库快照自检：`python3 collector/selfcheck.py --site site` → `OK 22/22 outputs validated`（此时 `site/` 仍为 v0.21.0 快照，待本次刷新覆盖）。
- 正式刷新前的历史对比已确认：v0.21.0 的 `sources_web.json` / `sources_web_auto.json` 均未改动，故障纯属代码拆分遗漏。

## 4. 边界

- 本次为最小修复发版，不改变任何节点清洗/探测/体检/输出逻辑；v0.21.0 的 8 模块页面、资源版本化、缓存规则、12 定制格式/6 规则模板全部沿用。
- `site/404.html` 只影响 Pages 对不存在路径的响应；站点使用 hash 路由（`/#overview` 等），正常页面不受影响。
- 新增源数量以刷新后快照为准（自动发现持续追加，`sources_auto.json` 当前 65 条、内置 290 条、网页 17 条）。

## 5. 线上验收与三端同步

- **刷新与部署**：refresh run [`52892509500`](https://github.com/badhope/nodepulse/actions/runs/52892509500) **success**（2026-12-31 11:15→12:00 CST，refresh job 43m15s，cloudflare job 21s）；刷新 bot 提交 `59e1c67`；Cloudflare Pages 自动部署 `461e6290`（`Uploaded 26 files (21 already uploaded)`），自定义域生效。刷前已取消被本次 push 抢先的旧代码 cron run `52886977584`，避免它用 v0.21.0 代码提交快照。
- **CI 门禁**：日志确认 `singbox.json (262 nodes / 55 regions / skipped 1)`、`selfcheck: OK 22/22 outputs | clash.yaml=263 ...`、独立门禁步骤 `selfcheck: OK 22/22 outputs validated`；Webhook 未配置仍按预期跳过。
- **线上快照**：`data.json` 版本 `v0.21.1` / `2026-12-31T11:59:49+08:00`；**372/372 源全部 ok**（290 内置 + 65 自动 GitHub + **17 网页源全部恢复**，`non-raw 17 / ok 17`：`web/v2rayfree.cc`、`web/leidahub`、`web/xrayvip`、`web/freenodesub`、`web/freeclashnode`、`web/clashnode`、`web/v2rayfree.net`、`web/clashnodes.com`、`web/nodetoolbox.net`、`web/clashsuburl.com`、`web/nodeclash.com`、`web/clashnode.cc`、`web/freeclash.cc`、`web/nodefree.cc`、`web/freev2ray.net`、`web/v2rayfree.org`、`web/clashfree.cc`）；collected 200,986、alive 263、stable 174、history 48（上一轮 new 89 / dropped 100）。quality checked/graded 262、avg_purity 67（A125/B23/C43/D71）、mismatch 83、avg_est_cn_ms 232；下载测速 255（avg 2630 / max 11114 KB/s）、上传 244（avg 926 / max 7836 KB/s）、SSH22 64/262、DNS 255（mismatch 73）、avg_loss 1%、历史召回 78。解锁：ChatGPT 251（full 244 / partial 7）、Claude 247、Gemini 221、YouTube 179、Netflix 246、Disney+ 231、Spotify 148、TikTok 61、Wikipedia 15、Bilibili 6。
- **线上产物真实计数**（每项 `count + skipped == total == alive`）：clash 263、lite 30、stable 174、pure 148、ai 213、media 37、asia 30、fast 125、asia-fast 10、surge 262、surfboard 260、quantumultx 257、loon 263、shadowrocket.conf 262、stash 263、egern 261、xray 258、uri 263、v2ray 246、shadowrocket.txt 246、singbox 262、proxies 263。把线上 `data.json`、首页 HTML、9 个本地引用资源与 22 个产物下载到 `/tmp/np211-live-site` 后复跑 `collector/selfcheck.py` 仍为 `selfcheck: OK 22/22 outputs validated`。
- **线上页面与资源**：首页 8 个脚本引用均为 `assets/nodepulse-*.js?v=v0.21.1`、样式 `nodepulse.css?v=v0.21.1`、页脚 `NodePulse · v0.21.1`，0 处引用旧 `assets/nodepulse.js`；两份域名 `data.json` 均 v0.21.1。`/assets/nodepulse-core.js?v=v0.21.1` 与 `/assets/nodepulse.css?v=v0.21.1` 返回 `cache-control: public, max-age=60, stale-while-revalidate=300`，自定义域二次请求 `cf-cache-status: HIT`。
- **404 验证**：`/definitely-missing-np211` 返回 **404** 且正文为独立 `site/404.html`（标题“页面不存在 · NodePulse 节点脉搏”、含“返回 NodePulse 首页”）；旧 `/assets/nodepulse.js?cb=np211` 返回 **404** `text/html`（修复前是回退 `index.html` 200/旧 JS）；不再把 HTML 当 JS 返回。旧路径无查询串在自定义域边缘可能仍短时返回历史缓存副本（页面已不引用，HTML 60s+SWR 自然过期）；已再次向 zone 提交旧 URL 的 `purge_cache`。
- **Worker `/sub` 未回归**：`/sub/formats` 返回 21 项；`/sub?format=shadowrocket-txt` 200（`shadowrocket-txt` / `shadowrocket.txt`，74,784 B）、`/sub?format=asia-fast` 200（`clash-asia-fast.yaml`，4,449 B）、`/sub?format=singbox` 200（`singbox.json`，123,449 B）；Worker 本轮未改，版本仍为 `c3d4b47f-593f-4cb4-b247-46b2b944a2d5`。
- **线上 Playwright（1440×1000 与 390×844，`ignore_https_errors=True`，带 `?ts=` 绕过 HTML 边缘缓存）**：8 视图全部切换，0 console/page error、0 个 >=400 请求、无横向溢出；页脚与内嵌快照均 v0.21.1；12 个固定计数槽与 `outputs.formats` 完全一致；额外格式首行“当前 263 个节点”；定制区 12 格式 / 6 规则模板，默认 Clash 生成 60 节点/8 地区/23.6 KB（23,881 字符），`v2ray` + `media-only` 生成 60 节点/8 地区/18.5 KB（18,901 字符），状态“生成完成（v2ray / Shadowrocket 分享链接），可下载 .txt 或复制全文。”，预览无 `# NodePulse` 注释头，下载按钮“下载 .txt”。
- **截图**：线上桌面 `/tmp/np21_shots/live_desktop_subscribe.png`、手机 `/tmp/np21_shots/live_mobile_subscribe.png`、桌面定制 v2ray `/tmp/np21_shots/live_desktop_custom_v2ray.png`（均为 v0.21.1 刷新后截图）。
- **三端同步**：代码 `a46ef7d`、刷新 bot `59e1c67` 与本轮文档提交在 GitHub / Gitee / GitCode 的 `main` 对齐；docs-only 提交不触发 refresh。
