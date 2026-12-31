"""Regression tests for v0.23.0 source-health snapshot metadata."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import snapshot  # noqa: E402
import version  # noqa: E402


class SourceHealthTests(unittest.TestCase):
    def test_health_counts_and_cross_round_diff(self):
        current = [
            {"name": "a", "url": "https://a.example/sub", "ok": True, "count": 3},
            {"name": "b", "url": "https://b.example/sub", "ok": False, "error": "HTTP 500"},
            {"name": "c", "url": "https://c.example/sub", "ok": False, "error": "timeout"},
            {"name": "web/w", "url": "https://w.example/", "ok": True, "count": 2, "via": "web"},
        ]
        previous = [
            {"name": "a", "url": "https://a.example/sub", "ok": False},
            {"name": "b", "url": "https://b.example/sub", "ok": True},
            {"name": "c", "url": "https://c.example/sub", "ok": False},
            {"name": "web/w", "url": "https://w.example/", "ok": True, "via": "web"},
        ]
        health = snapshot.build_source_health(current, previous)
        self.assertTrue(health["compared"])
        self.assertEqual(health["total"], 4)
        self.assertEqual(health["ok"], 2)
        self.assertEqual(health["failed"], 2)
        self.assertEqual(health["web_total"], 1)
        self.assertEqual(health["web_ok"], 1)
        self.assertEqual(health["new_failed"], ["https://b.example/sub"])
        self.assertEqual(health["recovered"], ["https://a.example/sub"])
        self.assertEqual(health["persistent_failed"], ["https://c.example/sub"])
        self.assertEqual(health["failed_sources"][0]["name"], "b")
        self.assertIn("HTTP 500", health["failed_sources"][0]["error"])

    def test_first_round_without_previous_does_not_invent_diff(self):
        health = snapshot.build_source_health(
            [{"name": "only", "url": "https://only.example/sub", "ok": False, "error": "x"}],
            None,
        )
        self.assertFalse(health["compared"])
        self.assertEqual(health["new_failed"], [])
        self.assertEqual(health["recovered"], [])
        self.assertEqual(health["persistent_failed"], [])
        self.assertEqual(health["failed"], 1)

    def test_build_snapshot_embeds_source_health(self):
        snap = snapshot.build_snapshot(
            [{"name": "ok", "url": "https://ok.example/sub", "ok": True, "count": 1}],
            1,
            [],
            "2026-12-31T16:00:00+08:00",
            history=[],
            quality={},
            outputs={},
            old_snapshot={"sources": [{"name": "ok", "url": "https://ok.example/sub", "ok": True}]},
        )
        self.assertEqual(snap["source_health"]["ok"], 1)
        self.assertTrue(snap["source_health"]["compared"])
        self.assertEqual(snap["version"], version.VERSION)

    def test_build_snapshot_still_works_without_old_snapshot_argument(self):
        snap = snapshot.build_snapshot([], 0, [], "2026-12-31T16:00:00+08:00", [], {}, None)
        self.assertFalse(snap["source_health"]["compared"])
        self.assertEqual(snap["source_health"]["total"], 0)


if __name__ == "__main__":
    unittest.main()
