#!/usr/bin/env python3
"""Deep node quality checks: exit IP/ASN, fraud score, stability, unlock services, speed, SSH and DNS."""
from __future__ import annotations

import concurrent.futures
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path

import requests

import unlock as U
from outputs import STRICT_LATENCY_URL, dump_yaml
from probes import (
    DNS_GEO_TIMEOUT,
    SPEED_TEST_TIMEOUT,
    SPEED_UPLOAD_TIMEOUT,
    SSH22_TIMEOUT,
    STRICT_LATENCY_MIN_OK,
    STRICT_LATENCY_SAMPLES,
    UNLOCK_TIMEOUT,
    free_ports,
    probe_config,
    trace_exit,
    wait_controller,
)
from regions import (
    country_name_zh,
    locate_ips,
    region_from_code,
)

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

def lookup_exit_info(ips: list[str]) -> dict[str, dict]:
    """ip-api batch lookup for the nodes' real exit IPs (ISP / ASN / hosting / proxy / mobile flags)."""
    if not ips:
        return {}
    fields = "status,country,countryCode,isp,org,as,asname,proxy,hosting,mobile,query"
    out: dict[str, dict] = {}
    for ip, row in zip(ips, locate_ips(ips, fields), strict=True):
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
    if delay_ok is not None and delay_tries and int(delay_tries) > 0 and int(delay_ok) < int(delay_tries):
        penalty += 35  # 复测中有失败（含 0/3 全失败）：稳定性差，国内晚高峰波动通常更大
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
            ctrl_port, mixed_port, *ports = free_ports(len(batch) + 2)
            tmpdir = Path(tempfile.mkdtemp(prefix="nodepulse-q-"))
            cfg_path = tmpdir / "quality.yaml"
            cfg = probe_config(batch, ctrl_port, mixed_port)
            # 每个节点一个本地 mixed 监听口，固定走该节点，用来取真实出口信息
            cfg["listeners"] = [
                {"name": f"npq{i}", "type": "mixed", "port": port, "listen": "127.0.0.1", "proxy": p["name"]}
                for i, (p, port) in enumerate(zip(batch, ports, strict=True))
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
                                params={"timeout": timeout_ms, "url": STRICT_LATENCY_URL},  # type: ignore[arg-type]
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
                                params={"timeout": timeout_ms, "url": svc["url"]},  # type: ignore[arg-type]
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
                    futs = [ex.submit(check_one, p, port) for p, port in zip(batch, ports, strict=True)]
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
