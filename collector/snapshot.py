#!/usr/bin/env python3
"""Snapshot construction and site HTML injection (snapshot + asset version stamping)."""
from __future__ import annotations

import json
import re
from datetime import datetime
from pathlib import Path

from regions import CST, now_cst
from version import VERSION

_ASSET_ATTR_RE = re.compile(
    r'((?:src|href)=["\'](?:\./)?assets/[^"\'?#]+)(?:\?[^"\'#]*)?(["\'])',
    re.I,
)


def stamp_asset_versions(html_text: str, version: str) -> str:
    """Attach ``?v=<version>`` to every local ``assets/...`` stylesheet/script URL in HTML."""
    v = str(version or "").strip()
    if not v:
        return html_text
    return _ASSET_ATTR_RE.sub(lambda m: f"{m.group(1)}?v={v}{m.group(2)}", html_text)


def _source_key(item: dict) -> str:
    return str(item.get("url") or item.get("name") or "").strip()


def build_source_health(source_infos: list[dict], previous_sources: list[dict] | None = None) -> dict:
    """Summarize current source health and compare failures with the previous snapshot."""
    infos = [x for x in source_infos if isinstance(x, dict)]
    current: dict[str, bool] = {}
    for it in infos:
        key = _source_key(it)
        if key:
            current[key] = bool(it.get("ok"))
    ok_infos = [x for x in infos if x.get("ok")]
    failed_infos = [x for x in infos if not x.get("ok")]
    web_infos = [x for x in infos if x.get("via") == "web"]
    previous: dict[str, bool] = {}
    if isinstance(previous_sources, list):
        for it in previous_sources:
            if isinstance(it, dict):
                key = _source_key(it)
                if key:
                    previous[key] = bool(it.get("ok"))
    compared = bool(previous)
    new_failed: list[str] = []
    recovered: list[str] = []
    persistent_failed: list[str] = []
    if compared:
        for key, ok in current.items():
            if ok:
                if previous.get(key) is False:
                    recovered.append(key)
            elif previous.get(key) is False:
                persistent_failed.append(key)
            else:
                new_failed.append(key)
    return {
        "schema": 1,
        "compared": compared,
        "total": len(infos),
        "ok": len(ok_infos),
        "failed": len(failed_infos),
        "web_total": len(web_infos),
        "web_ok": sum(1 for x in web_infos if x.get("ok")),
        "new_failed": sorted(new_failed),
        "recovered": sorted(recovered),
        "persistent_failed": sorted(persistent_failed),
        "failed_sources": [
            {"name": str(x.get("name") or ""), "error": str(x.get("error") or "")[:220]}
            for x in failed_infos[:50]
        ],
    }


def build_snapshot(
    source_infos: list[dict],
    total_collected: int,
    alive_meta: list[dict],
    generated_at: str,
    history: list[dict],
    quality: dict,
    outputs: dict | None = None,
    old_snapshot: dict | None = None,
) -> dict:
    try:
        gen_dt = datetime.fromisoformat(generated_at)
        if gen_dt.tzinfo is None:
            gen_dt = gen_dt.replace(tzinfo=CST)
        generated_unix = int(gen_dt.timestamp())
    except (TypeError, ValueError):
        generated_unix = int(now_cst().timestamp())
    return {
        "name": "NodePulse",
        "version": VERSION,
        "generated_at": generated_at,
        "generated_unix": generated_unix,
        "sources": source_infos,
        "source_health": build_source_health(
            source_infos,
            (old_snapshot or {}).get("sources") if isinstance(old_snapshot, dict) else None,
        ),
        "total_collected": total_collected,
        "alive": len(alive_meta),
        "stable": sum(1 for n in alive_meta if int(n.get("streak") or 1) >= 2),
        "quality": quality,
        "outputs": outputs or {"schema": 1, "total": len(alive_meta), "formats": {}},
        "history": history,
        "nodes": alive_meta,
    }


def inject_snapshot(html_path: Path, snapshot: dict) -> bool:
    text = html_path.read_text("utf-8")
    marker = re.compile(
        r'(<script\b[^>]*\bid=["\']snapshot-data["\'][^>]*>)(.*?)(</script>)',
        re.S,
    )
    payload = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    m = marker.search(text)
    if not m:
        return False
    version = str(snapshot.get("version") or VERSION)
    updated = marker.sub(lambda x: x.group(1) + payload + x.group(3), text, count=1)
    updated = stamp_asset_versions(updated, version)
    updated = re.sub(
        r'(<span\b[^>]*\bid=["\']footer-version["\'][^>]*>).*?(</span>)',
        lambda x: x.group(1) + version + x.group(2),
        updated,
        count=1,
    )
    html_path.write_text(updated, encoding="utf-8")
    return True
