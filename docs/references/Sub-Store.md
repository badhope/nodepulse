# sub-store-org/Sub-Store 审计

- 仓库：https://github.com/sub-store-org/Sub-Store
- Commit：`ab7afad`
- 许可证：AGPL-3.0（只学习功能设计与规则语义，不复制代码）
- 定位：多平台代理订阅管理工具，支持海量输入格式与 14+ 输出平台。

## 主要能力

- 输入：URI、Clash/Mihomo、Surge、Loon、QX、Stash 等 50+ 格式；
- 输出：Clash/Mihomo、Stash、Surge、Surfboard、Loon、Egern、Shadowrocket、Quantumult X、sing-box、v2ray、URI、JSON；
- 过滤：正则包含/排除、地区、类型、无用节点过滤、脚本过滤；
- 操作符：设置属性、国旗、排序、正则改名/删除、域名解析、脚本 operator；
- 多订阅合并为组合订阅、云端同步、分享链接。

## NodePulse 已吸收（v0.13.0）

- 定制订阅新增「包含关键词 / 排除关键词」过滤与平台解锁筛选，保留原有地区/协议/连存/纯净度门槛；
- 借助仓库内置的 submorph 0.1.2 引擎新增 Surge、Surfboard、Quantumult X、Loon、Shadowrocket、Stash、Egern、Xray JSON、URI 明文共 9 种输出格式，加上现有 Clash/Mihomo/sing-box/v2ray/JSON，输出覆盖超过原参考项目；
- 订阅页新增「更多客户端格式」面板，固定地址 + 一键复制/下载。

## 暂缓 / 不采用

- 运行时 JavaScript Filter/Operator、云端同步、分享站和脚本市场：NodePulse 无后端账户系统，且轻量优先；
- 已落地：名称包含/排除支持正则模式、JS 过滤表达式（v0.18.0）；跨订阅云端组合/正则改名不引入（无账户静态站边界）；
- 源码为 AGPL-3.0，不复制实现。

- v0.21.0：定制导出补齐 v2ray / Shadowrocket Base64 分享链接（共 12 种客户端格式），分流规则模板扩到 6 种（新增仅流媒体 / 仅社交通信），并修正 URI/Base64 导出不再被注释头破坏。
