# MetaCubeX/ClashMetaForAndroid 审计

- Commit：`1ab81ff`，许可证 GPL-3.0
- 定位：基于 Mihomo 核心的 Android 图形客户端，支持 Android 5.0+，使用原生 VPNService 接管流量。

## 有价值的设计

- 原生 Android 客户端完整的 Profile 管理、订阅导入、规则/代理组编辑与 VPN 服务生命周期；
- 与 Mihomo 核心同仓协作，错误提示、覆盖/覆写（override）和版本兼容处理较成熟；
- 多 ABI 构建与 F-Droid 发布流程。

## NodePulse 决策

- NodePulse 的安卓端定位是轻量 WebView 入口，不内置代理核心、不申请 VPN 权限；明确不替换成原生 VPN 客户端（定位是轻量 WebView 入口）；
- 可借鉴：订阅更新/导入失败时的明确提示、版本兼容提示、重试路径；当前壳已具备断网重试、JS 桥下载、固定签名升级提示；
- GPL-3.0，不复制代码。
