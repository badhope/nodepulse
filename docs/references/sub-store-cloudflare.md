# realchendahuang/sub-store-cloudflare 审计

- 仓库：https://github.com/realchendahuang/sub-store-cloudflare
- Commit：`3ca370f`
- 许可证：AGPL-3.0（只学习架构与交互设计，不复制代码）
- 定位：把 Sub-Store 核心能力放到 Cloudflare Workers + Static Assets + D1 的免费版方案。

## 主要能力

- 远程订阅、本地节点、组合订阅、自定义模板；
- 区域/类型/正则过滤、重命名、删除、去重、排序、域名解析、旗帜处理；
- 构建时 JS Filter / Operator（不使用运行时 eval）；
- 输出 Mihomo/Stash/Surge/Surfboard/Loon/Egern/Shadowrocket/QX/sing-box/v2ray/URI/JSON；
- 一次性节点/订阅转换和规则转换工具；
- 独立限时、可撤销、可限制格式的下载授权；配置回收站（最多 50 条）；备份恢复；元数据透传与 Workers Cache API 缓存、失败回退；节点地区/ASN 查询。

## NodePulse 已吸收（v0.13.0）

- 多格式输出覆盖：通过 NodePulse 现有 submorph 引擎新增 9 种格式订阅；
- 继续沿用并扩大 Cloudflare 边缘缓存（HTML + 公共 JSON/YAML/conf/txt 60s 缓存），新增格式同样走边缘缓存；
- 结构上保持无 D1、无登录、无后台管理的静态站 + 单一 Worker 调度器，避免引入订阅数据持久化面。

## 不采用 / 暂缓

- D1 数据库、管理页面、Token 授权下载、回收站、备份恢复、脚本插件系统：需要账户和服务端状态，与 NodePulse 定位冲突；
- Cloudflare Workers Cache API 自建缓存层：现有 Cache Rule 已实现边缘缓存，无需增加 Worker 代理；
- AGPL-3.0 代码不复制。
