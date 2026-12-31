# 开源参考项目审计

这里记录 NodePulse 对标学习过的开源项目：克隆的 commit、许可证、核心设计、吸收进 NodePulse 的内容，以及明确不采用的部分。

原则：

- 参考仓只浅克隆到仓库外的 `nodepulse-refs/`，不提交进公开仓库；
- GPL / AGPL 项目只学习功能设计、接口行为与交互，不复制源码到 MIT 的 NodePulse；
- 每轮改动以 NodePulse 的定位为准：纯 GitHub Actions + Cloudflare Pages/Worker，轻量、无账户系统、国内访问优先。

完整能力覆盖矩阵见 [../REFERENCES-PARITY.md](../REFERENCES-PARITY.md)。

| 项目 | Commit | 许可证 | 审计状态 | 文档 |
| --- | --- | --- | --- | --- |
| `beck-8/subs-check` | `910c90d` | GPL-3.0 | 已完成（v0.13.0） | [subs-check.md](subs-check.md) |
| `faceair/clash-speedtest` | `f42a907` | GPL-3.0 | 已完成（v0.13.0） | [clash-speedtest.md](clash-speedtest.md) |
| `AirportR/fulltclash` | `7917069` | BSD-2-Clause | 已完成（v0.13.0） | [fulltclash.md](fulltclash.md) |
| `sub-store-org/Sub-Store` | `ab7afad` | AGPL-3.0 | 已完成（v0.16.0） | [Sub-Store.md](Sub-Store.md) |
| `realchendahuang/sub-store-cloudflare` | `3ca370f` | AGPL-3.0 | 已完成（v0.16.0） | [sub-store-cloudflare.md](sub-store-cloudflare.md) |
| `lemonnova/free-clash-nodes` | `9b30aa6` | 无 LICENSE 文件 | 已完成（v0.13.0，v0.23.0 补本机复测/源健康） | [free-clash-nodes.md](free-clash-nodes.md) |
| `MetaCubeX/metacubexd` | `6239a89` | MIT | 已完成（v0.16.0，v0.23.0 UI 收口） | [metacubexd.md](metacubexd.md) |
| `MetaCubeX/ClashMetaForAndroid` | `1ab81ff` | GPL-3.0 | 已完成（v0.16.0） | [ClashMetaForAndroid.md](ClashMetaForAndroid.md) |
| `concord-net/FlClash` | `3bd22c4` | GPL-3.0 | 已完成（v0.16.0，v0.23.0 移动端面板） | [FlClash.md](FlClash.md) |
| `clash-verge-rev/clash-verge-rev` | `7513f34` | GPL-3.0 | 已完成（v0.16.0） | [clash-verge-rev.md](clash-verge-rev.md) |
| `2dust/v2rayN` | `565b03d` | GPL-3.0 | 已完成（v0.16.0） | [v2rayN.md](v2rayN.md) |
| `tindy2013/subconverter` | `a0d4eab` | GPL-3.0 | 已完成（v0.16.0） | [subconverter.md](subconverter.md) |
| `lonelam/subconverter-rs` | `09160e6` | GPL-3.0 | 已完成（v0.16.0） | [subconverter.md](subconverter.md) |
