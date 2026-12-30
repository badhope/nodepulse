# clash-verge-rev/clash-verge-rev 审计（初步）

- Commit：`7513f34`，许可证 GPL-3.0
- 定位：Rust + Tauri 2 桌面客户端，内置 Mihomo 内核。

## 有价值的设计

- 配置文件管理增强：Merge 与 Script 组合、配置语法提示；
- 可视化节点/规则编辑、系统代理与 TUN 模式、主题颜色自定义、CSS Injection；
- WebDAV 配置备份与同步，清晰的新手引导。

## NodePulse 决策

- 订阅导入、规则/节点编辑和桌面托盘/TUN 不属于 NodePulse 静态站范围；
- 借鉴其配置模板与导入引导文案结构，v0.16.0 已给定制订阅增加 4 种分流规则模板、重命名与 JS 过滤覆写；v0.19.0 固定格式也补齐策略组与规则；
- GPL-3.0，不复制代码。
