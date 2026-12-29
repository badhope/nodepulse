"""Offline regression tests for NodePulse collector logic (no network / no Mihomo required)."""
from __future__ import annotations

import base64
import json
import re
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import collect as C  # noqa: E402


def _ss_link(userinfo: str, host: str = "198.51.100.10:443", query: str = "", frag: str = "node") -> str:
    return "ss://" + base64.urlsafe_b64encode(userinfo.encode()).decode().rstrip("=") + f"@{host}/?{query}#{frag}"


def _write_links(proxies: list[dict]) -> tuple[int, list[str]]:
    with tempfile.TemporaryDirectory() as td:
        dest = Path(td) / "v2ray.txt"
        n = C.write_v2ray_subscription(proxies, dest)
        raw = dest.read_text(encoding="utf-8")
    links = base64.b64decode(raw).decode("utf-8").strip().splitlines() if raw.strip() else []
    return n, links


class ParserTests(unittest.TestCase):
    def test_ss_obfs_plugin(self):
        link = _ss_link("aes-256-gcm:pw", query="plugin=obfs-local%3Bobfs%3Dhttp%3Bobfs-host%3Dbing.com")
        row = C.parse_share_links(link)[0]
        self.assertEqual(row["plugin"], "obfs")
        self.assertEqual(row["plugin-opts"], {"mode": "http", "host": "bing.com"})
        n, links = _write_links([row])
        self.assertEqual(n, 1)
        again = C.parse_share_links(links[0])[0]
        self.assertEqual(again["plugin"], "obfs")
        self.assertEqual(again["plugin-opts"], {"mode": "http", "host": "bing.com"})

    def test_ss_v2ray_plugin_flags(self):
        link = _ss_link("chacha20-ietf-poly1305:pw", query="plugin=v2ray-plugin%3Bmode%3Dwebsocket%3Btls%3Bhost%3Dexample.com%3Bpath%3D%2Fws")
        row = C.parse_share_links(link)[0]
        self.assertEqual(row["plugin"], "v2ray-plugin")
        self.assertEqual(row["plugin-opts"], {"mode": "websocket", "tls": True, "host": "example.com", "path": "/ws"})
        resp = C.submorph_convert(json.dumps({"proxies": [row]}), "sing-box", {"singBoxVersion": "1.14"})
        cfg = json.loads(resp["output"])
        out = next(o for o in cfg["outbounds"] if o["tag"] == "node")
        self.assertEqual(out["type"], "shadowsocks")
        self.assertEqual(out["plugin"], "v2ray-plugin")
        self.assertEqual(out["plugin_opts"], "mode=websocket;tls;host=example.com;path=/ws")
        n, links = _write_links([row])
        self.assertEqual(n, 1)
        again = C.parse_share_links(links[0])[0]
        self.assertEqual(again["plugin-opts"], {"mode": "websocket", "tls": True, "host": "example.com", "path": "/ws"})

    def test_hysteria2_obfs_and_alpn(self):
        link = "hysteria2://pw@198.51.100.10:443?sni=example.com&obfs=salamander&obfs-password=secret&alpn=h3#hy2"
        row = C.parse_share_links(link)[0]
        self.assertEqual(row["obfs"], "salamander")
        self.assertEqual(row["obfs-password"], "secret")
        self.assertEqual(row["alpn"], ["h3"])
        n, links = _write_links([row])
        self.assertEqual(n, 1)
        self.assertIn("obfs=salamander", links[0])
        self.assertIn("obfs-password=secret", links[0])
        self.assertIn("alpn=h3", links[0])
        again = C.parse_share_links(links[0])[0]
        self.assertEqual(again["obfs"], "salamander")
        self.assertEqual(again["obfs-password"], "secret")
        self.assertEqual(again["alpn"], ["h3"])

    def test_tuic_options_and_invalid_rejected(self):
        link = "tuic://11111111-1111-1111-1111-111111111111:pw@198.51.100.10:443?congestion_control=cubic&udp_relay_mode=quic&alpn=h3#t"
        row = C.parse_share_links(link)[0]
        self.assertEqual(row["congestion-controller"], "cubic")
        self.assertEqual(row["udp-relay-mode"], "quic")
        self.assertEqual(row["alpn"], ["h3"])
        self.assertEqual(C.parse_share_links("tuic://u:p@198.51.100.10:443?congestion_control=nope#t"), [])

    def test_vless_h2_transport(self):
        link = "vless://11111111-1111-1111-1111-111111111111@example.com:443?encryption=none&security=tls&type=http&host=example.com&path=%2Fabc#h2"
        row = C.parse_share_links(link)[0]
        self.assertTrue(row["tls"])
        self.assertEqual(row["network"], "h2")
        self.assertEqual(row["h2-opts"], {"host": ["example.com"], "path": "/abc"})

    def test_base64_feed_and_non_link_text(self):
        links = "\n".join([
            _ss_link("aes-256-gcm:pw", frag="a"),
            "hysteria2://pw@198.51.100.11:443?sni=example.com#b",
        ])
        rows = C.parse_share_links(base64.b64encode(links.encode()).decode())
        self.assertEqual({r["type"] for r in rows}, {"ss", "hysteria2"})
        self.assertEqual(C.parse_share_links("<html><body>no proxy links here</body></html>"), [])


class OutputTests(unittest.TestCase):
    def test_empty_subset_writes_valid_clash_config(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "clash-stable.yaml"
            dest.write_text("proxies:\n  - name: STALE\n", encoding="utf-8")
            n = C.write_subset_subscription([], [], dest, "2026-12-28T10:00:00+08:00", "Test 稳定订阅", lambda m: True)
            self.assertEqual(n, 0)
            text = dest.read_text(encoding="utf-8")
            self.assertNotIn("STALE", text)
            cfg = yaml.safe_load(text)
            self.assertEqual(cfg["proxies"], [])
            self.assertEqual(cfg["proxy-groups"], [{"name": "PROXY", "type": "select", "proxies": ["DIRECT"]}])
            self.assertEqual(cfg["rules"], ["MATCH,DIRECT"])

    def test_v2ray_export_roundtrip_and_skip_unsupported(self):
        proxies = [
            {"name": "V1", "type": "vless", "server": "example.com", "port": 443, "uuid": "11111111-1111-1111-1111-111111111111",
             "tls": True, "servername": "example.com", "network": "ws", "ws-opts": {"path": "/ws"}},
            {"name": "M1", "type": "vmess", "server": "198.51.100.10", "port": 443, "uuid": "11111111-1111-1111-1111-111111111111",
             "alterId": 0, "cipher": "auto", "tls": True, "servername": "example.com", "network": "ws", "ws-opts": {"path": "/m"}},
            {"name": "T1", "type": "trojan", "server": "198.51.100.11", "port": 443, "password": "pw", "sni": "example.com"},
            {"name": "S1", "type": "ss", "server": "198.51.100.12", "port": 443, "cipher": "aes-256-gcm", "password": "pw"},
            {"name": "H1", "type": "hysteria2", "server": "198.51.100.13", "port": 443, "password": "pw", "sni": "example.com"},
            {"name": "C1", "type": "tuic", "server": "198.51.100.14", "port": 443, "uuid": "11111111-1111-1111-1111-111111111111",
             "password": "pw", "sni": "example.com"},
            {"name": "X1", "type": "http", "server": "198.51.100.15", "port": 8080, "username": "u", "password": "p"},
        ]
        n, links = _write_links(proxies)
        self.assertEqual(n, 6)
        self.assertEqual(len(links), 6)
        self.assertEqual({x.split("://")[0] for x in links}, {"vless", "vmess", "trojan", "ss", "hysteria2", "tuic"})
        back = C.parse_share_links("\n".join(links))
        self.assertEqual(len(back), 6)
        self.assertEqual({r["type"] for r in back}, {"vless", "vmess", "trojan", "ss", "hysteria2", "tuic"})

    def test_singbox_config_generated_by_submorph(self):
        proxies = [
            {"name": "V1", "type": "vless", "server": "example.com", "port": 443, "uuid": "11111111-1111-1111-1111-111111111111",
             "tls": True, "servername": "example.com", "network": "ws", "ws-opts": {"path": "/ws"}},
            {"name": "H1", "type": "http", "server": "198.51.100.21", "port": 8080},
        ]
        metas = [
            {"name": "V1", "region": "美国", "region_code": "US", "flag": "🇺🇸"},
            {"name": "H1", "region": "日本", "region_code": "JP", "flag": "🇯🇵"},
        ]
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "singbox.json"
            counts = C.write_singbox_config(proxies, metas, dest)
            cfg = json.loads(dest.read_text(encoding="utf-8"))
        self.assertEqual(counts, (2, 0, 2))
        self.assertEqual(cfg["inbounds"][0]["listen_port"], 2080)
        self.assertEqual(cfg["inbounds"][0]["listen"], "127.0.0.1")
        groups = {o["tag"]: o for o in cfg["outbounds"] if o["type"] in ("selector", "urltest")}
        self.assertEqual(groups["PROXY"]["type"], "selector")
        self.assertIn("AUTO", groups["PROXY"]["outbounds"])
        self.assertEqual(set(groups["AUTO"]["outbounds"]), {"V1", "H1"})
        self.assertTrue(cfg["route"]["auto_detect_interface"])
        self.assertEqual(cfg["route"]["final"], "PROXY")
        self.assertNotIn("rule_set", cfg["route"])
        self.assertIn({"domain_suffix": ["cn"], "outbound": "DIRECT"}, cfg["route"]["rules"])

    def test_singbox_empty_writes_direct_config(self):
        with tempfile.TemporaryDirectory() as td:
            dest = Path(td) / "singbox.json"
            self.assertEqual(C.write_singbox_config([], [], dest), (0, 0, 0))
            cfg = json.loads(dest.read_text(encoding="utf-8"))
        self.assertEqual(cfg["inbounds"][0]["listen_port"], 2080)
        self.assertEqual([o["type"] for o in cfg["outbounds"]], ["selector", "direct"])

    def test_normalize_cleans_enum_whitespace_and_bad_ss_plugin(self):
        rows = C.normalize_proxies([[
            {"name": "v1", "type": "vless", "server": "93.184.216.34", "port": 443,
             "uuid": "11111111-1111-1111-1111-111111111111", "encryption": "none ",
             "network": " WS ", "flow": " xtls-rprx-vision ", "client-fingerprint": " Chrome ",
             "tls": True, "ws-opts": {"path": "/ws"}},
            {"name": "bad-obfs", "type": "ss", "server": "1.1.1.1", "port": 80,
             "cipher": "aes-128-gcm", "password": "pw", "plugin": "obfs", "plugin-opts": {"mode": "websocket"}},
            {"name": "ok-obfs", "type": "ss", "server": "1.0.0.1", "port": 80,
             "cipher": "aes-128-gcm", "password": "pw", "plugin": "obfs", "plugin-opts": {"mode": " HTTP ", "host": "bing.com"}},
        ]])
        by_name = {r["name"]: r for r in rows}
        self.assertNotIn("bad-obfs", by_name)
        self.assertIn("ok-obfs", by_name)
        self.assertEqual(by_name["ok-obfs"]["plugin-opts"]["mode"], "http")
        self.assertNotIn("encryption", by_name["v1"])
        self.assertEqual(by_name["v1"]["network"], "ws")
        self.assertEqual(by_name["v1"]["flow"], "xtls-rprx-vision")
        self.assertEqual(by_name["v1"]["client-fingerprint"], "chrome")

    def test_normalize_sanitizes_hysteria2_obfs(self):
        base = {"type": "hysteria2", "server": "93.184.216.34", "port": 443, "password": "pw"}
        rows = C.normalize_proxies([
            [dict(base, name="hy-bad", obfs="foo", **{"obfs-password": "x"}),
             dict(base, name="hy-case", server="1.1.1.1", obfs="SALAMANDER", **{"obfs-password": "x"}),
             dict(base, name="hy-nopass", server="1.0.0.1", obfs="salamander"),
             dict(base, name="hy-ok", server="8.8.8.8", obfs=" Salamander ", **{"obfs-password": "secret"})]
        ])
        by_name = {r["name"]: r for r in rows}
        for name in ("hy-bad", "hy-nopass"):
            self.assertNotIn("obfs", by_name[name])
            self.assertNotIn("obfs-password", by_name[name])
        self.assertEqual(by_name["hy-case"]["obfs"], "salamander")
        self.assertEqual(by_name["hy-ok"]["obfs"], "salamander")
        self.assertEqual(by_name["hy-ok"]["obfs-password"], "secret")

    def test_normalize_fixes_ss2022_and_wireguard_keys(self):
        rows = C.normalize_proxies([[
            {"name": "ss-bad", "type": "ss", "server": "93.184.216.34", "port": 443,
             "cipher": "2022-blake3-chacha20-poly1305", "password": "8yO3ANWefuuGs1lRKXECQA1FEhxlWFV2ppQMcBaZo5Y=7"},
            {"name": "ss-ok", "type": "ss", "server": "1.1.1.1", "port": 443,
             "cipher": "2022-blake3-aes-128-gcm", "password": "AAAAAAAAAAAAAAAAAAAAAA=="},
            {"name": "wg-unpadded", "type": "wireguard", "server": "1.0.0.1", "port": 51820,
             "private-key": "qCUvEJMJt0cLRyoLHU0fyCzI17BoMRIu2mKk9seeAl4=",
             "public-key": "bmXOC+F1FxEMF9dyiK2H5/1SUtzH0JuVo51h2wPfgyo", "ip": "172.16.0.2"},
            {"name": "wg-bad", "type": "wireguard", "server": "8.8.8.8", "port": 51820, "private-key": "not-a-key"},
        ]])
        by_name = {r["name"]: r for r in rows}
        self.assertNotIn("ss-bad", by_name)
        self.assertEqual(by_name["ss-ok"]["password"], "AAAAAAAAAAAAAAAAAAAAAA==")
        self.assertNotIn("wg-bad", by_name)
        self.assertEqual(len(by_name["wg-unpadded"]["public-key"]), 44)
        self.assertTrue(by_name["wg-unpadded"]["public-key"].endswith("="))

    def test_normalize_strips_invalid_ech_opts_only(self):
        base = {"type": "vless", "server": "93.184.216.34", "port": 443, "uuid": "11111111-1111-1111-1111-111111111111"}
        bad = dict(base, name="bad-ech", **{"ech-opts": {"enable": True, "config": "cloudflare-ech.com+udp://1.1.1.1"}})
        good = dict(base, name="good-ech", server="1.1.1.1", **{"ech-opts": {"enable": True, "config": "AQIDBA=="}})
        rows = C.normalize_proxies([[bad, good]])
        by_name = {r["name"]: r for r in rows}
        self.assertNotIn("ech-opts", by_name["bad-ech"])
        self.assertEqual(by_name["good-ech"]["ech-opts"]["config"], "AQIDBA==")

    def test_build_snapshot_generated_unix_matches_generated_at(self):
        stamp = "2026-12-28T10:00:00+08:00"
        snap = C.build_snapshot([], 0, [], stamp, [], {"checked": 0})
        self.assertEqual(snap["generated_unix"], int(datetime.fromisoformat(stamp).timestamp()))
        self.assertEqual(snap["version"], C.VERSION)

    def test_inject_snapshot_handles_reordered_attributes_and_escapes(self):
        with tempfile.TemporaryDirectory() as td:
            html = Path(td) / "index.html"
            html.write_text(
                '<!doctype html><script type="application/json" id="snapshot-data">{"old":true}</script><p>x</p>',
                encoding="utf-8",
            )
            snap = {"version": "v9", "note": "a</script>b"}
            self.assertTrue(C.inject_snapshot(html, snap))
            text = html.read_text(encoding="utf-8")
            self.assertNotIn("</script>b", text)
            m = re.search(r'<script[^>]*id="snapshot-data"[^>]*>(.*?)</script>', text, re.S)
            self.assertIsNotNone(m)
            self.assertEqual(json.loads(m.group(1)), snap)
            self.assertTrue(text.endswith("<p>x</p>"))
            bad = Path(td) / "bad.html"
            bad.write_text("<html></html>", encoding="utf-8")
            self.assertFalse(C.inject_snapshot(bad, snap))

    def test_attach_node_history_alignment(self):
        old = {"nodes": [{
            "type": "vless", "server": "198.51.100.10", "port": 443,
            "hist": "0" * 46 + "11", "lat": [0] * 46 + [120, 130],
        }]}
        cur = [
            {"type": "vless", "server": "198.51.100.10", "port": 443, "delay_ms": 140, "streak": 3},
            {"type": "vless", "server": "198.51.100.11", "port": 443, "delay_ms": 88, "streak": 1},
        ]
        C.attach_node_history(cur, old)
        self.assertEqual(len(cur[0]["hist"]), C.NODE_HISTORY_LEN)
        self.assertTrue(cur[0]["hist"].endswith("111"))
        self.assertEqual(len(cur[0]["lat"]), C.NODE_HISTORY_LEN)
        self.assertEqual(cur[0]["lat"][-3:], [120, 130, 140])
        self.assertEqual(cur[1]["hist"], "0" * (C.NODE_HISTORY_LEN - 1) + "1")
        self.assertEqual(cur[1]["lat"][-1], 88)


if __name__ == "__main__":
    unittest.main()
