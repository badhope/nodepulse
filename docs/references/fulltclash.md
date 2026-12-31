# AirportR/fulltclash 审计

- 仓库：https://github.com/AirportR/fulltclash
- Commit：`7917069`
- 许可证：BSD-2-Clause（可复用，但本次仍是独立实现）
- 定位：基于 Mihomo 的 Telegram 节点质量检测机器人，项目已停止维护。

## 主要能力

- 检测项：Netflix、YouTube Premium、Disney+、Bilibili 解锁、OpenAI、IP 风险、Wikipedia 编辑权限、Claude、DNS 区域检测、SSH 22 端口、Spotify、TikTok；
- HTTP 延迟、链路拓扑（入口/出口）、下行测速；
- asyncio 异步探测、订阅管理、结果绘图、规则系统、插件扩展。

## NodePulse 已吸收（v0.13.0 起）

- 新增 Wikipedia 编辑权限检测（可编辑 / 只读）并加入解锁面板与卡片标签；
- 新增 Bilibili 解锁检测（台湾 / 港澳台 / 不可用），使用公开 PGC 接口的 message 字段判定；
- 将「服务连通」的布尔结果升级为「平台实际解锁 + 地区」结构，同时在体检页保留原 12 项连通数据兼容。

## 不采用边界

- SSH 22 端口检测已在 v0.14.0 补齐（穿过节点探测 22 端口）；Telegram 机器人、绘图面板不采用；
- DNS 区域检测已在 v0.14.0 以 EDNS 回显落地（每节点 1 次独立查询，失败静默，不进 ip-api 重试队列），v0.20.0 起进入固定订阅自检与节点详情/筛选；
- 链路拓扑、Telegram Bot、结果绘图：与静态站定位无关；
- `bilibili` / `wikipedia` 接口可能随上游变化，已做失败静默处理，不会影响节点存活判定。
