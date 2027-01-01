# NodePulse v0.23.0 计划收口与功能审计

- 日期：2026-12-31
- 版本：`v0.23.0`
- 代码提交：`a1de18c`（`feat: add local speed retest, source health diff and mobile bottom sheets; bump v0.23.0`）
- 刷新机器人提交：`dfa2938`（`chore: refresh nodes 2026-12-31 22:09`）
- 目标：清空总计划中尚未落入代码/验收的待办，补齐参考项目里仍标注“暂缓/下一批”的可落地能力，并以线上真实快照验收。

## 1. 审计结论

v0.22.0 之后的 `docs/PARITY-MASTER-PLAN.md` 勾选项已全部完成；逐篇复查参考审计文档和代码后，仍有 3 个“写了方向但没落地”的可落地缺口，以及 1 个文档收口项：

1. `free-clash-nodes` 的本机复测（文档标注“暂缓，需额外设计浏览器侧测速”）；
2. `free-clash-nodes` `status.json` 风格的源健康明细与跨轮失败对比（NodePulse 仅有当轮 ok/failed 计数）；
3. `metacubexd` / `FlClash` 相关的移动端弹窗交互收口（文档仍写“下一批 UI 审计”）；
4. `ClashMetaForAndroid` / `clash-verge-rev` / `v2rayN` / `subconverter` 等参考审计仍残留“初步”标题与“暂缓/下一批”待办措辞。

以上 4 项在本版全部完成并勾选为 NP-23-01..04；没有把“计划勾选”当作“无缺口”，同时保留明确不采纳边界（原生 VPN/TUN、账户后台、读取本地文件、GPL/AGPL 源码复制）。

## 2. 实现内容

### NP-23-01 本机网络复测

- 页面「IP 自检」新增「本机网络复测」面板：浏览器直接请求 Cloudflare 公开测速端点 `speed.cloudflare.com`（不经过 NodePulse 服务器）；
- 与采集机体检同口径：3 次小请求延迟/抖动（取中位数与极差）、1.5 MB 单连接下载、512 KB 单连接上传；下载用流式 reader 统计已收字节并在 12 秒超时前保留部分样本（≥64 KB 才计为成功）；
- 结果展示 4 张指标卡（下载 Mbps + MB/s、上传、延迟/抖动、Cloudflare colo）并与快照 `quality.avg_speed_kbps` / `avg_upload_kbps` 自动换算倍数，给出「高于 / 接近 / 低于采集机基线」结论；明确说明两边测速点不同且开代理时测到的是代理链路；
- 支持「复制复测结果」（复用 Android 桥 → Clipboard API → execCommand 兜底的 `copyText()`，含下载/上传/延迟/测速点/对照结论/时间）；
- 失败时提示可能被扩展/网络/代理拦截并可点击重试；请求序号防止重复点击竞态；`render()` 重新渲染时若已有结果会同步更新基线对照；旧快照无 `avg_speed_kbps` 时仍展示本机结果并提示无基线。

### NP-23-02 源健康摘要与跨轮对比

- `collector/snapshot.py` 新增 `build_source_health(source_infos, previous_sources)`，快照新增 `source_health`（schema 1）：
  - `total` / `ok` / `failed`、`web_total` / `web_ok`；
  - `compared` 表示是否存在上一轮快照源清单；`new_failed`（上一轮非失败、本轮失败，含新源失败）、`recovered`（上一轮失败、本轮正常）、`persistent_failed`（连续两轮失败）；
  - `failed_sources` 最多 50 条 `{name, error}` 错误摘要。
- `collector/collect.py` 将已读取的 `old_snapshot` 传入 `build_snapshot(..., old_snapshot=old_snapshot)`；旧调用不传该参数仍兼容（`compared=false`，不编造 diff）。
- 页面页脚新增 `#source-health` 摘要条：显示「源健康 N/N 正常」「网页源 N/N」「新增失败 / 恢复 / 持续失败」及失败源名称摘要；每个源标签按新增失败（加粗）、持续失败（虚线）、恢复（绿色）标注，悬停仍显示错误原因/最新文章/解析结果；总览「源健康」行同步展示对比数字；
- 旧快照没有 `source_health` 字段时由前端 `sourceHealthSummary()` 基于 `sources` 当轮实时兜底；`normalizeSnapshot()` 对 `sources` 做对象过滤，残缺快照不崩。

### NP-23-03 移动端底部面板与参考文档收口

- `@media (max-width: 620px)` 下 `dialog.check-dialog` 统一贴底、全宽、顶部圆角 20px、最大高度 88vh、正文区域适配 `env(safe-area-inset-bottom)`；覆盖节点详情、节点对比、订阅二维码 3 个弹窗；桌面布局不变；
- 清理 `docs/references/` 中所有“初步 / 下一批 / 后续 UI 批次 / 暂缓待办”措辞，改为已完成吸收与「不采用边界」；补齐 `metacubexd`、`FlClash`、`free-clash-nodes`、`fulltclash`、`subconverter` 等文档的当前状态与版本落点。

### NP-23-04 测试与文档

- 新增 `collector/tests/test_v023.py`（4 测试）：源健康计数与跨轮 diff、首轮无旧快照不编造 diff、`build_snapshot` 内嵌 `source_health` 且版本为 `v0.23.0`、旧调用不传 `old_snapshot` 兼容；collector 单测 66 → **70**。
- 六语言 README、`docs/REFERENCES-PARITY.md`、`docs/PARITY-MASTER-PLAN.md`、`docs/AUDIT-v0.23.0.md`、`CHANGELOG.md` 同步。

## 3. 本地验证（2026-12-31）

- `python3 -m unittest discover -s collector/tests -p 'test_*.py'`：**70 tests OK**；
- `/home/user/.local/bin/ruff check collector/`：**All checks passed**；
- `mypy --ignore-missing-imports collector/snapshot.py collector/collect.py`：**Success**（全量 mypy 唯一报错为环境未安装 `types-PySocks`，非本版引入）；
- `node --check site/assets/nodepulse-*.js`：8 个脚本全部通过；
- Worker 路由测试 `node --test ops/cloudflare-scheduler/src/index.test.mjs`：**5/5 pass**；
- `python3 collector/selfcheck.py`（仓库现有快照）：**OK 22/22 outputs validated**；
- 本地离线站（注入 `source_health` 的副本）Playwright 1440×1000 + 390×844：
  - 全 8 视图 0 console/page error、0 横向溢出；
  - 页脚源健康 `源健康 372/372 正常 / 网页源 17/17`；注入模拟对比数据后 `.source.recovered=1`、`.source.new-bad=1`、摘要同时显示「新增失败 1 / 恢复 1」；
  - 真实点击「测本机网络」成功生成 4 张指标卡与基线对照结论，复制按钮可得完整 `NodePulse 本机网络复测` 文本；
  - 390×844 节点详情弹窗底部贴齐视口（`y+height=844`、`width=390`）。

## 4. 线上验收（2026-12-31）

- refresh run `52973342727`（push `a1de18c` 自动触发）：**success**，总耗时 40m14s；refresh job 与 Cloudflare Pages deploy job 均成功，Deployment complete（`https://6dc9abdd.nodepulse.pages.dev`），bot 提交 `dfa2938`；
- CI 日志确认：`Ran 70 tests in 0.933s / OK`、`selfcheck: OK 22/22 outputs | clash.yaml=274 ... singbox.json=270 proxies.json=274`、独立门禁 `selfcheck: OK 22/22 outputs validated`；
- 线上快照 **v0.23.0 / `2026-12-31T22:09:16+08:00`**：372/372 源成功（17/17 网页源）、collected 201,024、alive 274、stable 183；
  - `source_health`: `compared=true, total=372, ok=372, failed=0, web_total=17, web_ok=17, new_failed=[], recovered=[], persistent_failed=[]`；
  - quality checked/graded 273、avg_purity 60、speed_checked 263（avg 2324 KB/s）、upload_checked 123（avg 986 KB/s）、ssh22 53/273、dns 267（mismatch 45）、avg_loss 1%、revived 79；
  - 解锁 ChatGPT 261（full 256）、Claude 262、Gemini 230、YouTube 155、Netflix 254、Disney+ 238、Spotify 137、TikTok 52、Wikipedia 4、Bilibili 2；
  - 22 个产物自检通过：clash 274、lite 30、stable 183、pure 134、ai 229、media 16、asia 11、fast 127、asia-fast 0（当轮无同时满足亚洲+≥1.5MB/s 的节点，合法空子集）、surge 274、surfboard 271、qx 263、loon 272、shadowrocket.conf 272、stash 272、egern 268、xray 269、uri 274、v2ray 249、shadowrocket.txt 249、singbox 270、proxies 274；
- 线上下载站点到本地复跑 `selfcheck.py`：**OK 22/22 outputs validated**；`/sub/formats` 返回 21 项，`/sub?format=shadowrocket-txt`、`asia-fast`、`singbox` 均 HTTP 200，缺失路径 HTTP 404；
- 线上 Playwright（1440×1000 + 390×844，真实线上快照，非 mock）：
  - 全部 8 视图 0 console error、0 page error、0 ≥400 请求、无横向溢出；页脚版本 `v0.23.0`，内嵌快照与 `/data.json` 一致；
  - 页脚源健康实际显示「源健康 372/372 正常 · 网页源 17/17 · 与上一轮一致」，总览事实行显示 `372 / 372 正常`；
  - 在线点击「测本机网络」成功完成（4 张指标卡，对照结论示例：`本机下载 3.1 Mbps（391 KB/s）… 本站采集机节点单连接均速 2.3 MB/s（263 个节点）… 低于采集机基线`），复制结果包含 `NodePulse 本机网络复测 / 下载： / 对比：`；
  - 390×844 节点详情弹窗贴底（`width=390`，`y=101.28`、`height=742.72`，底边=844），全视图无溢出；
  - 截图：`/tmp/np23_shots/live_desktop_speed.png`、`/tmp/np23_shots/live_mobile_sheet.png`。

## 5. 明确边界与未引入项

- 不引入本地报告文件上传/读取（本机复测直接在浏览器测速，保持静态站零权限、不读取用户文件）；
- 不引入 Web 管理后台、Telegram Bot、原生 VPN/TUN、账户/数据库；
- 不复制 GPL/AGPL 源码；Android WebView 壳已在收尾轮统一升到 v0.23.0 并随 v0.23.0 Release 重新构建（固定签名不变），Worker 路由未改；
- `clash-asia-fast.yaml` 当轮为 0 节点是严格「亚洲 + ≥1.5MB/s」口径下的合法结果，生成器仍输出完整配置并通过自检，不降低门槛伪造节点。

## 6. 收尾交付（2027-01-01）

- 六语言 README 重写为「重点 + 品牌 + 动态图 + 实拍截图」：顶部线上实拍 `docs/screenshots/demo.gif`（总览 → 节点 → 体检详情 → 体检页 → 订阅 → IP 自检），9 张 v0.23.0 线上新截图（`overview/nodes/node-detail/check/subscribe/ipcheck/download/mobile/mobile-node.webp`），删除旧 `regions.webp` 与全部旧图。
- Android 壳统一升至 v0.23.0（`versionCode 2300` / `versionName "0.23.0"`），站点 `ANDROID_SHELL_VERSION` 与安卓端 / FAQ 文案同步；tag `v0.23.0` 触发 Android workflow success，Release `v0.23.0` 为 Latest，APK 18,200 B、固定签名 `bc68c704...30d1`、SHA-256 `10ab0701e7c6d0e5a36d9bc1cacb9daacde7f0cca610fdcf0f0d7861716a75ab`；固定 latest 下载 URL 302 正常。
- 旧 Releases（v0.4.0 / v0.5.0 / v0.8.0 / v0.11.0 / v0.14.0）与旧 tags 全部删除，GitHub / Gitee / GitCode 三端仅保留 `v0.23.0`。
- GitHub description 更新为品牌 + 能力概述，topics 20 个（新增 `nodepulse`、`android-client`，保留核心协议 / 客户端关键词）。
- 最终 refresh run `53061354874` success（40m34s，refresh + cloudflare deploy success，bot `471aa29`），线上快照 `2027-01-01T09:00:11+08:00`：373/373 源（17/17 网页源）、collected 197,937、alive 275、stable 161、avg_purity 68、avg_speed 3686 KB/s、avg_upload 1251 KB/s、ssh22 69、dns 263、revived 80；线上 HTML 0 处 `v0.14.0`，页脚 / 内嵌快照 / 资源版本均 v0.23.0。
