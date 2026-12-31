# tindy2013/subconverter 与 lonelam/subconverter-rs 审计

- Commit：`a0d4eab`（subconverter）、`09160e6`（subconverter-rs），许可证均为 GPL-3.0
- 定位：老牌订阅格式转换服务及 Rust/WASM 重写版，支持 Clash / Quantumult / Loon / Surfboard / Surge / v2ray / mixed / auto 等目标格式和规则模板。

## 有价值的设计

- 覆盖大量客户端格式与规则模板（ACL4SSR 等），以及按 User-Agent 自动选择输出格式（auto）；
- 节点过滤/重命名/emoji 处理、配置模板复用。

## NodePulse 决策

- NodePulse 已有 MIT 许可的 submorph 0.1.2 引擎，本地/反向代理服务均不需要，v0.13.0 起已用其覆盖常用输出格式，v0.20.0 起固定订阅文件为 21 种（包含 Sub-Store/subconverter 支持的大部分常用格式）；
- 暂不引入 subconverter 服务端，避免额外部署与 GPL 集成复杂度；
- 规则模板分组已在 v0.16.0 以分流模板加入定制订阅（v0.21.0 扩到 6 种），v0.19.0 固定客户端格式也补齐 PROXY/AUTO/地区策略组与规则；

## 当前状态

已完成吸收（v0.13.0、v0.16.0、v0.20.0、v0.21.0、v0.23.0）：固定 21 种订阅文件、6 种分流模板、Worker `/sub` 按 UA 自动分发、12 种定制导出与 6 种规则模板均已落地并随生成后自检门禁校验。
