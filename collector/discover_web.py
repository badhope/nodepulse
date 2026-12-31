#!/usr/bin/env python3
"""Discover new non-GitHub free-node websites automatically.

Flow (runs in GitHub Actions after the GitHub source discovery):
  1. Start from `collector/web_candidates.json` seeds plus outbound links found on
     existing web sources (friend links / related sites).
  2. Skip domains already covered by `sources_web.json`, `sources_web_auto.json` or built-in sources.
  3. Auto-detect whether a site publishes a stable subscription link, or daily article pages
     that contain dated subscription links; derive `article_pattern` / `sub_pattern` regexes.
  4. Resolve through the exact same path as the collector, fetch sample proxies, probe them
     with Mihomo, and append qualified sites to `collector/sources_web_auto.json`.
  5. Prune auto web sources whose articles are stale / missing / 404/410.
"""
from __future__ import annotations

import argparse
import html as html_lib
import json
import os
import re
import shutil
import sys
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests
import tldextract
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect as C  # noqa: E402

CST = timezone(timedelta(hours=8))
WEB_AUTO_FILE = HERE / "sources_web_auto.json"
WEB_MANUAL_FILE = HERE / "sources_web.json"
CANDIDATES_FILE = HERE / "web_candidates.json"
SESSION = requests.Session()
SESSION.headers.update({
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/124.0 Safari/537.36 NodePulse-discovery",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
})
HTTP_RETRY = requests.adapters.HTTPAdapter(max_retries=2, pool_connections=8, pool_maxsize=8)
SESSION.mount("https://", HTTP_RETRY)
SESSION.mount("http://", HTTP_RETRY)

DATE_PAT = r"(?:20\d{2}[-/]\d{1,2}[-/]\d{1,2}|20\d{2}\d{4})"
DATE_RE = re.compile(DATE_PAT)
SUB_RE = re.compile(r"https?://[^\s\"'<>\\]+?\.(?:ya?ml|yml|txt)(?:\?[^\s\"'<>]*)?", re.I)
ARTICLE_HINT_RE = re.compile(
    r"(free[-_]?(?:node|nodes|clash|v2ray)|clash[-_]?node|v2ray[-_]?free|shadowrocket|"
    r"node[-_]?share|节点|订阅|每日|free[-_]?proxy)", re.I)
BAD_HOST_RE = re.compile(
    r"(github\.com|githubusercontent\.com|twitter\.com|x\.com|facebook\.com|t\.me|telegram\.me|"
    r"youtube\.com|youtu\.be|instagram\.com|tiktok\.com|google\.com|bing\.com|baidu\.com|"
    r"weibo\.com|qq\.com|cloudflare\.com|jsdelivr\.net|gstatic\.com|beian|miit\.gov\.cn|"
    r"w3\.org|schema\.org)", re.I)
BAD_PATH_RE = re.compile(
    r"(\.(?:css|js|png|jpe?g|webp|svg|gif|ico|zip|rar|7z|gz|exe|apk|dmg|pdf|mp4|mp3|woff2?|ttf)(?:$|\?)|"
    r"/(?:robots\.txt|sitemap[^/]*\.xml|ads\.txt|manifest\.json|feed\.xml)$)", re.I)
BAD_SUB_RE = re.compile(
    r"(robots\.txt|ads\.txt|sitemap|placeholder|example\.(?:com|org)|cdn/.+\.txt$|"
    r"/(?:style|theme|app|main|config|analytics|ads)[^/]*\.txt$)", re.I)
KNOWN_HOSTS_EXTRA = {"127.0.0.1", "localhost"}
PLATFORM_HOST_RE = re.compile(r"(^|\.)(github\.com|githubusercontent\.com|gitee\.com|gitcode\.com)$", re.I)
SEARCH_QUERIES = [
    '"free clash nodes"',
    '"free v2ray nodes"',
    '"free shadowrocket nodes"',
    '"免费节点" "Clash"',
    '"每日免费节点" "Clash"',
]

FILE_CACHE: dict[str, tuple[int, str, str]] = {}
# 用 tldextract 自带的 Public Suffix List 快照（suffix_list_urls=() 不联网）替代手写「取最后两段」，
# 正确识别 co.uk / com.cn / com.au 等二级公共后缀，避免把不同站点的 root domain 误合并。
_TLD_EXTRACT = tldextract.TLDExtract(suffix_list_urls=())


def now_cst() -> datetime:
    return datetime.now(CST)


def root_domain(host: str) -> str:
    raw = (host or "").strip().lower()
    if not raw:
        return ""
    # 调用方可能传 urlparse().netloc（带端口/用户信息），也兼容纯 host 参数。
    if "://" in raw:
        parsed = urllib.parse.urlparse(raw)
        hostname = parsed.hostname or ""
    elif any(ch in raw for ch in "/@:?#"):
        hostname = urllib.parse.urlsplit("//" + raw).hostname or ""
    else:
        hostname = raw
    hostname = hostname.strip().lower().rstrip(".")
    if not hostname:
        return ""
    ext = _TLD_EXTRACT(hostname)
    return ext.top_domain_under_public_suffix or ext.domain or hostname


def url_root(url: str) -> str:
    try:
        return root_domain(urllib.parse.urlparse(url).hostname or "")
    except Exception:
        return ""


def load_json_list(path: Path) -> list[dict]:
    if not path.exists():
        return []
    try:
        raw = json.loads(path.read_text("utf-8"))
    except Exception as exc:
        print(f"warning: cannot read {path.name}: {exc}", file=sys.stderr)
        return []
    if not isinstance(raw, list):
        return []
    return [x for x in raw if isinstance(x, dict)]


def fetch_text(url: str, timeout: int = 15) -> tuple[int, str, str]:
    """Return (status, final_url, text); cached within one discovery run."""
    if url in FILE_CACHE:
        return FILE_CACHE[url]
    try:
        r = SESSION.get(url, timeout=timeout, allow_redirects=True)
        text = r.text or ""
        result = (r.status_code, r.url, text)
    except Exception:
        result = (0, url, "")
    FILE_CACHE[url] = result
    return result


def fetch_sub_rows(url: str, timeout: int = 20) -> tuple[list[dict], dict]:
    return C.fetch_source({"name": "web-probe", "url": url}, timeout=timeout)


def extract_links(text: str, base: str) -> list[str]:
    soup = BeautifulSoup(text or "", "html.parser")
    out: list[str] = []
    for a in soup.find_all("a", href=True):
        href = html_lib.unescape(str(a.get("href") or "")).strip()
        if not href or href.startswith(("#", "javascript:", "mailto:", "tel:")):
            continue
        u = urllib.parse.urljoin(base, href)
        if not u.startswith(("http://", "https://")):
            continue
        if u not in out and not BAD_PATH_RE.search(u):
            out.append(u)
    return out


def extract_sub_urls(text: str, base: str) -> list[str]:
    hay = html_lib.unescape(text or "")
    urls: list[str] = []
    for m in SUB_RE.finditer(hay):
        u = m.group(0).rstrip(".,);'\"")
        if u not in urls:
            urls.append(u)
    for u in extract_links(hay, base):
        p = urllib.parse.urlparse(u).path.lower()
        if re.search(r"\.(?:ya?ml|yml|txt)$", p) and u not in urls:
            urls.append(u)
    out = []
    for u in urls:
        if BAD_PATH_RE.search(u) or BAD_SUB_RE.search(u):
            continue
        host = urllib.parse.urlparse(u).netloc.lower()
        if PLATFORM_HOST_RE.search(host):
            continue
        out.append(u)
    return out


def derive_article_pattern(article_url: str) -> str:
    path = urllib.parse.urlparse(article_url).path or "/"
    clean_path = path.rstrip("/") or "/"
    parent = clean_path.rsplit("/", 1)[0] + "/" if "/" in clean_path else "/"
    m = DATE_RE.search(path)
    if m:
        if parent != "/" and len(parent) > 1:
            return re.escape(parent) + r'[^"\']*?(?:' + DATE_PAT + r')[^"\']*'
        pre = path[: m.start()]
        if pre and pre != "/":
            return re.escape(pre) + r'(?:' + DATE_PAT + r')[^"\']*'
        return r'[^"\']*(?:' + DATE_PAT + r')[^"\']*'
    return re.escape(parent) + r'[^"\']+'


def derive_sub_pattern(sub_url: str) -> str:
    u = urllib.parse.urlparse(sub_url)
    host = re.escape((u.netloc or "").lower())
    segments = (u.path or "/").split("/")
    keep: list[str] = []
    for seg in segments[1:-1]:
        if re.search(r"20\d{2}|^\d{1,2}$", seg):
            break
        keep.append(seg)
    prefix = "/" + ("/".join(keep) + "/" if keep else "")
    return r"https?://" + host + re.escape(prefix) + r'[^"\'\s<>]*\.(?:ya?ml|yml|txt)'


def derive_fresh_article_spec(listing_url: str, listing_text: str, min_valid: int) -> dict | None:
    """Inspect a listing/home page and auto-derive an article-based web source spec."""
    base_host = urllib.parse.urlparse(listing_url).netloc.lower()
    links = extract_links(listing_text, listing_url)
    candidates: list[tuple[int, str, str]] = []
    seen: set[str] = set()
    for u in links:
        p = urllib.parse.urlparse(u)
        if p.netloc.lower() != base_host:
            continue
        path = p.path or "/"
        if path in ("", "/") or u.rstrip("/") == listing_url.rstrip("/"):
            continue
        score = 0
        if DATE_RE.search(path):
            score += 3
        if ARTICLE_HINT_RE.search(u):
            score += 2
        if path.endswith((".htm", ".html", ".php", "/")):
            score += 1
        if score < 3:
            continue
        if u in seen:
            continue
        seen.add(u)
        candidates.append((score, C._date_key(u), u))
    candidates.sort(key=lambda x: (x[1], x[0]), reverse=True)
    # Keep latest articles first; try a few in case the first link is a non-subscription roundup.
    for _score, _date, art_url in candidates[:6]:
        st, final_art, art_text = fetch_text(art_url, timeout=15)
        if st != 200 or not art_text:
            continue
        subs = extract_sub_urls(art_text, final_art)
        if not subs:
            continue
        chosen_sub = ""
        chosen_rows: list[dict] = []
        for sub in subs[:6]:
            rows, info = fetch_sub_rows(sub, timeout=20)
            if info.get("ok") and len(rows) >= min_valid:
                chosen_sub = sub
                chosen_rows = rows
                break
        if not chosen_sub:
            continue
        art_pat = derive_article_pattern(art_url)
        sub_pat = derive_sub_pattern(chosen_sub)
        if not re.search(art_pat, art_url, flags=re.I):
            continue
        if not re.search(sub_pat, art_text, flags=re.I):
            continue
        spec = {
            "name": "",
            "kind": "article",
            "url": listing_url,
            "article_pattern": art_pat,
            "sub_pattern": sub_pat,
            "article_limit": 1,
            "sub_limit": 5,
            "max_age_days": 3,
        }
        resolved_subs, arts, err = C.resolve_web_source(spec, timeout=20)
        if err or not resolved_subs:
            continue
        # Confirm the latest matched article still points at our live subscription URL host/path family.
        chosen_root = url_root(chosen_sub)
        if not any(u == chosen_sub or url_root(u) == chosen_root for u in resolved_subs):
            continue
        return {"spec": spec, "rows": chosen_rows, "sub_url": chosen_sub, "article_url": arts[0] if arts else art_url}
    return None


def detect_candidate(url: str, min_valid: int, timeout: int = 15) -> dict | None:
    """Detect one candidate site/page as a direct or article web source."""
    st, final_url, text = fetch_text(url, timeout=timeout)
    if st != 200 or not text:
        return None
    # 1) The candidate page itself may already be a subscription URL (YAML/TXT/base64/links).
    rows, info = fetch_sub_rows(final_url, timeout=20)
    if info.get("ok") and len(rows) >= min_valid:
        spec = {"name": "", "kind": "direct", "url": final_url}
        return {"spec": spec, "rows": rows, "sub_url": final_url, "article_url": ""}
    # 2) Stable direct subscription links embedded on the landing page.
    for sub in extract_sub_urls(text, final_url)[:8]:
        if DATE_RE.search(sub):
            continue
        rows, info = fetch_sub_rows(sub, timeout=20)
        if info.get("ok") and len(rows) >= min_valid:
            spec = {"name": "", "kind": "direct", "url": sub}
            return {"spec": spec, "rows": rows, "sub_url": sub, "article_url": ""}
    # 3) Daily article listing page -> derive article/subscription regexes automatically.
    found = derive_fresh_article_spec(final_url, text, min_valid=min_valid)
    if found:
        found["spec"]["url"] = final_url
        return found
    return None


def load_known_sources() -> tuple[list[dict], set[str]]:
    manual = load_json_list(WEB_MANUAL_FILE)
    auto = load_json_list(WEB_AUTO_FILE)
    known_roots: set[str] = set()
    for it in manual + auto:
        r = url_root(str(it.get("url") or ""))
        if r:
            known_roots.add(r)
    for s in C.SOURCES:
        if s.get("_web"):
            r = url_root(str(s.get("url") or ""))
            if r:
                known_roots.add(r)
    return manual + auto, known_roots


def prune_dead_auto_web(existing: list[dict], dry_run: bool = False) -> list[dict]:
    kept: list[dict] = []
    dropped = 0
    for src in existing:
        _subs, _arts, err = C.resolve_web_source(src, timeout=15)
        stale = bool(err) and (
            "stale article" in err or "no article link matched" in err
            or "404" in err or "410" in err or "missing " in err
        )
        if stale:
            dropped += 1
            print(f"prune dead auto web source: {src.get('name')} ({err[:100]})", flush=True)
            continue
        kept.append(src)
    if dropped:
        print(f"pruned {dropped} dead auto web sources", flush=True)
        if not dry_run:
            WEB_AUTO_FILE.write_text(json.dumps(kept, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return kept


def collect_seed_candidates(manual_and_auto: list[dict], known_roots: set[str]) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for it in load_json_list(CANDIDATES_FILE):
        url = str(it.get("url") or "").strip()
        if not url.startswith(("http://", "https://")):
            continue
        root = url_root(url)
        if not root or root in known_roots or root in seen or BAD_HOST_RE.search(root):
            continue
        # Only keep one candidate URL per root domain (prefer a listing/home page).
        seen.add(root)
        out.append((url, str(it.get("note") or "seed")))
    return out


def collect_link_candidates(manual_and_auto: list[dict], known_roots: set[str], limit: int = 20) -> list[tuple[str, str]]:
    """Crawl outbound links from existing web sources (blogrolls, related sites)."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set(known_roots)
    for src in manual_and_auto:
        page_url = str(src.get("url") or "")
        if not page_url:
            continue
        st, final_url, text = fetch_text(page_url, timeout=12)
        if st != 200 or not text:
            continue
        for u in extract_links(text, final_url)[:200]:
            p = urllib.parse.urlparse(u)
            host = (p.hostname or "").lower()
            root = root_domain(host)
            if not root or root in seen or BAD_HOST_RE.search(host):
                continue
            if not re.search(r"clash|v2ray|node|freenode|free-node|proxy|代理|节点|机场|订阅", host + " " + p.path, re.I):
                continue
            seen.add(root)
            homepage = f"{p.scheme}://{p.netloc}/"
            listing = u if re.search(r"free[-_]?node|node|clash|v2ray", p.path, re.I) else homepage
            out.append((listing, f"outbound from {url_root(page_url)}"))
            if len(out) >= limit:
                return out
    return out


def collect_search_candidates(known_roots: set[str], limit: int = 15) -> list[tuple[str, str]]:
    """Best-effort Bing HTML discovery for new free-node sites."""
    out: list[tuple[str, str]] = []
    seen: set[str] = set(known_roots)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36",
        "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    }
    for q in SEARCH_QUERIES:
        try:
            r = requests.get("https://www.bing.com/search", params={"q": q, "count": 30}, headers=headers, timeout=12)  # type: ignore[arg-type]
            if r.status_code != 200:
                continue
            text = r.text or ""
        except Exception:
            continue
        for a in BeautifulSoup(text, "html.parser").select("li.b_algo h2 a[href]"):
            u = html_lib.unescape(str(a.get("href") or "")).strip()
            if not u.startswith(("http://", "https://")):
                continue
            p = urllib.parse.urlparse(u)
            host = (p.hostname or "").lower()
            root = root_domain(host)
            if not root or root in seen or BAD_HOST_RE.search(host) or PLATFORM_HOST_RE.search(host):
                continue
            path = p.path or "/"
            if not re.search(r"clash|v2ray|node|proxy|shadowrocket|机场|节点|free[-_]?nodes?", host + path, re.I):
                continue
            seen.add(root)
            if path == "/":
                cand = f"{p.scheme}://{p.netloc}/"
            else:
                cand = u
            out.append((cand, f"search: {q}"))
            if len(out) >= limit:
                return out
    return out


def dedupe_candidates(cands: list[tuple[str, str]], known_roots: set[str], limit: int) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    seen: set[str] = set()
    for url, note in cands:
        root = url_root(url)
        if not root or root in seen or root in known_roots:
            continue
        seen.add(root)
        out.append((url, note))
        if len(out) >= limit:
            break
    return out


def unique_proxies(rows: list[dict], limit: int = 8000) -> list[dict]:
    valid = C.normalize_proxies([rows[:limit]], limit=limit)
    uniq: list[dict] = []
    seen: set[tuple[str, int]] = set()
    for p in valid:
        ep = (str(p.get("server", "")).lower(), int(p.get("port") or 0))
        if ep in seen:
            continue
        seen.add(ep)
        uniq.append(p)
    return uniq


def write_summary(candidates_n: int, probed_n: int, added_n: int) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(
                "## NodePulse 非 GitHub 网页源自动发现\n\n"
                f"- 评估候选站点：{candidates_n}\n"
                f"- 可解析且有效候选：{probed_n}\n"
                f"- 本轮新增合格网页源：{added_n}\n"
                "- 自动模式：站点种子 + 现有网页源外链 → 自动识别直链订阅或每日文章正则 → 抽样 Mihomo 探测\n"
            )
    except Exception:
        pass


def main() -> int:
    ap = argparse.ArgumentParser(description="Discover non-GitHub free-node websites automatically")
    ap.add_argument("--mihomo", default=os.environ.get("MIHOMO_BIN", "mihomo"))
    ap.add_argument("--max-candidates", type=int, default=30, help="最多评估多少个候选站点")
    ap.add_argument("--min-valid", type=int, default=15, help="至少解析出多少个有效节点")
    ap.add_argument("--min-alive", type=int, default=2, help="抽样探测至少多少个存活节点")
    ap.add_argument("--timeout-ms", type=int, default=3500)
    ap.add_argument("--workers", type=int, default=64)
    ap.add_argument("--dry-run", action="store_true", help="只检测，不写入 sources_web_auto.json")
    args = ap.parse_args()

    mihomo_bin = args.mihomo or "mihomo"
    if not os.path.exists(mihomo_bin) and not shutil.which(mihomo_bin):
        print(f"mihomo not found: {mihomo_bin}", file=sys.stderr)
        return 2
    try:
        C.ensure_submorph()
    except Exception as exc:
        print(f"submorph engine unavailable: {exc}", file=sys.stderr)
        return 2

    existing_auto = load_json_list(WEB_AUTO_FILE)
    existing_auto = prune_dead_auto_web(existing_auto, dry_run=args.dry_run)
    manual_and_auto, known_roots = load_known_sources()
    known_roots.update(url_root(str(x.get("url") or "")) for x in existing_auto if x.get("url"))

    search_cands = collect_search_candidates(known_roots, limit=15)
    link_cands = collect_link_candidates(manual_and_auto, known_roots, limit=16)
    seeds = collect_seed_candidates(manual_and_auto, known_roots)
    candidates = dedupe_candidates(search_cands + link_cands + seeds, known_roots, limit=args.max_candidates)
    print(
        f"web discover start: search={len(search_cands)} outbound={len(link_cands)} seeds={len(seeds)} "
        f"evaluating={len(candidates)} known_roots={len(known_roots)}",
        flush=True,
    )

    pending: list[dict] = []
    cid = 0
    seen_roots = set(known_roots)
    for idx, (url, note) in enumerate(candidates):
        root = url_root(url)
        if root in seen_roots:
            continue
        seen_roots.add(root)
        try:
            found = detect_candidate(url, min_valid=args.min_valid)
        except Exception as exc:
            print(f"[{idx + 1}/{len(candidates)}] {url}: detect error {type(exc).__name__}: {exc}"[:220], flush=True)
            continue
        if not found:
            print(f"[{idx + 1}/{len(candidates)}] {url}: no live subscription/article pattern", flush=True)
            continue
        spec = found["spec"]
        spec["url"] = str(spec.get("url") or url)
        rows = found.get("rows") or []
        uniq = unique_proxies(rows)
        if len(uniq) < args.min_valid:
            print(f"[{idx + 1}/{len(candidates)}] {url}: detected but valid={len(uniq)} < {args.min_valid}", flush=True)
            continue
        cid += 1
        sample = [dict(p) for p in uniq[:30]]
        for j, p in enumerate(sample):
            p["name"] = f"w{cid:04d}__{j:02d}"
        spec["name"] = f"web/{root}"
        pending.append({
            "cid": cid, "root": root, "spec": spec, "note": note,
            "sub_url": found.get("sub_url", ""), "article_url": found.get("article_url", ""),
            "valid": len(uniq), "sample": sample,
        })
        print(
            f"[{idx + 1}/{len(candidates)}] candidate ok {root} kind={spec.get('kind')} "
            f"valid={len(uniq)} url={spec['url']}",
            flush=True,
        )

    if not pending:
        print("no candidate web source with enough valid nodes", flush=True)
        write_summary(len(candidates), 0, 0)
        return 0

    all_samples = [p for it in pending for p in it["sample"]]
    print(f"probing {len(all_samples)} sample nodes from {len(pending)} web candidates with Mihomo...", flush=True)
    probes, err = C.probe_nodes(all_samples, mihomo_bin, timeout_ms=args.timeout_ms, workers=args.workers)
    if err:
        print(f"probe error: {err[:240]}", file=sys.stderr)
    alive_by_cid: dict[int, int] = {}
    for p in probes:
        name = str(p.get("name") or "")
        if not name.startswith("w") or "__" not in name:
            continue
        try:
            k = int(name[1:name.index("__")])
        except Exception:
            continue
        alive_by_cid[k] = alive_by_cid.get(k, 0) + 1

    added: list[dict] = []
    stamp = now_cst().isoformat(timespec="seconds")
    for it in pending:
        alive = alive_by_cid.get(it["cid"], 0)
        sample_n = len(it["sample"])
        qualified = alive >= args.min_alive and (alive / max(1, sample_n) >= 0.05 or alive >= 5)
        print(
            f"  {it['spec']['name']} ({it['spec'].get('kind')}): valid={it['valid']} "
            f"sample={sample_n} alive={alive} {'QUALIFIED' if qualified else 'skip'}",
            flush=True,
        )
        if not qualified:
            continue
        spec = dict(it["spec"])
        spec.update({
            "added_at": stamp,
            "via": "web-auto",
            "note": f"自动发现网页源（{it['note']}）；自动识别 {spec.get('kind')} 模式",
            "valid_nodes": it["valid"],
            "sample": sample_n,
            "alive_sample": alive,
        })
        if it.get("article_url"):
            spec["article"] = it["article_url"]
        added.append(spec)

    added.sort(key=lambda x: (-x.get("alive_sample", 0), -x.get("valid_nodes", 0), str(x.get("name", "")).lower()))
    print(f"qualified web sources: {len(added)} from {len(pending)} pending candidates", flush=True)
    for x in added:
        print(f"  + {x['name']} ({x.get('kind')}) url={x['url']} alive {x['alive_sample']}/{x['sample']}", flush=True)

    if added and not args.dry_run:
        existing_auto.extend(added)
        WEB_AUTO_FILE.write_text(json.dumps(existing_auto, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {WEB_AUTO_FILE} ({len(existing_auto)} auto web sources total)", flush=True)
    write_summary(len(candidates), len(pending), len(added))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())