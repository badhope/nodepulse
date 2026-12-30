# faceair/clash-speedtest 审计

- 仓库：https://github.com/faceair/clash-speedtest
- Commit：`f42a907`
- 许可证：GPL-3.0（只学习设计与行为，不复制代码）
- 定位：直接复用 Mihomo 核心的测速 CLI，支持 fast / download / full 三种模式与解锁检测。

## 主要能力

- 不额外启动 Mihomo 进程，通过嵌入 `github.com/metacubex/mihomo` 加载配置；支持 Proxies 与 Proxy Provider 的全部代理类型；
- 测速模式：fast 仅延迟、download 下载、full 下载+上传；单节点可并发多连接（`-concurrent`），支持流量/延迟/丢包/下载速率/上传速率；
- 解锁检测：`-unlock` 支持 netflix、youtube、disney、openai、claude、tiktok；`-unlock-require` 作为输出筛选/提前停止条件；
- 节点重命名模板：可用 `{{.OriginalName}}`、`{{.Flag}}`、`{{.Speed}}`、`{{.LatencyMs}}`、`{{.Unlock}}` 等占位符；
- 过滤：名称正则、关键词屏蔽、最大延迟、最大丢包、最低下载/上传速度、early-stop；
- 内置 DNS 配置复用 Mihomo 的 `config.ParseRawConfig`，支持 `nameserver-policy`、`hosts` 等。

## NodePulse 已吸收（v0.13.0）

- 实现单连接下载速度探测（Range 1.5MB 截断、6 秒超时，Google 主地址 + Cloudflare 备用地址），记录 `speed_kbps`，页面显示速度徽章并支持速度筛选/排序与「高速优先」场景；
- 解锁检测改用更稳的页面状态与跳转判断：Netflix 使用 title 请求不跟随重定向并解析地区路径，Disney+ 使用首页跳转/响应 Cookie 判断，ChatGPT/Claude 使用 trace 地区 + 封锁地区列表；
- 节点卡片显示紧凑解锁标签，弹窗显示每平台详情与地区，导出 AI/流媒体子集订阅。

## 不采用 / 暂缓

- 用 Go 嵌入核心替换现有 Python 采集器：当前 Actions 流程稳定且已用 Mihomo 二进制完成探测，重写成本高；
- 上传测速（full 模式）已在 v0.14.0 补齐（512KB 单连接）；TUI 界面、Gist/仓库上传不采用（由自动发布本站/GitHub 替代）；
- 源码为 GPL-3.0，不复制实现。
