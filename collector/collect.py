#!/usr/bin/env python3
"""NodePulse collector: pull public Clash subscriptions, probe nodes with Mihomo, publish site data."""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import hashlib
import ipaddress
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import yaml

CST = timezone(timedelta(hours=8))

# PyYAML 会把 "09" 这类全数字字符串裸写成 09，Mihomo 的 YAML 解析器再把它当数字读，
# 于是 REALITY short-id 被报 "invalid REALITY short ID"。这里给「看起来像数字/布尔」的字符串加引号。
_YAML_AMBIGUOUS = re.compile(
    r"^(?:[-+]?(?:[0-9][0-9_]*)(?:\.[0-9_]*)?(?:[eE][-+]?[0-9]+)?"
    r"|[-+]?0[xXoObB][0-9a-fA-F_]+|[-+]?\.(?:inf|nan)"
    r"|true|false|yes|no|on|off|null|~)$",
    re.I,
)


class _SafeDumper(yaml.SafeDumper):
    pass


def _represent_str(dumper, data):
    style = '"' if data and _YAML_AMBIGUOUS.match(data) else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", data, style=style)


_SafeDumper.add_representer(str, _represent_str)


def dump_yaml(data) -> str:
    return yaml.dump(data, Dumper=_SafeDumper, allow_unicode=True, sort_keys=False)

SOURCES = [
    {
        "name": "ermaozi/get_subscribe",
        "url": "https://raw.githubusercontent.com/ermaozi/get_subscribe/main/subscribe/clash.yml",
    },
    {
        "name": "anaer/Sub",
        "url": "https://raw.githubusercontent.com/anaer/Sub/main/clash.yaml",
    },
    {
        "name": "ripaojiedian/freenode",
        "url": "https://raw.githubusercontent.com/ripaojiedian/freenode/main/clash",
    },
    {
        "name": "chengaopan/AutoMergePublicNodes",
        "url": "https://raw.githubusercontent.com/chengaopan/AutoMergePublicNodes/master/list.yml",
    },
    {
        "name": "peasoft/NoMoreWalls",
        "url": "https://raw.githubusercontent.com/peasoft/NoMoreWalls/master/list.yml",
    },
    {
        "name": "zhangkaiitugithub/passcro",
        "url": "https://raw.githubusercontent.com/zhangkaiitugithub/passcro/main/speednodes.yaml",
    },
    {
        "name": "ermaozi01/free_clash_vpn",
        "url": "https://raw.githubusercontent.com/ermaozi01/free_clash_vpn/main/subscribe/clash.yml",
    },
    {
        "name": "mahdibland/V2RayAggregator",
        "url": "https://raw.githubusercontent.com/mahdibland/V2RayAggregator/master/Eternity.yml",
    },
    {
        "name": "ts-sf/fly",
        "url": "https://raw.githubusercontent.com/ts-sf/fly/main/clash",
    },
    {
        "name": "free18/v2ray",
        "url": "https://raw.githubusercontent.com/free18/v2ray/main/c.yaml",
    },
    # —— 0.0.7 扩充：GitHub 上仍在每日/每小时更新的公开 Clash 订阅仓库 ——
    {
        "name": "Barabama/FreeNodes",
        "url": "https://raw.githubusercontent.com/Barabama/FreeNodes/main/nodes/merged.yaml",
    },
    {
        "name": "Au1rxx/free-vpn-subscriptions",
        "url": "https://raw.githubusercontent.com/Au1rxx/free-vpn-subscriptions/main/output/clash.yaml",
    },
    {
        "name": "VPN-Subcription-Links/ClashX-V2Ray-TopFreeProxy",
        "url": "https://raw.githubusercontent.com/VPN-Subcription-Links/ClashX-V2Ray-TopFreeProxy/main/combine/clash.config.yaml",
    },
    {
        "name": "Ruk1ng001/freeSub",
        "url": "https://raw.githubusercontent.com/Ruk1ng001/freeSub/main/clash.yaml",
    },
    {
        "name": "shaoyouvip/free",
        "url": "https://raw.githubusercontent.com/shaoyouvip/free/main/mihomo.yaml",
    },
    {
        "name": "kooker/FreeSubsCheck",
        "url": "https://raw.githubusercontent.com/kooker/FreeSubsCheck/main/mihomo.yaml",
    },
    {
        "name": "haiwanai/free-nodes",
        "url": "https://raw.githubusercontent.com/haiwanai/free-nodes/main/sub.yaml",
    },
    {
        "name": "xyfqzy/free-nodes",
        "url": "https://raw.githubusercontent.com/xyfqzy/free-nodes/main/docs/subscriptions/clash.yaml",
    },
    {
        "name": "lemonnova/free-clash-nodes",
        "url": "https://raw.githubusercontent.com/lemonnova/free-clash-nodes/main/clash.yaml",
    },
    {
        "name": "awesome-vpn/awesome-vpn",
        "url": "https://raw.githubusercontent.com/awesome-vpn/awesome-vpn/master/clash.yaml",
    },
    {
        "name": "zhuhaiuk/free-nodes",
        "url": "https://raw.githubusercontent.com/zhuhaiuk/free-nodes/main/clash_config.yaml",
    },
    {
        "name": "ghostLL/free-nodes",
        "url": "https://raw.githubusercontent.com/ghostLL/free-nodes/main/subs/free-nodes.yaml",
    },
    {
        "name": "sunmiao4458/free-proxy-airport",
        "url": "https://raw.githubusercontent.com/sunmiao4458/free-proxy-airport/main/output/clash.yaml",
    },
    # —— 0.0.13 扩充：新一批每日更新的 Clash 仓库 + 分享链接（base64/vless:// 等）订阅 ——
    {
        "name": "looomix/Node-Configs",
        "url": "https://raw.githubusercontent.com/looomix/Node-Configs/main/configs/clash/config.yaml",
    },
    {
        "name": "0xRadikal/Free-v2ray-Configs",
        "url": "https://raw.githubusercontent.com/0xRadikal/Free-v2ray-Configs/main/heavy/clash.yaml",
    },
    {
        "name": "igareck/vpn-configs-for-russia",
        "url": "https://raw.githubusercontent.com/igareck/vpn-configs-for-russia/main/Export/Clash/GLOBAL/BLACK_VLESS_RUS_clash_global.yaml",
    },
    {
        "name": "rekt0ro/ProxyRift",
        "url": "https://raw.githubusercontent.com/rekt0ro/ProxyRift/main/subscriptions/all-clash.yaml",
    },
    {
        "name": "4n0nymou3/multi-proxy-config-fetcher",
        "url": "https://raw.githubusercontent.com/4n0nymou3/multi-proxy-config-fetcher/main/configs/clash_configs_all.yaml",
    },
    {
        "name": "cbusifabcap/daily_free_vpn",
        "url": "https://raw.githubusercontent.com/cbusifabcap/daily_free_vpn/main/sub/ClashMeta.yml",
    },
    {
        "name": "SnapdragonLee/SystemProxy",
        "url": "https://raw.githubusercontent.com/SnapdragonLee/SystemProxy/master/dist/clash_config_extra.yaml",
    },
    {
        "name": "freenodess/freenodess",
        "url": "https://raw.githubusercontent.com/freenodess/freenodess/main/nodes/clash.yaml",
    },
    {
        "name": "MustafaBaqer/VestraNet-Nodes",
        "url": "https://raw.githubusercontent.com/MustafaBaqer/VestraNet-Nodes/main/protocols/hy2.txt",
    },
    {
        "name": "Alirewa/V2ray-Configs",
        "url": "https://raw.githubusercontent.com/Alirewa/V2ray-Configs/main/config.txt",
    },
    {
        "name": "mfuu/FreeProxies",
        "url": "https://raw.githubusercontent.com/mfuu/FreeProxies/master/sub",
    },
    {
        "name": "Firmfox/Proxify",
        "url": "https://raw.githubusercontent.com/Firmfox/Proxify/main/v2ray_configs/separated_by_protocol/vless.txt",
    },
    # —— 0.0.17 扩充：第三批公开源（以分享链接订阅为主，补 3 个 Clash YAML） ——
    {
        "name": "jagger235711/V2rayCollector",
        "url": "https://raw.githubusercontent.com/jagger235711/V2rayCollector/main/results/mixed.txt",
    },
    {
        "name": "kort0881/vpn-vless-configs-russia",
        "url": "https://raw.githubusercontent.com/kort0881/vpn-vless-configs-russia/main/output/vless.txt",
    },
    {
        "name": "nikita29a/FreeProxyList",
        "url": "https://raw.githubusercontent.com/nikita29a/FreeProxyList/main/mirror/3.txt",
    },
    {
        "name": "ALIILAPRO/v2rayNG-Config",
        "url": "https://raw.githubusercontent.com/ALIILAPRO/v2rayNG-Config/main/sub.txt",
    },
    {
        "name": "AmazingCoderA/PypsCFG",
        "url": "https://raw.githubusercontent.com/AmazingCoderA/PypsCFG/main/output/merged_all.txt",
    },
    {
        "name": "pog7x/vpn-configs",
        "url": "https://raw.githubusercontent.com/pog7x/vpn-configs/master/githubmirror/1.txt",
    },
    {
        "name": "mirrorrepomagic/free-v2ray-public-list",
        "url": "https://raw.githubusercontent.com/mirrorrepomagic/free-v2ray-public-list/main/trojan_configs.txt",
    },
    {
        "name": "R3ZARAHIMI/tg-v2ray-configs-every2h",
        "url": "https://raw.githubusercontent.com/R3ZARAHIMI/tg-v2ray-configs-every2h/main/conf-week.txt",
    },
    {
        "name": "kasesm/Free-Config",
        "url": "https://raw.githubusercontent.com/kasesm/Free-Config/main/all_sub.txt",
    },
    {
        "name": "mehrdadmb2/V2ray_Sub",
        "url": "https://raw.githubusercontent.com/mehrdadmb2/V2ray_Sub/main/External.txt",
    },
    {
        "name": "Diversan313/apex-parser",
        "url": "https://raw.githubusercontent.com/Diversan313/apex-parser/main/subs/main/alive_bl.yaml",
    },
    {
        "name": "MahanKenway/Freedom-V2Ray",
        "url": "https://raw.githubusercontent.com/MahanKenway/Freedom-V2Ray/main/configs/mix.txt",
    },
    {
        "name": "svinakraft-maker/FlareFeed",
        "url": "https://raw.githubusercontent.com/svinakraft-maker/FlareFeed/main/public/ru.txt",
    },
    {
        "name": "lanzm/MetaFetch",
        "url": "https://raw.githubusercontent.com/lanzm/MetaFetch/master/list.meta.yml",
    },
    {
        "name": "share-daily/node",
        "url": "https://raw.githubusercontent.com/share-daily/node/main/clash.yaml",
    },
    {
        "name": "hamedcode/port-based-v2ray-configs",
        "url": "https://raw.githubusercontent.com/hamedcode/port-based-v2ray-configs/main/sub/vless.txt",
    },
    {
        "name": "myominn062-svg/mk-studio-vpn-service",
        "url": "https://raw.githubusercontent.com/myominn062-svg/mk-studio-vpn-service/main/ss_configs.txt",
    },
    {
        "name": "F0rc3Run/F0rc3Run",
        "url": "https://raw.githubusercontent.com/F0rc3Run/F0rc3Run/main/Special/Telegram.txt",
    },
    {
        "name": "MohammadBahemmat/V2ray-Collector",
        "url": "https://raw.githubusercontent.com/MohammadBahemmat/V2ray-Collector/main/all_servers.txt",
    },
    {
        "name": "LeilaoMi/AutoMergePublicNodes-Optimized",
        "url": "https://raw.githubusercontent.com/LeilaoMi/AutoMergePublicNodes-Optimized/main/output/global.yaml",
    },
]

# 订阅策略组里地区的展示顺序：常用的放前面，其余按节点数排序。
REGION_ORDER = [
    "HK", "TW", "JP", "SG", "US", "GB", "DE", "FR", "NL", "CA", "AU", "KR",
    "RU", "IN", "TR", "BR", "UA", "ES", "IT", "PL", "MX", "SE", "CH", "FI",
    "AR", "VN", "TH", "MY", "PH", "ID", "AE", "CN", "XX",
]
VERSION = "v0.1.0"
LITE_COUNT = 30
GEO_LOOKUP_LIMIT = 300
EXIT_CHECK_PER_REGION = 25
EXIT_CHECK_BATCH = 100

# 体检：每批交给同一个 Mihomo 实例的存活节点数（每个节点开一个本地 mixed 监听口用于取出口 IP）
QUALITY_BATCH = 50
# 体检里的服务连通测试：返回 200/204 即记为可通（只能说明「能打开」，不代表会员或全区解锁）
SERVICES = [
    {"id": "google", "name": "Google", "url": "https://www.google.com/generate_204"},
    {"id": "youtube", "name": "YouTube", "url": "https://www.youtube.com/"},
    {"id": "github", "name": "GitHub", "url": "https://github.com/"},
    {"id": "chatgpt", "name": "ChatGPT", "url": "https://chatgpt.com/"},
    {"id": "claude", "name": "Claude", "url": "https://claude.ai/"},
    {"id": "gemini", "name": "Gemini", "url": "https://gemini.google.com/"},
    {"id": "netflix", "name": "Netflix", "url": "https://www.netflix.com/title/81215567"},
    {"id": "disney", "name": "Disney+", "url": "https://www.disneyplus.com/"},
    {"id": "tiktok", "name": "TikTok", "url": "https://www.tiktok.com/"},
    {"id": "spotify", "name": "Spotify", "url": "https://open.spotify.com/"},
    {"id": "telegram", "name": "Telegram", "url": "https://telegram.org/"},
    {"id": "x", "name": "X", "url": "https://x.com/"},
]
SERVICE_IDS = [s["id"] for s in SERVICES]
FRAUD_RE = re.compile(r"Fraud Score:\s*(\d+)")

SUPPORTED_TYPES = {
    "vmess", "vless", "trojan", "ss", "ssr", "hysteria", "hysteria2",
    "tuic", "wireguard", "http", "socks5", "snell", "anytls",
}
SS_CIPHER_ALIASES = {
    "chacha20-poly1305": "chacha20-ietf-poly1305",
    "chacha20": "chacha20-ietf",
    "xchacha20-poly1305": "xchacha20-ietf-poly1305",
}
SS_CIPHERS = {
    "aes-128-gcm", "aes-192-gcm", "aes-256-gcm",
    "aes-128-cfb", "aes-192-cfb", "aes-256-cfb",
    "aes-128-ctr", "aes-192-ctr", "aes-256-ctr",
    "rc4-md5", "chacha20-ietf", "xchacha20",
    "chacha20-ietf-poly1305", "xchacha20-ietf-poly1305",
    "2022-blake3-aes-128-gcm", "2022-blake3-aes-256-gcm", "2022-blake3-chacha20-poly1305",
    "none",
}
SS2022_KEY_LEN = {
    "2022-blake3-aes-128-gcm": 16,
    "2022-blake3-aes-256-gcm": 32,
    "2022-blake3-chacha20-poly1305": 32,
}
VALID_FINGERPRINTS = {
    "chrome", "firefox", "safari", "ios", "android", "edge", "360", "qq", "random", "randomized",
}

REGIONS = [
    ("香港", "HK", ("香港", "Hong Kong", "HKG")),
    ("台湾", "TW", ("台湾", "台灣", "Taiwan", "TWN")),
    ("日本", "JP", ("日本", "Japan", "JPN", "东京", "大阪")),
    ("新加坡", "SG", ("新加坡", "狮城", "Singapore", "SGP")),
    ("美国", "US", ("美国", "美國", "United States", "USA", "洛杉矶", "纽约", "西雅图", "硅谷")),
    ("德国", "DE", ("德国", "德國", "Germany", "DEU", "法兰克福")),
    ("法国", "FR", ("法国", "法國", "France", "FRA")),
    ("英国", "GB", ("英国", "英國", "United Kingdom", "Britain", "GBR")),
    ("韩国", "KR", ("韩国", "韓國", "Korea", "KOR", "首尔")),
    ("加拿大", "CA", ("加拿大", "Canada", "CAN")),
    ("荷兰", "NL", ("荷兰", "荷蘭", "Netherlands", "NLD")),
    ("俄罗斯", "RU", ("俄罗斯", "俄羅斯", "Russia", "RUS")),
    ("印度", "IN", ("印度", "India", "IND")),
    ("澳大利亚", "AU", ("澳大利亚", "澳洲", "Australia", "AUS")),
    ("土耳其", "TR", ("土耳其", "Turkey", "TUR")),
    ("巴西", "BR", ("巴西", "Brazil", "BRA")),
    ("阿根廷", "AR", ("阿根廷", "Argentina", "ARG")),
    ("越南", "VN", ("越南", "Vietnam", "VNM")),
    ("泰国", "TH", ("泰国", "泰國", "Thailand", "THA")),
    ("马来西亚", "MY", ("马来西亚", "馬來西亞", "Malaysia", "MYS")),
    ("菲律宾", "PH", ("菲律宾", "菲律賓", "Philippines", "PHL")),
    ("印尼", "ID", ("印尼", "印度尼西亚", "Indonesia", "IDN")),
    ("波兰", "PL", ("波兰", "波蘭", "Poland", "POL")),
    ("意大利", "IT", ("意大利", "Italy", "ITA")),
    ("墨西哥", "MX", ("墨西哥", "Mexico", "MEX")),
    ("芬兰", "FI", ("芬兰", "Finland", "FIN")),
    ("瑞典", "SE", ("瑞典", "Sweden", "SWE")),
    ("瑞士", "CH", ("瑞士", "Switzerland", "CHE")),
    ("西班牙", "ES", ("西班牙", "Spain", "ESP")),
    ("乌克兰", "UA", ("乌克兰", "Ukraine", "UKR")),
    ("阿联酋", "AE", ("阿联酋", "UAE", "United Arab Emirates")),
]

FLAG_ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
CODE_NAMES = {code: zh for zh, code, _ in REGIONS}
# 地区归属兜底用的补充中文名：ip-api / ipwho.is 对 REGIONS 之外的国家也会返回中文名，但同一个国家偶尔出现
# 两种写法（如 IE 的「爱尔兰」与「爱尔兰共和国」），统一在这里翻译，保证同一代码只有一个地区名。
EXTRA_CODE_NAMES = {
    "CN": "中国", "IE": "爱尔兰", "BE": "比利时", "LU": "卢森堡", "EE": "爱沙尼亚", "LV": "拉脱维亚", "LT": "立陶宛",
    "SK": "斯洛伐克", "SI": "斯洛文尼亚", "HR": "克罗地亚", "RS": "塞尔维亚", "BA": "波黑", "ME": "黑山",
    "MK": "北马其顿", "AL": "阿尔巴尼亚", "MD": "摩尔多瓦", "NO": "挪威", "IS": "冰岛", "GR": "希腊",
    "CY": "塞浦路斯", "MT": "马耳他", "BG": "保加利亚", "CZ": "捷克", "AT": "奥地利", "PT": "葡萄牙",
    "RO": "罗马尼亚", "HU": "匈牙利", "NZ": "新西兰", "IL": "以色列", "ZA": "南非", "EG": "埃及",
    "NG": "尼日利亚", "KE": "肯尼亚", "CM": "喀麦隆", "KZ": "哈萨克斯坦", "KH": "柬埔寨", "LK": "斯里兰卡",
    "NP": "尼泊尔", "PE": "秘鲁", "EC": "厄瓜多尔", "CO": "哥伦比亚", "CL": "智利", "CR": "哥斯达黎加",
    "PA": "巴拿马", "UY": "乌拉圭", "PY": "巴拉圭", "BO": "玻利维亚", "GT": "危地马拉", "DO": "多米尼加",
    "BY": "白俄罗斯", "GE": "格鲁吉亚", "AM": "亚美尼亚", "AZ": "阿塞拜疆", "UZ": "乌兹别克斯坦",
    "MN": "蒙古", "BD": "孟加拉国", "PK": "巴基斯坦", "MM": "缅甸", "LA": "老挝", "BN": "文莱",
    "MO": "澳门", "QA": "卡塔尔", "KW": "科威特", "SA": "沙特阿拉伯", "BH": "巴林", "JO": "约旦",
    "LB": "黎巴嫩", "IQ": "伊拉克", "IR": "伊朗", "OM": "阿曼", "MA": "摩洛哥", "TN": "突尼斯",
    "DZ": "阿尔及利亚", "GH": "加纳", "ET": "埃塞俄比亚", "TZ": "坦桑尼亚", "UG": "乌干达", "ZW": "津巴布韦",
    "ZM": "赞比亚", "MZ": "莫桑比克", "AO": "安哥拉", "SN": "塞内加尔", "MU": "毛里求斯", "MG": "马达加斯加",
    "JM": "牙买加", "PR": "波多黎各", "CU": "古巴",
}


def now_cst() -> datetime:
    return datetime.now(CST)


def flag_from_name(name: str) -> str | None:
    """Extract a country code from a regional-indicator flag emoji, if present."""
    chars = [c for c in name if 0x1F1E6 <= ord(c) <= 0x1F1FF]
    if len(chars) >= 2:
        a = chr(ord(chars[0]) - 0x1F1E6 + ord("A"))
        b = chr(ord(chars[1]) - 0x1F1E6 + ord("A"))
        code = a + b
        if code in CODE_NAMES:
            return code
    return None


def detect_region(name: str) -> tuple[str, str, str]:
    code = flag_from_name(name)
    if not code:
        for _zh, c, words in REGIONS:
            if any(w in name for w in words):
                code = c
                break
    if not code:
        # Avoid matching short codes inside unrelated words.
        for _zh, c, _words in REGIONS:
            if re.search(rf"(?<![A-Za-z]){re.escape(c)}(?![A-Za-z])", name, re.I):
                code = c
                break
    if not code:
        return "其他", "XX", "🌐"
    zh = CODE_NAMES.get(code, code)
    flag = chr(0x1F1E6 + ord(code[0]) - 65) + chr(0x1F1E6 + ord(code[1]) - 65)
    return zh, code, flag


def flag_for_code(code: str) -> str:
    code = (code or "").upper()
    if len(code) == 2 and all("A" <= c <= "Z" for c in code):
        return chr(0x1F1E6 + ord(code[0]) - 65) + chr(0x1F1E6 + ord(code[1]) - 65)
    return "🌐"


def region_from_code(code: str) -> tuple[str, str, str] | None:
    """ISO 国家码 → (中文名, 码, 国旗)；不认识的代码返回 None。"""
    code = (code or "").strip().upper()
    if not re.fullmatch(r"[A-Z]{2}", code) or code == "XX":
        return None
    zh = CODE_NAMES.get(code) or EXTRA_CODE_NAMES.get(code) or code
    return zh, code, flag_for_code(code)


def ip_api_batch(ips: list[str], fields: str, timeout: int = 10) -> list[dict]:
    """Query ip-api.com's free batch endpoint; returns one dict per input IP ({} on failure).

    Each chunk is tried twice. After two consecutive chunk failures the service is treated as down,
    and the remaining IPs come back as {} immediately so the caller can fall back to another provider
    instead of stalling on timeouts for minutes.
    """
    out: list[dict] = []
    consec_fail = 0
    down = False
    for i in range(0, len(ips), 100):
        chunk = ips[i:i + 100]
        if down:
            out.extend({} for _ in chunk)
            continue
        ok = False
        last_err: Exception | None = None
        for attempt in range(2):
            try:
                req = urllib.request.Request(
                    f"http://ip-api.com/batch?fields={fields}&lang=zh-CN",
                    data=json.dumps(chunk).encode("utf-8"),
                    headers={"Content-Type": "application/json", "User-Agent": f"NodePulse/{VERSION}"},
                )
                with urllib.request.urlopen(req, timeout=timeout) as r:
                    rows = json.loads(r.read().decode("utf-8"))
                if isinstance(rows, list) and len(rows) == len(chunk):
                    out.extend(row if isinstance(row, dict) else {} for row in rows)
                    ok = True
                    break
                last_err = ValueError(f"unexpected batch response ({type(rows).__name__})")
            except Exception as exc:
                last_err = exc
            time.sleep(0.6 if attempt == 0 else 0)
        if ok:
            consec_fail = 0
        else:
            print(f"ip-api batch failed: {type(last_err).__name__}: {last_err}"[:200], file=sys.stderr)
            out.extend({} for _ in chunk)
            consec_fail += 1
            if consec_fail >= 2:
                down = True
    return out


def ipwho_lookup(ips: list[str], workers: int = 12, timeout: float = 8.0) -> dict[str, dict]:
    """Fallback geolocation via ipwho.is (HTTPS, no key); returns ip-api-shaped rows. Best effort."""
    if not ips:
        return {}
    headers = {"User-Agent": f"NodePulse/{VERSION} (+https://github.com/badhope/nodepulse)"}

    def one(ip: str) -> tuple[str, dict]:
        try:
            r = requests.get(f"https://ipwho.is/{ip}", timeout=timeout, headers=headers)
            if r.status_code != 200:
                return ip, {}
            d = r.json()
            if not isinstance(d, dict) or not d.get("success") or not d.get("country_code"):
                return ip, {}
            conn = d.get("connection") or {}
            asn = conn.get("asn")
            org = str(conn.get("org") or conn.get("isp") or "")
            return ip, {
                "status": "success",
                "country": d.get("country") or "",
                "countryCode": str(d.get("country_code") or "").upper(),
                "isp": str(conn.get("isp") or org),
                "org": org,
                "as": (f"AS{asn} {org}".strip() if asn else ""),
                "asname": org,
                "proxy": False,
                "hosting": str(conn.get("type") or "").lower() == "hosting",
                "mobile": False,
                "query": ip,
                "_via": "ipwho.is",
            }
        except Exception:
            return ip, {}

    out: dict[str, dict] = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(ips))) as ex:
        for ip, row in ex.map(one, ips):
            if row:
                out[ip] = row
    return out


def locate_ips(ips: list[str], fields: str) -> list[dict]:
    """ip-api batch first; whatever it fails to answer is retried through ipwho.is."""
    rows = ip_api_batch(ips, fields)
    missing = [ip for ip, row in zip(ips, rows) if row.get("status") != "success"]
    if missing:
        fb = ipwho_lookup(missing)
        print(f"ip-api missed {len(missing)}/{len(ips)} IPs, ipwho.is answered {len(fb)}")
        rows = [
            (fb.get(ip) or row) if row.get("status") != "success" else row
            for ip, row in zip(ips, rows)
        ]
    return rows


def geolocate_servers(servers: list[str]) -> dict[str, tuple[str, str, str]]:
    """Fill in regions for nodes whose names don't say where they are (ip-api batch, ipwho.is fallback)."""
    if not servers:
        return {}
    host_to_ip: dict[str, str] = {}
    for server in servers:
        s = str(server or "").strip().strip("[]")
        try:
            ip = str(ipaddress.ip_address(s))
        except ValueError:
            try:
                ip = socket.gethostbyname(s)
            except Exception:
                continue
        try:
            if not ipaddress.ip_address(ip).is_global:
                continue
        except ValueError:
            continue
        host_to_ip[s] = ip
    unique_ips = sorted(set(host_to_ip.values()))
    geo_by_ip: dict[str, tuple[str, str, str]] = {}
    rows = locate_ips(unique_ips, "status,country,countryCode")
    for ip, row in zip(unique_ips, rows):
        if row.get("status") == "success" and row.get("countryCode"):
            code = str(row["countryCode"]).upper()
            zh = CODE_NAMES.get(code) or EXTRA_CODE_NAMES.get(code) or str(row.get("country") or code)
            if code == "TW":
                zh = "台湾"
            elif code == "HK":
                zh = "香港"
            geo_by_ip[ip] = (zh, code, flag_for_code(code))
    return {host: geo_by_ip[ip] for host, ip in host_to_ip.items() if ip in geo_by_ip}


def is_public_server(server: str) -> bool:
    s = (server or "").strip().strip("[]")
    if not s or s.lower() in {"localhost", "0.0.0.0", "::", "::1"}:
        return False
    if s.endswith(".local") or s.endswith(".lan"):
        return False
    try:
        ip = ipaddress.ip_address(s)
        return ip.is_global
    except ValueError:
        return True


# —— 0.0.13：分享链接（vless:// vmess:// trojan:// ss:// hysteria2:// tuic://）解析为 Clash 节点 ——
LINK_RE = re.compile(r"(?:vless|vmess|trojan|ss|ssr|hysteria2|hy2|tuic)://[^\s\"'<>]+")


def _b64d(s: str) -> bytes:
    s = s.strip().replace("-", "+").replace("_", "/")
    return base64.b64decode(s + "=" * (-len(s) % 4), validate=False)


def _to_int(v, default: int = 0) -> int:
    try:
        return int(str(v).strip())
    except Exception:
        return default


def _link_name(raw: str, fallback: str) -> str:
    return (urllib.parse.unquote(raw or "").replace("\n", " ").strip() or fallback)[:80]


def _stream_opts(p: dict, net: str, path: str, host: str, service: str = "") -> None:
    if net == "ws":
        p["network"] = "ws"
        opts: dict = {"path": path or "/"}
        if host:
            opts["headers"] = {"Host": host}
        p["ws-opts"] = opts
    elif net == "grpc":
        p["network"] = "grpc"
        p["grpc-opts"] = {"grpc-service-name": service or path or host or ""}
    elif net in ("h2", "http") and p["type"] == "vmess":
        p["network"] = "h2"
        p["h2-opts"] = {"host": [host] if host else [], "path": path or "/"}


def parse_vmess(link: str) -> dict | None:
    body = link[len("vmess://"):].split("#")[0].strip()
    try:
        j = json.loads(_b64d(body).decode("utf-8", errors="ignore"))
    except Exception:
        return None
    if not isinstance(j, dict):
        return None
    add, port = str(j.get("add") or "").strip(), _to_int(j.get("port"))
    if not add or not port or not j.get("id"):
        return None
    p = {
        "name": _link_name(str(j.get("ps") or ""), f"vmess-{add}:{port}"), "type": "vmess", "server": add,
        "port": port, "uuid": str(j.get("id")), "alterId": _to_int(j.get("aid")),
        "cipher": str(j.get("scy") or "auto") or "auto", "udp": True,
    }
    host, path = str(j.get("host") or ""), str(j.get("path") or "")
    _stream_opts(p, str(j.get("net") or "tcp").lower(), path, host)
    tls = str(j.get("tls") or "").lower()
    if tls in ("tls", "1", "true", "reality"):
        p["tls"] = True
        sni = str(j.get("sni") or host or "")
        if sni:
            p["servername"] = sni
        p["skip-cert-verify"] = True
    fp = str(j.get("fp") or "").strip()
    if fp:
        p["client-fingerprint"] = fp
    return p


def _url_query(u) -> dict:
    return urllib.parse.parse_qs(u.query)


def _qget(q: dict, key: str) -> str:
    return (q.get(key) or [""])[0].strip()


def parse_vless(link: str) -> dict | None:
    u = urllib.parse.urlsplit(link)
    if not u.hostname or not u.port or not u.username:
        return None
    q = _url_query(u)
    sec = _qget(q, "security").lower()
    p = {
        "name": _link_name(u.fragment, f"vless-{u.hostname}:{u.port}"), "type": "vless", "server": u.hostname,
        "port": _to_int(u.port), "uuid": urllib.parse.unquote(u.username), "udp": True,
    }
    flow = _qget(q, "flow")
    if flow:
        p["flow"] = flow
    if sec in ("tls", "reality", "xtls"):
        p["tls"] = True
        sni = _qget(q, "sni") or _qget(q, "peer") or _qget(q, "host")
        if sni:
            p["servername"] = sni
        p["skip-cert-verify"] = True
        p["client-fingerprint"] = _qget(q, "fp") or "chrome"
    if sec == "reality":
        pbk = _qget(q, "pbk")
        if not pbk:
            return None
        p["reality-opts"] = {"public-key": pbk, "short-id": _qget(q, "sid")}
    _stream_opts(p, (_qget(q, "type") or "tcp").lower(), urllib.parse.unquote(_qget(q, "path")),
                 _qget(q, "host"), _qget(q, "serviceName"))
    alpn = _qget(q, "alpn")
    if alpn:
        p["alpn"] = [x for x in alpn.split(",") if x]
    return p


def parse_trojan(link: str) -> dict | None:
    u = urllib.parse.urlsplit(link)
    if not u.hostname or not u.port or not u.username:
        return None
    q = _url_query(u)
    p = {
        "name": _link_name(u.fragment, f"trojan-{u.hostname}:{u.port}"), "type": "trojan", "server": u.hostname,
        "port": _to_int(u.port), "password": urllib.parse.unquote(u.username), "udp": True,
        "sni": _qget(q, "sni") or _qget(q, "peer") or u.hostname, "skip-cert-verify": True,
    }
    _stream_opts(p, (_qget(q, "type") or "tcp").lower(), urllib.parse.unquote(_qget(q, "path")),
                 _qget(q, "host"), _qget(q, "serviceName"))
    fp = _qget(q, "fp")
    if fp:
        p["client-fingerprint"] = fp
    alpn = _qget(q, "alpn")
    if alpn:
        p["alpn"] = [x for x in alpn.split(",") if x]
    return p


def parse_ss(link: str) -> dict | None:
    body, _, frag = link[len("ss://"):].partition("#")
    body = body.split("?")[0]
    if "@" in body:
        userinfo, hostport = body.rsplit("@", 1)
        try:
            method_pw = userinfo if ":" in userinfo else _b64d(userinfo).decode("utf-8", errors="ignore")
        except Exception:
            return None
    else:
        try:
            dec = _b64d(body).decode("utf-8", errors="ignore")
        except Exception:
            return None
        if "@" not in dec:
            return None
        method_pw, hostport = dec.rsplit("@", 1)
        hostport = hostport.split("?")[0]
    if ":" not in method_pw or ":" not in hostport:
        return None
    method, pw = method_pw.split(":", 1)
    host, port_s = hostport.rsplit(":", 1)
    host = host.strip("[]").strip()
    m = re.match(r"\d+", port_s.strip().rstrip("/"))
    port = _to_int(m.group(0)) if m else 0
    if not host or not port or not method.strip():
        return None
    return {
        "name": _link_name(frag, f"ss-{host}:{port}"), "type": "ss", "server": host, "port": port,
        "cipher": method.strip(), "password": pw, "udp": True,
    }


def parse_hysteria2(link: str) -> dict | None:
    u = urllib.parse.urlsplit(link)
    if not u.hostname or not u.port:
        return None
    q = _url_query(u)
    pwd = urllib.parse.unquote(u.username or "") or _qget(q, "password") or _qget(q, "auth")
    if not pwd:
        return None
    return {
        "name": _link_name(u.fragment, f"hy2-{u.hostname}:{u.port}"), "type": "hysteria2", "server": u.hostname,
        "port": _to_int(u.port), "password": pwd, "sni": _qget(q, "sni") or _qget(q, "peer") or u.hostname,
        "skip-cert-verify": True,
    }


def parse_tuic(link: str) -> dict | None:
    u = urllib.parse.urlsplit(link)
    if not u.hostname or not u.port or not u.username:
        return None
    q = _url_query(u)
    return {
        "name": _link_name(u.fragment, f"tuic-{u.hostname}:{u.port}"), "type": "tuic", "server": u.hostname,
        "port": _to_int(u.port), "uuid": urllib.parse.unquote(u.username),
        "password": urllib.parse.unquote(u.password or ""), "sni": _qget(q, "sni") or u.hostname,
        "skip-cert-verify": True, "udp-relay-mode": "native", "congestion-controller": "bbr",
    }


LINK_PARSERS = {
    "vmess": parse_vmess, "vless": parse_vless, "trojan": parse_trojan, "ss": parse_ss,
    "hysteria2": parse_hysteria2, "hy2": parse_hysteria2, "tuic": parse_tuic,
}


def parse_share_links(text: str) -> list[dict]:
    """把一行行 vless:// / vmess:// / trojan:// / ss:// / hysteria2:// 分享链接转成 Clash 代理字典。"""
    rows: list[dict] = []
    for m in LINK_RE.finditer(text or ""):
        fn = LINK_PARSERS.get(m.group(0).split("://", 1)[0])
        if not fn:
            continue
        try:
            p = fn(m.group(0))
        except Exception:
            p = None
        if isinstance(p, dict) and p.get("server") and p.get("port"):
            rows.append(p)
    return rows


def decode_possible_base64(text: str) -> str | None:
    compact = "".join(text.split())
    if len(compact) < 24:
        return None
    try:
        raw = base64.b64decode(compact + "=" * (-len(compact) % 4), validate=False)
        out = raw.decode("utf-8", errors="ignore")
        return out if ("proxies:" in out or "://" in out) else None
    except Exception:
        return None


def fetch_source(src: dict, timeout: int = 30, attempts: int = 3) -> tuple[list[dict], dict]:
    info = {"name": src["name"], "url": src["url"], "ok": False, "count": 0, "error": ""}
    text: str | None = None
    last_exc: Exception | None = None
    for attempt in range(attempts):
        try:
            r = requests.get(
                src["url"],
                timeout=timeout,
                headers={"User-Agent": f"NodePulse/{VERSION} (+https://github.com/badhope/nodepulse)"},
            )
            r.raise_for_status()
            text = r.text
            break
        except Exception as exc:
            # raw.githubusercontent.com occasionally answers 503 "Backend.max_conn reached" under bursts;
            # back off a little and try again before giving up on this source for the round.
            last_exc = exc
            if attempt < attempts - 1:
                time.sleep(1.5 * (attempt + 1))
    if text is None:
        info["error"] = f"{type(last_exc).__name__}: {last_exc}"[:240]
        return [], info
    try:
        rows: list[dict] = []
        fmt = ""
        try:
            data = yaml.safe_load(text)
        except Exception:
            data = None
        if not isinstance(data, dict) or not isinstance(data.get("proxies"), list):
            # Some public feeds wrap the list under a different key.
            if isinstance(data, dict):
                candidates = [v for v in data.values() if isinstance(v, list) and v and isinstance(v[0], dict)]
                proxies = candidates[0] if len(candidates) == 1 else []
                fmt = "yaml"
            else:
                proxies = []
        else:
            proxies = data["proxies"]
            fmt = "yaml"
        for item in proxies:
            if isinstance(item, dict) and item.get("server"):
                rows.append({k: v for k, v in item.items() if k not in ("dialer-proxy", "interface-name")})
        if not rows:
            # 0.0.13：不是 Clash YAML 时，按分享链接订阅再试一次（原文或 base64 解码后的 vless:// / vmess:// 等）。
            rows = parse_share_links(text)
            fmt = "links" if rows else fmt
            decoded = decode_possible_base64(text)
            if decoded:
                if not rows and "proxies:" in decoded:
                    try:
                        d2 = yaml.safe_load(decoded)
                    except Exception:
                        d2 = None
                    if isinstance(d2, dict) and isinstance(d2.get("proxies"), list):
                        rows = [
                            {k: v for k, v in item.items() if k not in ("dialer-proxy", "interface-name")}
                            for item in d2["proxies"] if isinstance(item, dict) and item.get("server")
                        ]
                        fmt = "b64-yaml"
                if not rows:
                    rows = parse_share_links(decoded)
                    fmt = "links" if rows else fmt
        info["ok"] = True
        info["count"] = len(rows)
        if fmt:
            info["fmt"] = fmt
        return rows, info
    except Exception as exc:
        info["error"] = f"{type(exc).__name__}: {exc}"[:240]
        return [], info


def normalize_proxies(rows_by_source: list[list[dict]], limit: int = 90000) -> list[dict]:
    merged: list[dict] = []
    seen: set[str] = set()
    used_names: dict[str, int] = {}
    for rows in rows_by_source:
        for p in rows:
            typ = str(p.get("type") or "").lower()
            server = str(p.get("server") or "").strip()
            port = p.get("port")
            if typ not in SUPPORTED_TYPES or not server or not is_public_server(server):
                continue
            try:
                port = int(port)
            except (TypeError, ValueError):
                continue
            if not (0 < port < 65536):
                continue
            clean = dict(p)
            clean["type"] = typ
            clean["server"] = server
            clean["port"] = port
            # 少数源写的是别名/旧参数，Mihomo 会直接拒绝启动：能的就地改正，不能的提前剔除，省得探测阶段反复重启。
            if typ == "ss":
                cipher = str(clean.get("cipher") or "").strip().lower()
                cipher = SS_CIPHER_ALIASES.get(cipher, cipher)
                if cipher not in SS_CIPHERS:
                    continue
                need = SS2022_KEY_LEN.get(cipher)
                if need:
                    try:
                        key = base64.b64decode(str(clean.get("password") or "") + "===", validate=False)
                    except Exception:
                        key = b""
                    if len(key) != need:
                        continue
                clean["cipher"] = cipher
            elif typ == "vmess":
                # 分享链接解析偶尔给出 cipher: null / tls 这类非法值，Mihomo 会直接拒绝启动；统一改回 auto。
                cipher = str(clean.get("cipher") or "").strip().lower()
                if cipher not in ("auto", "aes-128-gcm", "chacha20-poly1305", "none", "zero"):
                    clean["cipher"] = "auto"
            elif typ == "vless":
                flow = str(clean.get("flow") or "").strip()
                if flow and flow != "xtls-rprx-vision":
                    continue
            fp = clean.get("client-fingerprint")
            if fp is not None and str(fp).strip().lower() not in VALID_FINGERPRINTS:
                clean["client-fingerprint"] = "chrome"
            # REALITY 的 short-id 必须是 ≤16 位偶数长度十六进制；带了非法值的节点会让 Mihomo 拒绝启动，这里统一清洗。
            ro = clean.get("reality-opts")
            if isinstance(ro, dict):
                sid = str(ro.get("short-id") or "")
                if len(sid) > 16 or len(sid) % 2 or any(c not in "0123456789abcdefABCDEF" for c in sid):
                    ro = dict(ro)
                    ro["short-id"] = ""
                    clean["reality-opts"] = ro
                if not clean.get("client-fingerprint"):
                    clean["client-fingerprint"] = "chrome"
                # REALITY 的 public-key 必须是 32 字节 base64url；分享链接里偶尔解析出乱码，留着会让 Mihomo 整体拒绝启动。
                pbk = str(ro.get("public-key") or "").strip()
                try:
                    ok_pbk = bool(pbk) and len(base64.urlsafe_b64decode(pbk + "=" * (-len(pbk) % 4))) == 32
                except Exception:
                    ok_pbk = False
                if not ok_pbk:
                    continue
            name = str(clean.get("name") or "").replace("\n", " ").strip()[:80]
            base_name = name or f"{typ}-{server}:{port}"
            used = used_names.get(base_name, 0) + 1
            used_names[base_name] = used
            if used > 1:
                suffix = f" · {used}"
                clean["name"] = base_name[:80 - len(suffix)] + suffix
            else:
                clean["name"] = base_name
            fingerprint = json.dumps(
                {k: v for k, v in clean.items() if k != "name"},
                ensure_ascii=False, sort_keys=True, default=str,
            )
            digest = hashlib.sha1(fingerprint.encode("utf-8")).hexdigest()
            if digest in seen:
                continue
            seen.add(digest)
            merged.append(clean)
            if len(merged) >= limit:
                return merged
    return merged


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def probe_config(proxies: list[dict], ctrl_port: int, mixed_port: int) -> dict:
    names = [p["name"] for p in proxies]
    return {
        "mixed-port": mixed_port,
        "allow-lan": False,
        "bind-address": "127.0.0.1",
        "mode": "rule",
        "log-level": "warning",
        "ipv6": False,
        "unified-delay": True,
        "tcp-concurrent": True,
        "find-process-mode": "off",
        "external-controller": f"127.0.0.1:{ctrl_port}",
        "secret": "",
        "dns": {
            "enable": True,
            "ipv6": False,
            "enhanced-mode": "fake-ip",
            "fake-ip-range": "198.18.0.1/16",
            "default-nameserver": ["223.5.5.5", "119.29.29.29"],
            "nameserver": ["223.5.5.5", "119.29.29.29"],
            "proxy-server-nameserver": ["223.5.5.5", "119.29.29.29"],
            "fake-ip-filter": ["*.lan", "*.local"],
        },
        "proxies": proxies,
        "proxy-groups": [{"name": "PROBE", "type": "select", "proxies": names}],
        "rules": ["MATCH,DIRECT"],
    }


def wait_controller(ctrl_port: int, proc: subprocess.Popen, timeout: float = 25.0) -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            return False
        try:
            r = requests.get(f"http://127.0.0.1:{ctrl_port}/version", timeout=1)
            if r.status_code == 200:
                return True
        except Exception:
            pass
        time.sleep(0.35)
    return False


def probe_nodes(proxies: list[dict], mihomo_bin: str, timeout_ms: int = 4000, workers: int = 192) -> tuple[list[dict], str]:
    """Start a throwaway Mihomo, probe every proxy, and tolerate a few malformed entries.

    A single unparsable proxy would normally make Mihomo refuse to start. When that
    happens we drop the proxy named in the error log and retry, instead of losing
    the whole refresh.
    """
    active = list(proxies)
    tmpdir = Path(tempfile.mkdtemp(prefix="nodepulse-"))
    cfg_path = tmpdir / "probe.yaml"
    log_path = tmpdir / "mihomo.log"
    ctrl_port = free_port()
    mixed_port = free_port()
    proc: subprocess.Popen | None = None
    dropped = 0
    try:
        for _attempt in range(15):
            cfg_path.write_text(
                dump_yaml(probe_config(active, ctrl_port, mixed_port)),
                encoding="utf-8",
            )
            with open(log_path, "wb") as log:
                proc = subprocess.Popen(
                    [mihomo_bin, "-f", str(cfg_path), "-d", str(tmpdir)],
                    stdout=log, stderr=subprocess.STDOUT,
                )
            if wait_controller(ctrl_port, proc, timeout=35.0):
                break
            tail = log_path.read_text("utf-8", errors="ignore")[-2000:]
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=3)
                except Exception:
                    proc.kill()
            proc = None
            # Mihomo 的报错形如 `proxy 29413: vmess: unsupported security type: null`，数字是 0 基下标；
            # 个别版本会写节点名，所以两种都认。
            bad = None
            m_idx = re.search(r"proxy (\d+):", tail)
            if m_idx:
                idx = int(m_idx.group(1))
                if 0 <= idx < len(active):
                    bad = active[idx]
            if bad is None:
                hit = [p for p in active if p.get("name") and p["name"] in tail]
                if hit:
                    # Drop the longest matching name first; names are usually descriptive.
                    bad = max(hit, key=lambda x: len(x["name"]))
            if bad is None or len(active) <= 1:
                return [], f"mihomo failed to start: {tail[-600:]}"
            active = [p for p in active if p is not bad]
            dropped += 1
        else:
            return [], "mihomo failed to start after dropping too many invalid proxies"

        if dropped:
            print(f"dropped {dropped} invalid proxies before probing")

        try:
            test_url = "https://www.gstatic.com/generate_204"

            def test_one(name: str) -> dict | None:
                q = urllib.parse.quote(name, safe="")
                u = (f"http://127.0.0.1:{ctrl_port}/proxies/{q}/delay"
                     f"?timeout={timeout_ms}&url={urllib.parse.quote(test_url, safe='')}")
                try:
                    r = requests.get(u, timeout=timeout_ms / 1000 + 2.5)
                    if r.status_code != 200:
                        return None
                    delay = r.json().get("delay")
                    if isinstance(delay, (int, float)) and delay > 0:
                        return {"name": name, "delay_ms": int(delay)}
                except Exception:
                    return None
                return None

            results: list[dict] = []
            total = len(active)
            done = 0
            last_report = time.time()
            with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
                futs = [ex.submit(test_one, p["name"]) for p in active]
                for fut in concurrent.futures.as_completed(futs):
                    r = fut.result()
                    done += 1
                    if r:
                        results.append(r)
                    # 3 万级候选探测要跑好几分钟，定期报进度，方便在 Actions 日志里判断卡没卡。
                    if time.time() - last_report >= 20:
                        last_report = time.time()
                        print(f"probing {done}/{total} alive={len(results)}", flush=True)
            return results, ""
        finally:
            if proc is not None:
                try:
                    proc.terminate()
                    proc.wait(timeout=4)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
    finally:
        shutil.rmtree(tmpdir, ignore_errors=True)


def trace_exit(port: int, timeout: float = 10.0) -> dict | None:
    """Ask Cloudflare's trace endpoint through a node's local listener for its real exit IP."""
    sess = requests.Session()
    sess.trust_env = False
    proxy = {"http": f"http://127.0.0.1:{port}", "https": f"http://127.0.0.1:{port}"}
    for url in ("https://www.cloudflare.com/cdn-cgi/trace", "https://cloudflare.com/cdn-cgi/trace"):
        try:
            r = sess.get(url, proxies=proxy, timeout=timeout)
            if r.status_code != 200:
                continue
            data: dict[str, str] = {}
            for line in r.text.splitlines():
                if "=" in line:
                    k, v = line.split("=", 1)
                    data[k.strip()] = v.strip()
            ip = data.get("ip") or ""
            if ip:
                return {"ip": ip, "loc": (data.get("loc") or "").upper(), "colo": data.get("colo") or ""}
        except Exception:
            continue
    return None


def check_exit_countries(
    proxies: list[dict], mihomo_bin: str, batch_size: int = 60, timeout: float = 8.0
) -> dict[str, tuple[str, str, str]]:
    """Lightweight pass: only ask Cloudflare trace through each candidate's listener for its real exit country.

    Runs before the final pick so that region quota / floor work on the real exit country rather than the
    (often wrong) label a subscription gave a node. Returns {name: (zh, code, flag)} for nodes that answered.
    """
    out: dict[str, tuple[str, str, str]] = {}
    for start in range(0, len(proxies), batch_size):
        batch = proxies[start:start + batch_size]
        ctrl_port = free_port()
        ports = [free_port() for _ in batch]
        tmpdir = Path(tempfile.mkdtemp(prefix="nodepulse-x-"))
        cfg_path = tmpdir / "exit.yaml"
        cfg = probe_config(batch, ctrl_port, free_port())
        cfg["listeners"] = [
            {"name": f"npx{i}", "type": "mixed", "port": port, "listen": "127.0.0.1", "proxy": p["name"]}
            for i, (p, port) in enumerate(zip(batch, ports))
        ]
        cfg["rules"] = ["MATCH,DIRECT"]
        cfg_path.write_text(dump_yaml(cfg), encoding="utf-8")
        proc = subprocess.Popen(
            [mihomo_bin, "-f", str(cfg_path), "-d", str(tmpdir)],
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        )
        try:
            if not wait_controller(ctrl_port, proc, timeout=30.0):
                print(f"exit check: mihomo failed to start for batch {start}", file=sys.stderr)
                continue

            def one(pair: tuple[dict, int]):
                p, port = pair
                tr = trace_exit(port, timeout=timeout)
                return p["name"], (tr or {}).get("loc", "")

            with concurrent.futures.ThreadPoolExecutor(max_workers=min(batch_size, len(batch))) as ex:
                for name, loc in ex.map(one, zip(batch, ports)):
                    hit = region_from_code(loc)
                    if hit:
                        out[name] = hit
        finally:
            try:
                proc.terminate()
                proc.wait(timeout=4)
            except Exception:
                try:
                    proc.kill()
                except Exception:
                    pass
            shutil.rmtree(tmpdir, ignore_errors=True)
    return out


def lookup_exit_info(ips: list[str]) -> dict[str, dict]:
    """ip-api batch lookup for the nodes' real exit IPs (ISP / ASN / hosting / proxy / mobile flags)."""
    if not ips:
        return {}
    fields = "status,country,countryCode,isp,org,as,asname,proxy,hosting,mobile,query"
    out: dict[str, dict] = {}
    for ip, row in zip(ips, locate_ips(ips, fields)):
        if row.get("status") == "success":
            out[ip] = row
    return out


def fetch_fraud_scores(ips: list[str], workers: int = 5) -> dict[str, int]:
    """Scrape Scamalytics' public IP page for the fraud score (0-100, lower is cleaner). Best effort."""
    out: dict[str, int] = {}
    if not ips:
        return out
    headers = {
        "User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36",
        "Accept": "text/html,application/xhtml+xml",
    }

    def one(ip: str) -> tuple[str, int | None]:
        try:
            r = requests.get(f"https://scamalytics.com/ip/{ip}", headers=headers, timeout=15)
            if r.status_code == 200:
                m = FRAUD_RE.search(r.text)
                if m:
                    return ip, int(m.group(1))
        except Exception:
            pass
        return ip, None

    failed = 0
    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as ex:
        for ip, score in ex.map(one, ips):
            if score is None:
                failed += 1
            else:
                out[ip] = score
    if failed:
        print(f"scamalytics: {failed}/{len(ips)} lookups failed (fallback to heuristic)", file=sys.stderr)
    return out


def purity_grade(score: int | None) -> str:
    if score is None:
        return ""
    if score >= 80:
        return "A"
    if score >= 60:
        return "B"
    if score >= 40:
        return "C"
    return "D"


def ip_kind(info: dict) -> str:
    if not info:
        return "未知"
    if info.get("hosting"):
        return "机房"
    if info.get("mobile"):
        return "移动"
    if info.get("proxy"):
        return "代理"
    return "住宅"


def summarize_quality(alive_meta: list[dict]) -> dict:
    graded = [int(n["purity"]) for n in alive_meta if isinstance(n.get("purity"), (int, float))]
    grades = {"A": 0, "B": 0, "C": 0, "D": 0}
    for n in alive_meta:
        g = n.get("grade") or ""
        if g in grades:
            grades[g] += 1
    services = [
        {"id": s["id"], "name": s["name"], "ok": sum(1 for n in alive_meta if s["id"] in (n.get("svc") or []))}
        for s in SERVICES
    ]
    return {
        "checked": sum(1 for n in alive_meta if n.get("exit_ip")),
        "graded": len(graded),
        "avg_purity": int(round(sum(graded) / len(graded))) if graded else None,
        "grades": grades,
        "mismatch": sum(1 for n in alive_meta if n.get("mismatch")),
        "services": services,
    }


def collect_quality(
    alive_proxies: list[dict],
    alive_meta: list[dict],
    mihomo_bin: str,
    timeout_ms: int = 4000,
    workers: int = 64,
) -> dict:
    """节点体检：真实出口 IP、归属与纯净度（Scamalytics 欺诈分）、服务连通，写进 alive_meta。

    扩源到 55 个后偶尔有几个节点在体检时 trace 没应答（0.0.17 去掉 77,979 候选后 200 个存活里 185 个已测）。
    这里把没拿到 trace 的节点单独收集起来，换一批新的本地监听口再补测一次（trace 超时也放宽到 15 秒）。
    """
    traces: dict[str, dict] = {}
    svc_ok: dict[str, set[str]] = {}

    def run_pass(pool: list[dict], trace_timeout: float = 10.0) -> None:
        for start in range(0, len(pool), QUALITY_BATCH):
            batch = pool[start:start + QUALITY_BATCH]
            ctrl_port = free_port()
            ports = [free_port() for _ in batch]
            tmpdir = Path(tempfile.mkdtemp(prefix="nodepulse-q-"))
            cfg_path = tmpdir / "quality.yaml"
            cfg = probe_config(batch, ctrl_port, free_port())
            # 每个节点一个本地 mixed 监听口，固定走该节点，用来取真实出口信息
            cfg["listeners"] = [
                {"name": f"npq{i}", "type": "mixed", "port": port, "listen": "127.0.0.1", "proxy": p["name"]}
                for i, (p, port) in enumerate(zip(batch, ports))
            ]
            cfg["rules"] = ["MATCH,DIRECT"]
            cfg_path.write_text(dump_yaml(cfg), encoding="utf-8")
            proc = subprocess.Popen(
                [mihomo_bin, "-f", str(cfg_path), "-d", str(tmpdir)],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
            try:
                if not wait_controller(ctrl_port, proc, timeout=30.0):
                    print(f"quality: mihomo failed to start for batch {start}", file=sys.stderr)
                    continue

                def check_one(p: dict, port: int) -> tuple[str, dict | None, set[str]]:
                    name = p["name"]
                    tr = trace_exit(port, timeout=trace_timeout)
                    ok: set[str] = set()
                    q = urllib.parse.quote(name, safe="")
                    delay_url = f"http://127.0.0.1:{ctrl_port}/proxies/{q}/delay"
                    for svc in SERVICES:
                        try:
                            r = requests.get(
                                delay_url,
                                params={"timeout": timeout_ms, "url": svc["url"]},
                                timeout=timeout_ms / 1000 + 3.0,
                            )
                            if r.status_code == 200 and (r.json().get("delay") or 0) > 0:
                                ok.add(svc["id"])
                        except Exception:
                            pass
                    return name, tr, ok

                with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(batch))) as ex:
                    futs = [ex.submit(check_one, p, port) for p, port in zip(batch, ports)]
                    for fut in concurrent.futures.as_completed(futs):
                        try:
                            name, tr, ok = fut.result()
                        except Exception:
                            continue
                        svc_ok[name] = ok
                        if tr:
                            traces[name] = tr
            finally:
                try:
                    proc.terminate()
                    proc.wait(timeout=4)
                except Exception:
                    try:
                        proc.kill()
                    except Exception:
                        pass
                shutil.rmtree(tmpdir, ignore_errors=True)

    run_pass(alive_proxies)
    missed = [p for p in alive_proxies if p["name"] not in traces]
    if missed:
        print(f"quality retry: {len(missed)} nodes did not answer trace, retrying once")
        run_pass(missed, trace_timeout=15.0)

    exit_ips = sorted({tr["ip"] for tr in traces.values() if tr.get("ip")})
    infos = lookup_exit_info(exit_ips)
    frauds = fetch_fraud_scores(exit_ips)

    for m in alive_meta:
        name = m["name"]
        tr = traces.get(name) or {}
        ip = tr.get("ip") or ""
        info = infos.get(ip) or {}
        hosting = bool(info.get("hosting"))
        proxy_flag = bool(info.get("proxy"))
        mobile = bool(info.get("mobile"))
        fraud = frauds.get(ip)
        purity: int | None = None
        if fraud is not None:
            purity = max(0, min(100, 100 - int(fraud)))
        elif info:
            # 拿不到欺诈分时，退回到机房/代理标记的粗估
            purity = max(0, 100 - (35 if hosting else 0) - (25 if proxy_flag else 0))
        exit_code = (tr.get("loc") or info.get("countryCode") or "").upper()
        m["exit_ip"] = ip
        m["exit_country"] = exit_code
        m["exit_country_zh"] = CODE_NAMES.get(exit_code) or EXTRA_CODE_NAMES.get(exit_code) or info.get("country") or ""
        m["exit_isp"] = info.get("isp") or ""
        m["exit_asn"] = info.get("as") or ""
        m["exit_asname"] = info.get("asname") or ""
        m["ip_kind"] = ip_kind(info)
        m["ip_hosting"] = hosting
        m["ip_proxy"] = proxy_flag
        m["ip_mobile"] = mobile
        m["fraud"] = fraud
        m["purity"] = purity
        m["grade"] = purity_grade(purity)
        m["svc"] = [sid for sid in SERVICE_IDS if sid in svc_ok.get(name, set())]
        # 地区以实测出口为准：若这轮出口和当前地区不一致，把地区改成出口国家；节点名里的地区留在 claimed_* 里做「地区不一致」判断。
        if exit_code and exit_code != m.get("region_code"):
            real = region_from_code(exit_code)
            if real:
                m["region"], m["region_code"], m["flag"] = real
        claimed_code = m.get("claimed_region_code") or ""
        m["mismatch"] = bool(exit_code and claimed_code not in ("", "XX") and exit_code != claimed_code)
    return summarize_quality(alive_meta)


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


def streak_key(node: dict) -> str:
    return f"{node.get('type', '')}|{node.get('server', '')}|{node.get('port', 0)}"


def write_subscription(alive_proxies: list[dict], alive_meta: list[dict], dest: Path, generated_at: str, title: str = "NodePulse 自动收集订阅") -> None:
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
    probe_url = "https://www.gstatic.com/generate_204"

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
    cfg = {
        "mixed-port": 7890,
        "allow-lan": False,
        "bind-address": "127.0.0.1",
        "mode": "rule",
        "log-level": "warning",
        "ipv6": False,
        "unified-delay": True,
        "tcp-concurrent": True,
        "proxies": alive_proxies,
        "proxy-groups": groups,
        "rules": [
            "DOMAIN-SUFFIX,cn,DIRECT",
            "GEOIP,CN,DIRECT",
            "MATCH,PROXY",
        ],
    }
    header = (
        f"# {title}\n"
        f"# 生成时间: {generated_at}\n"
        f"# 节点: {len(names)} 个，覆盖 {len(region_codes)} 个地区\n"
        "# 策略组: PROXY(手动) / AUTO(自动测速) / 各地区分组\n"
        "# 来源: 公开 GitHub 订阅，仅做过存活探测；公共节点不要登录敏感账号、不要输入密码/验证码/绑卡。\n"
    )
    dest.write_text(header + dump_yaml(cfg), encoding="utf-8")


def summarize_nodes(alive_meta: list[dict]) -> tuple[list[dict], list[dict]]:
    region_acc: dict[str, dict] = {}
    type_acc: dict[str, int] = {}
    for n in alive_meta:
        code = n.get("region_code") or "XX"
        slot = region_acc.setdefault(code, {
            "region": n.get("region") or "其他",
            "region_code": code,
            "flag": n.get("flag") or "🌐",
            "count": 0,
            "delay_sum": 0,
            "min_delay": n.get("delay_ms", 0),
        })
        slot["count"] += 1
        slot["delay_sum"] += int(n.get("delay_ms") or 0)
        slot["min_delay"] = min(slot["min_delay"], int(n.get("delay_ms") or 0))
        t = str(n.get("type") or "proxy")
        type_acc[t] = type_acc.get(t, 0) + 1
    by_region = []
    for code, slot in region_acc.items():
        by_region.append({
            "region": slot["region"],
            "region_code": code,
            "flag": slot["flag"],
            "count": slot["count"],
            "avg_delay": int(round(slot["delay_sum"] / slot["count"])),
            "min_delay": slot["min_delay"],
        })
    by_region.sort(key=lambda x: (-x["count"], x["avg_delay"], x["region_code"]))
    by_type = [{"type": t, "count": c} for t, c in sorted(type_acc.items(), key=lambda x: (-x[1], x[0]))]
    return by_region, by_type


def build_snapshot(
    source_infos: list[dict],
    total_collected: int,
    alive_meta: list[dict],
    generated_at: str,
    probe_error: str,
    history: list[dict] | None = None,
    lite_count: int = 0,
    quality: dict | None = None,
) -> dict:
    by_region, by_type = summarize_nodes(alive_meta)
    return {
        "name": "NodePulse",
        "version": VERSION,
        "generated_at": generated_at,
        "generated_unix": int(now_cst().timestamp()),
        "sources": source_infos,
        "total_collected": total_collected,
        "alive": len(alive_meta),
        "stable": sum(1 for n in alive_meta if int(n.get("streak") or 1) >= 2),
        "by_region": by_region,
        "by_type": by_type,
        "quality": quality or {},
        "history": history or [],
        "nodes": alive_meta,
        "subscription_path": "clash.yaml",
        "lite_subscription_path": "clash-lite.yaml",
        "lite_count": lite_count,
        "probe_error": probe_error,
        "note": "公开免费节点只做过延迟探测与基础体检，随时可能失效；请勿用于登录敏感账号或输入支付信息。",
    }


def inject_snapshot(html_path: Path, snapshot: dict) -> bool:
    text = html_path.read_text("utf-8")
    marker = re.compile(
        r'(<script id="snapshot-data" type="application/json">)(.*?)(</script>)',
        re.S,
    )
    payload = json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    m = marker.search(text)
    if not m:
        return False
    html_path.write_text(marker.sub(lambda x: x.group(1) + payload + x.group(3), text, count=1), encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Refresh NodePulse subscription and site snapshot")
    ap.add_argument("--project-root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--mihomo", default=os.environ.get("MIHOMO_BIN", ""))
    ap.add_argument("--timeout-ms", type=int, default=4000)
    ap.add_argument("--workers", type=int, default=256)
    ap.add_argument("--max-alive", type=int, default=200)
    ap.add_argument("--skip-quality", action="store_true", help="跳过出口 IP / 纯净度 / 服务连通体检")
    args = ap.parse_args()

    root = Path(args.project_root)
    site = root / "site"
    site.mkdir(parents=True, exist_ok=True)
    mihomo_bin = args.mihomo or shutil.which("mihomo") or str(
        root.parent / "muse-proxy" / "bin" / "mihomo"
    )
    if not Path(mihomo_bin).exists():
        print(f"mihomo not found: {mihomo_bin}", file=sys.stderr)
        return 2

    started = time.time()
    source_infos: list[dict] = []
    rows_by_source: list[list[dict]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(fetch_source, s) for s in SOURCES]
        for fut in futs:
            rows, info = fut.result()
            rows_by_source.append(rows)
            source_infos.append(info)
            print(f"source {info['name']}: ok={info['ok']} count={info['count']} {('err=' + info['error']) if info['error'] else ''}")

    if not any(info["ok"] for info in source_infos):
        print("all sources failed — keeping previous site files", file=sys.stderr)
        return 1

    proxies = normalize_proxies(rows_by_source)
    print(f"collected {len(proxies)} unique proxies")
    if not proxies:
        print("no valid proxies parsed", file=sys.stderr)
        return 1

    data_path = site / "data.json"
    old_snapshot: dict = {}
    if data_path.exists():
        try:
            old_snapshot = json.loads(data_path.read_text("utf-8"))
            if not isinstance(old_snapshot, dict):
                old_snapshot = {}
        except Exception:
            old_snapshot = {}

    probes, probe_err = probe_nodes(
        proxies, mihomo_bin, timeout_ms=args.timeout_ms, workers=args.workers
    )
    # 名字里看不出地区的存活节点，按服务器 IP 归属补全。
    # 存活节点可能有几千个，但最终只留 200 个，没必要全查（全查还会撞 ipwho.is 的限流，把出口体检也拖挂）；
    # 只查延迟最低的前 GEO_LOOKUP_LIMIT 个未知地区服务器，够覆盖最终入选名额。
    probe_map = {x["name"]: x["delay_ms"] for x in probes}
    unknown_delay: dict[str, int] = {}
    unknown_total = 0
    for p in proxies:
        delay = probe_map.get(p.get("name"))
        if delay is None or detect_region(str(p.get("name") or ""))[1] != "XX":
            continue
        server = str(p.get("server") or "")
        unknown_total += 1
        if server and (server not in unknown_delay or delay < unknown_delay[server]):
            unknown_delay[server] = delay
    unknown_servers = [s for s, _ in sorted(unknown_delay.items(), key=lambda kv: kv[1])[:GEO_LOOKUP_LIMIT]]
    geo = geolocate_servers(unknown_servers) if unknown_servers else {}
    print(
        f"geo lookup: {len(geo)}/{len(unknown_servers)} of {unknown_total} unknown-region alive servers located"
    )

    # 节点名里的地区经常是订阅源随手标的（扩源后实测七成对不上）。挑选前先给「每个自称地区里最快的 25 个存活节点」
    # 测一次真实出口国家，再用真实地区参与挑选：地区保底、配额、地区分组和订阅分组都按出口算。
    bucket: dict[str, list[dict]] = {}
    for p in sorted(proxies, key=lambda x: probe_map.get(x.get("name"), 10 ** 9)):
        if p.get("name") not in probe_map:
            continue
        claimed_code = detect_region(str(p.get("name") or ""))[1]
        arr = bucket.setdefault(claimed_code, [])
        if len(arr) < EXIT_CHECK_PER_REGION:
            arr.append(p)
    exit_candidates = [p for arr in bucket.values() for p in arr]
    exit_map = check_exit_countries(
        exit_candidates, mihomo_bin, batch_size=EXIT_CHECK_BATCH, timeout=5.0
    ) if exit_candidates else {}
    print(f"exit region check: {len(exit_map)}/{len(exit_candidates)} nodes answered")

    prev_streak: dict[str, int] = {}
    for n in (old_snapshot.get("nodes") or []):
        if isinstance(n, dict) and n.get("server"):
            prev_streak[streak_key(n)] = int(n.get("streak") or 1)

    alive_proxies, alive_meta = build_named_nodes(
        proxies, probes, max_alive=args.max_alive, geo=geo, prev_streak=prev_streak, exit_map=exit_map
    )
    print(f"alive {len(alive_meta)} in {time.time() - started:.0f}s {('err=' + probe_err) if probe_err else ''}")

    # Write files only after a full successful-ish pass; if all probes fail, keep the old subscription intact.
    if not alive_meta:
        print("no alive nodes — keeping previous subscription and site files", file=sys.stderr)
        return 1

    quality: dict = {}
    if not args.skip_quality:
        try:
            quality = collect_quality(
                alive_proxies, alive_meta, mihomo_bin, timeout_ms=args.timeout_ms, workers=args.workers
            )
            print(
                f"quality: checked={quality.get('checked')} graded={quality.get('graded')} "
                f"avg_purity={quality.get('avg_purity')} mismatch={quality.get('mismatch')} "
                f"in {time.time() - started:.0f}s"
            )
        except Exception as exc:
            print(f"quality pass failed: {type(exc).__name__}: {exc}"[:300], file=sys.stderr)
            quality = {}

    generated_at = now_cst().isoformat(timespec="seconds")
    history: list[dict] = [h for h in (old_snapshot.get("history") or []) if isinstance(h, dict) and h.get("t")]
    history = [h for h in history if h.get("t") != generated_at][-95:]
    stable = sum(1 for n in alive_meta if int(n.get("streak") or 1) >= 2)
    history.append({"t": generated_at, "alive": len(alive_meta), "total": len(proxies), "stable": stable})

    lite_n = min(LITE_COUNT, len(alive_proxies))
    write_subscription(alive_proxies, alive_meta, site / "clash.yaml", generated_at)
    write_subscription(
        alive_proxies[:lite_n], alive_meta[:lite_n], site / "clash-lite.yaml", generated_at,
        title=f"NodePulse 轻量订阅（延迟最低的前 {lite_n} 个）",
    )
    snapshot = build_snapshot(
        source_infos, len(proxies), alive_meta, generated_at, probe_err,
        history=history, lite_count=lite_n, quality=quality,
    )
    data_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    index = site / "index.html"
    if index.exists():
        if not inject_snapshot(index, snapshot):
            print("warning: snapshot marker not found in site/index.html", file=sys.stderr)
    print(f"wrote {site / 'data.json'}, {site / 'clash.yaml'} and {site / 'clash-lite.yaml'} (stable={stable})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())