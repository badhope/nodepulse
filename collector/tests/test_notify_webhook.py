import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import notify_webhook as N


SAMPLE = {
    "version": "v0.21.0",
    "generated_at": "2026-12-30T15:00:00+08:00",
    "alive": 263,
    "stable": 153,
    "total_collected": 203583,
    "sources": [{"name": "a", "ok": True}, {"name": "b", "ok": False}, {"name": "c", "ok": True}],
    "quality": {
        "avg_purity": 63, "speed_checked": 249, "upload_checked": 224, "ssh22_ok": 51,
        "revived": 74,
        "unlock": [{"id": "chatgpt", "ok": 244}, {"id": "claude", "ok": 241}],
    },
}


class NotifyWebhookTests(unittest.TestCase):
    def test_summary_and_text(self):
        s = N.build_summary(SAMPLE)
        self.assertEqual(s["version"], "v0.21.0")
        self.assertEqual(s["alive"], 263)
        self.assertEqual(s["sources"], 3)
        self.assertEqual(s["sources_ok"], 2)
        self.assertEqual(s["unlock"], {"chatgpt": 244, "claude": 241})
        text = N.build_text(s)
        self.assertIn("NodePulse 刷新完成 · v0.21.0", text)
        self.assertIn("存活 263", text)
        self.assertIn("历史召回 74", text)

    def test_format_detection_and_payload(self):
        self.assertEqual(N.detect_format("https://open.feishu.cn/open-apis/bot/v2/hook/x"), "feishu")
        self.assertEqual(N.detect_format("https://discord.com/api/webhooks/1/abc"), "discord")
        self.assertEqual(N.detect_format("https://example.com/hook"), "json")
        self.assertEqual(N.detect_format("https://example.com/hook", "feishu"), "feishu")
        f = N.build_payload("https://open.feishu.cn/open-apis/bot/v2/hook/x", SAMPLE)
        self.assertEqual(f["msg_type"], "text")
        self.assertIn("NodePulse 刷新完成", f["content"]["text"])
        d = N.build_payload("https://discord.com/api/webhooks/1/abc", SAMPLE)
        self.assertIn("存活 263", d["content"])
        j = N.build_payload("https://example.com/hook", SAMPLE)
        self.assertEqual(j["event"], "nodepulse.refresh")
        self.assertEqual(j["summary"]["alive"], 263)

    def test_main_no_url_is_noop(self):
        with mock.patch.dict(os.environ, {}, clear=True):
            self.assertEqual(N.main(), 0)

    def test_main_posts_and_ignores_failure(self):
        with tempfile.TemporaryDirectory() as td:
            data_path = Path(td) / "data.json"
            data_path.write_text(json.dumps(SAMPLE), encoding="utf-8")
            env = {"REFRESH_WEBHOOK_URL": "https://example.com/hook", "NODEPULSE_DATA": str(data_path)}
            captured = {}
            def fake_post(url, payload, timeout=15.0):
                captured["url"] = url
                captured["payload"] = payload
                return False, "URLError: timeout"
            with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(N, "post_webhook", side_effect=fake_post):
                self.assertEqual(N.main(), 0)
            self.assertEqual(captured["url"], "https://example.com/hook")
            self.assertEqual(captured["payload"]["summary"]["alive"], 263)
            with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(N, "post_webhook", return_value=(True, "HTTP 200")):
                self.assertEqual(N.main(), 0)
