#!/usr/bin/env python3
"""その他の観測所共通処理の安全装置テスト（AUD-01a・AUD-02〜04）。

実行: python3 -m unittest discover -s tests -v
依存: requirements.txt（PyYAML、xlrd）
"""

from __future__ import annotations

import importlib.util
import hashlib
import sys
import tempfile
from types import SimpleNamespace
import unittest
import unittest.mock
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
verifier = load_module("verify_other_station_year")

STATION = {
    "station": {"id": "test-station", "name_ja": "試験観測所"},
    "source": {
        "landing_page": "https://tenki.city.hitachi.lg.jp/obs",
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
                            ("wind_speed", "https://tenki.city.hitachi.lg.jp/same.xls"),
                            ("wind_direction", "https://tenki.city.hitachi.lg.jp/same.xls"),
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
                    "url": "https://tenki.city.hitachi.lg.jp/same.xls",
                    "sha256": "0" * 64,
                },
                {
                    "element": "wind_direction",
                    "url": "https://tenki.city.hitachi.lg.jp/same.xls",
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
        contents = {"https://tenki.city.hitachi.lg.jp/a.xls": b"original"}
        original_fetch = discover.fetch
        discover.fetch = lambda url: contents[url]
        try:
            with tempfile.TemporaryDirectory() as directory:
                discover.REPOSITORY_ROOT = Path(directory)
                manifest_path = discover.write_manifest(
                    "test-station",
                    STATION,
                    2025,
                    [("temperature", "https://tenki.city.hitachi.lg.jp/a.xls")],
                    None,
                )
                original_text = manifest_path.read_text(encoding="utf-8")

                contents["https://tenki.city.hitachi.lg.jp/a.xls"] = b"replaced"
                with self.assertRaises(SystemExit):
                    discover.write_manifest(
                        "test-station",
                        STATION,
                        2025,
                        [("temperature", "https://tenki.city.hitachi.lg.jp/a.xls")],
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

    def test_multiple_changes_on_same_day_keep_all_records(self) -> None:
        """AUD-02a: 同日複数回の変更でも履歴が上書き・衝突しない。"""

        contents = {"https://tenki.city.hitachi.lg.jp/a.xls": b"original"}
        original_fetch = discover.fetch
        discover.fetch = lambda url: contents[url]
        try:
            with tempfile.TemporaryDirectory() as directory:
                discover.REPOSITORY_ROOT = Path(directory)
                entries = [("temperature", "https://tenki.city.hitachi.lg.jp/a.xls")]
                manifest_path = discover.write_manifest(
                    "test-station", STATION, 2025, entries, None
                )
                original_text = manifest_path.read_text(encoding="utf-8")

                for replaced in (b"replaced-1", b"replaced-2"):
                    contents["https://tenki.city.hitachi.lg.jp/a.xls"] = replaced
                    with self.assertRaises(SystemExit):
                        discover.write_manifest(
                            "test-station", STATION, 2025, entries, None
                        )
                # 同じ変更の再検知では履歴を重複して作らない。
                with self.assertRaises(SystemExit):
                    discover.write_manifest(
                        "test-station", STATION, 2025, entries, None
                    )

                self.assertEqual(
                    manifest_path.read_text(encoding="utf-8"), original_text
                )
                records = sorted(
                    (Path(directory) / "metadata" / "sources").glob(
                        "*.source-change-*.yaml"
                    )
                )
                self.assertEqual(len(records), 2)
                detections = [
                    yaml.safe_load(path.read_text(encoding="utf-8"))[
                        "source_change_detection"
                    ]
                    for path in records
                ]
                # 検知日は同じでも、内容ハッシュで識別され両方残る。
                self.assertEqual(
                    len({d["detected_date"] for d in detections}), 1
                )
                self.assertEqual(
                    len({d["record_id"] for d in detections}), 2
                )
                self.assertEqual(
                    len(
                        {
                            d["detected_files"][0]["sha256"]
                            for d in detections
                        }
                    ),
                    2,
                )
                for path, detection in zip(records, detections, strict=True):
                    self.assertIn(detection["detected_date"], path.name)
                    self.assertIn(detection["record_id"][:12], path.name)
        finally:
            discover.fetch = original_fetch
            discover.REPOSITORY_ROOT = REPOSITORY_ROOT

    def test_unchanged_content_keeps_manifest(self) -> None:
        original_fetch = discover.fetch
        discover.fetch = lambda url: b"same"
        try:
            with tempfile.TemporaryDirectory() as directory:
                discover.REPOSITORY_ROOT = Path(directory)
                entries = [("temperature", "https://tenki.city.hitachi.lg.jp/a.xls")]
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


class AnnualUnlabeledRowTest(unittest.TestCase):
    """AUD-01a: 行見出しのない条件式の行を落とさず採録する。"""

    def test_unlabeled_condition_row_is_kept_with_provenance(self) -> None:
        rows: list[list] = [
            ["試験", "最高気温（℃）", "", "", "", "", "", "", 2025.0, "年", "", "", ""],
            ["月"] + [""] * 12,
            [""] + [str(month) for month in range(1, 13)],
            [" 日"] + [""] * 12,
        ]
        for day in range(1, 32):
            rows.append([float(day)] + [float(day)] * 12)
        rows.append(["月平均"] + [10.0] * 12)
        rows.append(["条件１"] + [str(month) for month in range(1, 13)])
        condition_row_index = len(rows)
        rows.append([""] + ["<0"] * 12)
        rows.append([""] + [""] * 12)

        class FakeSheet:
            name = "最高気温"
            nrows = len(rows)
            ncols = 13

            @staticmethod
            def cell_value(row: int, column: int):
                return rows[row][column]

        record = importer.extract_annual_sheet(
            FakeSheet(), "temperature", 2025, "試験"
        )
        summary_rows = record["summary_rows"]
        self.assertEqual(
            [row["label_ja"] for row in summary_rows],
            ["月平均", "条件１", None],
        )
        unlabeled = summary_rows[-1]
        self.assertEqual(unlabeled["source_row"], condition_row_index + 1)
        self.assertEqual(unlabeled["preceding_label_ja"], "条件１")
        self.assertEqual(
            unlabeled["values_by_month"],
            {month: "<0" for month in range(1, 13)},
        )
        self.assertEqual(
            unlabeled["raw_values_by_month"],
            {month: "<0" for month in range(1, 13)},
        )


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


class MergedAnnualTitleTest(unittest.TestCase):
    """年次シート題字が1セルに統合された年（2014〜2024年）を受理する。"""

    def test_merged_title_keeps_raw(self) -> None:
        rows = [
            ["試験\u3000平均気温(℃)"] + [""] * 7 + [2024.0, "年", "", "", ""],
            ["月"] + [""] * 12,
            [""] + [str(month) for month in range(1, 13)],
            ["日"] + [1.0] * 12,
            ["月平均"] + [2.0] * 12,
        ]

        class FakeSheet:
            name = "平均気温"
            nrows = len(rows)
            ncols = 13

            @staticmethod
            def cell_value(row: int, column: int):
                return rows[row][column]

        record = importer.extract_annual_sheet(
            FakeSheet(), "temperature", 2024, "試験"
        )
        self.assertEqual(record["sheet_title_ja"], "平均気温(℃)")
        self.assertEqual(
            record["sheet_title_raw_ja"], "試験\u3000平均気温(℃)"
        )




class PrecipitationClassLabelTest(unittest.TestCase):
    """AUD-07-01: 降水量階級別日数の欠落・重複・未知行を検出する。"""

    BASE = [
        "月合計",
        "日降水量0.5mm以上",
        "日降水量1.0mm以上",
        "日降水量10mm以上",
        "日降水量30mm以上",
    ]

    def test_complete_labels_accepted_both_lowest_variants(self) -> None:
        result = importer.validate_precipitation_class_labels(self.BASE)
        self.assertEqual(result["日降水量0.5mm以上"], "at_least_0_5mm_days")
        variant = [
            "日降水量0.0mm以上" if label == "日降水量0.5mm以上" else label
            for label in self.BASE
        ]
        result = importer.validate_precipitation_class_labels(variant)
        self.assertEqual(result["日降水量0.0mm以上"], "at_least_0mm_days")

    def test_missing_class_row_rejected(self) -> None:
        for missing in self.BASE[1:]:
            labels = [label for label in self.BASE if label != missing]
            with self.assertRaises(ValueError, msg=missing):
                importer.validate_precipitation_class_labels(labels)

    def test_duplicate_and_unknown_and_both_lowest_rejected(self) -> None:
        with self.assertRaises(ValueError):
            importer.validate_precipitation_class_labels(
                [*self.BASE, "日降水量10mm以上"]
            )
        with self.assertRaises(ValueError):
            importer.validate_precipitation_class_labels(
                [*self.BASE, "日降水量50mm以上"]
            )
        with self.assertRaises(ValueError):
            importer.validate_precipitation_class_labels(
                [*self.BASE, "日降水量0.0mm以上"]
            )


class DuplicateDayExceptionTest(unittest.TestCase):
    """AUD-07-02: 既知の誤記だけを許容し、未知の不一致は停止する。"""

    def extraction(self):
        return importer.MonthExtraction(
            source_element="precipitation", element_id="precipitation_mm"
        )

    def test_known_exception_2014_to_2019_noted(self) -> None:
        for year in range(2014, 2020):
            extraction = self.extraction()
            importer.check_duplicate_day(
                extraction, year=year, month=7,
                source_element="precipitation", column=29, day=16,
                duplicate=15, station_id="juo-community-center",
            )
            self.assertEqual(len(extraction.notes), 1)
            self.assertIn("2014〜2019年", extraction.notes[0])

    def test_known_exception_2013_noted(self) -> None:
        # 2013年試行採録（2026-12-27）で原Excelに同じ誤記を確認した。
        extraction = self.extraction()
        importer.check_duplicate_day(
            extraction, year=2013, month=7,
            source_element="precipitation", column=29, day=16,
            duplicate=15, station_id="juo-community-center",
        )
        self.assertEqual(len(extraction.notes), 1)
        self.assertIn("2013〜2019年", extraction.notes[0])

    def test_known_exception_is_scoped_to_station_id(self) -> None:
        # 未登録観測所・station_id未指定・北部2017年（範囲外）には既知例外を誤適用しない。
        for other_station, test_year in (("hokubu", 2017), ("motoyama", 2015), (None, 2015)):
            with self.subTest(station_id=other_station, year=test_year), self.assertRaises(ValueError):
                importer.check_duplicate_day(
                    self.extraction(), year=test_year, month=7,
                    source_element="precipitation", column=29, day=16,
                    duplicate=15, station_id=other_station,
                )
            checker = verifier.Checker()
            verifier.check_duplicate_day(
                checker, year=test_year, month=7,
                source_element="precipitation", column=29, day=16,
                duplicate=15, station_id=other_station,
            )
            self.assertEqual(len(checker.mismatches), 1)
        checker_juo = verifier.Checker()
        verifier.check_duplicate_day(
            checker_juo, year=2015, month=7,
            source_element="precipitation", column=29, day=16,
            duplicate=15, station_id="juo-community-center",
        )
        self.assertEqual(len(checker_juo.mismatches), 0)

    def test_blank_precipitation_duplicate_is_normal(self) -> None:
        extraction = self.extraction()
        importer.check_duplicate_day(
            extraction, year=2024, month=2,
            source_element="precipitation", column=29, day=1,
            duplicate=None,
        )
        self.assertEqual(extraction.notes, [])

    def test_versioned_duplicate_day_keeps_both_cells(self) -> None:
        # 原セルが一致する場合に限り、承認済みの出典版の疑義を保持する。
        from unittest.mock import Mock
        sheet = Mock()
        sheet.name = "７月"
        sheet.cell_value.side_effect = lambda row, col: {0: 16.0, 29: 15.0}[col]
        finding = {"source_date": "2012-07-16", "source_sheet": "７月",
                   "source_cell": "AD19", "primary_day_cell": "A19",
                   "primary_day_raw": 16.0, "duplicate_day_raw": 15.0}
        extraction = self.extraction()
        extraction.approved_structure_findings = [finding]
        arguments = dict(year=2012, month=7, source_element="precipitation",
                         column=29, day=16, duplicate=15, source_sheet=sheet)
        importer.check_duplicate_day(extraction, **arguments, source_row=18)
        self.assertEqual(extraction.source_structure_findings, [finding])
        with self.assertRaises(ValueError):
            importer.check_duplicate_day(extraction, **arguments, source_row=19)
        sheet.name = "7月"
        with self.assertRaises(ValueError):
            importer.check_duplicate_day(extraction, **arguments, source_row=18)

    def test_unknown_mismatch_rejected(self) -> None:
        cases = [
            # 既知例外の範囲外の年・月・列・値。
            (2012, 7, "precipitation", 29, 16, 15),
            (2020, 7, "precipitation", 29, 16, 15),
            (2019, 8, "precipitation", 29, 16, 15),
            (2019, 7, "precipitation", 26, 16, 15),
            (2019, 7, "precipitation", 29, 16, 14),
            (2019, 7, "humidity", 28, 16, 15),
            (2019, 7, "humidity", 28, 16, None),
        ]
        for year, month, element, column, day, duplicate in cases:
            with self.assertRaises(ValueError, msg=str(cases)):
                importer.check_duplicate_day(
                    self.extraction(), year=year, month=month,
                    source_element=element, column=column, day=day,
                    duplicate=duplicate,
                )


class SourceStructureVerificationTest(unittest.TestCase):
    """AUD-11-03: 原セル・出典版・記録に異常があれば例外を認めない。"""

    def setUp(self):
        from unittest.mock import Mock
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.source = Path(self.directory.name) / "precipitation.xls"
        self.source.write_bytes(b"fixture")
        digest = hashlib.sha256(self.source.read_bytes()).hexdigest()
        self.sheet = Mock()
        self.sheet.name = "７月"
        self.sheet.cell_value.side_effect = lambda row, col: {0: 16.0, 29: 15.0}[col]
        self.finding = {
            "id": f"juo-community-center-2008-07-duplicate-day-{digest[:12]}",
            "source_element": "precipitation", "source_date": "2008-07-16",
            "source_sheet": "７月", "source_cell": "AD19", "primary_day_cell": "A19",
            "primary_day_raw": 16.0, "duplicate_day_raw": 15.0,
            "source_sha256": digest, "quality_flag": "source_duplicate_day_inconsistent",
            "status": "suspected_source_inconsistency",
            "reason_ja": "原資料の両日付欄が不一致",
            "detected_at": "2026-12-27T11:32:46+09:00",
        }

    def check(self, approved, recorded):
        checker = verifier.Checker()
        accepted = verifier.verify_source_structure_findings(
            checker, "juo-community-center", 2008, 7, self.sheet, 3,
            approved, recorded, self.source,
        )
        return checker, accepted

    def assert_rejected(self, approved, recorded):
        checker, accepted = self.check(approved, recorded)
        self.assertFalse(accepted)
        self.assertTrue(checker.mismatches)

    def test_valid_finding(self):
        checker, accepted = self.check([self.finding], [self.finding])
        self.assertTrue(accepted)
        self.assertEqual(checker.mismatches, [])

    def test_sha_mismatch_rejected(self):
        self.finding["source_sha256"] = "0" * 64
        self.assert_rejected([self.finding], [self.finding])

    def test_missing_finding_rejected(self):
        self.assert_rejected([], [])

    def test_duplicate_finding_rejected(self):
        self.assert_rejected([self.finding, self.finding], [self.finding, self.finding])

    def test_missing_canonical_finding_rejected(self):
        self.assert_rejected([self.finding], [])

    def test_malformed_metadata_rejected(self):
        for key, value in (("reason_ja", " "), ("reason_ja", 123), ("detected_at", "2026-12-27")):
            with self.subTest(key=key, value=value):
                modified = dict(self.finding, **{key: value})
                self.assert_rejected([modified], [modified])

    def test_different_canonical_reason_rejected(self):
        self.assert_rejected([self.finding], [dict(self.finding, reason_ja="変更")])

    def test_raw_cell_mismatch_rejected(self):
        self.sheet.cell_value.side_effect = lambda row, col: {0: 16.0, 29: 14.0}[col]
        self.assert_rejected([self.finding], [self.finding])


class WindDirectionBlankTotalTest(unittest.TestCase):
    """AUD-07-03: 風向頻度合計欄の空欄にsource_blankを付与する。"""

    def test_blank_total_count_flagged(self) -> None:
        # 風向頻度表: 見出し行 + 29日分 + 合計行 + 出現率行。
        rows: list[list] = []
        header = [""] * 31
        header[1] = "北"
        for offset, japanese in enumerate(importer.WIND_DIRECTION_CODES):
            header[1 + offset] = japanese
        header[18] = "最多風向"
        rows.append(header)
        for day in range(1, 30):
            row = [0.0] * 31
            row[0] = float(day)
            row[1] = 24.0
            row[18] = "北"
            row[30] = 24.0
            rows.append(row)
        rows[29][30] = ""  # 29日の合計欄が空欄
        total = [0.0] * 31
        total[0] = "合計"
        total[1] = 696.0
        total[18] = "北"
        total[30] = ""
        rows.append(total)
        rate = [0.0] * 31
        rate[1] = 100.0
        rows.append(rate)
        # header_row+32/+33 に合わせるため空行で調整する。
        while len(rows) < 34:
            rows.insert(30, [""] * 31)

        class FakeSheet:
            name = "2月"
            nrows = len(rows)
            ncols = 31

            @staticmethod
            def cell_value(row: int, column: int):
                return rows[row][column]

        extraction = importer.MonthExtraction(
            source_element="wind_direction", element_id="wind_direction"
        )
        extraction.hourly = {
            (day, hour): importer.SourceCell("N")
            for day in range(1, 30)
            for hour in importer.HOURS
        }
        importer.extract_wind_direction(FakeSheet(), 0, 2024, 2, extraction)
        self.assertIsNone(extraction.daily[28]["wind_direction"]["total_count"])
        self.assertEqual(
            extraction.daily_flags[28]["wind_direction.total_count"],
            "source_blank",
        )
        self.assertIsNone(extraction.monthly["wind_direction"]["total_count"])
        self.assertEqual(
            extraction.monthly_flags["wind_direction.total_count"],
            "source_blank",
        )


class PlaceholderQualityTest(unittest.TestCase):
    """AUD-07-04: 観測開始前の集計値へ品質情報を付与し値は変えない。"""

    STATION_WITH_HISTORY = {
        **STATION,
        "observation_history": [
            {
                "effective_date": "2014-08-27",
                "first_valid_hourly_observation": {
                    "source_date": "2014-08-27",
                    "source_hour": 17,
                    "element_ids": ["temperature_c"],
                    "basis_ja": "試験用",
                },
            }
        ],
    }

    def test_pre_observation_aggregate_flagged_value_kept(self) -> None:
        extraction = importer.MonthExtraction(
            source_element="temperature", element_id="temperature_c"
        )
        for day in range(1, 32):
            for hour in importer.HOURS:
                extraction.hourly[(day, hour)] = importer.SourceCell(
                    None, "source_blank"
                )
            extraction.daily.append({"temperature": {"mean_c": 7.0}})
            extraction.daily_flags.append({})
            extraction.daily_raw.append({})
        extraction.monthly = {"temperature": {"mean_c": 7.0}}
        document = importer.assemble_month_document(
            "test-station", 2014, 1, [extraction],
            self.STATION_WITH_HISTORY,
        )
        self.assertEqual(
            document["daily_summaries"][0]["temperature"]["mean_c"], 7.0
        )
        self.assertEqual(
            document["daily_summaries"][0]["quality_flags"][
                "temperature.mean_c"
            ],
            "suspected_placeholder_pre_observation",
        )
        self.assertEqual(
            document["monthly_summary"]["quality_flags"]["temperature.mean_c"],
            "suspected_placeholder_pre_observation",
        )
        first = document["dataset"]["quality_provenance"][
            "first_valid_hourly_observation"
        ]
        self.assertEqual(first["source_date"], "2014-08-27")
        self.assertEqual(first["source_hour"], 17)


class AnnualDocumentNotesTest(unittest.TestCase):
    """降水量のみの年の年次注記に存在しない項目への言及を付けない。"""

    def test_precipitation_only_notes(self) -> None:
        sheets = [{
            "sheet_name": "年降水量",
            "summary_rows": [
                {"label_ja": "月合計"},
                {"label_ja": "降水量階級別日数"},
                {"label_ja": "1mm以上"},
            ],
        }]
        notes = importer.annual_document_notes(sheets)
        joined = "\n".join(notes)
        self.assertIn("年降水量", joined)
        self.assertIn("not_available_for_period", joined)
        self.assertNotIn("風向別出現頻度", joined)
        self.assertNotIn("平年値", joined)
        self.assertNotIn("条件式", joined)

    def test_full_year_notes_unchanged(self) -> None:
        sheets = [
            {
                "sheet_name": "最高気温",
                "summary_rows": [
                    {"label_ja": "平年値"},
                    {"label_ja": None},
                ],
            },
            {
                "sheet_name": "風向頻度",
                "frequency_rows": [{"label_ja": "北"}],
                "aggregation_method_ja": "月別出現率の単純平均",
            },
        ]
        notes = importer.annual_document_notes(sheets)
        self.assertEqual(len(notes), 5)
        self.assertIn("風向別出現頻度の月別・全年", notes[0])
        self.assertIn("単純平均である", notes[2])
        self.assertIn("平年値の行は原資料で値が空欄", notes[3])




class LocationPeriodResolutionTest(unittest.TestCase):
    def test_resolves_top_level_and_nested_location_periods(self) -> None:
        station_top = {
            "station": {"id": "hokubu"},
            "location_periods": [
                {"id": "hokubu-fire-station", "from": "1983-05", "to": "2026-02-16"},
            ],
        }
        self.assertEqual(importer.resolve_location_period_id(station_top, 2024, 12), "hokubu-fire-station")
        self.assertEqual(verifier.resolve_location_period_id(station_top, 2014, 1), "hokubu-fire-station")

        station_nested = {
            "station": {
                "id": "motoyama",
                "location_periods": [
                    {"id": "akasawa-sanso", "from": "2000-01", "to": "2011-12"},
                    {"id": "campground", "from": "2012-01", "to": "2014-07"},
                    {"id": "junior-high", "from": "2014-08", "to": None},
                ],
            }
        }
        self.assertEqual(importer.resolve_location_period_id(station_nested, 2011, 12), "akasawa-sanso")
        self.assertEqual(importer.resolve_location_period_id(station_nested, 2014, 7), "campground")
        self.assertEqual(importer.resolve_location_period_id(station_nested, 2014, 8), "junior-high")
        self.assertIsNone(importer.resolve_location_period_id({"station": {"id": "juo"}}, 2024, 1))

    def test_rejects_partial_month_overlap_or_out_of_range_location_periods(self) -> None:
        # 2026-02-16 終了のため 2026年2月全体を包含しない（月内移転）→ 拒否
        station_relocated = {
            "location_periods": [
                {"id": "hokubu-fire-station", "from": "1983-05", "to": "2026-02-16"},
            ]
        }
        with self.assertRaises(ValueError):
            importer.resolve_location_period_id(station_relocated, 2026, 2)
        with self.assertRaises(ValueError):
            importer.resolve_location_period_id(station_relocated, 2026, 3)

        # 期間重複 → 拒否
        station_overlap = {
            "location_periods": [
                {"id": "p1", "from": "2010-01", "to": "2015-12"},
                {"id": "p2", "from": "2015-01", "to": "2020-12"},
            ]
        }
        with self.assertRaises(ValueError):
            importer.resolve_location_period_id(station_overlap, 2015, 6)

        # 逆転した期間 → 拒否
        station_reversed = {
            "location_periods": [
                {"id": "bad", "from": "2020-01", "to": "2019-12"},
            ]
        }
        with self.assertRaises(ValueError):
            importer.resolve_location_period_id(station_reversed, 2019, 12)



    def test_rejects_empty_null_false_invalid_and_duplicate_id_location_periods(self) -> None:
        # AUD-HOKUBU-BACKFILL-02 追加修正: 未定義(キー不在)と定義済み異常値([]/{}/None/False)・ID重複を厳密に区別する。
        for bad_val in ([], {}, None, False, True, "hokubu-fire-station", 123):
            for meta in (
                {"station": {"id": "hokubu"}, "location_periods": bad_val},
                {"station": {"id": "hokubu", "location_periods": bad_val}},
            ):
                for mod in (importer, verifier):
                    with self.subTest(bad_val=bad_val, mod=mod.__name__), self.assertRaises(ValueError):
                        mod.resolve_location_period_id(meta, 2024, 1)

        # 期間が重複しない場合でも、同一の location_period id の重複は拒否する。
        dup_id_meta = {
            "station": {"id": "hokubu"},
            "location_periods": [
                {"id": "same-site", "from": "2000-01", "to": "2010-12"},
                {"id": "same-site", "from": "2015-01", "to": "2025-12"},
            ],
        }
        for mod in (importer, verifier):
            with self.subTest(case="duplicate_id_non_overlapping", mod=mod.__name__), self.assertRaisesRegex(
                ValueError, "Duplicate location_period id"
            ):
                mod.resolve_location_period_id(dup_id_meta, 2024, 1)


class MetadataDrivenEquipmentUpdateTest(unittest.TestCase):
    def test_verifier_resolves_observation_start_event_for_any_station(self) -> None:
        station = {
            "station": {"id": "hokubu"},
            "observation_history": [
                {
                    "effective_date": "2014-08-27",
                    "first_valid_hourly_observation": {
                        "source_date": "2014-08-27",
                        "source_hour": 18,
                        "element_ids": ["temperature_c"],
                        "basis_ja": "test",
                    },
                }
            ],
        }
        event = verifier.observation_start_event(station, 2014)
        self.assertIsNotNone(event)
        self.assertEqual(event["first_valid_hourly_observation"]["source_hour"], 18)
        self.assertIsNone(verifier.observation_start_event(station, 2015))




class MonthSheetResolutionAndHokubuDuplicateTests(unittest.TestCase):
    """月シートのシート名解決（2019年湿度11/12月入替対応）と北部2014–2016年重複日例外の回帰テスト。"""

    def _fake_workbook(self, names: list[str]) -> SimpleNamespace:
        sheets = [SimpleNamespace(name=n) for n in names]
        return SimpleNamespace(
            sheets=lambda: sheets,
            sheet_names=lambda: list(names),
        )

    def test_resolve_swapped_nov_dec_sheets(self) -> None:
        wb = self._fake_workbook(
            ["1月", "2月", "3月", "4月", "5月", "6月", "7月", "8月", "9月", "10月", "12月", "11月"]
        )
        for mod in (importer, verifier):
            s11 = mod.resolve_month_sheet(wb, 11, Path("humidity.xls"))
            s12 = mod.resolve_month_sheet(wb, 12, Path("humidity.xls"))
            self.assertEqual(s11.name, "11月")
            self.assertEqual(s12.name, "12月")

    def test_resolve_fullwidth_month_sheet_name(self) -> None:
        wb = self._fake_workbook(["１１月", "１２月"])
        for mod in (importer, verifier):
            self.assertEqual(mod.resolve_month_sheet(wb, 11, Path("temp.xls")).name, "１１月")

    def test_reject_duplicate_or_missing_month_sheet(self) -> None:
        wb_dup = self._fake_workbook(["11月", "１１月"])
        wb_miss = self._fake_workbook(["1月", "2月"])
        for mod in (importer, verifier):
            with self.assertRaises(ValueError):
                mod.resolve_month_sheet(wb_dup, 11, Path("dup.xls"))
            with self.assertRaises(ValueError):
                mod.resolve_month_sheet(wb_miss, 11, Path("miss.xls"))

    def test_hokubu_has_no_hardcoded_duplicate_day_bypass(self) -> None:
        # AUD-HOKUBU-BACKFILL-01: 北部消防署の新規疑義はハードコード例外にせず、出典版別で検証する。
        for year in range(2013, 2021):
            self.assertNotIn(
                ("hokubu", year, 7, "precipitation", 29, 16, 15),
                importer.KNOWN_DUPLICATE_DAY_EXCEPTIONS,
            )
            self.assertNotIn(
                ("hokubu", year, 7, "precipitation", 29, 16, 15),
                verifier.KNOWN_DUPLICATE_DAY_EXCEPTIONS,
            )

    def test_edition_bound_structure_findings_for_hokubu_and_rejections(self) -> None:
        # AUD-HOKUBU-BACKFILL-01: SHA一致・原セル一致・正本一致のみ許容し、異常系はすべて拒否する。
        sha = "a" * 64
        manifest = {"files": [{"element": "precipitation", "sha256": sha}]}
        valid_finding = {
            "id": f"hokubu-2016-07-duplicate-day-{sha[:12]}",
            "source_element": "precipitation",
            "source_date": "2016-07-16",
            "source_sheet": "７月",
            "source_cell": "AD19",
            "primary_day_cell": "A19",
            "primary_day_raw": 16.0,
            "duplicate_day_raw": 15.0,
            "quality_flag": "source_duplicate_day_inconsistent",
            "status": "suspected_source_inconsistency",
            "reason_ja": "原資料の主日付欄と重複日付欄が不一致。",
            "detected_at": "2026-12-27T22:45:00+09:00",
            "source_sha256": sha,
        }
        # 正常受理
        res = importer.validate_approved_structure_findings("hokubu", 2016, manifest, [valid_finding])
        self.assertEqual(res, [valid_finding])

        # SHA不一致・重複・他観測所ID・原セル不一致・理由空・タイムゾーン欠落は拒否
        bad_cases = [
            ("sha_mismatch", [{**valid_finding, "source_sha256": "b" * 64}]),
            ("duplicate", [valid_finding, valid_finding]),
            ("other_station_id", [{**valid_finding, "id": f"juo-community-center-2016-07-duplicate-day-{sha[:12]}"}]),
            ("raw_cell_mismatch", [{**valid_finding, "duplicate_day_raw": 14.0}]),
            ("empty_reason", [{**valid_finding, "reason_ja": "  "}]),
            ("naive_timestamp", [{**valid_finding, "detected_at": "2026-12-27T22:45:00"}]),
        ]
        for label, bad in bad_cases:
            with self.subTest(case=label), self.assertRaises(ValueError):
                importer.validate_approved_structure_findings("hokubu", 2016, manifest, bad)

        # check_duplicate_day でも他観測所IDの finding を流用できない
        sheet = SimpleNamespace(
            name="７月",
            cell_value=lambda r, c: 16.0 if (r, c) == (18, 0) else 15.0,
        )
        juo_finding = {**valid_finding, "id": f"juo-community-center-2016-07-duplicate-day-{sha[:12]}"}
        ext_wrong_station = importer.MonthExtraction(
            source_element="precipitation",
            element_id="precipitation_mm",
            hourly={},
            daily={},
            monthly={},
            station_id="hokubu",
            approved_structure_findings=[juo_finding],
        )
        with self.assertRaises(ValueError):
            importer.check_duplicate_day(
                ext_wrong_station,
                year=2016,
                month=7,
                source_element="precipitation",
                column=29,
                day=16,
                duplicate=15,
                station_id="hokubu",
                source_sheet=sheet,
                source_row=18,
            )

    def test_verify_month_requires_location_period_id_except_legacy_2025(self) -> None:
        # AUD-HOKUBU-BACKFILL-02: 新規採録(2024–2014)の所在地ID欠落・空値・不一致を必ず検出し、既受入2025年のみ互換許容。
        from unittest import mock

        base_doc = {
            "dataset": {"station_id": "hokubu", "year": 2024, "month": 1, "location_period_id": "hokubu-fire-station"},
            "observations": [
                {"source_date": f"2024-01-{d:02d}", "source_hour": h, "values": {}}
                for d in range(1, 32)
                for h in range(1, 25)
            ],
            "daily_summaries": [{} for _ in range(31)],
            "monthly_summary": {},
        }
        station_meta = {
            "station": {"id": "hokubu"},
            "source": {"workbook_title_fragment_ja": "北部"},
            "location_periods": [{"id": "hokubu-fire-station", "from": "1983-05", "to": "2026-02-16"}],
        }

        def run_with(doc: dict, year: int, meta: dict = station_meta) -> verifier.Checker:
            checker = verifier.Checker()
            yaml_text = yaml.safe_dump(doc, allow_unicode=True)
            fake_path = mock.MagicMock()
            fake_path.read_text.return_value = yaml_text
            with unittest.mock.patch.object(verifier, "checked_path", return_value=fake_path), unittest.mock.patch.object(
                verifier, "load_station_metadata", return_value=meta
            ):
                verifier.verify_month(checker, "hokubu", year, 1, {})
            return checker

        # 正常: 2024年・正しいIDあり
        self.assertEqual(len(run_with(base_doc, 2024).mismatches), 0)

        # 欠落・空値・別ID: 2024年はいずれも不一致
        for label, ds_override in (
            ("missing", {"station_id": "hokubu", "year": 2024, "month": 1}),
            ("empty", {"station_id": "hokubu", "year": 2024, "month": 1, "location_period_id": ""}),
            ("wrong", {"station_id": "hokubu", "year": 2024, "month": 1, "location_period_id": "wrong-id"}),
        ):
            with self.subTest(case=label):
                doc = {**base_doc, "dataset": ds_override}
                self.assertEqual(len(run_with(doc, 2024).mismatches), 1)

        # 既受入2025年の互換規則: 未付与のみ許容、不正値は拒否
        doc_2025_omitted = {
            **base_doc,
            "dataset": {"station_id": "hokubu", "year": 2025, "month": 1},
            "observations": [
                {"source_date": f"2025-01-{d:02d}", "source_hour": h, "values": {}}
                for d in range(1, 32)
                for h in range(1, 25)
            ],
        }
        self.assertEqual(len(run_with(doc_2025_omitted, 2025).mismatches), 0)
        doc_2025_wrong = {
            **doc_2025_omitted,
            "dataset": {"station_id": "hokubu", "year": 2025, "month": 1, "location_period_id": "wrong-id"},
        }
        self.assertEqual(len(run_with(doc_2025_wrong, 2025).mismatches), 1)

        # 定義済みだが異常なメタデータ（範囲外）は停止する
        bad_meta = {
            **station_meta,
            "location_periods": [{"id": "old-only", "from": "1983-05", "to": "2010-12-31"}],
        }
        with self.assertRaises(ValueError):
            run_with(base_doc, 2024, meta=bad_meta)

    def test_verifier_month_sheet_title_validation(self) -> None:
        # AUD-HOKUBU-BACKFILL-04: 検証側の月シート題字照合（年・月・観測所断片・要素名）。
        def make_sheet(name: str, row0: list) -> SimpleNamespace:
            return SimpleNamespace(
                name=name,
                ncols=len(row0),
                cell_value=lambda r, c: row0[c] if r == 0 else "",
            )

        valid = make_sheet("11月", ["北部", "湿度（％）", 2019.0, "年", 11.0, "月"])
        verifier.validate_month_sheet_title(
            valid,
            path=Path("humidity.xls"),
            month=11,
            source_element="humidity",
            year=2019,
            station_title_fragment="北部",
        )

        # 年不一致（11月シートに2020年）、月不一致、観測所断片不一致、要素不一致はすべて拒否
        bad_sheets = [
            ("wrong_year", make_sheet("11月", ["北部", "湿度（％）", 2020.0, "年", 11.0, "月"])),
            ("wrong_month", make_sheet("11月", ["北部", "湿度（％）", 2019.0, "年", 12.0, "月"])),
            ("wrong_station", make_sheet("11月", ["十王", "湿度（％）", 2019.0, "年", 11.0, "月"])),
            ("wrong_element", make_sheet("11月", ["北部", "気温（℃）", 2019.0, "年", 11.0, "月"])),
        ]
        for label, sh in bad_sheets:
            with self.subTest(case=label), self.assertRaises(ValueError):
                verifier.validate_month_sheet_title(
                    sh,
                    path=Path("humidity.xls"),
                    month=11,
                    source_element="humidity",
                    year=2019,
                    station_title_fragment="北部",
                )




class MultiLocationAnnualAndPerElementStartTest(unittest.TestCase):
    """複数地点にまたがる年の年次集計明示・要素別開始日時・index.json反映の回帰テスト。"""

    MULTI_SITE_STATION = {
        "station": {"id": "test-station", "name_ja": "試験観測所"},
        "source": {
            "landing_page": "https://tenki.city.hitachi.lg.jp/obs",
            "section_anchor": "test",
            "workbook_title_fragment_ja": "試験",
        },
        "location_periods": [
            {"id": "site-a", "name_ja": "旧地点A", "from": "2012-01", "to": "2014-07"},
            {"id": "site-b", "name_ja": "新地点B", "from": "2014-08", "to": None},
        ],
    }

    def test_resolve_year_location_periods_single_and_multi(self) -> None:
        for mod in (importer, verifier):
            single = mod.resolve_year_location_periods(self.MULTI_SITE_STATION, 2015)
            self.assertEqual(
                single,
                [{"id": "site-b", "name_ja": "新地点B", "months": list(range(1, 13))}],
            )
            multi = mod.resolve_year_location_periods(self.MULTI_SITE_STATION, 2014)
            self.assertEqual(
                multi,
                [
                    {"id": "site-a", "name_ja": "旧地点A", "months": [1, 2, 3, 4, 5, 6, 7]},
                    {"id": "site-b", "name_ja": "新地点B", "months": [8, 9, 10, 11, 12]},
                ],
            )
            self.assertIsNone(mod.resolve_year_location_periods({"station": {"id": "plain"}}, 2014))

    def test_annual_notes_and_verifier_for_multi_location_year(self) -> None:
        from unittest import mock

        year_periods = importer.resolve_year_location_periods(self.MULTI_SITE_STATION, 2014)
        notes = importer.annual_document_notes([{"sheet_name": "年降水量", "summary_rows": []}], None, year_periods)
        joined = "\n".join(notes)
        self.assertIn("1〜7月：旧地点A", joined)
        self.assertIn("8〜12月：新地点B", joined)
        self.assertIn("恣意的に分割・再計算せず", joined)

        # 検証側: 正常な複数地点年次正本は合格
        valid_doc = {
            "dataset": {
                "station_id": "test-station",
                "spans_multiple_location_periods": True,
                "location_periods": year_periods,
                "year": 2014,
            },
            "annual_sheets": [],
        }

        def run_annual(doc: dict, station_id: str, year: int, meta: dict) -> verifier.Checker:
            checker = verifier.Checker()
            fake_path = mock.MagicMock()
            fake_path.read_text.return_value = yaml.safe_dump(doc, allow_unicode=True)
            with unittest.mock.patch.object(verifier, "checked_path", return_value=fake_path), unittest.mock.patch.object(
                verifier, "load_station_metadata", return_value=meta
            ):
                verifier.verify_annual_workbook_summaries(checker, station_id, year, {})
            return checker

        self.assertEqual(len(run_annual(valid_doc, "test-station", 2014, self.MULTI_SITE_STATION).mismatches), 0)

        # 複数地点年に spans_multiple_location_periods や location_periods が欠落すると不一致
        bad_doc = {"dataset": {"station_id": "test-station", "year": 2014}, "annual_sheets": []}
        self.assertGreaterEqual(
            len(run_annual(bad_doc, "test-station", 2014, self.MULTI_SITE_STATION).mismatches), 2
        )

        # 単一地点年: location_period_id ありは合格、欠落は不一致
        single_ok = {
            "dataset": {"station_id": "test-station", "year": 2015, "location_period_id": "site-b"},
            "annual_sheets": [],
        }
        self.assertEqual(len(run_annual(single_ok, "test-station", 2015, self.MULTI_SITE_STATION).mismatches), 0)
        single_missing = {"dataset": {"station_id": "test-station", "year": 2015}, "annual_sheets": []}
        self.assertEqual(len(run_annual(single_missing, "test-station", 2015, self.MULTI_SITE_STATION).mismatches), 1)

        # 既受入の hokubu 2014〜2025 年次正本は未付与のみ互換許容、誤ったIDは拒否
        hokubu_meta = {
            "station": {"id": "hokubu"},
            "location_periods": [{"id": "hokubu-fire-station", "from": "1983-05", "to": "2026-02-16"}],
        }
        hokubu_legacy = {"dataset": {"station_id": "hokubu", "year": 2024}, "annual_sheets": []}
        self.assertEqual(len(run_annual(hokubu_legacy, "hokubu", 2024, hokubu_meta).mismatches), 0)
        hokubu_wrong = {
            "dataset": {"station_id": "hokubu", "year": 2024, "location_period_id": "wrong"},
            "annual_sheets": [],
        }
        self.assertEqual(len(run_annual(hokubu_wrong, "hokubu", 2024, hokubu_meta).mismatches), 1)

    def test_per_element_first_valid_observation_flags(self) -> None:
        station = {
            **STATION,
            "observation_history": [
                {
                    "effective_date": "2014-08-27",
                    "first_valid_hourly_observation": {
                        "source_date": "2014-09-05",
                        "source_hour": 18,
                        "element_ids": ["temperature_c", "relative_humidity_percent"],
                        "by_element": {
                            "temperature_c": {"source_date": "2014-09-05", "source_hour": 18},
                            "relative_humidity_percent": {"source_date": "2014-09-06", "source_hour": 1},
                        },
                        "basis_ja": "要素別開始テスト",
                    },
                }
            ],
        }
        temp_ext = importer.MonthExtraction(source_element="temperature", element_id="temperature_c")
        hum_ext = importer.MonthExtraction(source_element="humidity", element_id="relative_humidity_percent")
        for day in range(1, 31):
            for hour in importer.HOURS:
                temp_ext.hourly[(day, hour)] = importer.SourceCell(None, "source_blank")
                hum_ext.hourly[(day, hour)] = importer.SourceCell(None, "source_blank")
            temp_ext.daily.append({"temperature": {"mean_c": 20.0}})
            temp_ext.daily_flags.append({})
            temp_ext.daily_raw.append({})
            hum_ext.daily.append({"humidity": {"mean_percent": 7.0 if day <= 5 else 80.0}})
            hum_ext.daily_flags.append({})
            hum_ext.daily_raw.append({})
        temp_ext.monthly = {"temperature": {"mean_c": 20.0}}
        hum_ext.monthly = {"humidity": {"mean_percent": 80.0}}

        doc = importer.assemble_month_document("test-station", 2014, 9, [temp_ext, hum_ext], station)
        # 9月5日: temperature は部分期間、humidity は観測開始前プレースホルダ疑い
        d5_flags = doc["daily_summaries"][4].get("quality_flags", {})
        self.assertEqual(d5_flags.get("temperature.mean_c"), "aggregate_includes_pre_observation_period")
        self.assertEqual(d5_flags.get("humidity.mean_percent"), "suspected_placeholder_pre_observation")
        # 9月6日: humidity は1時欄開始（全24時間対象）のため開始前フラグなし
        d6_flags = doc["daily_summaries"][5].get("quality_flags", {})
        self.assertNotIn("humidity.mean_percent", d6_flags)


    def test_validate_first_valid_hourly_observation_strict_by_element(self) -> None:
        """AUD-MOTOYAMA-01: 取込側・検証側ともに by_element の不正定義と暗黙フォールバックを拒否する。"""
        base_event = {
            "effective_date": "2014-08-27",
            "first_valid_hourly_observation": {
                "source_date": "2014-09-05",
                "source_hour": 18,
                "element_ids": [
                    "temperature_c",
                    "relative_humidity_percent",
                    "wind_speed_m_s",
                    "wind_direction",
                ],
                "by_element": {
                    "temperature_c": {"source_date": "2014-09-05", "source_hour": 18},
                    "wind_direction": {"source_date": "2014-09-05", "source_hour": 18},
                    "relative_humidity_percent": {"source_date": "2014-09-06", "source_hour": 1},
                    "wind_speed_m_s": {"source_date": "2014-09-06", "source_hour": 1},
                },
                "basis_ja": "テスト",
            },
        }
        for mod in (importer, verifier):
            resolved = mod.validate_first_valid_hourly_observation(base_event, 2014)
            self.assertEqual(resolved["temperature_c"], ("2014-09-05", 18))
            self.assertEqual(resolved["relative_humidity_percent"], ("2014-09-06", 1))

            # レガシー形式（by_element 未定義：十王・北部）は互換維持
            legacy = {
                "effective_date": "2014-08-27",
                "first_valid_hourly_observation": {
                    "source_date": "2014-08-27",
                    "source_hour": 17,
                    "element_ids": ["temperature_c", "relative_humidity_percent"],
                    "basis_ja": "レガシー",
                },
            }
            legacy_res = mod.validate_first_valid_hourly_observation(legacy, 2014)
            self.assertEqual(
                legacy_res,
                {
                    "temperature_c": ("2014-08-27", 17),
                    "relative_humidity_percent": ("2014-08-27", 17),
                },
            )

            # 不正型（None, [], {}, False）は拒否
            for bad_by_el in (None, [], {}, False, "2014-09-05"):
                ev = {
                    "effective_date": "2014-08-27",
                    "first_valid_hourly_observation": {
                        **base_event["first_valid_hourly_observation"],
                        "by_element": bad_by_el,
                    },
                }
                with self.assertRaises(ValueError):
                    mod.validate_first_valid_hourly_observation(ev, 2014)

            # 要素欠落（暗黙フォールバック禁止）
            missing_el = dict(base_event["first_valid_hourly_observation"]["by_element"])
            del missing_el["wind_speed_m_s"]
            ev_missing = {
                "effective_date": "2014-08-27",
                "first_valid_hourly_observation": {
                    **base_event["first_valid_hourly_observation"],
                    "by_element": missing_el,
                },
            }
            with self.assertRaises(ValueError):
                mod.validate_first_valid_hourly_observation(ev_missing, 2014)

            # 未知要素・余剰要素の混入を拒否
            extra_el = {
                **base_event["first_valid_hourly_observation"]["by_element"],
                "precipitation_mm": {"source_date": "2014-09-06", "source_hour": 1},
            }
            ev_extra = {
                "effective_date": "2014-08-27",
                "first_valid_hourly_observation": {
                    **base_event["first_valid_hourly_observation"],
                    "by_element": extra_el,
                },
            }
            with self.assertRaises(ValueError):
                mod.validate_first_valid_hourly_observation(ev_extra, 2014)

            # 不正な日付・対象年不一致・不正な時刻（0, 25, bool）を拒否
            for bad_date, bad_hour in (
                ("2014-02-30", 1),
                ("2015-09-06", 1),
                ("2014-09-06", 0),
                ("2014-09-06", 25),
                ("2014-09-06", True),
            ):
                bad_map = {
                    **base_event["first_valid_hourly_observation"]["by_element"],
                    "wind_speed_m_s": {"source_date": bad_date, "source_hour": bad_hour},
                }
                ev_bad_dt = {
                    "effective_date": "2014-08-27",
                    "first_valid_hourly_observation": {
                        **base_event["first_valid_hourly_observation"],
                        "by_element": bad_map,
                    },
                }
                with self.assertRaises(ValueError):
                    mod.validate_first_valid_hourly_observation(ev_bad_dt, 2014)

            # 代表 (source_date, source_hour) が by_element の最早と不一致なら拒否
            ev_rep_mismatch = {
                "effective_date": "2014-08-27",
                "first_valid_hourly_observation": {
                    **base_event["first_valid_hourly_observation"],
                    "source_date": "2014-09-05",
                    "source_hour": 17,
                },
            }
            with self.assertRaises(ValueError):
                mod.validate_first_valid_hourly_observation(ev_rep_mismatch, 2014)

    def test_verify_month_and_annual_detect_by_element_and_quality_flag_errors(self) -> None:
        """AUD-MOTOYAMA-01: 検証側が quality_provenance.by_element と要素別品質フラグ欠落・誤付与を検出する。"""
        import copy
        import yaml

        # 本山2014年9月の実正本をベースに異常注入し、検証側が確実に検出することを確認
        month_doc_orig = yaml.safe_load(
            (verifier.REPOSITORY_ROOT / "data/motoyama/2014/09.yaml").read_text(encoding="utf-8")
        )
        annual_doc_orig = yaml.safe_load(
            (verifier.REPOSITORY_ROOT / "data/motoyama/2014/annual-workbook-summaries.yaml").read_text(encoding="utf-8")
        )

        def run_month_doc(doc: dict) -> verifier.Checker:
            checker = verifier.Checker()
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_root = Path(tmpdir)
                target = tmp_root / "data" / "motoyama" / "2014" / "09.yaml"
                target.parent.mkdir(parents=True)
                target.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
                orig_load_meta = verifier.load_station_metadata
                real_meta = orig_load_meta("motoyama")
                with unittest.mock.patch.object(verifier, "REPOSITORY_ROOT", tmp_root), unittest.mock.patch.object(
                    verifier, "load_station_metadata", return_value=real_meta
                ):
                    verifier.verify_month(checker, "motoyama", 2014, 9, {})
            return checker

        def run_annual_doc(doc: dict) -> verifier.Checker:
            checker = verifier.Checker()
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_root = Path(tmpdir)
                target = tmp_root / "data" / "motoyama" / "2014" / "annual-workbook-summaries.yaml"
                target.parent.mkdir(parents=True)
                target.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
                orig_load_meta = verifier.load_station_metadata
                real_meta = orig_load_meta("motoyama")
                with unittest.mock.patch.object(verifier, "REPOSITORY_ROOT", tmp_root), unittest.mock.patch.object(
                    verifier, "load_station_metadata", return_value=real_meta
                ):
                    verifier.verify_annual_workbook_summaries(checker, "motoyama", 2014, {})
            return checker

        # 正常系
        self.assertEqual(len(run_month_doc(month_doc_orig).mismatches), 0)
        self.assertEqual(len(run_annual_doc(annual_doc_orig).mismatches), 0)

        # 1) quality_provenance.by_element の欠落・改ざんを検出
        bad_by_el = copy.deepcopy(month_doc_orig)
        del bad_by_el["dataset"]["quality_provenance"]["first_valid_hourly_observation"]["by_element"]
        self.assertGreater(len(run_month_doc(bad_by_el).mismatches), 0)

        # 2) 9月5日（気温は部分期間、湿度は開始前プレースホルダ）の品質フラグ誤りを検出
        bad_d5 = copy.deepcopy(month_doc_orig)
        bad_d5["daily_summaries"][4]["quality_flags"]["humidity.mean_percent"] = (
            "aggregate_includes_pre_observation_period"
        )
        self.assertGreater(len(run_month_doc(bad_d5).mismatches), 0)

        # 3) 9月6日（湿度1時開始でフラグなし）への誤付与を検出
        bad_d6 = copy.deepcopy(month_doc_orig)
        bad_d6["daily_summaries"][5]["quality_flags"] = {
            "humidity.mean_percent": "aggregate_includes_pre_observation_period"
        }
        self.assertGreater(len(run_month_doc(bad_d6).mismatches), 0)

        # 4) 月別集計の suspected_placeholder_monthly_paths（wind.mean_speed_m_s）欠落を検出
        bad_monthly = copy.deepcopy(month_doc_orig)
        bad_monthly["monthly_summary"]["quality_flags"]["wind.mean_speed_m_s"] = (
            "aggregate_includes_pre_observation_period"
        )
        self.assertGreater(len(run_month_doc(bad_monthly).mismatches), 0)

        # 5) 年次シートの daily_values / summary_rows / frequency_rows 品質フラグ欠落を検出
        bad_ann_daily = copy.deepcopy(annual_doc_orig)
        for sheet in bad_ann_daily["annual_sheets"]:
            if sheet["element_id"] == "relative_humidity_percent":
                for entry in sheet["daily_values"]:
                    if entry["date"] == "2014-09-05":
                        entry.pop("quality_flag", None)
        self.assertGreater(len(run_annual_doc(bad_ann_daily).mismatches), 0)

        bad_ann_freq = copy.deepcopy(annual_doc_orig)
        for sheet in bad_ann_freq["annual_sheets"]:
            if sheet["source_element"] == "wind_direction":
                sheet["frequency_rows"][0].pop("annual_quality_flag", None)
        self.assertGreater(len(run_annual_doc(bad_ann_freq).mismatches), 0)

    def test_verify_annual_and_month_reject_contradictory_location_metadata(self) -> None:
        """AUD-MOTOYAMA-02: 単一地点年・複数地点年・未定義観測所の所在地メタデータ矛盾とnullを拒否する。"""
        import yaml

        motoyama_meta = {
            "station": {"id": "motoyama"},
            "location_periods": [
                {"id": "campground", "name_ja": "キャンプ場", "from": "2012-01", "to": "2014-07"},
                {"id": "school", "name_ja": "旧中学校", "from": "2014-08", "to": None},
            ],
        }
        no_loc_meta = {"station": {"id": "juo-community-center"}}
        hokubu_meta = {
            "station": {"id": "hokubu"},
            "location_periods": [{"id": "hokubu-fire-station", "from": "1983-05", "to": "2026-02-16"}],
        }

        def run_annual(doc: dict, station_id: str, year: int, meta: dict) -> verifier.Checker:
            checker = verifier.Checker()
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_root = Path(tmpdir)
                target = tmp_root / "data" / station_id / str(year) / "annual-workbook-summaries.yaml"
                target.parent.mkdir(parents=True)
                target.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
                with unittest.mock.patch.object(verifier, "REPOSITORY_ROOT", tmp_root), unittest.mock.patch.object(
                    verifier, "load_station_metadata", return_value=meta
                ):
                    verifier.verify_annual_workbook_summaries(checker, station_id, year, {})
            return checker

        # 単一地点年（2025年）に location_periods を併記したら拒否
        single_with_periods = {
            "dataset": {
                "station_id": "motoyama",
                "location_period_id": "school",
                "location_periods": [{"id": "school", "name_ja": "旧中学校", "months": list(range(1, 13))}],
                "year": 2025,
            },
            "annual_sheets": [],
        }
        self.assertGreater(len(run_annual(single_with_periods, "motoyama", 2025, motoyama_meta).mismatches), 0)

        # 単一地点年に spans_multiple_location_periods: False や None を置いたら拒否
        for bad_val in (False, None):
            single_with_spans = {
                "dataset": {
                    "station_id": "motoyama",
                    "location_period_id": "school",
                    "spans_multiple_location_periods": bad_val,
                    "year": 2025,
                },
                "annual_sheets": [],
            }
            self.assertGreater(len(run_annual(single_with_spans, "motoyama", 2025, motoyama_meta).mismatches), 0)

        # 複数地点年（2014年）に location_period_id: None を置いたら拒否
        multi_with_null_id = {
            "dataset": {
                "station_id": "motoyama",
                "location_period_id": None,
                "spans_multiple_location_periods": True,
                "location_periods": [
                    {"id": "campground", "name_ja": "キャンプ場", "months": [1, 2, 3, 4, 5, 6, 7]},
                    {"id": "school", "name_ja": "旧中学校", "months": [8, 9, 10, 11, 12]},
                ],
                "year": 2014,
            },
            "annual_sheets": [],
        }
        self.assertGreater(len(run_annual(multi_with_null_id, "motoyama", 2014, motoyama_meta).mismatches), 0)

        # 所在地履歴未定義の観測所で null キーを置いたら拒否
        for key in ("location_period_id", "spans_multiple_location_periods", "location_periods"):
            no_loc_null = {
                "dataset": {"station_id": "juo-community-center", key: None, "year": 2025},
                "annual_sheets": [],
            }
            self.assertGreater(len(run_annual(no_loc_null, "juo-community-center", 2025, no_loc_meta).mismatches), 0)

        # 北部既受入年次はキー未存在のみ許容、location_period_id: None は拒否
        hokubu_null = {
            "dataset": {"station_id": "hokubu", "location_period_id": None, "year": 2024},
            "annual_sheets": [],
        }
        self.assertGreater(len(run_annual(hokubu_null, "hokubu", 2024, hokubu_meta).mismatches), 0)

    def test_generate_web_data_location_period_name_ja(self) -> None:
        """AUD-MOTOYAMA-03: generate_web_data が観測所メタデータから日本語地点名を解決する。"""
        import generate_web_data as gwd

        names = gwd.load_location_period_names("motoyama")
        self.assertEqual(names.get("motoyama-shizen-no-mura-campground"), "もとやま自然の村キャンプ場")
        self.assertEqual(names.get("former-motoyama-junior-high-school-site"), "旧本山中学校敷地")

        july_fields = gwd.extract_location_index_fields(
            {"dataset": {"location_period_id": "motoyama-shizen-no-mura-campground"}},
            names,
        )
        self.assertEqual(
            july_fields,
            {
                "location_period_id": "motoyama-shizen-no-mura-campground",
                "location_period_name_ja": "もとやま自然の村キャンプ場",
            },
        )
        annual_fields = gwd.extract_location_index_fields(
            {
                "dataset": {
                    "spans_multiple_location_periods": True,
                    "location_periods": [
                        {"id": "motoyama-shizen-no-mura-campground", "name_ja": "もとやま自然の村キャンプ場", "months": [1, 2, 3, 4, 5, 6, 7]},
                        {"id": "former-motoyama-junior-high-school-site", "name_ja": "旧本山中学校敷地", "months": [8, 9, 10, 11, 12]},
                    ],
                }
            },
            names,
        )
        self.assertTrue(annual_fields["spans_multiple_location_periods"])
        self.assertNotIn("location_period_id", annual_fields)
        self.assertEqual(gwd.extract_location_index_fields({"dataset": {"year": 2025}}, {}), {})

    def test_verify_annual_wind_direction_frequency_skips_simple_mean_on_missing_dash(self) -> None:
        """欠測月（'-'）を含む風向頻度年次シートで数値変換前に単純平均照合をスキップする。"""
        from unittest import mock
        import verify_other_station_year as vosy

        class FakeSheet:
            def __init__(self, name: str, grid: list[list[object]]) -> None:
                self.name = name
                self._grid = grid
                self.nrows = len(grid)
                self.ncols = len(grid[0])

            def cell_value(self, row: int, col: int) -> object:
                return self._grid[row][col]

        class FakeBook:
            def __init__(self, sheets: list[FakeSheet]) -> None:
                self._sheets = sheets
                self.nsheets = len(sheets)

            def sheets(self) -> list[FakeSheet]:
                return self._sheets

            def sheet_by_index(self, idx: int) -> FakeSheet:
                return self._sheets[idx]

        # 9月（col=9）が全風向 '-'（欠測）の風向頻度シート
        grid = [
            ["試験　風向別出現頻度（％）", "", "", "", "", "", "", "", "", 2014.0, "年", "", "", ""],
            ["月", "", "", "", "", "", "", "", "", "", "", "", "", ""],
            ["", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12", "全年"],
            ["風向", "", "", "", "", "", "", "", "", "", "", "", "", ""],
            ["N", 40.0, 40.0, 40.0, 40.0, 40.0, 40.0, 40.0, 40.0, "-", 40.0, 40.0, 40.0, 40.0],
            ["S", 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, 60.0, "-", 60.0, 60.0, 60.0, 60.0],
        ]
        dummy_months = [FakeSheet(f"{m}月", [[""]]) for m in range(1, 13)]
        fake_book = FakeBook(dummy_months + [FakeSheet("風向頻度", grid)])
        annual_doc = {
            "dataset": {"station_id": "test-station", "year": 2014},
            "annual_sheets": [
                {
                    "source_element": "wind_direction",
                    "sheet_name": "風向頻度",
                    "frequency_rows": [
                        {
                            "direction": "N",
                            "monthly_percent": {m: (None if m == 9 else 40.0) for m in range(1, 13)},
                            "monthly_flags": {9: "source_dash"},
                            "annual_percent": 40.0,
                        },
                        {
                            "direction": "S",
                            "monthly_percent": {m: (None if m == 9 else 60.0) for m in range(1, 13)},
                            "monthly_flags": {9: "source_dash"},
                            "annual_percent": 60.0,
                        },
                    ],
                }
            ],
        }
        station_meta = {"station": {"id": "test-station"}}

        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            annual_path = tmp / "data" / "test-station" / "2014" / "annual-workbook-summaries.yaml"
            annual_path.parent.mkdir(parents=True, exist_ok=True)
            annual_path.write_text(yaml.safe_dump(annual_doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
            station_path = tmp / "metadata" / "stations" / "test-station.yaml"
            station_path.parent.mkdir(parents=True, exist_ok=True)
            station_path.write_text(yaml.safe_dump(station_meta, allow_unicode=True, sort_keys=False), encoding="utf-8")
            dummy_xls = tmp / "wind_direction.xls"
            dummy_xls.write_bytes(b"")

            checker = vosy.Checker()
            with mock.patch.object(vosy, "REPOSITORY_ROOT", tmp),                  mock.patch.object(vosy.xlrd, "open_workbook", return_value=fake_book):
                vosy.verify_annual_workbook_summaries(
                    checker, "test-station", 2014, {"wind_direction": dummy_xls}
                )
            self.assertEqual(checker.mismatches, [])
            self.assertGreater(checker.checked, 0)


class ApprovedSourceHeaderInconsistencyTest(unittest.TestCase):
    """オーナー承認済みの原資料題字誤記に対する汎用取込・検証・拒否ガードを検証する。"""

    def _make_manifest(self, element: str, sha: str, findings: list[dict]) -> dict:
        return {
            "schema_version": "0.2.0",
            "source_collection": {"id": "test-2024", "station_id": "test-st", "year": 2024},
            "files": [{"element": element, "url": "https://tenki.city.hitachi.lg.jp/x.xls", "sha256": sha}],
            "source_structure_findings": findings,
        }

    def _make_annual_title_finding(self, sha: str, **overrides) -> dict:
        base = {
            "id": f"test-st-2024-annual-title-{sha[:12]}",
            "source_element": "precipitation",
            "sheet_scope": "annual",
            "source_sheet": "年降水量",
            "source_cell": "A1",
            "raw_value": "別観測所\u3000降水量(mm)",
            "expected_value": "試験",
            "quality_flag": "source_annual_sheet_station_title_inconsistent",
            "status": "owner_approved_source_header_inconsistency",
            "approval_status": "owner_approved",
            "approved_by": "オーナー",
            "approved_on": "2026-12-28",
            "reason_ja": "月別12シートと年次シートの日別値全件一致を確認済み。",
            "detected_at": "2026-12-28T13:45:00+09:00",
            "source_sha256": sha,
        }
        base.update(overrides)
        return base

    def _make_header_year_finding(self, sha: str, scope: str = "monthly", **overrides) -> dict:
        base = {
            "id": f"test-st-2017-header-year-{sha[:12]}-{scope}",
            "source_element": "wind_speed",
            "sheet_scope": scope,
            "source_sheet": "１月" if scope == "monthly" else "平均風速",
            "source_cell": "Z1" if scope == "monthly" else "I1",
            "raw_value": 2016.0,
            "expected_value": 2017.0,
            "quality_flag": "source_header_year_inconsistent",
            "status": "owner_approved_source_header_inconsistency",
            "approval_status": "owner_approved",
            "approved_by": "オーナー",
            "approved_on": "2026-12-28",
            "reason_ja": "2月29日空欄および月別・年次整合を確認済み。",
            "detected_at": "2026-12-28T13:45:00+09:00",
            "source_sha256": sha,
        }
        if scope == "monthly":
            base["source_month"] = 1
        base.update(overrides)
        return base

    def test_validate_approved_header_findings_accepts_valid_and_rejects_unapproved_or_mismatched(self) -> None:
        import import_other_station_year as iosy
        sha = "a" * 64
        valid_title = self._make_annual_title_finding(sha)
        manifest = self._make_manifest("precipitation", sha, [valid_title])
        res = iosy.validate_approved_structure_findings(
            "test-st", 2024, manifest, [valid_title], station_title_fragment="試験"
        )
        self.assertEqual(res, [valid_title])

        # 未承認（approval_status != owner_approved）は拒否
        unapproved = self._make_annual_title_finding(sha, approval_status="pending")
        with self.assertRaises(ValueError):
            iosy.validate_approved_structure_findings(
                "test-st", 2024, self._make_manifest("precipitation", sha, [unapproved]),
                [unapproved], station_title_fragment="試験",
            )

        # 出典版変更（SHA-256不一致）は拒否
        wrong_sha = self._make_annual_title_finding("b" * 64)
        with self.assertRaises(ValueError):
            iosy.validate_approved_structure_findings(
                "test-st", 2024, self._make_manifest("precipitation", sha, [wrong_sha]),
                [wrong_sha], station_title_fragment="試験",
            )

        # expected_value不一致は拒否
        wrong_exp = self._make_annual_title_finding(sha, expected_value="誤観測所")
        with self.assertRaises(ValueError):
            iosy.validate_approved_structure_findings(
                "test-st", 2024, self._make_manifest("precipitation", sha, [wrong_exp]),
                [wrong_exp], station_title_fragment="試験",
            )

    def test_import_and_verify_annual_station_title_and_header_year_guards(self) -> None:
        import import_other_station_year as iosy
        import verify_other_station_year as vosy

        class FakeSheet:
            def __init__(self, name: str, grid: list[list[object]]) -> None:
                self.name = name
                self._grid = grid
                self.nrows = len(grid)
                self.ncols = len(grid[0])

            def cell_value(self, row: int, col: int) -> object:
                return self._grid[row][col]

        sha = "c" * 64
        # 1. 年次シート観測所名誤記（承認済みで受理・原表記保全、未承認/原表記不一致/SHA不一致で拒否）
        ann_grid = [
            ["別観測所\u3000降水量(mm)", "", "", "", "", "", "", "", 2024.0, "年", "", "", ""],
            ["月", "", "", "", "", "", "", "", "", "", "", "", ""],
            ["", "1", "2", "3", "4", "5", "6", "7", "8", "9", "10", "11", "12"],
            ["日", "", "", "", "", "", "", "", "", "", "", "", ""],
            ["降水量階級別日数", "", "", "", "", "", "", "", "", "", "", "", ""],
            ["1mm以上", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            ["10mm以上", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
            ["30mm以上", 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0, 0.0],
        ]
        ann_sheet = FakeSheet("年降水量", ann_grid)

        # 未承認では必ず停止
        with self.assertRaises(ValueError):
            iosy.extract_annual_sheet(ann_sheet, "precipitation", 2024, "試験")

        # 承認済みでは受理し原表記を保持
        finding = self._make_annual_title_finding(sha)
        matched: list[dict] = []
        rec = iosy.extract_annual_sheet(
            ann_sheet, "precipitation", 2024, "試験",
            approved_structure_findings=[finding],
            source_sha256=sha,
            matched_header_findings=matched,
        )
        self.assertEqual(rec["sheet_title_raw_ja"], "別観測所\u3000降水量(mm)")
        self.assertEqual(rec["sheet_title_ja"], "降水量(mm)")
        self.assertEqual(matched, [finding])

        # SHA不一致または原表記不一致は停止
        with self.assertRaises(ValueError):
            iosy.extract_annual_sheet(
                ann_sheet, "precipitation", 2024, "試験",
                approved_structure_findings=[finding],
                source_sha256="d" * 64,
            )
        wrong_raw = self._make_annual_title_finding(sha, raw_value="別の文字列")
        with self.assertRaises(ValueError):
            iosy.extract_annual_sheet(
                ann_sheet, "precipitation", 2024, "試験",
                approved_structure_findings=[wrong_raw],
                source_sha256=sha,
            )

        # 2. 月次シート題字年誤記の検証側ガード（承認済みで受理、未承認・SHA不一致・原表記不一致で拒否）
        row0 = ["試験", "風速"] + [""] * 23 + [2016.0, "年", 1.0, "月"]
        m_sheet = FakeSheet("１月", [row0])
        yr_finding = self._make_header_year_finding(sha, scope="monthly")

        # 未承認は拒否
        with self.assertRaises(ValueError):
            vosy.validate_month_sheet_title(
                m_sheet, path=Path("wind_speed.xls"), month=1,
                source_element="wind_speed", year=2017, station_title_fragment="試験",
            )
        # 承認済みは受理
        v_matched: list[dict] = []
        vosy.validate_month_sheet_title(
            m_sheet, path=Path("wind_speed.xls"), month=1,
            source_element="wind_speed", year=2017, station_title_fragment="試験",
            approved_structure_findings=[yr_finding],
            actual_sha256=sha,
            matched_header_findings=v_matched,
        )
        self.assertEqual(v_matched, [yr_finding])
        # SHA不一致は拒否
        with self.assertRaises(ValueError):
            vosy.validate_month_sheet_title(
                m_sheet, path=Path("wind_speed.xls"), month=1,
                source_element="wind_speed", year=2017, station_title_fragment="試験",
                approved_structure_findings=[yr_finding],
                actual_sha256="e" * 64,
            )
        # セル座標不一致（AA1など）は拒否
        wrong_cell = self._make_header_year_finding(sha, scope="monthly", source_cell="AA1")
        with self.assertRaises(ValueError):
            vosy.validate_month_sheet_title(
                m_sheet, path=Path("wind_speed.xls"), month=1,
                source_element="wind_speed", year=2017, station_title_fragment="試験",
                approved_structure_findings=[wrong_cell],
                actual_sha256=sha,
            )


    def test_verify_fail_closed_on_unknown_invalid_or_onesided_structure_findings(self) -> None:
        """AUD-NANBU-01: 未知・不正・片側のみの source_structure_findings を月次・年次・マニフェスト全件で拒否する。"""
        import copy
        from unittest import mock
        import verify_other_station_year as vosy

        month_doc_orig = yaml.safe_load(
            (vosy.REPOSITORY_ROOT / "data/nanbu/2024/01.yaml").read_text(encoding="utf-8")
        )
        annual_doc_orig = yaml.safe_load(
            (vosy.REPOSITORY_ROOT / "data/nanbu/2024/annual-workbook-summaries.yaml").read_text(encoding="utf-8")
        )
        manifest_orig = yaml.safe_load(
            (vosy.REPOSITORY_ROOT / "metadata/sources/nanbu-2024.yaml").read_text(encoding="utf-8")
        )
        real_meta = vosy.load_station_metadata("nanbu")
        precip_sha = next(
            e["sha256"] for e in manifest_orig["files"] if e["element"] == "precipitation"
        )

        synthetic_unknown = {
            "id": "synthetic-unknown-finding",
            "quality_flag": "unknown_structure_finding",
            "source_element": "precipitation",
            "source_month": 1,
            "sheet_scope": "monthly",
            "source_sheet": "１月",
            "source_cell": "A1",
            "raw_value": "南部",
            "approval_status": "pending",
        }

        def run_month(doc: dict, manifest: dict) -> vosy.Checker:
            checker = vosy.Checker()
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp = Path(tmpdir)
                m_path = tmp / "data" / "nanbu" / "2024" / "01.yaml"
                m_path.parent.mkdir(parents=True)
                m_path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
                mf_path = tmp / "metadata" / "sources" / "nanbu-2024.yaml"
                mf_path.parent.mkdir(parents=True)
                mf_path.write_text(yaml.safe_dump(manifest, allow_unicode=True, sort_keys=False), encoding="utf-8")
                with mock.patch.object(vosy, "REPOSITORY_ROOT", tmp), mock.patch.object(
                    vosy, "load_station_metadata", return_value=real_meta
                ):
                    vosy.verify_month(checker, "nanbu", 2024, 1, {})
            return checker

        def run_annual(doc: dict, manifest: dict) -> vosy.Checker:
            checker = vosy.Checker()
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp = Path(tmpdir)
                a_path = tmp / "data" / "nanbu" / "2024" / "annual-workbook-summaries.yaml"
                a_path.parent.mkdir(parents=True)
                a_path.write_text(yaml.safe_dump(doc, allow_unicode=True, sort_keys=False), encoding="utf-8")
                mf_path = tmp / "metadata" / "sources" / "nanbu-2024.yaml"
                mf_path.parent.mkdir(parents=True)
                mf_path.write_text(yaml.safe_dump(manifest, allow_unicode=True, sort_keys=False), encoding="utf-8")
                with mock.patch.object(vosy, "REPOSITORY_ROOT", tmp), mock.patch.object(
                    vosy, "load_station_metadata", return_value=real_meta
                ):
                    vosy.verify_annual_workbook_summaries(checker, "nanbu", 2024, {})
            return checker

        # 0. 無変更の正常系は不一致0
        self.assertEqual(run_month(month_doc_orig, manifest_orig).mismatches, [])
        self.assertEqual(run_annual(annual_doc_orig, manifest_orig).mismatches, [])

        # 1. 未知疑義を月正本のみへ挿入 → 拒否
        bad_month = copy.deepcopy(month_doc_orig)
        bad_month["source_structure_findings"] = [synthetic_unknown]
        self.assertGreater(len(run_month(bad_month, manifest_orig).mismatches), 0)

        # 2. 未知疑義をマニフェストのみへ挿入 → 月次・年次とも拒否
        bad_manifest = copy.deepcopy(manifest_orig)
        bad_manifest["source_structure_findings"].append(synthetic_unknown)
        self.assertGreater(len(run_month(month_doc_orig, bad_manifest).mismatches), 0)
        self.assertGreater(len(run_annual(annual_doc_orig, bad_manifest).mismatches), 0)

        # 3. 未知疑義を年次正本のみへ挿入 → 拒否
        bad_annual = copy.deepcopy(annual_doc_orig)
        bad_annual["source_structure_findings"].append(synthetic_unknown)
        self.assertGreater(len(run_annual(bad_annual, manifest_orig).mismatches), 0)

        # 4. 型不正（list以外・dict以外）を拒否
        for bad_container in (None, "bad", {"id": "x"}, ["not-a-dict"]):
            m_bad_type = copy.deepcopy(month_doc_orig)
            m_bad_type["source_structure_findings"] = bad_container
            self.assertGreater(len(run_month(m_bad_type, manifest_orig).mismatches), 0)

            mf_bad_type = copy.deepcopy(manifest_orig)
            mf_bad_type["source_structure_findings"] = bad_container
            self.assertGreater(len(run_month(month_doc_orig, mf_bad_type).mismatches), 0)
            self.assertGreater(len(run_annual(annual_doc_orig, mf_bad_type).mismatches), 0)

        # 5. 重複ID・未承認・必須キー欠落・不正scope/月/座標・SHA不一致を拒否
        valid_month_header = self._make_header_year_finding(
            precip_sha,
            scope="monthly",
            source_element="precipitation",
            expected_value=2024.0,
            raw_value=2023.0,
        )
        # 5a. 重複ID
        dup_id_mf = copy.deepcopy(manifest_orig)
        dup_id_mf["source_structure_findings"].extend([valid_month_header, copy.deepcopy(valid_month_header)])
        self.assertGreater(len(run_month(month_doc_orig, dup_id_mf).mismatches), 0)

        # 5b. 未承認・不正座標・不正scope・不正月・SHA不一致・必須キー欠落
        for overrides in (
            {"approval_status": "pending"},
            {"source_cell": "A2"},
            {"source_cell": "INVALID"},
            {"sheet_scope": "weekly"},
            {"source_month": 13},
            {"source_month": True},
            {"source_sha256": "0" * 64},
            {"approved_by": ""},
        ):
            bad_item = copy.deepcopy(valid_month_header)
            bad_item.update(overrides)
            mf_case = copy.deepcopy(manifest_orig)
            mf_case["source_structure_findings"].append(bad_item)
            self.assertGreater(len(run_month(month_doc_orig, mf_case).mismatches), 0)

        missing_key_item = copy.deepcopy(valid_month_header)
        del missing_key_item["reason_ja"]
        mf_missing = copy.deepcopy(manifest_orig)
        mf_missing["source_structure_findings"].append(missing_key_item)
        self.assertGreater(len(run_month(month_doc_orig, mf_missing).mismatches), 0)

        # 6. 片側のみの記録（マニフェストのみ／正本のみ）を拒否
        # 6a. 有効な月次題字疑義が月正本のみにある
        m_only = copy.deepcopy(month_doc_orig)
        m_only["source_structure_findings"] = [valid_month_header]
        self.assertGreater(len(run_month(m_only, manifest_orig).mismatches), 0)

        # 6b. 有効な月次題字疑義がマニフェストのみにある
        mf_only = copy.deepcopy(manifest_orig)
        mf_only["source_structure_findings"].append(valid_month_header)
        self.assertGreater(len(run_month(month_doc_orig, mf_only).mismatches), 0)

        # 6c. 年次題字疑義が年次正本から欠落（マニフェストのみにある）
        ann_missing = copy.deepcopy(annual_doc_orig)
        ann_missing["source_structure_findings"] = []
        self.assertGreater(len(run_annual(ann_missing, manifest_orig).mismatches), 0)

        # 6d. 年次題字疑義が年次正本のみにある（マニフェストから欠落）
        mf_ann_missing = copy.deepcopy(manifest_orig)
        mf_ann_missing["source_structure_findings"] = []
        self.assertGreater(len(run_annual(annual_doc_orig, mf_ann_missing).mismatches), 0)

        # 7. scope誤配置（年次疑義を月正本へ、月次疑義を年次正本へ）を拒否
        m_with_annual = copy.deepcopy(month_doc_orig)
        m_with_annual["source_structure_findings"] = copy.deepcopy(annual_doc_orig["source_structure_findings"])
        self.assertGreater(len(run_month(m_with_annual, manifest_orig).mismatches), 0)

        ann_with_monthly = copy.deepcopy(annual_doc_orig)
        ann_with_monthly["source_structure_findings"].append(valid_month_header)
        self.assertGreater(len(run_annual(ann_with_monthly, manifest_orig).mismatches), 0)


if __name__ == "__main__":
    unittest.main()
