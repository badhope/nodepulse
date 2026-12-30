# 2dust/v2rayN 审计（初步）

- Commit：`565b03d`，许可证 GPL-3.0
- 定位：Windows / Linux / macOS 多协议桌面客户端，支持 Xray、sing-box 等内核。

## 有价值的设计

- 多协议订阅导入、分组管理与批量测速/延迟排序；
- 分享链接、二维码、订阅地址多入口；多内核切换。
- 文档与下载页结构清晰。

## NodePulse 决策

- NodePulse 继续提供 `v2ray.txt` / `shadowrocket.txt` Base64 与 `uri.txt` 明文链接；订阅分组在 Clash/Stash/Egern 等配置中输出，订阅与单节点二维码已在 v0.15.0/v0.16.0 落地；
- GPL-3.0，不复制代码。
