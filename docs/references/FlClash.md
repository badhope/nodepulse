# concord-net/FlClash 审计

- Commit：`3bd22c4`，许可证 GPL-3.0（仓库由原 `chen08209/FlClash` 迁移而来）
- 定位：Flutter/Dart 跨平台代理客户端（Android / Windows / macOS / Linux）。

## 有价值的设计

- 配置管理：订阅链接/文件导入、内置编辑器、覆写脚本、自定义规则/代理/代理组；
- Material You 动态取色、浅色/深色主题、弹出面板多档高度吸附、手机到桌面自适应布局；
- Android 快捷设置磁贴、分应用代理、Android TV 支持；WebDAV/本地文件备份恢复。

## NodePulse 决策

- 不把 NodePulse 改成 Flutter 客户端；保持 WebView 壳的轻量与零权限；
- 已吸收的交互：移动端节点/对比/二维码弹窗底部面板（v0.23.0）、移动端订阅导入路径、离线重试与壳版本更新反馈（v0.14.0 Android 壳）；
- 桌面/手机响应式布局与亮暗主题已覆盖；分应用代理、Android TV、WebDAV 备份属于客户端原生能力，明确不照搬；
- GPL-3.0，不复制代码。
