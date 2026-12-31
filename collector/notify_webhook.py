#!/usr/bin/env python3
"""Optional refresh summary webhook for NodePulse.

Configured via environment variables (normally GitHub Actions Secrets/Variables):
- REFRESH_WEBHOOK_URL: required; when empty the notifier is a no-op.
- REFRESH_WEBHOOK_FORMAT: optional: json (default), feishu, discord; auto-detected by URL host when omitted.
- NODEPULSE_DATA: optional path to data.json (default site/data.json).

Failures are logged as warnings and never fail the refresh workflow.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import requests


def build_summary(data: dict) -> dict:
    quality = data.get("quality") or {}
    sources = data.get("sources") or []
    unlock = {
        str(item.get("id")): int(item.get("ok") or 0)
        for item in (quality.get("unlock") or [])
        if isinstance(item, dict) and item.get("id")
    }
    return {
        "event": "nodepulse.refresh",
        "version": data.get("version") or "",
        "generated_at": data.get("generated_at") or "",
        "alive": int(data.get("alive") or 0),
        "stable": int(data.get("stable") or 0),
        "collected": int(data.get("total_collected") or 0),
        "sources": len(sources),
        "sources_ok": sum(1 for s in sources if isinstance(s, dict) and s.get("ok")),
        "avg_purity": quality.get("avg_purity"),
        "speed_checked": int(quality.get("speed_checked") or 0),
        "upload_checked": int(quality.get("upload_checked") or 0),
        "ssh22_ok": int(quality.get("ssh22_ok") or 0),
        "revived": int(quality.get("revived") or 0),
        "unlock": unlock,
    }


def build_text(summary: dict) -> str:
    parts = [
        f"NodePulse 刷新完成 · {summary.get('version') or 'unknown'}",
        f"快照时间：{summary.get('generated_at') or '—'}",
        f"存活 {summary.get('alive', 0)} · 稳定 {summary.get('stable', 0)} · 采集 {summary.get('collected', 0):,}",
        f"来源 {summary.get('sources_ok', 0)}/{summary.get('sources', 0)} 正常 · 纯净均值 {summary.get('avg_purity') if summary.get('avg_purity') is not None else '—'}",
        f"测速 {summary.get('speed_checked', 0)} · 上传 {summary.get('upload_checked', 0)} · SSH22 {summary.get('ssh22_ok', 0)} · 历史召回 {summary.get('revived', 0)}",
    ]
    unlock = summary.get("unlock") or {}
    if unlock:
        top = "、".join(f"{k} {v}" for k, v in list(unlock.items())[:5])
        parts.append(f"解锁：{top}")
    return "\n".join(parts)


def detect_format(url: str, env_format: str = "") -> str:
    fmt = (env_format or "").strip().lower()
    if fmt in ("json", "feishu", "discord"):
        return fmt
    low = (url or "").lower()
    if "open.feishu.cn" in low or "open.larksuite.com" in low:
        return "feishu"
    if "discord.com/api/webhooks" in low or "discordapp.com/api/webhooks" in low:
        return "discord"
    return "json"


def build_payload(url: str, data: dict, env_format: str = "") -> dict:
    summary = build_summary(data)
    text = build_text(summary)
    fmt = detect_format(url, env_format)
    if fmt == "feishu":
        return {"msg_type": "text", "content": {"text": text}}
    if fmt == "discord":
        return {"content": text[:1900]}
    return {"event": "nodepulse.refresh", "text": text, "summary": summary}


def post_webhook(url: str, payload: dict, timeout: float = 15.0) -> tuple[bool, str]:
    try:
        resp = requests.post(
            url,
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", "User-Agent": "NodePulse-Webhook/1"},
            timeout=timeout,
        )
        if resp.status_code >= 400:
            return False, f"HTTP {resp.status_code}"
        return True, f"HTTP {resp.status_code}"
    except requests.RequestException as exc:  # pragma: no cover - network path
        return False, f"{type(exc).__name__}: {exc}"


def main() -> int:
    url = os.environ.get("REFRESH_WEBHOOK_URL", "").strip()
    if not url:
        print("refresh webhook not configured; skip")
        return 0
    data_path = Path(os.environ.get("NODEPULSE_DATA", "site/data.json"))
    try:
        data = json.loads(data_path.read_text("utf-8"))
        if not isinstance(data, dict):
            raise ValueError("data.json must be a JSON object")
    except Exception as exc:
        print(f"refresh webhook skipped: cannot read {data_path}: {exc}", file=sys.stderr)
        return 0
    env_format = os.environ.get("REFRESH_WEBHOOK_FORMAT", "").strip().lower()
    payload = build_payload(url, data, env_format)
    ok, detail = post_webhook(url, payload)
    if ok:
        print(f"refresh webhook sent ({detect_format(url, env_format)}): {detail}")
    else:
        print(f"refresh webhook failed (ignored): {detail}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
