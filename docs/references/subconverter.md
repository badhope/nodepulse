# tindy2013/subconverter 与 lonelam/subconverter-rs 审计（初步）

- Commit：`a0d4eab`（subconverter）、`09160e6`（subconverter-rs），许可证均为 GPL-3.0
- 定位：老牌订阅格式转换服务及 Rust/WASM 重写版，支持 Clash / Quantumult / Loon / Surfboard / Surge / v2ray / mixed / auto 等目标格式和规则模板。

## 有价值的设计

- 覆盖大量客户端格式与规则模板（ACL4SSR 等），以及按 User-Agent 自动选择输出格式（auto）；
- 节点过滤/重命名/emoji 处理、配置模板复用。

## NodePulse 决策

- NodePulse 已有 MIT 许可的 submorph 0.1.2 引擎，本地/反向代理服务均不需要，v0.13.0 已用其覆盖 19 种输出格式（包含 Sub-Store/subconverter 支持的大部分常用格式）；
- 暂不引入 subconverter 服务端，避免额外部署与 GPL 集成复杂度；
- 后续可借鉴规则模板分组（AI/流媒体/国内直连），以配置模板方式加到定制订阅中。
