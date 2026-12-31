"""Regression tests for the v0.22.0 bug-audit fixes (offline, no network)."""
from __future__ import annotations

import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import discover_web  # noqa: E402
import history  # noqa: E402
import normalize  # noqa: E402
import notify_webhook  # noqa: E402
import outputs as O  # noqa: E402
import probes  # noqa: E402
import quality  # noqa: E402
import regions  # noqa: E402
import selfcheck  # noqa: E402


class RegionDetectionTests(unittest.TestCase):
    def test_all_cldr_countries_are_detected_not_only_common_ones(self):
        cases = {
            "Nigeria-01": "NG",
            "Niger-01": "NE",
            "Dominica-01": "DM",
            "Dominican Republic": "DO",
            "Papua New Guinea": "PG",
            "Guinea-01": "GN",
            "Indonesia-Jakarta": "ID",
            "India-Mumbai": "IN",
            "Canada-Toronto": "CA",
            "japan-01": "JP",
        }
        for name, code in cases.items():
            with self.subTest(name=name):
                self.assertEqual(regions.detect_region(name)[1], code)

    def test_ambiguous_words_and_iso3_are_not_misread(self):
        for name in ("Usage", "can you help", "per gb traffic", "SS", "WS"):
            with self.subTest(name=name):
                self.assertEqual(regions.detect_region(name)[1], "XX")

    def test_code_tokens_and_aliases(self):
        cases = {"US-01": "US", "us01": "US", "UK": "GB", "HongKong-01": "HK", "hk-02": "HK"}
        for name, code in cases.items():
            with self.subTest(name=name):
                self.assertEqual(regions.detect_region(name)[1], code)

    def test_flag_emoji_still_wins(self):
        zh, code, flag = regions.detect_region("🇯🇵 Tokyo-01")
        self.assertEqual(code, "JP")
        self.assertEqual(flag, "🇯🇵")
        self.assertEqual(zh, "日本")

    def test_ip_api_batch_uses_requests_json(self):
        class Resp:
            def raise_for_status(self):
                return None
            def json(self):
                return [{"status": "success", "query": "1.1.1.1"}]

        with mock.patch.object(regions.requests, "post", return_value=Resp()) as post:
            rows = regions.ip_api_batch(["1.1.1.1"], "status,query")
        self.assertEqual(rows, [{"status": "success", "query": "1.1.1.1"}])
        self.assertEqual(post.call_args.kwargs["json"], ["1.1.1.1"])


class PortAndLatencyTests(unittest.TestCase):
    def test_free_ports_are_distinct(self):
        ports = probes.free_ports(12)
        self.assertEqual(len(ports), 12)
        self.assertEqual(len(set(ports)), 12)
        self.assertEqual(probes.free_ports(0), [])

    def test_estimate_cn_latency_penalizes_all_failed_retries(self):
        base, _ = quality.estimate_cn_latency("JP", delay_ms=90, jitter=0, delay_ok=3, delay_tries=3)
        self.assertEqual(base, 95)
        failed, failed_range = quality.estimate_cn_latency("JP", delay_ms=90, jitter=0, delay_ok=0, delay_tries=3)
        self.assertEqual(failed, 130)
        self.assertEqual(failed_range, [100, 170])
        # Missing stats (None) still keep the old base value.
        self.assertEqual(quality.estimate_cn_latency("JP")[0], 95)


class RevivalDedupeTests(unittest.TestCase):
    def test_revival_dedupes_same_endpoint_with_different_type(self):
        with tempfile.TemporaryDirectory() as td:
            site = Path(td)
            old_proxies = [
                {"name": "JP-old-vless", "type": "vless", "server": "a.example.com", "port": 443, "uuid": "u"},
                {"name": "JP-old-trojan", "type": "trojan", "server": "a.example.com", "port": 443, "password": "p"},
            ]
            (site / "proxies.json").write_text(json.dumps({"proxies": old_proxies}), encoding="utf-8")
            old_snapshot = {"nodes": [
                {"name": "JP-01", "type": "vless", "server": "a.example.com", "port": 443, "region_code": "JP",
                 "region": "日本", "streak": 2, "purity": 90, "delay_ms": 80},
                {"name": "JP-02", "type": "trojan", "server": "a.example.com", "port": 443, "region_code": "JP",
                 "region": "日本", "streak": 3, "purity": 95, "delay_ms": 70},
            ]}
            alive_proxies: list[dict] = []
            alive_meta: list[dict] = []
            added = history.load_revival_pool(site, old_snapshot, alive_proxies, alive_meta, limit=5)
            self.assertEqual(len(added), 1)
            self.assertEqual(len(alive_proxies), 1)
            self.assertEqual(len(alive_meta), 1)

    def test_revival_skips_endpoint_already_alive(self):
        with tempfile.TemporaryDirectory() as td:
            site = Path(td)
            old_proxies = [
                {"name": "JP-old-trojan", "type": "trojan", "server": "a.example.com", "port": 443, "password": "p"},
            ]
            (site / "proxies.json").write_text(json.dumps({"proxies": old_proxies}), encoding="utf-8")
            old_snapshot = {"nodes": [
                {"name": "JP-01", "type": "trojan", "server": "a.example.com", "port": 443, "region_code": "JP",
                 "region": "日本", "streak": 2, "purity": 90, "delay_ms": 80},
            ]}
            alive_proxies = [{"name": "JP-09", "type": "ss", "server": "A.EXAMPLE.COM", "port": 443}]
            alive_meta = [{"name": "JP-09"}]
            added = history.load_revival_pool(site, old_snapshot, alive_proxies, alive_meta, limit=5)
            self.assertEqual(added, [])
            self.assertEqual(len(alive_proxies), 1)


class DiscoverWebTests(unittest.TestCase):
    def test_root_domain_uses_public_suffix_list(self):
        cases = {
            "www.example.co.uk": "example.co.uk",
            "a.b.example.com.cn:8080": "example.com.cn",
            "user@sub.example.com.au": "example.com.au",
            "https://cdn.news.example.co.jp/path": "example.co.jp",
            "localhost": "localhost",
        }
        for raw, expected in cases.items():
            with self.subTest(raw=raw):
                self.assertEqual(discover_web.root_domain(raw), expected)

    def test_url_root_strips_port_and_path(self):
        self.assertEqual(discover_web.url_root("https://api.example.co.uk:8443/x?y=1"), "example.co.uk")


class NormalizeHardeningTests(unittest.TestCase):
    def _normalize(self, row: dict) -> list[dict]:
        return normalize.normalize_proxies([[row]])

    def test_server_rejects_query_and_whitespace(self):
        for server in ("bad.example.com?x=1", "bad example.com", "bad.example.com#frag"):
            with self.subTest(server=server):
                row = {"name": "n", "type": "trojan", "server": server, "port": 443, "password": "p"}
                self.assertEqual(self._normalize(row), [])

    def test_vmess_alter_id_negative_and_bad_values_clamped(self):
        for raw, expected in ((-5, 0), ("oops", 0), (None, 0), (3, 3)):
            with self.subTest(raw=raw):
                row = {"name": "n", "type": "vmess", "server": "m.example.com", "port": 443,
                       "uuid": "11111111-1111-4111-8111-111111111111", "cipher": "auto", "alterId": raw}
                out = self._normalize(row)
                self.assertEqual(len(out), 1)
                self.assertEqual(out[0]["alterId"], expected)

    def test_reality_public_key_rejects_invalid_base64(self):
        row = {"name": "n", "type": "vless", "server": "r.example.com", "port": 443,
               "uuid": "11111111-1111-4111-8111-111111111111", "network": "tcp",
               "reality-opts": {"public-key": "not base64 !!!", "short-id": "abcd"}}
        self.assertEqual(self._normalize(row), [])


class NotifyWebhookHttpTests(unittest.TestCase):
    def test_non_2xx_is_reported_as_failure(self):
        class Resp:
            status_code = 500

        with mock.patch.object(notify_webhook.requests, "post", return_value=Resp()):
            ok, detail = notify_webhook.post_webhook("https://example.com/hook", {"a": 1})
        self.assertFalse(ok)
        self.assertEqual(detail, "HTTP 500")

    def test_success_and_request_exception(self):
        class Resp:
            status_code = 204

        with mock.patch.object(notify_webhook.requests, "post", return_value=Resp()):
            ok, detail = notify_webhook.post_webhook("https://example.com/hook", {"a": 1})
        self.assertTrue(ok)
        self.assertEqual(detail, "HTTP 204")
        with mock.patch.object(notify_webhook.requests, "post", side_effect=notify_webhook.requests.Timeout("slow")):
            ok, detail = notify_webhook.post_webhook("https://example.com/hook", {"a": 1})
        self.assertFalse(ok)
        self.assertIn("Timeout", detail)


class SelfcheckSingleQuoteTests(unittest.TestCase):
    def test_single_quoted_assets_are_checked(self):
        stamp = "2026-12-31T10:00:00+08:00"
        proxies = [{"name": "JP-01", "type": "trojan", "server": "jp.example.com", "port": 443, "password": "pw"}]
        metas = [{"name": "JP-01", "type": "trojan", "region": "日本", "region_code": "JP", "flag": "🇯🇵",
                  "streak": 1, "purity": 80, "unlock": {}, "svc": []}]
        with tempfile.TemporaryDirectory() as td:
            site = Path(td)
            (site / "assets").mkdir()
            (site / "assets" / "nodepulse.css").write_text("/* css */\n", encoding="utf-8")
            (site / "assets" / "nodepulse-core.js").write_text("// js\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                outputs = O.write_all_outputs(site, proxies, metas, stamp)
            snapshot = {"name": "NodePulse", "version": O.VERSION, "generated_at": stamp,
                        "alive": 1, "nodes": metas, "outputs": outputs}
            (site / "data.json").write_text(json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            v = O.VERSION
            index = (
                f"<!doctype html><html><head><link rel='stylesheet' href='./assets/nodepulse.css?v={v}'>"
                "</head><body><script id='snapshot-data' type='application/json'>"
                + json.dumps(snapshot, ensure_ascii=False)
                + f"</script><script src='./assets/nodepulse-core.js?v={v}'></script></body></html>\n"
            )
            (site / "index.html").write_text(index, encoding="utf-8")
            ok, errors, _counts = selfcheck.validate_site(site)
            self.assertTrue(ok, errors)


if __name__ == "__main__":
    unittest.main()
