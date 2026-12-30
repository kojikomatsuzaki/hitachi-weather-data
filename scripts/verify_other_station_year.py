#!/usr/bin/env python3
"""その他の観測所の正本YAMLを原Excelと独立に照合する。

取込スクリプトの抽出処理を再利用せず、原Excelのセル位置から直接
期待値を組み立ててYAMLと比較する。時刻別・日別・月別の全採録セルと、
年次集計シートの正本（annual-workbook-summaries.yaml）の全採録セルが
対象であり、不一致が1件でもあれば終了コード1で報告する。
"""

from __future__ import annotations

import argparse
import calendar
import re
import hashlib
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path
from typing import Any

import xlrd
if __package__:
    from .source_yaml import load_yaml_text
else:
    from source_yaml import load_yaml_text
from other_station_legacy_findings import LEGACY_FINDING_FLAGS, FOOTER_FLAG, DUPLICATE_FLAG, ANNUAL_BLANK_FLAG, WIND_HEADING_FLAG, SOURCE_DASH_CATEGORY, match_legacy_findings, validate_legacy_finding
from other_station_legacy_layout import UNNAMED_STATION_FLAG, validate_listing_attribution, match_listing_attribution
from other_station_legacy_layout import legacy_monthly_identity, legacy_annual_identity, temperature_minimum_columns, wind_speed_columns, legacy_annual_precipitation_no_classes

from other_station_safety import checked_path, checked_write_path, validate_station_id, validate_year, validate_official_url, download_verified_source


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DIRECTIONS = {
    "北": "N", "北北東": "NNE", "北東": "NE", "東北東": "ENE",
    "東": "E", "東南東": "ESE", "南東": "SE", "南南東": "SSE",
    "南": "S", "南南西": "SSW", "南西": "SW", "西南西": "WSW",
    "西": "W", "西北西": "WNW", "北西": "NW", "北北西": "NNW",
    "静穏": "CALM",
}
DIRECTION_ORDER = list(DIRECTIONS.values())
# 日の重複欄の既知の誤記（AUD-07-02）。取込側と独立に同じ例外だけを
# 許容し、それ以外の不一致は検証不一致として報告する。
KNOWN_DUPLICATE_DAY_EXCEPTIONS = {
    ("juo-community-center", year, 7, "precipitation", 29, 16, 15)
    for year in range(2013, 2020)
}
# 既受入の北部消防署2025年正本のみ dataset.location_period_id 未付与を互換許容する（既存データ不変）。
LEGACY_LOCATION_PERIOD_ID_OPTIONAL = frozenset({("hokubu", 2025)})
# 既受入の北部消防署2014〜2025年年次集計正本のみ dataset.location_period_id 未付与を互換許容する（既存データ不変）。
LEGACY_ANNUAL_LOCATION_PERIOD_ID_OPTIONAL = frozenset(
    {("hokubu", year) for year in range(2014, 2026)}
)
ELEMENT_TITLE_FRAGMENTS = {
    "temperature": "気温",
    "humidity": "湿度",
    "precipitation": "降水量",
    "wind_speed": "風速",
    "wind_direction": "風向",
}
PRECIPITATION_CLASS_LABELS = {
    "日降水量0.0mm以上": "at_least_0mm_days",
    "日降水量0.5mm以上": "at_least_0_5mm_days",
    "日降水量1.0mm以上": "at_least_1mm_days",
    "日降水量10mm以上": "at_least_10mm_days",
    "日降水量30mm以上": "at_least_30mm_days",
}
ELEMENT_IDS = {
    "temperature": "temperature_c",
    "humidity": "relative_humidity_percent",
    "precipitation": "precipitation_mm",
    "wind_speed": "wind_speed_m_s",
    "wind_direction": "wind_direction",
}
AGGREGATE_ROOTS = {
    "temperature_c": "temperature",
    "relative_humidity_percent": "humidity",
    "precipitation_mm": "precipitation",
    "wind_speed_m_s": "wind",
    "wind_direction": "wind_direction",
}
SUSPECTED_PLACEHOLDER_FLAG = "suspected_placeholder_pre_observation"
PARTIAL_PERIOD_FLAG = "aggregate_includes_pre_observation_period"


class Checker:
    def __init__(self) -> None:
        self.checked = 0
        self.mismatches: list[str] = []

    def expect(self, label: str, actual: Any, expected: Any) -> None:
        self.checked += 1
        if isinstance(actual, float) and isinstance(expected, float):
            equal = actual == expected
        else:
            equal = actual == expected and type(actual) is type(expected) or (
                actual is None and expected is None
            )
        if not equal:
            self.mismatches.append(
                f"{label}: YAML={actual!r} 原資料={expected!r}"
            )

    def expect_close(
        self, label: str, actual: Any, expected: Any, tolerance: float
    ) -> None:
        """再計算値との照合。浮動小数点の丸め差だけを許容する。"""

        self.checked += 1
        if not (
            isinstance(actual, (int, float))
            and isinstance(expected, (int, float))
            and abs(float(actual) - float(expected)) <= tolerance
        ):
            self.mismatches.append(
                f"{label}: YAML={actual!r} 再計算={expected!r}"
            )


def expected_int(value):
    """整数欄。空欄・ハイフンはNone（原資料の空欄を保持）。"""
    if isinstance(value, (int, float)):
        return int(value)
    return None


def expected_numeric(value: Any) -> tuple[Any, str | None, Any]:
    """(値, フラグ, 原表記) を返す。原表記がない場合はNone。"""
    if value == "" or value is None:
        return None, "source_blank", None
    if isinstance(value, str):
        stripped = value.strip()
        if stripped == "":
            return None, "source_whitespace", value
        if stripped == "-":
            return None, "source_dash", value
        if stripped == "***":
            return None, "source_triple_asterisk", value
        if stripped == "欠測":
            return None, "source_missing", value
        return None, "unrecognized_source_value", value
    return float(value), None, None


def expected_direction(value: Any) -> tuple[Any, str | None, Any]:
    if isinstance(value, str) and value.strip() in DIRECTIONS:
        return DIRECTIONS[value.strip()], None, None
    if isinstance(value, (int, float)):
        # 風向欄の数値は風向として解釈せず、原表記付きnullとする。
        return None, "unrecognized_source_value", float(value)
    return expected_numeric(value)


def expected_time(value: Any) -> tuple[Any, str | None, Any]:
    if value == "" or value is None:
        return None, "source_blank", None
    if isinstance(value, str):
        stripped = value.strip()
        if stripped == "-":
            return None, "source_dash", value
        if stripped == "欠測":
            return None, "source_missing", value
        return stripped, None, None
    return float(value), None, None


def check_cell(
    checker: Checker,
    label: str,
    actual_value: Any,
    actual_flag: str | None,
    actual_raw: Any,
    expected: tuple[Any, str | None, Any],
) -> None:
    expected_value, expected_flag, expected_raw = expected
    checker.expect(f"{label} 値", actual_value, expected_value)
    checker.expect(f"{label} フラグ", actual_flag, expected_flag)
    if expected_flag is not None and expected_raw is not None:
        checker.expect(f"{label} 原表記", actual_raw, expected_raw)


def dig(document: dict[str, Any], path: str) -> Any:
    node: Any = document
    for key in path.split("."):
        if not isinstance(node, dict):
            return None
        if key in node:
            node = node[key]
        elif key.isdigit() and int(key) in node:
            node = node[int(key)]
        else:
            return None
    return node


def check_daily_or_monthly(
    checker: Checker,
    label: str,
    container: dict[str, Any],
    path: str,
    expected: tuple[Any, str | None, Any],
) -> None:
    check_cell(
        checker,
        f"{label} {path}",
        dig(container, path),
        dig(container, "flags") .get(path) if isinstance(dig(container, "flags"), dict) else None,
        dig(container, "raw_values").get(path)
        if isinstance(dig(container, "raw_values"), dict)
        else None,
        expected,
    )


def resolve_month_sheet(workbook: xlrd.Book, month: int, path: Path) -> xlrd.sheet.Sheet:
    """正規化シート名（{month}月）で一意に月シートを解決する。"""

    target = f"{month}月"
    matches = [
        sheet
        for sheet in workbook.sheets()
        if unicodedata.normalize("NFKC", sheet.name).strip() == target
    ]
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        raise ValueError(
            f"{path.name}: {target}に対応する月シートが重複しています: "
            f"{[s.name for s in matches]}"
        )
    raise ValueError(
        f"{path.name}: {target}に対応する月シートが見つかりません: "
        f"{workbook.sheet_names()}"
    )


HEADER_INCONSISTENCY_FLAGS = frozenset({
    "source_annual_sheet_station_title_inconsistent",
    "source_header_year_inconsistent",
    UNNAMED_STATION_FLAG,
})
KNOWN_STRUCTURE_FINDING_FLAGS = frozenset({
    "source_duplicate_day_inconsistent",
}) | HEADER_INCONSISTENCY_FLAGS | LEGACY_FINDING_FLAGS
SHA256_HEX_PATTERN = re.compile(r"^[0-9a-f]{64}$")
DUPLICATE_DAY_REQUIRED_KEYS = frozenset({
    "id",
    "source_element",
    "source_date",
    "source_sheet",
    "source_cell",
    "primary_day_cell",
    "primary_day_raw",
    "duplicate_day_raw",
    "source_sha256",
    "quality_flag",
    "status",
    "reason_ja",
    "detected_at",
})
HEADER_FINDING_REQUIRED_KEYS = frozenset({
    "id",
    "source_element",
    "sheet_scope",
    "source_sheet",
    "source_cell",
    "raw_value",
    "expected_value",
    "quality_flag",
    "status",
    "approval_status",
    "approved_by",
    "approved_on",
    "reason_ja",
    "detected_at",
    "source_sha256",
})
A1_CELL_PATTERN = re.compile(r"^([A-Z]+)([1-9][0-9]*)$")


def parse_a1_cell(cell_ref: Any) -> tuple[int, int]:
    """A1表記のセル参照を0始まりの (row, col) へ変換する。不正形式はValueError。"""
    if not isinstance(cell_ref, str):
        raise ValueError(f"セル参照が文字列ではありません: {cell_ref!r}")
    match = A1_CELL_PATTERN.fullmatch(cell_ref.strip())
    if not match:
        raise ValueError(f"セル参照の形式が不正です: {cell_ref!r}")
    col_letters, row_digits = match.groups()
    col = 0
    for ch in col_letters:
        col = col * 26 + (ord(ch) - ord("A") + 1)
    return int(row_digits) - 1, col - 1


def is_valid_owner_approved_header_finding(
    finding: Any,
    *,
    source_element: str,
    sheet_scope: str,
    source_sheet: str,
    quality_flag: str,
    actual_sha256: str,
    sheet: Any,
    year: int | None = None,
    source_month: int | None = None,
    station_title_fragment: str | None = None,
) -> bool:
    """検証側で独立に、承認済み題字誤記の条件・SHA-256・原セル・原表記を検証する。"""
    if not isinstance(finding, dict):
        return False
    if finding.get("quality_flag") != quality_flag:
        return False
    if finding.get("status") != "owner_approved_source_header_inconsistency":
        return False
    if finding.get("approval_status") != "owner_approved":
        return False
    if not isinstance(finding.get("id"), str) or not finding["id"].strip():
        return False
    if not isinstance(finding.get("approved_by"), str) or not finding["approved_by"].strip():
        return False
    if not isinstance(finding.get("reason_ja"), str) or not finding["reason_ja"].strip():
        return False
    try:
        date.fromisoformat(str(finding.get("approved_on", "")))
        parsed_dt = datetime.fromisoformat(str(finding.get("detected_at", "")))
        if parsed_dt.utcoffset() is None:
            return False
    except ValueError:
        return False
    if finding.get("source_element") != source_element:
        return False
    if finding.get("sheet_scope") != sheet_scope:
        return False
    if finding.get("source_sheet") != source_sheet:
        return False
    if finding.get("source_sha256") != actual_sha256:
        return False
    if sheet_scope == "monthly":
        if finding.get("source_month") != source_month:
            return False
    else:
        if finding.get("source_month") is not None:
            return False
    try:
        row, col = parse_a1_cell(finding.get("source_cell"))
    except ValueError:
        return False
    if row != 0 or col >= sheet.ncols:
        return False
    if quality_flag == "source_annual_sheet_station_title_inconsistent":
        if finding.get("source_cell") != "A1":
            return False
        if station_title_fragment is not None and finding.get("expected_value") != station_title_fragment:
            return False
    else:
        exp_val = finding.get("expected_value")
        if year is not None and (not isinstance(exp_val, (int, float)) or float(exp_val) != float(year)):
            return False
    actual_raw = sheet.cell_value(row, col)
    expected_raw = finding.get("raw_value")
    if isinstance(expected_raw, (int, float)) and isinstance(actual_raw, (int, float)):
        return float(actual_raw) == float(expected_raw)
    return actual_raw == expected_raw


def find_verified_header_finding(
    approved: list[dict[str, Any]] | None,
    *,
    source_element: str,
    sheet_scope: str,
    source_sheet: str,
    quality_flag: str,
    actual_sha256: str,
    sheet: Any,
    year: int | None = None,
    source_month: int | None = None,
    station_title_fragment: str | None = None,
) -> dict[str, Any] | None:
    if not approved:
        return None
    matches = [
        f for f in approved
        if is_valid_owner_approved_header_finding(
            f,
            source_element=source_element,
            sheet_scope=sheet_scope,
            source_sheet=source_sheet,
            quality_flag=quality_flag,
            actual_sha256=actual_sha256,
            sheet=sheet,
            year=year,
            source_month=source_month,
            station_title_fragment=station_title_fragment,
        )
    ]
    if len(matches) > 1:
        raise ValueError(
            f"承認済み題字誤記が重複一致しました: {source_element} {source_sheet!r} {quality_flag}"
        )
    return matches[0] if matches else None


def _finding_sort_key(item: Any) -> str:
    if isinstance(item, dict):
        return f"0:{item.get('id', '')}:{item.get('quality_flag', '')}:{item.get('source_cell', '')}"
    return f"1:{item!r}"


def _manifest_sha_map(manifest: Any) -> dict[str, str]:
    if not isinstance(manifest, dict):
        return {}
    files = manifest.get("files")
    if not isinstance(files, list):
        return {}
    result: dict[str, str] = {}
    for entry in files:
        if isinstance(entry, dict) and isinstance(entry.get("element"), str) and isinstance(entry.get("sha256"), str):
            result[entry["element"]] = entry["sha256"]
    return result


def _source_sha_map(source_paths: dict[str, Path]) -> dict[str, str]:
    result: dict[str, str] = {}
    for element, path in source_paths.items():
        if path.is_file():
            result[element] = hashlib.sha256(path.read_bytes()).hexdigest()
    return result


def validate_structure_findings_collection(
    checker: Checker,
    container: Any,
    *,
    label: str,
    year: int,
    target_scope: str,
    month: int | None = None,
    manifest_sha_by_element: dict[str, str] | None = None,
    source_sha_by_element: dict[str, str] | None = None,
    station_title_fragment: str | None = None,
) -> list[dict[str, Any]]:
    """source_structure_findings 全体を種別分割前にfail-closed検証する（AUD-NANBU-01）。"""
    if not isinstance(container, dict) or "source_structure_findings" not in container:
        return []
    raw_findings = container["source_structure_findings"]
    if not isinstance(raw_findings, list):
        checker.expect(
            f"{label} source_structure_findings の型",
            type(raw_findings).__name__,
            "list",
        )
        return []

    seen_ids: set[str] = set()
    seen_targets: set[tuple[Any, ...]] = set()
    valid_findings: list[dict[str, Any]] = []

    for idx, finding in enumerate(raw_findings):
        item_label = f"{label} source_structure_findings[{idx}]"
        if not isinstance(finding, dict):
            checker.expect(f"{item_label} の型", type(finding).__name__, "dict")
            continue

        fid = finding.get("id")
        id_ok = isinstance(fid, str) and bool(fid.strip())
        checker.expect(f"{item_label} id が非空文字列", id_ok, True)
        if id_ok:
            checker.expect(f"{item_label} id 重複なし", fid not in seen_ids, True)
            seen_ids.add(fid)

        qflag = finding.get("quality_flag")
        checker.expect(
            f"{item_label} quality_flag が既知種別",
            qflag in KNOWN_STRUCTURE_FINDING_FLAGS,
            True,
        )
        if qflag not in KNOWN_STRUCTURE_FINDING_FLAGS:
            continue

        source_element = finding.get("source_element")
        checker.expect(
            f"{item_label} source_element が既知要素",
            source_element in ELEMENT_IDS,
            True,
        )
        source_sheet = finding.get("source_sheet")
        checker.expect(
            f"{item_label} source_sheet が非空文字列",
            isinstance(source_sheet, str) and bool(source_sheet.strip()),
            True,
        )
        cell_row: int | None = None
        try:
            cell_row, _ = parse_a1_cell(finding.get("source_cell"))
            cell_valid = True
        except ValueError:
            cell_valid = False
        checker.expect(f"{item_label} source_cell のA1形式", cell_valid, True)

        sha = finding.get("source_sha256")
        sha_format_ok = isinstance(sha, str) and bool(SHA256_HEX_PATTERN.fullmatch(sha))
        checker.expect(f"{item_label} source_sha256 の形式", sha_format_ok, True)
        if manifest_sha_by_element and source_element in manifest_sha_by_element:
            checker.expect(
                f"{item_label} source_sha256 がマニフェストと一致",
                sha,
                manifest_sha_by_element[source_element],
            )
        if source_sha_by_element and source_element in source_sha_by_element:
            checker.expect(
                f"{item_label} source_sha256 が原Excelと一致",
                sha,
                source_sha_by_element[source_element],
            )

        reason = finding.get("reason_ja")
        checker.expect(
            f"{item_label} reason_ja が非空文字列",
            isinstance(reason, str) and bool(reason.strip()),
            True,
        )
        try:
            parsed_dt = datetime.fromisoformat(str(finding.get("detected_at", "")))
            detected_ok = parsed_dt.utcoffset() is not None
        except ValueError:
            detected_ok = False
        checker.expect(f"{item_label} detected_at がTZ付きISO日時", detected_ok, True)

        if qflag == "source_duplicate_day_inconsistent":
            missing_keys = sorted(DUPLICATE_DAY_REQUIRED_KEYS - set(finding.keys()))
            checker.expect(f"{item_label} 必須キー欠落なし", missing_keys, [])
            checker.expect(
                f"{item_label} 重複日付疑義に不要なscope/monthなし",
                "sheet_scope" not in finding and "source_month" not in finding,
                True,
            )
            checker.expect(f"{item_label} source_element", source_element, "precipitation")
            checker.expect(f"{item_label} source_date", finding.get("source_date"), f"{year}-07-16")
            checker.expect(f"{item_label} source_cell", finding.get("source_cell"), "AD19")
            checker.expect(f"{item_label} primary_day_cell", finding.get("primary_day_cell"), "A19")
            checker.expect(
                f"{item_label} status",
                finding.get("status"),
                "suspected_source_inconsistency",
            )
            if target_scope == "annual":
                checker.expect(f"{item_label} 年次正本に重複日付疑義を含めない", False, True)
            elif target_scope == "monthly" and month != 7:
                checker.expect(f"{item_label} 7月以外の月正本に重複日付疑義を含めない", month, 7)
            target_key = (qflag, source_element, "monthly", 7, source_sheet, finding.get("source_cell"))
            checker.expect(f"{item_label} 対象セル重複なし", target_key not in seen_targets, True)
            seen_targets.add(target_key)
        elif qflag in LEGACY_FINDING_FLAGS:
            try:
                validate_legacy_finding(finding, year, manifest_sha_by_element or {source_element: sha})
                legacy_valid = True
            except (ValueError, TypeError, KeyError):
                legacy_valid = False
            checker.expect(f"{item_label} 旧帳票疑義の承認・構造", legacy_valid, True)
            checker.expect(f"{item_label} 年次正本以外", target_scope != "annual", True)
            if target_scope == "monthly":
                checker.expect(f"{item_label} 月正本への配置", finding.get("source_month"), month)
            target_key = (source_element, "monthly", finding.get("source_month"), source_sheet, finding.get("source_cell"))
            checker.expect(f"{item_label} 対象セル重複なし", target_key not in seen_targets, True)
            seen_targets.add(target_key)
        else:
            missing_keys = sorted(HEADER_FINDING_REQUIRED_KEYS - set(finding.keys()))
            checker.expect(f"{item_label} 必須キー欠落なし", missing_keys, [])
            checker.expect(
                f"{item_label} status",
                finding.get("status"),
                "owner_approved_source_header_inconsistency",
            )
            checker.expect(
                f"{item_label} approval_status",
                finding.get("approval_status"),
                "owner_approved",
            )
            approved_by = finding.get("approved_by")
            checker.expect(
                f"{item_label} approved_by が非空文字列",
                isinstance(approved_by, str) and bool(approved_by.strip()),
                True,
            )
            try:
                date.fromisoformat(str(finding.get("approved_on", "")))
                approved_on_ok = True
            except ValueError:
                approved_on_ok = False
            checker.expect(f"{item_label} approved_on がISO日付", approved_on_ok, True)

            scope = finding.get("sheet_scope")
            checker.expect(f"{item_label} sheet_scope が既知値", scope in ("monthly", "annual"), True)
            if cell_valid:
                checker.expect(f"{item_label} 題字行が1行目", cell_row, 0)

            if qflag == UNNAMED_STATION_FLAG:
                try:
                    validate_listing_attribution(finding, year, station_title_fragment,
                                                 container if target_scope == "manifest" else None)
                    attribution_valid = True
                except (ValueError, TypeError, KeyError):
                    attribution_valid = False
                checker.expect(f"{item_label} 公式掲載区分による帰属証跡", attribution_valid, True)
            elif qflag == "source_annual_sheet_station_title_inconsistent":
                checker.expect(f"{item_label} 年次題字観測所名誤記のsheet_scope", scope, "annual")
                checker.expect(f"{item_label} 年次題字観測所名誤記のsource_cell", finding.get("source_cell"), "A1")
                if station_title_fragment is not None:
                    checker.expect(
                        f"{item_label} expected_value が観測所題字断片と一致",
                        finding.get("expected_value"),
                        station_title_fragment,
                    )
            else:
                exp_val = finding.get("expected_value")
                exp_year_ok = (
                    isinstance(exp_val, (int, float))
                    and not isinstance(exp_val, bool)
                    and float(exp_val) == float(year)
                )
                checker.expect(f"{item_label} expected_value が対象年と一致", exp_year_ok, True)

            if scope == "monthly":
                sm = finding.get("source_month")
                sm_ok = isinstance(sm, int) and not isinstance(sm, bool) and 1 <= sm <= 12
                checker.expect(f"{item_label} source_month が1..12の整数", sm_ok, True)
            elif scope == "annual":
                checker.expect(
                    f"{item_label} 年次疑義にsource_monthなし",
                    finding.get("source_month"),
                    None,
                )

            if target_scope == "monthly":
                checker.expect(f"{item_label} 月正本のsheet_scope", scope, "monthly")
                checker.expect(f"{item_label} 月正本のsource_month", finding.get("source_month"), month)
            elif target_scope == "annual":
                checker.expect(f"{item_label} 年次正本のsheet_scope", scope, "annual")

            target_key = (
                qflag,
                source_element,
                scope,
                finding.get("source_month"),
                source_sheet,
                finding.get("source_cell"),
            )
            checker.expect(f"{item_label} 対象セル重複なし", target_key not in seen_targets, True)
            seen_targets.add(target_key)

        valid_findings.append(finding)

    return valid_findings


def validate_month_sheet_title(
    sheet: Any,
    *,
    path: Path,
    month: int,
    source_element: str,
    year: int | None = None,
    station_title_fragment: str | None = None,
    approved_structure_findings: list[dict[str, Any]] | None = None,
    actual_sha256: str | None = None,
    workbook: Any = None,
    matched_header_findings: list[dict[str, Any]] | None = None,
) -> None:
    """月シートの行0題字（観測所断片・要素名・年・月）を検証する（AUD-HOKUBU-BACKFILL-04）。"""

    if station_title_fragment is not None:
        actual_station = str(sheet.cell_value(0, 0)).strip()
        if actual_station != station_title_fragment and not (workbook is not None and year is not None and legacy_monthly_identity(workbook, sheet, station_title_fragment, source_element, year, month)):
            matched = match_listing_attribution(
                approved_structure_findings, sheet, station_title_fragment, source_element, year,
                actual_sha256 or (hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""), month)
            if matched is None:
                raise ValueError(f"{path.name} {sheet.name!r}: 題字の観測所名が一致しません")
            if matched_header_findings is not None:
                matched_header_findings.append(matched)
    expected_element = ELEMENT_TITLE_FRAGMENTS.get(source_element)
    if expected_element is not None:
        actual_element = str(sheet.cell_value(0, 1))
        if expected_element not in actual_element:
            raise ValueError(
                f"{path.name} {sheet.name!r}: 題字に要素名"
                f"{expected_element!r}がありません: {actual_element!r}"
            )
    title_values = [sheet.cell_value(0, column) for column in range(sheet.ncols)]
    if float(month) not in title_values:
        raise ValueError(
            f"{path.name} {sheet.name!r}: 題字の月が{month}月と一致しません: {title_values!r}"
        )
    if year is not None and float(year) not in title_values:
        digest = actual_sha256 if actual_sha256 is not None else (
            hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""
        )
        matched = find_verified_header_finding(
            approved_structure_findings,
            source_element=source_element,
            sheet_scope="monthly",
            source_sheet=sheet.name,
            quality_flag="source_header_year_inconsistent",
            actual_sha256=digest,
            sheet=sheet,
            year=year,
            source_month=month,
        )
        if matched is None:
            raise ValueError(
                f"{path.name} {sheet.name!r}: 題字の年が{year}年と一致しません: {title_values!r}"
            )
        if matched_header_findings is not None:
            matched_header_findings.append(matched)


def sheet_and_start(
    path: Path,
    month: int,
    source_element: str,
    *,
    year: int | None = None,
    station_title_fragment: str | None = None,
    approved_structure_findings: list[dict[str, Any]] | None = None,
    matched_header_findings: list[dict[str, Any]] | None = None,
):
    workbook = xlrd.open_workbook(path)
    sheet = resolve_month_sheet(workbook, month, path)
    validate_month_sheet_title(
        sheet,
        path=path,
        month=month,
        source_element=source_element,
        year=year,
        station_title_fragment=station_title_fragment,
        approved_structure_findings=approved_structure_findings,
        workbook=workbook,
        matched_header_findings=matched_header_findings,
    )
    header_row = None
    for row in range(4):
        if [sheet.cell_value(row, column) for column in range(1, 25)] == [
            float(hour) for hour in range(1, 25)
        ]:
            header_row = row
            break
    if header_row is None:
        raise ValueError(f"{path.name} {sheet.name!r}: 時刻見出しが見つかりません")
    start = header_row + 2 if source_element == "wind_speed" else header_row + 1
    return sheet, start


def footer(sheet: xlrd.sheet.Sheet, label: str) -> int:
    for row in range(sheet.nrows):
        if str(sheet.cell_value(row, 0)).strip() == label:
            return row
    raise ValueError(f"{sheet.name!r}: 行 {label!r} が見つかりません")


def expected_int_cell(value: Any) -> tuple[Any, str | None, Any]:
    """整数欄の（値, フラグ, 原表記）。空欄・ハイフンも区別する。"""

    if isinstance(value, (int, float)):
        return int(value), None, None
    return expected_numeric(value)


def check_duplicate_day(
    checker: Checker,
    *,
    year: int,
    month: int,
    source_element: str,
    column: int,
    day: int,
    duplicate: Any,
    station_id: str | None = None,
    approved_raw_mismatch: bool = False,
) -> None:
    """日の重複欄が日と一致するか、既知の例外かを確認する（AUD-07-02）。"""

    value = (
        int(duplicate)
        if isinstance(duplicate, (int, float)) and float(duplicate).is_integer()
        else None
    )
    known = (station_id, year, month, source_element, column, day, value) in (
        KNOWN_DUPLICATE_DAY_EXCEPTIONS
    ) or (value is None and source_element == "precipitation")
    checker.expect(
        f"{month}月{day}日 {source_element} 日の重複欄（列{column}）",
        value == day or known or approved_raw_mismatch,
        True,
    )


def verify_source_structure_findings(
    checker: Checker, station_id: str, year: int, month: int,
    sheet: Any, start: int, approved: Any, recorded: Any, source_path: Path,
) -> bool:
    """出典版別の構造疑義を原セルと照合し、完全一致の場合だけ例外を許す。

    理由と検知日時はアーカイブ側の判断・来歴であり、Excelの値とは区別する。
    月正本との一致に加えて、理由の非空文字列と日時の形式を確認する。
    """
    before = len(checker.mismatches)
    expected_count = int(month == 7)
    checker.expect(
        f"{month}月 構造疑義件数",
        len(approved) if isinstance(approved, list) else None,
        expected_count,
    )
    checker.expect(f"{month}月 構造疑義の正本保持", recorded, approved)
    if month != 7 or not isinstance(approved, list) or len(approved) != 1:
        return False
    finding = approved[0]
    if not isinstance(finding, dict):
        checker.expect("構造疑義の型", False, True)
        return False
    digest = hashlib.sha256(source_path.read_bytes()).hexdigest()
    for key, expected in {
        "id": f"{station_id}-{year}-07-duplicate-day-{digest[:12]}",
        "source_element": "precipitation",
        "source_date": f"{year}-07-16",
        "source_sheet": sheet.name,
        "source_cell": "AD19",
        "primary_day_cell": "A19",
        "primary_day_raw": sheet.cell_value(18, 0),
        "duplicate_day_raw": sheet.cell_value(18, 29),
        "source_sha256": digest,
        "quality_flag": "source_duplicate_day_inconsistent",
        "status": "suspected_source_inconsistency",
    }.items():
        checker.expect(f"構造疑義 {key}", finding.get(key), expected)
    checker.expect(
        "構造疑義 日付と原セル",
        (sheet.name, start + 15, sheet.cell_value(18, 0), sheet.cell_value(18, 29)),
        ("７月", 18, 16.0, 15.0),
    )
    reason = finding.get("reason_ja")
    checker.expect("構造疑義 理由", isinstance(reason, str) and bool(reason.strip()), True)
    try:
        has_timestamp = datetime.fromisoformat(finding["detected_at"]).utcoffset() is not None
    except (KeyError, ValueError, TypeError):
        has_timestamp = False
    checker.expect("構造疑義 検知日時", has_timestamp, True)
    return len(checker.mismatches) == before


def verify_precipitation_occurrence_findings(
    checker: Checker, station_id: str, year: int, month: int,
    sheet: Any, start: int, extreme: int, monthly: dict[str, Any],
    source_path: Path,
) -> None:
    """台帳の疑義と月正本の参照を原セルから独立に照合する。"""
    register_path = checked_path(REPOSITORY_ROOT, REPOSITORY_ROOT / "metadata/anomaly-register.yaml")
    if not register_path.is_file():
        return
    register = load_yaml_text(register_path.read_text(encoding="utf-8"))
    sha = hashlib.sha256(source_path.read_bytes()).hexdigest()
    relevant = [f for f in register["findings"]
                if f["station_id"] == station_id and f["year"] == year
                and f["month"] == month and f["source_revision"]["sha256"] == sha]
    refs = monthly.get("quality_finding_refs", {})
    expected = {f["field"].removeprefix("monthly_summary."): f["id"] for f in relevant}
    checker.expect(f"{month}月 疑義参照", refs, expected)
    if not relevant:
        return
    days = calendar.monthrange(year, month)[1]
    original_hours = [sheet.row_values(start + day - 1)[1:25]
                      for day in range(1, days + 1)]
    for f in relevant:
        label = f"{month}月 {f['id']}"
        field = f["field"].removeprefix("monthly_summary.")
        checker.expect(label + " 品質フラグ", monthly.get("quality_flags", {}).get(field),
                       "suspected_source_extreme_occurrence_inconsistent")
        is_hour = field == "precipitation.extremes.maximum_one_hour.day"
        if not is_hour and field != "precipitation.extremes.maximum_daily_total.day":
            raise ValueError("未知の降水量極値の疑義フィールド")
        value_column, day_column = (7, 8) if is_hour else (19, 20)
        source_day = int(sheet.cell_value(extreme, day_column))
        reported_date = f"{year}-{month:02}-{source_day:02}"
        source_value = sheet.cell_value(extreme, value_column)
        checker.expect(label + " 原資料日付", f["reported_occurrence"]["source_date"], reported_date)
        checker.expect(label + " 原資料日", f["reported_occurrence"]["source_day"], source_day)
        checker.expect(label + " 原資料値", f["reported_occurrence"]["value_mm"], source_value)
        if is_hour:
            checker.expect(label + " 原資料時刻", f["reported_occurrence"]["source_time_raw"],
                           sheet.cell_value(extreme, 9))
        daily_values = [max(row) if is_hour else sum(row) for row in original_hours]
        maximum = max(daily_values)
        candidates = []
        for day, amount in enumerate(daily_values, 1):
            if abs(amount - maximum) > 1e-9:
                continue
            day_text = f"{year}-{month:02}-{day:02}"
            if is_hour:
                candidates.extend({"source_date": day_text, "source_hour": h}
                                  for h, v in enumerate(original_hours[day - 1], 1)
                                  if abs(v - maximum) <= 1e-9)
            else:
                candidates.append({"source_date": day_text})
        checker.expect(label + " 再計算値", f["recalculated"]["value_mm"], maximum)
        checker.expect(label + " 再計算発生候補", f["recalculated"]["candidate_occurrences"], candidates)
        checker.expect(label + " 原資料発生日の再計算値", f["recalculated"]["reported_date_value_mm"],
                       daily_values[source_day - 1])
        checker.expect(label + " 原資料発生日は候補にない",
                       all(c["source_date"] != reported_date for c in candidates), True)


def load_station_metadata(station_id: str) -> dict[str, Any] | None:
    validate_station_id(station_id)
    path = REPOSITORY_ROOT / "metadata" / "stations" / f"{station_id}.yaml"
    checked = checked_path(REPOSITORY_ROOT, path)
    if not checked.exists():
        return None
    return load_yaml_text(checked.read_text(encoding="utf-8"))


def _parse_period_bound(value: Any, *, is_end: bool) -> tuple[int, int, int]:
    text = str(value).strip()
    if re.fullmatch(r"\d{4}-\d{2}", text):
        y, m = int(text[:4]), int(text[5:7])
        if not 1 <= m <= 12:
            raise ValueError(f"Invalid location_period month: {value!r}")
        d = calendar.monthrange(y, m)[1] if is_end else 1
        return (y, m, d)
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", text):
        y, m, d = int(text[:4]), int(text[5:7]), int(text[8:10])
        if not 1 <= m <= 12 or not 1 <= d <= calendar.monthrange(y, m)[1]:
            raise ValueError(f"Invalid location_period date: {value!r}")
        return (y, m, d)
    raise ValueError(f"Invalid location_period bound format: {value!r}")


def _extract_location_periods(station: dict[str, Any] | None) -> list[dict[str, Any]] | None:
    if not station:
        return None
    station_obj = station.get("station")
    has_nested = isinstance(station_obj, dict) and "location_periods" in station_obj
    has_top = "location_periods" in station
    if not has_nested and not has_top:
        return None
    if has_nested and has_top:
        if station_obj["location_periods"] != station["location_periods"]:
            raise ValueError("Conflicting station.location_periods and top-level location_periods")
        periods = station_obj["location_periods"]
    else:
        periods = station_obj["location_periods"] if has_nested else station["location_periods"]
    if not isinstance(periods, list) or len(periods) == 0:
        raise ValueError(f"location_periods must be a non-empty list, got: {periods!r}")
    seen_ids: set[str] = set()
    for entry in periods:
        if not isinstance(entry, dict) or not isinstance(entry.get("id"), str) or not entry["id"].strip():
            raise ValueError(f"Invalid location_period entry: {entry!r}")
        pid = entry["id"].strip()
        if pid in seen_ids:
            raise ValueError(f"Duplicate location_period id: {pid!r}")
        seen_ids.add(pid)
        if entry.get("from") is None:
            raise ValueError(f"location_period {pid!r} lacks 'from'")
        p_start = _parse_period_bound(entry["from"], is_end=False)
        p_end = _parse_period_bound(entry["to"], is_end=True) if entry.get("to") is not None else None
        if p_end is not None and p_start > p_end:
            raise ValueError(f"location_period {pid!r} has reversed bounds")
    return periods


def resolve_location_period_id(
    station: dict[str, Any] | None,
    year: int,
    month: int,
) -> str | None:
    periods = _extract_location_periods(station)
    if periods is None:
        return None
    month_start = (year, month, 1)
    month_end = (year, month, calendar.monthrange(year, month)[1])
    overlapping: list[tuple[str, tuple[int, int, int], tuple[int, int, int] | None]] = []
    for entry in periods:
        pid = entry["id"].strip()
        p_start = _parse_period_bound(entry["from"], is_end=False)
        p_end = _parse_period_bound(entry["to"], is_end=True) if entry.get("to") is not None else None
        if p_start <= month_end and (p_end is None or p_end >= month_start):
            overlapping.append((pid, p_start, p_end))
    if len(overlapping) != 1:
        raise ValueError(f"Expected unique location_period for {year}-{month:02d}, got {len(overlapping)}")
    period_id, p_start, p_end = overlapping[0]
    if p_start > month_start or (p_end is not None and p_end < month_end):
        raise ValueError(f"location_period {period_id!r} only partially covers {year}-{month:02d}")
    return period_id


def resolve_year_location_periods(
    station: dict[str, Any] | None,
    year: int,
) -> list[dict[str, Any]] | None:
    periods = _extract_location_periods(station)
    if periods is None:
        return None
    name_by_id = {entry["id"].strip(): entry.get("name_ja") for entry in periods}
    ordered: list[dict[str, Any]] = []
    by_id: dict[str, dict[str, Any]] = {}
    for month in range(1, 13):
        pid = resolve_location_period_id(station, year, month)
        assert pid is not None
        if pid not in by_id:
            item: dict[str, Any] = {"id": pid}
            if name_by_id.get(pid) is not None:
                item["name_ja"] = name_by_id[pid]
            item["months"] = []
            by_id[pid] = item
            ordered.append(item)
        by_id[pid]["months"].append(month)
    return ordered


def _leaf_paths(node: Any, prefix: str) -> list[str]:
    if isinstance(node, dict):
        paths: list[str] = []
        for key, value in node.items():
            paths.extend(_leaf_paths(value, f"{prefix}.{key}"))
        return paths
    return [prefix] if node is not None else []


def _validate_observation_date_hour(
    source_date: Any, source_hour: Any, year: int, label: str
) -> tuple[str, int]:
    """観測開始日時 (YYYY-MM-DD, 1..24) の型・実在日付・対象年一致を検証する。"""
    if not isinstance(source_date, str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", source_date):
        raise ValueError(f"{label}: invalid source_date format: {source_date!r}")
    y, m, d = int(source_date[:4]), int(source_date[5:7]), int(source_date[8:10])
    if y != year:
        raise ValueError(f"{label}: source_date year {y} does not match target year {year}")
    if not 1 <= m <= 12 or not 1 <= d <= calendar.monthrange(y, m)[1]:
        raise ValueError(f"{label}: invalid calendar date: {source_date!r}")
    if not isinstance(source_hour, int) or isinstance(source_hour, bool) or not 1 <= source_hour <= 24:
        raise ValueError(f"{label}: source_hour must be an int in 1..24, got: {source_hour!r}")
    return source_date, source_hour


def validate_first_valid_hourly_observation(
    event: dict[str, Any], year: int
) -> dict[str, tuple[str, int]]:
    """first_valid_hourly_observation と by_element を独立に厳格検証する（AUD-MOTOYAMA-01）。"""
    first = event.get("first_valid_hourly_observation")
    if not isinstance(first, dict):
        raise ValueError(f"first_valid_hourly_observation must be a dict, got: {first!r}")
    element_ids = first.get("element_ids")
    if not isinstance(element_ids, list) or len(element_ids) == 0:
        raise ValueError(f"first_valid_hourly_observation.element_ids must be a non-empty list: {element_ids!r}")
    seen: set[str] = set()
    for eid in element_ids:
        if not isinstance(eid, str) or eid not in AGGREGATE_ROOTS:
            raise ValueError(f"Unknown element_id in first_valid_hourly_observation.element_ids: {eid!r}")
        if eid in seen:
            raise ValueError(f"Duplicate element_id in first_valid_hourly_observation.element_ids: {eid!r}")
        seen.add(eid)
    rep_date, rep_hour = _validate_observation_date_hour(
        first.get("source_date"),
        first.get("source_hour"),
        year,
        "first_valid_hourly_observation",
    )
    if "by_element" not in first:
        return {eid: (rep_date, rep_hour) for eid in element_ids}
    by_element = first["by_element"]
    if not isinstance(by_element, dict) or len(by_element) == 0:
        raise ValueError(f"first_valid_hourly_observation.by_element must be a non-empty dict, got: {by_element!r}")
    by_keys = set(by_element.keys())
    if by_keys != seen:
        missing = sorted(seen - by_keys)
        extra = sorted(by_keys - seen)
        raise ValueError(
            f"first_valid_hourly_observation.by_element keys must match element_ids "
            f"(missing={missing}, extra={extra})"
        )
    resolved: dict[str, tuple[str, int]] = {}
    for eid in element_ids:
        entry = by_element[eid]
        if not isinstance(entry, dict):
            raise ValueError(f"by_element[{eid!r}] must be a dict, got: {entry!r}")
        resolved[eid] = _validate_observation_date_hour(
            entry.get("source_date"),
            entry.get("source_hour"),
            year,
            f"by_element[{eid!r}]",
        )
    earliest = min(resolved.values())
    if earliest != (rep_date, rep_hour):
        raise ValueError(
            f"Representative first_valid_hourly_observation {(rep_date, rep_hour)} "
            f"does not match earliest by_element {earliest}"
        )
    return resolved


def observation_start_event(
    station: dict[str, Any] | None,
    year: int,
) -> dict[str, Any] | None:
    if not station:
        return None
    for event in station.get("observation_history", []):
        first = event.get("first_valid_hourly_observation") or {}
        if isinstance(first, dict) and str(first.get("source_date", "")).startswith(f"{year}-"):
            validate_first_valid_hourly_observation(event, year)
            return event
    return None


def _verify_quality_provenance(
    checker: Checker,
    label_prefix: str,
    dataset: dict[str, Any],
    start_event: dict[str, Any] | None,
    year: int,
) -> dict[str, tuple[str, int]]:
    """dataset.quality_provenance の全フィールド（by_element含む）を独立検証する。"""
    if start_event is None:
        checker.expect(
            f"{label_prefix} dataset.quality_provenance 未設定",
            "quality_provenance" in dataset,
            False,
        )
        return {}
    per_element_start = validate_first_valid_hourly_observation(start_event, year)
    expected_first = start_event["first_valid_hourly_observation"]
    provenance = dataset.get("quality_provenance")
    checker.expect(
        f"{label_prefix} dataset.quality_provenance 存在",
        isinstance(provenance, dict),
        True,
    )
    if not isinstance(provenance, dict):
        return per_element_start
    checker.expect(
        f"{label_prefix} quality_provenance.equipment_change_date",
        provenance.get("equipment_change_date"),
        start_event.get("effective_date"),
    )
    first = provenance.get("first_valid_hourly_observation")
    checker.expect(
        f"{label_prefix} quality_provenance.first_valid_hourly_observation 存在",
        isinstance(first, dict),
        True,
    )
    if not isinstance(first, dict):
        return per_element_start
    checker.expect(
        f"{label_prefix} quality_provenance 最初の有効値の日付",
        first.get("source_date"),
        expected_first["source_date"],
    )
    checker.expect(
        f"{label_prefix} quality_provenance 最初の有効値の時刻欄",
        first.get("source_hour"),
        expected_first["source_hour"],
    )
    checker.expect(
        f"{label_prefix} quality_provenance element_ids",
        first.get("element_ids"),
        list(expected_first["element_ids"]),
    )
    checker.expect(
        f"{label_prefix} quality_provenance basis_ja",
        first.get("basis_ja"),
        expected_first["basis_ja"],
    )
    if "by_element" in expected_first:
        checker.expect(
            f"{label_prefix} quality_provenance by_element 存在",
            "by_element" in first,
            True,
        )
        expected_by_element = {
            eid: {"source_date": d, "source_hour": h}
            for eid, (d, h) in per_element_start.items()
        }
        checker.expect(
            f"{label_prefix} quality_provenance by_element",
            first.get("by_element"),
            expected_by_element,
        )
    else:
        checker.expect(
            f"{label_prefix} quality_provenance by_element 未設定",
            "by_element" in first,
            False,
        )
    return per_element_start


def verify_month(
    checker: Checker,
    station_id: str,
    year: int,
    month: int,
    source_paths: dict[str, Path],
) -> None:
    yaml_path = (
        REPOSITORY_ROOT / "data" / station_id / str(year) / f"{month:02d}.yaml"
    )
    document = load_yaml_text(checked_path(REPOSITORY_ROOT, yaml_path).read_text(encoding="utf-8"))
    days = calendar.monthrange(year, month)[1]
    checker.expect(f"{month}月 dataset.station_id", document["dataset"]["station_id"], station_id)
    checker.expect(f"{month}月 dataset.year", document["dataset"]["year"], year)
    checker.expect(f"{month}月 dataset.month", document["dataset"]["month"], month)
    checker.expect(f"{month}月 observations件数", len(document["observations"]), days * 24)
    checker.expect(f"{month}月 daily_summaries件数", len(document["daily_summaries"]), days)
    station_meta = load_station_metadata(station_id)
    dataset = document["dataset"]
    expected_location_period_id = resolve_location_period_id(station_meta, year, month)
    if expected_location_period_id is not None:
        if not (
            "location_period_id" not in dataset
            and (station_id, year) in LEGACY_LOCATION_PERIOD_ID_OPTIONAL
        ):
            if "location_period_id" not in dataset:
                checker.expect(
                    f"{month}月 dataset.location_period_id 存在",
                    False,
                    True,
                )
            else:
                checker.expect(
                    f"{month}月 dataset.location_period_id",
                    dataset.get("location_period_id"),
                    expected_location_period_id,
                )
    else:
        checker.expect(
            f"{month}月 dataset.location_period_id 未設定",
            "location_period_id" in dataset,
            False,
        )
    for unexpected_month_loc_key in ("spans_multiple_location_periods", "location_periods"):
        checker.expect(
            f"{month}月 dataset.{unexpected_month_loc_key} 未設定",
            unexpected_month_loc_key in dataset,
            False,
        )

    start_event = observation_start_event(station_meta, year)
    per_element_start = _verify_quality_provenance(
        checker, f"{month}月", dataset, start_event, year
    )
    # 要素別の日別・月別集計 quality_flags を独立に全件検証する（AUD-MOTOYAMA-01）。
    for idx, summary in enumerate(document["daily_summaries"], 1):
        summary_date = summary.get("date", f"{year}-{month:02d}-{idx:02d}")
        expected_daily_qf: dict[str, str] = {}
        for eid, (el_date, el_hour) in per_element_start.items():
            if summary_date < el_date:
                flag = SUSPECTED_PLACEHOLDER_FLAG
            elif summary_date == el_date and el_hour > 1:
                flag = PARTIAL_PERIOD_FLAG
            else:
                flag = None
            if flag is not None:
                root = AGGREGATE_ROOTS[eid]
                if root in summary:
                    for path_name in _leaf_paths(summary[root], root):
                        expected_daily_qf.setdefault(path_name, flag)
        actual_daily_qf = summary.get("quality_flags")
        if expected_daily_qf:
            checker.expect(
                f"{month}月 {summary_date} 日別集計 quality_flags",
                actual_daily_qf,
                expected_daily_qf,
            )
        else:
            checker.expect(
                f"{month}月 {summary_date} 日別集計 quality_flags 未設定",
                "quality_flags" in summary,
                False,
            )

    monthly_summary = document["monthly_summary"]
    expected_monthly_start_qf: dict[str, str] = {}
    has_partial_month_element = False
    for eid, (el_date, _) in per_element_start.items():
        el_month = int(el_date[5:7])
        if month < el_month:
            flag = SUSPECTED_PLACEHOLDER_FLAG
        elif month == el_month:
            flag = PARTIAL_PERIOD_FLAG
            has_partial_month_element = True
        else:
            flag = None
        if flag is not None:
            root = AGGREGATE_ROOTS[eid]
            if root in monthly_summary:
                for path_name in _leaf_paths(monthly_summary[root], root):
                    expected_monthly_start_qf.setdefault(path_name, flag)
    if start_event is not None and has_partial_month_element:
        for suspected_path in start_event.get("suspected_placeholder_monthly_paths", []):
            if dig(monthly_summary, suspected_path) is not None:
                expected_monthly_start_qf[suspected_path] = SUSPECTED_PLACEHOLDER_FLAG
    raw_monthly_qf = monthly_summary.get("quality_flags", {})
    if raw_monthly_qf is None:
        raw_monthly_qf = {}
    actual_monthly_start_qf = {
        k: v
        for k, v in raw_monthly_qf.items()
        if v in (SUSPECTED_PLACEHOLDER_FLAG, PARTIAL_PERIOD_FLAG)
        or k in expected_monthly_start_qf
    }
    checker.expect(
        f"{month}月 月別集計 quality_flags（観測開始関連）",
        actual_monthly_start_qf,
        expected_monthly_start_qf,
    )

    observation_index = {
        (obs["source_date"], obs["source_hour"]): obs
        for obs in document["observations"]
    }

    manifest_path = REPOSITORY_ROOT / "metadata" / "sources" / f"{station_id}-{year}.yaml"
    manifest_for_month = (
        load_yaml_text(checked_path(REPOSITORY_ROOT, manifest_path).read_text(encoding="utf-8"))
        if manifest_path.is_file()
        else {}
    )
    station_title_fragment_for_month = (
        station_meta.get("source", {}).get("workbook_title_fragment_ja")
        if isinstance(station_meta, dict)
        else None
    )
    manifest_shas = _manifest_sha_map(manifest_for_month)
    source_shas = _source_sha_map(source_paths)
    all_manifest_findings = validate_structure_findings_collection(
        checker,
        manifest_for_month,
        label=f"{month}月 マニフェスト",
        year=year,
        target_scope="manifest",
        manifest_sha_by_element=manifest_shas,
        source_sha_by_element=source_shas,
        station_title_fragment=station_title_fragment_for_month,
    )
    validate_structure_findings_collection(
        checker,
        document,
        label=f"{month}月 月正本",
        year=year,
        target_scope="monthly",
        month=month,
        manifest_sha_by_element=manifest_shas,
        source_sha_by_element=source_shas,
        station_title_fragment=station_title_fragment_for_month,
    )
    matched_month_header_findings: list[dict[str, Any]] = []
    matched_month_legacy_findings: list[dict[str, Any]] = []

    for source_element, path in source_paths.items():
        element_id = ELEMENT_IDS[source_element]
        station_title_fragment = station_meta.get("source", {}).get("workbook_title_fragment_ja")
        sheet, start = sheet_and_start(
            path,
            month,
            source_element,
            year=year,
            station_title_fragment=station_title_fragment,
            approved_structure_findings=all_manifest_findings,
            matched_header_findings=matched_month_header_findings,
        )
        legacy_findings = match_legacy_findings(sheet, start, path, station_id, year, month, source_element, all_manifest_findings)
        matched_month_legacy_findings.extend(legacy_findings)
        convert = (
            expected_direction
            if source_element == "wind_direction"
            else expected_numeric
        )
        earliest_raw_valid: tuple[str, int] | None = None
        for day in range(1, days + 1):
            date_text = f"{year}-{month:02d}-{day:02d}"
            for hour in range(1, 25):
                expected_cell = convert(sheet.cell_value(start + day - 1, hour))
                if earliest_raw_valid is None and expected_cell[0] is not None:
                    earliest_raw_valid = (date_text, hour)
                obs = observation_index[(date_text, hour)]
                check_cell(
                    checker,
                    f"{month}月{day}日{hour}時 {element_id}",
                    obs["values"].get(element_id),
                    obs.get("flags", {}).get(element_id),
                    obs.get("raw_values", {}).get(element_id),
                    expected_cell,
                )
        if element_id in per_element_start:
            el_date, el_hour = per_element_start[element_id]
            el_month = int(el_date[5:7])
            if month < el_month:
                checker.expect(
                    f"{month}月 {element_id} 原Excel観測開始前月の有効時刻別値なし",
                    earliest_raw_valid,
                    None,
                )
            elif month == el_month:
                checker.expect(
                    f"{month}月 {element_id} 原Excel最初の有効時刻別観測値",
                    earliest_raw_valid,
                    (el_date, el_hour),
                )

        daily = document["daily_summaries"]
        monthly = document["monthly_summary"]
        if source_element == "temperature":
            minimum_column, minimum_time_column, duplicate_column = temperature_minimum_columns(sheet, start - 1, year)
            if duplicate_column is not None:
                for day in range(1, days + 1):
                    checker.expect(f"{month}月{day}日 旧気温帳票重複日付", sheet.cell_value(start + day - 1, duplicate_column) in ("", day), True)
            for day in range(1, days + 1):
                row = start + day - 1
                for path_name, column, conv in (
                    ("temperature.mean_c", 25, expected_numeric),
                    ("temperature.maximum.value_c", 26, expected_numeric),
                    ("temperature.maximum.time", 27, expected_time),
                    ("temperature.minimum.value_c", minimum_column, expected_numeric),
                    ("temperature.minimum.time", minimum_time_column, expected_time),
                ):
                    check_daily_or_monthly(
                        checker, f"{month}月{day}日", daily[day - 1],
                        path_name, conv(sheet.cell_value(row, column)),
                    )
            row = footer(sheet, "月平均")
            for path_name, column in (
                ("temperature.mean_c", 25),
                ("temperature.mean_daily_maximum_c", 26),
                ("temperature.mean_daily_minimum_c", minimum_column),
            ):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly, path_name,
                    expected_numeric(sheet.cell_value(row, column)),
                )
            for hour in range(1, 25):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly,
                    f"temperature.hourly_mean_c.{hour}",
                    expected_numeric(sheet.cell_value(row, hour)),
                )
            extreme = footer(sheet, "極値") + 2
            for path_name, column, conv in (
                ("temperature.extremes.maximum.value_c", 1, expected_numeric),
                ("temperature.extremes.maximum.time", 3, expected_time),
                ("temperature.extremes.minimum.value_c", 6, expected_numeric),
                ("temperature.extremes.minimum.time", 8, expected_time),
            ):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly, path_name,
                    conv(sheet.cell_value(extreme, column)),
                )
            checker.expect(
                f"{month}月月別 temperature.extremes.maximum.day",
                monthly["temperature"]["extremes"]["maximum"]["day"],
                expected_int(sheet.cell_value(extreme, 2)),
            )
            if year < 2014 and sheet.cell_value(extreme, 7) == "5:33":
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly,
                    "temperature.extremes.minimum.day", expected_int_cell(sheet.cell_value(extreme, 7)),
                )
            else:
                checker.expect(
                    f"{month}月月別 temperature.extremes.minimum.day",
                    monthly["temperature"]["extremes"]["minimum"]["day"],
                    expected_int(sheet.cell_value(extreme, 7)),
                )
            for label, key in (
                ("平均気温 0℃未満", "mean_below_0c_days"),
                ("平均気温25℃以上", "mean_at_least_25c_days"),
                ("最低気温 0℃未満", "minimum_below_0c_days"),
                ("最低気温25℃以上", "minimum_at_least_25c_days"),
                ("最高気温 0℃未満", "maximum_below_0c_days"),
                ("最高気温25℃以上", "maximum_at_least_25c_days"),
                ("最高気温30℃以上", "maximum_at_least_30c_days"),
            ):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly,
                    f"temperature.class_day_counts.{key}",
                    expected_int_cell(sheet.cell_value(footer(sheet, label), 3)),
                )
            extra_day = sheet.cell_value(extreme + 1, 7) if extreme + 1 < sheet.nrows else ""
            additional = monthly["temperature"]["extremes"]["minimum"].get(
                "additional_occurrences", []
            )
            checker.expect(
                f"{month}月月別 temperature.extremes.minimum.additional_occurrences件数",
                len(additional),
                0 if extra_day == "" else 1,
            )
            if additional:
                checker.expect(
                    f"{month}月月別 additional_occurrences.day",
                    additional[0]["day"], expected_int(extra_day),
                )
                checker.expect(
                    f"{month}月月別 additional_occurrences.time",
                    additional[0]["time"],
                    # 時刻欄の数値（Excel時刻小数）は数値のまま保持する。
                    float(sheet.cell_value(extreme + 1, 8))
                    if isinstance(sheet.cell_value(extreme + 1, 8), (int, float))
                    else str(sheet.cell_value(extreme + 1, 8)).strip(),
                )
        elif source_element == "humidity":
            for day in range(1, days + 1):
                row = start + day - 1
                check_duplicate_day(
                    checker, year=year, month=month,
                    source_element="humidity", column=28, day=day,
                    duplicate=sheet.cell_value(row, 28),
                    station_id=station_id,
                )
                for path_name, column, conv in (
                    ("humidity.mean_percent", 25, expected_numeric),
                    ("humidity.minimum.value_percent", 26, expected_numeric),
                    ("humidity.minimum.time", 27, expected_time),
                ):
                    check_daily_or_monthly(
                        checker, f"{month}月{day}日", daily[day - 1],
                        path_name, conv(sheet.cell_value(row, column)),
                    )
            row = footer(sheet, "月平均")
            for path_name, column in (
                ("humidity.mean_percent", 25),
                ("humidity.mean_daily_minimum_percent", 26),
            ):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly, path_name,
                    expected_numeric(sheet.cell_value(row, column)),
                )
            for hour in range(1, 25):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly,
                    f"humidity.hourly_mean_percent.{hour}",
                    expected_numeric(sheet.cell_value(row, hour)),
                )
            extreme = footer(sheet, "極値") + 2
            check_daily_or_monthly(
                checker, f"{month}月月別", monthly,
                "humidity.extremes.minimum.value_percent",
                expected_numeric(sheet.cell_value(extreme, 1)),
            )
            checker.expect(
                f"{month}月月別 humidity.extremes.minimum.day",
                monthly["humidity"]["extremes"]["minimum"]["day"],
                expected_int(sheet.cell_value(extreme, 2)),
            )
            check_daily_or_monthly(
                checker, f"{month}月月別", monthly,
                "humidity.extremes.minimum.time",
                expected_time(sheet.cell_value(extreme, 3)),
            )
            check_daily_or_monthly(
                checker, f"{month}月月別", monthly,
                "humidity.class_day_counts.minimum_below_40_percent_days",
                expected_int_cell(
                    sheet.cell_value(footer(sheet, "最小湿度40％未満"), 3)
                ),
            )
        elif source_element == "precipitation":
            approved_raw_mismatch = False
            dup_manifest_findings = [
                f for f in all_manifest_findings
                if isinstance(f, dict) and f.get("quality_flag") == "source_duplicate_day_inconsistent"
            ]
            doc_findings_all = document.get("source_structure_findings", []) or []
            dup_doc_findings = [
                f for f in doc_findings_all
                if isinstance(f, dict) and f.get("quality_flag") == "source_duplicate_day_inconsistent"
            ]
            if (
                dup_manifest_findings
                or dup_doc_findings
                or (station_id == "juo-community-center" and 2008 <= year <= 2012)
            ):
                approved_raw_mismatch = verify_source_structure_findings(
                    checker, station_id, year, month, sheet, start,
                    dup_manifest_findings if month == 7 else [],
                    dup_doc_findings,
                    source_paths["precipitation"],
                )
            for day in range(1, days + 1):
                row = start + day - 1
                for column in (26, 29):
                    check_duplicate_day(
                        checker, year=year, month=month,
                        source_element="precipitation", column=column,
                        day=day, duplicate=sheet.cell_value(row, column),
                        station_id=station_id,
                        approved_raw_mismatch=(approved_raw_mismatch and sheet.name == "７月" and (row, column, day, sheet.cell_value(row, column)) == (18, 29, 16, 15.0))
                        or any(f.get("quality_flag") == DUPLICATE_FLAG and column == 26 and f["source_cell"] == f"AA{row+1}" and f["raw_value"] == sheet.cell_value(row,column) and f["expected_value"] == day for f in legacy_findings),
                    )
                for path_name, column, conv in (
                    ("precipitation.total_mm", 25, expected_numeric),
                    ("precipitation.maximum_one_hour.value_mm", 27, expected_numeric),
                    ("precipitation.maximum_one_hour.time", 28, expected_time),
                    ("precipitation.maximum_ten_minutes.value_mm", 30, expected_numeric),
                    ("precipitation.maximum_ten_minutes.time", 31, expected_time),
                ):
                    check_daily_or_monthly(
                        checker, f"{month}月{day}日", daily[day - 1],
                        path_name, conv(sheet.cell_value(row, column)),
                    )
            label = "月平均" if any(f.get("quality_flag") == FOOTER_FLAG for f in legacy_findings) else "月合計"
            row = footer(sheet, label)
            check_daily_or_monthly(
                checker, f"{month}月月別", monthly, "precipitation.total_mm",
                expected_numeric(sheet.cell_value(row, 25)),
            )
            for hour in range(1, 25):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly,
                    f"precipitation.hourly_total_mm.{hour}",
                    expected_numeric(sheet.cell_value(row, hour)),
                )
            extreme = footer(sheet, "日降水量1.0mm以上")
            for path_name, column, conv in (
                ("precipitation.extremes.maximum_one_hour.value_mm", 7, expected_numeric),
                ("precipitation.extremes.maximum_one_hour.time", 9, expected_time),
                ("precipitation.extremes.maximum_ten_minutes.value_mm", 13, expected_numeric),
                ("precipitation.extremes.maximum_ten_minutes.time", 15, expected_time),
                ("precipitation.extremes.maximum_daily_total.value_mm", 19, expected_numeric),
            ):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly, path_name,
                    conv(sheet.cell_value(extreme, column)),
                )
            for path_name, column in (
                ("precipitation.extremes.maximum_one_hour.day", 8),
                ("precipitation.extremes.maximum_ten_minutes.day", 14),
                ("precipitation.extremes.maximum_daily_total.day", 20),
            ):
                raw_day = sheet.cell_value(extreme, column)
                if path_name == "precipitation.extremes.maximum_daily_total.day" and isinstance(raw_day, str) and raw_day.strip() in {"xx", "****"}:
                    check_daily_or_monthly(checker, f"{month}月月別", monthly, path_name, expected_int_cell(raw_day))
                else:
                    checker.expect(
                        f"{month}月月別 {path_name}",
                        dig(monthly, path_name),
                        expected_int(raw_day),
                    )
            verify_precipitation_occurrence_findings(
                checker, station_id, year, month, sheet, start, extreme,
                monthly, path,
            )
            # 階級別日数行の欠落・重複・未知行を検出する（AUD-07-01）。
            # 正本側のキー集合も原資料の行集合と完全一致を要求する。
            present = [
                str(sheet.cell_value(r, 0)).strip() for r in range(sheet.nrows)
            ]
            class_rows = [
                label
                for label in present
                if label.startswith("日降水量") and label.endswith("以上")
            ]
            lowest = [
                label
                for label in ("日降水量0.0mm以上", "日降水量0.5mm以上")
                if label in class_rows
            ]
            expected_labels = [
                *lowest,
                "日降水量1.0mm以上",
                "日降水量10mm以上",
                "日降水量30mm以上",
            ]
            checker.expect(
                f"{month}月月別 precipitation 階級別日数行の集合",
                sorted(class_rows),
                sorted(expected_labels) if len(lowest) == 1 else [],
            )
            checker.expect(
                f"{month}月月別 precipitation.class_day_counts キー集合",
                sorted(monthly["precipitation"]["class_day_counts"]),
                sorted(
                    PRECIPITATION_CLASS_LABELS[label]
                    for label in expected_labels
                    if label in PRECIPITATION_CLASS_LABELS
                ),
            )
            for label in expected_labels:
                if label not in class_rows:
                    continue
                key = PRECIPITATION_CLASS_LABELS[label]
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly,
                    f"precipitation.class_day_counts.{key}",
                    expected_int_cell(sheet.cell_value(footer(sheet, label), 3)),
                )
        elif source_element == "wind_speed":
            direction_col, speed_col, time_col, duplicate_col = wind_speed_columns(sheet, start-2, year)
            for day in range(1, days + 1):
                row = start + day - 1
                for path_name, column, conv in (
                    ("wind.mean_speed_m_s", 25, expected_numeric),
                    ("wind.maximum_10_minute.direction", 26, expected_direction),
                    ("wind.maximum_10_minute.speed_m_s", 27, expected_numeric),
                    ("wind.maximum_10_minute.time", 28, expected_time),
                    ("wind.maximum_instantaneous.direction", direction_col, expected_direction),
                    ("wind.maximum_instantaneous.speed_m_s", speed_col, expected_numeric),
                    ("wind.maximum_instantaneous.time", time_col, expected_time),
                ):
                    check_daily_or_monthly(
                        checker, f"{month}月{day}日", daily[day - 1],
                        path_name, conv(sheet.cell_value(row, column)),
                    )
            row = footer(sheet, "月平均")
            for path_name, column in (
                ("wind.mean_speed_m_s", 25),
                ("wind.mean_daily_maximum_10_minute_speed_m_s", 27),
                ("wind.mean_daily_maximum_instantaneous_speed_m_s", speed_col),
            ):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly, path_name,
                    expected_numeric(sheet.cell_value(row, column)),
                )
            for hour in range(1, 25):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly,
                    f"wind.hourly_mean_speed_m_s.{hour}",
                    expected_numeric(sheet.cell_value(row, hour)),
                )
            extreme = row + 3
            for path_name, column, conv in (
                ("wind.extremes.maximum_10_minute.speed_m_s", 13, expected_numeric),
                ("wind.extremes.maximum_10_minute.direction", 14, expected_direction),
                ("wind.extremes.maximum_10_minute.time", 16, expected_time),
                ("wind.extremes.maximum_instantaneous.speed_m_s", 19, expected_numeric),
                ("wind.extremes.maximum_instantaneous.direction", 20, expected_direction),
                ("wind.extremes.maximum_instantaneous.time", 22, expected_time),
            ):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly, path_name,
                    conv(sheet.cell_value(extreme, column)),
                )
            if year < 2014 and sheet.cell_value(extreme, 15) == "**":
                check_daily_or_monthly(checker, f"{month}月月別", monthly,
                    "wind.extremes.maximum_10_minute.day", expected_int_cell(sheet.cell_value(extreme, 15)))
            else:
                checker.expect(
                    f"{month}月月別 wind.extremes.maximum_10_minute.day",
                    monthly["wind"]["extremes"]["maximum_10_minute"]["day"],
                    expected_int(sheet.cell_value(extreme, 15)),
                )
            if year < 2014 and sheet.cell_value(extreme, 21) == "**":
                check_daily_or_monthly(checker, f"{month}月月別", monthly,
                    "wind.extremes.maximum_instantaneous.day", expected_int_cell(sheet.cell_value(extreme, 21)))
            else:
                checker.expect(
                    f"{month}月月別 wind.extremes.maximum_instantaneous.day",
                    monthly["wind"]["extremes"]["maximum_instantaneous"]["day"],
                    expected_int(sheet.cell_value(extreme, 21)),
                )
            for offset, key in (
                (2, "maximum_10_minute_at_least_10_m_s_days"),
                (3, "maximum_10_minute_at_least_15_m_s_days"),
                (4, "maximum_10_minute_at_least_30_m_s_days"),
            ):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly,
                    f"wind.class_day_counts.{key}",
                    expected_int_cell(sheet.cell_value(row + offset, 10)),
                )
        elif source_element == "wind_direction":
            header_row = None
            for row in range(sheet.nrows):
                if str(sheet.cell_value(row, 18)).strip() == "最多風向":
                    header_row = row
                    break
            if header_row is None:
                raise ValueError(f"{sheet.name!r}: 風向頻度表が見つかりません")
            raw_dash = any(f.get("quality_flag") == WIND_HEADING_FLAG for f in legacy_findings)
            direction_order = DIRECTION_ORDER[:-1] + [SOURCE_DASH_CATEGORY] if raw_dash else DIRECTION_ORDER
            if raw_dash:
                expected_labels = list(DIRECTIONS)[:-1] + ["-"]
                checker.expect(f"{month}月 旧風向分類見出し", sheet.row_values(header_row)[1:18], expected_labels)
            for day in range(1, days + 1):
                row = header_row + day
                if raw_dash:
                    checker.expect(f"{month}月{day}日 風向分類集合",
                                   sorted(daily[day-1]["wind_direction"]["counts"]), sorted(direction_order))
                for offset, code in enumerate(direction_order):
                    check_daily_or_monthly(
                        checker, f"{month}月{day}日", daily[day - 1],
                        f"wind_direction.counts.{code}",
                        expected_int_cell(sheet.cell_value(row, 1 + offset)),
                    )
                check_daily_or_monthly(
                    checker, f"{month}月{day}日", daily[day - 1],
                    "wind_direction.most_frequent",
                    expected_direction(sheet.cell_value(row, 18)),
                )
                check_daily_or_monthly(
                    checker, f"{month}月{day}日", daily[day - 1],
                    "wind_direction.total_count",
                    expected_int_cell(sheet.cell_value(row, 30)),
                )
            total_row = header_row + 32
            rate_row = header_row + 33
            if raw_dash:
                for field in ("counts","occurrence_rate_percent"):
                    checker.expect(f"{month}月 風向分類集合 {field}", sorted(monthly["wind_direction"][field]), sorted(direction_order))
            for offset, code in enumerate(direction_order):
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly,
                    f"wind_direction.counts.{code}",
                    expected_int_cell(sheet.cell_value(total_row, 1 + offset)),
                )
                check_daily_or_monthly(
                    checker, f"{month}月月別", monthly,
                    f"wind_direction.occurrence_rate_percent.{code}",
                    expected_numeric(sheet.cell_value(rate_row, 1 + offset)),
                )
            check_daily_or_monthly(
                checker, f"{month}月月別", monthly,
                "wind_direction.most_frequent",
                expected_direction(sheet.cell_value(total_row, 18)),
            )
            check_daily_or_monthly(
                checker, f"{month}月月別", monthly,
                "wind_direction.total_count",
                expected_int_cell(sheet.cell_value(total_row, 30)),
            )

    expected_month_dup_findings = [
        f for f in all_manifest_findings
        if f.get("quality_flag") == "source_duplicate_day_inconsistent"
    ] if month == 7 else []
    expected_month_header_findings = [
        f for f in all_manifest_findings
        if f.get("quality_flag") in HEADER_INCONSISTENCY_FLAGS
        and f.get("sheet_scope") == "monthly"
        and f.get("source_month") == month
    ]
    expected_month_legacy_findings = [
        f for f in all_manifest_findings
        if f.get("quality_flag") in LEGACY_FINDING_FLAGS and f.get("source_month") == month
    ]
    expected_month_all_findings = expected_month_dup_findings + expected_month_header_findings + expected_month_legacy_findings
    if any(f.get("quality_flag") == ANNUAL_BLANK_FLAG for f in matched_month_legacy_findings):
        checker.expect(f"{month}月 原資料集計0の品質フラグ",
                       monthly.get("quality_flags", {}).get("precipitation.total_mm"), "source_summary_no_numeric_daily_values")
    if source_paths or matched_month_legacy_findings:
        checker.expect(f"{month}月 旧帳票疑義の承認・原セル一致",
                       sorted(matched_month_legacy_findings, key=_finding_sort_key),
                       sorted(expected_month_legacy_findings, key=_finding_sort_key))
    raw_doc_month_findings = document.get("source_structure_findings", [])
    if isinstance(raw_doc_month_findings, list):
        checker.expect(
            f"{month}月 構造疑義全体の正本保持",
            sorted(raw_doc_month_findings, key=_finding_sort_key),
            sorted(expected_month_all_findings, key=_finding_sort_key),
        )
    if source_paths or matched_month_header_findings:
        checker.expect(
            f"{month}月 題字誤記の承認・原セル一致",
            sorted(matched_month_header_findings, key=_finding_sort_key),
            sorted(expected_month_header_findings, key=_finding_sort_key),
        )


def verify_annual_workbook_summaries(
    checker: Checker,
    station_id: str,
    year: int,
    source_paths: dict[str, Path],
) -> None:
    """年次集計シートの正本を原Excelと独立に照合する（AUD-01）。"""

    yaml_path = (
        REPOSITORY_ROOT
        / "data"
        / station_id
        / str(year)
        / "annual-workbook-summaries.yaml"
    )
    document = load_yaml_text(checked_path(REPOSITORY_ROOT, yaml_path).read_text(encoding="utf-8"))
    sheets = {
        (sheet["source_element"], sheet["sheet_name"]): sheet
        for sheet in document["annual_sheets"]
    }
    # 観測地点履歴（年次集計の単一地点・複数地点明示および矛盾キー拒否を検証。AUD-MOTOYAMA-02）。
    station_meta = load_station_metadata(station_id)
    expected_year_periods = resolve_year_location_periods(station_meta, year)
    dataset = document["dataset"]
    if expected_year_periods is not None:
        if len(expected_year_periods) == 1:
            if not (
                "location_period_id" not in dataset
                and (station_id, year) in LEGACY_ANNUAL_LOCATION_PERIOD_ID_OPTIONAL
            ):
                if "location_period_id" not in dataset:
                    checker.expect(
                        "年次 dataset.location_period_id 存在",
                        False,
                        True,
                    )
                else:
                    checker.expect(
                        "年次 dataset.location_period_id",
                        dataset.get("location_period_id"),
                        expected_year_periods[0]["id"],
                    )
            checker.expect(
                "年次 dataset.spans_multiple_location_periods 未設定",
                "spans_multiple_location_periods" in dataset,
                False,
            )
            checker.expect(
                "年次 dataset.location_periods 未設定",
                "location_periods" in dataset,
                False,
            )
        else:
            checker.expect(
                "年次 dataset.spans_multiple_location_periods",
                dataset.get("spans_multiple_location_periods"),
                True,
            )
            checker.expect(
                "年次 dataset.location_periods",
                dataset.get("location_periods"),
                expected_year_periods,
            )
            checker.expect(
                "年次 dataset.location_period_id 未設定",
                "location_period_id" in dataset,
                False,
            )
    else:
        for unexpected_key in ("location_period_id", "spans_multiple_location_periods", "location_periods"):
            checker.expect(
                f"年次 dataset.{unexpected_key} 未設定",
                unexpected_key in dataset,
                False,
            )
    # 観測開始来歴と要素別の品質フラグを独立検証する（AUD-MOTOYAMA-01）。
    start_event = observation_start_event(station_meta, year)
    per_element_start = _verify_quality_provenance(
        checker, "年次", dataset, start_event, year
    )
    for annual_sheet in document["annual_sheets"]:
        sheet_eid = annual_sheet.get("element_id")
        sheet_name = annual_sheet.get("sheet_name", "")
        if sheet_eid in per_element_start:
            el_first_date, el_first_hour = per_element_start[sheet_eid]
            el_first_month = int(el_first_date[5:7])
            for entry in annual_sheet.get("daily_values", []):
                expected_flag = None
                if entry.get("value") is not None:
                    if entry["date"] < el_first_date:
                        expected_flag = SUSPECTED_PLACEHOLDER_FLAG
                    elif entry["date"] == el_first_date and el_first_hour > 1:
                        expected_flag = PARTIAL_PERIOD_FLAG
                if expected_flag is not None:
                    checker.expect(
                        f"年次集計 {sheet_name} {entry['date']} quality_flag",
                        entry.get("quality_flag"),
                        expected_flag,
                    )
                else:
                    checker.expect(
                        f"年次集計 {sheet_name} {entry['date']} quality_flag 未設定",
                        "quality_flag" in entry,
                        False,
                    )
            for row in annual_sheet.get("summary_rows", []):
                label = row.get("label_ja")
                expected_qbm: dict[int, str] = {}
                if label is not None and not str(label).startswith("条件"):
                    for m, value in row.get("values_by_month", {}).items():
                        if value is None:
                            continue
                        if m < el_first_month:
                            expected_qbm[m] = SUSPECTED_PLACEHOLDER_FLAG
                        elif m == el_first_month:
                            expected_qbm[m] = PARTIAL_PERIOD_FLAG
                if expected_qbm:
                    checker.expect(
                        f"年次集計 {sheet_name} {label} quality_flags_by_month",
                        row.get("quality_flags_by_month"),
                        expected_qbm,
                    )
                else:
                    checker.expect(
                        f"年次集計 {sheet_name} {label} quality_flags_by_month 未設定",
                        "quality_flags_by_month" in row,
                        False,
                    )
            for row in annual_sheet.get("frequency_rows", []):
                expected_mqf = {
                    m: (
                        SUSPECTED_PLACEHOLDER_FLAG
                        if m < el_first_month
                        else PARTIAL_PERIOD_FLAG
                    )
                    for m, value in row.get("monthly_percent", {}).items()
                    if value is not None and m <= el_first_month
                }
                if expected_mqf:
                    checker.expect(
                        f"風向頻度 {row['direction']} monthly_quality_flags",
                        row.get("monthly_quality_flags"),
                        expected_mqf,
                    )
                else:
                    checker.expect(
                        f"風向頻度 {row['direction']} monthly_quality_flags 未設定",
                        "monthly_quality_flags" in row,
                        False,
                    )
                expected_aqf = (
                    SUSPECTED_PLACEHOLDER_FLAG
                    if row.get("annual_percent") is not None
                    else None
                )
                if expected_aqf is not None:
                    checker.expect(
                        f"風向頻度 {row['direction']} annual_quality_flag",
                        row.get("annual_quality_flag"),
                        expected_aqf,
                    )
                else:
                    checker.expect(
                        f"風向頻度 {row['direction']} annual_quality_flag 未設定",
                        "annual_quality_flag" in row,
                        False,
                    )
        else:
            for entry in annual_sheet.get("daily_values", []):
                checker.expect(
                    f"年次集計 {sheet_name} {entry['date']} quality_flag 未設定",
                    "quality_flag" in entry,
                    False,
                )
            for row in annual_sheet.get("summary_rows", []):
                checker.expect(
                    f"年次集計 {sheet_name} {row.get('label_ja')} quality_flags_by_month 未設定",
                    "quality_flags_by_month" in row,
                    False,
                )
            for row in annual_sheet.get("frequency_rows", []):
                checker.expect(
                    f"風向頻度 {row['direction']} monthly_quality_flags 未設定",
                    "monthly_quality_flags" in row,
                    False,
                )
                checker.expect(
                    f"風向頻度 {row['direction']} annual_quality_flag 未設定",
                    "annual_quality_flag" in row,
                    False,
                )
    manifest_path = REPOSITORY_ROOT / "metadata" / "sources" / f"{station_id}-{year}.yaml"
    manifest_for_annual = (
        load_yaml_text(checked_path(REPOSITORY_ROOT, manifest_path).read_text(encoding="utf-8"))
        if manifest_path.is_file()
        else {}
    )
    station_title_fragment = (
        station_meta.get("source", {}).get("workbook_title_fragment_ja")
        if isinstance(station_meta, dict)
        else None
    )
    manifest_shas = _manifest_sha_map(manifest_for_annual)
    source_shas = _source_sha_map(source_paths)
    all_manifest_findings_annual = validate_structure_findings_collection(
        checker,
        manifest_for_annual,
        label="年次集計 マニフェスト",
        year=year,
        target_scope="manifest",
        manifest_sha_by_element=manifest_shas,
        source_sha_by_element=source_shas,
        station_title_fragment=station_title_fragment,
    )
    validate_structure_findings_collection(
        checker,
        document,
        label="年次集計 年次正本",
        year=year,
        target_scope="annual",
        manifest_sha_by_element=manifest_shas,
        source_sha_by_element=source_shas,
        station_title_fragment=station_title_fragment,
    )
    all_annual_manifest_findings = [
        f for f in all_manifest_findings_annual
        if f.get("quality_flag") in HEADER_INCONSISTENCY_FLAGS
        and f.get("sheet_scope") == "annual"
    ]
    matched_annual_header_findings: list[dict[str, Any]] = []

    for source_element, path in source_paths.items():
        actual_sha = hashlib.sha256(path.read_bytes()).hexdigest() if path.is_file() else ""
        workbook = xlrd.open_workbook(path)
        for index in range(12, workbook.nsheets):
            sheet = workbook.sheet_by_index(index)
            if station_title_fragment is not None:
                title_cell = str(sheet.cell_value(0, 0)).strip()
                station_ok = (
                    title_cell == station_title_fragment
                    or (
                        title_cell.startswith(station_title_fragment)
                        and len(title_cell) > len(station_title_fragment)
                    )
                )
                if not station_ok and legacy_annual_identity(workbook, sheet, station_title_fragment, source_element, year):
                    station_ok = True
                if not station_ok:
                    listing_match = match_listing_attribution(
                        all_annual_manifest_findings, sheet, station_title_fragment,
                        source_element, year, actual_sha)
                    if listing_match is not None:
                        matched_annual_header_findings.append(listing_match)
                        station_ok = True
                if not station_ok:
                    matched_title = find_verified_header_finding(
                        all_annual_manifest_findings,
                        source_element=source_element,
                        sheet_scope="annual",
                        source_sheet=sheet.name,
                        quality_flag="source_annual_sheet_station_title_inconsistent",
                        actual_sha256=actual_sha,
                        sheet=sheet,
                        year=year,
                        station_title_fragment=station_title_fragment,
                    )
                    checker.expect(
                        f"年次集計 {source_element} {sheet.name} 題字観測所名（承認済み例外含む）",
                        matched_title is not None,
                        True,
                    )
                    if matched_title is not None:
                        matched_annual_header_findings.append(matched_title)
            title_values = [sheet.cell_value(0, column) for column in range(sheet.ncols)]
            if float(year) not in title_values:
                matched_year = find_verified_header_finding(
                    all_annual_manifest_findings,
                    source_element=source_element,
                    sheet_scope="annual",
                    source_sheet=sheet.name,
                    quality_flag="source_header_year_inconsistent",
                    actual_sha256=actual_sha,
                    sheet=sheet,
                    year=year,
                )
                checker.expect(
                    f"年次集計 {source_element} {sheet.name} 題字年（承認済み例外含む）",
                    matched_year is not None,
                    True,
                )
                if matched_year is not None:
                    matched_annual_header_findings.append(matched_year)
            record = sheets.get((source_element, sheet.name))
            checker.expect(
                f"年次集計 {source_element} {sheet.name} 存在",
                record is not None,
                True,
            )
            if record is None:
                continue
            if sheet.ncols > 13 and str(sheet.cell_value(2, 13)).strip() == "全年":
                rows = {row["direction"]: row for row in record["frequency_rows"]}
                # 月別出現率の合計が全月ほぼ100%の場合にだけ単純平均の
                # 再計算照合を行う（2014年の観測開始前月は合計119%の
                # プレースホルダ値であり、集計方法を確認できない）。
                monthly_sums = [
                    sum(
                        float(sheet.cell_value(row, month))
                        for row in range(3, sheet.nrows)
                        if isinstance(sheet.cell_value(row, 0), str)
                        and sheet.cell_value(row, 0).strip()
                        not in ("", "風向")
                        and isinstance(sheet.cell_value(row, month), (int, float))
                    )
                    for month in range(1, 13)
                ]
                simple_mean_applicable = all(
                    abs(total - 100.0) <= 1e-6 for total in monthly_sums
                )
                for row in range(3, sheet.nrows):
                    label = sheet.cell_value(row, 0)
                    if not isinstance(label, str) or not label.strip():
                        continue
                    if label.strip() == "風向":
                        continue
                    entry = rows[label.strip()]
                    for month in range(1, 13):
                        expected_value, expected_flag, _ = expected_numeric(
                            sheet.cell_value(row, month)
                        )
                        checker.expect(
                            f"風向頻度 {label.strip()} {month}月",
                            entry["monthly_percent"][month],
                            expected_value,
                        )
                        checker.expect(
                            f"風向頻度 {label.strip()} {month}月フラグ",
                            entry.get("monthly_flags", {}).get(month),
                            expected_flag,
                        )
                    expected_value, expected_flag, _ = expected_numeric(
                        sheet.cell_value(row, 13)
                    )
                    checker.expect(
                        f"風向頻度 {label.strip()} 全年",
                        entry["annual_percent"],
                        expected_value,
                    )
                    checker.expect(
                        f"風向頻度 {label.strip()} 全年フラグ",
                        entry.get("annual_flag"),
                        expected_flag,
                    )
                    # 全年値は月別出現率の単純平均であり、日数・総数で
                    # 加重した年間出現率ではない（AUD-01b）。
                    # 欠測月（'-' 等の非数値表記）を含む場合は単純平均の再計算対象外とし、
                    # 数値変換を行う前にスキップする。
                    if not simple_mean_applicable:
                        continue
                    monthly = [
                        float(sheet.cell_value(row, month))
                        for month in range(1, 13)
                    ]
                    checker.expect_close(
                        f"風向頻度 {label.strip()} 全年（月別単純平均の再計算）",
                        entry["annual_percent"],
                        sum(monthly) / len(monthly),
                        1e-12,
                    )
                continue
            daily = {entry["date"]: entry for entry in record["daily_values"]}
            summary_rows = record["summary_rows"]
            summary_index = 0
            preceding_label: str | None = None
            for row in range(3, sheet.nrows):
                label = sheet.cell_value(row, 0)
                day = (
                    int(label)
                    if isinstance(label, (int, float))
                    and float(label).is_integer()
                    and 1 <= int(label) <= 31
                    else None
                )
                if day is not None:
                    for month in range(1, 13):
                        if day > calendar.monthrange(year, month)[1]:
                            continue
                        date_text = f"{year}-{month:02d}-{day:02d}"
                        entry = daily[date_text]
                        expected_value, expected_flag, expected_raw = (
                            expected_numeric(sheet.cell_value(row, month))
                        )
                        # 文字列の原表記は年次シートでは値として保持される場合がある
                        if (
                            expected_flag == "unrecognized_source_value"
                            and isinstance(sheet.cell_value(row, month), str)
                        ):
                            expected_value = sheet.cell_value(row, month).strip()
                            expected_flag = None
                            expected_raw = sheet.cell_value(row, month)
                        check_cell(
                            checker,
                            f"年次集計 {sheet.name} {date_text}",
                            entry["value"],
                            entry.get("flag"),
                            entry.get("raw_value"),
                            (expected_value, expected_flag, expected_raw),
                        )
                    continue
                if isinstance(label, str) and label.strip():
                    if label.strip() == "日":
                        continue
                    expected_label: str | None = label.strip()
                elif (label == "" or label is None or (
                    isinstance(label, str) and not label.strip()
                )) and any(
                    sheet.cell_value(row, month) != ""
                    for month in range(1, 13)
                ):
                    # 行見出しのない条件式などの行（AUD-01a）。
                    expected_label = None
                else:
                    continue
                summary = summary_rows[summary_index]
                summary_index += 1
                checker.expect(
                    f"年次集計 {sheet.name} 行ラベル{summary_index}",
                    summary["label_ja"],
                    expected_label,
                )
                if expected_label is None:
                    checker.expect(
                        f"年次集計 {sheet.name} 行見出しなし行の原資料行位置"
                        f"{summary_index}",
                        summary.get("source_row"),
                        row + 1,
                    )
                    checker.expect(
                        f"年次集計 {sheet.name} 行見出しなし行の直前見出し"
                        f"{summary_index}",
                        summary.get("preceding_label_ja"),
                        preceding_label,
                    )
                row_name = expected_label or f"行見出しなし（{row + 1}行目）"
                for month in range(1, 13):
                    raw_cell = sheet.cell_value(row, month)
                    expected_value, expected_flag, expected_raw = (
                        expected_numeric(raw_cell)
                    )
                    if (
                        expected_flag == "unrecognized_source_value"
                        and isinstance(raw_cell, str)
                    ):
                        expected_value = raw_cell.strip()
                        expected_flag = None
                        expected_raw = raw_cell
                    check_cell(
                        checker,
                        f"年次集計 {sheet.name} {row_name} {month}月",
                        summary["values_by_month"][month],
                        summary.get("flags_by_month", {}).get(month),
                        summary.get("raw_values_by_month", {}).get(month),
                        (expected_value, expected_flag, expected_raw),
                    )
                if expected_label is not None:
                    preceding_label = expected_label
            checker.expect(
                f"年次集計 {sheet.name} 集計行数",
                summary_index,
                len(summary_rows),
            )
            if source_element == "precipitation":
                labels = [row["label_ja"] for row in summary_rows]
                for label in (
                    "降水量階級別日数", "1mm以上", "10mm以上", "30mm以上"
                ):
                    checker.expect(
                        f"年次集計 {sheet.name} 階級行 {label} 件数",
                        labels.count(label), 0 if legacy_annual_precipitation_no_classes(sheet, year) else 1,
                    )
    raw_doc_annual_findings = document.get("source_structure_findings", [])
    if isinstance(raw_doc_annual_findings, list):
        checker.expect(
            "年次集計 構造疑義全体の正本保持",
            sorted(raw_doc_annual_findings, key=_finding_sort_key),
            sorted(all_annual_manifest_findings, key=_finding_sort_key),
        )
    if source_paths or matched_annual_header_findings:
        checker.expect(
            "年次集計 題字誤記の承認・原セル一致",
            sorted(matched_annual_header_findings, key=_finding_sort_key),
            sorted(all_annual_manifest_findings, key=_finding_sort_key),
        )


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="その他の観測所の正本YAMLを原Excelと照合する。"
    )
    parser.add_argument("--station", required=True)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--month", type=int, choices=range(1, 13))
    parser.add_argument("--source-directory", type=Path)
    parser.add_argument("--download-missing", action="store_true")
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    validate_station_id(arguments.station)
    validate_year(arguments.year)
    manifest_path = (
        REPOSITORY_ROOT
        / "metadata"
        / "sources"
        / f"{arguments.station}-{arguments.year}.yaml"
    )
    manifest = load_yaml_text(checked_path(REPOSITORY_ROOT, manifest_path).read_text(encoding="utf-8"))
    collection = manifest["source_collection"]
    if collection["station_id"] != arguments.station or collection["year"] != arguments.year:
        raise ValueError("Manifest station/year mismatch")
    source_directory = arguments.source_directory or (
        REPOSITORY_ROOT
        / "build"
        / f"source-{arguments.station}-{arguments.year}"
    )
    source_directory = checked_write_path(REPOSITORY_ROOT, source_directory, "build")
    seen_urls: dict[str, str] = {}
    seen_elements = set()
    for entry in manifest["files"]:
        element = entry["element"]
        if element not in {"temperature", "humidity", "precipitation", "wind_speed", "wind_direction"} or element in seen_elements:
            raise ValueError(f"Unknown or duplicate source element: {element!r}")
        seen_elements.add(element)
        validate_official_url(entry["url"])
        if entry["url"] in seen_urls:
            raise ValueError(
                f"要素 {seen_urls[entry['url']]} と {entry['element']} が"
                f"同一URLを指しています: {entry['url']}"
            )
        seen_urls[entry["url"]] = entry["element"]
    source_directory.mkdir(parents=True, exist_ok=True)
    source_paths: dict[str, Path] = {}
    for entry in manifest["files"]:
        path = checked_path(REPOSITORY_ROOT, source_directory / f"{entry['element']}.xls")
        if not path.exists():
            if not arguments.download_missing:
                raise FileNotFoundError(f"Source file is missing: {path}")
            download_verified_source(REPOSITORY_ROOT, path, entry["url"], entry["sha256"])
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        if digest != entry["sha256"]:
            raise ValueError(f"SHA-256 mismatch for {path.name}")
        source_paths[entry["element"]] = path

    checker = Checker()
    months = [arguments.month] if arguments.month else list(range(1, 13))
    for month in months:
        verify_month(
            checker, arguments.station, arguments.year, month, source_paths
        )
    if arguments.month is None:
        verify_annual_workbook_summaries(
            checker, arguments.station, arguments.year, source_paths
        )
    print(f"照合件数: {checker.checked}")
    print(f"不一致: {len(checker.mismatches)}")
    for mismatch in checker.mismatches[:50]:
        print(f"  {mismatch}")
    return 1 if checker.mismatches else 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, TypeError, ValueError, xlrd.XLRDError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
