#!/usr/bin/env python3
"""その他の観測所の年別Excelを、観測所IDと年を指定して月別YAMLへ変換する。

対象は公式「その他の観測所」一覧で公開される気温・湿度・降水量・風速・
風向の年別帳票である。観測所固有の情報は
metadata/stations/<station_id>.yaml、原ファイルのURLとSHA-256は
metadata/sources/<station_id>-<year>.yaml から読む。

原資料の値を解釈しすぎないことを重視する。空欄・ハイフン・欠測・
三連アスタリスクは0とみなさず、nullと来歴フラグに分けて保存する。
時刻別観測値（observations）、日別集計（daily_summaries）、
月別集計（monthly_summary）は分けて保存する。帳票の題字・見出し・
シート構成が想定と異なる場合は、取り違えを疑って処理を停止する。

要素別帳票の年次集計シート（平均気温・旬平均・風向頻度など）は
月シート集計と集計方法が異なる場合があるため、上書き・統合せず、
年単位の正本 annual-workbook-summaries.yaml へ出典と集計方法を
明示して分けて保存する（AUD-01）。
"""

from __future__ import annotations

import argparse
import calendar
import re
import unicodedata
import hashlib
import math
import statistics
import sys
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any

import xlrd
import yaml

if __package__:
    from .source_yaml import load_yaml_text
else:
    from source_yaml import load_yaml_text

from verify_cross_station import annotate_registered_findings
from other_station_legacy_findings import LEGACY_FINDING_FLAGS, FOOTER_FLAG, DUPLICATE_FLAG, ANNUAL_BLANK_FLAG, WIND_HEADING_FLAG, SOURCE_DASH_CATEGORY, match_legacy_findings, validate_legacy_finding
from other_station_legacy_layout import legacy_monthly_identity, legacy_annual_identity, temperature_minimum_columns, wind_speed_columns, legacy_annual_precipitation_no_classes
from other_station_legacy_layout import UNNAMED_STATION_FLAG, validate_listing_attribution, match_listing_attribution
from other_station_safety import checked_path, checked_write_path, validate_station_id, validate_year, validate_official_url, download_verified_source


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
GENERATOR_PATH = "scripts/import_other_station_year.py"
SOURCE_PERIOD_ID = "other_stations_current_workbooks"
HOURS = list(range(1, 25))

HEADER_INCONSISTENCY_FLAGS = frozenset({
    "source_annual_sheet_station_title_inconsistent",
    "source_header_year_inconsistent",
    UNNAMED_STATION_FLAG,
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


def match_approved_header_finding(
    approved: list[dict[str, Any]] | None,
    *,
    source_element: str,
    sheet_scope: str,
    source_sheet: str,
    quality_flag: str,
    source_sha256: str,
    sheet: Any,
    source_month: int | None = None,
) -> dict[str, Any] | None:
    """承認済み題字誤記から出典SHA-256・シート・セル・原表記が完全一致する1件を返す。"""
    if not approved:
        return None
    matches: list[dict[str, Any]] = []
    for finding in approved:
        if finding.get("quality_flag") != quality_flag:
            continue
        if finding.get("approval_status") != "owner_approved":
            continue
        if finding.get("source_element") != source_element:
            continue
        if finding.get("sheet_scope") != sheet_scope:
            continue
        if finding.get("source_sheet") != source_sheet:
            continue
        if source_month is not None and finding.get("source_month") != source_month:
            continue
        if finding.get("source_sha256") != source_sha256:
            continue
        row, col = parse_a1_cell(finding.get("source_cell"))
        if row != 0 or col >= sheet.ncols:
            continue
        actual_raw = sheet.cell_value(row, col)
        expected_raw = finding.get("raw_value")
        if isinstance(expected_raw, (int, float)) and isinstance(actual_raw, (int, float)):
            raw_equal = float(actual_raw) == float(expected_raw)
        else:
            raw_equal = actual_raw == expected_raw
        if raw_equal:
            matches.append(finding)
    if len(matches) > 1:
        raise ValueError(
            f"承認済み題字誤記が重複一致しました: {source_element} {source_sheet!r} {quality_flag}"
        )
    return matches[0] if matches else None

# 出典マニフェストの要素キー -> 正本YAMLの要素ID・帳票題字・日別集計の見出し。
ELEMENT_SPECS: dict[str, dict[str, Any]] = {
    "temperature": {
        "element_id": "temperature_c",
        "title_fragment": "気温",
        "daily_headers": {25: "日平均", 26: "最高", 27: "時刻1", 28: "最低", 29: "時刻2"},
    },
    "humidity": {
        "element_id": "relative_humidity_percent",
        "title_fragment": "湿度",
        "daily_headers": {25: "日平均", 26: "最小", 27: "時刻1", 28: "日"},
    },
    "precipitation": {
        "element_id": "precipitation_mm",
        "title_fragment": "降水量",
        "daily_headers": {
            25: "日合計",
            26: "日",
            27: "一時間",
            28: "時刻1",
            29: "日",
            30: "十分間",
            31: "時刻2",
        },
    },
    "wind_speed": {
        "element_id": "wind_speed_m_s",
        "title_fragment": "風速",
        "daily_headers": {
            25: "日平均",
            26: "最大十分間風速",
            29: "最大瞬間風速",
        },
    },
    "wind_direction": {
        "element_id": "wind_direction",
        "title_fragment": "風向",
        "daily_headers": {},
    },
}

# この形式の帳票で提供されない要素。欠測とは区別して記録する。
NOT_PROVIDED_ELEMENTS = [
    "station_pressure_hpa",
    "sea_level_pressure_hpa",
    "global_solar_radiation_mj_m2",
    "sunshine_duration_h",
    "dew_point_temperature_c",
    "weather_code",
]

# 正本が扱う全要素。提供対象外の判定は観測所・年ごとに
# 実際に提供された要素との差分で動的に行う（AUD-04）。
# 例：降水量のみ提供される年では、気温・湿度・風速・風向も
# not_available_for_period として記録される。
ALL_ELEMENT_IDS = [
    spec["element_id"] for spec in ELEMENT_SPECS.values()
] + NOT_PROVIDED_ELEMENTS

WIND_DIRECTION_CODES = {
    "北": "N",
    "北北東": "NNE",
    "北東": "NE",
    "東北東": "ENE",
    "東": "E",
    "東南東": "ESE",
    "南東": "SE",
    "南南東": "SSE",
    "南": "S",
    "南南西": "SSW",
    "南西": "SW",
    "西南西": "WSW",
    "西": "W",
    "西北西": "WNW",
    "北西": "NW",
    "北北西": "NNW",
    "静穏": "CALM",
}
WIND_DIRECTION_ORDER = list(WIND_DIRECTION_CODES.values())

# 日の重複欄の既知の誤記（AUD-07-02）。2013〜2019年の7月降水量
# シートで、列29の16日行に15と記録されている（2013年分は2026-12-27の
# 試行採録で原Excelを確認して追加）。これ以外の重複欄の不一致は
# 未知の構造不一致として停止し、見逃さない。
KNOWN_DUPLICATE_DAY_EXCEPTIONS = {
    ("juo-community-center", year, 7, "precipitation", 29, 16, 15)
    for year in range(2013, 2020)
}

# 降水量階級別日数の行ラベルと正本キー（AUD-07-01）。最下階級は
# 「0.0mm以上」か「0.5mm以上」のどちらか一方だけが存在し、残りの
# 1.0mm・10mm・30mm以上は必須である。欠落・重複・未知の階級行は
# 帳票構造の不一致として停止する。
PRECIPITATION_CLASS_LABELS = {
    "日降水量0.0mm以上": "at_least_0mm_days",
    "日降水量0.5mm以上": "at_least_0_5mm_days",
    "日降水量1.0mm以上": "at_least_1mm_days",
    "日降水量10mm以上": "at_least_10mm_days",
    "日降水量30mm以上": "at_least_30mm_days",
}
PRECIPITATION_LOWEST_CLASS_LABELS = (
    "日降水量0.0mm以上",
    "日降水量0.5mm以上",
)
# 年次集計シート（年降水量）の階級別日数行。月シートと異なり
# 最下階級の行はなく、見出し行と1mm・10mm・30mm以上の3行である。
ANNUAL_PRECIPITATION_CLASS_LABELS = (
    "降水量階級別日数",
    "1mm以上",
    "10mm以上",
    "30mm以上",
)

SUSPECTED_PLACEHOLDER_FLAG = "suspected_placeholder_pre_observation"
PARTIAL_PERIOD_FLAG = "aggregate_includes_pre_observation_period"


@dataclass(frozen=True)
class SourceCell:
    """原Excelの1セルから得た値と、特殊表現を示すフラグ。"""

    value: Any
    flag: str | None = None
    raw_value: Any = None
    has_raw_value: bool = False


@dataclass
class MonthExtraction:
    """1要素・1か月分の抽出結果。"""

    source_element: str
    element_id: str
    station_id: str | None = None
    hourly: dict[tuple[int, int], SourceCell] = field(default_factory=dict)
    daily: list[dict[str, Any]] = field(default_factory=list)
    daily_flags: list[dict[str, str]] = field(default_factory=list)
    daily_raw: list[dict[str, Any]] = field(default_factory=list)
    monthly: dict[str, Any] = field(default_factory=dict)
    monthly_flags: dict[str, str] = field(default_factory=dict)
    monthly_raw: dict[str, Any] = field(default_factory=dict)
    notes: list[str] = field(default_factory=list)
    recompute_checks: list[tuple[str, int, int]] = field(default_factory=list)
    approved_structure_findings: list[dict[str, Any]] = field(default_factory=list)
    source_structure_findings: list[dict[str, Any]] = field(default_factory=list)


# ==========================================
# Source acquisition and integrity
# ==========================================


def sha256_digest(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source_file:
        for block in iter(lambda: source_file.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def load_yaml(path: Path) -> dict[str, Any]:
    path = checked_path(REPOSITORY_ROOT, path)
    if not path.exists():
        raise FileNotFoundError(f"必要なファイルがありません: {path}")
    return load_yaml_text(path.read_text(encoding="utf-8"))


def prepare_source_files(
    manifest: dict[str, Any],
    source_directory: Path,
    download_missing: bool,
) -> tuple[dict[str, Path], list[dict[str, str]]]:
    """必要なExcelを揃え、マニフェストのSHA-256と照合する。"""

    # 複数要素が同一URLを指すマニフェストは、リンクの貼り間違いを
    # 疑って取得前に停止する（AUD-03）。
    seen_urls: dict[str, str] = {}
    seen_elements: set[str] = set()
    for source_entry in manifest["files"]:
        element = source_entry["element"]
        url = source_entry["url"]
        if element in seen_elements:
            raise ValueError(f"出典マニフェストで要素 {element} が重複しています。")
        seen_elements.add(element)
        if url in seen_urls:
            raise ValueError(
                f"要素 {seen_urls[url]} と {element} が同一URLを指しています: "
                f"{url}。リンクの貼り間違いを疑い、取り込みを停止します。"
            )
        seen_urls[url] = element

    for source_entry in manifest["files"]:
        validate_official_url(source_entry["url"])
    source_directory = checked_write_path(REPOSITORY_ROOT, source_directory, "build")
    source_directory.mkdir(parents=True, exist_ok=True)
    source_paths: dict[str, Path] = {}
    verification_rows: list[dict[str, str]] = []

    for source_entry in manifest["files"]:
        source_element = source_entry["element"]
        if source_element not in ELEMENT_SPECS:
            raise ValueError(
                f"未知の要素 {source_element!r} です。帳票構造を確認するまで"
                "取り込みを保留します。"
            )
        source_path = checked_path(REPOSITORY_ROOT, source_directory / f"{source_element}.xls")
        if not source_path.exists():
            if not download_missing:
                raise FileNotFoundError(
                    f"Source file is missing: {source_path}. "
                    "Use --download-missing to retrieve it from the manifest URL."
                )
            download_verified_source(REPOSITORY_ROOT, source_path, source_entry["url"], source_entry["sha256"])

        actual_digest = sha256_digest(source_path)
        if actual_digest != source_entry["sha256"]:
            raise ValueError(
                f"SHA-256 mismatch for {source_path.name}: "
                f"expected {source_entry['sha256']}, got {actual_digest}"
            )
        source_paths[source_element] = source_path
        verification_rows.append(
            {
                "element": source_element,
                "file": source_path.name,
                "sha256": actual_digest,
                "status": "verified",
            }
        )
    return source_paths, verification_rows


# ==========================================
# Cell conversion helpers
# ==========================================


def is_blank(value: Any) -> bool:
    return value is None or value == "" or (
        isinstance(value, float) and math.isnan(value)
    )


def source_cell(value: Any, *, integer: bool = False) -> SourceCell:
    """特殊表現を0へ変換せず、値とフラグへ分離する。"""

    if is_blank(value):
        return SourceCell(None, "source_blank")
    if isinstance(value, str):
        normalized = value.strip()
        if normalized == "":
            return SourceCell(None, "source_whitespace", value, True)
        if normalized == "-":
            return SourceCell(None, "source_dash", value, True)
        if normalized == "***":
            return SourceCell(None, "source_triple_asterisk", value, True)
        if normalized == "欠測":
            return SourceCell(None, "source_missing", value, True)
        return SourceCell(normalized, raw_value=value, has_raw_value=True)
    if isinstance(value, (int, float)):
        return SourceCell(int(value) if integer else float(value))
    raise TypeError(f"Unsupported Excel cell value: {value!r}")


def numeric_cell(value: Any) -> SourceCell:
    cell = source_cell(value)
    if cell.value is None or isinstance(cell.value, (int, float)):
        return cell
    raw_value = cell.raw_value if cell.has_raw_value else cell.value
    return SourceCell(None, "unrecognized_source_value", raw_value, True)


def legacy_integer_summary_cell(value: Any) -> SourceCell:
    """Integer summary values with explicit unknown legacy tokens."""
    if isinstance(value, str) and value.strip() in {"xx", "****"}:
        return SourceCell(None, "unrecognized_source_value", value, True)
    return source_cell(value, integer=True)


def direction_cell(value: Any) -> SourceCell:
    cell = source_cell(value)
    if cell.value is None:
        return cell
    if cell.value not in WIND_DIRECTION_CODES:
        raw_value = cell.raw_value if cell.has_raw_value else cell.value
        return SourceCell(None, "unrecognized_source_value", raw_value, True)
    return SourceCell(WIND_DIRECTION_CODES[cell.value])


def time_cell(value: Any) -> SourceCell:
    """極値の発生時刻。文字列は原表記のまま、数値は数値のまま保持する。"""

    cell = source_cell(value)
    if cell.value is None:
        return cell
    if isinstance(cell.value, str):
        return SourceCell(cell.value)
    # 時刻欄に数値が入っている場合は解釈せず、そのまま記録する。
    return SourceCell(cell.value)


def integer_cell(sheet: xlrd.sheet.Sheet, row: int, column: int) -> int | None:
    value = sheet.cell_value(row, column)
    if isinstance(value, (int, float)) and float(value).is_integer():
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def put(
    target: dict[str, Any],
    flags: dict[str, str],
    raw: dict[str, Any],
    path: str,
    cell: SourceCell,
) -> None:
    """ドット区切りパスへ値を置き、フラグと原表記を同じパスで記録する。"""

    keys = path.split(".")
    node = target
    for key in keys[:-1]:
        node = node.setdefault(key, {})
    node[keys[-1]] = cell.value
    if cell.flag is not None:
        flags[path] = cell.flag
        if cell.has_raw_value:
            raw[path] = cell.raw_value


def put_hourly_aggregate(
    target: dict[str, Any],
    flags: dict[str, str],
    raw: dict[str, Any],
    path_prefix: str,
    hour: int,
    cell: SourceCell,
) -> None:
    """時刻別月集計を整数キーで置き、フラグはドットパスで記録する。"""

    put(target, flags, raw, f"{path_prefix}.{hour}", cell)
    node = target
    for key in path_prefix.split("."):
        node = node[key]
    node[hour] = node.pop(str(hour))


# ==========================================
# Workbook structure validation
# ==========================================


def resolve_month_sheet(
    workbook: xlrd.Book,
    month: int,
    path: Path,
) -> xlrd.sheet.Sheet:
    """正規化シート名（{month}月）で一意に月シートを解決する。

    例：北部消防署2019年湿度ファイルのように11月と12月のタブ順序が
    入れ替わっている場合でも、シート名の一意一致で安全に取得する。
    """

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


def open_month_sheet(
    path: Path,
    month: int,
    year: int,
    source_element: str,
    station_title_fragment: str,
    approved_structure_findings: list[dict[str, Any]] | None = None,
    matched_header_findings: list[dict[str, Any]] | None = None,
) -> tuple[xlrd.sheet.Sheet, int]:
    """月シートを開き、題字・年月・時刻見出しを検証して日行の開始行を返す。"""

    workbook = xlrd.open_workbook(path)
    if workbook.nsheets < 12:
        raise ValueError(
            f"{path.name}: 月シートが12枚未満です（{workbook.nsheets}枚）。"
            "取り込みを保留します。"
        )
    sheet = resolve_month_sheet(workbook, month, path)
    spec = ELEMENT_SPECS[source_element]

    if str(sheet.cell_value(0, 0)).strip() != station_title_fragment and not legacy_monthly_identity(workbook, sheet, station_title_fragment, source_element, year, month):
        matched = match_listing_attribution(
            approved_structure_findings, sheet, station_title_fragment, source_element,
            year, hashlib.sha256(path.read_bytes()).hexdigest(), month)
        if matched is None:
            raise ValueError(f"{path.name} {sheet.name!r}: 題字の観測所名が一致しません")
        if matched_header_findings is not None:
            matched_header_findings.append(matched)
    if spec["title_fragment"] not in str(sheet.cell_value(0, 1)):
        raise ValueError(
            f"{path.name} {sheet.name!r}: 題字に要素名"
            f"{spec['title_fragment']!r}がありません: {sheet.cell_value(0, 1)!r}"
        )
    title_values = [sheet.cell_value(0, column) for column in range(sheet.ncols)]
    if float(month) not in title_values:
        raise ValueError(
            f"{path.name} {sheet.name!r}: 題字の年月が{year}年{month}月と"
            f"一致しません: {title_values!r}"
        )
    if float(year) not in title_values:
        actual_sha = hashlib.sha256(path.read_bytes()).hexdigest()
        matched = match_approved_header_finding(
            approved_structure_findings,
            source_element=source_element,
            sheet_scope="monthly",
            source_sheet=sheet.name,
            quality_flag="source_header_year_inconsistent",
            source_sha256=actual_sha,
            sheet=sheet,
            source_month=month,
        )
        if matched is None:
            raise ValueError(
                f"{path.name} {sheet.name!r}: 題字の年月が{year}年{month}月と"
                f"一致しません: {title_values!r}"
            )
        if matched_header_findings is not None:
            matched_header_findings.append(matched)

    header_row = None
    for row in range(min(4, sheet.nrows)):
        if [integer_cell(sheet, row, column) for column in range(1, 25)] == HOURS:
            header_row = row
            break
    if header_row is None:
        raise ValueError(
            f"{path.name} {sheet.name!r}: 1時から24時の見出し行が見つかりません。"
        )

    daily_headers = spec["daily_headers"]
    if source_element == "temperature" and temperature_minimum_columns(sheet, header_row, year)[2] is not None:
        daily_headers = {25:"日平均",26:"最高",27:"時刻1",28:"日",29:"最低",30:"時刻2"}
    if source_element == "wind_speed" and wind_speed_columns(sheet, header_row, year)[3] is not None:
        daily_headers = {25:"日平均",26:"最大十分間風速",30:"最大瞬間風速"}
    for column, expected in daily_headers.items():
        actual = str(sheet.cell_value(header_row, column)).strip()
        if actual != expected:
            raise ValueError(
                f"{path.name} {sheet.name!r}: 日別集計の見出し（列{column}）が"
                f"{expected!r}ではありません: {actual!r}"
            )

    # 風速帳票だけ見出しが2行あり、日行はその次の行から始まる。
    start_row = header_row + 2 if source_element == "wind_speed" else header_row + 1
    days_in_month = calendar.monthrange(year, month)[1]
    for day in range(1, days_in_month + 1):
        if integer_cell(sheet, start_row + day - 1, 0) != day:
            raise ValueError(
                f"{path.name} {sheet.name!r}: {day}日の行が想定位置にありません。"
            )
    return sheet, start_row


def footer_row(sheet: xlrd.sheet.Sheet, label: str) -> int:
    for row in range(sheet.nrows):
        if str(sheet.cell_value(row, 0)).strip() == label:
            return row
    raise ValueError(f"{sheet.name!r}: 行 {label!r} が見つかりません")


def validate_precipitation_class_labels(
    present_labels: list[str],
) -> dict[str, str]:
    """降水量階級別日数の行が欠落なく揃っているか検証する（AUD-07-01）。

    階級行が1行でも欠けると採録項目が黙って消えるため、最下階級
    （0.0mm以上／0.5mm以上のどちらか一方）と1.0mm・10mm・30mm以上が
    各1行だけ存在することを必須とし、未知の階級行も停止する。
    """

    class_labels = [
        label
        for label in present_labels
        if label.startswith("日降水量") and label.endswith("以上")
    ]
    unknown = [
        label for label in class_labels if label not in PRECIPITATION_CLASS_LABELS
    ]
    if unknown:
        raise ValueError(
            f"未知の降水量階級別日数の行があります: {unknown}。"
            "帳票構造を確認するまで取り込みを保留します。"
        )
    duplicated = sorted(
        {label for label in class_labels if class_labels.count(label) > 1}
    )
    if duplicated:
        raise ValueError(
            f"降水量階級別日数の行が重複しています: {duplicated}。"
            "帳票構造を確認するまで取り込みを保留します。"
        )
    lowest = [
        label for label in PRECIPITATION_LOWEST_CLASS_LABELS if label in class_labels
    ]
    if len(lowest) != 1:
        raise ValueError(
            "降水量階級別日数の最下階級（日降水量0.0mm以上／"
            f"日降水量0.5mm以上）が{len(lowest)}行あります（1行が必須）。"
            "欠落または重複を疑い、取り込みを保留します。"
        )
    required = [
        "日降水量1.0mm以上",
        "日降水量10mm以上",
        "日降水量30mm以上",
    ]
    missing = [label for label in required if label not in class_labels]
    if missing:
        raise ValueError(
            f"降水量階級別日数の行が欠落しています: {missing}。"
            "取り込みを保留します。"
        )
    return {
        label: PRECIPITATION_CLASS_LABELS[label]
        for label in [*lowest, *required]
    }


def check_duplicate_day(
    extraction: MonthExtraction,
    *,
    year: int,
    month: int,
    source_element: str,
    column: int,
    day: int,
    duplicate: int | None,
    station_id: str | None = None,
    source_sheet: Any = None,
    source_row: int | None = None,
) -> None:
    """日の重複欄を検証する（AUD-07-02）。

    既知の誤記（2013〜2019年7月降水量・列29・16日行の15）だけを
    注記して行位置の日付で採録し、それ以外の不一致は未知の構造
    不一致として停止する。受入済み2014〜2019年分の注記文は
    再生成しても変わらないよう従来表記を維持する。
    """

    if duplicate == day:
        return
    if source_sheet is not None and any(
        f.get("quality_flag") == DUPLICATE_FLAG and f["source_element"] == source_element
        and f["source_cell"] == f"AA{source_row+1}" and column == 26
        and f["raw_value"] == source_sheet.cell_value(source_row,column)
        and f["expected_value"] == day
        for f in extraction.source_structure_findings
    ):
        return
    if duplicate is None and source_element == "precipitation":
        # 降水量の日の重複欄は、対応する極値がない日などに空欄になる
        # 通常形であり、不一致とは扱わない。
        return
    # 出典版別の承認済み構造疑義は、観測所・年・出典版SHA・原セルが完全一致する場合のみ許容する。
    effective_station_id = station_id if station_id is not None else extraction.station_id
    if (month, source_element, column, day, duplicate, source_row) == (7, "precipitation", 29, 16, 15, 18) and source_sheet is not None:
        for finding in extraction.approved_structure_findings:
            finding_id = str(finding.get("id", ""))
            station_matches = (
                effective_station_id is None
                or finding_id.startswith(f"{effective_station_id}-{year}-07-duplicate-day-")
            )
            if (
                station_matches
                and finding.get("source_element", "precipitation") == "precipitation"
                and finding.get("source_date") == f"{year}-07-16"
                and finding.get("source_sheet") == source_sheet.name == "７月"
                and finding.get("source_cell") == "AD19"
                and finding.get("primary_day_cell") == "A19"
                and finding.get("primary_day_raw") == source_sheet.cell_value(source_row, 0)
                and finding.get("duplicate_day_raw") == source_sheet.cell_value(source_row, column)
            ):
                extraction.source_structure_findings.append(finding)
                extraction.notes.append("日の重複欄の疑義は source_structure_findings に原セル・原表記・理由とともに保持した。")
                return
    if (effective_station_id, year, month, source_element, column, day, duplicate) in (
        KNOWN_DUPLICATE_DAY_EXCEPTIONS
    ):
        common_years = "2013〜2019年" if year == 2013 else "2014〜2019年"
        extraction.notes.append(
            f"降水量の日の重複欄（列{column}）が{day}日行で"
            f"{duplicate}と記録されている（{year}年を含む{common_years}の"
            "7月に共通する既知の誤記）。原資料の表記どおり注記し、"
            "行位置による日付で採録した。"
        )
        return
    raise ValueError(
        f"{year}年{month}月 {source_element} の日の重複欄（列{column}）が"
        f"{day}日行で{duplicate}と記録されています。既知の例外ではない"
        "ため、未知の構造不一致として取り込みを保留します。"
    )


# ==========================================
# Element extraction (hourly + daily + monthly)
# ==========================================


def extract_hourly(
    sheet: xlrd.sheet.Sheet,
    start_row: int,
    year: int,
    month: int,
    source_element: str,
) -> dict[tuple[int, int], SourceCell]:
    convert = direction_cell if source_element == "wind_direction" else numeric_cell
    cells: dict[tuple[int, int], SourceCell] = {}
    for day in range(1, calendar.monthrange(year, month)[1] + 1):
        row = start_row + day - 1
        for hour in HOURS:
            cells[(day, hour)] = convert(sheet.cell_value(row, hour))
    return cells


def hourly_values(
    extraction: MonthExtraction, day: int
) -> list[float]:
    return [
        extraction.hourly[(day, hour)].value
        for hour in HOURS
        if isinstance(extraction.hourly[(day, hour)].value, (int, float))
    ]


def recompute(
    extraction: MonthExtraction,
    label: str,
    pairs: list[tuple[float | None, float | None]],
) -> None:
    """再計算値と原資料の集計値の照合結果（件数と不一致数）を記録する。"""

    checked = [(calc, source) for calc, source in pairs if calc is not None and source is not None]
    mismatches = sum(abs(calc - source) > 1e-9 for calc, source in checked)
    extraction.recompute_checks.append((label, len(checked), mismatches))


def extract_temperature(
    sheet: xlrd.sheet.Sheet, start_row: int, year: int, month: int,
    extraction: MonthExtraction,
) -> None:
    days = calendar.monthrange(year, month)[1]
    minimum_column, minimum_time_column, duplicate_column = temperature_minimum_columns(sheet, start_row - 1, year)
    if duplicate_column is not None:
        extraction.notes.append("旧気温帳票の日の重複列ACと最低気温AD・時刻AEを見出しにより識別。重複日は主日付に一致するか空欄であることを検証。")
        for day in range(1, days + 1):
            raw_day = sheet.cell_value(start_row + day - 1, duplicate_column)
            if raw_day != "" and raw_day != day:
                raise ValueError(f"旧気温帳票の重複日付不一致: {year}-{month:02}-{day:02} {raw_day!r}")
    for day in range(1, days + 1):
        row = start_row + day - 1
        daily: dict[str, Any] = {}
        flags: dict[str, str] = {}
        raw: dict[str, Any] = {}
        put(daily, flags, raw, "temperature.mean_c", numeric_cell(sheet.cell_value(row, 25)))
        put(daily, flags, raw, "temperature.maximum.value_c", numeric_cell(sheet.cell_value(row, 26)))
        put(daily, flags, raw, "temperature.maximum.time", time_cell(sheet.cell_value(row, 27)))
        put(daily, flags, raw, "temperature.minimum.value_c", numeric_cell(sheet.cell_value(row, minimum_column)))
        put(daily, flags, raw, "temperature.minimum.time", time_cell(sheet.cell_value(row, minimum_time_column)))
        extraction.daily.append(daily)
        extraction.daily_flags.append(flags)
        extraction.daily_raw.append(raw)

    recompute(
        extraction,
        "気温の日平均（時刻値の平均）",
        [
            (
                statistics.fmean(hourly_values(extraction, day))
                if hourly_values(extraction, day)
                else None,
                extraction.daily[day - 1]["temperature"]["mean_c"],
            )
            for day in range(1, days + 1)
        ],
    )

    row = footer_row(sheet, "月平均")
    monthly, flags, raw = extraction.monthly, extraction.monthly_flags, extraction.monthly_raw
    put(monthly, flags, raw, "temperature.mean_c", numeric_cell(sheet.cell_value(row, 25)))
    put(monthly, flags, raw, "temperature.mean_daily_maximum_c", numeric_cell(sheet.cell_value(row, 26)))
    put(monthly, flags, raw, "temperature.mean_daily_minimum_c", numeric_cell(sheet.cell_value(row, minimum_column)))
    for hour in HOURS:
        put_hourly_aggregate(
            monthly, flags, raw, "temperature.hourly_mean_c", hour,
            numeric_cell(sheet.cell_value(row, hour)),
        )
    class_labels = {
        "平均気温 0℃未満": "mean_below_0c_days",
        "平均気温25℃以上": "mean_at_least_25c_days",
        "最低気温 0℃未満": "minimum_below_0c_days",
        "最低気温25℃以上": "minimum_at_least_25c_days",
        "最高気温 0℃未満": "maximum_below_0c_days",
        "最高気温25℃以上": "maximum_at_least_25c_days",
        "最高気温30℃以上": "maximum_at_least_30c_days",
    }
    for label, key in class_labels.items():
        class_row = footer_row(sheet, label)
        put(
            monthly, flags, raw,
            f"temperature.class_day_counts.{key}",
            source_cell(sheet.cell_value(class_row, 3), integer=True),
        )
    extreme_row = footer_row(sheet, "極値") + 2
    put(monthly, flags, raw, "temperature.extremes.maximum.value_c", numeric_cell(sheet.cell_value(extreme_row, 1)))
    put(monthly, flags, raw, "temperature.extremes.maximum.day", source_cell(sheet.cell_value(extreme_row, 2), integer=True))
    put(monthly, flags, raw, "temperature.extremes.maximum.time", time_cell(sheet.cell_value(extreme_row, 3)))
    put(monthly, flags, raw, "temperature.extremes.minimum.value_c", numeric_cell(sheet.cell_value(extreme_row, 6)))
    minimum_day_raw = sheet.cell_value(extreme_row, 7)
    # A time-shaped token in this old date field cannot establish a date.
    minimum_day = (
        SourceCell(None, "unrecognized_source_value", minimum_day_raw, True)
        if year < 2014 and minimum_day_raw == "5:33"
        else source_cell(minimum_day_raw, integer=True)
    )
    put(monthly, flags, raw, "temperature.extremes.minimum.day", minimum_day)
    put(monthly, flags, raw, "temperature.extremes.minimum.time", time_cell(sheet.cell_value(extreme_row, 8)))
    # 極値の次行に追加の発生日・時刻がある場合は、同値の再出現として保持する。
    if extreme_row + 1 < sheet.nrows:
        extra_day = sheet.cell_value(extreme_row + 1, 7)
        extra_time = sheet.cell_value(extreme_row + 1, 8)
        if not is_blank(extra_day) or not is_blank(extra_time):
            occurrence: dict[str, Any] = {
                "day": source_cell(extra_day, integer=True).value,
                "time": time_cell(extra_time).value,
            }
            occurrence_flags = {}
            for key, cell in (
                ("day", source_cell(extra_day, integer=True)),
                ("time", time_cell(extra_time)),
            ):
                if cell.flag is not None:
                    occurrence_flags[key] = cell.flag
            if occurrence_flags:
                occurrence["flags"] = occurrence_flags
            monthly["temperature"]["extremes"]["minimum"][
                "additional_occurrences"
            ] = [occurrence]
            extraction.notes.append(
                "気温の月最低極値の行の次行に追加の発生日・時刻の記録があるため、"
                "additional_occurrencesとして保持した。"
            )

    pooled = [
        cell.value
        for cell in extraction.hourly.values()
        if isinstance(cell.value, (int, float))
    ]
    recompute(
        extraction,
        "気温の月平均（時刻値の平均）",
        [(statistics.fmean(pooled) if pooled else None,
          monthly["temperature"]["mean_c"])],
    )


def extract_humidity(
    sheet: xlrd.sheet.Sheet, start_row: int, year: int, month: int,
    extraction: MonthExtraction,
) -> None:
    days = calendar.monthrange(year, month)[1]
    for day in range(1, days + 1):
        row = start_row + day - 1
        # 列28は日の重複欄であり、集計値ではない。日と一致することだけ確認する。
        check_duplicate_day(
            extraction,
            year=year,
            month=month,
            source_element="humidity",
            column=28,
            day=day,
            duplicate=integer_cell(sheet, row, 28),
        )
        daily: dict[str, Any] = {}
        flags: dict[str, str] = {}
        raw: dict[str, Any] = {}
        put(daily, flags, raw, "humidity.mean_percent", numeric_cell(sheet.cell_value(row, 25)))
        put(daily, flags, raw, "humidity.minimum.value_percent", numeric_cell(sheet.cell_value(row, 26)))
        put(daily, flags, raw, "humidity.minimum.time", time_cell(sheet.cell_value(row, 27)))
        extraction.daily.append(daily)
        extraction.daily_flags.append(flags)
        extraction.daily_raw.append(raw)

    recompute(
        extraction,
        "湿度の日平均（時刻値の平均）",
        [
            (
                statistics.fmean(hourly_values(extraction, day))
                if hourly_values(extraction, day)
                else None,
                extraction.daily[day - 1]["humidity"]["mean_percent"],
            )
            for day in range(1, days + 1)
        ],
    )

    row = footer_row(sheet, "月平均")
    monthly, flags, raw = extraction.monthly, extraction.monthly_flags, extraction.monthly_raw
    put(monthly, flags, raw, "humidity.mean_percent", numeric_cell(sheet.cell_value(row, 25)))
    put(monthly, flags, raw, "humidity.mean_daily_minimum_percent", numeric_cell(sheet.cell_value(row, 26)))
    for hour in HOURS:
        put_hourly_aggregate(
            monthly, flags, raw, "humidity.hourly_mean_percent", hour,
            numeric_cell(sheet.cell_value(row, hour)),
        )
    class_row = footer_row(sheet, "最小湿度40％未満")
    put(
        monthly, flags, raw,
        "humidity.class_day_counts.minimum_below_40_percent_days",
        source_cell(sheet.cell_value(class_row, 3), integer=True),
    )
    extreme_row = footer_row(sheet, "極値") + 2
    put(monthly, flags, raw, "humidity.extremes.minimum.value_percent", numeric_cell(sheet.cell_value(extreme_row, 1)))
    put(monthly, flags, raw, "humidity.extremes.minimum.day", source_cell(sheet.cell_value(extreme_row, 2), integer=True))
    put(monthly, flags, raw, "humidity.extremes.minimum.time", time_cell(sheet.cell_value(extreme_row, 3)))

    zero_positions = [
        f"{day}日{hour}時"
        for (day, hour), cell in sorted(extraction.hourly.items())
        if cell.value == 0.0
    ]
    if zero_positions:
        extraction.notes.append(
            "湿度の時刻値に0.0%の記録がある"
            f"（{', '.join(zero_positions)}）。"
            "欠測かどうか確定できないため、原資料どおり記録した。"
        )

    pooled = [
        cell.value
        for cell in extraction.hourly.values()
        if isinstance(cell.value, (int, float))
    ]
    recompute(
        extraction,
        "湿度の月平均（時刻値の平均）",
        [(statistics.fmean(pooled) if pooled else None,
          monthly["humidity"]["mean_percent"])],
    )


def extract_precipitation(
    sheet: xlrd.sheet.Sheet, start_row: int, year: int, month: int,
    extraction: MonthExtraction,
) -> None:
    days = calendar.monthrange(year, month)[1]
    for day in range(1, days + 1):
        row = start_row + day - 1
        # 列26・29は日の重複欄であり、集計値ではない。
        for column in (26, 29):
            check_duplicate_day(
                extraction,
                year=year,
                month=month,
                source_element="precipitation",
                column=column,
                day=day,
                duplicate=integer_cell(sheet, row, column),
                source_sheet=sheet, source_row=row,
            )
        daily: dict[str, Any] = {}
        flags: dict[str, str] = {}
        raw: dict[str, Any] = {}
        put(daily, flags, raw, "precipitation.total_mm", numeric_cell(sheet.cell_value(row, 25)))
        put(daily, flags, raw, "precipitation.maximum_one_hour.value_mm", numeric_cell(sheet.cell_value(row, 27)))
        put(daily, flags, raw, "precipitation.maximum_one_hour.time", time_cell(sheet.cell_value(row, 28)))
        put(daily, flags, raw, "precipitation.maximum_ten_minutes.value_mm", numeric_cell(sheet.cell_value(row, 30)))
        put(daily, flags, raw, "precipitation.maximum_ten_minutes.time", time_cell(sheet.cell_value(row, 31)))
        extraction.daily.append(daily)
        extraction.daily_flags.append(flags)
        extraction.daily_raw.append(raw)

    recompute(
        extraction,
        "降水量の日合計（時刻値の合計）",
        [
            (
                sum(hourly_values(extraction, day))
                if hourly_values(extraction, day)
                else None,
                extraction.daily[day - 1]["precipitation"]["total_mm"],
            )
            for day in range(1, days + 1)
        ],
    )
    over_total = [
        day
        for day in range(1, days + 1)
        if isinstance(extraction.daily[day - 1]["precipitation"]["total_mm"], (int, float))
        and isinstance(
            extraction.daily[day - 1]["precipitation"]["maximum_one_hour"]["value_mm"],
            (int, float),
        )
        and extraction.daily[day - 1]["precipitation"]["maximum_one_hour"]["value_mm"]
        > extraction.daily[day - 1]["precipitation"]["total_mm"] + 1e-9
    ]
    if over_total:
        extraction.notes.append(
            "降水量の最大1時間値が日合計を上回る日がある"
            f"（{', '.join(str(day) + '日' for day in over_total)}）。"
            "集計区間の違いかどうか確定できないため、原資料どおり記録した。"
        )

    label = "月平均" if any(f.get("quality_flag") == FOOTER_FLAG for f in extraction.source_structure_findings) else "月合計"
    row = footer_row(sheet, label)
    monthly, flags, raw = extraction.monthly, extraction.monthly_flags, extraction.monthly_raw
    put(monthly, flags, raw, "precipitation.total_mm", numeric_cell(sheet.cell_value(row, 25)))
    hourly_total: dict[int, Any] = {}
    for hour in HOURS:
        cell = numeric_cell(sheet.cell_value(row, hour))
        hourly_total[hour] = cell.value
        if cell.flag is not None:
            flags[f"precipitation.hourly_total_mm.{hour}"] = cell.flag
            if cell.has_raw_value:
                raw[f"precipitation.hourly_total_mm.{hour}"] = cell.raw_value
    monthly.setdefault("precipitation", {})["hourly_total_mm"] = hourly_total
    # 2013〜2015年は最下階級が「日降水量0.0mm以上」で、2016年以降の
    # 「0.5mm以上」と意味が異なるため、別キーで区別して保持する。
    # 階級行の欠落・重複・未知行は停止する（AUD-07-01）。
    present_labels = [
        str(sheet.cell_value(row, 0)).strip() for row in range(sheet.nrows)
    ]
    class_labels = validate_precipitation_class_labels(present_labels)
    for label, key in class_labels.items():
        if label == "日降水量0.0mm以上":
            extraction.notes.append(
                "降水量階級別日数の最下階級は原資料で「日降水量0.0mm以上」"
                "であり、0.5mm以上とは区別してat_least_0mm_daysに記録した。"
            )
        class_row = footer_row(sheet, label)
        put(
            monthly, flags, raw,
            f"precipitation.class_day_counts.{key}",
            legacy_integer_summary_cell(sheet.cell_value(class_row, 3)),
        )
    extreme_row = footer_row(sheet, "日降水量1.0mm以上")
    put(monthly, flags, raw, "precipitation.extremes.maximum_one_hour.value_mm", numeric_cell(sheet.cell_value(extreme_row, 7)))
    put(monthly, flags, raw, "precipitation.extremes.maximum_one_hour.day", source_cell(sheet.cell_value(extreme_row, 8), integer=True))
    put(monthly, flags, raw, "precipitation.extremes.maximum_one_hour.time", time_cell(sheet.cell_value(extreme_row, 9)))
    put(monthly, flags, raw, "precipitation.extremes.maximum_ten_minutes.value_mm", numeric_cell(sheet.cell_value(extreme_row, 13)))
    put(monthly, flags, raw, "precipitation.extremes.maximum_ten_minutes.day", source_cell(sheet.cell_value(extreme_row, 14), integer=True))
    put(monthly, flags, raw, "precipitation.extremes.maximum_ten_minutes.time", time_cell(sheet.cell_value(extreme_row, 15)))
    put(monthly, flags, raw, "precipitation.extremes.maximum_daily_total.value_mm", numeric_cell(sheet.cell_value(extreme_row, 19)))
    put(monthly, flags, raw, "precipitation.extremes.maximum_daily_total.day", legacy_integer_summary_cell(sheet.cell_value(extreme_row, 20)))

    if all(
        d["precipitation"]["total_mm"] is None for d in extraction.daily
    ) and monthly["precipitation"]["total_mm"] is not None:
        # AUD-11-01: null の原因は空欄だけではない。実際の原表記を確認する。
        if all(
            flags.get("precipitation.total_mm") == "source_dash"
            for flags in extraction.daily_flags
        ) and all(cell.flag == "source_blank" for cell in extraction.hourly.values()):
            description = "降水量の日合計は全日ハイフン表記で時刻別欄も全て空欄である一方、"
        elif all(
            raw.get("precipitation.total_mm") == "X"
            for raw in extraction.daily_raw
        ) and all(cell.raw_value == "X" for cell in extraction.hourly.values()):
            description = "降水量の日合計・時刻別欄は全てX表記である一方、"
        else:
            description = "降水量の日合計は全日数値なしである一方、"
        extraction.notes.append(
            description
            + f"月合計欄には{monthly['precipitation']['total_mm']}と記録されている。"
            "どちらも原資料どおり記録し、月合計を日別・時刻別へ展開していない。"
            "月別極値の日・時刻欄の値も原資料どおり保持した。"
        )

    daily_totals = [d["precipitation"]["total_mm"] for d in extraction.daily]
    recompute(
        extraction,
        "降水量の月合計（日合計の合計）",
        [
            (
                sum(v for v in daily_totals if v is not None)
                if any(v is not None for v in daily_totals)
                else None,
                monthly["precipitation"]["total_mm"],
            )
        ],
    )


def extract_wind_speed(
    sheet: xlrd.sheet.Sheet, start_row: int, year: int, month: int,
    extraction: MonthExtraction,
) -> None:
    direction_col, speed_col, time_col, duplicate_col = wind_speed_columns(sheet, start_row-2, year)
    days = calendar.monthrange(year, month)[1]
    for day in range(1, days + 1):
        row = start_row + day - 1
        daily: dict[str, Any] = {}
        flags: dict[str, str] = {}
        raw: dict[str, Any] = {}
        put(daily, flags, raw, "wind.mean_speed_m_s", numeric_cell(sheet.cell_value(row, 25)))
        put(daily, flags, raw, "wind.maximum_10_minute.direction", direction_cell(sheet.cell_value(row, 26)))
        put(daily, flags, raw, "wind.maximum_10_minute.speed_m_s", numeric_cell(sheet.cell_value(row, 27)))
        put(daily, flags, raw, "wind.maximum_10_minute.time", time_cell(sheet.cell_value(row, 28)))
        put(daily, flags, raw, "wind.maximum_instantaneous.direction", direction_cell(sheet.cell_value(row, direction_col)))
        put(daily, flags, raw, "wind.maximum_instantaneous.speed_m_s", numeric_cell(sheet.cell_value(row, speed_col)))
        put(daily, flags, raw, "wind.maximum_instantaneous.time", time_cell(sheet.cell_value(row, time_col)))
        extraction.daily.append(daily)
        extraction.daily_flags.append(flags)
        extraction.daily_raw.append(raw)

    recompute(
        extraction,
        "風速の日平均（時刻値の平均）",
        [
            (
                statistics.fmean(hourly_values(extraction, day))
                if hourly_values(extraction, day)
                else None,
                extraction.daily[day - 1]["wind"]["mean_speed_m_s"],
            )
            for day in range(1, days + 1)
        ],
    )

    row = footer_row(sheet, "月平均")
    monthly, flags, raw = extraction.monthly, extraction.monthly_flags, extraction.monthly_raw
    put(monthly, flags, raw, "wind.mean_speed_m_s", numeric_cell(sheet.cell_value(row, 25)))
    put(monthly, flags, raw, "wind.mean_daily_maximum_10_minute_speed_m_s", numeric_cell(sheet.cell_value(row, 27)))
    put(monthly, flags, raw, "wind.mean_daily_maximum_instantaneous_speed_m_s", numeric_cell(sheet.cell_value(row, speed_col)))
    for hour in HOURS:
        put_hourly_aggregate(
            monthly, flags, raw, "wind.hourly_mean_speed_m_s", hour,
            numeric_cell(sheet.cell_value(row, hour)),
        )
    # 階級別日数と極値は月平均行の3〜4行下に固定配置されている。
    for offset, key in (
        (2, "maximum_10_minute_at_least_10_m_s_days"),
        (3, "maximum_10_minute_at_least_15_m_s_days"),
        (4, "maximum_10_minute_at_least_30_m_s_days"),
    ):
        put(
            monthly, flags, raw,
            f"wind.class_day_counts.{key}",
            source_cell(sheet.cell_value(row + offset, 10), integer=True),
        )
    extreme_row = row + 3
    put(monthly, flags, raw, "wind.extremes.maximum_10_minute.speed_m_s", numeric_cell(sheet.cell_value(extreme_row, 13)))
    put(monthly, flags, raw, "wind.extremes.maximum_10_minute.direction", direction_cell(sheet.cell_value(extreme_row, 14)))
    raw_15 = sheet.cell_value(extreme_row, 15)
    day_15 = SourceCell(None, "unrecognized_source_value", raw_15, True) if year < 2014 and raw_15 == "**" else source_cell(raw_15, integer=True)
    put(monthly, flags, raw, "wind.extremes.maximum_10_minute.day", day_15)
    put(monthly, flags, raw, "wind.extremes.maximum_10_minute.time", time_cell(sheet.cell_value(extreme_row, 16)))
    put(monthly, flags, raw, "wind.extremes.maximum_instantaneous.speed_m_s", numeric_cell(sheet.cell_value(extreme_row, 19)))
    put(monthly, flags, raw, "wind.extremes.maximum_instantaneous.direction", direction_cell(sheet.cell_value(extreme_row, 20)))
    raw_21 = sheet.cell_value(extreme_row, 21)
    day_21 = SourceCell(None, "unrecognized_source_value", raw_21, True) if year < 2014 and raw_21 == "**" else source_cell(raw_21, integer=True)
    put(monthly, flags, raw, "wind.extremes.maximum_instantaneous.day", day_21)
    put(monthly, flags, raw, "wind.extremes.maximum_instantaneous.time", time_cell(sheet.cell_value(extreme_row, 22)))

    pooled = [
        cell.value
        for cell in extraction.hourly.values()
        if isinstance(cell.value, (int, float))
    ]
    recompute(
        extraction,
        "風速の月平均（時刻値の平均）",
        [(statistics.fmean(pooled) if pooled else None,
          monthly["wind"]["mean_speed_m_s"])],
    )


def extract_wind_direction(
    sheet: xlrd.sheet.Sheet, start_row: int, year: int, month: int,
    extraction: MonthExtraction,
) -> None:
    days = calendar.monthrange(year, month)[1]
    # 月シート下部の風向別出現頻度表。見出し行を探して位置を確定する。
    header_row = None
    for row in range(sheet.nrows):
        if str(sheet.cell_value(row, 18)).strip() == "最多風向" and str(
            sheet.cell_value(row, 1)
        ).strip() == "北":
            header_row = row
            break
    if header_row is None:
        raise ValueError(f"{sheet.name!r}: 風向別出現頻度表が見つかりません。")
    # A source category labelled "-" has no established meaning of calm.
    # Keep its numeric fields under a distinct code, never under CALM.
    raw_dash = any(f.get("quality_flag") == WIND_HEADING_FLAG for f in extraction.source_structure_findings)
    direction_order = WIND_DIRECTION_ORDER[:-1] + [SOURCE_DASH_CATEGORY] if raw_dash else WIND_DIRECTION_ORDER
    source_headers = list(WIND_DIRECTION_CODES)
    if raw_dash:
        source_headers[-1] = "-"
        extraction.notes.append("風向頻度の原見出し「-」をSOURCE_DASHとして保存し、静穏とは同一視しない。")
    for offset, japanese in enumerate(source_headers):
        actual = str(sheet.cell_value(header_row, 1 + offset)).strip()
        if actual != japanese:
            raise ValueError(
                f"{sheet.name!r}: 風向別出現頻度表の見出しが想定と異なります: {actual!r}"
            )

    mismatched_days = 0
    differing_days: list[int] = []
    for day in range(1, days + 1):
        row = header_row + day
        if integer_cell(sheet, row, 0) != day:
            raise ValueError(f"{sheet.name!r}: 風向頻度表の{day}日の行がありません。")
        daily: dict[str, Any] = {}
        flags: dict[str, str] = {}
        raw: dict[str, Any] = {}
        counts: dict[str, Any] = {}
        for offset, code in enumerate(direction_order):
            raw_count = sheet.cell_value(row, 1 + offset)
            cell = (SourceCell(None, "unrecognized_source_value", raw_count, True)
                    if year < 2014 and raw_dash and raw_count == "X"
                    else source_cell(raw_count, integer=True))
            counts[code] = cell.value
            put(
                daily, flags, raw,
                f"wind_direction.counts.{code}", cell,
            )
        # 合計欄の空欄（閏年2月29日など）もnullだけでなく
        # source_blankフラグで保持する（AUD-07-03）。
        put(
            daily, flags, raw,
            "wind_direction.total_count",
            source_cell(sheet.cell_value(row, 30), integer=True),
        )
        most_frequent_cell = direction_cell(sheet.cell_value(row, 18))
        put(
            daily, flags, raw,
            "wind_direction.most_frequent", most_frequent_cell,
        )
        # 出現回数の最大（静穏を含む、同数は表の順で先のもの）と
        # 最多風向欄が異なる日を記録する。どちらも変更しない。
        # A missing count is not zero. On incomplete days, the source's
        # most-frequent direction is retained without an argmax comparison.
        if all(isinstance(value, (int, float)) for value in counts.values()):
            top_count = max(counts.values())
            first_argmax = next(
                code for code in direction_order if counts[code] == top_count
            )
            if most_frequent_cell.value != first_argmax:
                differing_days.append(day)
        extraction.daily.append(daily)
        extraction.daily_flags.append(flags)
        extraction.daily_raw.append(raw)

        expected: dict[str, int] = {}
        for hour in HOURS:
            value = extraction.hourly[(day, hour)].value
            if value is not None:
                expected[value] = expected.get(value, 0) + 1
        comparable_codes = direction_order[:-1] if raw_dash else direction_order
        if any(counts[code] != expected.get(code, 0) for code in comparable_codes):
            mismatched_days += 1
    extraction.recompute_checks.append(
        ("風向の日別出現回数（時刻値からの集計；未知分類を除く）" if raw_dash else "風向の日別出現回数（時刻値からの集計）", days, mismatched_days)
    )
    if differing_days:
        extraction.notes.append(
            "風向別出現頻度表の最多風向欄が、出現回数の最大"
            "（静穏を含む、同数は表の順で先のもの）と異なる日がある"
            f"（{', '.join(str(day) + '日' for day in differing_days)}）。"
            "最多風向は原資料の欄どおり記録した。"
        )

    total_row = header_row + 32
    rate_row = header_row + 33
    monthly = extraction.monthly
    monthly_flags = extraction.monthly_flags
    monthly_raw = extraction.monthly_raw
    for offset, code in enumerate(direction_order):
        put(
            monthly, monthly_flags, monthly_raw,
            f"wind_direction.counts.{code}",
            source_cell(sheet.cell_value(total_row, 1 + offset), integer=True),
        )
        put(
            monthly, monthly_flags, monthly_raw,
            f"wind_direction.occurrence_rate_percent.{code}",
            numeric_cell(sheet.cell_value(rate_row, 1 + offset)),
        )
    put(
        monthly, monthly_flags, monthly_raw,
        "wind_direction.most_frequent",
        direction_cell(sheet.cell_value(total_row, 18)),
    )
    put(
        monthly, monthly_flags, monthly_raw,
        "wind_direction.total_count",
        source_cell(sheet.cell_value(total_row, 30), integer=True),
    )
    total_label = str(sheet.cell_value(total_row, 0)).strip()
    if total_label != "合計":
        extraction.notes.append(
            f"風向別出現頻度表の合計行の見出しは原資料で{total_label!r}と"
            "記録されている。数値はそのまま記録した。"
        )
    # 最多風向の同数がある場合は注記する（原資料の最多風向はそのまま記録）。
    counts = monthly["wind_direction"]["counts"]
    top = max(counts.values())
    tied = [code for code, count in counts.items() if count == top]
    if len(tied) > 1:
        extraction.notes.append(
            "風向の月間出現回数の最多が同数である"
            f"（{', '.join(tied)}が各{top}回）。"
            "最多風向は原資料の表記どおり記録した。"
        )


EXTRACTORS = {
    "temperature": extract_temperature,
    "humidity": extract_humidity,
    "precipitation": extract_precipitation,
    "wind_speed": extract_wind_speed,
    "wind_direction": extract_wind_direction,
}


def extract_month(
    source_paths: dict[str, Path],
    station: dict[str, Any],
    year: int,
    month: int,
    approved_structure_findings: list[dict[str, Any]] | None = None,
) -> list[MonthExtraction]:
    extractions: list[MonthExtraction] = []
    for source_element in ELEMENT_SPECS:
        if source_element not in source_paths:
            continue
        matched_header_findings: list[dict[str, Any]] = []
        sheet, start_row = open_month_sheet(
            source_paths[source_element],
            month,
            year,
            source_element,
            station["source"]["workbook_title_fragment_ja"],
            approved_structure_findings=approved_structure_findings,
            matched_header_findings=matched_header_findings,
        )
        legacy_findings = match_legacy_findings(sheet, start_row, source_paths[source_element], station["station"]["id"], year, month, source_element, approved_structure_findings or [])
        extraction = MonthExtraction(
            source_element=source_element,
            element_id=ELEMENT_SPECS[source_element]["element_id"],
            station_id=station["station"]["id"],
            approved_structure_findings=approved_structure_findings or [],
            source_structure_findings=list(matched_header_findings) + legacy_findings,
        )
        if legacy_findings:
            extraction.notes.append("旧帳票の原セル疑義を承認済みの版別記録として保全した。")
        if any(f["quality_flag"] == UNNAMED_STATION_FLAG for f in matched_header_findings):
            extraction.notes.append("観測所名のない原資料を公式掲載区分のリンクにより帰属判定し、原題字と承認来歴を保持した。")
        if any(f["quality_flag"] != UNNAMED_STATION_FLAG for f in matched_header_findings):
            extraction.notes.append(
                "承認済み原資料題字誤記を source_structure_findings に原セル・原表記・承認来歴とともに保持した。"
            )
        extraction.hourly = extract_hourly(
            sheet, start_row, year, month, source_element
        )
        EXTRACTORS[source_element](sheet, start_row, year, month, extraction)
        flag_positions: dict[str, list[str]] = {}
        for (day, hour), cell in sorted(extraction.hourly.items()):
            if cell.flag is not None:
                flag_positions.setdefault(cell.flag, []).append(f"{day}日{hour}時")
        for flag, positions in sorted(flag_positions.items()):
            if len(positions) == len(extraction.hourly):
                extraction.notes.append(
                    f"{extraction.element_id}の時刻別欄は全{len(positions)}セルが"
                    f"{flag}である。0と断定せずnullとして記録した。"
                    "この要素の日別・月別集計欄に数値（7や42など）が"
                    "残っている場合も、原資料の表記どおり保持した。"
                    "観測値として解釈する際は注意が必要である。"
                )
            elif len(positions) <= 20:
                extraction.notes.append(
                    f"{extraction.element_id}の時刻別欄に{flag}が"
                    f"{len(positions)}セルある（{', '.join(positions)}）。"
                    "nullとして記録した。"
                )
            else:
                extraction.notes.append(
                    f"{extraction.element_id}の時刻別欄に{flag}が"
                    f"{len(positions)}セルある。nullとして記録した。"
                )
        extractions.append(extraction)
    return extractions



# ==========================================
# Annual workbook summary sheets (AUD-01)
# ==========================================

# 年次集計シートの行ラベルから集計方法への対応。再計算照合で
# 確認できた方法だけを明示し、確認できないものは原ラベルのまま残す。
ANNUAL_ROW_METHODS = {
    "月平均": "日別値の平均（年次集計シートの日別値から再計算して確認）",
    "月 平 均": "日別値の平均（年次集計シートの日別値から再計算して確認）",
    "上旬平均": "1日から10日までの日別値の平均（再計算して確認）",
    "中旬平均": "11日から20日までの日別値の平均（再計算して確認）",
    "下旬平均": "21日から月末までの日別値の平均（再計算して確認）",
    "月合計": "日別値の合計（再計算して確認。日別値が全て特殊表記の月を除く）",
    "上旬合計": "1日から10日までの日別値の合計（再計算して確認）",
    "中旬合計": "11日から20日までの日別値の合計（再計算して確認）",
    "下旬合計": "21日から月末までの日別値の合計（再計算して確認）",
    "月最高": "日別値の最大値（再計算して確認）",
    "月最低": "日別値の最小値（再計算して確認）",
    "日最大": "日別値の最大値（再計算して確認）",
    "同風向": "月最大風速が発生したときの風向（原表記のまま）",
}


def annual_cell_record(value: Any) -> dict[str, Any]:
    """年次集計シートの1セルを値・フラグ・原表記へ分ける。"""

    cell = source_cell(value)
    record: dict[str, Any] = {"value": cell.value}
    if cell.flag is not None:
        record["flag"] = cell.flag
    if cell.has_raw_value:
        record["raw_value"] = cell.raw_value
    return record


def extract_annual_sheet(
    sheet: xlrd.sheet.Sheet,
    source_element: str,
    year: int,
    station_title_fragment: str,
    *,
    approved_structure_findings: list[dict[str, Any]] | None = None,
    source_sha256: str | None = None,
    workbook: Any = None,
    matched_header_findings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """要素別帳票の年次集計シート1枚を全項目そのまま抽出する。

    日別値の行列、月平均・旬平均などの集計行、平年値・条件行、
    行見出しのない条件式の行まで含め、空欄や特殊表記も落とさず
    記録する。月シート集計とは区別し、上書き・統合はしない。
    """

    # 2025年は「十王」「平均気温(℃)」の2セル、2024年以前の一部は
    # 「十王　平均気温(℃)」と全角空白で1セルに統合されている。
    # 題字の意味は同一のため互換差として受理し、原表記は保持する。
    title_cell = str(sheet.cell_value(0, 0)).strip()
    if title_cell == station_title_fragment:
        sheet_title_ja = str(sheet.cell_value(0, 1)).strip()
    elif title_cell.startswith(station_title_fragment) and len(
        title_cell
    ) > len(station_title_fragment):
        # 全角空白区切り（2024年）・区切りなし（2019年降水量等）の統合題字。
        sheet_title_ja = title_cell[len(station_title_fragment) :].strip(
            " \u3000"
        )
    elif workbook is not None and legacy_annual_identity(workbook, sheet, station_title_fragment, source_element, year):
        sheet_title_ja = title_cell
    elif source_sha256 is not None and (listing_match := match_listing_attribution(
        approved_structure_findings, sheet, station_title_fragment, source_element, year, source_sha256
    )) is not None:
        sheet_title_ja = title_cell
        if matched_header_findings is not None:
            matched_header_findings.append(listing_match)
    else:
        matched_title = (
            match_approved_header_finding(
                approved_structure_findings,
                source_element=source_element,
                sheet_scope="annual",
                source_sheet=sheet.name,
                quality_flag="source_annual_sheet_station_title_inconsistent",
                source_sha256=source_sha256,
                sheet=sheet,
            )
            if source_sha256 is not None
            else None
        )
        if matched_title is None:
            raise ValueError(
                f"{sheet.name!r}: 年次集計シートの題字の観測所名が"
                f"{station_title_fragment!r}ではありません: {sheet.cell_value(0, 0)!r}"
            )
        if matched_header_findings is not None:
            matched_header_findings.append(matched_title)
        parts = re.split(r"[ \u3000]+", title_cell, maxsplit=1)
        sheet_title_ja = parts[1].strip() if len(parts) == 2 and parts[1].strip() else title_cell
    title_values = [sheet.cell_value(0, column) for column in range(sheet.ncols)]
    if float(year) not in title_values:
        matched_year = (
            match_approved_header_finding(
                approved_structure_findings,
                source_element=source_element,
                sheet_scope="annual",
                source_sheet=sheet.name,
                quality_flag="source_header_year_inconsistent",
                source_sha256=source_sha256,
                sheet=sheet,
            )
            if source_sha256 is not None
            else None
        )
        if matched_year is None:
            raise ValueError(
                f"{sheet.name!r}: 年次集計シートの題字の年が{year}年と"
                f"一致しません: {title_values!r}"
            )
        if matched_header_findings is not None:
            matched_header_findings.append(matched_year)
    month_headers = [
        str(sheet.cell_value(2, column)).strip() for column in range(1, 13)
    ]
    if month_headers != [str(month) for month in range(1, 13)]:
        raise ValueError(
            f"{sheet.name!r}: 年次集計シートの月見出しが想定と異なります: "
            f"{month_headers!r}"
        )
    has_annual_column = (
        sheet.ncols > 13 and str(sheet.cell_value(2, 13)).strip() == "全年"
    )

    record: dict[str, Any] = {
        "source_element": source_element,
        "element_id": ELEMENT_SPECS[source_element]["element_id"],
        "sheet_name": sheet.name,
        "sheet_title_ja": sheet_title_ja,
        "source_location": (
            "要素別帳票の年次集計シート"
            f"（{source_element}ファイル、シート「{sheet.name}」）"
        ),
    }

    if title_cell != station_title_fragment:
        # 観測所名と要素名が1セルに統合された題字の原表記を保持する。
        record["sheet_title_raw_ja"] = title_cell

    if has_annual_column:
        # 風向頻度シート：行は風向、列は月と全年。出現頻度（％）を保持する。
        record["table_type"] = "direction_frequency_percent"
        rows = []
        for row in range(3, sheet.nrows):
            label = sheet.cell_value(row, 0)
            if not isinstance(label, str) or not label.strip():
                if any(
                    not is_blank(sheet.cell_value(row, column))
                    for column in range(1, 14)
                ):
                    raise ValueError(
                        f"{sheet.name!r}: 風向頻度シートの{row + 1}行目に"
                        "行見出しのない値があります。帳票構造を確認するまで"
                        "取り込みを保留します。"
                    )
                continue
            if label.strip() == "風向":
                continue
            monthly_records = {
                month: annual_cell_record(sheet.cell_value(row, month))
                for month in range(1, 13)
            }
            annual_record = annual_cell_record(sheet.cell_value(row, 13))
            frequency_row: dict[str, Any] = {
                "direction": label.strip(),
                "monthly_percent": {
                    month: record["value"]
                    for month, record in monthly_records.items()
                },
                "annual_percent": annual_record["value"],
            }
            monthly_flags = {
                month: record["flag"]
                for month, record in monthly_records.items()
                if "flag" in record
            }
            if monthly_flags:
                frequency_row["monthly_flags"] = monthly_flags
            monthly_raw = {
                month: record["raw_value"]
                for month, record in monthly_records.items()
                if "raw_value" in record
            }
            if monthly_raw:
                frequency_row["monthly_raw_values"] = monthly_raw
            if "flag" in annual_record:
                frequency_row["annual_flag"] = annual_record["flag"]
            if "raw_value" in annual_record:
                frequency_row["annual_raw_value"] = annual_record["raw_value"]
            rows.append(frequency_row)
        record["frequency_rows"] = rows
        # 全年値が月別出現率の単純平均か再計算で確認できた場合にだけ
        # その集計方法を明示する。2014年のように観測開始前の月に
        # プレースホルダ値（全区分7など）が残る年は確認できない。
        simple_mean_confirmed = all(
            isinstance(row["annual_percent"], (int, float))
            and all(
                isinstance(value, (int, float))
                for value in row["monthly_percent"].values()
            )
            and abs(
                row["annual_percent"]
                - sum(row["monthly_percent"].values()) / 12
            )
            <= 1e-12
            for row in rows
        )
        if simple_mean_confirmed:
            record["aggregation_method_ja"] = (
                "月別は時刻別風向の出現回数をその月の総数で割った百分率、"
                "全年は月別出現率12か月分の単純平均"
                "（月ごとの日数・総数で加重しない。再計算で全区分の一致を確認。"
                "原資料の値をそのまま保持）"
            )
        else:
            record["aggregation_method_ja"] = (
                "全年値が月別出現率12か月分の単純平均とは一致しないため、"
                "集計方法は確認できていない。観測開始前などの月に"
                "プレースホルダとみられる値が残っている可能性がある。"
                "原資料の値をそのまま保持した。"
            )
        return record

    # 日別値の行列（行ラベルが日）＋集計行（行ラベルが文字列）。
    # 行見出しが空欄でも月列に値がある行（条件見出しの次行にある
    # 条件式など）は落とさず、原資料上の行位置と直前の見出しを
    # 添えて集計行として採録する（AUD-01a）。分類できない行に
    # 値がある場合は帳票構造の不一致として停止する。
    record["table_type"] = "daily_matrix_with_summary_rows"
    daily_values: list[dict[str, Any]] = []
    summary_rows: list[dict[str, Any]] = []
    preceding_label_ja: str | None = None
    for row in range(3, sheet.nrows):
        label = sheet.cell_value(row, 0)
        day = integer_cell(sheet, row, 0)
        if day is not None and 1 <= day <= 31:
            for month in range(1, 13):
                if day > calendar.monthrange(year, month)[1]:
                    continue
                cell_record = annual_cell_record(sheet.cell_value(row, month))
                entry: dict[str, Any] = {
                    "date": date(year, month, day).isoformat(),
                    "value": cell_record["value"],
                }
                if "flag" in cell_record:
                    entry["flag"] = cell_record["flag"]
                if "raw_value" in cell_record:
                    entry["raw_value"] = cell_record["raw_value"]
                daily_values.append(entry)
            continue
        month_values = [sheet.cell_value(row, month) for month in range(1, 13)]
        has_month_value = any(not is_blank(value) for value in month_values)
        if isinstance(label, str) and label.strip():
            label_ja: str | None = label.strip()
            if label_ja == "日":
                # 日別値行列の見出し行であり、集計行ではない。
                continue
        elif is_blank(label) or (isinstance(label, str) and not label.strip()):
            if not has_month_value:
                # 全列空欄の区切り行であり、採録対象ではない。
                continue
            if preceding_label_ja is None:
                raise ValueError(
                    f"{sheet.name!r}: 行見出しのない値行（{row + 1}行目）の"
                    "直前に見出し行がありません。帳票構造を確認するまで"
                    "取り込みを保留します。"
                )
            label_ja = None
        else:
            raise ValueError(
                f"{sheet.name!r}: 年次集計シートの{row + 1}行目の行見出しが"
                f"想定と異なります: {label!r}。取り込みを保留します。"
            )
        values_by_month: dict[int, Any] = {}
        flags_by_month: dict[int, str] = {}
        raw_by_month: dict[int, Any] = {}
        for month, raw_value in enumerate(month_values, start=1):
            cell_record = annual_cell_record(raw_value)
            values_by_month[month] = cell_record["value"]
            if "flag" in cell_record:
                flags_by_month[month] = cell_record["flag"]
            if "raw_value" in cell_record:
                raw_by_month[month] = cell_record["raw_value"]
        summary: dict[str, Any] = {"label_ja": label_ja}
        if label_ja is None:
            # 原資料上の行位置（1始まり）と対応する直前の見出し。
            summary["source_row"] = row + 1
            summary["preceding_label_ja"] = preceding_label_ja
        summary["values_by_month"] = values_by_month
        if label_ja is not None and label_ja in ANNUAL_ROW_METHODS:
            summary["aggregation_method_ja"] = ANNUAL_ROW_METHODS[label_ja]
        if flags_by_month:
            summary["flags_by_month"] = flags_by_month
        if raw_by_month:
            summary["raw_values_by_month"] = raw_by_month
        summary_rows.append(summary)
        if label_ja is not None:
            preceding_label_ja = label_ja
    if source_element == "precipitation":
        # 年次集計シートの階級別日数行の欠落も検出する（AUD-07-01）。
        labels = [row["label_ja"] for row in summary_rows]
        missing = [
            label
            for label in ANNUAL_PRECIPITATION_CLASS_LABELS
            if labels.count(label) != 1
        ]
        if missing and not legacy_annual_precipitation_no_classes(sheet, year):
            raise ValueError(
                f"{sheet.name!r}: 降水量階級別日数の行が欠落または重複"
                f"しています: {missing}。取り込みを保留します。"
            )
    daily_values.sort(key=lambda entry: entry["date"])
    record["daily_values"] = daily_values
    record["summary_rows"] = summary_rows
    return record


# 要素ID -> 月別・日別集計のルートキー。
AGGREGATE_ROOTS = {
    "temperature_c": "temperature",
    "relative_humidity_percent": "humidity",
    "precipitation_mm": "precipitation",
    "wind_speed_m_s": "wind",
    "wind_direction": "wind_direction",
}


def _parse_period_bound(value: Any, *, is_end: bool) -> tuple[int, int, int]:
    """location_periodsのfrom/to（YYYY-MM または YYYY-MM-DD）を(year, month, day)へ変換する。"""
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
    """観測所メタデータから location_periods を抽出し、構造とID一意性を検証する。"""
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
            raise ValueError(f"location_period {pid!r} has reversed bounds: {entry['from']}..{entry['to']}")
    return periods


def resolve_location_period_id(
    station: dict[str, Any] | None,
    year: int,
    month: int,
) -> str | None:
    """観測所メタデータのlocation_periodsから対象年月に一意一致するlocation_period_idを返す。

    docs/data-model.md §7.2 に従い、station.location_periods またはトップレベル
    location_periods を参照する。月内での移転や複数期間の重複、期間外参照は推測で
    割り当てず ValueError で停止する。location_periods 未定義の観測所では None を返す。
    """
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

    if len(overlapping) == 0:
        raise ValueError(
            f"No location_period covers {year}-{month:02d} in station metadata"
        )
    if len(overlapping) > 1:
        ids = [item[0] for item in overlapping]
        raise ValueError(
            f"Multiple location_periods overlap {year}-{month:02d}: {ids}"
        )
    period_id, p_start, p_end = overlapping[0]
    if p_start > month_start or (p_end is not None and p_end < month_end):
        raise ValueError(
            f"location_period {period_id!r} only partially covers {year}-{month:02d}"
        )
    return period_id


def resolve_year_location_periods(
    station: dict[str, Any] | None,
    year: int,
) -> list[dict[str, Any]] | None:
    """対象年1〜12月の所在地期間一覧を月順に返す。location_periods未定義時はNone。"""
    periods = _extract_location_periods(station)
    if periods is None:
        return None
    name_by_id = {
        entry["id"].strip(): entry.get("name_ja")
        for entry in periods
    }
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


def _format_month_range_ja(months: list[int]) -> str:
    if not months:
        return ""
    if len(months) == 1:
        return f"{months[0]}月"
    if months == list(range(months[0], months[-1] + 1)):
        return f"{months[0]}〜{months[-1]}月"
    return "・".join(f"{m}月" for m in months)


def _validate_observation_date_hour(
    source_date: Any, source_hour: Any, year: int, label: str
) -> tuple[str, int]:
    """観測開始日時 (YYYY-MM-DD, 1..24) の型・実在日付・対象年一致を厳格に検証する。"""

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
    """first_valid_hourly_observation と by_element を検証し、要素別開始日時を返す。

    by_element が未定義の既受入形式（十王・北部）は互換維持する一方、by_element キーが
    存在する場合は dict であること・element_ids との完全一致・有効日付/時刻・代表値との
    最早一致を必須とし、不正定義や暗黙フォールバックを拒否する（AUD-MOTOYAMA-01）。
    """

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
    station: dict[str, Any] | None, year: int
) -> dict[str, Any] | None:
    """観測所メタデータの観測開始イベント（対象年のもの）を返す。"""

    if not station:
        return None
    for event in station.get("observation_history", []):
        first = event.get("first_valid_hourly_observation") or {}
        if isinstance(first, dict) and str(first.get("source_date", "")).startswith(f"{year}-"):
            validate_first_valid_hourly_observation(event, year)
            return event
    return None


def element_first_observation(
    event: dict[str, Any], element_id: str
) -> tuple[str, int]:
    """要素別の最初の有効な時刻別観測値 (source_date, source_hour) を返す。"""
    first = event.get("first_valid_hourly_observation")
    if not isinstance(first, dict) or not isinstance(first.get("source_date"), str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", first["source_date"]):
        raise ValueError(f"Invalid first_valid_hourly_observation.source_date: {first!r}")
    year = int(first["source_date"][:4])
    resolved = validate_first_valid_hourly_observation(event, year)
    if element_id not in resolved:
        raise ValueError(f"Unknown element_id for observation start event: {element_id!r}")
    return resolved[element_id]


def quality_provenance(event: dict[str, Any]) -> dict[str, Any]:
    first = event.get("first_valid_hourly_observation")
    if not isinstance(first, dict) or not isinstance(first.get("source_date"), str) or not re.fullmatch(r"\d{4}-\d{2}-\d{2}", first["source_date"]):
        raise ValueError(f"Invalid first_valid_hourly_observation.source_date: {first!r}")
    year = int(first["source_date"][:4])
    resolved = validate_first_valid_hourly_observation(event, year)
    first_payload: dict[str, Any] = {
        "source_date": first["source_date"],
        "source_hour": first["source_hour"],
        "element_ids": list(first["element_ids"]),
        "basis_ja": first["basis_ja"],
    }
    if "by_element" in first:
        first_payload["by_element"] = {
            eid: {
                "source_date": resolved[eid][0],
                "source_hour": resolved[eid][1],
            }
            for eid in first["by_element"]
        }
    return {
        "equipment_change_date": event["effective_date"],
        "first_valid_hourly_observation": first_payload,
        "pre_observation_aggregate_quality_flag": SUSPECTED_PLACEHOLDER_FLAG,
        "partial_period_aggregate_quality_flag": PARTIAL_PERIOD_FLAG,
        "policy_ja": (
            "観測開始前の日別・月別・年次集計欄に残る数値（7や42など）は"
            "原数値を変更せず保持し、quality_flagsで"
            "suspected_placeholder_pre_observationと明示する。"
            "観測開始月・開始日の集計は"
            "aggregate_includes_pre_observation_periodと明示する。"
        ),
    }


def dig_value(node: Any, path: str) -> Any:
    for key in path.split("."):
        if not isinstance(node, dict) or key not in node:
            return None
        node = node[key]
    return node


def leaf_paths(node: Any, prefix: str) -> list[str]:
    if isinstance(node, dict):
        paths: list[str] = []
        for key, value in node.items():
            paths.extend(leaf_paths(value, f"{prefix}.{key}"))
        return paths
    return [prefix] if node is not None else []


def annotate_aggregate_quality(
    container: dict[str, Any],
    event: dict[str, Any],
    flag: str,
    element_ids: list[str] | None = None,
) -> None:
    """対象要素の集計値（非null）へ品質フラグを付与する。値は変えない。"""

    quality: dict[str, str] = container.setdefault("quality_flags", {})
    target_elements = (
        element_ids
        if element_ids is not None
        else event["first_valid_hourly_observation"]["element_ids"]
    )
    for element_id in target_elements:
        root = AGGREGATE_ROOTS[element_id]
        if root in container:
            for path in leaf_paths(container[root], root):
                quality.setdefault(path, flag)
    if not quality:
        container.pop("quality_flags", None)


def annual_document_notes(
    sheets: list[dict[str, Any]],
    event: dict[str, Any] | None = None,
    year_location_periods: list[dict[str, Any]] | None = None,
) -> list[str]:
    """年次集計シートの実在項目に応じた注記を作る。

    降水量のみ提供される年（2013年など）に、風向頻度・平年値・
    条件行など存在しない項目への言及を付けない。5要素が揃う
    受入済み年の注記文は再生成しても変わらないよう従来表記を保つ。
    """

    labels = [
        row.get("label_ja")
        for sheet in sheets
        for row in sheet.get("summary_rows", [])
    ]
    has_frequency = any(sheet.get("frequency_rows") for sheet in sheets)
    has_unlabeled = any(label is None for label in labels)
    has_normal_value = any(label == "平年値" for label in labels)
    if has_frequency and has_unlabeled and has_normal_value:
        notes = [
            "年次集計シートの全項目（日別値、月平均・旬平均・月合計・旬合計、"
            "極値、階級別日数、平年値・条件行、風向別出現頻度の月別・全年）を"
            "原資料どおり記録した。空欄はnullとsource_blankで保持した。"
        ]
    else:
        sheet_names = "・".join(
            str(sheet.get("sheet_name", "")) for sheet in sheets
        )
        notes = [
            f"年次集計シート（{sheet_names}）の全項目を原資料どおり"
            "記録した。空欄はnullとsource_blankで保持した。"
            "提供対象外要素の年次集計シートはなく、"
            "element_availabilityへnot_available_for_periodと記録した。"
        ]
    if has_unlabeled:
        notes.append(
            "行見出しが空欄で月列に条件式などの値がある行は、label_jaをnullとし、"
            "原資料上の行位置（source_row、1始まり）と直前の見出し"
            "（preceding_label_ja）を添えて記録した。"
        )
    if has_frequency:
        frequency_confirmed = any(
            "単純平均" in str(sheet.get("aggregation_method_ja", ""))
            and "一致しない" not in str(sheet.get("aggregation_method_ja", ""))
            for sheet in sheets
        )
        notes.append(
            "風向別出現頻度の全年値は、月別出現率12か月分の単純平均である"
            "（再計算で全区分の一致を確認）。月ごとの日数・総数で加重した"
            "年間出現率とは異なるため、統合・置換しない。"
            if frequency_confirmed
            else "風向別出現頻度の全年値は月別出現率の単純平均とは一致せず、"
            "集計方法を確認できていない。原資料どおり保持し、統合・置換しない。"
        )
    if has_normal_value:
        notes.append(
            "平年値の行は原資料で値が空欄であるため、そのまま記録した。"
        )
    notes.append(
        "集計方法は再計算で確認できた行にだけaggregation_method_jaを明示した。"
    )
    if year_location_periods is not None and len(year_location_periods) > 1:
        period_desc = "、".join(
            f"{_format_month_range_ja(p['months'])}：{p.get('name_ja') or p['id']}"
            for p in year_location_periods
        )
        notes.append(
            f"この年は観測地点の移転により複数の所在地期間にまたがる（{period_desc}）。"
            "原資料の年次集計シートの値は恣意的に分割・再計算せず、そのまま保持した。"
        )
    if event is not None:
        first = event["first_valid_hourly_observation"]
        notes.append(
            "観測開始前の集計値には原数値を変更せず"
            "suspected_placeholder_pre_observationの品質情報を付与した。"
            f"最初の有効な時刻別観測値は{first['source_date']} "
            f"{first['source_hour']}時欄である。"
        )
    return notes


def assemble_annual_document(
    station_id: str,
    year: int,
    source_paths: dict[str, Path],
    station: dict[str, Any],
    approved_structure_findings: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """年次集計シート全枚分の年単位正本を組み立てる。"""

    sheets: list[dict[str, Any]] = []
    matched_annual_findings: list[dict[str, Any]] = []
    for source_element in ELEMENT_SPECS:
        if source_element not in source_paths:
            continue
        source_path = source_paths[source_element]
        source_sha256 = hashlib.sha256(source_path.read_bytes()).hexdigest()
        workbook = xlrd.open_workbook(source_path)
        if workbook.nsheets <= 12:
            raise ValueError(
                f"{source_path.name}: 年次集計シートがありません"
                f"（{workbook.nsheets}枚）。取り込みを保留します。"
            )
        for index in range(12, workbook.nsheets):
            sheets.append(
                extract_annual_sheet(
                    workbook.sheet_by_index(index),
                    source_element,
                    year,
                    station["source"]["workbook_title_fragment_ja"],
                    approved_structure_findings=approved_structure_findings,
                    source_sha256=source_sha256,
                    workbook=workbook,
                    matched_header_findings=matched_annual_findings,
                )
            )
    provided = {
        ELEMENT_SPECS[element]["element_id"] for element in source_paths
    }
    event = observation_start_event(station, year)
    if event is not None:
        first = event["first_valid_hourly_observation"]
        affected = set(first["element_ids"])
        for sheet in sheets:
            if sheet["element_id"] not in affected:
                continue
            el_first_date, el_first_hour = element_first_observation(event, sheet["element_id"])
            el_first_month = int(el_first_date[5:7])
            for entry in sheet.get("daily_values", []):
                if entry["value"] is None:
                    continue
                if entry["date"] < el_first_date:
                    entry["quality_flag"] = SUSPECTED_PLACEHOLDER_FLAG
                elif entry["date"] == el_first_date and el_first_hour > 1:
                    entry["quality_flag"] = PARTIAL_PERIOD_FLAG
            for row in sheet.get("summary_rows", []):
                label = row["label_ja"]
                if label is None or label.startswith("条件"):
                    continue
                quality_by_month: dict[int, str] = {}
                for month, value in row["values_by_month"].items():
                    if value is None:
                        continue
                    if month < el_first_month:
                        quality_by_month[month] = SUSPECTED_PLACEHOLDER_FLAG
                    elif month == el_first_month:
                        quality_by_month[month] = PARTIAL_PERIOD_FLAG
                if quality_by_month:
                    row["quality_flags_by_month"] = quality_by_month
            for row in sheet.get("frequency_rows", []):
                monthly_quality = {
                    month: (
                        SUSPECTED_PLACEHOLDER_FLAG
                        if month < el_first_month
                        else PARTIAL_PERIOD_FLAG
                    )
                    for month, value in row["monthly_percent"].items()
                    if value is not None and month <= el_first_month
                }
                if monthly_quality:
                    row["monthly_quality_flags"] = monthly_quality
                if row["annual_percent"] is not None:
                    # 全年値は観測開始前の月のプレースホルダを含むため、
                    # 原数値のまま品質情報を付与する。
                    row["annual_quality_flag"] = SUSPECTED_PLACEHOLDER_FLAG
    if "temperature_c" in provided:
        separation_policy = (
            "月シートの月別集計（monthly_summary）と年次集計シートの値は"
            "集計方法が異なる場合があるため、上書き・統合せず分けて保持する。"
            "例えば平均気温の月平均は、月シートでは時刻別気温の平均、"
            "年次集計シートでは日平均気温の平均である（再計算で確認）。"
        )
    else:
        sheet_names = "・".join(sheet["sheet_name"] for sheet in sheets)
        separation_policy = (
            "月シートの月別集計（monthly_summary）と年次集計シートの値は、"
            "出典シートと集計方法を区別するため、上書き・統合せず分けて"
            f"保持する。この年の年次集計シートは「{sheet_names}」のみである。"
        )
    year_location_periods = resolve_year_location_periods(station, year)
    location_dataset_fields: dict[str, Any] = {}
    if year_location_periods is not None:
        if len(year_location_periods) == 1:
            location_dataset_fields["location_period_id"] = year_location_periods[0]["id"]
        else:
            location_dataset_fields["spans_multiple_location_periods"] = True
            location_dataset_fields["location_periods"] = [
                {
                    **({"id": p["id"]}),
                    **({"name_ja": p["name_ja"]} if "name_ja" in p else {}),
                    "months": FlowSequence(p["months"]),
                }
                for p in year_location_periods
            ]
    expected_annual_approved = [
        f for f in (approved_structure_findings or [])
        if f.get("sheet_scope") == "annual"
    ]
    if sorted(matched_annual_findings, key=lambda x: x["id"]) != sorted(expected_annual_approved, key=lambda x: x["id"]):
        raise ValueError("年次集計シートの承認済み構造疑義が原セルと一致しません")
    annual_doc: dict[str, Any] = {
        "schema_version": "0.2.0",
        "dataset": {
            "station_id": station_id,
            **location_dataset_fields,
            "year": year,
            "document_type": "annual_workbook_summaries",
            "timezone": "Asia/Tokyo",
            "source_period_id": SOURCE_PERIOD_ID,
            "source_manifest": (
                f"../../../metadata/sources/{station_id}-{year}.yaml"
            ),
            "generator": GENERATOR_PATH,
            "element_availability": {
                element_id: {"status": "not_available_for_period"}
                for element_id in ALL_ELEMENT_IDS
                if element_id not in provided
            },
            **(
                {"quality_provenance": quality_provenance(event)}
                if event is not None
                else {}
            ),
        },
        "aggregation_provenance": {
            "source": "要素別帳票の年次集計シート（月シートとは別のシート）",
            "separation_policy_ja": separation_policy,
        },
        "annual_sheets": sheets,
        "notes": annual_document_notes(sheets, event, year_location_periods),
    }
    if matched_annual_findings:
        annual_doc["source_structure_findings"] = matched_annual_findings
    return annual_doc


# ==========================================
# Canonical YAML assembly
# ==========================================


class FlowSequence(list):
    """短い定義用配列をYAMLの1行表記にする。"""


class QuotedDateStringDumper(yaml.SafeDumper):
    def increase_indent(self, flow: bool = False, indentless: bool = False) -> None:
        return super().increase_indent(flow, False)


def represent_string(dumper: yaml.SafeDumper, value: str) -> yaml.Node:
    style = '"' if len(value) == 10 and value[4] == "-" and value[7] == "-" else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


QuotedDateStringDumper.add_representer(str, represent_string)
QuotedDateStringDumper.add_representer(
    FlowSequence,
    lambda dumper, value: dumper.represent_sequence(
        "tag:yaml.org,2002:seq", value, flow_style=True
    ),
)


def assemble_month_document(
    station_id: str,
    year: int,
    month: int,
    extractions: list[MonthExtraction],
    station: dict[str, Any] | None = None,
) -> dict[str, Any]:
    days = calendar.monthrange(year, month)[1]
    observations: list[dict[str, Any]] = []
    for day in range(1, days + 1):
        source_date = date(year, month, day).isoformat()
        for hour in HOURS:
            values: dict[str, Any] = {}
            flags: dict[str, str] = {}
            raw_values: dict[str, Any] = {}
            for extraction in extractions:
                cell = extraction.hourly[(day, hour)]
                values[extraction.element_id] = cell.value
                if cell.flag is not None:
                    flags[extraction.element_id] = cell.flag
                    if cell.has_raw_value:
                        raw_values[extraction.element_id] = cell.raw_value
            observation: dict[str, Any] = {
                "source_date": source_date,
                "source_hour": hour,
                "values": values,
            }
            if flags:
                observation["flags"] = flags
            if raw_values:
                observation["raw_values"] = raw_values
            observations.append(observation)

    daily_summaries: list[dict[str, Any]] = []
    for day in range(1, days + 1):
        summary: dict[str, Any] = {"date": date(year, month, day).isoformat()}
        flags: dict[str, str] = {}
        raw_values: dict[str, Any] = {}
        for extraction in extractions:
            summary.update(extraction.daily[day - 1])
            flags.update(extraction.daily_flags[day - 1])
            raw_values.update(extraction.daily_raw[day - 1])
        if flags:
            summary["flags"] = flags
        if raw_values:
            summary["raw_values"] = raw_values
        daily_summaries.append(summary)

    monthly_summary: dict[str, Any] = {}
    monthly_flags: dict[str, str] = {}
    monthly_raw: dict[str, Any] = {}
    for extraction in extractions:
        monthly_summary.update(extraction.monthly)
        monthly_flags.update(extraction.monthly_flags)
        monthly_raw.update(extraction.monthly_raw)
    if monthly_flags:
        monthly_summary["flags"] = monthly_flags
    if monthly_raw:
        monthly_summary["raw_values"] = monthly_raw
    if any(f.get("quality_flag") == ANNUAL_BLANK_FLAG for e in extractions for f in e.source_structure_findings):
        monthly_summary.setdefault("quality_flags", {})["precipitation.total_mm"] = "source_summary_no_numeric_daily_values"

    event = observation_start_event(station, year)
    if event is not None:
        first = event["first_valid_hourly_observation"]
        affected_elements = list(first["element_ids"])
        for summary in daily_summaries:
            pre_els: list[str] = []
            partial_els: list[str] = []
            for eid in affected_elements:
                el_date, el_hour = element_first_observation(event, eid)
                if summary["date"] < el_date:
                    pre_els.append(eid)
                elif summary["date"] == el_date and el_hour > 1:
                    partial_els.append(eid)
            if pre_els:
                annotate_aggregate_quality(
                    summary, event, SUSPECTED_PLACEHOLDER_FLAG, pre_els
                )
            if partial_els:
                annotate_aggregate_quality(
                    summary, event, PARTIAL_PERIOD_FLAG, partial_els
                )
        pre_month_els: list[str] = []
        partial_month_els: list[str] = []
        for eid in affected_elements:
            el_date, _ = element_first_observation(event, eid)
            el_month = int(el_date[5:7])
            if month < el_month:
                pre_month_els.append(eid)
            elif month == el_month:
                partial_month_els.append(eid)
        if pre_month_els:
            annotate_aggregate_quality(
                monthly_summary, event, SUSPECTED_PLACEHOLDER_FLAG, pre_month_els
            )
        if partial_month_els:
            annotate_aggregate_quality(
                monthly_summary, event, PARTIAL_PERIOD_FLAG, partial_month_els
            )
            # 観測開始月でもプレースホルダのまま残る既知の集計欄は、
            # 観測所メタデータで明示されたパスだけを格上げする。
            for path in event.get("suspected_placeholder_monthly_paths", []):
                if dig_value(monthly_summary, path) is not None:
                    monthly_summary.setdefault("quality_flags", {})[path] = (
                        SUSPECTED_PLACEHOLDER_FLAG
                    )

    notes = [
        "原資料の1時から24時という時刻表記をsource_hourへそのまま保存する。",
        "空欄・ハイフン・欠測などの特殊表現は0に変換せず、nullとflagsへ分けて保存する。",
        "時刻別観測値、日別集計、月別集計は原資料の欄を区別して保存する。",
        "この観測所・年の公式公開ファイルにない要素は、欠測と区別して"
        "element_availabilityへnot_available_for_periodと記録する。",
    ]
    for extraction in extractions:
        notes.extend(extraction.notes)
    if event is not None:
        first = event["first_valid_hourly_observation"]
        notes.append(
            "観測開始前の日別・月別集計欄の数値（7や42など）は原数値を"
            "変更せず保持し、quality_flagsで"
            "suspected_placeholder_pre_observationと明示した。"
            f"最初の有効な時刻別観測値は{first['source_date']} "
            f"{first['source_hour']}時欄である。"
        )

    return {
        "schema_version": "0.2.0",
        "dataset": {
            "station_id": station_id,
            **(
                {"location_period_id": location_period_id}
                if (location_period_id := resolve_location_period_id(station, year, month)) is not None
                else {}
            ),
            "year": year,
            "month": month,
            "timezone": "Asia/Tokyo",
            "source_period_id": SOURCE_PERIOD_ID,
            "source_manifest": (
                f"../../../metadata/sources/{station_id}-{year}.yaml"
            ),
            "generator": GENERATOR_PATH,
            "observation_schedules": {
                extraction.element_id: FlowSequence(HOURS)
                for extraction in extractions
            },
            "element_availability": {
                element_id: {"status": "not_available_for_period"}
                for element_id in ALL_ELEMENT_IDS
                if element_id
                not in {extraction.element_id for extraction in extractions}
            },
            **(
                {"quality_provenance": quality_provenance(event)}
                if event is not None
                else {}
            ),
        },
        "observations": observations,
        "daily_summaries": daily_summaries,
        "monthly_summary": monthly_summary,
        **({"source_structure_findings": findings} if (findings := [f for e in extractions for f in e.source_structure_findings]) else {}),
        "notes": notes,
    }


def write_yaml(path: Path, document: dict[str, Any]) -> None:
    path = checked_write_path(REPOSITORY_ROOT, path, "data")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.dump(
            document,
            Dumper=QuotedDateStringDumper,
            allow_unicode=True,
            sort_keys=False,
            width=100,
        ),
        encoding="utf-8",
    )


def validate_round_trip(path: Path, expected: dict[str, Any]) -> None:
    parsed = load_yaml_text(path.read_text(encoding="utf-8"))
    if parsed != expected:
        raise ValueError("Generated YAML did not survive a YAML round trip unchanged")


# ==========================================
# Validation report
# ==========================================


def write_validation_report(
    report_path: Path,
    station: dict[str, Any],
    year: int,
    month: int,
    yaml_path: Path,
    extractions: list[MonthExtraction],
    source_verification_rows: list[dict[str, str]],
) -> None:
    days = calendar.monthrange(year, month)[1]
    lines = [
        f"# {station['station']['name_ja']} {year}年{month}月データ検証報告",
        "",
        "## 検証結果",
        "",
        "- 判定：合格（未知の原表記・特異値は推測せず保持）",
        f"- 生成ファイル：`{yaml_path.relative_to(REPOSITORY_ROOT)}`",
        f"- 日数：{days}",
        f"- 時間観測レコード数：{days * 24}",
        f"- 日別集計数：{days}",
        "- YAML再読込：成功（生成直前のデータ構造と一致）",
        f"- 原ExcelのSHA-256：{len(source_verification_rows)}ファイルすべて一致",
        "",
        "## 観測要素別の時刻別セル件数",
        "",
        "| 観測要素 | 原資料上のセル数 | 値あり | null | フラグ |",
        "|---|---:|---:|---:|---|",
    ]
    for extraction in extractions:
        non_null = sum(
            cell.value is not None for cell in extraction.hourly.values()
        )
        flag_counts: dict[str, int] = {}
        for cell in extraction.hourly.values():
            if cell.flag is not None:
                flag_counts[cell.flag] = flag_counts.get(cell.flag, 0) + 1
        flags_text = ", ".join(
            f"`{flag}`: {count}" for flag, count in sorted(flag_counts.items())
        ) or "—"
        lines.append(
            f"| `{extraction.element_id}` | {len(extraction.hourly)} | "
            f"{non_null} | {len(extraction.hourly) - non_null} | {flags_text} |"
        )

    lines.extend(
        [
            "",
            "## 日別・月別集計の再計算照合",
            "",
            "原資料の集計値を時刻値・日別集計から再計算し、許容誤差1e-9で照合した。"
            "不一致がある場合は原資料の値を変更せず、ここに記録する。",
            "",
            "| 照合項目 | 照合件数 | 不一致 |",
            "|---|---:|---:|",
        ]
    )
    for extraction in extractions:
        for label, checked, mismatches in extraction.recompute_checks:
            lines.append(f"| {label} | {checked} | {mismatches} |")

    lines.extend(
        [
            "",
            "## 原Excelの整合性確認",
            "",
            "| 要素 | ファイル | SHA-256 | 判定 |",
            "|---|---|---|---|",
        ]
    )
    for row in source_verification_rows:
        lines.append(
            f"| `{row['element']}` | `{row['file']}` | "
            f"`{row['sha256']}` | {row['status']} |"
        )

    notes = [note for extraction in extractions for note in extraction.notes]
    if notes:
        lines.extend(["", "## 特記事項", ""])
        lines.extend(f"- {note}" for note in notes)

    lines.extend(
        [
            "",
            "## 現段階での保留事項",
            "",
            "- 1時から24時の各値が示す観測・集計区間は、原資料の表記を維持した。",
            "- 空欄は0と断定せず、`null`と`source_blank`で保存した。",
            "- 要素別帳票の年次集計シートは、月シート集計と集計方法が"
            "異なる場合があるため、年単位の正本"
            "annual-workbook-summaries.yamlへ分けて採録した。",
            "",
        ]
    )
    report_path = checked_write_path(REPOSITORY_ROOT, report_path, "reports")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines), encoding="utf-8")


# ==========================================
# Command-line interface
# ==========================================


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="その他の観測所の年別Excelを月別YAMLへ変換する。"
    )
    parser.add_argument("--station", required=True, help="観測所ID")
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument(
        "--month", type=int, choices=range(1, 13),
        help="省略時は1月から12月まで生成する。",
    )
    parser.add_argument("--source-directory", type=Path)
    parser.add_argument(
        "--download-missing",
        action="store_true",
        help="不足するExcelをsource manifestのURLから取得する。",
    )
    return parser.parse_args()


def validate_approved_structure_findings(
    station_id: str,
    year: int,
    manifest: dict[str, Any],
    approved: Any,
    station_title_fragment: str | None = None,
) -> list[dict[str, Any]]:
    """マニフェスト記載の出典版別構造疑義を観測所・年・SHA-256・承認条件まで検証する。"""

    if not approved:
        return []
    if not isinstance(approved, list) or not all(isinstance(item, dict) for item in approved):
        raise ValueError("出典版別の構造疑義の形式が不正です")
    sha_by_element = {
        entry.get("element"): entry.get("sha256")
        for entry in manifest.get("files", [])
        if isinstance(entry, dict)
    }
    seen_ids: set[str] = set()
    dup_count = 0
    for finding in approved:
        fid = finding.get("id")
        if not isinstance(fid, str) or not fid.strip() or fid in seen_ids:
            raise ValueError(f"出典版別の構造疑義 id が不正または重複しています: {fid!r}")
        seen_ids.add(fid)
        reason = finding.get("reason_ja")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("出典版別の構造疑義 reason_ja が空です")
        try:
            parsed_dt = datetime.fromisoformat(str(finding.get("detected_at", "")))
            if parsed_dt.utcoffset() is None:
                raise ValueError("missing tz")
        except ValueError as exc:
            raise ValueError("出典版別の構造疑義 detected_at がタイムゾーン付きISO 8601ではありません") from exc

        qflag = finding.get("quality_flag")
        if qflag == "source_duplicate_day_inconsistent":
            dup_count += 1
            if dup_count > 1:
                raise ValueError("日の重複欄の構造疑義は1件のみ許容されます")
            precipitation_sha = sha_by_element.get("precipitation")
            if not precipitation_sha:
                raise ValueError("降水量出典ファイルのSHA-256がマニフェストに存在しません")
            expected_fields = {
                "id": f"{station_id}-{year}-07-duplicate-day-{precipitation_sha[:12]}",
                "source_element": "precipitation",
                "source_date": f"{year}-07-16",
                "source_sheet": "７月",
                "source_cell": "AD19",
                "primary_day_cell": "A19",
                "primary_day_raw": 16.0,
                "duplicate_day_raw": 15.0,
                "quality_flag": "source_duplicate_day_inconsistent",
                "status": "suspected_source_inconsistency",
                "source_sha256": precipitation_sha,
            }
            for key, expected in expected_fields.items():
                if finding.get(key) != expected:
                    raise ValueError(
                        f"出典版別の構造疑義 {key} が一致しません: {finding.get(key)!r} != {expected!r}"
                    )
        elif qflag in LEGACY_FINDING_FLAGS:
            validate_legacy_finding(finding, year, sha_by_element)
        elif qflag in HEADER_INCONSISTENCY_FLAGS:
            source_element = finding.get("source_element")
            if source_element not in ELEMENT_SPECS:
                raise ValueError(f"題字誤記の source_element が不正です: {source_element!r}")
            expected_sha = sha_by_element.get(source_element)
            if not expected_sha or finding.get("source_sha256") != expected_sha:
                raise ValueError(
                    f"題字誤記の source_sha256 がマニフェストと一致しません: "
                    f"{finding.get('source_sha256')!r} != {expected_sha!r}"
                )
            if finding.get("status") != "owner_approved_source_header_inconsistency":
                raise ValueError(f"題字誤記の status が不正です: {finding.get('status')!r}")
            if finding.get("approval_status") != "owner_approved":
                raise ValueError(
                    f"題字誤記はオーナー承認（approval_status='owner_approved'）が必要です: "
                    f"{finding.get('approval_status')!r}"
                )
            approved_by = finding.get("approved_by")
            if not isinstance(approved_by, str) or not approved_by.strip():
                raise ValueError("題字誤記の approved_by が空です")
            try:
                date.fromisoformat(str(finding.get("approved_on", "")))
            except ValueError as exc:
                raise ValueError("題字誤記の approved_on がYYYY-MM-DD形式ではありません") from exc
            source_sheet = finding.get("source_sheet")
            if not isinstance(source_sheet, str) or not source_sheet.strip():
                raise ValueError("題字誤記の source_sheet が空です")
            row, _ = parse_a1_cell(finding.get("source_cell"))
            if row != 0:
                raise ValueError(f"題字誤記の source_cell は1行目である必要があります: {finding.get('source_cell')!r}")
            scope = finding.get("sheet_scope")
            if scope not in ("monthly", "annual"):
                raise ValueError(f"題字誤記の sheet_scope が不正です: {scope!r}")
            if qflag == UNNAMED_STATION_FLAG:
                validate_listing_attribution(finding, year, station_title_fragment, manifest)
            elif qflag == "source_annual_sheet_station_title_inconsistent":
                if scope != "annual" or finding.get("source_cell") != "A1":
                    raise ValueError("年次シート観測所名誤記は sheet_scope='annual' かつ source_cell='A1' である必要があります")
                if not isinstance(finding.get("raw_value"), str) or not finding["raw_value"].strip():
                    raise ValueError("年次シート観測所名誤記の raw_value が空です")
                if station_title_fragment is not None and finding.get("expected_value") != station_title_fragment:
                    raise ValueError(
                        f"年次シート観測所名誤記の expected_value が一致しません: "
                        f"{finding.get('expected_value')!r} != {station_title_fragment!r}"
                    )
            else:
                if not isinstance(finding.get("raw_value"), (int, float)):
                    raise ValueError("題字年誤記の raw_value は数値である必要があります")
                exp_val = finding.get("expected_value")
                if not isinstance(exp_val, (int, float)) or float(exp_val) != float(year):
                    raise ValueError(
                        f"題字年誤記の expected_value が対象年と一致しません: {exp_val!r} != {year}"
                    )
                if scope == "monthly":
                    sm = finding.get("source_month")
                    if not isinstance(sm, int) or isinstance(sm, bool) or not (1 <= sm <= 12):
                        raise ValueError(f"月次題字年誤記の source_month が不正です: {sm!r}")
                else:
                    if finding.get("source_month") is not None:
                        raise ValueError("年次題字年誤記に source_month は設定できません")
        else:
            raise ValueError(f"未対応の quality_flag です: {qflag!r}")
    return approved


def main() -> int:
    arguments = parse_arguments()
    validate_station_id(arguments.station)
    validate_year(arguments.year)
    station = load_yaml(
        REPOSITORY_ROOT / "metadata" / "stations" / f"{arguments.station}.yaml"
    )
    if station["station"]["id"] != arguments.station:
        raise ValueError("観測所メタデータのIDが一致しません。")
    manifest = load_yaml(
        REPOSITORY_ROOT
        / "metadata"
        / "sources"
        / f"{arguments.station}-{arguments.year}.yaml"
    )
    collection = manifest["source_collection"]
    if (
        collection["station_id"] != arguments.station
        or collection["year"] != arguments.year
    ):
        raise ValueError("出典マニフェストの観測所・年が一致しません。")

    source_directory = arguments.source_directory or (
        REPOSITORY_ROOT
        / "build"
        / f"source-{arguments.station}-{arguments.year}"
    )
    source_paths, verification_rows = prepare_source_files(
        manifest, source_directory, arguments.download_missing
    )

    approved = validate_approved_structure_findings(
        arguments.station,
        arguments.year,
        manifest,
        manifest.get("source_structure_findings", []),
        station_title_fragment=station["source"]["workbook_title_fragment_ja"],
    )
    months = [arguments.month] if arguments.month else list(range(1, 13))
    for month in months:
        extractions = extract_month(
            source_paths, station, arguments.year, month, approved
        )
        document = assemble_month_document(
            arguments.station, arguments.year, month, extractions, station
        )
        expected_month_findings = [
            f for f in approved
            if (f.get("quality_flag") == "source_duplicate_day_inconsistent" and f["source_date"][:7] == f"{arguments.year}-{month:02d}")
            or (f.get("sheet_scope") == "monthly" and f.get("source_month") == month)
        ]
        actual_month_findings = document.get("source_structure_findings", [])
        if sorted(actual_month_findings, key=lambda x: x["id"]) != sorted(expected_month_findings, key=lambda x: x["id"]):
            raise ValueError("承認済み構造疑義の原セルが一致しない")
        # 原資料版と結び付いた疑義の参照だけを付与する。採録セルは変更しない。
        annotate_registered_findings(document, REPOSITORY_ROOT)
        yaml_path = (
            REPOSITORY_ROOT
            / "data"
            / arguments.station
            / str(arguments.year)
            / f"{month:02d}.yaml"
        )
        report_path = (
            REPOSITORY_ROOT
            / "reports"
            / f"validation-{arguments.station}-{arguments.year}-{month:02d}.md"
        )
        write_yaml(yaml_path, document)
        validate_round_trip(yaml_path, document)
        write_validation_report(
            report_path,
            station,
            arguments.year,
            month,
            yaml_path,
            extractions,
            verification_rows,
        )
        print(f"Generated: {yaml_path.relative_to(REPOSITORY_ROOT)}")
        print(f"Validated: {report_path.relative_to(REPOSITORY_ROOT)}")

    annual_document = assemble_annual_document(
        arguments.station, arguments.year, source_paths, station,
        approved_structure_findings=approved,
    )
    annual_path = (
        REPOSITORY_ROOT
        / "data"
        / arguments.station
        / str(arguments.year)
        / "annual-workbook-summaries.yaml"
    )
    write_yaml(annual_path, annual_document)
    validate_round_trip(annual_path, annual_document)
    print(f"Generated: {annual_path.relative_to(REPOSITORY_ROOT)}")
    return 0


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (FileNotFoundError, TypeError, ValueError, xlrd.XLRDError) as error:
        print(f"ERROR: {error}", file=sys.stderr)
        raise SystemExit(1)
