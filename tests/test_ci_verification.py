"""Offline checks of the CI controller rather than the target's 45 tests."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ci_verify as ci


class ControllerTests(unittest.TestCase):
    def test_profile_exact_commit(self):
        config = ci.read_yaml(ci.CONFIG)
        profile = config["profiles"]["pr9-juo-io"]
        self.assertEqual(ci.profile_for(config, "pr9-juo-io", profile["target_commit"]), profile)
        with self.assertRaises(RuntimeError):
            ci.profile_for(config, "pr9-juo-io", "0" * 40)
        with self.assertRaises(KeyError):
            ci.profile_for(config, "not-approved", profile["target_commit"])

    def test_path_refuses_traversal_and_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(ci.checked_target_path(root, "build/a.xls"), root / "build/a.xls")
            for name in ("../outside", "/tmp/a", ".git/config"):
                with self.subTest(name=name), self.assertRaises(RuntimeError):
                    ci.checked_target_path(root, name)
            (root / "link").symlink_to(root / "inexistent")
            with self.assertRaises(RuntimeError):
                ci.checked_target_path(root, "link")

    def test_url_refuses_before_network(self):
        with patch("ci_verify.urllib.request.build_opener") as opener:
            for url in ("http://tenki.city.hitachi.lg.jp/a.xls", "https://example.org/a.xls",
                        "https://tenki.city.hitachi.lg.jp@example.org/a.xls"):
                with self.subTest(url=url), self.assertRaises(RuntimeError):
                    ci.retrieve(url)
            opener.assert_not_called()

    def test_inventory(self):
        p = ci.read_yaml(ci.CONFIG)["profiles"]["pr9-juo-io"]
        self.assertEqual(len(set(p["invariant_files"])), p["expected_invariant_count"])
        self.assertEqual(sum(y["expected_comparisons"] for y in p["years"]), p["expected_total_comparisons"])


if __name__ == "__main__":
    unittest.main()
