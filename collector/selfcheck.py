#!/usr/bin/env python3
"""Post-generation contract check for NodePulse artifacts.

Run as a refresh gate (``python3 collector/selfcheck.py --site site``). It verifies that
every fixed subscription is parseable, carries usable policy groups/rules, that its actual
node/link count matches the metadata written to ``data.json["outputs"]``, and that the
embedded page snapshot agrees with ``data.json``. Exit code 1 blocks commit/deploy.
"""
from __future__ import annotations

import argparse
import base64
import json
import re
import sys
from pathlib import Path

import yaml

from outputs import OUTPUT_KINDS, REQUIRED_OUTPUTS

CLASH_SUBSET_FILES = {
    "clash-lite.yaml", "clash-stable.yaml", "clash-pure.yaml", "clash-ai.yaml",
    "clash-media.yaml", "clash-asia.yaml", "clash-fast.yaml", "clash-asia-fast.yaml",
}
SHARE_FILES = {"v2ray.txt", "shadowrocket.txt"}
CLIENT_PROXY_FILES = {"surge.conf", "surfboard.conf", "loon.conf", "shadowrocket.conf"}
CONTROL_SINGBOX_TYPES = {"selector", "urltest", "direct", "block", "dns"}
CONTROL_XRAY_PROTOCOLS = {"freedom", "blackhole", "dns", "loopback"}


def _add(errors: list[str], filename: str, message: str) -> None:
    errors.append(f"{filename}: {message}")


def _read_text(path: Path, errors: list[str], filename: str) -> str | None:
    try:
        return path.read_text("utf-8")
    except OSError as exc:
        _add(errors, filename, f"cannot read ({exc})")
        return None


def _load_json(path: Path, errors: list[str], filename: str):
    text = _read_text(path, errors, filename)
    if text is None:
        return None
    try:
        return json.loads(text)
    except Exception as exc:
        _add(errors, filename, f"invalid JSON ({exc})")
        return None


def _load_yaml(path: Path, errors: list[str], filename: str):
    text = _read_text(path, errors, filename)
    if text is None:
        return None
    try:
        data = yaml.safe_load(text)
    except Exception as exc:
        _add(errors, filename, f"invalid YAML ({exc})")
        return None
    if not isinstance(data, dict):
        _add(errors, filename, "YAML root must be a mapping")
        return None
    return data


def _unique_names(names: list[str], errors: list[str], filename: str, label: str) -> None:
    if len(names) != len(set(names)):
        _add(errors, filename, f"duplicate {label} entries ({len(names) - len(set(names))})")
    if any(not str(n).strip() for n in names):
        _add(errors, filename, f"empty {label} name")


def _validate_meta(
    filename: str, formats: dict, alive: int, actual: int, errors: list[str]
) -> None:
    entry = formats.get(filename)
    if not isinstance(entry, dict):
        _add(errors, filename, "missing outputs metadata entry")
        return
    count = entry.get("count")
    skipped = entry.get("skipped")
    total = entry.get("total")
    if not isinstance(count, int) or isinstance(count, bool):
        _add(errors, filename, f"metadata count is not an integer ({count!r})")
        return
    if count != actual:
        _add(errors, filename, f"metadata count {count} != actual {actual}")
    if not isinstance(skipped, int) or isinstance(skipped, bool):
        _add(errors, filename, f"metadata skipped is not an integer ({skipped!r})")
    elif skipped < 0:
        _add(errors, filename, f"metadata skipped is negative ({skipped})")
    elif count + skipped != alive:
        _add(errors, filename, f"metadata count+skipped {count}+{skipped} != alive {alive}")
    if not isinstance(total, int) or isinstance(total, bool) or total != alive:
        _add(errors, filename, f"metadata total {total!r} != alive {alive}")


def _check_clash_config(filename: str, cfg: dict, count: int, errors: list[str], *, full: bool) -> None:
    proxies = cfg.get("proxies")
    groups = cfg.get("proxy-groups")
    rules = cfg.get("rules")
    if not isinstance(proxies, list):
        _add(errors, filename, "proxies is not a list")
        return
    names = [str(p.get("name")) for p in proxies if isinstance(p, dict)]
    if len(names) != len(proxies):
        _add(errors, filename, "proxy entries must be mappings")
    _unique_names(names, errors, filename, "proxy")
    if count == 0:
        if proxies:
            _add(errors, filename, "empty subset unexpectedly contains proxies")
        if not isinstance(groups, list) or not groups:
            _add(errors, filename, "empty subset missing legal DIRECT group")
        elif groups != [{"name": "PROXY", "type": "select", "proxies": ["DIRECT"]}]:
            _add(errors, filename, "empty subset must expose PROXY -> DIRECT")
        if rules != ["MATCH,DIRECT"]:
            _add(errors, filename, f"empty subset rules must be MATCH,DIRECT, got {rules!r}")
        return
    if len(names) != count:
        _add(errors, filename, f"proxy count {len(names)} != expected {count}")
    if not isinstance(groups, list) or not groups:
        _add(errors, filename, "proxy-groups is empty")
        return
    by_name = {str(g.get("name")): g for g in groups if isinstance(g, dict) and g.get("name")}
    for required in ("PROXY", "AUTO"):
        if required not in by_name:
            _add(errors, filename, f"missing proxy group {required}")
    proxy_group = by_name.get("PROXY")
    if isinstance(proxy_group, dict) and "AUTO" not in (proxy_group.get("proxies") or []):
        _add(errors, filename, "PROXY group does not include AUTO")
    valid_node_names = set(names)
    for group_name, group in by_name.items():
        members = group.get("proxies") or []
        if not isinstance(members, list) or not members:
            _add(errors, filename, f"proxy group {group_name} has no members")
            continue
        if group_name == "PROXY":
            continue
        # AUTO and region groups must only reference actual node names.
        unknown = [m for m in members if m not in valid_node_names]
        if unknown:
            _add(errors, filename, f"proxy group {group_name} references unknown nodes: {unknown[:3]}")
    if not isinstance(rules, list) or not rules:
        _add(errors, filename, "rules is empty")
        return
    rule_strings = [str(r) for r in rules]
    if "DOMAIN-SUFFIX,cn,DIRECT" not in rule_strings:
        _add(errors, filename, "missing DOMAIN-SUFFIX,cn,DIRECT rule")
    if rule_strings[-1] != "MATCH,PROXY":
        _add(errors, filename, f"last rule is {rule_strings[-1]!r}, expected MATCH,PROXY")
    if full and "GEOIP,CN,DIRECT" not in rule_strings:
        _add(errors, filename, "missing GEOIP,CN,DIRECT rule")


def _check_stash(filename: str, cfg: dict, count: int, errors: list[str]) -> None:
    proxies = cfg.get("proxies")
    groups = cfg.get("proxy-groups")
    rules = cfg.get("rules")
    if not isinstance(proxies, list):
        _add(errors, filename, "proxies is not a list")
        return
    names = [str(p.get("name")) for p in proxies if isinstance(p, dict)]
    _unique_names(names, errors, filename, "proxy")
    if len(names) != count:
        _add(errors, filename, f"proxy count {len(names)} != expected {count}")
    if not isinstance(groups, list) or not groups:
        _add(errors, filename, "proxy-groups is empty")
        return
    group_names = {str(g.get("name")) for g in groups if isinstance(g, dict)}
    for required in ("PROXY", "AUTO"):
        if required not in group_names:
            _add(errors, filename, f"missing proxy group {required}")
    if not isinstance(rules, list) or not rules:
        _add(errors, filename, "rules is empty")
        return
    rule_strings = [str(r) for r in rules]
    if "DOMAIN-SUFFIX,cn,DIRECT" not in rule_strings:
        _add(errors, filename, "missing DOMAIN-SUFFIX,cn,DIRECT rule")
    if "MATCH,PROXY" not in rule_strings:
        _add(errors, filename, "missing MATCH,PROXY rule")
    if any("DIRECT" in r.upper() for r in rule_strings if r.upper().startswith("MATCH,")):
        _add(errors, filename, "MATCH rule points at DIRECT")


def _egern_named_entries(entries) -> list[tuple[str, list[str]]]:
    """Egern wraps each proxy/group entry as ``{type: {name, ...}}``; accept flat dicts too."""
    out: list[tuple[str, list[str]]] = []
    for entry in entries or []:
        if not isinstance(entry, dict):
            continue
        inner = entry if "name" in entry else next(
            (v for v in entry.values() if isinstance(v, dict) and v.get("name")), None
        )
        if not isinstance(inner, dict):
            continue
        members = inner.get("policies") or inner.get("proxies") or inner.get("outbounds") or []
        out.append((str(inner.get("name") or ""), [str(x) for x in members] if isinstance(members, list) else []))
    return out


def _check_egern(filename: str, cfg: dict, count: int, errors: list[str]) -> None:
    proxies = cfg.get("proxies")
    groups = cfg.get("policy_groups")
    rules = cfg.get("rules")
    if not isinstance(proxies, list):
        _add(errors, filename, "proxies is not a list")
        return
    proxy_entries = _egern_named_entries(proxies)
    names = [name for name, _ in proxy_entries]
    _unique_names(names, errors, filename, "proxy")
    if len(proxy_entries) != count:
        _add(errors, filename, f"proxy count {len(proxy_entries)} != expected {count}")
    if not isinstance(groups, list) or not groups:
        _add(errors, filename, "policy_groups is empty")
        return
    group_entries = _egern_named_entries(groups)
    group_map = {name: members for name, members in group_entries if name}
    for required in ("PROXY", "AUTO"):
        if required not in group_map:
            _add(errors, filename, f"missing policy group {required}")
    if "PROXY" in group_map and "AUTO" not in group_map["PROXY"]:
        _add(errors, filename, "PROXY group does not include AUTO")
    if "AUTO" in group_map:
        auto_members = group_map["AUTO"]
        if not auto_members:
            _add(errors, filename, "AUTO group has no members")
        unknown = [m for m in auto_members if m not in set(names)]
        if unknown:
            _add(errors, filename, f"AUTO group references unknown proxies: {unknown[:3]}")
    if not isinstance(rules, list) or not rules:
        _add(errors, filename, "rules is empty")
        return
    has_cn_direct = any(
        isinstance(r, dict) and isinstance(r.get("domain_suffix"), dict)
        and r["domain_suffix"].get("match") == "cn" and r["domain_suffix"].get("policy") == "DIRECT"
        for r in rules
    )
    if not has_cn_direct:
        _add(errors, filename, "missing domain_suffix cn -> DIRECT rule")
    has_default_proxy = any(
        isinstance(r, dict) and isinstance(r.get("default"), dict)
        and r["default"].get("policy") == "PROXY"
        for r in rules
    )
    if not has_default_proxy:
        _add(errors, filename, "missing default -> PROXY rule")


def _parse_ini_sections(text: str) -> dict[str, list[str]]:
    sections: dict[str, list[str]] = {}
    current: str | None = None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or line.startswith(";"):
            continue
        if line.startswith("[") and line.endswith("]"):
            current = line[1:-1].strip()
            sections.setdefault(current, [])
            continue
        if current is not None:
            sections[current].append(line)
    return sections


def _keyed_names(lines: list[str]) -> list[str]:
    out: list[str] = []
    for line in lines:
        if "=" not in line:
            continue
        name = line.split("=", 1)[0].strip()
        if name:
            out.append(name)
    return out


def _check_client_conf(filename: str, text: str, count: int, errors: list[str]) -> None:
    sections = _parse_ini_sections(text)
    proxy_lines = sections.get("Proxy", [])
    proxy_names = _keyed_names(proxy_lines)
    _unique_names(proxy_names, errors, filename, "proxy")
    if len(proxy_names) != count:
        _add(errors, filename, f"proxy entries {len(proxy_names)} != expected {count}")
    group_lines = sections.get("Proxy Group", [])
    group_names = _keyed_names(group_lines)
    if not group_names:
        _add(errors, filename, "[Proxy Group] is empty")
    proxy_policy = next((g for g in group_names if g.startswith("PROXY")), None)
    if not proxy_policy:
        _add(errors, filename, "missing PROXY policy group")
    if "AUTO" not in group_names:
        _add(errors, filename, "missing AUTO group")
    for line in group_lines:
        name = line.split("=", 1)[0].strip()
        if name == proxy_policy and "AUTO" not in line:
            _add(errors, filename, "PROXY group does not include AUTO")
    rule_lines = sections.get("Rule", [])
    finals = [line for line in rule_lines if line.upper().startswith("FINAL,")]
    if not finals:
        _add(errors, filename, "missing FINAL rule")
    else:
        final_policy = finals[-1].split(",", 1)[1].strip()
        if not final_policy.startswith("PROXY"):
            _add(errors, filename, f"FINAL policy is {final_policy!r}, expected PROXY*")
    if not any(line.replace(" ", "").lower() == "domain-suffix,cn,direct" for line in rule_lines):
        _add(errors, filename, "missing DOMAIN-SUFFIX,cn,DIRECT rule")
    if any("final,direct" in line.replace(" ", "").lower() for line in rule_lines):
        _add(errors, filename, "FINAL points at DIRECT")


def _check_quantumultx(filename: str, text: str, count: int, errors: list[str]) -> None:
    sections = _parse_ini_sections(text)
    server_lines = sections.get("server_local", [])
    # Quantumult X lines start with the protocol (vless=host:port, ...), with the display name in ``tag=``.
    server_names = []
    for line in server_lines:
        match = re.search(r"(?:^|,\s*)tag=([^,]+)", line)
        if match:
            server_names.append(match.group(1).strip())
    if server_names:
        _unique_names(server_names, errors, filename, "server tag")
    if len(server_lines) != count:
        _add(errors, filename, f"server_local entries {len(server_lines)} != expected {count}")
    policy_lines = sections.get("policy", [])
    if not policy_lines:
        _add(errors, filename, "[policy] is empty")
    static_lines = [line for line in policy_lines if line.replace(" ", "").startswith("static=")]
    if not any("AUTO" in line and "PROXY_" in line for line in static_lines):
        _add(errors, filename, "[policy] static group must include PROXY_ and AUTO")
    if not any(line.replace(" ", "").startswith("url-latency-benchmark=AUTO,") for line in policy_lines):
        _add(errors, filename, "missing url-latency-benchmark=AUTO policy")
    filter_lines = sections.get("filter_local", [])
    finals = [line for line in filter_lines if line.lower().startswith("final,")]
    if not finals:
        _add(errors, filename, "missing final rule")
    else:
        final_policy = finals[-1].split(",", 1)[1].strip()
        if not final_policy.startswith("PROXY_"):
            _add(errors, filename, f"final policy is {final_policy!r}, expected PROXY_*")
    if any("final,direct" in line.replace(" ", "").lower() for line in filter_lines):
        _add(errors, filename, "final points at DIRECT")
    if not any(line.replace(" ", "").lower() == "host-suffix,cn,direct" for line in filter_lines):
        _add(errors, filename, "missing host-suffix, cn, direct rule")


def _check_xray(filename: str, cfg: dict, count: int, errors: list[str]) -> None:
    outbounds = cfg.get("outbounds")
    if not isinstance(outbounds, list):
        _add(errors, filename, "outbounds is not a list")
        return
    protocols = [str(o.get("protocol") or "") for o in outbounds if isinstance(o, dict)]
    node_outs = [o for o in outbounds if isinstance(o, dict) and o.get("protocol") not in CONTROL_XRAY_PROTOCOLS]
    node_tags = {str(o.get("tag") or "") for o in node_outs}
    if len(node_outs) != count:
        _add(errors, filename, f"node outbounds {len(node_outs)} != expected {count}")
    if "freedom" not in protocols:
        _add(errors, filename, "missing DIRECT/freedom outbound")
    if not isinstance(cfg.get("inbounds"), list) or not cfg.get("inbounds"):
        _add(errors, filename, "inbounds is empty")
    routing = cfg.get("routing")
    if not isinstance(routing, dict):
        _add(errors, filename, "routing is missing")
        return
    rules = routing.get("rules") or []
    balancers = routing.get("balancers") or []
    if not rules:
        _add(errors, filename, "routing.rules is empty")
    if not any(isinstance(r, dict) and r.get("outboundTag") == "DIRECT" for r in rules):
        _add(errors, filename, "routing rules missing DIRECT rule")
    if count <= 1:
        # submorph skips the balancer for a single node and routes directly to that outbound.
        if count == 1 and not any(
            isinstance(r, dict) and str(r.get("outboundTag") or "") in node_tags for r in rules
        ):
            _add(errors, filename, "single-node routing rule does not target the node outbound")
        return
    auto = next((b for b in balancers if isinstance(b, dict) and b.get("tag") == "AUTO"), None)
    if not auto:
        _add(errors, filename, "missing AUTO balancer")
    elif not (auto.get("selector") or []):
        _add(errors, filename, "AUTO balancer has an empty selector")
    if not any(isinstance(r, dict) and r.get("balancerTag") == "AUTO" for r in rules):
        _add(errors, filename, "routing rules never use AUTO balancer")


def _check_singbox(filename: str, cfg: dict, count: int, errors: list[str]) -> None:
    inbounds = cfg.get("inbounds") or []
    if not any(isinstance(i, dict) and i.get("type") == "mixed" for i in inbounds):
        _add(errors, filename, "missing mixed inbound")
    outbounds = cfg.get("outbounds")
    endpoints = cfg.get("endpoints") or []
    if not isinstance(outbounds, list):
        _add(errors, filename, "outbounds is not a list")
        return
    node_outs = [o for o in outbounds if isinstance(o, dict) and o.get("type") not in CONTROL_SINGBOX_TYPES]
    actual = len(node_outs) + (len(endpoints) if isinstance(endpoints, list) else 0)
    if actual != count:
        _add(errors, filename, f"node outbounds+endpoints {actual} != expected {count}")
    by_tag = {str(o.get("tag")): o for o in outbounds if isinstance(o, dict) and o.get("tag")}
    if count == 0:
        proxy = by_tag.get("PROXY")
        if not proxy or proxy.get("type") != "selector":
            _add(errors, filename, "empty config missing PROXY selector")
        return
    proxy = by_tag.get("PROXY")
    auto = by_tag.get("AUTO")
    if not proxy or proxy.get("type") != "selector":
        _add(errors, filename, "missing PROXY selector")
    elif "AUTO" not in (proxy.get("outbounds") or []):
        _add(errors, filename, "PROXY selector does not include AUTO")
    if not auto or auto.get("type") != "urltest":
        _add(errors, filename, "missing AUTO urltest group")
    elif not (auto.get("outbounds") or []):
        _add(errors, filename, "AUTO urltest group has no outbounds")
    route = cfg.get("route") or {}
    if route.get("final") != "PROXY":
        _add(errors, filename, f"route.final is {route.get('final')!r}, expected PROXY")
    if not route.get("auto_detect_interface"):
        _add(errors, filename, "route.auto_detect_interface is not enabled")
    rules = route.get("rules") or []
    has_cn_direct = any(
        isinstance(r, dict) and r.get("outbound") == "DIRECT"
        and "cn" in (r.get("domain_suffix") or [])
        for r in rules
    )
    if not has_cn_direct:
        _add(errors, filename, "route rules missing domain_suffix cn -> DIRECT")


def _decode_share_text(text: str, filename: str, errors: list[str]) -> tuple[int, str]:
    compact = "".join(text.split())
    if not compact:
        return 0, ""
    try:
        decoded = base64.b64decode(compact, validate=True).decode("utf-8")
    except Exception as exc:
        _add(errors, filename, f"invalid Base64/UTF-8 share subscription ({exc})")
        return 0, ""
    lines = [line.strip() for line in decoded.splitlines() if line.strip()]
    bad = [line for line in lines if "://" not in line]
    if bad:
        _add(errors, filename, f"{len(bad)} decoded lines are not share links")
    return len(lines), decoded


def validate_site(site: Path) -> tuple[bool, list[str], dict[str, int]]:
    """Validate all generated artifacts under *site*; returns ``(ok, errors, actual_counts)``."""
    errors: list[str] = []
    counts: dict[str, int] = {}
    site = Path(site)
    data = _load_json(site / "data.json", errors, "data.json")
    if not isinstance(data, dict):
        if data is not None:
            _add(errors, "data.json", "root must be an object")
        return False, errors, counts
    nodes = data.get("nodes")
    node_list = nodes if isinstance(nodes, list) else []
    alive = data.get("alive")
    if not isinstance(nodes, list) or not isinstance(alive, int) or alive != len(node_list):
        _add(errors, "data.json", f"alive {alive!r} does not match len(nodes) {len(node_list) if isinstance(nodes, list) else 'n/a'}")
        alive = len(node_list)
    outputs = data.get("outputs")
    formats = outputs.get("formats") if isinstance(outputs, dict) else None
    if not isinstance(formats, dict):
        _add(errors, "data.json", "missing outputs.formats metadata")
        formats = {}
    elif isinstance(outputs, dict) and outputs.get("total") != alive:
        _add(errors, "data.json", f"outputs.total {outputs.get('total')!r} != alive {alive}")

    for filename in REQUIRED_OUTPUTS:
        path = site / filename
        kind = OUTPUT_KINDS[filename]
        actual: int | None = None
        if kind == "clash":
            cfg = _load_yaml(path, errors, filename)
            if cfg is not None:
                proxies = cfg.get("proxies") or []
                actual = len(proxies) if isinstance(proxies, list) else 0
                counts[filename] = actual
                _check_clash_config(filename, cfg, actual, errors, full=(filename == "clash.yaml"))
        elif kind == "stash":
            cfg = _load_yaml(path, errors, filename)
            if cfg is not None:
                proxies = cfg.get("proxies") or []
                actual = len(proxies) if isinstance(proxies, list) else 0
                counts[filename] = actual
                _check_stash(filename, cfg, actual, errors)
        elif kind == "egern":
            cfg = _load_yaml(path, errors, filename)
            if cfg is not None:
                proxies = cfg.get("proxies") or []
                actual = len(proxies) if isinstance(proxies, list) else 0
                counts[filename] = actual
                _check_egern(filename, cfg, actual, errors)
        elif kind == "xray":
            cfg = _load_json(path, errors, filename)
            if cfg is not None:
                if not isinstance(cfg, dict):
                    _add(errors, filename, "root must be an object")
                else:
                    outbounds = cfg.get("outbounds") or []
                    if isinstance(outbounds, list):
                        actual = sum(
                            1 for o in outbounds
                            if isinstance(o, dict) and o.get("protocol") not in CONTROL_XRAY_PROTOCOLS
                        )
                        counts[filename] = actual
                    _check_xray(filename, cfg, actual or 0, errors)
        elif kind == "singbox":
            cfg = _load_json(path, errors, filename)
            if cfg is not None:
                if not isinstance(cfg, dict):
                    _add(errors, filename, "root must be an object")
                else:
                    outbounds = cfg.get("outbounds") or []
                    endpoints = cfg.get("endpoints") or []
                    if isinstance(outbounds, list):
                        actual = sum(
                            1 for o in outbounds
                            if isinstance(o, dict) and o.get("type") not in CONTROL_SINGBOX_TYPES
                        ) + (len(endpoints) if isinstance(endpoints, list) else 0)
                        counts[filename] = actual
                    _check_singbox(filename, cfg, actual or 0, errors)
        elif kind in ("surge", "surfboard", "quantumultx", "loon", "shadowrocket-config"):
            text = _read_text(path, errors, filename)
            if text is not None:
                sections = _parse_ini_sections(text)
                if kind == "quantumultx":
                    actual = len(_keyed_names(sections.get("server_local", [])))
                    counts[filename] = actual
                    _check_quantumultx(filename, text, actual, errors)
                else:
                    actual = len(_keyed_names(sections.get("Proxy", [])))
                    counts[filename] = actual
                    _check_client_conf(filename, text, actual, errors)
        elif kind == "uri":
            text = _read_text(path, errors, filename)
            if text is not None:
                lines = [line.strip() for line in text.splitlines() if line.strip()]
                actual = len(lines)
                counts[filename] = actual
                bad = [line for line in lines if "://" not in line]
                if bad:
                    _add(errors, filename, f"{len(bad)} lines are not share links")
        elif kind == "v2ray":
            text = _read_text(path, errors, filename)
            if text is not None:
                actual, decoded = _decode_share_text(text, filename, errors)
                counts[filename] = actual
                if filename == "shadowrocket.txt":
                    vpath = site / "v2ray.txt"
                    if vpath.exists():
                        vtext = vpath.read_text("utf-8")
                        if text != vtext:
                            _add(errors, filename, "must mirror v2ray.txt byte-for-byte")
        elif kind == "proxies":
            payload = _load_json(path, errors, filename)
            if payload is not None:
                if not isinstance(payload, dict):
                    _add(errors, filename, "root must be an object")
                else:
                    proxies = payload.get("proxies") or []
                    actual = len(proxies) if isinstance(proxies, list) else 0
                    counts[filename] = actual
                    if actual != alive:
                        _add(errors, filename, f"proxy count {actual} != alive {alive}")
                    if payload.get("version") != data.get("version"):
                        _add(errors, filename, "version differs from data.json")
                    if payload.get("generated_at") != data.get("generated_at"):
                        _add(errors, filename, "generated_at differs from data.json")
                    node_names = {str(n.get("name")) for n in node_list if isinstance(n, dict)}
                    proxy_names = {str(p.get("name")) for p in proxies if isinstance(p, dict)}
                    if proxy_names != node_names:
                        _add(errors, filename, "proxy names differ from data.json nodes")
        if actual is not None:
            _validate_meta(filename, formats, alive, actual, errors)

    # Page snapshot must be byte-for-byte semantically equal to data.json, and local assets must exist.
    index_path = site / "index.html"
    if index_path.exists():
        html = index_path.read_text("utf-8")
        marker = re.search(
            r'<script\b[^>]*\bid=["\']snapshot-data["\'][^>]*>(.*?)</script>', html, re.S,
        )
        if not marker:
            _add(errors, "index.html", "missing snapshot-data marker")
        else:
            try:
                embedded = json.loads(marker.group(1))
                if embedded != data:
                    _add(errors, "index.html", "embedded snapshot differs from data.json")
            except Exception as exc:
                _add(errors, "index.html", f"embedded snapshot is invalid JSON ({exc})")
        expected_version = str(data.get("version") or "")
        for raw_ref in re.findall(r'(?:src|href)=["\'](?:\./)?(assets/[^"\'#]+)["\']', html):
            rel, _, query = raw_ref.partition("?")
            if not (site / rel).exists():
                _add(errors, "index.html", f"referenced local asset is missing: {rel}")
            m_ver = re.search(r"(?:^|&)v=([^&]+)", query)
            got_ver = m_ver.group(1) if m_ver else ""
            if expected_version and got_ver != expected_version:
                _add(
                    errors, "index.html",
                    f"local asset version query mismatch: {rel} (expected ?v={expected_version}, got {got_ver or 'none'})",
                )
    else:
        _add(errors, "index.html", "missing page file")

    return not errors, errors, counts


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Validate generated NodePulse subscription artifacts")
    parser.add_argument("--site", default=str(Path(__file__).resolve().parent.parent / "site"))
    args = parser.parse_args(argv)
    ok, errors, counts = validate_site(Path(args.site))
    if not ok:
        print(f"selfcheck: FAILED ({len(errors)} issue(s))", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        return 1
    print(f"selfcheck: OK {len(counts)}/{len(REQUIRED_OUTPUTS)} outputs validated")
    for filename in REQUIRED_OUTPUTS:
        if filename in counts:
            print(f"  {filename}: {counts[filename]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
