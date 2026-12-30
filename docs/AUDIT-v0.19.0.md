# NodePulse v0.19.0 对标与真实状态审计

> 审计日期：2026-12-31（CST）。目的：回答“计划书全部勾选后，产品是否真的和参考项目对等、线上订阅是否可用”。结论只以实际线上快照、生成产物、代码与参考仓为准，不以计划复选框为准。

## 1. 审计方法

- 取线上 `data.json`（2026-12-31T00:50:31+08:00，268 存活）、`proxies.json`、`revival-pool.json` 和全部 19 个固定订阅输出；
- 逐个解析 YAML/JSON/Base64、核对节点名与数量、策略组引用、规则引用、`/sub?format=` 19 个格式分发；
- 对照 `nodepulse-refs/` 的 13 个参考项目能力矩阵，复核文档中“已覆盖/不采用”的表述；
- 本地用同一份线上快照重新生成全部输出并验证修复，不修改探测数据。

## 2. 已证实并修复的缺陷

| 级别 | 问题 | 线上证据（修复前） | 修复 | 修复后验证 |
| --- | --- | --- | --- | --- |
| P0 | 固定订阅的 7 个配置类格式没有策略组/规则，导入后流量无法走代理 | `stash.yaml` 268 节点但 `proxy-groups: []`、`rules: []`；`egern.yaml` 266 节点但 `policy_groups: []`、`rules: []`；`surge.conf` / `surfboard.conf` / `loon.conf` / `shadowrocket.conf` 的 `[Proxy Group]` 为空且规则为 `FINAL,DIRECT`；`quantumultx.conf` 的 `[policy]` 为空且 `final, direct` | `collector/collect.py` 的 `write_submorph_subscription` 改为先构造完整 Clash 配置（`PROXY` 手动、`AUTO` 测速、各地区 url-test 分组、`DOMAIN-SUFFIX,cn,DIRECT` → `MATCH,PROXY`，不含 GeoIP 依赖）再交给 submorph 转换；Xray 同时获得 `AUTO` 负载均衡与直连/代理解析规则 | 线上同快照本地重生成：stash 268 节点/59 组/2 规则，egern 266 节点/59 组/2 规则；surge/surfboard/loon/shadowrocket 均有 `[Proxy Group]` 且 `FINAL,PROXY`；Quantumult X 有 `static=PROXY_…` 且 `final, PROXY_`；xray 262 outbounds、2 条路由规则、44 个 balancer；`uri.txt` 仍为 268 条纯链接。新增 `test_submorph_extra_formats_include_groups_and_rules` 覆盖全部 9 个目标 |
| P2 | 参考项目 `lemonnova/free-clash-nodes` 有 `asia-fast` 联合子集，NodePulse 只有 asia、fast 分开 | 能力矩阵缺少亚洲+高速交集 | 新增 `clash-asia-fast.yaml`（`: region_code ∈ HK/TW/JP/KR/SG/MO` 且 `speed_kbps ≥ 1500`）；接入 collector、refresh FILES/失败重放/摘要、`site/_headers`、Worker `/sub?format=asia-fast`（别名 `asiafast`）、订阅页卡片/计数/复制/二维码、README 六语言 | 当前 00:50 快照生成 2 个节点、3 个策略组、3 条规则；单测 `test_asia_fast_subset_is_intersection` |
| P2 | 能力矩阵与参考审计文档存在过期/自相矛盾表述 | “通知渠道不适用”但已有可选 Webhook；clash-speedtest 写“上传测速暂缓”但 v0.14 已做；fulltclash 写“SSH22 暂缓”但已做；free-clash-nodes / clash-verge-rev / subconverter 写规则模板“后续再加”但 v0.16 已做 | 更新 `docs/REFERENCES-PARITY.md` 与 6 篇参考审计文档；总计划不再用“计划勾完=产品完成”表述 | 文档逐条与代码/产物核对 |

## 3. 对照参考项目仍存在的差距 / 边界

- **固定格式协议跳过**：当前快照 `surfboard.conf` 4 个、`quantumultx.conf` 5 个、`shadowrocket.conf` 2 个、`egern.yaml` 2 个、`xray.json` 7 个、`singbox.json` 2 个节点因客户端不支持该协议被 submorph 跳过；生成日志已有 kept/skipped 明细，页面只在少数卡片显示动态数量。
- **真实第三方 Webhook 未线上实发**：`REFRESH_WEBHOOK_URL` 未配置，已验证未配置跳过与本地 mock HTTP 的 JSON/飞书请求，不等于外部机器人端到端验收。
- **Android 壳仍是 v0.14.0**：网页内容自动更新，壳本身未跟随 v0.19.0 升版本；本次未改 Android 工程。
- **明确不采纳**：Telegram Bot、Web 管理后台、用户账户/数据库、原生 VPN/TUN/分应用代理/桌面托盘/WebDAV、第三方转发订阅地址、GPL/AGPL 源码复制；无账户静态站不做云端订阅组合同步。

## 4. 下一步（已写入总计划队列）

- P2：新增生成后自检（校验全部固定订阅的策略组/规则、节点/链接数量、JSON/YAML 可解析），并作为 refresh 门禁运行；
- P2：把各固定格式真实 kept 数量写入快照并在订阅页动态展示，避免页面估算数量与实际跳过后的数量不一致。

## 4.1 线上验收补记（2026-12-31 01:46 CST）

- refresh run `52797256069` success（约 47.5 分钟，cloudflare job 自动部署成功），bot 提交 `71c39b4`；手动部署 `52797299738` success；Worker 与 Cache Rule 已同步更新；
- 快照 v0.19.0 / `2026-12-31T01:45:28+08:00`：370/370 源、collected 196,429、alive 272、stable 167、revived 78；线上 20 个固定订阅格式与 `/sub?format=asia-fast` 全部校验通过，桌面与 390px Playwright 0 报错、无横向溢出；
- 本次线上验收只覆盖当前快照与当前 Worker 版本，不等于长期运行无回归；NP-20 队列保留为下一步。

## 5. 结论

v0.19.0 修复了一个会直接导致固定订阅不可用的 P0 缺陷，并补齐亚洲高速联合子集；但“参考项目能力对标”不等于永久完成，仍需按总计划继续做生成后自检与展示一致性等 P2 项。
