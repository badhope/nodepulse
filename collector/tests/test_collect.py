"""Offline regression tests for NodePulse collector logic (no network / no Mihomo required)."""
from __future__ import annotations

import base64
import json
import re
import sys
import tempfile
import unittest
from unittest import mock
from datetime import datetime
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import collect as C  # noqa: E402
import unlock as U  # noqa: E402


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

    def test_asia_fast_subset_is_intersection(self):
        self.assertTrue(C.asia_fast_ok({"region_code": "HK", "speed_kbps": 1500}))
        self.assertFalse(C.asia_fast_ok({"region_code": "US", "speed_kbps": 3000}))
        self.assertFalse(C.asia_fast_ok({"region_code": "JP", "speed_kbps": 1499}))
        self.assertFalse(C.asia_fast_ok({"region_code": "SG"}))

    def test_submorph_extra_formats_include_groups_and_rules(self):
        proxies = [
            {"name": "V1", "type": "vless", "server": "example.com", "port": 443,
             "uuid": "11111111-1111-1111-1111-111111111111", "tls": True,
             "servername": "example.com", "network": "ws", "ws-opts": {"path": "/ws"}},
            {"name": "S1", "type": "ss", "server": "198.51.100.12", "port": 443,
             "cipher": "aes-256-gcm", "password": "pw"},
        ]
        metas = [
            {"name": "V1", "region": "美国", "region_code": "US", "flag": "🇺🇸"},
            {"name": "S1", "region": "日本", "region_code": "JP", "flag": "🇯🇵"},
        ]
        with tempfile.TemporaryDirectory() as td:
            td = Path(td)
            for target, filename in (
                ("surge", "surge.conf"), ("surfboard", "surfboard.conf"),
                ("quantumultx", "quantumultx.conf"), ("loon", "loon.conf"),
                ("shadowrocket", "shadowrocket.conf"), ("stash", "stash.yaml"),
                ("egern", "egern.yaml"), ("xray", "xray.json"), ("uri", "uri.txt"),
            ):
                dest = td / filename
                kept, skipped = C.write_submorph_subscription(proxies, metas, dest, target)
                self.assertEqual((kept, skipped), (2, 0), target)
                text = dest.read_text(encoding="utf-8")
                self.assertTrue(text.strip(), target)
                if target in ("stash", "egern"):
                    cfg = yaml.safe_load(text)
                    groups = cfg.get("proxy-groups") if target == "stash" else cfg.get("policy_groups")
                    self.assertTrue(groups, f"{target} missing proxy groups")
                    self.assertEqual(len(groups), 4, target)  # PROXY, AUTO, US, JP
                    self.assertTrue(cfg.get("rules"), f"{target} missing rules")
                    dumped = json.dumps(cfg, ensure_ascii=False)
                    self.assertIn("PROXY", dumped)
                    self.assertIn("AUTO", dumped)
                elif target == "quantumultx":
                    self.assertIn("[policy]", text)
                    self.assertRegex(text, r"static=.*AUTO")
                    self.assertRegex(text, r"final,\s*PROXY")
                    self.assertNotRegex(text, r"final,\s*direct\s*$")
                elif target == "xray":
                    cfg = json.loads(text)
                    routing = cfg.get("routing", {})
                    self.assertTrue(routing.get("rules"))
                    self.assertIn("AUTO", {b.get("tag") for b in routing.get("balancers", [])})
                    self.assertTrue(any(r.get("balancerTag") == "AUTO" for r in routing.get("rules", [])))
                    self.assertTrue(any(r.get("outboundTag") == "DIRECT" for r in routing.get("rules", [])))
                elif target == "uri":
                    self.assertEqual(len([line for line in text.splitlines() if line.strip()]), 2)
                else:
                    self.assertIn("[Proxy Group]", text, target)
                    self.assertNotIn("FINAL,DIRECT", text, target)
                    group_section = text.split("[Proxy Group]", 1)[1].split("[Rule]", 1)[0]
                    self.assertTrue(any(line.strip() for line in group_section.splitlines()), target)
                    self.assertRegex(text, r"FINAL,\s*PROXY", target)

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

class _FakeResp:
    def __init__(self, status=200, text="", headers=None, url="https://example.test/", cookies=None):
        self.status_code = status
        self._body = text.encode("utf-8") if isinstance(text, str) else text
        self.headers = headers or {}
        self.url = url
        self.cookies = cookies or {}

    def iter_content(self, chunk_size=16384):
        for i in range(0, len(self._body), chunk_size):
            yield self._body[i:i + chunk_size]

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False


class _FakeSession:
    def __init__(self, routes):
        self.routes = {k: list(v) for k, v in routes.items()}
        self.calls = []

    def get(self, url, **kwargs):
        self.calls.append((url, kwargs))
        queue = self.routes.get(url)
        if not queue:
            raise OSError("no route for " + url)
        item = queue.pop(0) if len(queue) > 1 else queue[0]
        if isinstance(item, Exception):
            raise item
        return item


class UnlockTests(unittest.TestCase):
    def test_parsers(self):
        self.assertEqual(U.parse_trace_region("fl=1\nloc=us\n"), "US")
        self.assertEqual(U.parse_youtube_region('{"INNERTUBE_CONTEXT_GL":"JP"}'), "JP")
        self.assertEqual(U.parse_gemini_region(',2,1,200,"USA"'), "US")
        self.assertEqual(U.parse_gemini_region('"vXmutd":"%.@.\\"US\\",\\"ZZ\\",\\"x\\"]"'), "US")
        self.assertEqual(U.parse_gemini_region('"vXmutd":"%.@.\\"CN\\",\\"ZZ\\",\\"x\\"]"'), "")
        self.assertEqual(U.parse_gemini_region(',2,1,200,"CHN"'), "")
        self.assertEqual(U.parse_netflix_region("https://www.netflix.com/jp/title/80018499"), "JP")
        self.assertEqual(U.parse_netflix_region("https://www.netflix.com/title/1"), "")
        self.assertEqual(U.parse_netflix_region("https://evil.example/jp/title/1"), "")
        self.assertEqual(U.parse_spotify_region("https://www.spotify.com/us/", ""), "US")
        self.assertEqual(U.parse_spotify_region("https://www.spotify.com/int/why-not-available/", "not available in your country"), "")
        self.assertEqual(U.parse_tiktok_region('{"region":"kr-extra"}'), "KR")

    def test_chatgpt_levels(self):
        cookie_url = "https://api.openai.com/compliance/cookie_requirements"
        home_url = "https://chatgpt.com/"
        trace_url = "https://chatgpt.com/cdn-cgi/trace"
        home_html = "<html>" + "ChatGPT " * 300 + "</html>"
        sess = _FakeSession({
            cookie_url: [_FakeResp(200, '{"cookie_consent_required": false}')],
            home_url: [_FakeResp(200, home_html)],
            trace_url: [_FakeResp(200, "loc=US\n")],
        })
        self.assertEqual(U.check_chatgpt(sess, 4.0), {"level": "full", "region": "US"})
        sess = _FakeSession({
            cookie_url: [_FakeResp(200, "unsupported_country")],
            home_url: [_FakeResp(200, home_html)],
            trace_url: [_FakeResp(200, "loc=JP\n")],
        })
        self.assertEqual(U.check_chatgpt(sess, 4.0), {"level": "web", "region": "JP"})
        sess = _FakeSession({
            cookie_url: [_FakeResp(200, "unsupported_country")],
            home_url: [_FakeResp(200, "unsupported_country")],
            trace_url: [_FakeResp(200, "loc=US\n")],
        })
        self.assertIsNone(U.check_chatgpt(sess, 4.0))
        # blocked region must not be treated as unlocked even if the page looks normal
        sess = _FakeSession({
            cookie_url: [_FakeResp(200, '{"cookie_consent_required": false}')],
            home_url: [_FakeResp(200, home_html)],
            trace_url: [_FakeResp(200, "loc=CN\n")],
        })
        self.assertIsNone(U.check_chatgpt(sess, 4.5))

    def test_netflix_originals_fallback(self):
        non = "https://www.netflix.com/title/81280792"
        orig = "https://www.netflix.com/title/80018499"
        sess = _FakeSession({
            non: [_FakeResp(404)],
            orig: [_FakeResp(200)],
        })
        self.assertEqual(U.check_netflix(sess, 4.0), {"level": "originals", "region": "US"})
        sess = _FakeSession({
            non: [_FakeResp(302, headers={"Location": "https://www.netflix.com/jp/title/81280792"})],
        })
        self.assertEqual(U.check_netflix(sess, 4.0), {"level": "full", "region": "JP"})
        sess = _FakeSession({non: [_FakeResp(403)]})
        self.assertIsNone(U.check_netflix(sess, 4.0))

    def test_quality_summary_includes_unlock_and_speed(self):
        nodes = [
            {"purity": 90, "grade": "A", "exit_ip": "1.1.1.1", "svc": ["google"],
             "unlock": {"chatgpt": {"level": "full", "region": "US"}, "netflix": {"level": "originals", "region": "US"}},
             "speed_kbps": 2048},
            {"purity": 70, "grade": "B", "exit_ip": "1.0.0.1", "svc": [],
             "unlock": {"chatgpt": {"level": "web", "region": "JP"}, "netflix": {"level": "full", "region": "JP"}},
             "speed_kbps": 1024},
        ]
        q = C.summarize_quality(nodes)
        by_id = {x["id"]: x for x in q["unlock"]}
        self.assertEqual(by_id["chatgpt"]["ok"], 2)
        self.assertEqual(by_id["chatgpt"]["full"], 1)
        self.assertEqual(by_id["chatgpt"]["partial"], 1)
        self.assertEqual(by_id["netflix"]["ok"], 2)
        self.assertEqual(by_id["netflix"]["full"], 1)
        self.assertEqual(by_id["netflix"]["partial"], 1)
        self.assertEqual(q["speed_checked"], 2)
        self.assertEqual(q["avg_speed_kbps"], 1536)
        self.assertEqual(q["max_speed_kbps"], 2048)

    def test_measure_download_speed(self):
        payload = b"x" * (80 * 1024)
        sess = _FakeSession({U.SPEED_TEST_URLS[0]: [_FakeResp(206, payload)]})
        kbps = U.measure_download(sess, timeout=2.0, max_bytes=len(payload))
        self.assertIsInstance(kbps, int)
        self.assertGreater(kbps, 0)



class _FakePostSession:
    def __init__(self, resp):
        self.resp = resp
        self.calls = []

    def post(self, url, **kwargs):
        self.calls.append((url, kwargs))
        return self.resp


class _FakeDnsSession:
    def __init__(self, text):
        self.text = text

    def get(self, url, **kwargs):
        return _FakeResp(200, self.text)


class _FakeSocket:
    def __init__(self, banner=b"SSH-2.0-OpenSSH_9.6\r\n"):
        self.banner = banner
        self.closed = False

    def settimeout(self, t):
        pass

    def recv(self, n):
        return self.banner[:n]

    def close(self):
        self.closed = True


class ExtendedProbeTests(unittest.TestCase):
    def test_measure_upload(self):
        sess = _FakePostSession(_FakeResp(200, ""))
        kbps = U.measure_upload(sess, timeout=2.0, payload_bytes=64 * 1024)
        self.assertIsInstance(kbps, int)
        self.assertGreater(kbps, 0)
        self.assertEqual(sess.calls[0][0], U.SPEED_UPLOAD_URL)
        bad = _FakePostSession(_FakeResp(403, ""))
        self.assertIsNone(U.measure_upload(bad, timeout=2.0, payload_bytes=64 * 1024))

    def test_measure_dns_geo(self):
        sess = _FakeDnsSession('{"dns":{"geo":"United States - Cloudflare","ip":"1.1.1.1"}}')
        self.assertEqual(U.measure_dns_geo(sess, timeout=2.0), {"ip": "1.1.1.1", "geo": "United States - Cloudflare"})
        self.assertIsNone(U.measure_dns_geo(_FakeDnsSession("{}"), timeout=2.0))
        self.assertIsNone(U.measure_dns_geo(_FakeDnsSession('{"dns":{"ip":""}}'), timeout=2.0))

    def test_check_ssh22(self):
        fake_sock = _FakeSocket()

        class FakeSocks:
            SOCKS5 = 2

            @staticmethod
            def create_connection(addr, **kwargs):
                assert addr == ("203.0.113.5", 22)
                assert kwargs["proxy_port"] == 12345
                return fake_sock

        with mock.patch.object(U, "socks", FakeSocks):
            self.assertTrue(U.check_ssh22(12345, "203.0.113.5", timeout=2.0))
        self.assertTrue(fake_sock.closed)

        class BadSocks:
            SOCKS5 = 2

            @staticmethod
            def create_connection(addr, **kwargs):
                raise OSError("blocked")

        with mock.patch.object(U, "socks", BadSocks):
            self.assertFalse(U.check_ssh22(12345, "203.0.113.5", timeout=2.0))
        self.assertIsNone(U.check_ssh22(12345, "", timeout=2.0))

    def test_quality_summary_extended(self):
        nodes = [
            {"purity": 90, "grade": "A", "exit_ip": "1.1.1.1", "svc": [],
             "unlock": {}, "speed_kbps": 2048, "upload_kbps": 1024, "ssh22": True,
             "dns_ip": "8.8.8.8", "dns_region_mismatch": False, "packet_loss_pct": 0},
            {"purity": 70, "grade": "B", "exit_ip": "1.0.0.1", "svc": [],
             "unlock": {}, "speed_kbps": 1024, "upload_kbps": 512, "ssh22": False,
             "dns_ip": "1.1.1.1", "dns_region_mismatch": True, "packet_loss_pct": 33},
        ]
        q = C.summarize_quality(nodes)
        self.assertEqual(q["upload_checked"], 2)
        self.assertEqual(q["avg_upload_kbps"], 768)
        self.assertEqual(q["max_upload_kbps"], 1024)
        self.assertEqual(q["ssh22_ok"], 1)
        self.assertEqual(q["ssh22_checked"], 2)
        self.assertEqual(q["dns_checked"], 2)
        self.assertEqual(q["dns_mismatch"], 1)
        self.assertEqual(q["avg_loss_pct"], 16)

    def test_shuffle_probe_order_reproducible(self):
        rows = [{"name": f"n{i}", "type": "ss", "server": f"10.0.0.{i}", "port": 1000 + i} for i in range(30)]
        a = C.shuffle_probe_order(rows, 42)
        b = C.shuffle_probe_order(rows, 42)
        c = C.shuffle_probe_order(rows, 43)
        na = [x["name"] for x in a]
        self.assertEqual(na, [x["name"] for x in b])
        self.assertEqual(sorted(na), sorted(x["name"] for x in rows))
        self.assertNotEqual(na, [x["name"] for x in c])
        self.assertEqual([x["name"] for x in rows], [f"n{i}" for i in range(30)])
        self.assertIsNot(a, rows)

    def test_ipwho_lookup_deadline_partial(self):
        import threading
        import time
        ev = threading.Event()
        class Resp:
            status_code = 200
            def __init__(self, ip):
                self.ip = ip
            def json(self):
                return {"success": True, "country": "Test", "country_code": "US", "connection": {"asn": 1, "org": "TestOrg", "isp": "TestOrg", "type": "hosting"}}
        orig = C.requests.get
        def fake_get(url, timeout=None, headers=None):
            ip = url.rsplit("/", 1)[-1]
            if ip == "2.2.2.2":
                ev.wait(1.5)
            return Resp(ip)
        try:
            C.requests.get = fake_get
            t0 = time.time()
            out = C.ipwho_lookup(["1.1.1.1", "2.2.2.2"], workers=2, timeout=0.2, deadline=0.25)
            elapsed = time.time() - t0
        finally:
            ev.set()
            C.requests.get = orig
        self.assertIn("1.1.1.1", out)
        self.assertEqual(out["1.1.1.1"]["countryCode"], "US")
        self.assertLess(elapsed, 0.8)

    def test_revival_pool(self):
        import json
        import tempfile
        from pathlib import Path
        with tempfile.TemporaryDirectory() as td:
            site = Path(td)
            old_nodes = [
                {"name": "US-01", "region": "美国", "region_code": "US", "flag": "🇺🇸",
                 "claimed_region": "美国", "claimed_region_code": "US", "type": "ss",
                 "server": "1.1.1.1", "port": 1001, "delay_ms": 100, "streak": 4, "purity": 90, "speed_kbps": 2000},
                {"name": "JP-01", "region": "日本", "region_code": "JP", "flag": "🇯🇵",
                 "claimed_region": "日本", "claimed_region_code": "JP", "type": "vmess",
                 "server": "2.2.2.2", "port": 1002, "delay_ms": 80, "streak": 6, "purity": 80, "speed_kbps": 3000},
            ]
            old_proxies = [
                {"name": "US-01", "type": "ss", "server": "1.1.1.1", "port": 1001},
                {"name": "JP-01", "type": "vmess", "server": "2.2.2.2", "port": 1002},
            ]
            (site / "proxies.json").write_text(json.dumps({"proxies": old_proxies}), encoding="utf-8")
            cur_proxies = [{"name": "US-01", "type": "ss", "server": "1.1.1.1", "port": 1001}]
            cur_meta = [{"name": "US-01", "region_code": "US", "type": "ss", "server": "1.1.1.1", "port": 1001, "streak": 1}]
            added = C.load_revival_pool(site, {"nodes": old_nodes}, cur_proxies, cur_meta, limit=10)
            self.assertEqual(len(added), 1)
            self.assertEqual(added[0]["server"], "2.2.2.2")
            self.assertTrue(added[0]["revived"])
            self.assertEqual(added[0]["streak"], 7)
            self.assertEqual(added[0]["name"], "JP-01")
            self.assertEqual(cur_proxies[-1]["name"], "JP-01")
            # limit respected
            cur_proxies2 = []
            cur_meta2 = []
            added2 = C.load_revival_pool(site, {"nodes": old_nodes}, cur_proxies2, cur_meta2, limit=1)
            self.assertEqual(len(added2), 1)
            self.assertEqual(added2[0]["server"], "2.2.2.2")  # higher streak picked first
            # multi-round pool: JP drops out this round -> persisted with missing_rounds=1
            kept = C.update_revival_pool(site, {"nodes": old_nodes}, old_proxies, cur_proxies[:1], cur_meta[:1], "2026-12-30T12:00:00+08:00")
            self.assertEqual(kept, 1)
            pool = json.loads((site / C.REVIVAL_POOL_FILE).read_text("utf-8"))
            self.assertEqual(pool["entries"][0]["meta"]["server"], "2.2.2.2")
            self.assertEqual(pool["entries"][0]["missing_rounds"], 1)
            # next round: no previous alive data, JP is queued from history pool and gets streak+1
            (site / "proxies.json").write_text(json.dumps({"proxies": []}), encoding="utf-8")
            cp, cm = [], []
            added3 = C.load_revival_pool(site, {"nodes": []}, cp, cm, limit=10, keep_rounds=3)
            self.assertEqual(len(added3), 1)
            self.assertEqual(added3[0]["server"], "2.2.2.2")
            self.assertEqual(added3[0]["streak"], 7)
            # still dead -> missing_rounds increments and ages out at keep_rounds=3
            self.assertEqual(C.update_revival_pool(site, {"nodes": []}, [], [], [], "t2", keep_rounds=3), 1)
            self.assertEqual(C.update_revival_pool(site, {"nodes": []}, [], [], [], "t3", keep_rounds=3), 0)
            # alive node is removed from pool
            C.update_revival_pool(site, {"nodes": old_nodes[:1]}, [old_proxies[0]], cur_proxies[:1], cur_meta[:1], "t4", keep_rounds=3)
            self.assertEqual(C.load_revival_pool(site, {"nodes": old_nodes}, cur_proxies[:1], cur_meta[:1], limit=10, keep_rounds=3), [])
