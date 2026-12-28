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


class ParserTests(unittest.TestCase):
    def test_ss_obfs_plugin(self):
        link = _ss_link("aes-256-gcm:pw", query="plugin=obfs-local%3Bobfs%3Dhttp%3Bobfs-host%3Dbing.com")
        row = C.parse_ss(link)
        self.assertEqual(row["plugin"], "obfs")
        self.assertEqual(row["plugin-opts"], {"mode": "http", "host": "bing.com"})
        share = C.proxy_to_share_link(row)
        self.assertIn("plugin=obfs-local%3Bobfs%3Dhttp%3Bobfs-host%3Dbing.com", share)
        again = C.parse_share_links(share)[0]
        self.assertEqual(again["plugin"], "obfs")
        self.assertEqual(again["plugin-opts"], {"mode": "http", "host": "bing.com"})

    def test_ss_v2ray_plugin_flags(self):
        link = _ss_link("chacha20-ietf-poly1305:pw", query="plugin=v2ray-plugin%3Bmode%3Dwebsocket%3Btls%3Bhost%3Dexample.com%3Bpath%3D%2Fws")
        row = C.parse_ss(link)
        self.assertEqual(row["plugin"], "v2ray-plugin")
        self.assertEqual(row["plugin-opts"], {"mode": "websocket", "tls": True, "host": "example.com", "path": "/ws"})
        out = C.singbox_outbound(row)
        self.assertEqual(out["type"], "shadowsocks")
        self.assertEqual(out["plugin"], "v2ray-plugin")
        self.assertEqual(out["plugin_opts"], "mode=websocket;tls;host=example.com;path=/ws")
        share = C.proxy_to_share_link(row)
        again = C.parse_share_links(share)[0]
        self.assertEqual(again["plugin-opts"], {"mode": "websocket", "tls": True, "host": "example.com", "path": "/ws"})

    def test_hysteria2_obfs_and_alpn(self):
        link = "hysteria2://pw@198.51.100.10:443?sni=example.com&obfs=salamander&obfs-password=secret&alpn=h3#hy2"
        row = C.parse_hysteria2(link)
        self.assertEqual(row["obfs"], "salamander")
        self.assertEqual(row["obfs-password"], "secret")
        self.assertEqual(row["alpn"], ["h3"])
        share = C.proxy_to_share_link(row)
        self.assertIn("obfs=salamander", share)
        self.assertIn("obfs-password=secret", share)
        self.assertIn("alpn=h3", share)
        again = C.parse_share_links(share)[0]
        self.assertEqual(again["obfs"], "salamander")
        self.assertEqual(again["obfs-password"], "secret")
        self.assertEqual(again["alpn"], ["h3"])

    def test_tuic_options_and_fallbacks(self):
        link = "tuic://11111111-1111-1111-1111-111111111111:pw@198.51.100.10:443?congestion_control=cubic&udp_relay_mode=quic&alpn=h3#t"
        row = C.parse_tuic(link)
        self.assertEqual(row["congestion-controller"], "cubic")
        self.assertEqual(row["udp-relay-mode"], "quic")
        self.assertEqual(row["alpn"], ["h3"])
        bad = C.parse_tuic("tuic://u:p@198.51.100.10:443?congestion_control=nope&udp_relay_mode=nope#t")
        self.assertEqual(bad["congestion-controller"], "bbr")
        self.assertEqual(bad["udp-relay-mode"], "native")

    def test_vless_h2_transport(self):
        link = "vless://11111111-1111-1111-1111-111111111111@example.com:443?encryption=none&security=tls&type=http&host=example.com&path=%2Fabc#h2"
        row = C.parse_vless(link)
        self.assertTrue(row["tls"])
        self.assertEqual(row["network"], "h2")
        self.assertEqual(row["h2-opts"], {"host": ["example.com"], "path": "/abc"})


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
