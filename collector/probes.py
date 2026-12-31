#!/usr/bin/env python3
"""Mihomo probe lifecycle, parallel latency testing and exit-country tracing."""
from __future__ import annotations

import concurrent.futures
import random
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.parse
from pathlib import Path

import requests

from outputs import STRICT_LATENCY_URL, dump_yaml
from regions import region_from_code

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


def free_ports(count: int) -> list[int]:
    """Return ``count`` distinct free loopback ports.

    Binding all sockets before closing any guarantees the ports cannot repeat inside the same
    batch (calling ``free_port()`` repeatedly can hand back the same ephemeral port twice, which
    makes Mihomo fail to start with a duplicate listener/controller port).
    """
    if count <= 0:
        return []
    sockets: list[socket.socket] = []
    ports: list[int] = []
    try:
        for _ in range(count):
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.bind(("127.0.0.1", 0))
            sockets.append(s)
            ports.append(int(s.getsockname()[1]))
        return ports
    finally:
        for s in sockets:
            try:
                s.close()
            except OSError:
                pass


def free_port() -> int:
    return free_ports(1)[0]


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
    ctrl_port, mixed_port = free_ports(2)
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
        ctrl_port, mixed_port, *ports = free_ports(len(batch) + 2)
        tmpdir = Path(tempfile.mkdtemp(prefix="nodepulse-x-"))
        cfg_path = tmpdir / "exit.yaml"
        cfg = probe_config(batch, ctrl_port, mixed_port)
        cfg["listeners"] = [
            {"name": f"npx{i}", "type": "mixed", "port": port, "listen": "127.0.0.1", "proxy": p["name"]}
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
                print(f"exit check: mihomo failed to start for batch {start}", file=sys.stderr)
                continue

            def one(pair: tuple[dict, int]):
                p, port = pair
                tr = trace_exit(port, timeout=timeout)
                return p["name"], (tr or {}).get("loc", "")

            with concurrent.futures.ThreadPoolExecutor(max_workers=min(batch_size, len(batch))) as ex:
                for name, loc in ex.map(one, zip(batch, ports, strict=True)):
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
