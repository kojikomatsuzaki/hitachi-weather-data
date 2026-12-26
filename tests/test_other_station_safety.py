"""Exercise I/O boundaries without external network requests."""
import hashlib
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import Request

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from other_station_safety import (
    checked_path, validate_station_id, validate_year, validate_official_url,
    OfficialRedirectHandler, fetch_official_bytes, download_verified_source,
)
import discover_other_station_sources as discover
import import_other_station_year as importer

URL = "https://tenki.city.hitachi.lg.jp/storage/uploads/files/a.xls"


class OtherStationSafetyTest(unittest.TestCase):
    def test_official_origin(self):
        validate_official_url(URL)
        for url in [
            "http://tenki.city.hitachi.lg.jp/a.xls",
            "https://example.com/a.xls",
            "https://tenki.city.hitachi.lg.jp.example.com/a.xls",
            "https://user@tenki.city.hitachi.lg.jp/a.xls",
            "https://tenki.city.hitachi.lg.jp:8080/a.xls",
            "file:///etc/passwd",
        ]:
            with self.subTest(url=url), self.assertRaises(ValueError):
                validate_official_url(url)

    def test_offsite_redirect_rejected_before_follow(self):
        with self.assertRaises(ValueError):
            OfficialRedirectHandler().redirect_request(
                Request(URL), None, 302, "Found", {}, "https://example.com/file.xls"
            )

    def test_same_origin_redirect_allowed(self):
        result = OfficialRedirectHandler().redirect_request(
            Request(URL), None, 302, "Found", {}, URL.replace("a.xls", "b.xls")
        )
        self.assertEqual(result.full_url, URL.replace("a.xls", "b.xls"))

    def test_invalid_url_never_opens_network(self):
        with patch("other_station_safety.urllib.request.build_opener") as opener:
            with self.assertRaises(ValueError):
                fetch_official_bytes("https://example.com/a.xls")
            opener.assert_not_called()

    def test_station_id_and_year(self):
        validate_station_id("juo-community-center")
        validate_year(2013)
        for station in ("../escape", "/tmp/file", "foo/bar", "..", ""):
            with self.subTest(station=station), self.assertRaises(ValueError):
                validate_station_id(station)
        with self.assertRaises(ValueError):
            validate_year(-1)

    def test_paths_and_symlink(self):
        with tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory() as other:
            root = Path(work)
            self.assertEqual(checked_path(root, root / "new/file"), root / "new/file")
            with self.assertRaises(ValueError):
                checked_path(root, Path(other) / "file")
            with self.assertRaises(ValueError):
                checked_path(root, root / "../outside")
            with self.assertRaises(ValueError):
                checked_path(root, root / ".git/config")
            (root / "link").symlink_to(other, target_is_directory=True)
            with self.assertRaises(ValueError):
                checked_path(root, root / "link/file")
            (root / "internal").symlink_to(root / "regular")
            with self.assertRaises(ValueError):
                checked_path(root, root / "internal")

    def test_verified_download_no_overwrite(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            target = root / "precipitation.xls"
            content = b"test data"
            digest = hashlib.sha256(content).hexdigest()
            with patch("other_station_safety.fetch_official_bytes", return_value=content):
                with self.assertRaises(ValueError):
                    download_verified_source(root, target, URL, "0" * 64)
                self.assertFalse(target.exists())
                download_verified_source(root, target, URL, digest)
                with self.assertRaises(FileExistsError):
                    download_verified_source(root, target, URL, digest)
            self.assertEqual(target.read_bytes(), content)

    def test_discover_rejects_offsite_before_fetch(self):
        with patch.object(discover, "fetch") as fetch:
            with self.assertRaises(ValueError):
                discover.write_manifest(
                    "juo-community-center", {}, 2013,
                    [("precipitation", "https://example.com/a.xls")], None
                )
            fetch.assert_not_called()

    def test_import_rejects_outside_source_directory(self):
        manifest = {"files": [{"element": "precipitation", "url": URL, "sha256": "0"*64}]}
        with tempfile.TemporaryDirectory() as other:
            with patch.object(importer, "download_verified_source") as download:
                with self.assertRaises(ValueError):
                    importer.prepare_source_files(manifest, Path(other), True)
                download.assert_not_called()


if __name__ == "__main__":
    unittest.main()
