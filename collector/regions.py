#!/usr/bin/env python3
"""Country/region names, flags, node-name region guessing and IP geolocation."""
from __future__ import annotations

import concurrent.futures
import ipaddress
import re
import socket
import sys
import time
from datetime import datetime, timedelta, timezone

import pycountry
import requests
from babel import Locale

from outputs import REGION_ORDER
from version import VERSION

CST = timezone(timedelta(hours=8))

_ZH = Locale.parse("zh_Hans")
_ZH_HANT = Locale.parse("zh_Hant")
_EN = Locale.parse("en")
COUNTRY_CODES = frozenset(k for k in _ZH.territories if isinstance(k, str) and len(k) == 2 and k.isalpha())
# CLDR 的官方全称偏长（如「中国香港特别行政区」「阿拉伯联合酋长国」），界面沿用更短的常用叫法。
_COUNTRY_ZH_OVERRIDES = {
    "HK": "香港", "MO": "澳门", "AE": "阿联酋", "BA": "波黑", "DO": "多米尼加", "ID": "印尼",
}


def country_name_zh(code: str, fallback: str = "") -> str:
    code = (code or "").strip().upper()
    if code in ("", "ZZ"):
        return fallback or code
    return _COUNTRY_ZH_OVERRIDES.get(code) or _ZH.territories.get(code) or fallback or code


def _iso3(code: str) -> str:
    c = pycountry.countries.get(alpha_2=code)
    return c.alpha_3 if c else ""


# 参与「按节点名猜地区」的国家/地区：常用地区按 REGION_ORDER 排前面，其余 CLDR 国家随后补全，
# 避免尼日利亚、多米尼加等不在常用表里的节点永远落进「其他」，也用最长词优先避免 Niger/Nigeria、
# India/Indonesia、Dominica/Dominican Republic、Canada/dominican 这类子串误判。
# 城市与俗称属于业务补充词，其余别名由 CLDR 中英文名 + ISO alpha-3 自动生成。
_EXTRA_REGION_WORDS = {
    "HK": ("香港", "Hong Kong", "HongKong"),
    "JP": ("东京", "大阪", "Tokyo", "Osaka"),
    "SG": ("狮城",),
    "US": ("洛杉矶", "纽约", "西雅图", "硅谷", "Los Angeles", "New York", "Seattle"),
    "DE": ("法兰克福", "Frankfurt"),
    "GB": ("Britain",),
    "KR": ("Korea", "首尔", "Seoul"),
    "AU": ("澳洲",),
    "ID": ("印尼",),
    "AE": ("UAE",),
    "TR": ("Turkiye", "Türkiye"),
}


# ISO alpha-3 里有一批本身也是常用英文词/技术缩写（can/and/are/per/col/pan/est/fin/nor…），
# 不做 loose 子串/整词识别，避免 "can you"、"PER GB"、"NIC" 这类节点名被误判成国家；完整国名仍会命中。
_AMBIGUOUS_ISO3 = {
    "AND", "ARE", "ARM", "BEN", "CAN", "COL", "COM", "EST", "FIN", "FSM", "GEO", "GIN",
    "GUY", "MAR", "MUS", "NIC", "NOR", "PAN", "PER", "POL", "PRY", "SEN", "TON", "VAT",
}


def _region_words(code: str) -> tuple[str, ...]:
    words: set[str] = set()
    for loc in (_ZH, _ZH_HANT, _EN):
        name = loc.territories.get(code)
        if name:
            words.add(name)
    words.add(country_name_zh(code))
    iso3 = _iso3(code)
    if iso3 and iso3 not in _AMBIGUOUS_ISO3:
        words.add(iso3)
    for w in _EXTRA_REGION_WORDS.get(code, ()):
        words.add(w)
    # 两个字母的拉丁词容易误伤，只保留 3 位以上（ISO alpha-3 如 USA/HKG/SGP）或含中文的词做子串匹配。
    usable = [w.lower() for w in words if len(w) >= 3 or any(ord(ch) > 127 for ch in w)]
    return tuple(sorted(usable, key=len, reverse=True))


# CLDR 里带「未知地区/联合国/欧盟」等伪国家码不当成真实节点地区，避免名字里出现 EU/UN 被乱认。
_EXCLUDED_REGION_CODES = {"ZZ", "EU", "UN", "QO", "XA", "XB"}
_REGION_CODES = list(REGION_ORDER) + sorted(
    c for c in COUNTRY_CODES if c not in REGION_ORDER and c not in _EXCLUDED_REGION_CODES
)
_REGION_RANK = {c: i for i, c in enumerate(_REGION_CODES)}
REGION_ALIASES: list[tuple[str, tuple[str, ...]]] = [(code, _region_words(code)) for code in _REGION_CODES]


def _has_cjk(text: str) -> bool:
    return any("\u3400" <= ch <= "\u9fff" or "\uf900" <= ch <= "\ufaff" for ch in text)


def _build_region_matchers():
    """预编译中英文别名与两字母国家码匹配器：长词优先，拉丁词按整词边界匹配。"""
    alias_to_code: dict[str, str] = {}
    for code in _REGION_CODES:
        for word in _region_words(code):
            # 同一个别名（如 Congo）只归入优先级最高的国家，避免后出现的国家覆盖常用地区的判定。
            alias_to_code.setdefault(word, code)
    latin = sorted(
        ((w, c) for w, c in alias_to_code.items() if not _has_cjk(w)),
        key=lambda x: (-len(x[0]), _REGION_RANK.get(x[1], 9999), x[0]),
    )
    cjk = sorted(
        ((w, c) for w, c in alias_to_code.items() if _has_cjk(w)),
        key=lambda x: (-len(x[0]), _REGION_RANK.get(x[1], 9999), x[0]),
    )
    latin_map = {w.lower(): c for w, c in latin}
    cjk_map = {w: c for w, c in cjk}
    latin_re = re.compile(
        r"(?<![a-z0-9])(?:" + "|".join(re.escape(w) for w, _ in latin) + r")(?![a-z0-9])",
        re.I,
    ) if latin else None
    cjk_re = re.compile("|".join(re.escape(w) for w, _ in cjk)) if cjk else None
    code_re = re.compile(r"(?<![A-Za-z])([A-Za-z]{2})(?![A-Za-z])")
    return latin_re, latin_map, cjk_re, cjk_map, code_re


_LATIN_ALIAS_RE, _LATIN_ALIAS_TO_CODE, _CJK_ALIAS_RE, _CJK_ALIAS_TO_CODE, _CODE_TOKEN_RE = _build_region_matchers()
# 节点名里常见但非 ISO 两位码的写法（UK -> GB）；两字母代码被前面的长度过滤排除，单独在这里归一。
_CODE_TOKEN_ALIASES = {"UK": "GB"}
# 协议/技术缩写常与两位国家码撞车（SS=South Sudan/Shadowsocks，WS=Samoa/WebSocket），不作为裸两位码识别；
# 完整国名（South Sudan / Samoa）仍能通过别名匹配。
_AMBIGUOUS_CODE_TOKENS = {"SS", "WS"}
_INDEX_AFTER_RE = re.compile(r"[-_ ]?\d")


def now_cst() -> datetime:
    return datetime.now(CST)


def flag_from_name(name: str) -> str | None:
    """Extract a country code from a regional-indicator flag emoji, if present."""
    chars = [c for c in name if 0x1F1E6 <= ord(c) <= 0x1F1FF]
    if len(chars) >= 2:
        a = chr(ord(chars[0]) - 0x1F1E6 + ord("A"))
        b = chr(ord(chars[1]) - 0x1F1E6 + ord("A"))
        code = a + b
        if code in COUNTRY_CODES:
            return code
    return None


def detect_region(name: str) -> tuple[str, str, str]:
    code = flag_from_name(name)
    if not code:
        matches: list[tuple[int, str]] = []
        if _CJK_ALIAS_RE is not None:
            m = _CJK_ALIAS_RE.search(name)
            if m:
                matches.append((len(m.group(0)), _CJK_ALIAS_TO_CODE[m.group(0)]))
        if _LATIN_ALIAS_RE is not None:
            m = _LATIN_ALIAS_RE.search(name)
            if m:
                matches.append((len(m.group(0)), _LATIN_ALIAS_TO_CODE[m.group(0).lower()]))
        if matches:
            # 同一个名字里出现多个国家词时取最长匹配（例如 Papua New Guinea 优先于 Guinea）。
            code = max(matches, key=lambda x: (x[0], -_REGION_RANK.get(x[1], 9999)))[1]
    if not code:
        # 两字母国家码要求大写（或紧邻数字的 us01/hk02 形式），避免把英文单词 in/no/my 当成国家；
        # 多命中时按常用地区优先级取第一个。
        tokens: list[str] = []
        for m in _CODE_TOKEN_RE.finditer(name):
            token = m.group(1)
            after = name[m.end():]
            if not token.isupper() and not _INDEX_AFTER_RE.match(after):
                continue
            up = token.upper()
            if up in _AMBIGUOUS_CODE_TOKENS:
                continue
            up = _CODE_TOKEN_ALIASES.get(up, up)
            if up in _REGION_RANK:
                tokens.append(up)
        if tokens:
            code = min(tokens, key=lambda c: _REGION_RANK.get(c, 9999))
    if not code:
        return "其他", "XX", "🌐"
    zh = country_name_zh(code)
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
    zh = country_name_zh(code)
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
                r = requests.post(
                    "http://ip-api.com/batch",
                    params={"fields": fields, "lang": "zh-CN"},
                    json=chunk,
                    timeout=timeout,
                    headers={"User-Agent": f"NodePulse/{VERSION}"},
                )
                r.raise_for_status()
                rows = r.json()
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


def ipwho_lookup(
    ips: list[str], workers: int = 24, timeout: float = 6.0, deadline: float = 90.0
) -> dict[str, dict]:
    """Fallback geolocation via ipwho.is (HTTPS, no key); returns ip-api-shaped rows. Best effort.

    Uses direct requests without Session retry amplification and an overall wall-clock deadline so an
    ip-api outage cannot stall the whole refresh on thousands of seconds of retries. Partial results
    are returned if the deadline expires.
    """
    if not ips:
        return {}
    def one(ip: str) -> tuple[str, dict]:
        try:
            r = requests.get(
                f"https://ipwho.is/{ip}",
                timeout=(3.5, timeout),
                headers={"User-Agent": f"NodePulse/{VERSION}"},
            )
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
    ex = concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(ips)))
    futs = {ex.submit(one, ip): ip for ip in ips}
    try:
        done, not_done = concurrent.futures.wait(futs, timeout=deadline)
        for fut in done:
            try:
                ip, row = fut.result()
            except Exception:
                continue
            if row:
                out[ip] = row
        for fut in not_done:
            fut.cancel()
        if not_done:
            print(f"ipwho.is fallback deadline {deadline:.0f}s hit: {len(out)}/{len(ips)} answered", file=sys.stderr)
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
    return out


def locate_ips(ips: list[str], fields: str) -> list[dict]:
    """ip-api batch first; whatever it fails to answer is retried through ipwho.is."""
    rows = ip_api_batch(ips, fields)
    missing = [ip for ip, row in zip(ips, rows, strict=True) if row.get("status") != "success"]
    if missing:
        fb = ipwho_lookup(missing)
        print(f"ip-api missed {len(missing)}/{len(ips)} IPs, ipwho.is answered {len(fb)}")
        rows = [
            (fb.get(ip) or row) if row.get("status") != "success" else row
            for ip, row in zip(ips, rows, strict=True)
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
            zh = country_name_zh(code, str(row.get("country") or ""))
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
