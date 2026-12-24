# NodePulse · 节点脉搏

把公开订阅源里的 Clash 节点收集起来，筛掉沉睡的，留下还在呼吸的。

NodePulse 是一个自动刷新的免费节点站：每 30 分钟从公开 GitHub 订阅源拉取节点，合并去重，用 Mihomo 逐节点测延迟，只发布存活的节点，并同时生成一份可以直接导入 Clash / Mihomo 的订阅文件。

- 站点：https://badhope.github.io/nodepulse/
- Clash 订阅：https://badhope.github.io/nodepulse/clash.yaml
- 版本：0.0.1

## 它做什么

1. 并发拉取 4 个公开订阅源，兼容 YAML 与 Base64 编码的订阅。
2. 清洗节点名称，过滤私网/本机地址，按协议指纹去重，并保证节点名唯一。
3. 生成临时 Mihomo 配置，通过本地控制接口逐节点探测 `https://www.gstatic.com/generate_204`。
4. 按延迟排序，选出存活节点，重命名成 `US-01`、`DE-01` 这样的短名。
5. 写入 `site/clash.yaml` 与 `site/data.json`，同时把快照嵌入 `site/index.html`，让页面即使不能 `fetch` 也能先显示上一轮结果。
6. GitHub Actions 每 30 分钟重复以上流程，并把 `site/` 发布到 GitHub Pages。

## 页面

- 暗纸色与墨绿、衬线标题的静态页面，不依赖任何前端框架。
- 统计卡片显示累计收集、当前存活、上次刷新与存活率。
- 支持按地区、协议筛选和按名称/地区/IP/协议搜索。
- 提供订阅链接复制与 `clash.yaml` 下载。
- 移动端自适应。

## 本地运行

需要 Python 3.11+ 与可执行的 Mihomo。

```bash
python3 -m pip install -r collector/requirements.txt
python3 collector/collect.py --mihomo /path/to/mihomo --max-alive 120
```

常用参数：

| 参数 | 默认值 | 说明 |
| --- | --- | --- |
| `--project-root` | 脚本上级目录 | 项目根目录，输出到其下的 `site/` |
| `--mihomo` | `MIHOMO_BIN` 环境变量 | Mihomo 可执行文件路径 |
| `--timeout-ms` | `4000` | 单节点延迟探测超时 |
| `--workers` | `64` | 并发探测线程数 |
| `--max-alive` | `120` | 最多保留的存活节点数 |

如果所有订阅源都请求失败，或者没有任何节点通过探测，脚本会保留上一版 `clash.yaml` 与页面数据并返回非零，不会用空结果覆盖线上订阅。

## 目录

```
collector/collect.py          采集、去重、Mihomo 探测与写出
collector/requirements.txt    Python 依赖
site/index.html               静态页面（内联样式与脚本）
site/data.json                最近一次采集快照（自动生成）
site/clash.yaml               Clash / Mihomo 订阅（自动生成）
.github/workflows/refresh.yml 定时采集与 Pages 部署
```

## 数据来源

- [ermaozi/get_subscribe](https://github.com/ermaozi/get_subscribe)
- [anaer/Sub](https://github.com/anaer/Sub)
- [ripaojiedian/freenode](https://github.com/ripaojiedian/freenode)
- [chengaopan/AutoMergePublicNodes](https://github.com/chengaopan/AutoMergePublicNodes)

这些节点来自公开网络，不属于本项目，也不保证长期可用。NodePulse 只做收集、去重与延迟探测，不托管、不运营任何节点。

## 免责声明

- 免费公共节点极不稳定，可能几分钟后就失效，这是常态而不是故障。
- 不要在这些节点上登录敏感账号、输入密码/验证码、绑卡或进行支付。
- 本项目仅用于学习网络工具与自动化采集，请遵守所在地区的法律法规与网络使用约定。

## 许可证

[MIT](LICENSE)