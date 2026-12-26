#!/usr/bin/env python3
"""その他の観測所共通処理の安全装置テスト（AUD-02〜04）。

実行: python3 -m unittest discover -s tests -v
依存: requirements.txt（PyYAML、xlrd）
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPOSITORY_ROOT / "scripts"))


def load_module(name: str):
    path = REPOSITORY_ROOT / "scripts" / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


discover = load_module("discover_other_station_sources")
importer = load_module("import_other_station_year")

STATION = {
    "station": {"id": "test-station", "name_ja": "試験観測所"},
    "source": {
        "landing_page": "https://example.invalid/obs",
        "section_anchor": "test",
        "workbook_title_fragment_ja": "試験",
    },
}


class DuplicateUrlTest(unittest.TestCase):
    """AUD-03: 風速・風向が同一URLを指す場合は取得前に停止する。"""

    def test_discover_rejects_duplicate_url_before_fetch(self) -> None:
        fetched: list[str] = []
        original_fetch = discover.fetch
        discover.fetch = lambda url: fetched.append(url) or b"dummy"
        try:
            with tempfile.TemporaryDirectory() as directory:
                discover.REPOSITORY_ROOT = Path(directory)
                with self.assertRaises(SystemExit):
                    discover.write_manifest(
                        "test-station",
                        STATION,
                        2018,
                        [
                            ("wind_speed", "https://example.invalid/same.xls"),
                            ("wind_direction", "https://example.invalid/same.xls"),
                        ],
                        None,
                    )
        finally:
            discover.fetch = original_fetch
            discover.REPOSITORY_ROOT = REPOSITORY_ROOT
        self.assertEqual(fetched, [])

    def test_import_rejects_duplicate_url_in_manifest(self) -> None:
        manifest = {
            "files": [
                {
                    "element": "wind_speed",
                    "url": "https://example.invalid/same.xls",
                    "sha256": "0" * 64,
                },
                {
                    "element": "wind_direction",
                    "url": "https://example.invalid/same.xls",
                    "sha256": "0" * 64,
                },
            ]
        }
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(ValueError):
                importer.prepare_source_files(
                    manifest, Path(directory), download_missing=False
                )


class SourceChangeDetectionTest(unittest.TestCase):
    """AUD-02: 同一URLの内容差し替えでマニフェストを上書きしない。"""

    def test_changed_content_stops_and_records_provenance(self) -> None:
        contents = {"https://example.invalid/a.xls": b"original"}
        original_fetch = discover.fetch
        discover.fetch = lambda url: contents[url]
        try:
            with tempfile.TemporaryDirectory() as directory:
                discover.REPOSITORY_ROOT = Path(directory)
                manifest_path = discover.write_manifest(
                    "test-station",
                    STATION,
                    2025,
                    [("temperature", "https://example.invalid/a.xls")],
                    None,
                )
                original_text = manifest_path.read_text(encoding="utf-8")

                contents["https://example.invalid/a.xls"] = b"replaced"
                with self.assertRaises(SystemExit):
                    discover.write_manifest(
                        "test-station",
                        STATION,
                        2025,
                        [("temperature", "https://example.invalid/a.xls")],
                        None,
                    )

                # 既存マニフェストは上書きされていない。
                self.assertEqual(
                    manifest_path.read_text(encoding="utf-8"), original_text
                )
                # 変更前後の来歴が別ファイルに残る。
                records = list(
                    (Path(directory) / "metadata" / "sources").glob(
                        "*.source-change-*.yaml"
                    )
                )
                self.assertEqual(len(records), 1)
                record = yaml.safe_load(records[0].read_text(encoding="utf-8"))
                detection = record["source_change_detection"]
                self.assertNotEqual(
                    detection["previous_files"][0]["sha256"],
                    detection["detected_files"][0]["sha256"],
                )
        finally:
            discover.fetch = original_fetch
            discover.REPOSITORY_ROOT = REPOSITORY_ROOT

    def test_unchanged_content_keeps_manifest(self) -> None:
        original_fetch = discover.fetch
        discover.fetch = lambda url: b"same"
        try:
            with tempfile.TemporaryDirectory() as directory:
                discover.REPOSITORY_ROOT = Path(directory)
                entries = [("temperature", "https://example.invalid/a.xls")]
                first = discover.write_manifest(
                    "test-station", STATION, 2025, entries, None
                ).read_text(encoding="utf-8")
                second = discover.write_manifest(
                    "test-station", STATION, 2025, entries, None
                ).read_text(encoding="utf-8")
                self.assertEqual(first, second)
        finally:
            discover.fetch = original_fetch
            discover.REPOSITORY_ROOT = REPOSITORY_ROOT


class ElementAvailabilityTest(unittest.TestCase):
    """AUD-04: 提供要素に応じて提供対象外を動的に記録する。"""

    def test_precipitation_only_year(self) -> None:
        extraction = importer.MonthExtraction(
            source_element="precipitation", element_id="precipitation_mm"
        )
        for day in range(1, 32):
            for hour in importer.HOURS:
                extraction.hourly[(day, hour)] = importer.SourceCell(0.0)
        extraction.daily = [{} for _ in range(31)]
        extraction.daily_flags = [{} for _ in range(31)]
        extraction.daily_raw = [{} for _ in range(31)]

        document = importer.assemble_month_document(
            "test-station", 2010, 1, [extraction]
        )
        availability = document["dataset"]["element_availability"]
        for element_id in [
            "temperature_c",
            "relative_humidity_percent",
            "wind_speed_m_s",
            "wind_direction",
            "station_pressure_hpa",
            "sea_level_pressure_hpa",
            "global_solar_radiation_mj_m2",
            "sunshine_duration_h",
            "dew_point_temperature_c",
            "weather_code",
        ]:
            self.assertEqual(
                availability[element_id],
                {"status": "not_available_for_period"},
                element_id,
            )
        self.assertNotIn("precipitation_mm", availability)
        self.assertEqual(
            list(document["dataset"]["observation_schedules"]),
            ["precipitation_mm"],
        )


if __name__ == "__main__":
    unittest.main()
