# NodePulse Cloudflare Worker 定时调度器

替代 GitHub Actions 自带的 `schedule`：公开仓库的 `schedule` 会大幅延迟或跳过，NodePulse 实际运行间隔曾达到 6–12 小时。这个 Worker 用 Cloudflare Cron Triggers 准时调用 GitHub `workflow_dispatch`，并在一轮还在运行时跳过，避免排队堆积。

## 触发时间（UTC）

| Cron | 用途 |
| --- | --- |
| `7,37 * * * *` | 每 30 分钟触发 `refresh.yml`（北京时间 :07 / :37） |
| `23 2,10,18 * * *` | 每天 3 次触发 `discover.yml`（北京时间 10:23 / 18:23 / 02:23） |

## 部署

需要 Cloudflare API Token（Workers Scripts Edit）与一个具备 `actions: write` / `repo` 权限的 GitHub Token。

```bash
cd ops/cloudflare-scheduler
npx wrangler@4.177.0 secret put GITHUB_TOKEN   # 粘贴 GitHub Token，不会进入仓库
npx wrangler@4.177.0 deploy
```

`wrangler.toml` 中的 `REPO`、`REF`、`REFRESH_WORKFLOW`、`DISCOVER_WORKFLOW` 可直接调整，不含任何密钥。

## 行为与检查

- `/health`：Worker 存活检查；
- `/status`：查看 GitHub 上 refresh / discover 最近两轮运行状态；
- `scheduled`：查询目标工作流最近运行，若 `in_progress` / `queued` 则跳过，否则调用 `workflow_dispatch`，日志会输出 `dispatched` 或 `skipped: active`；
- 工作流侧 `refresh.yml` / `discover.yml` 已移除 GitHub `schedule`，定时完全由本 Worker 驱动（`push` 触发仍保留）。