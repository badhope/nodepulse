import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import outputs as O
import selfcheck as S


def make_nodes():
    stamp = "2026-12-31T10:00:00+08:00"
    proxies = [
        {"name": "JP-01", "type": "vless", "server": "jp1.example.com", "port": 443,
         "uuid": "11111111-1111-4111-8111-111111111111", "network": "tcp", "tls": True, "udp": True},
        {"name": "US-01", "type": "vmess", "server": "us1.example.com", "port": 443,
         "uuid": "22222222-2222-4222-8222-222222222222", "alterId": 0, "cipher": "auto", "network": "tcp", "tls": True},
        {"name": "JP-02", "type": "trojan", "server": "jp2.example.com", "port": 443, "password": "pw", "sni": "jp2.example.com"},
        {"name": "SG-01", "type": "ss", "server": "sg1.example.com", "port": 8388, "cipher": "aes-128-gcm", "password": "pw"},
        {"name": "US-HTTP", "type": "http", "server": "us-http.example.com", "port": 8080, "username": "u", "password": "p"},
    ]
    metas = [
        {"name": "JP-01", "type": "vless", "region": "日本", "region_code": "JP", "flag": "🇯🇵",
         "streak": 2, "purity": 85, "speed_kbps": 2500,
         "unlock": {"chatgpt": {"level": "full"}, "claude": {"level": "ok"}, "gemini": {"level": "ok"},
                    "netflix": {"level": "full"}, "disney": {"level": "full"}, "youtube": {}, "tiktok": {}},
         "svc": ["chatgpt", "claude", "gemini", "netflix", "disney", "youtube", "tiktok"]},
        {"name": "US-01", "type": "vmess", "region": "美国", "region_code": "US", "flag": "🇺🇸",
         "streak": 1, "purity": 40, "speed_kbps": 300, "unlock": {}, "svc": []},
        {"name": "JP-02", "type": "trojan", "region": "日本", "region_code": "JP", "flag": "🇯🇵",
         "streak": 1, "purity": 70, "speed_kbps": 1800, "unlock": {}, "svc": []},
        {"name": "SG-01", "type": "ss", "region": "新加坡", "region_code": "SG", "flag": "🇸🇬",
         "streak": 3, "purity": 90, "speed_kbps": 3000, "unlock": {}, "svc": []},
        {"name": "US-HTTP", "type": "http", "region": "美国", "region_code": "US", "flag": "🇺🇸",
         "streak": 1, "purity": None, "speed_kbps": None, "unlock": {}, "svc": []},
    ]
    return proxies, metas, stamp


def build_fixture(site: Path, proxies, metas, stamp):
    site.mkdir(parents=True, exist_ok=True)
    assets = site / "assets"
    assets.mkdir(exist_ok=True)
    (assets / "nodepulse.css").write_text("/* css */\n", encoding="utf-8")
    (assets / "nodepulse-core.js").write_text("// js\n", encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()):
        outputs = O.write_all_outputs(site, proxies, metas, stamp)
    snapshot = {
        "name": "NodePulse", "version": O.VERSION, "generated_at": stamp,
        "alive": len(metas), "nodes": metas, "outputs": outputs,
    }
    data_text = json.dumps(snapshot, ensure_ascii=False, indent=2) + "\n"
    (site / "data.json").write_text(data_text, encoding="utf-8")
    v = O.VERSION
    index = (
        f'<!doctype html><html><head><link rel="stylesheet" href="./assets/nodepulse.css?v={v}">'
        '</head><body><script id="snapshot-data" type="application/json">'
        + json.dumps(snapshot, ensure_ascii=False)
        + f'</script><script src="./assets/nodepulse-core.js?v={v}"></script></body></html>\n'
    )
    (site / "index.html").write_text(index, encoding="utf-8")
    return snapshot


def reembed(site: Path, snapshot: dict):
    data = json.loads((site / "data.json").read_text("utf-8"))
    assert data == snapshot
    v = data.get("version") or O.VERSION
    index = (
        f'<!doctype html><html><head><link rel="stylesheet" href="./assets/nodepulse.css?v={v}">'
        '</head><body><script id="snapshot-data" type="application/json">'
        + json.dumps(data, ensure_ascii=False)
        + f'</script><script src="./assets/nodepulse-core.js?v={v}"></script></body></html>\n'
    )
    (site / "index.html").write_text(index, encoding="utf-8")


class SelfcheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.site = Path(self.tmp.name)
        self.proxies, self.metas, self.stamp = make_nodes()
        self.snapshot = build_fixture(self.site, self.proxies, self.metas, self.stamp)

    def tearDown(self):
        self.tmp.cleanup()

    def test_complete_fixture_passes_and_records_real_counts(self):
        ok, errors, counts = S.validate_site(self.site)
        self.assertTrue(ok, errors)
        self.assertEqual(len(counts), len(O.REQUIRED_OUTPUTS))
        formats = self.snapshot["outputs"]["formats"]
        self.assertEqual(list(formats), list(O.REQUIRED_OUTPUTS))
        for name, entry in formats.items():
            self.assertEqual(entry["count"], counts[name], name)
            self.assertEqual(entry["count"] + entry["skipped"], 5, name)
            self.assertEqual(entry["total"], 5, name)
        self.assertEqual(formats["clash.yaml"]["count"], 5)
        self.assertEqual(formats["clash-lite.yaml"]["count"], 5)
        self.assertEqual(formats["clash-stable.yaml"]["count"], 2)
        self.assertEqual(formats["clash-pure.yaml"]["count"], 3)
        self.assertEqual(formats["clash-ai.yaml"]["count"], 1)
        self.assertEqual(formats["clash-media.yaml"]["count"], 1)
        self.assertEqual(formats["clash-asia-fast.yaml"]["count"], 3)
        self.assertEqual(formats["proxies.json"]["count"], 5)
        # v2ray/share links exclude the plain HTTP proxy; the metadata must say so.
        self.assertEqual(formats["v2ray.txt"]["count"], 4)
        self.assertEqual(formats["v2ray.txt"]["skipped"], 1)
        self.assertEqual(formats["shadowrocket.txt"]["count"], 4)
        self.assertEqual(formats["uri.txt"]["count"], 5)
        self.assertEqual(formats["uri.txt"]["skipped"], 0)

    def test_empty_subset_configs_are_legal_and_checked(self):
        with tempfile.TemporaryDirectory() as d:
            site = Path(d)
            proxy = [{"name": "US-01", "type": "vmess", "server": "us.example.com", "port": 443,
                      "uuid": "22222222-2222-4222-8222-222222222222", "alterId": 0, "cipher": "auto"}]
            meta = [{"name": "US-01", "type": "vmess", "region": "美国", "region_code": "US", "flag": "🇺🇸",
                     "streak": 1, "purity": 30, "speed_kbps": 100, "unlock": {}, "svc": []}]
            snap = build_fixture(site, proxy, meta, self.stamp)
            ok, errors, counts = S.validate_site(site)
            self.assertTrue(ok, errors)
            for name in ("clash-stable.yaml", "clash-pure.yaml", "clash-ai.yaml", "clash-media.yaml",
                         "clash-asia.yaml", "clash-fast.yaml", "clash-asia-fast.yaml"):
                self.assertEqual(snap["outputs"]["formats"][name]["count"], 0, name)
                self.assertEqual(counts[name], 0, name)

    def test_empty_groups_fail(self):
        p = self.site / "stash.yaml"
        cfg = yaml.safe_load(p.read_text("utf-8"))
        cfg["proxy-groups"] = []
        p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
        ok, errors, _ = S.validate_site(self.site)
        self.assertFalse(ok)
        self.assertTrue(any("stash.yaml: proxy-groups is empty" in e for e in errors), errors)

    def test_final_direct_fails(self):
        p = self.site / "surge.conf"
        text = p.read_text("utf-8")
        self.assertIn("FINAL,PROXY", text)
        p.write_text(text.replace("FINAL,PROXY", "FINAL,DIRECT", 1), encoding="utf-8")
        ok, errors, _ = S.validate_site(self.site)
        self.assertFalse(ok)
        self.assertTrue(any("surge.conf" in e and ("FINAL policy" in e or "FINAL points at DIRECT" in e) for e in errors), errors)

    def test_removed_policy_group_fails_egern_and_quantumultx(self):
        p = self.site / "egern.yaml"
        cfg = yaml.safe_load(p.read_text("utf-8"))
        cfg["policy_groups"] = []
        p.write_text(yaml.safe_dump(cfg, allow_unicode=True), encoding="utf-8")
        q = self.site / "quantumultx.conf"
        qtxt = q.read_text("utf-8")
        self.assertIn("[policy]", qtxt)
        q.write_text(qtxt.replace("[policy]", "[policy]\n", 1).replace("static=", "staticx=", 1), encoding="utf-8")
        ok, errors, _ = S.validate_site(self.site)
        self.assertFalse(ok)
        self.assertTrue(any("egern.yaml: policy_groups is empty" in e for e in errors), errors)
        self.assertTrue(any("quantumultx.conf" in e for e in errors), errors)

    def test_metadata_count_mismatch_fails(self):
        data = json.loads((self.site / "data.json").read_text("utf-8"))
        fmt = data["outputs"]["formats"]["singbox.json"]
        fmt["count"] += 1
        fmt["skipped"] -= 1
        (self.site / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        reembed(self.site, data)
        ok, errors, _ = S.validate_site(self.site)
        self.assertFalse(ok)
        self.assertTrue(any("singbox.json: metadata count" in e for e in errors), errors)

    def test_embedded_snapshot_mismatch_fails(self):
        data = json.loads((self.site / "data.json").read_text("utf-8"))
        data["generated_at"] = "2026-12-31T11:00:00+08:00"
        (self.site / "data.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        ok, errors, _ = S.validate_site(self.site)
        self.assertFalse(ok)
        self.assertTrue(any("index.html: embedded snapshot differs from data.json" in e for e in errors), errors)

    def test_missing_asset_fails(self):
        (self.site / "assets" / "nodepulse-core.js").unlink()
        ok, errors, _ = S.validate_site(self.site)
        self.assertFalse(ok)
        self.assertTrue(any("referenced local asset is missing: assets/nodepulse-core.js" in e for e in errors), errors)

    def test_unversioned_or_stale_asset_fails(self):
        p = self.site / "index.html"
        original = p.read_text("utf-8")
        p.write_text(original.replace(f"?v={O.VERSION}", "", 1), encoding="utf-8")
        ok, errors, _ = S.validate_site(self.site)
        self.assertFalse(ok)
        self.assertTrue(any("version query mismatch" in e and "got none" in e for e in errors), errors)
        p.write_text(original.replace(O.VERSION, "v0.0.1"), encoding="utf-8")
        ok, errors, _ = S.validate_site(self.site)
        self.assertFalse(ok)
        self.assertTrue(any("expected ?v=" in e and "got v0.0.1" in e for e in errors), errors)

    def test_inject_snapshot_stamps_asset_versions_and_multi_scripts(self):
        import snapshot as SN
        p = self.site / "multi.html"
        p.write_text(
            '<link rel="stylesheet" href="./assets/nodepulse.css">'
            '<script src="./assets/nodepulse-core.js?v=old"></script>'
            '<script src="./assets/nodepulse-shell.js"></script>'
            '<script id="snapshot-data" type="application/json">{"version":"v0.0.1"}</script>',
            encoding="utf-8",
        )
        snap = dict(self.snapshot, version="v9.9.9")
        self.assertTrue(SN.inject_snapshot(p, snap))
        out = p.read_text("utf-8")
        self.assertIn('href="./assets/nodepulse.css?v=v9.9.9"', out)
        self.assertIn('src="./assets/nodepulse-core.js?v=v9.9.9"', out)
        self.assertIn('src="./assets/nodepulse-shell.js?v=v9.9.9"', out)
        self.assertNotIn("?v=old", out)
        # footer version span is stamped from the snapshot as well
        self.assertTrue(SN.inject_snapshot(p, snap))
        p.write_text(p.read_text("utf-8").replace(
            '<script id="snapshot-data"',
            '<span id="footer-version">v0.0.1</span><script id="snapshot-data"',
            1,
        ), encoding="utf-8")
        self.assertTrue(SN.inject_snapshot(p, snap))
        self.assertIn('<span id="footer-version">v9.9.9</span>', p.read_text("utf-8"))
        self.assertEqual(SN.stamp_asset_versions("assets/a.js?v=x", "v1"), "assets/a.js?v=x")
        self.assertEqual(SN.stamp_asset_versions('<script src="./assets/a.js?x=1"></script>', "v1"), '<script src="./assets/a.js?v=v1"></script>')

    def test_cli_exit_codes(self):
        with contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(S.main(["--site", str(self.site)]), 0)
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(S.main(["--site", str(self.site / "missing")]), 1)


if __name__ == "__main__":
    unittest.main()
