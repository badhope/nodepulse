#!/usr/bin/env python3
"""Source catalog loading plus subscription fetching, web/article resolution and share-link parsing."""
from __future__ import annotations

import html as html_lib
import json
import re
import sys
import urllib.parse
from datetime import datetime
from pathlib import Path

import yaml
from bs4 import BeautifulSoup
from requests.adapters import HTTPAdapter
from requests import Session
from urllib3.util.retry import Retry

from regions import now_cst
from submorph_client import SubmorphError, submorph_convert
from version import VERSION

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


# 合并手工 + 自动网页源，collect.py 采集时直接遍历 SOURCES（必须放在函数定义之后）。
SOURCES += load_web_sources()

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
    status_forcelist=(429, 500, 502, 503, 504), allowed_methods=frozenset(["GET"]), raise_on_status=False,
)
_HTTP = Session()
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


def resolve_web_source(src: dict, timeout: int = 30) -> tuple[list[str], list[str], str]:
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
