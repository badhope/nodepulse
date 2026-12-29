#!/usr/bin/env python3
"""Discover new public GitHub subscription sources automatically.

Flow (runs in GitHub Actions on a schedule, or locally with a GitHub token):
  1. GitHub repository search (keywords/topics) + code search (common file names), recent pushes only.
  2. Skip repos/sources already in `collector/sources_auto.json` or the built-in SOURCES.
  3. Inspect candidate repo trees, download a few likely subscription files, parse with the same
     parser as the collector, and keep only files with enough valid proxies.
  4. Live-probe a sample of each candidate's proxies through Mihomo; qualified sources are appended
     to `collector/sources_auto.json` and picked up by the next refresh.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import sys
import time
import urllib.parse
from datetime import datetime, timedelta, timezone
from pathlib import Path

import requests

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import collect as C  # noqa: E402

CST = timezone(timedelta(hours=8))
API = "https://api.github.com"
TOKEN = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN") or ""
AUTO_FILE = HERE / "sources_auto.json"

QUERIES = [
    "clash subscription in:name,description",
    "clash configs in:name,description",
    "clash nodes in:name,description",
    "clash yaml in:name,description",
    "mihomo subscription in:name,description",
    "v2ray subscription in:name,description",
    "v2ray configs in:name,description",
    "vless configs in:name,description",
    "vless subscription in:name,description",
    "vmess configs in:name,description",
    "hysteria2 nodes in:name,description",
    "free vpn subscription in:name,description",
    "free proxy subscription in:name,description",
    "clash 订阅 in:name,description",
    "clash 节点 in:name,description",
    "免费订阅 in:name,description",
    "公益节点 in:name,description",
    "节点分享 in:name,description",
    "代理节点 in:name,description",
    "订阅链接 in:name,description",
    "topic:clash",
    "topic:clash-meta",
    "topic:mihomo",
    "topic:v2ray",
    "topic:vless",
    "topic:free-nodes",
]

CODE_QUERIES = [
    "filename:clash.yaml",
    "filename:clash.yml",
    "filename:clash_config.yaml",
    "filename:sub.txt",
    "filename:v2ray.txt",
]
SELF_REPOS = {"badhope/nodepulse"}

SKIP_RE = re.compile(
    r"(clash-verge|clash-party|clash-nyanpasu|mihomo-party|flclash|clash-mi|clash-for-windows|"
    r"v2rayng|v2rayn|nekoray|nekobox|sing-box|singbox|sub-store|subconverter|sub-web|"
    r"clash-speedtest|clash-ip-checker|rule-set|ruleset|theme|icon-set|awesome-list|"
    r"tutorial|docs|wiki|dashboard|webui|panel)",
    re.I,
)
GOOD_REPO = re.compile(
    r"(clash|mihomo|v2ray|vless|vmess|trojan|hysteria|hy2|tuic|shadowsocks|ssr|proxy|proxies|"
    r"node|nodes|sub|subscription|vpn|airport|free|config|订阅|节点|机场|免费|公益|分享|代理|科学|上网|翻墙|梯子)",
    re.I,
)
BAD_FILE = re.compile(
    r"(readme|license|changelog|\.md$|\.markdown$|\.rst$|\.png$|\.jpg$|\.jpeg$|\.webp$|\.svg$|"
    r"\.gif$|\.ico$|\.py$|\.go$|\.rs$|\.java$|\.kt$|\.json$|\.js$|\.ts$|\.tsx$|\.html?$|\.css$|"
    r"\.mmdb$|\.db$|\.dat$|\.sh$|\.patch$|\.diff$|\.tar$|\.gz$|\.tgz$|\.zip$|\.7z$|\.exe$|"
    r"\.apk$|\.dmg$|\.deb$|\.rpm$|\.so$|\.dll$|\.bin$|\.log$|"
    r"\.yml\.example$|\.yaml\.example$|\.sample$|\.bak$)",
    re.I,
)
GOOD_EXT = (".yaml", ".yml", ".txt")
GOOD_NAMES = {
    "sub", "sub.txt", "sub.yaml", "sub.yml", "clash", "clash.yaml", "clash.yml",
    "clash_config.yaml", "mihomo.yaml", "mihomo.yml", "v2ray.txt", "nodes.yaml",
    "list.yaml", "list.yml", "proxy.yaml", "proxies.yaml", "subscription.yaml",
}

_session = requests.Session()
_session.headers.update({
    "Accept": "application/vnd.github+json",
    "X-GitHub-Api-Version": "2022-11-28",
    "User-Agent": f"NodePulse/{C.VERSION} (+https://github.com/badhope/nodepulse)",
})
if TOKEN:
    _session.headers["Authorization"] = f"Bearer {TOKEN}"

_last_search = 0.0
_last_code = 0.0


def _throttle(kind: str) -> None:
    global _last_search, _last_code
    now = time.time()
    if kind == "code":
        wait = 11.0 - (now - _last_code)
        if wait > 0:
            time.sleep(wait)
        _last_code = time.time()
    else:
        wait = 2.15 - (now - _last_search)
        if wait > 0:
            time.sleep(wait)
        _last_search = time.time()


def gh_get(path: str, params: dict | None = None, timeout: int = 25) -> dict | None:
    """GET GitHub API with basic retry / secondary rate-limit backoff."""
    for attempt in range(3):
        try:
            r = _session.get(API + path, params=params or {}, timeout=timeout)
        except Exception as exc:
            print(f"github get {path} failed: {type(exc).__name__}: {exc}"[:180], file=sys.stderr)
            time.sleep(3 * (attempt + 1))
            continue
        if r.status_code == 200:
            try:
                return r.json()
            except Exception:
                return None
        if r.status_code in (403, 429):
            msg = r.text[:220].replace("\n", " ")
            wait = None
            m = re.search(r"try again in ([0-9.]+)\s*s", msg, re.I)
            if m:
                try:
                    wait = min(75.0, float(m.group(1)) + 1.5)
                except Exception:
                    wait = None
            if wait is None:
                try:
                    wait = float(r.headers.get("Retry-After", "")) + 1.0
                except Exception:
                    wait = None
            if wait is None:
                wait = 25.0 * (attempt + 1)
            print(f"github {r.status_code} on {path}: {msg} (sleep {wait:.0f}s)", file=sys.stderr)
            time.sleep(wait)
            continue
        if r.status_code == 422:
            return None
        print(f"github {r.status_code} on {path}", file=sys.stderr)
        return None
    return None


def repo_of_url(url: str) -> str:
    m = re.search(r"raw\.githubusercontent\.com/([^/]+)/([^/]+)/", str(url or ""))
    return f"{m.group(1)}/{m.group(2)}".lower() if m else ""


def load_auto() -> list[dict]:
    if not AUTO_FILE.exists():
        return []
    try:
        raw = json.loads(AUTO_FILE.read_text("utf-8"))
        return [x for x in raw if isinstance(x, dict)] if isinstance(raw, list) else []
    except Exception:
        return []


def prune_dead_auto_sources(existing: list[dict], dry_run: bool = False) -> list[dict]:
    """Drop auto sources that permanently return 404/410; keep transient failures."""
    kept: list[dict] = []
    removed: list[str] = []
    for src in existing:
        name, url = str(src.get("name") or ""), str(src.get("url") or "")
        if not url:
            removed.append(name or "(unnamed)")
            continue
        _rows, info = C.fetch_source({"name": name or "auto", "url": url}, timeout=20)
        if info.get("ok"):
            kept.append(src)
            continue
        err = str(info.get("error") or "")
        if re.search(r"\b(404|410)\b", err) or "Not Found" in err:
            removed.append(name or url)
        else:
            kept.append(src)
    if removed:
        print(f"prune dead auto sources: {', '.join(removed)}", flush=True)
        if not dry_run:
            AUTO_FILE.write_text(json.dumps(kept, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return kept


def clean_repo_field(it: dict) -> dict | None:
    repo = str(it.get("full_name") or "").strip()
    if not repo or "/" not in repo:
        return None
    try:
        size = int(it["size"]) if it.get("size") is not None else None
    except Exception:
        size = None
    try:
        stars = int(it.get("stargazers_count") or 0)
    except Exception:
        stars = 0
    return {
        "repo": repo,
        "branch": str(it.get("default_branch") or ""),
        "pushed": str(it.get("pushed_at") or ""),
        "stars": stars,
        "size": size,
        "archived": bool(it.get("archived")),
        "fork": bool(it.get("fork")),
        "desc": str(it.get("description") or ""),
        "hints": [],
        "via": "",
    }


def add_candidate(bucket: dict, cand: dict | None, cutoff: str, known: set[str], hint: str = "", via: str = "") -> None:
    if not cand:
        return
    repo = cand["repo"]
    low = repo.lower()
    if low in SELF_REPOS:
        return
    if low in known or low in bucket:
        if low in bucket and hint and hint not in bucket[low]["hints"]:
            bucket[low]["hints"].append(hint)
        return
    if cand["archived"] or cand["fork"]:
        return
    if cand["size"] is not None and (cand["size"] <= 0 or cand["size"] > 350000):  # KB; skip empty and giant repos
        return
    if cand["pushed"][:10] and cand["pushed"][:10] < cutoff:
        return
    if SKIP_RE.search(repo) or SKIP_RE.search(cand["desc"][:160]):
        return
    if not GOOD_REPO.search(repo + " " + cand["desc"][:300]):
        return
    cand["via"] = via
    if hint:
        cand["hints"].append(hint)
    bucket[low] = cand


def search_repositories(bucket: dict, cutoff: str, known: set[str], per_query: int = 30) -> None:
    for qi, q in enumerate(QUERIES):
        _throttle("search")
        data = gh_get("/search/repositories", {
            "q": f"{q} pushed:>={cutoff} fork:false archived:false",
            "sort": "updated", "order": "desc", "per_page": per_query, "page": 1,
        })
        items = (data or {}).get("items") or []
        for it in items:
            add_candidate(bucket, clean_repo_field(it), cutoff, known, via="repo")
        if qi in (0, 10, 20) or qi == len(QUERIES) - 1:
            print(f"repo search {qi + 1}/{len(QUERIES)}: candidates so far {len(bucket)}", flush=True)


def search_code(bucket: dict, cutoff: str, known: set[str], per_query: int = 100) -> None:
    for qi, q in enumerate(CODE_QUERIES):
        _throttle("code")
        data = gh_get("/search/code", {"q": q, "per_page": per_query, "page": 1})
        items = (data or {}).get("items") or []
        if not data:
            print(f"code search {q}: no data (rate limit or error), continue", file=sys.stderr)
            continue
        for it in items:
            repo_obj = it.get("repository") or {}
            cand = clean_repo_field(repo_obj)
            path = str(it.get("path") or "")
            if cand:
                add_candidate(bucket, cand, cutoff, known, hint=path, via="code")
            elif path:
                # repository object may be abbreviated; remember path on existing candidate
                full = str(repo_obj.get("full_name") or "").lower()
                if full in bucket and path not in bucket[full]["hints"]:
                    bucket[full]["hints"].append(path)
        print(f"code search {qi + 1}/{len(CODE_QUERIES)} ({q}): hits={len(items)} candidates={len(bucket)}", flush=True)


def ensure_repo_meta(cand: dict) -> None:
    if cand.get("branch") and cand.get("pushed"):
        return
    data = gh_get(f"/repos/{cand['repo']}") or {}
    cand["branch"] = cand.get("branch") or str(data.get("default_branch") or "main")
    cand["pushed"] = cand.get("pushed") or str(data.get("pushed_at") or "")
    cand["archived"] = bool(cand.get("archived") or data.get("archived"))
    cand["fork"] = bool(cand.get("fork") or data.get("fork"))
    tar = data.get("size")
    if tar is not None and cand.get("size") is None:
        cand["size"] = int(tar)


def list_tree(repo: str, branch: str) -> list[tuple[str, int]]:
    data = gh_get(f"/repos/{repo}/git/trees/{urllib.parse.quote(branch, safe='')}", {"recursive": "1"})
    out: list[tuple[str, int]] = []
    for x in (data or {}).get("tree") or []:
        if x.get("type") != "blob":
            continue
        try:
            out.append((str(x.get("path") or ""), int(x.get("size") or 0)))
        except Exception:
            continue
    return out


def pick_files(tree: list[tuple[str, int]], hints: list[str], max_files: int = 3) -> list[str]:
    hint_set = {h for h in hints if h}
    scored: list[tuple[int, str]] = []
    for path, size in tree:
        if not path or size < 400 or size > 4_500_000:
            continue
        low = path.lower()
        if BAD_FILE.search(low) or low.startswith((".github/", "docs/", "doc/", "assets/", "static/", "images/", "img/")):
            continue
        base = low.rsplit("/", 1)[-1]
        if not (low.endswith(GOOD_EXT) or base in GOOD_NAMES):
            continue
        score = 0
        if path in hint_set:
            score -= 100
        if "clash" in base:
            score -= 5
        if "mihomo" in base:
            score -= 4
        if base in ("sub", "sub.txt", "subscription"):
            score -= 4
        if "proxy" in base or "proxies" in base:
            score -= 2
        if "node" in base or "nodes" in base:
            score -= 1
        if low.startswith(("output/", "dist/", "release/", "result/", "mirror/", "githubmirror/")):
            score -= 2
        if "rule" in low or "rule-set" in low:
            score += 8
        if "/tmp/" in low or "/temp/" in low:
            score += 2
        score += min(6, low.count("/"))
        scored.append((score, path))
    scored.sort(key=lambda x: (x[0], x[1]))
    return [p for _, p in scored[:max_files]]


def main() -> int:
    ap = argparse.ArgumentParser(description="Discover new public GitHub subscription sources and add the qualified ones")
    ap.add_argument("--mihomo", default=os.environ.get("MIHOMO_BIN", "mihomo"))
    ap.add_argument("--max-candidates", type=int, default=60, help="最多评估多少个候选仓库")
    ap.add_argument("--max-files-per-repo", type=int, default=3)
    ap.add_argument("--timeout-ms", type=int, default=3500)
    ap.add_argument("--workers", type=int, default=96)
    ap.add_argument("--days", type=int, default=60, help="只看最近 N 天有推送的仓库")
    ap.add_argument("--min-valid", type=int, default=15, help="文件至少要有多少个有效节点")
    ap.add_argument("--min-alive", type=int, default=2, help="抽样探测至少有多少个存活节点才收录")
    ap.add_argument("--no-code-search", action="store_true", help="跳过 GitHub code search（更省 API 配额）")
    ap.add_argument("--dry-run", action="store_true", help="只评估，不写 sources_auto.json")
    args = ap.parse_args()

    mihomo_bin = args.mihomo or "mihomo"
    if not Path(mihomo_bin).exists():
        found = shutil.which(mihomo_bin)
        if not found:
            print(f"mihomo not found: {mihomo_bin}", file=sys.stderr)
            return 2
        mihomo_bin = found
    try:
        C.ensure_submorph()
    except Exception as exc:
        print(f"submorph engine unavailable: {exc}", file=sys.stderr)
        return 2

    existing = prune_dead_auto_sources(load_auto(), dry_run=args.dry_run)
    known: set[str] = set()
    for s in C.SOURCES:
        r = repo_of_url(s.get("url", "")) or str(s.get("name", "")).lower()
        if "/" in r:
            known.add(r)
    for s in existing:
        r = repo_of_url(s.get("url", "")) or str(s.get("name", "")).lower()
        if "/" in r:
            known.add(r)

    cutoff = (datetime.now(CST) - timedelta(days=args.days)).strftime("%Y-%m-%d")
    print(f"discover start: cutoff={cutoff}, known sources={len(known)}, token={'yes' if TOKEN else 'no'}", flush=True)

    bucket: dict[str, dict] = {}
    search_repositories(bucket, cutoff, known, per_query=25)
    if not args.no_code_search and TOKEN:
        search_code(bucket, cutoff, known, per_query=100)

    candidates = list(bucket.values())
    # Prefer recently pushed and hinted repos; keep newest first.
    candidates.sort(key=lambda c: (1 if c.get("hints") else 0, c.get("pushed", ""), c.get("stars", 0)), reverse=True)
    candidates = candidates[: max(0, args.max_candidates)]
    print(f"evaluating {len(candidates)} candidate repos (bucket={len(bucket)})", flush=True)

    pending: list[dict] = []
    cid = 0
    for idx, cand in enumerate(candidates):
        ensure_repo_meta(cand)
        if cand.get("archived") or cand.get("fork"):
            continue
        branch = cand.get("branch") or "main"
        tree = list_tree(cand["repo"], branch)
        files = pick_files(tree, cand.get("hints") or [], max_files=args.max_files_per_repo)
        if not files:
            print(f"[{idx + 1}/{len(candidates)}] {cand['repo']}: tree={len(tree)} no candidate files", flush=True)
            continue
        for path in files:
            raw_url = (
                f"https://raw.githubusercontent.com/{cand['repo']}/{urllib.parse.quote(branch, safe='')}/"
                f"{urllib.parse.quote(path)}"
            )
            rows, info = C.fetch_source({"name": cand["repo"], "url": raw_url}, timeout=20)
            if not info.get("ok") or len(rows) < args.min_valid:
                continue
            valid = C.normalize_proxies([rows[:6000]], limit=6000)
            # dedupe by endpoint; keep enough for sample
            uniq: list[dict] = []
            seen_ep: set[tuple[str, int]] = set()
            for p in valid:
                ep = (str(p.get("server", "")).lower(), int(p.get("port") or 0))
                if ep in seen_ep:
                    continue
                seen_ep.add(ep)
                uniq.append(p)
            if len(uniq) < args.min_valid:
                continue
            cid += 1
            sample = [dict(p) for p in uniq[:30]]
            for j, p in enumerate(sample):
                p["name"] = f"d{cid:04d}__{j:02d}"
            pending.append({
                "cid": cid, "repo": cand["repo"], "branch": branch, "path": path, "url": raw_url,
                "valid": len(uniq), "fmt": info.get("fmt", ""), "sample": sample,
                "via": cand.get("via", ""),
            })
            print(f"[{idx + 1}/{len(candidates)}] file ok {cand['repo']} {path} valid={len(uniq)} fmt={info.get('fmt', '')}", flush=True)

    if not pending:
        print("no candidate files with enough valid nodes", flush=True)
        write_summary(0, 0, 0)
        return 0

    all_samples = [p for it in pending for p in it["sample"]]
    print(f"probing {len(all_samples)} sample nodes from {len(pending)} candidate files with Mihomo...", flush=True)
    probes, err = C.probe_nodes(all_samples, mihomo_bin, timeout_ms=args.timeout_ms, workers=args.workers)
    if err:
        print(f"probe error: {err[:240]}", file=sys.stderr)
    alive_by_cid: dict[int, int] = {}
    for p in probes:
        name = str(p.get("name") or "")
        if not name.startswith("d") or "__" not in name:
            continue
        try:
            k = int(name[1:name.index("__")])
        except Exception:
            continue
        alive_by_cid[k] = alive_by_cid.get(k, 0) + 1

    by_repo: dict[str, list[dict]] = {}
    for it in pending:
        alive = alive_by_cid.get(it["cid"], 0)
        sample_n = len(it["sample"])
        qualified = alive >= args.min_alive and (alive / max(1, sample_n) >= 0.05 or alive >= 5)
        it["alive"] = alive
        it["qualified"] = qualified
        print(
            f"  {it['repo']} {it['path']}: valid={it['valid']} sample={sample_n} alive={alive} "
            f"{'QUALIFIED' if qualified else 'skip'}",
            flush=True,
        )
        if qualified:
            by_repo.setdefault(it["repo"], []).append(it)

    added: list[dict] = []
    stamp = datetime.now(CST).isoformat(timespec="seconds")
    known_auto_repos = {repo_of_url(x.get("url", "")) or str(x.get("name", "")).lower() for x in existing}
    for repo, items in by_repo.items():
        if repo.lower() in known_auto_repos:
            continue
        best = max(items, key=lambda x: (x["alive"], x["valid"]))
        added.append({
            "name": repo,
            "url": best["url"],
            "repo": repo,
            "path": best["path"],
            "added_at": stamp,
            "via": best.get("via", "auto"),
            "valid_nodes": best["valid"],
            "sample": len(best["sample"]),
            "alive_sample": best["alive"],
            "format": best.get("fmt", ""),
        })
        known_auto_repos.add(repo.lower())

    added.sort(key=lambda x: (-x["alive_sample"], -x["valid_nodes"], x["name"].lower()))
    print(f"qualified sources: {len(added)} from {len(pending)} candidate files", flush=True)
    for x in added:
        print(f"  + {x['name']} ({x['path']}) valid={x['valid_nodes']} alive {x['alive_sample']}/{x['sample']}", flush=True)

    if added and not args.dry_run:
        existing.extend(added)
        AUTO_FILE.write_text(json.dumps(existing, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        print(f"wrote {AUTO_FILE} ({len(existing)} auto sources total)", flush=True)
    write_summary(len(candidates), len(pending), len(added))
    return 0


def write_summary(candidates_n: int, files_n: int, added_n: int) -> None:
    path = os.environ.get("GITHUB_STEP_SUMMARY")
    if not path:
        return
    try:
        with open(path, "a", encoding="utf-8") as f:
            f.write(
                "## NodePulse 自动发现新源\n\n"
                f"- 评估候选仓库：{candidates_n}\n"
                f"- 有效候选文件：{files_n}\n"
                f"- 本轮新增合格源：{added_n}\n"
                "- 合格标准：有效节点 ≥ 15，抽样 30 个 Mihomo 探测存活 ≥ 2（且存活率 ≥ 5% 或存活 ≥ 5）\n"
            )
    except Exception:
        pass


if __name__ == "__main__":
    raise SystemExit(main())