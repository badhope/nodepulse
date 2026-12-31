import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import collect as C
import history
import normalize
import probes
import quality
import regions
import snapshot
import sources
import version


class ModuleSplitTests(unittest.TestCase):
    def test_facade_reexports_helpers(self):
        self.assertIs(C.normalize_proxies, normalize.normalize_proxies)
        self.assertIs(C.parse_share_links, sources.parse_share_links)
        self.assertIs(C.probe_nodes, probes.probe_nodes)
        self.assertIs(C.collect_quality, quality.collect_quality)
        self.assertIs(C.build_named_nodes, history.build_named_nodes)
        self.assertIs(C.build_snapshot, snapshot.build_snapshot)
        self.assertIs(C.detect_region, regions.detect_region)
        self.assertIs(C.inject_snapshot, snapshot.inject_snapshot)
        self.assertEqual(C.VERSION, version.VERSION)
        self.assertIn("SOURCES", vars(C))
        self.assertIn("REVIVAL_POOL_FILE", vars(C))

    def test_facade_exports_are_present(self):
        for name in (
            "SHARE_TYPES", "asia_fast_ok", "write_singbox_config", "write_submorph_subscription",
            "write_subset_subscription", "write_v2ray_subscription", "fetch_source", "requests",
            "NODE_HISTORY_LEN", "resolve_web_source", "shuffle_probe_order", "summarize_quality",
            "update_revival_pool", "load_revival_pool", "parse_share_links", "ipwho_lookup",
        ):
            self.assertTrue(hasattr(C, name), name)

    def test_web_sources_are_merged_into_sources_catalog(self):
        urls = [str(s.get("url") or "") for s in sources.SOURCES]
        self.assertEqual(len(urls), len(set(urls)), "combined source catalog must not contain duplicate URLs")
        web = [s for s in sources.SOURCES if s.get("_web")]
        self.assertGreaterEqual(len(web), 10, "manual + auto web sources must be merged into SOURCES")
        expected = set()
        for path in (sources.WEB_SOURCES_FILE, sources.WEB_SOURCES_AUTO_FILE):
            for it in json.loads(path.read_text("utf-8")):
                if isinstance(it, dict) and it.get("url"):
                    expected.add(str(it["url"]))
        self.assertTrue(expected)
        self.assertFalse(expected - set(urls), "all web source configs must be present in SOURCES")
        self.assertIn("web/nodetoolbox.net", {s.get("name") for s in web})


if __name__ == "__main__":
    unittest.main()
