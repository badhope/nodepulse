# beck-8/subs-check 审计

- 仓库：https://github.com/beck-8/subs-check
- Commit：`910c90d`
- 许可证：GPL-3.0（只学习设计与行为，不复制代码）
- 定位：单二进制订阅检测/转换工具，内嵌 Web 控制面板和 Sub-Store。

## 主要能力

- 订阅合并、节点去重、存活检测、下载测速、流媒体解锁、节点重命名、任意格式订阅转换；
- 支持 `config.yaml` 配置过滤正则、并发数、测速地址、历史节点保留（`keep-days`）、自定义 DNS、IPv6、通知渠道（Apprise）；
- 平台探测：OpenAI（cookies + iOS client 双通过区分 GPT⁺ / GPT）、Netflix（Fast.com + title 探测区分全解锁/仅自制剧/封禁）、Disney+、YouTube Premium、Gemini、Claude、Spotify、TikTok、IP 风险；
- 历史节点保存：保留最近 N 天可用节点，下次重新参与检测（过期的历史文件自动清理）。

## NodePulse 已吸收（v0.13.0）

- 平台解锁检测升级为实际访问判定，记录每平台 `level` 与 `region`，区分 ChatGPT 全解锁/仅 Web、Netflix 全解锁/仅自制剧；
- 新增单连接下载测速（1.5MB 截断，写入 `speed_kbps`），页面展示并支持按速度筛选/排序；
- 新增 AI 全通 / 流媒体全通子集订阅 `clash-ai.yaml`、`clash-media.yaml`；
- 质量汇总新增 `quality.unlock` 各平台可用/全解锁/部分解锁计数，页面新增「平台解锁检测」面板与解锁筛选；
- 节点卡片/弹窗展示解锁标签与详情；场景「AI 全通」「看流媒体」升级为按解锁结果判断（旧快照自动回退服务连通）。

## 不采用 / 暂缓

- Go 单二进制与内嵌 Web 管理后台：NodePulse 坚持无账户系统的静态站 + GitHub Actions；
- Apprise 100+ 通知渠道、Gist/WebDAV/S3/R2 多种保存后端：当前发布链路是 Cloudflare Pages，不需要额外保存层；
- 源码为 GPL-3.0，不复制任何实现代码。

## v0.17.0 补齐

- `keep-days` 历史候选重新入队已按轮次实现：`site/revival-pool.json` 跨轮保存掉线候选，`missing_rounds` 最多保留 6 轮，每轮最多召回 80 个（池上限 240）重新走完整严格体检，存活才回归列表。

## v0.18.0 补齐

- `shuffle-test-order`：`shuffle_probe_order(proxies, seed)` 在探测前按 seed 打乱候选顺序，`--probe-seed` 默认按当前 CST 小时派生并在日志输出 seed；最终输出仍按严格延迟排序。
- 可选通知 Webhook：`collector/notify_webhook.py` 在 refresh 提交同步后发送摘要；`REFRESH_WEBHOOK_URL` 未配置时跳过，支持通用 JSON / 飞书 / Discord，失败不阻断刷新。Apprise 100+ 渠道仍不引入。
