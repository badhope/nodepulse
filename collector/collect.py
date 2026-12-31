#!/usr/bin/env python3
"""NodePulse collector entry point: load sources, probe nodes, run quality checks and publish the site.

Helper modules keep the pipeline readable:
  regions    — country/region naming and IP geolocation
  sources    — source catalog, fetch, web/article resolution and share-link parsing
  normalize  — proxy sanitising and de-duplication
  probes     — Mihomo probe lifecycle, latency retest and exit-country check
  quality    — exit IP/fraud/purity, unlock, speed, SSH/DNS checks and summaries
  history    — region-quota selection, revival pool, 48-round node history
  snapshot   — data.json/snapshot building, HTML injection and asset version stamping

The re-exports below keep ``import collect as C`` callers (discover.py, tests) compatible.
"""
from __future__ import annotations

# ruff: noqa: F401 — compatibility facade intentionally re-exports helper-module symbols.

import argparse
import concurrent.futures
import json
import os
import shutil
import sys
import time
from pathlib import Path

import requests  # re-exported for tests that patch collect.requests.get

from history import (
    NODE_HISTORY_LEN,
    REVIVAL_KEEP_ROUNDS,
    REVIVAL_LIMIT,
    REVIVAL_POOL_FILE,
    REVIVAL_POOL_MAX,
    attach_node_history,
    build_named_nodes,
    load_revival_pool,
    streak_key,
    update_revival_pool,
)
from normalize import (
    SS2022_KEY_LEN,
    SS_CIPHER_ALIASES,
    SS_CIPHERS,
    SUPPORTED_TYPES,
    VALID_FINGERPRINTS,
    normalize_proxies,
)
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
from probes import (
    DNS_GEO_TIMEOUT,
    EXIT_CHECK_BATCH,
    EXIT_CHECK_PER_REGION,
    SPEED_TEST_TIMEOUT,
    SPEED_UPLOAD_TIMEOUT,
    SSH22_TIMEOUT,
    STRICT_LATENCY_MIN_OK,
    STRICT_LATENCY_SAMPLES,
    UNLOCK_TIMEOUT,
    check_exit_countries,
    free_port,
    probe_config,
    probe_nodes,
    shuffle_probe_order,
    trace_exit,
    wait_controller,
)
from quality import (
    CN_EST_GROUPS,
    FRAUD_RE,
    QUALITY_BATCH,
    SERVICE_IDS,
    SERVICES,
    collect_quality,
    estimate_cn_latency,
    fetch_fraud_scores,
    finalize_quality,
    ip_kind,
    lookup_exit_info,
    purity_grade,
    summarize_quality,
)
from regions import (
    COUNTRY_CODES,
    CST,
    REGION_ALIASES,
    _COUNTRY_ZH_OVERRIDES,
    _EXTRA_REGION_WORDS,
    _EN,
    _ZH,
    _ZH_HANT,
    _iso3,
    _region_words,
    country_name_zh,
    detect_region,
    flag_for_code,
    flag_from_name,
    geolocate_servers,
    ip_api_batch,
    ipwho_lookup,
    is_public_server,
    locate_ips,
    now_cst,
    region_from_code,
)
from selfcheck import validate_site
from snapshot import build_snapshot, inject_snapshot, stamp_asset_versions
from sources import (
    AUTO_SOURCES_FILE,
    BUILTIN_SOURCES_FILE,
    SOURCES,
    WEB_SOURCES_AUTO_FILE,
    WEB_SOURCES_FILE,
    _HTTP,
    _article_date,
    _date_key,
    _html_source_urls,
    _match_urls,
    collect_source,
    fetch_source,
    load_auto_sources,
    load_builtin_sources,
    load_web_sources,
    parse_share_links,
    resolve_web_source,
)
from submorph_client import SubmorphError, ensure_submorph, submorph_convert
from version import VERSION

LITE_COUNT = 30
GEO_LOOKUP_LIMIT = 300

# Compatibility re-exports: tests and callers historically used collector.collect.<writer>.
__all__ = [
    "SHARE_TYPES", "asia_fast_ok", "write_singbox_config",
    "write_submorph_subscription", "write_subset_subscription", "write_v2ray_subscription",
]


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
    failed = [(i, s) for i, (s, info) in enumerate(zip(SOURCES, source_infos, strict=True)) if not info["ok"]]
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
        history=history, quality=quality, outputs=outputs, old_snapshot=old_snapshot,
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
