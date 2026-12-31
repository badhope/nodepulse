#!/usr/bin/env python3
"""Region-quota node selection, cross-round revival pool and per-node uptime/latency history."""
from __future__ import annotations

import json
import re
from pathlib import Path

from regions import detect_region, flag_for_code, region_from_code

NODE_HISTORY_LEN = 48  # 每 30 分钟一轮，48 轮 = 24 小时

REVIVAL_LIMIT = 80
REVIVAL_POOL_FILE = "revival-pool.json"
REVIVAL_POOL_MAX = 240
REVIVAL_KEEP_ROUNDS = 6

def _compact_pool_meta(meta: dict) -> dict:
    """只保留历史回收候选重新体检/生成快照需要的最小字段，避免 revival-pool.json 过大。"""
    keys = (
        "name", "region", "region_code", "flag", "claimed_region", "claimed_region_code",
        "type", "server", "port", "delay_ms", "streak", "purity", "speed_kbps",
    )
    return {k: meta[k] for k in keys if k in meta}


def _read_revival_entries(site: Path) -> list[dict]:
    path = site / REVIVAL_POOL_FILE
    if not path.exists():
        return []
    try:
        payload = json.loads(path.read_text("utf-8"))
    except Exception:
        return []
    entries = payload.get("entries") if isinstance(payload, dict) else None
    return [e for e in entries if isinstance(e, dict) and isinstance(e.get("proxy"), dict) and isinstance(e.get("meta"), dict)] if isinstance(entries, list) else []


def update_revival_pool(
    site: Path,
    old_snapshot: dict,
    prev_proxies: list[dict],
    alive_proxies: list[dict],
    alive_meta: list[dict],
    generated_at: str,
    keep_rounds: int = REVIVAL_KEEP_ROUNDS,
    max_entries: int = REVIVAL_POOL_MAX,
) -> int:
    """维护跨轮次历史回收池 site/revival-pool.json（参考 subs-check keep-days 思路，按刷新轮次计龄）。

    - 本轮存活节点从池中移除；
    - 上一轮存活但本轮掉线的节点进入池（missing_rounds=1）；
    - 已存在的候选本轮仍不在存活列表则 missing_rounds+1，达到 keep_rounds 即淘汰；
    - 池最多保留 max_entries 个，优先 missing_rounds 小、连存高、纯净度高、速度快的节点。
    """
    if keep_rounds <= 1 or max_entries <= 0:
        return 0
    current_keys = {streak_key(p) for p in alive_proxies if isinstance(p, dict) and p.get("server")}
    entries: dict[str, dict] = {}
    for e in _read_revival_entries(site):
        p = e["proxy"]
        if not p.get("server") or not p.get("type"):
            continue
        key = streak_key(p)
        if key in current_keys:
            continue
        misses = int(e.get("missing_rounds") or 1) + 1
        if misses >= keep_rounds:
            continue
        ee = dict(e)
        ee["key"] = key
        ee["missing_rounds"] = misses
        entries[key] = ee
    prev_nodes = {
        streak_key(n): n
        for n in (old_snapshot.get("nodes") or [])
        if isinstance(n, dict) and n.get("server")
    }
    for p in prev_proxies or []:
        if not isinstance(p, dict) or not p.get("server") or not p.get("type"):
            continue
        key = streak_key(p)
        if key in current_keys or key in entries:
            continue
        meta = prev_nodes.get(key)
        if not meta:
            continue
        code = str(meta.get("region_code") or "").upper()
        if not re.fullmatch(r"[A-Z]{2}", code):
            continue
        entries[key] = {
            "key": key,
            "proxy": dict(p),
            "meta": _compact_pool_meta(meta),
            "last_seen": generated_at,
            "missing_rounds": 1,
        }
    def _rank(e: dict) -> tuple:
        m, p = e["meta"], e["proxy"]
        purity = m.get("purity")
        purity_v = float(purity) if isinstance(purity, (int, float)) else -1.0
        streak = int(m.get("streak") or 1)
        speed = int(p.get("speed_kbps") or m.get("speed_kbps") or 0)
        return (int(e.get("missing_rounds") or 1), -streak, -purity_v, -speed, str(m.get("name") or ""))
    picked = sorted(entries.values(), key=_rank)[:max_entries]
    payload = {
        "generated_at": generated_at,
        "keep_rounds": keep_rounds,
        "entries": picked,
    }
    (site / REVIVAL_POOL_FILE).write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return len(picked)


def load_revival_pool(
    site: Path,
    old_snapshot: dict,
    alive_proxies: list[dict],
    alive_meta: list[dict],
    limit: int = REVIVAL_LIMIT,
    keep_rounds: int = REVIVAL_KEEP_ROUNDS,
) -> list[dict]:
    """Add previous-round alive proxies and multi-round revival-pool candidates back into quality retest.

    Nodes that pass the strict 3-sample retest stay; dead ones are dropped for this round but still kept
    in site/revival-pool.json for up to `keep_rounds` rounds. Keeps at most `limit` candidates, preferring
    recently dropped / high streak / purity / speed. Returns the newly appended metadata rows.
    """
    if limit <= 0:
        return []
    cur_keys = {streak_key(p) for p in alive_proxies if isinstance(p, dict) and p.get("server")}
    old_proxies: list[dict] = []
    proxies_path = site / "proxies.json"
    if proxies_path.exists():
        try:
            payload = json.loads(proxies_path.read_text("utf-8"))
            raw = payload.get("proxies") if isinstance(payload, dict) else None
            if isinstance(raw, list):
                old_proxies = [p for p in raw if isinstance(p, dict) and p.get("server") and p.get("type")]
        except Exception:
            old_proxies = []
    old_nodes = {
        streak_key(n): n
        for n in (old_snapshot.get("nodes") or [])
        if isinstance(n, dict) and n.get("server")
    }
    pool_entries = [e for e in _read_revival_entries(site) if int(e.get("missing_rounds") or 1) < keep_rounds]
    if not old_nodes and not pool_entries:
        return []
    used_names = {str(m.get("name") or "") for m in alive_meta} | {
        str(p.get("name") or "") for p in alive_proxies
    }
    next_idx: dict[str, int] = {}
    for name in used_names:
        m = re.match(r"^([A-Z]{2})-(\d+)$", name)
        if m:
            code, idx = m.group(1), int(m.group(2))
            next_idx[code] = max(next_idx.get(code, 0), idx)
    candidates: list[tuple[int, int, float, int, int, dict, dict]] = []
    seen_keys: set[str] = set()
    for p in old_proxies:
        if not isinstance(p, dict) or not p.get("server") or not p.get("type"):
            continue
        key = streak_key(p)
        if key in cur_keys or key in seen_keys:
            continue
        meta = old_nodes.get(key)
        if not meta:
            continue
        code = str(meta.get("region_code") or "").upper()
        if not re.fullmatch(r"[A-Z]{2}", code):
            continue
        seen_keys.add(key)
        streak = int(meta.get("streak") or 1)
        purity = meta.get("purity")
        purity_v = float(purity) if isinstance(purity, (int, float)) else -1.0
        speed_v = int(p.get("speed_kbps") or meta.get("speed_kbps") or 0)
        delay = int(meta.get("delay_ms") or 999999)
        candidates.append((0, streak, purity_v, speed_v, delay, p, meta))  # type: ignore[arg-type]
    for e in pool_entries:
        p = e["proxy"]
        meta = e["meta"]
        if not p.get("server") or not p.get("type"):
            continue
        key = streak_key(p)
        if key in cur_keys or key in seen_keys:
            continue
        code = str(meta.get("region_code") or "").upper()
        if not re.fullmatch(r"[A-Z]{2}", code):
            continue
        seen_keys.add(key)
        streak = int(meta.get("streak") or 1)
        purity = meta.get("purity")
        purity_v = float(purity) if isinstance(purity, (int, float)) else -1.0
        speed_v = int(p.get("speed_kbps") or meta.get("speed_kbps") or 0)
        delay = int(meta.get("delay_ms") or 999999)
        misses = max(1, int(e.get("missing_rounds") or 1))
        candidates.append((misses, streak, purity_v, speed_v, delay, p, meta))  # type: ignore[arg-type]
    candidates.sort(key=lambda x: (x[0], -x[1], -x[2], -x[3], x[4]))
    used_endpoints = {_endpoint_of(p) for p in alive_proxies if isinstance(p, dict) and p.get("server")}
    added: list[dict] = []
    for _misses, _streak, _purity, _speed, _delay, p, meta in candidates:
        if len(added) >= limit:
            break
        ep = _endpoint_of(p)
        if ep[0] and ep in used_endpoints:
            continue
        used_endpoints.add(ep)
        code = str(meta.get("region_code") or "").upper()
        idx = next_idx.get(code, 0) + 1
        while True:
            name = f"{code}-{idx:02d}"
            if name not in used_names:
                break
            idx += 1
        next_idx[code] = idx
        used_names.add(name)
        q = dict(p)
        q["name"] = name
        alive_proxies.append(q)
        reg = region_from_code(code)
        row = {
            "name": name,
            "region": meta.get("region") or (reg[0] if reg else code),
            "region_code": code,
            "flag": meta.get("flag") or flag_for_code(code),
            "claimed_region": meta.get("claimed_region") or meta.get("region") or code,
            "claimed_region_code": meta.get("claimed_region_code") or meta.get("region_code") or code,
            "type": p.get("type", ""),
            "server": p.get("server", ""),
            "port": p.get("port", 0),
            "delay_ms": int(meta.get("delay_ms") or 9999),
            "streak": int(meta.get("streak") or 1) + 1,
            "revived": True,
        }
        alive_meta.append(row)
        added.append(row)
    return added


def build_named_nodes(
    proxies: list[dict],
    probes: list[dict],
    max_alive: int = 200,
    geo: dict[str, tuple[str, str, str]] | None = None,
    prev_streak: dict[str, int] | None = None,
    exit_map: dict[str, tuple[str, str, str]] | None = None,
) -> tuple[list[dict], list[dict]]:
    """Pick the alive nodes, keeping a soft per-region quota and a small floor so one country can't hog the list
    and small regions aren't squeezed out when the candidate pool grows.

    exit_map 是「出口实测地区」：传了就只在这批实测过出口的节点里挑、地区按真实出口算（节点名里的地区只记作
    claimed_region，供「地区不一致」判断）；不传则按节点名推断地区。"""
    probe_map = {x["name"]: x["delay_ms"] for x in probes}
    alive = sorted(
        [(p, probe_map[p["name"]]) for p in proxies if p["name"] in probe_map],
        key=lambda x: x[1],
    )
    if exit_map:
        alive = [(p, d) for p, d in alive if p["name"] in exit_map]
    quota = max(8, max_alive // 10)
    floor = max(2, max_alive // 100)
    rows: list[tuple[dict, int, str, str, str, str, str]] = []
    for p, delay in alive:
        name = str(p.get("name") or "")
        c_zh, c_code, c_flag = detect_region(name)
        if exit_map and name in exit_map:
            zh, code, flag = exit_map[name]
        else:
            zh, code, flag = c_zh, c_code, c_flag
            if code == "XX" and geo:
                hit = geo.get(str(p.get("server") or ""))
                if hit:
                    zh, code, flag = hit
        rows.append((p, delay, zh, code, flag, c_zh, c_code))
    picked_idx: set[int] = set()
    region_counts: dict[str, int] = {}
    seen_endpoints: set[tuple[str, int]] = set()

    def endpoint_of(p: dict) -> tuple[str, int]:
        return str(p.get("server") or "").lower(), int(p.get("port") or 0)

    # 1) 保底：每个地区先留 floor 个名额（取该地区延迟最低的；「其他/未知」不占保底；同一 server:port 只留最快的）
    for i, (p, _delay, zh, code, _flag, _czh, _ccode) in enumerate(rows):
        if len(picked_idx) >= max_alive:
            break
        if code == "XX":
            continue
        ep = endpoint_of(p)
        if ep in seen_endpoints:
            continue
        if region_counts.get(zh, 0) < floor:
            picked_idx.add(i)
            seen_endpoints.add(ep)
            region_counts[zh] = region_counts.get(zh, 0) + 1
    # 2) 剩余名额按延迟全局排序，受每地区 quota 上限约束（「其他/未知」同样跳过，除非名额有富余到第 3 步）
    for i, (p, _delay, zh, code, _flag, _czh, _ccode) in enumerate(rows):
        if len(picked_idx) >= max_alive:
            break
        if i in picked_idx or code == "XX":
            continue
        ep = endpoint_of(p)
        if ep in seen_endpoints:
            continue
        if region_counts.get(zh, 0) < quota:
            picked_idx.add(i)
            seen_endpoints.add(ep)
            region_counts[zh] = region_counts.get(zh, 0) + 1
    # 3) 仍然不足时按延迟补齐（忽略地区上限与「其他」限制，但仍不让同一 server:port 重复占位）
    if len(picked_idx) < max_alive:
        for i, (p, _delay, zh, _code, _flag, _czh, _ccode) in enumerate(rows):
            if len(picked_idx) >= max_alive:
                break
            if i in picked_idx:
                continue
            ep = endpoint_of(p)
            if ep in seen_endpoints:
                continue
            picked_idx.add(i)
            seen_endpoints.add(ep)
            region_counts[zh] = region_counts.get(zh, 0) + 1
    picked = [rows[i] for i in sorted(picked_idx)]
    picked.sort(key=lambda x: x[1])

    prev_streak = prev_streak or {}
    code_counts: dict[str, int] = {}
    out_meta: list[dict] = []
    out_proxies: list[dict] = []
    for p, delay, zh, code, flag, c_zh, c_code in picked:
        idx = code_counts.get(code, 0) + 1
        code_counts[code] = idx
        clean_name = f"{code}-{idx:02d}"
        q = dict(p)
        q["name"] = clean_name
        out_proxies.append(q)
        key = f"{p.get('type', '')}|{p.get('server', '')}|{p.get('port', 0)}"
        out_meta.append({
            "name": clean_name,
            "region": zh,
            "region_code": code,
            "flag": flag,
            "claimed_region": c_zh,
            "claimed_region_code": c_code,
            "type": p.get("type", ""),
            "server": p.get("server", ""),
            "port": p.get("port", 0),
            "delay_ms": int(delay),
            "streak": int(prev_streak.get(key, 0)) + 1,
        })
    return out_proxies, out_meta


def _endpoint_of(node: dict) -> tuple[str, int]:
    try:
        port = int(node.get("port") or 0)
    except (TypeError, ValueError):
        port = 0
    return str(node.get("server") or "").strip().lower(), port


def streak_key(node: dict) -> str:
    return f"{node.get('type', '')}|{node.get('server', '')}|{node.get('port', 0)}"


def attach_node_history(alive_meta: list[dict], old_snapshot: dict) -> None:
    """Attach 48-round per-node uptime + latency history (last 24h, newest last).

    `hist` is a 48-char "0/1" string; `lat` is a 48-int list aligned with it
    (0 = 无有效延迟采样 / 当轮未存活). Existing node: append current round;
    when previous snapshot predates `hist`, reconstruct uptime tail from `streak`
    (latency history cannot be reconstructed, so those earlier slots stay 0).
    New node: zeros + current round.
    """
    prev_by_key = {
        streak_key(n): n
        for n in (old_snapshot.get("nodes") or [])
        if isinstance(n, dict) and n.get("server")
    }
    for m in alive_meta:
        prev = prev_by_key.get(streak_key(m))
        prev_hist = ""
        prev_lat: list[int] = []
        if prev:
            raw = prev.get("hist")
            if isinstance(raw, str) and raw and set(raw) <= {"0", "1"}:
                prev_hist = raw[-NODE_HISTORY_LEN:]
            else:
                prev_streak = max(0, min(NODE_HISTORY_LEN, int(prev.get("streak") or 1)))
                prev_hist = "0" * (NODE_HISTORY_LEN - prev_streak) + "1" * prev_streak
            raw_lat = prev.get("lat")
            if isinstance(raw_lat, list):
                prev_lat = [
                    max(0, int(v)) if isinstance(v, (int, float)) and v > 0 else 0
                    for v in raw_lat[-NODE_HISTORY_LEN:]
                ]
        prev_hist = prev_hist.rjust(NODE_HISTORY_LEN, "0")
        prev_lat = ([0] * (NODE_HISTORY_LEN - len(prev_lat)) + prev_lat)[-NODE_HISTORY_LEN:]
        # Keep latency only where the aligned uptime bit is 1; missing old data stays 0.
        prev_lat = [prev_lat[i] if prev_hist[i] == "1" else 0 for i in range(NODE_HISTORY_LEN)]
        hist = (prev_hist + "1")[-NODE_HISTORY_LEN:]
        cur_delay = int(m.get("delay_ms") or 0)
        lat = (prev_lat + [cur_delay if cur_delay > 0 else 0])[-NODE_HISTORY_LEN:]
        m["hist"] = hist
        m["lat"] = lat
