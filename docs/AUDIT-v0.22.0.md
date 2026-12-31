# v0.22.0 全量 Bug 审计与依赖替换报告

审计日期：2026-12-31（Asia/Shanghai）  
审计基线：`main` `a08227a`（v0.21.1 文档提交，代码 `a46ef7d`）  
审计方式：对 collector 全部 Python 模块、站点 8 个前端模块、`index.html` / `404.html`、Cloudflare Worker、Android 壳与 GitHub Actions workflows 做静态扫描 + 手工通读；对可疑点写最小复现脚本确认；再把确认的问题修复、补回归测试，并用本地 Playwright（正常快照 + 残缺快照）复验。

## 1. 审计工具与基线结果

| 检查 | 结果 |
| --- | --- |
| `python3 -m compileall -q collector` | 通过 |
| `ruff check collector/` | 修复前有少量 lint（本版已清零，`All checks passed!`） |
| `mypy collector --ignore-missing-imports` | 修复前 25 个类型告警，修复后 `Success: no issues found in 16 source files` |
| `bandit -r collector -x collector/tests` | 无 High；sha1 去重指纹已改 sha256（B324 消除）；剩余为 `try/except pass`、绑定 127.0.0.1 等有意为之的 Low |
| `pytest collector/tests` 基线 | 49 通过；覆盖率 51%，`discover.py` / `discover_web.py` 为 0% |
| 前端 `node --check` + Worker `node --test` | 全部通过，Worker 5/5 |
| 站点快照 `collector/selfcheck.py --site site` | `OK 22/22 outputs validated` |

## 2. 已确认并修复的真实 Bug

### P0 / P1（会影响线上数据正确性或核心流程）

1. **地区识别漏判 + 误判（`collector/regions.py`）**
   - 旧 `detect_region()` 只遍历 `REGION_ORDER` 的 33 个常用地区：`Nigeria-01`、`Niger-01`、`Dominica`、`Dominican Republic`、`Papua New Guinea`、`Guinea` 全部返回 `XX / 其他`。
   - 拉丁别名纯子串匹配导致 `Indonesia` → `India`、`Dominican Republic` 因 `dominican` 含 `can` → `Canada`、`Usage` 因 `usa` → `US`。
   - 修复：纳入全部 CLDR 国家（排除 `ZZ/EU/UN/QO/XA/XB`），长词优先，拉丁别名按整词边界匹配，中文别名单独匹配；两字母码要求大写或后接 `-/_/空格+数字`；`UK → GB`、`HongKong → HK`；排除 `SS/WS` 协议缩写与 27 个歧义 ISO3（`AND/ARE/CAN/FIN/NOR/PER` 等）。2000 次调用约 0.05s。
2. **自由端口可能重复（`collector/probes.py`、`quality.py`）**
   - 连续调用 `free_port()` 可能把同一个临时端口发给 Mihomo 的监听端口与控制器端口，导致 Mihomo 启动失败。
   - 修复：新增 `free_ports(count)` 一次 bind 全部 socket 再统一关闭，`probe_nodes` / 出口国家复测 / 体检均一次分配 `len(batch)+2` 个端口。
3. **国内估算延迟漏算“3 次复测全失败”惩罚（`collector/quality.py`）**
   - `if delay_ok and ...` 使 `delay_ok=0` 为假，0/3 失败时没有 +35ms 稳定性惩罚；已改为 `delay_ok is not None and ...`，并补回归测试。
4. **历史回收池可能引入同端点重复节点（`collector/history.py`）**
   - 原去重用 `type|server|port`，同 `server:port` 不同协议的历史节点会被同时召回，形成重复端点。
   - 修复：新增 `_endpoint_of()`，在选取候选时按 `server:port` 去重，并把当前存活节点的端点预先计入。
5. **手写实现的直接替换（优先使用成熟库，不重复造轮子）**
   - `ip_api_batch` 删除手写 `urllib.request`，改用已依赖的 `requests.post`（保留原有 JSON 接口与失败熔断）。
   - `notify_webhook.py` 删除手写 `urllib.request`，改用 `requests.post`，并正确把 `HTTP >= 400` 判为失败（旧实现只看网络异常）。
   - `discover_web.root_domain` 删除手写后缀判断，改用 `tldextract>=5.1,<6`（内置 Public Suffix List 快照，`suffix_list_urls=()` 离线运行）；实测 `example.co.uk`、`example.com.cn`、`example.com.au` 正确，兼容 netloc/端口/用户信息/URL。
6. **前端在残缺/旧快照下崩溃（8 个模块整体加固）**
   - 旧 `data.json` 缺 `history`、`quality`、`q.grades`、`q.services` 等字段时，总览/体检/分布/趋势会抛 `TypeError`。
   - 修复：`nodepulse-core.js` 新增 `normalizeSnapshot()` 在启动和 `reloadData()` 时统一补齐/过滤 `nodes`、`history`、`sources`、`quality.{grades,services,unlock}`、`outputs.formats` 与数值字段；各模块仍保留局部空值保护（`nodes.js` / `node.js` / `overview.js` / `status.js` / `ip.js`）。

### P2（边界、一致性与体验）

7. **`normalize.py` 输入加固**：REALITY 公钥 / WireGuard key 使用严格 base64 解码（`altchars=b"-_", validate=True`）；`alterId` 负数 clamp 到 0；`server` 额外拒绝 `/ \ ? #` 与任意空白；去重指纹从 `sha1` 改为 `sha256`（消除 bandit B324）。
8. **`sources.resolve_web_source` 返回类型注解写反**：实际返回 `(sub_urls, article_urls, error)`，原注解写成了 `(list[str], str, list[str])`；`_HTTP_RETRY` 的 `status_forcelist` 补 429。
9. **`discover_web.py` 修复**：多处 `p.netloc` → `p.hostname`（避免端口/用户信息污染域名）；`endswith` 合并；未用变量清理；outbound/search 候选改为“关键词命中后再 `seen.add(root)`”，避免先把不相关站点标记为已见。
10. **`discover.py` 去掉模块级 `global`**：改用 `_throttle_last` dict。
11. **`selfcheck.py`**：本地资源引用正则同时支持单引号与双引号（原只匹配双引号），补单引号站点测试。
12. **`outputs.write_v2ray_subscription`**：桥接层未返回 `nodes` 元数据时按解码后的链接行数兜底计数，不再直接报 0。
13. **`submorph_client.py`**：处理 `stdin/stdout/stderr` 为 `None` 的极端情况，不再触发类型告警/ AttributeError。
14. **前端状态与交互 Bug**
    - `minutesAgo()` 对非法 `generated_unix` 返回 `null`（旧代码显示 `NaN` / 负数分钟）；`cnEstMs()` 缺失时返回 99999 避免排序把缺失值排到最前。
    - 场景切换清筛选遗漏 `minEst / minSpeed / activeUnlock / favOnly`，导致切换场景仍带着旧筛选项；已统一清理，并删除 `renderSceneBar` 里重复的 `addBtn` 死代码。
    - 节点卡片/场景卡片复制节点名直接调用 `navigator.clipboard.writeText`，Android WebView / 非安全上下文会失败；统一走 `copyText()`（Android 桥 → Clipboard API → `execCommand` 兜底），并返回 boolean；复制按钮失败时不再显示“已复制”。
    - 对比弹窗：旧逻辑只要本地存了 2 个节点，任何 hash 变化/切回节点页都会自动弹窗；现在 `nodesHash()` 不再自动携带 `cmp=`，只有显式分享链接 `#nodes?cmp=...` 才自动打开；关闭弹窗会从当前 hash 移除 `cmp` 并保留本地选择；离开节点视图自动关闭节点/对比弹窗；切换后旧本地 key 自动裁剪。
    - `updateFreshness` 修复“数据已 X 未更新”病句并加元素存在判断；`renderSources` / `outputCount` 容错；补 `clash-ai.yaml` / `clash-media.yaml` fallback 计数；footer 版本兜底从旧 `v0.21.0` 改为 `—`。
    - IP 自检：WebRTC 异步结果增加请求序号，避免旧请求晚到覆盖新一轮结果；IPv4 私网过滤补充 CGNAT `100.64.0.0/10`；无 `data.nodes` 时不再崩。
    - `loadQrLib` 失败时重置 Promise 以便重试；`openQr` 增加请求序号防止异步竞态；`cf-limit` 输入 clamp 1–500。
    - 多个详情/卡片/排行字段（`delay_samples`、`delay_est_cn_range`、`delay_jitter`、`avg_delay`）补齐空值保护；排行纯度条宽度 clamp 0–100；`renderCheck` 排序键兜底。

## 3. 新增回归测试

新增 `collector/tests/test_audit_v022.py`（17 个测试方法 / 32 subtests）覆盖：全部 CLDR 国家识别、易混词与 ISO3、两字母码别名、ip-api 请求、端口唯一性、0/3 失败惩罚、回收池端点去重、`root_domain` PSL、`normalize` 严格校验、Webhook 非 2xx、`selfcheck` 单引号资源检查。collector 测试总数 49 → **66**。

## 4. 本地验证

- `python3 -m unittest discover -s collector/tests` → **66 tests OK**；`pytest collector/tests -q` → 66 passed, 32 subtests passed。
- `python3 -m compileall -q collector` 通过；`ruff check collector/` 通过；`mypy collector --ignore-missing-imports --exclude collector/tests` 通过；`bandit` 无 High。
- 8 个前端 `node --check`、Worker `node --test` 5/5 通过；工作流两个 `pip install -r collector/requirements.txt` 均已包含新依赖 `tldextract`。
- `python3 collector/selfcheck.py --site site` → `OK 22/22 outputs validated`。
- 本地 Playwright（Chromium headless）：正常快照 8 视图切换、场景切换清筛选、节点详情打开/离开自动关闭、对比弹窗关闭后不再复开、分享链接 `#nodes?cmp=...` 自动打开、`reload` 刷新，0 console/page error；`{}` 与缺字段快照跑完全部 8 视图 0 报错。

## 5. 边界与说明

- 本次不新增外部服务/账号依赖；新增依赖仅 `tldextract`（Python 包，内置 PSL 快照，不联网更新）。
- 未引入参考项目里的 GPL/AGPL 代码；直接替换仅限已依赖的 `requests` 与 MIT 许可的 `tldextract`。
- 静态扫描仍保留的 bandit Low 项为显式 `try/except pass`（网络探测容错）、`0.0.0.0` 本地测试绑定、`random` 探测顺序打乱等有意设计，不构成线上漏洞。
- 全量刷新与线上验收结果见下一节。

## 6. 线上验收与三端同步

- **刷新与部署**：刷新前先取消被 cron 触发、仍在运行旧 v0.21.1 代码的 run `52913381885`；push 触发 refresh run [`52918949903`](https://github.com/badhope/nodepulse/actions/runs/52918949903) **success**（2026-12-31 14:51→15:32 CST，refresh job 39m40s + cloudflare job 20s）。刷新 bot 提交 `00b2312`（三端 main 同步）；Cloudflare Pages 自动部署成功。
- **CI 门禁**：日志确认 `Ran 66 tests in 0.889s / OK`、`singbox.json (265 nodes / 57 regions / skipped 3)`、`selfcheck: OK 22/22 outputs | ...`，独立门禁步骤 `selfcheck: OK 22/22 outputs validated`；Webhook 未配置按预期跳过。
- **线上快照**：`data.json` 版本 `v0.22.0` / `2026-12-31T15:31:15+08:00`；**372/372 源全部 ok（17/17 网页源）**、collected 202,650、alive 268、stable 159、history 48（本轮 new 109 / dropped 113）；quality checked/graded 268、avg_purity 58（A89/B33/C38/D108）、mismatch 73、avg_est_cn_ms 247；下载测速 266（avg 2,135 / max 10,427 KB/s）、上传 254（avg 929 KB/s）、SSH22 44/268、DNS 261（mismatch 39）、avg_loss 1%、历史召回 78。解锁：ChatGPT 262（full 258）、Claude 260、Gemini 237、YouTube 160、Netflix 259、Disney+ 247、Spotify 142、TikTok 56、Wikipedia 7、Bilibili 5。
- **线上产物真实计数**（`count + skipped == total == alive`）：clash 268、lite 30、stable 159、pure 122、ai 235、media 23、asia 14、fast 103、asia-fast 3、surge 268、surfboard 264、quantumultx 261、loon 268、shadowrocket.conf 267、stash 268、egern 265、xray 261、uri 268、v2ray 244、shadowrocket.txt 244、singbox 265、proxies 268。把线上 `data.json`、首页、9 个本地引用资源与 22 个产物下载到 `/tmp/np22-live-site` 后复跑 `collector/selfcheck.py` 仍为 `OK 22/22 outputs validated`。
- **线上页面与资源**：首页 8 个脚本 + 样式引用全部为 `assets/nodepulse-*.js?v=v0.22.0` / `assets/nodepulse.css?v=v0.22.0`，无旧 `nodepulse.js`；`Cache-Control: public, max-age=60, stale-while-revalidate=300`；页脚与内嵌快照均为 `v0.22.0`。
- **Worker / 404**：`/sub/formats` 返回 21 项；`/sub?format=shadowrocket-txt` 200（`shadowrocket.txt`，74,844 B）、`?format=asia-fast` 200（`clash-asia-fast.yaml`，2,189 B）、`?format=singbox` 200（`singbox.json`，116,469 B）；`/definitely-missing-np220` 返回 404 独立页面。
- **线上 Playwright（1440×1000 与 390×844，`ignore_https_errors=True`，带 `?ts=` 绕过 HTML 边缘缓存）**：8 视图全部切换，0 console/page error、0 个 >=400 请求、无横向溢出；桌面验证场景切换清空 `fav/estmax`、对比弹窗关闭后 `cmp=` 从 hash 移除且切视图返回不复开、节点详情离开视图自动关闭、`reload` 刷新、定制区 12 格式 / 6 模板且 alive 268；手机 390px 全 8 视图无报错/无溢出。截图：`/tmp/np22_shots/live_desktop_subscribe.png`、`/tmp/np22_shots/live_mobile_subscribe.png`。
- **三端同步**：代码 `51837eb`、刷新 bot `00b2312` 与本文档提交在 GitHub / Gitee / GitCode 的 `main` 对齐。
