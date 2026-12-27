"""Exercise I/O boundaries without external network requests."""
import argparse
import hashlib
import http.client
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock
from urllib.request import Request

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from other_station_safety import (
    checked_path, checked_write_path, validate_station_id, validate_year, validate_official_url,
    OfficialRedirectHandler, fetch_official_bytes, download_verified_source,
)
import discover_other_station_sources as discover
import import_other_station_year as importer
import verify_other_station_year as verifier
import verify_cross_station as cross
import generate_web_data as web

URL = "https://tenki.city.hitachi.lg.jp/storage/uploads/files/a.xls"


class _FakeSocket:
    def __init__(self, raw_bytes: bytes):
        self._raw = raw_bytes

    def makefile(self, mode: str):
        return io.BytesIO(self._raw)


def _real_http_response(raw_bytes: bytes, url: str = URL) -> http.client.HTTPResponse:
    """Parse raw HTTP response bytes with stdlib http.client.HTTPResponse."""
    response = http.client.HTTPResponse(_FakeSocket(raw_bytes))
    response.begin()
    response.geturl = lambda: url  # type: ignore[attr-defined]
    return response


def _mock_response(chunks, headers, url=URL, status=200, chunked=None):
    response = MagicMock()
    response.geturl.return_value = url
    response.status = status
    response.getcode.return_value = status
    response.headers = headers
    if chunked is None:
        te = str(headers.get("Transfer-Encoding", "")).strip().lower()
        chunked = te == "chunked"
    response.chunked = chunked
    response.read.side_effect = list(chunks)
    return response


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
            (root / "build").mkdir()
            target = root / "build/precipitation.xls"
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
                    "juo-community-center", {"source": {"landing_page": URL}}, 2013,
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

    def test_write_subtree_is_operation_specific(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            self.assertEqual(checked_write_path(root, root / "build/a.xls", "build"),
                             root / "build/a.xls")
            for target in ("scripts/a.xls", ".github/a.xls", "metadata/a.xls",
                           "data/a.xls", "docs/data/a.xls", "reports/a.xls"):
                with self.subTest(target=target), self.assertRaises(ValueError):
                    checked_write_path(root, root / target, "build")
            with self.assertRaises(ValueError):
                checked_write_path(root, root / "scripts/a.py", "scripts")
            with patch("other_station_safety.fetch_official_bytes") as fetch:
                with self.assertRaises(ValueError):
                    download_verified_source(root, root / "scripts/a.xls", URL, "0" * 64)
                fetch.assert_not_called()

    def test_socket_timeout_and_bounded_response(self):
        response = _mock_response([b"12", b"34", b""], {"Content-Length": "4"})
        with patch("other_station_safety.MAX_SOURCE_BYTES", 4), patch(
            "other_station_safety.urllib.request.build_opener"
        ) as make_opener:
            opener = make_opener.return_value
            opener.open.return_value.__enter__.return_value = response
            self.assertEqual(fetch_official_bytes(URL), b"1234")
            self.assertEqual(opener.open.call_args.kwargs["timeout"], 60)

    def test_oversized_response_is_rejected(self):
        # Case 1: Declared Content-Length exceeds MAX_SOURCE_BYTES (rejected before read)
        response_header = _mock_response([b"12345"], {"Content-Length": "5"})
        with patch("other_station_safety.MAX_SOURCE_BYTES", 4), patch(
            "other_station_safety.urllib.request.build_opener"
        ) as make_opener:
            make_opener.return_value.open.return_value.__enter__.return_value = response_header
            with self.assertRaisesRegex(ValueError, "size limit"):
                fetch_official_bytes(URL)
            response_header.read.assert_not_called()

        # Case 2: Chunked response body exceeds MAX_SOURCE_BYTES during streaming
        response_stream = _mock_response([b"123", b"45", b""], {"Transfer-Encoding": "chunked"})
        with patch("other_station_safety.MAX_SOURCE_BYTES", 4), patch(
            "other_station_safety.urllib.request.build_opener"
        ) as make_opener:
            make_opener.return_value.open.return_value.__enter__.return_value = response_stream
            with self.assertRaisesRegex(ValueError, "size limit"):
                fetch_official_bytes(URL)

    def test_truncated_response_below_content_length_is_rejected(self):
        response = _mock_response([b"12", b""], {"Content-Length": "4"})
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value.__enter__.return_value = response
            with self.assertRaisesRegex(ValueError, "size mismatch"):
                fetch_official_bytes(URL)

    def test_oversent_response_above_content_length_is_rejected(self):
        response = _mock_response([b"12345", b""], {"Content-Length": "4"})
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value.__enter__.return_value = response
            with self.assertRaisesRegex(ValueError, "size mismatch"):
                fetch_official_bytes(URL)

    def test_incomplete_read_exception_is_rejected(self):
        response = _mock_response(
            [b"12", http.client.IncompleteRead(b"12", expected=2)],
            {"Content-Length": "4"},
        )
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value.__enter__.return_value = response
            with self.assertRaisesRegex(ValueError, "Incomplete official source response"):
                fetch_official_bytes(URL)

    def test_invalid_content_length_is_rejected(self):
        for bad_header in ({"Content-Length": "abc"}, {"Content-Length": "-10"}, {"Content-Length": ""}):
            response = _mock_response([b"1234", b""], bad_header)
            with self.subTest(bad_header=bad_header), patch(
                "other_station_safety.urllib.request.build_opener"
            ) as make_opener:
                make_opener.return_value.open.return_value.__enter__.return_value = response
                with self.assertRaisesRegex(ValueError, "Invalid Content-Length"):
                    fetch_official_bytes(URL)

    def test_missing_content_length_requires_chunked_framing(self):
        # Without Content-Length or Transfer-Encoding: chunked, completeness cannot be proven.
        response_plain = _mock_response([b"1234", b""], {})
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value.__enter__.return_value = response_plain
            with self.assertRaisesRegex(ValueError, "cannot verify transfer completeness"):
                fetch_official_bytes(URL)
            response_plain.read.assert_not_called()

        # With Transfer-Encoding: chunked, http.client enforces framing completeness.
        response_chunked = _mock_response([b"12", b"34", b""], {"Transfer-Encoding": "chunked"})
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value.__enter__.return_value = response_chunked
            self.assertEqual(fetch_official_bytes(URL), b"1234")

    def test_real_http_response_rejects_partial_206_and_content_range(self):
        # AUD-HOKUBU-01: HTTP 206 Partial Content must be rejected even if Content-Length matches body.
        raw_206 = (
            b"HTTP/1.1 206 Partial Content\r\n"
            b"Content-Length: 2\r\n"
            b"Content-Range: bytes 0-1/4\r\n"
            b"\r\n"
            b"ab"
        )
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value = _real_http_response(raw_206)
            with self.assertRaisesRegex(ValueError, "HTTP 200"):
                fetch_official_bytes(URL)

        # Even with HTTP 200, a Content-Range header must be rejected.
        raw_200_range = (
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Length: 2\r\n"
            b"Content-Range: bytes 0-1/4\r\n"
            b"\r\n"
            b"ab"
        )
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value = _real_http_response(raw_200_range)
            with self.assertRaisesRegex(ValueError, "Content-Range"):
                fetch_official_bytes(URL)

    def test_real_http_response_rejects_truncated_and_compound_chunked_framing(self):
        # AUD-HOKUBU-01: HTTP 200 Content-Length 4 with 2 bytes EOF.
        raw_truncated = (
            b"HTTP/1.1 200 OK\r\n"
            b"Content-Length: 4\r\n"
            b"\r\n"
            b"ab"
        )
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value = _real_http_response(raw_truncated)
            with self.assertRaisesRegex(ValueError, "size mismatch"):
                fetch_official_bytes(URL)

        # AUD-HOKUBU-01: Compound Transfer-Encoding (gzip, chunked) where HTTPResponse.chunked is False.
        raw_compound_te = (
            b"HTTP/1.1 200 OK\r\n"
            b"Transfer-Encoding: gzip, chunked\r\n"
            b"\r\n"
            b"4\r\nabcd"
        )
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value = _real_http_response(raw_compound_te)
            with self.assertRaisesRegex(ValueError, "Unsupported or compound Transfer-Encoding"):
                fetch_official_bytes(URL)

        # Conflicting Transfer-Encoding and Content-Length together must be rejected.
        raw_conflicting = (
            b"HTTP/1.1 200 OK\r\n"
            b"Transfer-Encoding: chunked\r\n"
            b"Content-Length: 4\r\n"
            b"\r\n"
            b"4\r\nabcd\r\n0\r\n\r\n"
        )
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value = _real_http_response(raw_conflicting)
            with self.assertRaisesRegex(ValueError, "Conflicting framing"):
                fetch_official_bytes(URL)

    def test_real_http_response_handles_valid_and_truncated_chunked_framing(self):
        raw_valid_chunked = (
            b"HTTP/1.1 200 OK\r\n"
            b"Transfer-Encoding: chunked\r\n"
            b"\r\n"
            b"2\r\nab\r\n2\r\ncd\r\n0\r\n\r\n"
        )
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value = _real_http_response(raw_valid_chunked)
            self.assertEqual(fetch_official_bytes(URL), b"abcd")

        raw_truncated_chunked = (
            b"HTTP/1.1 200 OK\r\n"
            b"Transfer-Encoding: chunked\r\n"
            b"\r\n"
            b"4\r\nab"
        )
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value = _real_http_response(raw_truncated_chunked)
            with self.assertRaisesRegex(ValueError, "Incomplete official source response"):
                fetch_official_bytes(URL)

    def test_chunked_header_with_non_chunked_response_object_rejected(self):
        response = _mock_response([b"4\r\nab"], {"Transfer-Encoding": "chunked"}, chunked=False)
        with patch("other_station_safety.urllib.request.build_opener") as make_opener:
            make_opener.return_value.open.return_value.__enter__.return_value = response
            with self.assertRaisesRegex(ValueError, "not decoding chunked framing"):
                fetch_official_bytes(URL)

    def test_discover_does_not_write_manifest_on_incomplete_download(self):
        landing = "https://tenki.city.hitachi.lg.jp/obs/contents/921"
        station = {"source": {"landing_page": landing}}
        with tempfile.TemporaryDirectory() as work, patch.object(
            discover, "REPOSITORY_ROOT", Path(work)
        ), patch.object(
            discover, "fetch", side_effect=ValueError("Official source size mismatch")
        ):
            with self.assertRaisesRegex(ValueError, "size mismatch"):
                discover.write_manifest("hokubu", station, 2025, [("temperature", URL)], "2026-01-23")
            self.assertFalse((Path(work) / "metadata/sources/hokubu-2025.yaml").exists())

    def test_landing_page_rejected_before_fetch_or_write(self):
        station = {"source": {"landing_page": "https://example.com/"}}
        with tempfile.TemporaryDirectory() as work, patch.object(
            discover, "REPOSITORY_ROOT", Path(work)
        ), patch.object(discover, "fetch") as fetch:
            with self.assertRaisesRegex(ValueError, "official HTTPS"):
                discover.write_manifest("test", station, 2013, [("precipitation", URL)], None)
            fetch.assert_not_called()
            self.assertFalse((Path(work) / "metadata").exists())

    def test_unrelated_year_link_does_not_block_selected_year(self):
        landing = "https://tenki.city.hitachi.lg.jp/obs/contents/921"
        html = b'<a name="test"></a><table><tr><td>year</td><td>' + "降水量".encode() + (
            b'</td></tr><tr><td>2012</td><td><a href="/storage/uploads/files/a.xls">a</a></td></tr>'
            b'<tr><td>2011</td><td><a href="http://example.com/old.xls">b</a></td></tr>'
            b'<tr><td>2010</td><td><a href="https://[malformed">c</a></td></tr></table>'
        )
        years, updated = discover.parse_listing(html, landing, "test")
        station = {"source": {"landing_page": landing}}
        with tempfile.TemporaryDirectory() as work, patch.object(
            discover, "REPOSITORY_ROOT", Path(work)
        ), patch.object(discover, "fetch", return_value=b"sample") as fetch:
            path = discover.write_manifest("test", station, 2012, years[2012], updated)
            self.assertEqual(yaml.safe_load(path.read_text())["files"][0]["url"], URL)
            fetch.assert_called_once_with(URL)
            for year in (2011, 2010):
                with self.assertRaises(ValueError):
                    discover.write_manifest("test", station, year, years[year], updated)
            fetch.assert_called_once_with(URL)

    def test_import_rejects_repository_scripts_as_source_directory(self):
        manifest = {"files": [{"element": "precipitation", "url": URL, "sha256": "0" * 64}]}
        with tempfile.TemporaryDirectory() as work, patch.object(
            importer, "REPOSITORY_ROOT", Path(work)
        ), patch.object(importer, "download_verified_source") as download:
            with self.assertRaises(ValueError):
                importer.prepare_source_files(manifest, Path(work) / "scripts", True)
            self.assertFalse((Path(work) / "scripts").exists())
            download.assert_not_called()

    def check_rejected_manifest(self, source_collection, files, error):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            path = root / "metadata/sources/test-2013.yaml"
            path.parent.mkdir(parents=True)
            path.write_text(yaml.safe_dump({"source_collection": source_collection, "files": files}))
            args = argparse.Namespace(station="test", year=2013, month=None,
                                      source_directory=root / "build/source-test-2013",
                                      download_missing=True)
            with patch.object(verifier, "REPOSITORY_ROOT", root), patch.object(
                verifier, "parse_arguments", return_value=args
            ), patch.object(verifier, "download_verified_source") as download:
                with self.assertRaisesRegex(ValueError, error):
                    verifier.main()
                download.assert_not_called()
                self.assertFalse((root / "build").exists())

    def test_verifier_rejects_manifest_identity_mismatch(self):
        for collection in ({"station_id": "other", "year": 2013},
                           {"station_id": "test", "year": 2012}):
            self.check_rejected_manifest(collection, [], "station/year mismatch")

    def test_verifier_rejects_unknown_or_duplicate_elements(self):
        collection = {"station_id": "test", "year": 2013}
        file = {"element": "precipitation", "url": URL, "sha256": "0" * 64}
        for files in ([dict(file, element="../escape")],
                      [file, dict(file, url=URL.replace("a.xls", "b.xls"))]):
            self.check_rejected_manifest(collection, files, "Unknown or duplicate")

    def test_web_generator_rejects_symlinked_output(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            source = root / "data/test/2013/01.yaml"
            source.parent.mkdir(parents=True)
            source.write_text("value: 1")
            protected = root / "scripts/config"
            protected.parent.mkdir()
            protected.write_text("unchanged")
            destination = root / "docs/data/test/2013/01.json"
            destination.parent.mkdir(parents=True)
            destination.symlink_to(protected)
            with patch.object(web, "REPOSITORY_ROOT", root):
                with self.assertRaises(ValueError):
                    web.generate_month_json("test", source)
            self.assertEqual(protected.read_text(), "unchanged")

    def test_cross_station_helpers_guard_direct_calls(self):
        with tempfile.TemporaryDirectory() as work, tempfile.TemporaryDirectory() as other:
            root = Path(work)
            outside = Path(other) / "sample.yaml"
            outside.write_text("value: 1")
            with self.assertRaises(ValueError):
                cross.load_yaml(root, outside)
            for target in ("scripts/config.yaml", "data/test/2013/01.yaml",
                           "metadata/unrelated.yaml"):
                with self.subTest(target=target), self.assertRaises(ValueError):
                    cross.write_yaml(root, root / target, {"value": 1})
                self.assertFalse((root / target).exists())
            cross.write_yaml(root, root / cross.REGISTER, {"findings": []})
            self.assertEqual(cross.load_yaml(root, root / cross.REGISTER), {"findings": []})


if __name__ == "__main__":
    unittest.main()
