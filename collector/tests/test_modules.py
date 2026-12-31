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


if __name__ == "__main__":
    unittest.main()
