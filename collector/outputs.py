"""Subscription and site-artifact writers for NodePulse.

All fixed formats share one Clash config builder (proxies + PROXY/AUTO/region groups + CN-direct rules).
Keeping the writers and the output catalog here gives the collector, the post-generation self-check
and the page's count display one source of truth.
"""
from __future__ import annotations

import base64
import json
import re
import shutil
from pathlib import Path

import yaml

from submorph_client import SubmorphError, submorph_convert
from version import VERSION

# 地区分组展示顺序：常用的放前面，其余按节点数排序。
REGION_ORDER = [
    "HK", "TW", "JP", "SG", "US", "GB", "DE", "FR", "NL", "CA", "AU", "KR",
    "RU", "IN", "TR", "BR", "UA", "ES", "IT", "PL", "MX", "SE", "CH", "FI",
    "AR", "VN", "TH", "MY", "PH", "ID", "AE", "CN", "XX",
]
STRICT_LATENCY_URL = "https://www.gstatic.com/generate_204"
SHARE_TYPES = frozenset({"vless", "vmess", "trojan", "ss", "hysteria2", "tuic"})
ASIA_REGION_CODES = {"HK", "TW", "JP", "KR", "SG", "MO"}

# Canonical catalog of generated fixed files. `selfcheck.py` validates every entry, and the page
# renders the real counts recorded in data.json["outputs"]["formats"].
OUTPUT_SPECS = (
    ("clash.yaml", "clash", "Clash 主订阅"),
    ("clash-lite.yaml", "clash", "轻量订阅"),
    ("clash-stable.yaml", "clash", "稳定优先"),
    ("clash-pure.yaml", "clash", "纯净优先"),
    ("clash-ai.yaml", "clash", "AI 全通"),
    ("clash-media.yaml", "clash", "流媒体全通"),
    ("clash-asia.yaml", "clash", "亚洲专线"),
    ("clash-fast.yaml", "clash", "高速优先"),
    ("clash-asia-fast.yaml", "clash", "亚洲高速"),
    ("surge.conf", "surge", "Surge"),
    ("surfboard.conf", "surfboard", "Surfboard"),
    ("quantumultx.conf", "quantumultx", "Quantumult X"),
    ("loon.conf", "loon", "Loon"),
    ("shadowrocket.conf", "shadowrocket-config", "Shadowrocket 配置"),
    ("stash.yaml", "stash", "Stash"),
    ("egern.yaml", "egern", "Egern"),
    ("xray.json", "xray", "Xray JSON"),
    ("uri.txt", "uri", "URI 明文链接"),
    ("v2ray.txt", "v2ray", "v2ray 分享链接"),
    ("shadowrocket.txt", "v2ray", "Shadowrocket 专用分享链接"),
    ("singbox.json", "singbox", "sing-box 配置"),
    ("proxies.json", "proxies", "节点原始 JSON"),
)
OUTPUT_KINDS = {filename: kind for filename, kind, _ in OUTPUT_SPECS}
REQUIRED_OUTPUTS = tuple(OUTPUT_KINDS)
SUBMORPH_OUTPUTS = (
    ("surge", "surge.conf"),
    ("surfboard", "surfboard.conf"),
    ("quantumultx", "quantumultx.conf"),
    ("loon", "loon.conf"),
    ("shadowrocket", "shadowrocket.conf"),
    ("stash", "stash.yaml"),
    ("egern", "egern.yaml"),
    ("xray", "xray.json"),
    ("uri", "uri.txt"),
)

# PyYAML 会把 "09" 这类全数字字符串裸写成 09，Mihomo 的 YAML 解析器再把它当数字读，
# 于是 REALITY short-id 被报 "invalid REALITY short ID"。这里给「看起来像数字/布尔」的字符串加引号。
_YAML_AMBIGUOUS = re.compile(
    r"^(?:[-+]?(?:[0-9][0-9_]*)(?:\.[0-9_]*)?(?:[eE][-+]?[0-9]+)?"
    r"|[-+]?0[xXoObB][0-9a-fA-F_]+|[-+]?\.(?:inf|nan)"
    r"|true|false|yes|no|on|off|null|~)$",
    re.I,
)
_YAML_DUMPER_BASE = getattr(yaml, "CSafeDumper", yaml.SafeDumper)


class _SafeDumper(_YAML_DUMPER_BASE):  # type: ignore[misc, valid-type]
    pass


def _represent_str(dumper, data):
    style = '"' if data and _YAML_AMBIGUOUS.match(data) else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


_SafeDumper.add_representer(str, _represent_str)


def dump_yaml(data) -> str:
    return yaml.dump(data, Dumper=_SafeDumper, allow_unicode=True, sort_keys=False)


def _clash_config(
    alive_proxies: list[dict], alive_meta: list[dict], mixed_port: int = 7890, include_geoip: bool = True
) -> tuple[dict, list[str]]:
    """Build the shared Mihomo/Clash config (proxies + groups + rules) used by subscriptions and exports."""
    names = [p["name"] for p in alive_proxies]
    meta_by_name = {m["name"]: m for m in alive_meta}
    by_region: dict[str, dict] = {}
    for p in alive_proxies:
        m = meta_by_name[p["name"]]
        slot = by_region.setdefault(m["region_code"], {"zh": m["region"], "flag": m["flag"], "names": []})
        slot["names"].append(p["name"])

    def region_sort_key(code: str):
        if code in REGION_ORDER:
            return (0, REGION_ORDER.index(code), 0, code)
        return (1, 0, -len(by_region[code]["names"]), code)

    region_codes = sorted(by_region, key=region_sort_key)
    region_groups = [f"{by_region[c]['flag']} {by_region[c]['zh']}" for c in region_codes]
    probe_url = STRICT_LATENCY_URL

    groups: list[dict] = [
        {"name": "PROXY", "type": "select", "proxies": ["AUTO", *region_groups, "DIRECT"]},
        {
            "name": "AUTO",
            "type": "url-test",
            "url": probe_url,
            "interval": 300,
            "timeout": 5000,
            "tolerance": 80,
            "proxies": names,
        },
    ]
    for code in region_codes:
        info = by_region[code]
        groups.append({
            "name": f"{info['flag']} {info['zh']}",
            "type": "url-test",
            "url": probe_url,
            "interval": 300,
            "timeout": 5000,
            "tolerance": 80,
            "proxies": info["names"],
        })
    rules = ["DOMAIN-SUFFIX,cn,DIRECT"]
    if include_geoip:
        rules.append("GEOIP,CN,DIRECT")
    rules.append("MATCH,PROXY")
    cfg = {
        "mixed-port": mixed_port,
        "allow-lan": False,
        "bind-address": "127.0.0.1",
        "mode": "rule",
        "log-level": "warning",
        "ipv6": False,
        "unified-delay": True,
        "tcp-concurrent": True,
        "proxies": alive_proxies,
        "proxy-groups": groups,
        "rules": rules,
    }
    return cfg, region_codes


def write_subscription(
    alive_proxies: list[dict], alive_meta: list[dict], dest: Path, generated_at: str,
    title: str = "NodePulse 自动收集订阅",
) -> int:
    cfg, region_codes = _clash_config(alive_proxies, alive_meta)
    header = (
        f"# {title}\n"
        f"# 生成时间: {generated_at}\n"
        f"# 节点: {len(cfg['proxies'])} 个，覆盖 {len(region_codes)} 个地区\n"
        "# 策略组: PROXY(手动) / AUTO(自动测速) / 各地区分组\n"
        "# 来源: 公开订阅源（GitHub + 非 GitHub 网站/每日文章）；公共节点不要登录敏感账号、不要输入密码/验证码/绑卡。\n"
    )
    dest.write_text(header + dump_yaml(cfg), encoding="utf-8")
    return len(region_codes)


def _empty_singbox_config() -> dict:
    return {
        "log": {"level": "warn"},
        "inbounds": [{"type": "mixed", "tag": "mixed-in", "listen": "127.0.0.1", "listen_port": 2080}],
        "outbounds": [
            {"type": "selector", "tag": "PROXY", "outbounds": ["DIRECT"], "default": "DIRECT"},
            {"type": "direct", "tag": "DIRECT"},
        ],
        "route": {"final": "PROXY", "auto_detect_interface": True},
    }


def write_singbox_config(alive_proxies: list[dict], alive_meta: list[dict], dest: Path) -> tuple[int, int, int]:
    """Render the fixed sing-box config via the vendored submorph engine; returns (nodes, skipped, regions)."""
    if not alive_proxies:
        dest.write_text(json.dumps(_empty_singbox_config(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0, 0, 0
    # include_geoip=False keeps the single-box config self-contained: only DOMAIN-SUFFIX,cn direct + final PROXY.
    cfg, _ = _clash_config(alive_proxies, alive_meta, mixed_port=2080, include_geoip=False)
    try:
        resp = submorph_convert(json.dumps(cfg, ensure_ascii=False), "sing-box", {"singBoxVersion": "1.14"})
    except SubmorphError:
        dest.write_text(json.dumps(_empty_singbox_config(), ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return 0, len(alive_proxies), 0
    sb = json.loads(resp["output"])
    for ib in sb.get("inbounds") or []:
        if isinstance(ib, dict) and ib.get("type") == "mixed":
            ib["listen"] = "127.0.0.1"
            ib["listen_port"] = 2080
    route = sb.setdefault("route", {})
    route["auto_detect_interface"] = True
    dest.write_text(json.dumps(sb, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    kept_names = {str(n.get("name")) for n in (resp.get("nodes") or []) if n.get("keptByTarget")}
    meta_by_name = {m["name"]: m for m in alive_meta}
    kept_regions = {str(meta_by_name.get(name, {}).get("region_code") or "XX") for name in kept_names}
    return len(kept_names), max(0, len(alive_proxies) - len(kept_names)), len(kept_regions)


def write_submorph_subscription(
    alive_proxies: list[dict], alive_meta: list[dict], dest: Path, target: str
) -> tuple[int, int]:
    """Convert the full Clash config (proxies + groups + rules) for third-party client formats.

    Passing only ``{"proxies": [...]}`` makes submorph emit empty proxy groups and rules (or
    ``FINAL,DIRECT``), which leaves imported profiles with no proxy policy. Build the same
    self-contained config used by sing-box so every fixed format carries region groups and
    a ``PROXY``/``AUTO`` policy plus the CN-direct rule. Returns ``(kept, skipped)``.
    """
    if not alive_proxies:
        dest.write_text("", encoding="utf-8")
        return 0, 0
    meta_by_name = {m["name"]: m for m in alive_meta}
    fallback = [
        meta_by_name.get(p["name"]) or {
            "name": p["name"],
            "region": "其他",
            "region_code": "XX",
            "flag": "🌐",
        }
        for p in alive_proxies
    ]
    # include_geoip=False keeps every converted profile self-contained: DOMAIN-SUFFIX,cn,DIRECT
    # then MATCH,PROXY, without requiring a client-side GeoIP database.
    cfg, _ = _clash_config(alive_proxies, fallback, mixed_port=2080, include_geoip=False)
    try:
        resp = submorph_convert(json.dumps(cfg, ensure_ascii=False), target, {"addDefaults": False})
    except SubmorphError:
        dest.write_text("", encoding="utf-8")
        return 0, len(alive_proxies)
    nodes = resp.get("nodes") or []
    kept = sum(1 for n in nodes if n.get("keptByTarget"))
    if not nodes:
        # Some targets report node metadata differently; fall back to a non-empty output check.
        kept = len(alive_proxies) if (resp.get("output") or "").strip() else 0
    dest.write_text(resp.get("output") or "", encoding="utf-8")
    return kept, max(0, len(alive_proxies) - kept)


def write_v2ray_subscription(alive_proxies: list[dict], dest: Path) -> int:
    """Write the Base64 share-link subscription via the vendored submorph engine; returns link count."""
    chosen = [p for p in alive_proxies if str(p.get("type") or "").lower() in SHARE_TYPES]
    if not chosen:
        dest.write_text("", encoding="utf-8")
        return 0
    try:
        resp = submorph_convert(json.dumps({"proxies": chosen}, ensure_ascii=False), "v2ray", {"addDefaults": False})
    except SubmorphError:
        dest.write_text("", encoding="utf-8")
        return 0
    output = resp.get("output") or ""
    dest.write_text(output, encoding="utf-8")
    nodes = resp.get("nodes") or []
    if nodes:
        return sum(1 for n in nodes if n.get("keptByTarget"))
    # Older bridge metadata without per-node rows: count decoded share links instead of reporting 0.
    if not output.strip():
        return 0
    try:
        raw = base64.b64decode(output + "=" * (-len(output) % 4)).decode("utf-8", "replace")
        return sum(1 for line in raw.splitlines() if line.strip() and not line.lstrip().startswith("#"))
    except Exception:
        return len(chosen)


def write_subset_subscription(
    alive_proxies: list[dict], alive_meta: list[dict], dest: Path, generated_at: str,
    title: str, keep,
) -> int:
    """Write a filtered Clash subscription sharing the same proxy names / groups as the main one."""
    proxy_by_name = {p["name"]: p for p in alive_proxies}
    sub_meta = [m for m in alive_meta if keep(m) and m["name"] in proxy_by_name]
    sub_proxies = [proxy_by_name[m["name"]] for m in sub_meta]
    if not sub_proxies:
        cfg = {
            "mixed-port": 7890,
            "allow-lan": False,
            "bind-address": "127.0.0.1",
            "mode": "rule",
            "log-level": "warning",
            "ipv6": False,
            "proxies": [],
            "proxy-groups": [{"name": "PROXY", "type": "select", "proxies": ["DIRECT"]}],
            "rules": ["MATCH,DIRECT"],
        }
        header = (
            f"# {title}\n"
            f"# 生成时间: {generated_at}\n"
            "# 当前没有符合条件的节点（0 个）；这是合法的空配置，客户端更新后会拿到最新名单。\n"
        )
        dest.write_text(header + dump_yaml(cfg), encoding="utf-8")
        return 0
    write_subscription(sub_proxies, sub_meta, dest, generated_at, title=title)
    return len(sub_proxies)


def ai_unlock_ok(meta: dict) -> bool:
    unlock = meta.get("unlock") or {}
    if unlock:
        chatgpt = unlock.get("chatgpt") or {}
        return chatgpt.get("level") == "full" and "claude" in unlock and "gemini" in unlock
    return {"chatgpt", "claude", "gemini"}.issubset(set(meta.get("svc") or []))


def media_unlock_ok(meta: dict) -> bool:
    unlock = meta.get("unlock") or {}
    if unlock:
        netflix = unlock.get("netflix") or {}
        disney = unlock.get("disney") or {}
        return (
            netflix.get("level") == "full"
            and disney.get("level") == "full"
            and "youtube" in unlock
            and "tiktok" in unlock
        )
    return {"youtube", "netflix", "disney", "tiktok"}.issubset(set(meta.get("svc") or []))


def asia_ok(meta: dict) -> bool:
    return str(meta.get("region_code") or "").upper() in ASIA_REGION_CODES


def fast_ok(meta: dict) -> bool:
    return isinstance(meta.get("speed_kbps"), (int, float)) and int(meta["speed_kbps"]) >= 1500


def asia_fast_ok(meta: dict) -> bool:
    return asia_ok(meta) and fast_ok(meta)


def write_proxies_json(alive_proxies: list[dict], dest: Path, generated_at: str) -> None:
    """Raw Clash proxy dicts keyed by the display names; the page's custom-subscription builder fetches this on demand."""
    payload = {"version": VERSION, "generated_at": generated_at, "proxies": alive_proxies}
    dest.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def write_all_outputs(
    site: Path, alive_proxies: list[dict], alive_meta: list[dict], generated_at: str,
    *, lite_count: int = 30,
) -> dict:
    """Write every fixed subscription/data artifact and return the ``outputs`` metadata for data.json.

    Each entry records the real kept count, how many alive nodes were skipped and the alive total,
    so the page never has to estimate a number that differs from the actual file after conversion.
    """
    total = len(alive_proxies)
    formats: dict[str, dict] = {}

    def record(filename: str, count: int, *, skipped: int | None = None, regions: int | None = None) -> None:
        entry = {
            "count": int(count),
            "skipped": int(total - count if skipped is None else skipped),
            "total": total,
        }
        if regions is not None:
            entry["regions"] = int(regions)
        formats[filename] = entry

    # Main Clash subscription first: every region and policy group comes from the full alive set.
    regions = write_subscription(alive_proxies, alive_meta, site / "clash.yaml", generated_at)
    record("clash.yaml", total, skipped=0, regions=regions)

    lite_n = min(lite_count, total)
    lite_regions = write_subscription(
        alive_proxies[:lite_n], alive_meta[:lite_n], site / "clash-lite.yaml", generated_at,
        title=f"NodePulse 轻量订阅（延迟最低的前 {lite_n} 个）",
    )
    record("clash-lite.yaml", lite_n, regions=lite_regions)

    subset_specs = (
        ("clash-stable.yaml", "NodePulse 稳定优先订阅（连续存活 ≥ 2 轮）",
         lambda m: int(m.get("streak") or 1) >= 2),
        ("clash-pure.yaml", "NodePulse 纯净优先订阅（纯净度 B 级及以上，≥ 60 分）",
         lambda m: m.get("purity") is not None and int(m.get("purity") or 0) >= 60),
        ("clash-ai.yaml", "NodePulse AI 全通订阅（ChatGPT 全解锁 + Claude + Gemini 可用）", ai_unlock_ok),
        ("clash-media.yaml", "NodePulse 流媒体全通订阅（Netflix + Disney+ 全解锁 + YouTube + TikTok 可用）", media_unlock_ok),
        ("clash-asia.yaml", "NodePulse 亚洲订阅（香港 / 台湾 / 日本 / 韩国 / 新加坡 / 澳门）", asia_ok),
        ("clash-fast.yaml", "NodePulse 高速订阅（下载测速 ≥ 1.5 MB/s）", fast_ok),
        ("clash-asia-fast.yaml", "NodePulse 亚洲高速订阅（亚洲节点且下载测速 ≥ 1.5 MB/s）", asia_fast_ok),
    )
    for filename, title, keep in subset_specs:
        count = write_subset_subscription(
            alive_proxies, alive_meta, site / filename, generated_at, title=title, keep=keep,
        )
        record(filename, count)

    v2ray_n = write_v2ray_subscription(alive_proxies, site / "v2ray.txt")
    record("v2ray.txt", v2ray_n)
    shutil.copyfile(site / "v2ray.txt", site / "shadowrocket.txt")
    record("shadowrocket.txt", v2ray_n)

    for target, filename in SUBMORPH_OUTPUTS:
        kept, skipped = write_submorph_subscription(alive_proxies, alive_meta, site / filename, target)
        record(filename, kept, skipped=skipped)
        print(f"{filename}: kept={kept} skipped={skipped} ({target})")

    st_n, st_skip, st_regions = write_singbox_config(alive_proxies, alive_meta, site / "singbox.json")
    record("singbox.json", st_n, skipped=st_skip, regions=st_regions)
    print(f"singbox.json ({st_n} nodes / {st_regions} regions / skipped {st_skip})")

    write_proxies_json(alive_proxies, site / "proxies.json", generated_at)
    record("proxies.json", total, skipped=0)

    # Keep the canonical order stable in data.json and deterministic for diffs/tests.
    ordered_formats = {filename: formats[filename] for filename in REQUIRED_OUTPUTS if filename in formats}
    return {"schema": 1, "total": total, "formats": ordered_formats}
