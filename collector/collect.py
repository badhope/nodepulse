#!/usr/bin/env python3
"""NodePulse collector: pull public Clash subscriptions, probe nodes with Mihomo, publish site data."""
from __future__ import annotations

import argparse
import base64
import concurrent.futures
import hashlib
import html as html_lib
import ipaddress
import json
import os
import random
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
from babel import Locale
import pycountry
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

import unlock as U
from outputs import (
    REGION_ORDER,
    SHARE_TYPES,
    STRICT_LATENCY_URL,
    asia_fast_ok,
    dump_yaml,
    write_all_outputs,
    write_singbox_config,
    write_submorph_subscription,
    write_subset_subscription,
    write_v2ray_subscription,
)
from selfcheck import validate_site
from submorph_client import SubmorphError, ensure_submorph, submorph_convert
from version import VERSION

CST = timezone(timedelta(hours=8))

# Compatibility re-exports: tests and callers historically used collector.collect.<writer>.
__all__ = [
    "SHARE_TYPES", "asia_fast_ok", "write_singbox_config",
    "write_submorph_subscription", "write_subset_subscription", "write_v2ray_subscription",
]

BUILTIN_SOURCES_FILE = Path(__file__).resolve().parent / "sources_builtin.json"


def load_builtin_sources() -> list[dict]:
    """Load the curated GitHub source catalog kept outside the main collector script."""
    try:
        raw = json.loads(BUILTIN_SOURCES_FILE.read_text("utf-8"))
    except Exception as exc:
        raise RuntimeError(f"cannot read {BUILTIN_SOURCES_FILE.name}: {exc}") from exc
    if not isinstance(raw, list):
        raise RuntimeError(f"{BUILTIN_SOURCES_FILE.name} must contain a JSON list")
    out: list[dict] = []
    for item in raw:
        if not isinstance(item, dict):
            continue
        name, url = str(item.get("name") or "").strip(), str(item.get("url") or "").strip()
        if name and url:
            out.append({"name": name, "url": url})
    return out


SOURCES = load_builtin_sources()

# 自动发现脚本（collector/discover.py）验证通过的新源会追加到 collector/sources_auto.json，
# 采集时与内置 SOURCES 合并；不在本文件里手改自动源。
AUTO_SOURCES_FILE = Path(__file__).resolve().parent / "sources_auto.json"


def load_auto_sources() -> list[dict]:
    if not AUTO_SOURCES_FILE.exists():
        return []
    try:
        raw = json.loads(AUTO_SOURCES_FILE.read_text("utf-8"))
    except Exception as exc:
        print(f"warning: cannot read {AUTO_SOURCES_FILE.name}: {exc}", file=sys.stderr)
        return []
    if not isinstance(raw, list):
        return []
    seen = {str(x.get("url") or "") for x in SOURCES}
    out: list[dict] = []
    for it in raw:
        if not isinstance(it, dict):
            continue
        name, url = str(it.get("name") or "").strip(), str(it.get("url") or "").strip()
        if not name or not url or url in seen:
            continue
        seen.add(url)
        out.append({"name": name, "url": url})
    return out


SOURCES += load_auto_sources()

# 非 GitHub 的网页源（手工筛选的站点 / 每日文章）：collector/sources_web.json
# - kind=direct: 固定订阅地址（站点每日更新同一个 URL）
# - kind=article: 先抓列表页，找最新一篇带日期的文章，再从文章里提取当日订阅文件
WEB_SOURCES_FILE = Path(__file__).resolve().parent / "sources_web.json"
WEB_SOURCES_AUTO_FILE = Path(__file__).resolve().parent / "sources_web_auto.json"


def load_web_sources() -> list[dict]:
    seen = {str(x.get("url") or "") for x in SOURCES}
    out: list[dict] = []
    for path in (WEB_SOURCES_FILE, WEB_SOURCES_AUTO_FILE):
        if not path.exists():
            continue
        try:
            raw = json.loads(path.read_text("utf-8"))
        except Exception as exc:
            print(f"warning: cannot read {path.name}: {exc}", file=sys.stderr)
            continue
        if not isinstance(raw, list):
            continue
        for it in raw:
            if not isinstance(it, dict):
                continue
            name = str(it.get("name") or "").strip()
            url = str(it.get("url") or "").strip()
            kind = str(it.get("kind") or "direct").strip().lower()
            if not name or not url or kind not in ("direct", "article") or url in seen:
                continue
            seen.add(url)
            src = dict(it)
            src.update({"name": name, "url": url, "kind": kind, "_web": True})
            out.append(src)
    return out


SOURCES += load_web_sources()

LITE_COUNT = 30
NODE_HISTORY_LEN = 48  # 每 30 分钟一轮，48 轮 = 24 小时
GEO_LOOKUP_LIMIT = 300
EXIT_CHECK_PER_REGION = 25
EXIT_CHECK_BATCH = 100
# 严格延迟复测：存活节点体检时对同一节点连续测 3 次（取中位数，记录最小/最大/波动与成功次数），
# 少于 2 次成功的节点直接淘汰，避免单次偶然低值（例如临时代理缓存/本地回环）污染排行。
STRICT_LATENCY_SAMPLES = 3
STRICT_LATENCY_MIN_OK = 2
# 深度体检：平台解锁（ChatGPT / Netflix / Disney+ / YouTube / Claude / Gemini / Spotify / TikTok / Wikipedia / Bilibili）
# 与单连接下载速度探测（1.5MB 截断，仅作相对参考，不参与存活判定）。
UNLOCK_TIMEOUT = 5.0
SPEED_TEST_TIMEOUT = 6.0
SPEED_UPLOAD_TIMEOUT = 6.0
DNS_GEO_TIMEOUT = 5.0
SSH22_TIMEOUT = 3.5
# 历史回收池：把上一轮存活但本轮源没再给出的节点重新加入体检，存活则保留（最多补这么多，控制刷新时长）
REVIVAL_LIMIT = 80
REVIVAL_POOL_FILE = "revival-pool.json"
REVIVAL_POOL_MAX = 240
REVIVAL_KEEP_ROUNDS = 6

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
    "vmess", "vless", "trojan", "ss", "hysteria2", "tuic",
    "wireguard", "http", "socks5", "snell", "anytls",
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

# —— 国家/地区：中文名、旗帜与 ISO 码来自 CLDR（babel）与 ISO 3166（pycountry），不再手写国家名称表 ——
_ZH = Locale.parse("zh_Hans")
_ZH_HANT = Locale.parse("zh_Hant")
_EN = Locale.parse("en")
COUNTRY_CODES = frozenset(k for k in _ZH.territories if len(k) == 2 and k.isalpha())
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


# 参与「按节点名猜地区」的常用地区（顺序即优先级）；其余国家交给 geo / 出口实测，避免把英文常用词误判成国家。
# 城市与俗称属于业务补充词，其余别名由 CLDR 中英文名 + ISO alpha-3 自动生成。
_EXTRA_REGION_WORDS = {
    "HK": ("香港", "Hong Kong"),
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


def _region_words(code: str) -> tuple[str, ...]:
    words: set[str] = set()
    for loc in (_ZH, _ZH_HANT, _EN):
        name = loc.territories.get(code)
        if name:
            words.add(name)
    words.add(country_name_zh(code))
    iso3 = _iso3(code)
    if iso3:
        words.add(iso3)
    for w in _EXTRA_REGION_WORDS.get(code, ()):
        words.add(w)
    # 两个字母的拉丁词容易误伤，只保留 3 位以上（ISO alpha-3 如 USA/HKG/SGP）或含中文的词做子串匹配。
    usable = [w.lower() for w in words if len(w) >= 3 or any(ord(ch) > 127 for ch in w)]
    return tuple(sorted(usable, key=len, reverse=True))


REGION_ALIASES: list[tuple[str, tuple[str, ...]]] = [(code, _region_words(code)) for code in REGION_ORDER]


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
    low = name.lower()
    if not code:
        for c, words in REGION_ALIASES:
            if any(w in low for w in words):
                code = c
                break
    if not code:
        # Avoid matching short codes inside unrelated words.
        for c in REGION_ORDER:
            if re.search(rf"(?<![A-Za-z]){re.escape(c)}(?![A-Za-z])", name, re.I):
                code = c
                break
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


# —— 分享链接由 submorph 引擎解析为 Mihomo/Clash 节点字典，这里只保留统一入口 ——

def parse_share_links(text: str) -> list[dict]:
    """把分享链接、Base64 订阅或 Base64 YAML 交给 vendored submorph 解析成 Clash 代理字典。"""
    if not text or not text.strip():
        return []
    try:
        resp = submorph_convert(text, "mihomo", {"addDefaults": False})
    except SubmorphError:
        return []
    try:
        data = yaml.safe_load(resp.get("output") or "")
    except yaml.YAMLError:
        return []
    proxies = data.get("proxies") if isinstance(data, dict) else None
    if not isinstance(proxies, list):
        return []
    rows: list[dict] = []
    for item in proxies:
        if isinstance(item, dict) and item.get("server"):
            rows.append({k: v for k, v in item.items() if k not in ("dialer-proxy", "interface-name")})
    return rows


# 连接复用 + 自动重试交给 requests / urllib3.Retry：raw.githubusercontent.com 并发拉取时偶发 503
# "Backend.max_conn reached"，原先手写的 3 次循环退避现在由 Retry(status_forcelist + backoff_factor) 处理。
_HTTP_RETRY = Retry(
    total=3, connect=2, read=2, status=3, backoff_factor=1.2,
    status_forcelist=(500, 502, 503, 504), allowed_methods=frozenset(["GET"]), raise_on_status=False,
)
_HTTP = requests.Session()
_HTTP.headers.update({"User-Agent": f"NodePulse/{VERSION} (+https://github.com/badhope/nodepulse)"})
_HTTP.mount("https://", HTTPAdapter(max_retries=_HTTP_RETRY, pool_connections=16, pool_maxsize=16))
_HTTP.mount("http://", HTTPAdapter(max_retries=_HTTP_RETRY, pool_connections=16, pool_maxsize=16))


def fetch_source(src: dict, timeout: int = 30) -> tuple[list[dict], dict]:
    info = {"name": src["name"], "url": src["url"], "ok": False, "count": 0, "error": ""}
    try:
        r = _HTTP.get(src["url"], timeout=timeout)
        r.raise_for_status()
        text = r.text
    except Exception as exc:
        info["error"] = f"{type(exc).__name__}: {exc}"[:240]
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
            # 不是 Clash YAML（或 YAML 没有节点）时交给 submorph 自动识别分享链接 / Base64 / Base64 YAML。
            rows = parse_share_links(text)
            fmt = "links" if rows else fmt
        info["ok"] = True
        info["count"] = len(rows)
        if fmt:
            info["fmt"] = fmt
        return rows, info
    except Exception as exc:
        info["error"] = f"{type(exc).__name__}: {exc}"[:240]
        return [], info


def _html_source_urls(html_text: str) -> tuple[list[str], str]:
    """Return (hrefs, searchable text) from an HTML page."""
    soup = BeautifulSoup(html_text, "html.parser")
    hrefs = [html_lib.unescape(str(a.get("href") or "")).strip() for a in soup.find_all("a", href=True)]
    text = html_lib.unescape(soup.get_text(" "))
    return [h for h in hrefs if h], f"{text} {html_text}"


def _match_urls(pattern: str, haystack: str, base: str) -> list[str]:
    out: list[str] = []
    for m in re.finditer(pattern, haystack, flags=re.I):
        u = html_lib.unescape(m.group(0)).rstrip(".,);")
        if u.startswith("/"):
            u = urllib.parse.urljoin(base, u)
        if u.startswith(("http://", "https://")) and u not in out:
            out.append(u)
    return out


def _date_key(url: str) -> str:
    m = re.search(r"(20\d{2})[-/]?(\d{2})[-/]?(\d{2})", url)
    return "".join(m.groups()) if m else ""


def _article_date(url: str) -> str:
    """Normalize an article URL's YYYYMMDD date to YYYY-MM-DD (empty if absent)."""
    digits = _date_key(url)
    if len(digits) != 8:
        return ""
    try:
        return datetime.strptime(digits, "%Y%m%d").date().isoformat()
    except ValueError:
        return ""


def resolve_web_source(src: dict, timeout: int = 30) -> tuple[list[str], str, list[str]]:
    """Resolve a web/article source into direct subscription URLs.
    Returns (sub_urls, latest_article_urls, error).
    """
    kind = str(src.get("kind") or "direct").lower()
    url = str(src.get("url") or "")
    if kind == "direct":
        return [url], [], ""
    try:
        r = _HTTP.get(url, timeout=timeout)
        r.raise_for_status()
        hrefs, hay = _html_source_urls(r.text)
    except Exception as exc:
        return [], [], f"{type(exc).__name__}: {exc}"[:220]

    article_urls: list[str] = []
    sub_urls: list[str] = []
    if kind == "article":
        pat = str(src.get("article_pattern") or "")
        if not pat:
            return [], [], "missing article_pattern"
        for href in hrefs:
            if re.search(pat, href, flags=re.I):
                u = urllib.parse.urljoin(url, href)
                if u not in article_urls:
                    article_urls.append(u)
        # 优先日期最新的文章（同时保留最先出现的顺序作为次级排序）
        article_urls.sort(key=lambda u: (_date_key(u), u), reverse=True)
        article_urls = article_urls[: int(src.get("article_limit") or 1)]
        if not article_urls:
            return [], [], "no article link matched"
        art_date = _article_date(article_urls[0])
        max_age = int(src.get("max_age_days") or 3)
        if art_date:
            age_days = (now_cst().date() - datetime.strptime(art_date, "%Y-%m-%d").date()).days
            if age_days > max_age:
                return [], article_urls, f"stale article {art_date} ({age_days}d > {max_age}d)"
        sub_pat = str(src.get("sub_pattern") or "")
        if not sub_pat:
            return [], article_urls, "missing sub_pattern"
        for art in article_urls:
            try:
                ar = _HTTP.get(art, timeout=timeout)
                ar.raise_for_status()
                _h, art_hay = _html_source_urls(ar.text)
                for u in _match_urls(sub_pat, art_hay, art):
                    if u not in sub_urls:
                        sub_urls.append(u)
            except Exception as exc:
                err = f"{type(exc).__name__}: {exc}"[:120]
                if not sub_urls:
                    return [], article_urls, f"article fetch failed: {err}"
    rank_index = {u: i for i, u in enumerate(sub_urls)}

    def _sub_rank(u: str):
        ext = urllib.parse.urlparse(u).path.lower().rsplit(".", 1)[-1]
        return (0 if ext in ("yaml", "yml") else 1, rank_index.get(u, 9999))

    sub_urls.sort(key=_sub_rank)
    sub_urls = sub_urls[: int(src.get("sub_limit") or 5)]
    if not sub_urls:
        return [], article_urls, "no subscription url matched"
    return sub_urls, article_urls, ""


def collect_source(src: dict, timeout: int = 30) -> tuple[list[dict], dict]:
    """Fetch one source; web/article sources resolve to direct subscriptions first."""
    if not src.get("_web"):
        return fetch_source(src, timeout=timeout)
    name = src.get("name") or "web"
    url = str(src.get("url") or "")
    info = {"name": name, "url": url, "ok": False, "count": 0, "error": "", "via": "web"}
    if src.get("kind") == "article":
        subs, arts, err = resolve_web_source(src, timeout=timeout)
        if err or not subs:
            info["error"] = err or "no subscription url resolved"
            return [], info
        info["resolved"] = subs[:8]
        if arts:
            info["article"] = arts[0]
            info["article_date"] = _article_date(arts[0])
        all_rows: list[dict] = []
        ok_any = False
        errs: list[str] = []
        for i, sub in enumerate(subs):
            rows, sub_info = fetch_source({"name": f"{name}#{i + 1}", "url": sub}, timeout=timeout)
            if sub_info.get("ok"):
                ok_any = True
                all_rows.extend(rows)
            else:
                errs.append(sub_info.get("error") or "failed")
        info["ok"] = ok_any
        info["count"] = len(all_rows)
        if errs and not ok_any:
            info["error"] = errs[0][:220]
        return all_rows, info
    rows, info = fetch_source(src, timeout=timeout)
    info["via"] = "web"
    return rows, info


def normalize_proxies(rows_by_source: list[list[dict]], limit: int = 230000) -> list[dict]:
    merged: list[dict] = []
    seen: set[str] = set()
    used_names: dict[str, int] = {}
    taken_names: set[str] = set()
    for rows in rows_by_source:
        for p in rows:
            typ = str(p.get("type") or "").lower()
            server = str(p.get("server") or "").strip()
            port = p.get("port")
            if typ not in SUPPORTED_TYPES or not server or not is_public_server(server):
                continue
            if any(ch in server for ch in " []'\"{}"):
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
            # 个别模板/脏源会把字符串字段写成 list 或占位符（如 password: ['YOUR_PASSWORD']），Mihomo 会报类型错误直接拒绝启动。
            bad_field = False
            for _k in ("uuid", "password", "cipher", "servername", "sni", "flow", "network", "obfs", "obfs-password", "auth-str", "username", "private-key", "public-key"):
                _v = clean.get(_k)
                if _v is not None and not isinstance(_v, str):
                    if isinstance(_v, (int, float)):
                        clean[_k] = str(_v)
                    else:
                        bad_field = True
                        break
            if bad_field:
                continue
            # 分享链接解析会原样保留 query 里的空白，枚举字段统一去掉首尾空白，避免 "none " / "WS " 这类值让 Mihomo 拒绝整份配置。
            for _ek in ("servername", "sni", "obfs", "obfs-password"):
                if isinstance(clean.get(_ek), str):
                    clean[_ek] = clean[_ek].strip()
            if isinstance(clean.get("network"), str):
                net = clean["network"].strip().lower()
                if net:
                    clean["network"] = net
                else:
                    clean.pop("network", None)
            # 少数源写的是别名/旧参数，Mihomo 会直接拒绝启动：能的就地改正，不能的提前剔除，省得探测阶段反复重启。
            if typ == "ss":
                cipher = str(clean.get("cipher") or "").strip().lower()
                cipher = SS_CIPHER_ALIASES.get(cipher, cipher)
                if cipher not in SS_CIPHERS:
                    continue
                need = SS2022_KEY_LEN.get(cipher)
                if need:
                    pw = str(clean.get("password") or "").strip()
                    try:
                        key = base64.b64decode(pw + "=" * (-len(pw) % 4), validate=True)
                    except Exception:
                        key = b""
                    if len(key) != need:
                        continue
                    clean["password"] = base64.b64encode(key).decode("ascii")
                clean["cipher"] = cipher
                plugin = str(clean.get("plugin") or "").strip()
                if plugin:
                    clean["plugin"] = plugin
                    po = clean.get("plugin-opts") if isinstance(clean.get("plugin-opts"), dict) else {}
                    if plugin == "obfs":
                        mode = str(po.get("mode") or "http").strip().lower()
                        if mode not in ("http", "tls"):
                            continue  # Mihomo 的 simple-obfs 只认 http / tls，websocket 等脏值会让整个配置起不来
                        po = dict(po)
                        po["mode"] = mode
                        clean["plugin-opts"] = po
                    elif plugin == "v2ray-plugin":
                        mode = str(po.get("mode") or "websocket").strip().lower()
                        if mode != "websocket":
                            continue
                        po = dict(po)
                        po["mode"] = mode
                        clean["plugin-opts"] = po
            elif typ == "vmess":
                # 分享链接解析偶尔给出 cipher: null / tls 这类非法值，Mihomo 会直接拒绝启动；统一改回 auto。
                cipher = str(clean.get("cipher") or "").strip().lower()
                if cipher not in ("auto", "aes-128-gcm", "chacha20-poly1305", "none", "zero"):
                    clean["cipher"] = "auto"
                # 部分源里的 vmess 节点没写 alterId，Mihomo 会报 `has unset fields: alterId` 拒绝启动。
                try:
                    clean["alterId"] = int(clean.get("alterId") if clean.get("alterId") is not None else 0)
                except (TypeError, ValueError):
                    clean["alterId"] = 0
            elif typ == "vless":
                if not str(clean.get("uuid") or "").strip():
                    continue
                # 新协议的后量子加密（mlkem768x25519plus…）Mihomo v1.19.35 不认识，遇到会拒绝整份配置；只保留普通 none。
                enc = str(clean.get("encryption") or "").strip().lower()
                if enc not in ("", "none"):
                    continue
                clean.pop("encryption", None)  # Mihomo 默认 none；保留 "none " 这类带空白的原值会被拒绝
                flow = str(clean.get("flow") or "").strip()
                if flow and flow != "xtls-rprx-vision":
                    continue
                if flow:
                    clean["flow"] = flow
                else:
                    clean.pop("flow", None)
            elif typ == "hysteria2":
                # Mihomo 的 hysteria2 只认 obfs=salamander 且必须带 obfs-password；其他写法/大小写会让配置直接起不来。
                obfs = str(clean.get("obfs") or "").strip().lower()
                obfs_pw = str(clean.get("obfs-password") or "").strip()
                if obfs == "salamander" and obfs_pw:
                    clean["obfs"] = "salamander"
                    clean["obfs-password"] = obfs_pw
                else:
                    clean.pop("obfs", None)
                    clean.pop("obfs-password", None)
            elif typ == "wireguard":
                # Mihomo 的 WireGuard 用 base64.StdEncoding 严格解码 key；分享链接里的 key 偶尔少一个 '=' 填充或带非标准字符，
                # 先在本地解码验证 32 字节并补成标准 base64，坏的节点提前剔除，避免一条坏 key 拖垮整份探测配置。
                def _wg_key32(value) -> str | None:
                    raw = str(value or "").strip()
                    if not raw:
                        return None
                    try:
                        key = base64.b64decode(raw + "=" * (-len(raw) % 4), validate=True)
                    except Exception:
                        try:
                            key = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
                        except Exception:
                            return None
                    return base64.b64encode(key).decode("ascii") if len(key) == 32 else None

                priv = _wg_key32(clean.get("private-key"))
                if not priv:
                    continue
                clean["private-key"] = priv
                if clean.get("public-key") is not None:
                    pub = _wg_key32(clean.get("public-key"))
                    if not pub:
                        continue
                    clean["public-key"] = pub
                if clean.get("pre-shared-key") is not None:
                    psk = _wg_key32(clean.get("pre-shared-key"))
                    if not psk:
                        continue
                    clean["pre-shared-key"] = psk
            fp = clean.get("client-fingerprint")
            if fp is not None:
                fp_norm = str(fp).strip().lower()
                clean["client-fingerprint"] = fp_norm if fp_norm in VALID_FINGERPRINTS else "chrome"
            # ws-opts / http-opts / h2-opts 里的 headers 必须是 map；新源里偶尔是 list，Mihomo 会报 expected a map, got slice。
            for opt_key in ("ws-opts", "http-opts", "h2-opts"):
                opts = clean.get(opt_key)
                if opts is None:
                    continue
                if not isinstance(opts, dict):
                    clean.pop(opt_key, None)
                    continue
                hdr = opts.get("headers")
                if hdr is not None and not isinstance(hdr, dict):
                    opts = dict(opts)
                    opts.pop("headers", None)
                    clean[opt_key] = opts
            # 新版分享链接解析会保留 ech-opts，但 Mihomo 只接受标准 base64 编码的 ECH config；
            # 像 "cloudflare-ech.com+udp://1.1.1.1" 这类 URI 写法会让整个配置拒绝启动，非法时去掉该字段（节点仍可普通 TLS 使用）。
            if "ech-opts" in clean:
                ech = clean.get("ech-opts")
                valid_ech = isinstance(ech, dict)
                if valid_ech and ech.get("enable"):
                    raw_cfg = str(ech.get("config") or "").strip()
                    try:
                        valid_ech = bool(raw_cfg) and len(base64.b64decode(raw_cfg + "=" * (-len(raw_cfg) % 4), validate=True)) > 0
                    except Exception:
                        valid_ech = False
                if not valid_ech:
                    clean.pop("ech-opts", None)
            # 新源里有些 http/vless 节点把浏览器指纹写在 `fingerprint`（Mihomo 里那是证书固定字段，类型不对会拒绝启动）：
            # 值像浏览器指纹就挪到 client-fingerprint，否则丢掉这个字段。
            upstream_fp = clean.pop("fingerprint", None)
            if upstream_fp is not None and not clean.get("client-fingerprint"):
                val = str(upstream_fp).strip().lower()
                clean["client-fingerprint"] = val if val in VALID_FINGERPRINTS else "chrome"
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
                # REALITY 必须走 TLS 且要有 servername，个别老源没写 tls/ sni，补齐后 Mihomo 才肯加载（不通由探测去淘汰）。
                clean["tls"] = True
                if not str(clean.get("servername") or clean.get("sni") or "").strip():
                    clean["servername"] = server
                elif not clean.get("servername"):
                    clean["servername"] = str(clean.get("sni"))
            name = str(clean.get("name") or "").replace("\n", " ").strip()[:80]
            base_name = name or f"{typ}-{server}:{port}"
            final_name = base_name
            if final_name in taken_names:
                # 用 while 递增后缀直到全局唯一：原节点名本身可能就叫「xxx · 2」，简单按计数加后缀会撞名，
                # 而 Mihomo 遇到重名会直接拒绝启动。
                idx = used_names.get(base_name, 1) + 1
                while True:
                    suffix = f" · {idx}"
                    final_name = base_name[:80 - len(suffix)] + suffix
                    if final_name not in taken_names:
                        break
                    idx += 1
                used_names[base_name] = idx
            taken_names.add(final_name)
            clean["name"] = final_name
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


def shuffle_probe_order(proxies: list[dict], seed: int) -> list[dict]:
    """Return a seeded shuffle of probe order (subs-check shuffle-test-order style).

    Same seed always yields the same order, making probe ordering reproducible while avoiding
    adjacent candidates from the same source influencing one another during batch probing.
    """
    order = list(proxies)
    random.Random(int(seed)).shuffle(order)
    return order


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
            test_url = STRICT_LATENCY_URL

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


# 国内估算延迟：入口在海外采集机，无法直接测中国大陆到节点的真实 RTT；
# 这里按「出口地区 → 国内常见 RTT 经验区间」+ 复测波动/成功率修正，页面明确标注为估算值。
CN_EST_GROUPS = [
    ({"CN"}, 35, 15, 80),
    ({"HK", "MO"}, 55, 35, 85),
    ({"TW"}, 75, 50, 110),
    ({"JP"}, 95, 65, 135),
    ({"KR"}, 105, 70, 150),
    ({"SG"}, 90, 60, 125),
    ({"VN", "TH", "MY", "PH", "ID", "KH", "LA", "MM"}, 115, 75, 170),
    ({"US"}, 190, 140, 260),
    ({"CA"}, 220, 165, 290),
    ({"AU", "NZ"}, 180, 135, 240),
    ({"AE", "TR", "IL", "SA", "QA", "KW", "BH", "OM", "JO", "LB", "GE", "AM", "AZ"}, 190, 140, 260),
    ({"IN", "PK", "BD", "LK", "NP"}, 155, 110, 210),
    ({"RU", "KZ", "UZ", "KG", "TJ", "TM", "MN"}, 170, 120, 230),
    ({"GB", "IE", "FR", "DE", "NL", "BE", "LU", "CH", "AT", "IT", "ES", "PT", "PL", "CZ", "SK",
      "HU", "RO", "BG", "GR", "HR", "SI", "RS", "BA", "MK", "AL", "ME", "EE", "LV", "LT", "FI",
      "SE", "NO", "DK", "IS", "MD", "BY", "UA", "CY", "MT"}, 250, 190, 330),
    ({"MX", "GT", "CR", "PA", "DO", "CU", "PR", "JM", "TT"}, 255, 200, 330),
    ({"BR", "AR", "CL", "CO", "PE", "EC", "VE", "UY", "PY", "BO"}, 340, 270, 430),
    ({"ZA", "EG", "NG", "KE", "MA", "TN", "DZ", "GH", "ET", "TZ", "UG", "CM", "CI", "SN", "AO",
      "MZ", "ZW", "ZM", "BW", "NA"}, 360, 290, 460),
]
# 让估算可复现：同样的出口地区 + 同样的复测统计，永远得到同一个估算值。
def estimate_cn_latency(
    region_code: str,
    delay_ms: int | None = None,
    jitter: int | None = None,
    delay_ok: int | None = None,
    delay_tries: int | None = None,
) -> tuple[int, list[int]]:
    code = (region_code or "").upper()
    base, lo, hi = 200, 150, 300
    for codes, b, low, high in CN_EST_GROUPS:
        if code in codes:
            base, lo, hi = b, low, high
            break
    penalty = 0
    if jitter is not None:
        penalty += min(70, max(0, int(round(int(jitter) * 1.2))))
    if delay_ok and delay_tries and int(delay_ok) < int(delay_tries):
        penalty += 35  # 复测中有失败：稳定性差，国内晚高峰波动通常更大
    if delay_ms is not None and int(delay_ms) > 300:
        penalty += min(100, int(round((int(delay_ms) - 300) * 0.35)))
    return int(base + penalty), [int(lo + penalty), int(hi + penalty)]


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
    unlock = []
    for spec in U.PLATFORMS:
        pid = spec["id"]
        ok = full = partial = 0
        for n in alive_meta:
            res = (n.get("unlock") or {}).get(pid)
            if not res:
                continue
            ok += 1
            lvl = res.get("level") or ""
            if pid == "chatgpt":
                if lvl == "full":
                    full += 1
                elif lvl == "web":
                    partial += 1
            elif pid == "netflix":
                if lvl == "full":
                    full += 1
                elif lvl == "originals":
                    partial += 1
            elif pid == "wikipedia":
                if lvl == "edit":
                    full += 1
                else:
                    partial += 1
            else:
                full += 1
        unlock.append({"id": pid, "name": spec["name"], "ok": ok, "full": full, "partial": partial})
    speeds = [int(n["speed_kbps"]) for n in alive_meta if isinstance(n.get("speed_kbps"), (int, float))]
    uploads = [int(n["upload_kbps"]) for n in alive_meta if isinstance(n.get("upload_kbps"), (int, float))]
    losses = [int(n["packet_loss_pct"]) for n in alive_meta if isinstance(n.get("packet_loss_pct"), (int, float))]
    return {
        "checked": sum(1 for n in alive_meta if n.get("exit_ip")),
        "graded": len(graded),
        "avg_purity": int(round(sum(graded) / len(graded))) if graded else None,
        "grades": grades,
        "mismatch": sum(1 for n in alive_meta if n.get("mismatch")),
        "services": services,
        "unlock": unlock,
        "speed_checked": len(speeds),
        "avg_speed_kbps": int(round(sum(speeds) / len(speeds))) if speeds else None,
        "max_speed_kbps": max(speeds) if speeds else None,
        "upload_checked": len(uploads),
        "avg_upload_kbps": int(round(sum(uploads) / len(uploads))) if uploads else None,
        "max_upload_kbps": max(uploads) if uploads else None,
        "ssh22_ok": sum(1 for n in alive_meta if n.get("ssh22") is True),
        "ssh22_checked": sum(1 for n in alive_meta if n.get("ssh22") is not None),
        "dns_checked": sum(1 for n in alive_meta if n.get("dns_ip")),
        "dns_mismatch": sum(1 for n in alive_meta if n.get("dns_region_mismatch")),
        "avg_loss_pct": int(round(sum(losses) / len(losses))) if losses else None,
        "revived": sum(1 for n in alive_meta if n.get("revived")),
    }


def finalize_quality(alive_meta: list[dict]) -> dict:
    """Build the snapshot quality summary from the final alive set."""
    q = summarize_quality(alive_meta)
    q["latency_samples"] = STRICT_LATENCY_SAMPLES
    q["latency_retested"] = sum(1 for m in alive_meta if m.get("strict_latency"))
    ests = [m["delay_est_cn_ms"] for m in alive_meta if isinstance(m.get("delay_est_cn_ms"), int)]
    q["avg_est_cn_ms"] = int(round(sum(ests) / len(ests))) if ests else None
    return q


def collect_quality(
    alive_proxies: list[dict],
    alive_meta: list[dict],
    mihomo_bin: str,
    timeout_ms: int = 4000,
    workers: int = 64,
) -> dict:
    """节点体检：真实出口 IP、归属与纯净度（Scamalytics 欺诈分）、服务连通，写进 alive_meta。

    没拿到 trace 的节点会换一批新的本地监听口补测一次（trace 超时放宽到 15 秒）。
    """
    traces: dict[str, dict] = {}
    svc_ok: dict[str, set[str]] = {}
    latency_samples: dict[str, list[int]] = {}
    unlocks: dict[str, dict] = {}
    speeds: dict[str, int | None] = {}
    uploads: dict[str, int | None] = {}
    ssh22s: dict[str, bool | None] = {}
    dns_geos: dict[str, dict] = {}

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

                def check_one(p: dict, port: int) -> tuple[str, dict | None, set[str], list[int], dict, int | None, int | None, bool | None, dict]:
                    name = p["name"]
                    tr = trace_exit(port, timeout=trace_timeout)
                    ok: set[str] = set()
                    q = urllib.parse.quote(name, safe="")
                    delay_url = f"http://127.0.0.1:{ctrl_port}/proxies/{q}/delay"
                    # 严格延迟：同一个节点连续测 3 次，不依赖首次探测的单次结果。
                    samples: list[int] = []
                    for _ in range(STRICT_LATENCY_SAMPLES):
                        try:
                            r = requests.get(
                                delay_url,
                                params={"timeout": timeout_ms, "url": STRICT_LATENCY_URL},
                                timeout=timeout_ms / 1000 + 3.0,
                            )
                            if r.status_code == 200:
                                d = r.json().get("delay")
                                if isinstance(d, (int, float)) and d > 0:
                                    samples.append(int(round(d)))
                        except Exception:
                            pass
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
                    unlock_res: dict = {}
                    speed_kbps: int | None = None
                    upload_kbps: int | None = None
                    ssh22: bool | None = None
                    dns_geo: dict = {}
                    usess = None
                    try:
                        usess = U.make_session(port)
                        unlock_res = U.check_all(usess, timeout=UNLOCK_TIMEOUT)
                        speed_kbps = U.measure_download(usess, timeout=SPEED_TEST_TIMEOUT)
                        upload_kbps = U.measure_upload(usess, timeout=SPEED_UPLOAD_TIMEOUT)
                        dns_geo = U.measure_dns_geo(usess, timeout=DNS_GEO_TIMEOUT) or {}
                    except Exception:
                        pass
                    finally:
                        if usess is not None:
                            try:
                                usess.close()
                            except Exception:
                                pass
                    exit_ip = str((tr or {}).get("ip") or "")
                    try:
                        ssh22 = U.check_ssh22(port, exit_ip, timeout=SSH22_TIMEOUT) if exit_ip else None
                    except Exception:
                        ssh22 = None
                    return name, tr, ok, samples, unlock_res, speed_kbps, upload_kbps, ssh22, dns_geo

                with concurrent.futures.ThreadPoolExecutor(max_workers=min(workers, len(batch))) as ex:
                    futs = [ex.submit(check_one, p, port) for p, port in zip(batch, ports)]
                    for fut in concurrent.futures.as_completed(futs):
                        try:
                            name, tr, ok, samples, unlock_res, speed_kbps, upload_kbps, ssh22, dns_geo = fut.result()
                        except Exception:
                            continue
                        svc_ok[name] = ok
                        latency_samples[name] = samples
                        unlocks[name] = unlock_res
                        speeds[name] = speed_kbps
                        uploads[name] = upload_kbps
                        ssh22s[name] = ssh22
                        if dns_geo:
                            dns_geos[name] = dns_geo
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
    dns_ips = sorted({str((g or {}).get("ip") or "") for g in dns_geos.values() if (g or {}).get("ip")})
    dns_infos = lookup_exit_info(dns_ips) if dns_ips else {}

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
        m["exit_country_zh"] = country_name_zh(exit_code, str(info.get("country") or "")) if exit_code else ""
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
        m["unlock"] = unlocks.get(name, {})
        m["speed_kbps"] = speeds.get(name)
        m["upload_kbps"] = uploads.get(name)
        m["ssh22"] = ssh22s.get(name)
        dns_geo = dns_geos.get(name) or {}
        dns_ip = str(dns_geo.get("ip") or "")
        dns_info = dns_infos.get(dns_ip) or {}
        dns_code = str(dns_info.get("countryCode") or "").upper()
        m["dns_ip"] = dns_ip
        m["dns_geo"] = str(dns_geo.get("geo") or "")
        m["dns_country"] = dns_code
        m["dns_country_zh"] = country_name_zh(dns_code, str(dns_info.get("country") or "")) if dns_code else ""
        m["dns_asn"] = str(dns_info.get("as") or "")
        m["dns_region_mismatch"] = bool(dns_code and exit_code and dns_code != exit_code)
        # 地区以实测出口为准：若这轮出口和当前地区不一致，把地区改成出口国家；节点名里的地区留在 claimed_* 里做「地区不一致」判断。
        if exit_code and exit_code != m.get("region_code"):
            real = region_from_code(exit_code)
            if real:
                m["region"], m["region_code"], m["flag"] = real
        claimed_code = m.get("claimed_region_code") or ""
        m["mismatch"] = bool(exit_code and claimed_code not in ("", "XX") and exit_code != claimed_code)
        samples = latency_samples.get(name) or []
        m["delay_samples"] = list(samples)
        m["delay_ok"] = len(samples)
        m["delay_tries"] = STRICT_LATENCY_SAMPLES
        m["packet_loss_pct"] = int(round((STRICT_LATENCY_SAMPLES - len(samples)) / STRICT_LATENCY_SAMPLES * 100))
        if samples:
            srt = sorted(samples)
            m["delay_min"] = srt[0]
            m["delay_max"] = srt[-1]
            m["delay_jitter"] = srt[-1] - srt[0]
            if len(srt) >= STRICT_LATENCY_MIN_OK:
                mid = len(srt) // 2
                median = srt[mid] if len(srt) % 2 else int(round((srt[mid - 1] + srt[mid]) / 2))
                m["delay_ms"] = median
                m["strict_latency"] = True
            else:
                m["delay_ms"] = srt[0]
                m["strict_latency"] = False
        else:
            m["delay_min"] = None
            m["delay_max"] = None
            m["delay_jitter"] = None
            m["strict_latency"] = False
        est, est_range = estimate_cn_latency(
            m.get("region_code") or "", m.get("delay_ms"), m.get("delay_jitter"),
            m.get("delay_ok"), m.get("delay_tries"),
        )
        m["delay_est_cn_ms"] = est
        m["delay_est_cn_range"] = est_range
        m["delay_est_method"] = "region_heuristic_v1"
    return finalize_quality(alive_meta)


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
    added: list[dict] = []
    for _misses, _streak, _purity, _speed, _delay, p, meta in candidates[:limit]:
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


def build_snapshot(
    source_infos: list[dict],
    total_collected: int,
    alive_meta: list[dict],
    generated_at: str,
    history: list[dict],
    quality: dict,
    outputs: dict | None = None,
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
    html_path.write_text(marker.sub(lambda x: x.group(1) + payload + x.group(3), text, count=1), encoding="utf-8")
    return True


def main() -> int:
    ap = argparse.ArgumentParser(description="Refresh NodePulse subscription and site snapshot")
    ap.add_argument("--project-root", default=str(Path(__file__).resolve().parent.parent))
    ap.add_argument("--mihomo", default=os.environ.get("MIHOMO_BIN", ""))
    ap.add_argument("--timeout-ms", type=int, default=4000)
    ap.add_argument("--workers", type=int, default=256)
    ap.add_argument("--max-alive", type=int, default=200)
    ap.add_argument("--revival-limit", type=int, default=REVIVAL_LIMIT)
    ap.add_argument("--revival-keep-rounds", type=int, default=REVIVAL_KEEP_ROUNDS)
    ap.add_argument("--probe-seed", type=int, default=0, help="probe-order shuffle seed; 0 = current CST hour (YYYYMMDDHH)")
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
    try:
        ensure_submorph()
    except Exception as exc:
        print(f"submorph engine unavailable: {exc}", file=sys.stderr)
        return 2

    started = time.time()
    source_infos: list[dict] = []
    rows_by_source: list[list[dict]] = []
    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
        futs = [ex.submit(collect_source, s) for s in SOURCES]
        for fut in futs:
            rows, info = fut.result()
            rows_by_source.append(rows)
            source_infos.append(info)
            print(f"source {info['name']}: ok={info['ok']} count={info['count']} {('err=' + info['error']) if info['error'] else ''}")

    # raw.githubusercontent.com 在大量并发/共享出口时偶发 `503 Backend.max_conn reached`；
    # 首轮失败的源按顺序带短暂间隔重试一次，避免把瞬时 503 当成死源（刷新耗时足够覆盖这几十秒）。
    failed = [(i, s) for i, (s, info) in enumerate(zip(SOURCES, source_infos)) if not info["ok"]]
    if failed:
        print(f"retrying {len(failed)} failed sources once sequentially…", flush=True)
        recovered = 0
        for i, s in failed:
            time.sleep(0.6)
            rows, info = collect_source(s, timeout=25)
            if info["ok"]:
                rows_by_source[i] = rows
                source_infos[i] = info
                recovered += 1
        print(f"retry pass: recovered {recovered}/{len(failed)} sources", flush=True)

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

    probe_seed = args.probe_seed if args.probe_seed else int(now_cst().strftime("%Y%m%d%H"))
    proxies = shuffle_probe_order(proxies, probe_seed)
    print(f"probe order: shuffled {len(proxies)} candidates (seed={probe_seed})")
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
    revived_rows = load_revival_pool(
        site, old_snapshot, alive_proxies, alive_meta,
        limit=args.revival_limit, keep_rounds=args.revival_keep_rounds,
    )
    if revived_rows:
        print(f"revival pool: queued {len(revived_rows)} candidates (previous-round + multi-round history) for quality retest")

    # Write files only after a full successful-ish pass; if all probes fail, keep the old subscription intact.
    if not alive_meta:
        print("no alive nodes — keeping previous subscription and site files", file=sys.stderr)
        return 1

    quality = collect_quality(
        alive_proxies, alive_meta, mihomo_bin, timeout_ms=args.timeout_ms, workers=args.workers
    )
    print(
        f"quality: checked={quality.get('checked')} graded={quality.get('graded')} "
        f"avg_purity={quality.get('avg_purity')} mismatch={quality.get('mismatch')} "
        f"unlock={sum(1 for n in alive_meta if n.get('unlock'))}/{len(alive_meta)} "
        f"speed={quality.get('speed_checked', 0)}/{len(alive_meta)} "
        f"upload={quality.get('upload_checked', 0)}/{len(alive_meta)} "
        f"ssh22={quality.get('ssh22_ok', 0)} dns={quality.get('dns_checked', 0)} "
        f"revived={sum(1 for m in alive_meta if m.get('revived'))}/{len(revived_rows)} "
        f"in {time.time() - started:.0f}s"
    )
    # 严格延迟：3 次里成功少于 2 次直接淘汰；全部节点都不达标时才保留上一批数据，避免发布空订阅。
    kept = [m for m in alive_meta if int(m.get("delay_ok") or 0) >= STRICT_LATENCY_MIN_OK]
    if kept and len(kept) < len(alive_meta):
        keep_names = {m["name"] for m in kept}
        print(f"strict latency: dropped {len(alive_meta) - len(kept)} nodes with <{STRICT_LATENCY_MIN_OK}/{STRICT_LATENCY_SAMPLES} valid samples")
        alive_meta = kept
        alive_proxies = [p for p in alive_proxies if p["name"] in keep_names]
    elif not kept:
        print("strict latency: no node passed 3-sample retest — keeping previous site files", file=sys.stderr)
        return 1
    quality = finalize_quality(alive_meta)
    # 用 3 次中位延迟重新排序，clash-lite、地区分组与网页排行都以严格复测后的值为准。
    rank = {m["name"]: i for i, m in enumerate(sorted(
        alive_meta, key=lambda x: (int(x.get("delay_ms") or 999999), -int(x.get("streak") or 1), x["name"])
    ))}
    alive_meta.sort(key=lambda m: rank[m["name"]])
    alive_proxies.sort(key=lambda p: rank.get(p.get("name"), 10**9))
    attach_node_history(alive_meta, old_snapshot)

    generated_at = now_cst().isoformat(timespec="seconds")
    history: list[dict] = [h for h in (old_snapshot.get("history") or []) if isinstance(h, dict) and h.get("t")]
    history = [h for h in history if h.get("t") != generated_at][-47:]
    stable = sum(1 for n in alive_meta if int(n.get("streak") or 1) >= 2)
    prev_keys = {streak_key(n) for n in (old_snapshot.get("nodes") or []) if isinstance(n, dict) and n.get("server")}
    curr_keys = {streak_key(p) for p in alive_proxies}
    new_count, dropped_count = len(curr_keys - prev_keys), len(prev_keys - curr_keys)
    history.append({
        "t": generated_at, "alive": len(alive_meta), "total": len(proxies), "stable": stable,
        "new": new_count, "dropped": dropped_count,
    })

    prev_proxies: list[dict] = []
    proxies_path = site / "proxies.json"
    if proxies_path.exists():
        try:
            prev_payload = json.loads(proxies_path.read_text("utf-8"))
            if isinstance(prev_payload, dict) and isinstance(prev_payload.get("proxies"), list):
                prev_proxies = [x for x in prev_payload["proxies"] if isinstance(x, dict)]
        except Exception:
            prev_proxies = []

    outputs = write_all_outputs(site, alive_proxies, alive_meta, generated_at, lite_count=LITE_COUNT)
    fmt = outputs["formats"]
    pool_kept = update_revival_pool(
        site, old_snapshot, prev_proxies, alive_proxies, alive_meta, generated_at,
        keep_rounds=args.revival_keep_rounds,
    )
    print(f"revival pool history: kept {pool_kept} failed/offline candidates for up to {args.revival_keep_rounds} rounds")
    snapshot = build_snapshot(
        source_infos, len(proxies), alive_meta, generated_at,
        history=history, quality=quality, outputs=outputs,
    )
    data_path.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    index = site / "index.html"
    if index.exists() and not inject_snapshot(index, snapshot):
        print("error: snapshot marker not found in site/index.html; refusing to publish stale HTML", file=sys.stderr)
        return 1
    ok, errors, checked_counts = validate_site(site)
    counts_text = " ".join(f"{name}={n}" for name, n in checked_counts.items() if name in (
        "clash.yaml", "clash-lite.yaml", "clash-stable.yaml", "clash-pure.yaml", "clash-ai.yaml",
        "clash-media.yaml", "clash-asia.yaml", "clash-fast.yaml", "clash-asia-fast.yaml",
        "v2ray.txt", "shadowrocket.txt", "surge.conf", "surfboard.conf", "quantumultx.conf",
        "loon.conf", "shadowrocket.conf", "stash.yaml", "egern.yaml", "xray.json", "uri.txt",
        "singbox.json", "proxies.json",
    ))
    if not ok:
        for err in errors:
            print(f"selfcheck: {err}", file=sys.stderr)
        print("selfcheck: FAILED — refusing to publish invalid artifacts", file=sys.stderr)
        return 1
    print(f"selfcheck: OK {len(checked_counts)}/{len(checked_counts)} outputs | {counts_text}")
    print(
        f"wrote {site / 'data.json'} (version={VERSION}, alive={len(alive_meta)}, stable={stable}, "
        f"clash-lite={fmt['clash-lite.yaml']['count']}, stable-sub={fmt['clash-stable.yaml']['count']}, "
        f"format counts recorded in data.json outputs)"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())