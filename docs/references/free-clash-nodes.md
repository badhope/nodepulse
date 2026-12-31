# lemonnova/free-clash-nodes 审计

- 仓库：https://github.com/lemonnova/free-clash-nodes
- Commit：`9b30aa6`
- 许可证：仓库根目录未发现 LICENSE 文件（只参考公开行为与数据格式，不复制代码）
- 定位：每日自动抓取公开代理并实测筛选的免费 Clash 节点池。

## 主要能力

- 每轮输出 `alive.json`：节点名、地区、类型、`google_ok`/`google_ms`、`mbps`、`mbps_each_round`（3 轮采样）、`connection_successes/attempts`（5 次连接）、`https_ms`、`source` 来源列表、`tested_at`；
- `report.json` / `status.json`：sources 明细（etag、bytes、parsed、sha256）、stats、budget_bytes_used、measurement_status、last_success、excluded_by_region、google_recheck、quality；
- 订阅：`clash.yaml`、`sub/auto.yaml`（跨区自动择优）、`sub/asia.yaml`、`sub/asia-fast.yaml`、`sub/nodes.yaml`、`nodes.b64`、`nodes.txt`、`shadowrocket.yaml`、`shadowrocket.b64`、`shadowrocket.conf`、`v2rayn.b64`、`v2rayn-asia.b64`；
- 内置分流规则 `rules/China.list`、`OpenAI.list`、`Telegram.list`、`YouTube.list` 与 manifest；
- 页面含「本机复测」：浏览器选择报告文件对比本地网络与发布端结果。

## NodePulse 已吸收（v0.13.0 起）

- 多客户端格式：新增 `surge.conf`、`surfboard.conf`、`quantumultx.conf`、`loon.conf`、`shadowrocket.conf`、`stash.yaml`、`egern.yaml`、`xray.json`、`uri.txt`、`shadowrocket.txt`；
- 节点速度字段与展示（`speed_kbps`、页面速度徽章、速度排序/筛选、速度场景）；
- 新增 AI / 流媒体场景子集订阅，方便直接导入客户端；
- 体检与节点卡片继续保持比参考仓更多的字段（延迟 3 次样本、纯净度、12 项服务连通、10 项解锁、48 轮历史）；
- **本机网络复测（v0.23.0）**：IP 自检页新增浏览器直连 Cloudflare speed 公开端点的本机复测（3 次小请求延迟/抖动、1.5MB 单连接下载、512KB 上传），与采集机同口径并自动对照本站节点平均测速，可复制结果；
- **源健康跨轮对比（v0.23.0）**：快照新增 `source_health`（正常/失败/网页源统计、新增失败/恢复/持续失败名单与错误摘要），页脚与总览展示并在失败源标签上标注新增/持续失败、恢复状态。

## 不采用边界

- 本机复测报告流程已于 v0.23.0 以浏览器直连公开测速端点的轻量形式落地（不导入本地报告文件；不读取用户文件，保持静态站零权限）；
- 自定义规则文件已以分流规则模板 + 完整策略组输出落地（v0.16.0，v0.21.0 扩到 6 种模板）；亚洲高速联合子集 `clash-asia-fast.yaml` 于 v0.19.0 补齐；第三方备用转发地址不引入；
- 无 LICENSE，不复制代码。
