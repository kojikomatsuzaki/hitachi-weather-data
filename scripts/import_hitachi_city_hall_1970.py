"""1970年の歴史Excelを月別YAMLへ採録する。

1969年と同じ一括ZIP内の年別Excelを原資料とする。
気温・湿度・現地気圧・海面気圧の見出しは1956〜1969年と同じ3・9・15・21時で、
天気シートの題字は「(13)天気（９時）」（全角）、集計表も「天気の出現頻度（９時）」
（全角）である（1969年は集計表が半角「9時」だった）。降水量の時刻別欄は
1958〜1969年と同様に全12か月に値があり（値のある時刻のみ記録）。
文字列注記があれば数値化せず原文字列を保持する。
海面気圧は1958年7月に記録が始まり、1959〜1969年に続き1970年も全月・全セルに
値がある。ただし海面気圧と現地気圧の差が他のセルの約5〜8hPaと大きく
異なるセルが19件ある（1月2日21時欄、1月3日3時・9時欄、7月25日15時・21時欄、
7月26日3時・9時欄、8月23日9時欄、9月17日9時・15時・21時欄、9月18日3時・9時欄、
10月7日15時・21時欄、10月8日3時・9時欄、12月28日15時欄は海面気圧と現地気圧が
同値、8月9日9時欄は差10.3hPa）。
いずれも見出しどおりに記録し、空欄を0へ変換しない。
各月の見出しを照合し、空欄・記号・原文字列を推測で補わず保持する。
原ZIPと内部XLSをSHA-256で検証し、LibreOfficeで作った読取用XLSXだけを解析する。
"""

from __future__ import annotations

import argparse
import calendar
import hashlib
import shutil
import subprocess
import unicodedata
import urllib.request
import zipfile
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from pathlib import Path
from typing import Any

import openpyxl
import yaml

if __package__:
    from .source_yaml import load_yaml_text
else:
    from source_yaml import load_yaml_text

ROOT = Path(__file__).resolve().parents[1]
YEAR = 1970
FOUR_TIMES = [3, 9, 15, 21]
ALL_HOURS = list(range(1, 25))
DAYLIGHT_HOURS = list(range(4, 21))
WEATHER_HOUR = 9
SCHEDULES = {
    "temperature_c": FOUR_TIMES,
    "relative_humidity_percent": FOUR_TIMES,
    "precipitation_mm": ALL_HOURS,
    "station_pressure_hpa": FOUR_TIMES,
    "sea_level_pressure_hpa": FOUR_TIMES,
    "sunshine_duration_h": DAYLIGHT_HOURS,
    "wind_speed_m_s": ALL_HOURS,
    "wind_direction": ALL_HOURS,
    "weather_code": [WEATHER_HOUR],
}
WEATHER_TEXT_TO_CODE = {
    "快晴": 0, "晴れ": 1, "薄曇り": 2, "曇り": 3, "煙霧": 10, "霧": 40,
    "霧雨": 50, "雨": 60, "にわか雨": 70, "雪": 80, "にわか雪": 85,
    "みぞれ": 88, "不明": 90,
}
WIND_DIRECTION_CODES = {
    "N", "NNE", "NE", "ENE", "E", "ESE", "SE", "SSE",
    "S", "SSW", "SW", "WSW", "W", "WNW", "NW", "NNW", "CALM",
}
# 全天日射量・露点温度の配布ZIP（年別Excelが無いことの確認用）
ABSENT_ARCHIVES = {
    "global_solar_radiation": (
        "https://tenki.city.hitachi.lg.jp/storage/uploads/files/20220329_00000540.zip",
        "f33cb9004daadeef887ac162eca59cfc6e87e263a3194289535fff7472d852c0",
        "sunF1970.xls",
    ),
    "dew_point_temperature": (
        "https://tenki.city.hitachi.lg.jp/storage/uploads/files/20220329_00000448.zip",
        "bf6957b65adafff5e0e612e58b374822ae0597730bc2678236d6460a20caf201",
        "dewp1970.xls",
    ),
}


@dataclass(frozen=True)
class SourceCell:
    value: Any
    flag: str | None = None
    raw_value: Any = None
    has_raw_value: bool = False


@dataclass(frozen=True)
class ElementExtraction:
    element_id: str
    cells: dict[tuple[int, int], SourceCell]


class FlowSequence(list):
    """短い定義用配列をYAMLの1行表記にする。"""


def sha256_bytes(value: bytes) -> str:
    return hashlib.sha256(value).hexdigest()


def sha256_path(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def convert_to_xlsx(original: Path, converted_dir: Path) -> Path:
    converted = converted_dir / f"{original.stem}.xlsx"
    if converted.exists():
        return converted
    office = shutil.which("soffice") or shutil.which("libreoffice")
    if office is None:
        raise FileNotFoundError("LibreOffice is required for legacy XLS conversion")
    profile = converted_dir / f"profile-{original.stem}"
    profile.mkdir(exist_ok=True)
    subprocess.run(
        [office, "--headless", f"-env:UserInstallation={profile.resolve().as_uri()}",
         "--convert-to", "xlsx", "--outdir", str(converted_dir), str(original)],
        check=True, timeout=180, stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT, text=True,
    )
    if not converted.exists():
        raise ValueError(f"LibreOffice did not create {converted.name}")
    return converted


def prepare_sources(source_directory: Path, download_missing: bool):
    manifest_path = ROOT / "metadata" / "sources" / f"hitachi-city-hall-{YEAR}.yaml"
    manifest = load_yaml_text(manifest_path.read_text(encoding="utf-8"))
    original_dir = source_directory / "original"
    converted_dir = source_directory / "converted"
    original_dir.mkdir(parents=True, exist_ok=True)
    converted_dir.mkdir(parents=True, exist_ok=True)
    source_paths: dict[str, Path] = {}
    rows: list[dict[str, str]] = []

    for entry in manifest["files"]:
        element = entry["element"]
        archive_path = source_directory / f"{element}.zip"
        if not archive_path.exists():
            if not download_missing:
                raise FileNotFoundError(f"Missing archive: {archive_path}; use --download-missing")
            urllib.request.urlretrieve(entry["url"], archive_path)
        if sha256_path(archive_path) != entry["archive_sha256"]:
            raise ValueError(f"ZIP SHA-256 mismatch: {archive_path.name}")
        with zipfile.ZipFile(archive_path) as archive:
            original_bytes = archive.read(entry["archive_member"])
        if sha256_bytes(original_bytes) != entry["member_sha256"]:
            raise ValueError(f"Internal XLS SHA-256 mismatch: {entry['archive_member']}")
        original_path = original_dir / entry["archive_member"]
        if not original_path.exists() or sha256_path(original_path) != entry["member_sha256"]:
            original_path.write_bytes(original_bytes)
        source_paths[element] = convert_to_xlsx(original_path, converted_dir)
        rows.append({
            "element": element, "archive": archive_path.name,
            "member": entry["archive_member"],
            "archive_sha256": entry["archive_sha256"],
            "member_sha256": entry["member_sha256"], "status": "verified",
        })

    for element, (url, archive_sha, member) in ABSENT_ARCHIVES.items():
        archive_path = source_directory / f"{element}.zip"
        if not archive_path.exists():
            if not download_missing:
                raise FileNotFoundError(f"Missing archive: {archive_path}; use --download-missing")
            urllib.request.urlretrieve(url, archive_path)
        if sha256_path(archive_path) != archive_sha:
            raise ValueError(f"ZIP SHA-256 mismatch: {archive_path.name}")
        with zipfile.ZipFile(archive_path) as archive:
            if any(Path(n).name.casefold() == member.casefold() for n in archive.namelist()):
                raise ValueError(f"Unexpected {member} found; update availability metadata")
        rows.append({
            "element": element, "archive": archive_path.name,
            "member": f"{member} (not present)", "archive_sha256": archive_sha,
            "member_sha256": "not_applicable",
            "status": "archive_verified_member_absent",
        })
    return manifest, source_paths, rows


_WORKBOOKS: dict[Path, Any] = {}


def workbook(path: Path):
    if path not in _WORKBOOKS:
        _WORKBOOKS[path] = openpyxl.load_workbook(path, data_only=True)
    return _WORKBOOKS[path]


def cell_value(sheet, row: int, column: int):
    return sheet.cell(row + 1, column + 1).value


def convert_cell(raw: Any, *, integer: bool = False) -> SourceCell:
    """空欄・記号・原文字列を0へ変換せず、値とフラグへ分ける。"""
    if raw is None:
        return SourceCell(None, "source_blank")
    if isinstance(raw, bool):
        return SourceCell(int(raw))
    if isinstance(raw, (int, float)):
        return SourceCell(int(raw) if integer else float(raw))
    if isinstance(raw, str):
        normalized = raw.strip()
        if normalized == "欠測":
            return SourceCell(None, "source_missing", raw, True)
        if normalized == "":
            return SourceCell(None, "source_whitespace", raw, True)
        if normalized == "-":
            return SourceCell(None, "source_dash", raw, True)
        if normalized == "***":
            return SourceCell(None, "source_triple_asterisk", raw, True)
        if normalized.startswith("#"):
            return SourceCell(None, f"source_excel_error:{normalized}", raw, True)
        preserve = raw != normalized
        return SourceCell(normalized, None, raw if preserve else None, preserve)
    raise TypeError(f"Unsupported Excel cell value: {raw!r}")


def integer_value(value: Any) -> int | None:
    if isinstance(value, (int, float)) and float(value).is_integer():
        return int(value)
    if isinstance(value, str) and value.strip().isdigit():
        return int(value.strip())
    return None


def extract_table(path: Path, month: int, element_id: str, *,
                  header_row: int, first_day_row: int,
                  columns_by_hour: dict[int, int],
                  numeric: bool = True) -> ElementExtraction:
    sheet = workbook(path).worksheets[month - 1]
    for hour, column in columns_by_hour.items():
        actual = integer_value(cell_value(sheet, header_row, column))
        if actual != hour:
            raise ValueError(
                f"Expected hour {hour} at row {header_row}, column {column} "
                f"in {path.name} sheet {sheet.title!r}; found {actual!r}")
    days = calendar.monthrange(YEAR, month)[1]
    cells: dict[tuple[int, int], SourceCell] = {}
    for day in range(1, days + 1):
        row = first_day_row + day - 1
        if integer_value(cell_value(sheet, row, 0)) != day:
            raise ValueError(f"Expected day {day} at row {row} in {path.name}")
        for hour, column in columns_by_hour.items():
            cell = convert_cell(cell_value(sheet, row, column))
            if numeric and isinstance(cell.value, str) and cell.flag is None:
                # 数値要素の欄にある文字列注記は数値化せず原文字列を保持する
                cell = SourceCell(None, "unrecognized_source_value",
                                  cell.value, True)
            cells[(day, hour)] = cell
    return ElementExtraction(element_id, cells)


def extract_wind_direction(path: Path, month: int) -> ElementExtraction:
    raw = extract_table(path, month, "wind_direction", header_row=1,
                        first_day_row=2, columns_by_hour={h: h for h in ALL_HOURS},
                        numeric=False)
    converted = {}
    for key, cell in raw.cells.items():
        if cell.value is None:
            converted[key] = cell
            continue
        direction = unicodedata.normalize("NFKC", str(cell.value)).upper()
        if direction not in WIND_DIRECTION_CODES:
            raw_value = cell.raw_value if cell.has_raw_value else cell.value
            converted[key] = SourceCell(None, "unrecognized_source_value", raw_value, True)
            continue
        raw_value = cell.raw_value if cell.has_raw_value else cell.value
        preserve = cell.has_raw_value or raw_value != direction
        converted[key] = SourceCell(direction, cell.flag,
                                     raw_value if preserve else None, preserve)
    return ElementExtraction("wind_direction", converted)


def extract_weather(path: Path, month: int) -> ElementExtraction:
    sheet = workbook(path)["天気"]
    title = str(cell_value(sheet, 0, 0) or "").strip()
    if "９時" not in title and "9時" not in title:
        raise ValueError(f"Weather sheet title changed: {title!r}")
    text_column = month
    code_column = 18 + month
    if integer_value(cell_value(sheet, 2, text_column)) != month:
        raise ValueError(f"Could not locate weather text column for month {month}")
    if integer_value(cell_value(sheet, 2, code_column)) != month:
        raise ValueError(f"Could not locate weather code column for month {month}")
    days = calendar.monthrange(YEAR, month)[1]
    cells: dict[tuple[int, int], SourceCell] = {}
    for day in range(1, days + 1):
        row = 4 + day - 1
        if integer_value(cell_value(sheet, row, 0)) != day:
            raise ValueError(f"Could not locate weather row for day {day}")
        text_cell = convert_cell(cell_value(sheet, row, text_column))
        code_cell = convert_cell(cell_value(sheet, row, code_column), integer=True)
        if text_cell.value is None:
            cells[(day, WEATHER_HOUR)] = text_cell
            continue
        weather_text = str(text_cell.value)
        if weather_text not in WEATHER_TEXT_TO_CODE:
            cells[(day, WEATHER_HOUR)] = SourceCell(
                None, "unrecognized_source_value", weather_text, True)
            continue
        code = WEATHER_TEXT_TO_CODE[weather_text]
        if code_cell.value is not None and code_cell.value != code:
            raise ValueError(
                f"Weather text/code mismatch on day {day}: {weather_text!r} != {code_cell.value!r}")
        cells[(day, WEATHER_HOUR)] = SourceCell(code)
    return ElementExtraction("weather_code", cells)


def extract_month(source_paths, month: int) -> list[ElementExtraction]:
    four = {hour: i + 1 for i, hour in enumerate(FOUR_TIMES)}
    daylight = {hour: hour - 3 for hour in DAYLIGHT_HOURS}
    hourly = {hour: hour for hour in ALL_HOURS}
    return [
        extract_table(source_paths["temperature"], month, "temperature_c",
                      header_row=1, first_day_row=2, columns_by_hour=four),
        extract_table(source_paths["humidity"], month, "relative_humidity_percent",
                      header_row=1, first_day_row=2, columns_by_hour=four),
        extract_table(source_paths["precipitation"], month, "precipitation_mm",
                      header_row=2, first_day_row=3, columns_by_hour=hourly),
        extract_table(source_paths["pressure"], month, "station_pressure_hpa",
                      header_row=1, first_day_row=2, columns_by_hour=four),
        extract_table(source_paths["pressure"], month, "sea_level_pressure_hpa",
                      header_row=37, first_day_row=38, columns_by_hour=four),
        extract_table(source_paths["sunshine_duration"], month, "sunshine_duration_h",
                      header_row=1, first_day_row=2, columns_by_hour=daylight),
        extract_table(source_paths["wind_speed"], month, "wind_speed_m_s",
                      header_row=1, first_day_row=3, columns_by_hour=hourly),
        extract_wind_direction(source_paths["wind_direction"], month),
        extract_weather(source_paths["weather_code"], month),
    ]


def format_time_value(raw: Any) -> tuple[Any, str | None, Any, bool]:
    """時刻セルを (値, フラグ, 原値, 原値あり) へ。意味が確認できる場合だけHH:MM。"""
    if raw is None:
        return None, "source_blank", None, False
    if isinstance(raw, str):
        cell = convert_cell(raw)
        return cell.value, cell.flag, cell.raw_value, cell.has_raw_value
    if isinstance(raw, timedelta):
        total = raw.total_seconds()
        if total >= 86400:
            serial = total / 86400
            return f"source_excel_serial:{serial:g}", None, serial, True
        hours, rem = divmod(int(total), 3600)
        minutes, seconds = divmod(rem, 60)
        text = f"{hours:02d}:{minutes:02d}"
        if seconds:
            text += f":{seconds:02d}"
        return text, None, None, False
    if isinstance(raw, time):
        text = f"{raw.hour:02d}:{raw.minute:02d}"
        if raw.second:
            text += f":{raw.second:02d}"
        return text, None, None, False
    if isinstance(raw, datetime):
        serial = (raw - datetime(1899, 12, 30)).total_seconds() / 86400
        return f"source_excel_serial:{serial:g}", None, serial, True
    if isinstance(raw, (int, float)):
        value = float(raw)
        if 0 <= value < 1:
            return format_time_value(timedelta(days=value))
        if value.is_integer() and 0 <= value <= 24:
            return f"{int(value):02d}:00", None, None, False
        return f"source_excel_serial:{value:g}", None, value, True
    raise TypeError(f"Unsupported time cell value: {raw!r}")


# 日別集計: (グループ, 原資料キー, 行オフセット, {フィールド: (列, 種別)})
SUMMARY_FIELDS = {
    "temperature": ("temperature", 1, {
        "mean_c": (5, "number"), "maximum.value_c": (6, "number"),
        "maximum.time": (7, "time"), "minimum.value_c": (8, "number"),
        "minimum.time": (9, "time")}),
    "humidity": ("humidity", 1, {
        "mean_percent": (5, "number"), "minimum.value_percent": (6, "number"),
        "minimum.time": (7, "time")}),
    "precipitation": ("precipitation", 2, {
        "total_mm": (25, "number"), "maximum_one_hour.value_mm": (27, "number"),
        "maximum_one_hour.time": (28, "time"),
        "maximum_ten_minutes.value_mm": (30, "number"),
        "maximum_ten_minutes.time": (31, "time")}),
    "station_pressure": ("pressure", 1, {
        "mean_hpa": (5, "number"), "maximum.value_hpa": (6, "number"),
        "maximum.time": (7, "time"), "minimum.value_hpa": (8, "number"),
        "minimum.time": (9, "time")}),
    "sunshine_duration": ("sunshine_duration", 1, {"total_h": (18, "number")}),
    "wind": ("wind_speed", 2, {
        "mean_speed_m_s": (25, "number"),
        "maximum_10_minute.direction": (28, "text"),
        "maximum_10_minute.speed_m_s": (29, "number"),
        "maximum_10_minute.time": (30, "time"),
        "maximum_instantaneous.direction": (32, "text"),
        "maximum_instantaneous.speed_m_s": (33, "number"),
        "maximum_instantaneous.time": (34, "time")}),
}
SUMMARY_STRUCTURE = {
    "temperature": {"mean_c": None, "maximum": {"value_c": None, "time": None},
                    "minimum": {"value_c": None, "time": None}},
    "humidity": {"mean_percent": None, "minimum": {"value_percent": None, "time": None}},
    "precipitation": {"total_mm": None,
                      "maximum_one_hour": {"value_mm": None, "time": None},
                      "maximum_ten_minutes": {"value_mm": None, "time": None}},
    "station_pressure": {"mean_hpa": None, "maximum": {"value_hpa": None, "time": None},
                         "minimum": {"value_hpa": None, "time": None}},
    "sunshine_duration": {"total_h": None},
    "wind": {"mean_speed_m_s": None,
             "maximum_10_minute": {"direction": None, "speed_m_s": None, "time": None},
             "maximum_instantaneous": {"direction": None, "speed_m_s": None, "time": None}},
}


def set_nested(target: dict, dotted: str, value: Any) -> None:
    parts = dotted.split(".")
    for part in parts[:-1]:
        target = target[part]
    target[parts[-1]] = value


def extract_daily_summaries(source_paths, month: int) -> list[dict[str, Any]]:
    import copy
    days = calendar.monthrange(YEAR, month)[1]
    sheets = {
        group: workbook(source_paths[key]).worksheets[month - 1]
        for group, (key, _offset, _fields) in SUMMARY_FIELDS.items()
    }
    summaries = []
    for day in range(1, days + 1):
        summary: dict[str, Any] = {"date": date(YEAR, month, day).isoformat()}
        flags: dict[str, str] = {}
        raw_values: dict[str, Any] = {}
        for group, (_key, row_offset, fields) in SUMMARY_FIELDS.items():
            summary[group] = copy.deepcopy(SUMMARY_STRUCTURE[group])
            sheet = sheets[group]
            for field_path, (column, kind) in fields.items():
                raw = cell_value(sheet, day + row_offset, column)
                dotted = f"{group}.{field_path}"
                if kind == "time":
                    value, flag, raw_value, has_raw = format_time_value(raw)
                else:
                    cell = convert_cell(raw)
                    value, flag = cell.value, cell.flag
                    raw_value, has_raw = cell.raw_value, cell.has_raw_value
                    if kind == "number" and isinstance(value, str) and flag is None:
                        value, flag, raw_value, has_raw = (
                            None, "unrecognized_source_value", value, True)
                    if kind == "text" and value is not None:
                        direction = unicodedata.normalize("NFKC", str(value)).upper()
                        if direction in WIND_DIRECTION_CODES:
                            if direction != value:
                                raw_value, has_raw = value, True
                            value = direction
                set_nested(summary[group], field_path, value)
                if flag is not None:
                    flags[dotted] = flag
                if has_raw and raw_value is not None:
                    raw_values[dotted] = raw_value
        if flags:
            summary["flags"] = flags
        if raw_values:
            summary["raw_values"] = raw_values
        summaries.append(summary)
    return summaries


def month_notes(month: int, extractions) -> list[str]:
    notes = [
        "観測要素ごとに異なる原資料上の観測時刻を保持する。",
        "原資料の見出しを月ごとに照合し、記載のない時刻は補完していない。",
        "時刻別観測値と日別集計値を別々に収録する。",
        "全天日射量と露点温度の年別Excelは原資料ZIP内に存在しない。",
        "気温・湿度・現地気圧・海面気圧の見出しは3時・9時・15時・21時である"
        "（1956年と同じ。1955年までは気温・湿度・現地気圧が6時・9時・14時・22時）。",
        "天気シートの題字は「(13)天気（９時）」（全角）であり、集計表の題字"
        "「天気の出現頻度（９時）」（全角）とも時刻は一致するため9時として記録した。",
    ]
    by_element = {e.element_id: e for e in extractions}
    for element_id in ("precipitation_mm", "sea_level_pressure_hpa"):
        cells = by_element[element_id].cells
        if all(c.value is None and c.flag == "source_blank" for c in cells.values()):
            label = "降水量" if element_id == "precipitation_mm" else "海面気圧"
            notes.append(f"{label}の時刻別セルはこの月の全日・全時刻で空欄である"
                         f"（{len(cells)}セル）。")
    sea = by_element["sea_level_pressure_hpa"].cells
    if any(c.value is not None for c in sea.values()):
        notes.append(
            "海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。"
            "1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1970年は全月値がある。")
    precip = by_element["precipitation_mm"].cells
    if any(c.value is not None for c in precip.values()):
        notes.append(
            "降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、"
            "他のセルは空欄である。空欄を0と断定せず、nullとsource_blankで保存する。")
    labels = {"precipitation_mm": "降水量", "sunshine_duration_h": "日照時間"}
    for element_id, label in labels.items():
        for (day, hour), cell in sorted(by_element[element_id].cells.items()):
            if cell.flag == "unrecognized_source_value":
                notes.append(
                    f"{label}の{month}月{day}日{hour}時欄には文字列注記"
                    f"「{cell.raw_value}」がある。数値化せず、nullと"
                    "unrecognized_source_value、raw_valuesの原文字列で保存する。"
                    "解釈せずセルの位置どおりに記録する。")
    station = by_element["station_pressure_hpa"].cells
    for (day, hour), cell in sorted(sea.items()):
        if cell.value is not None and (cell.value > 1040 or
                (station[(day, hour)].value is not None and
                 not 4 <= cell.value - station[(day, hour)].value <= 9)):
            notes.append(
                f"海面気圧の{month}月{day}日{hour}時欄は{cell.value}hPa、"
                f"同時刻の現地気圧は{station[(day, hour)].value}hPaと記録されており、"
                "両者の差は他のセルの約5〜8hPaと大きく異なる。"
                "原資料の日平均にもこれらの値が算入されている。"
                "誤記かどうかは確定できないため、変更せず原資料どおり記録する。")
    for (day, hour), cell in sorted(by_element["sunshine_duration_h"].cells.items()):
        if cell.value is not None and cell.value > 1.0:
            notes.append(
                f"日照時間の{month}月{day}日{hour}時欄は{cell.value}時間と記録されており、"
                "1時間の欄の値を上回る。原資料の日合計にもこの値が算入されている。"
                "誤記かどうかは確定できないため、変更せず原資料どおり記録する。")
    return notes


def assemble(month: int, extractions, summaries, manifest) -> dict[str, Any]:
    days = calendar.monthrange(YEAR, month)[1]
    by_element = {e.element_id: e for e in extractions}
    observations = []
    for day in range(1, days + 1):
        for hour in ALL_HOURS:
            values: dict[str, Any] = {}
            flags: dict[str, str] = {}
            raw_values: dict[str, Any] = {}
            for element_id in SCHEDULES:
                cell = by_element[element_id].cells.get((day, hour))
                if cell is None:
                    continue
                values[element_id] = cell.value
                if cell.flag is not None:
                    flags[element_id] = cell.flag
                if cell.has_raw_value and cell.raw_value is not None:
                    raw_values[element_id] = cell.raw_value
            observation: dict[str, Any] = {
                "source_date": date(YEAR, month, day).isoformat(),
                "source_hour": hour,
                "values": values,
            }
            if flags:
                observation["flags"] = flags
            if raw_values:
                observation["raw_values"] = raw_values
            observations.append(observation)

    layouts = {}
    for element_id, columns in (("precipitation_mm", ALL_HOURS),
                                ("sea_level_pressure_hpa", FOUR_TIMES)):
        cells = by_element[element_id].cells
        if all(c.value is None and c.flag == "source_blank" for c in cells.values()):
            status = "no_hourly_values_in_month"
        else:
            status = "values_present"
        layout: dict[str, Any] = {
            "source_columns": FlowSequence(columns), "status": status}
        if element_id == "precipitation_mm" and status == "no_hourly_values_in_month":
            layout["available_as"] = "daily_summary"
        layouts[element_id] = layout

    return {
        "schema_version": "0.2.0",
        "dataset": {
            "station_id": "hitachi-city-hall",
            "year": YEAR,
            "month": month,
            "timezone": "Asia/Tokyo",
            "source_period_id": "historical_annual_workbooks",
            "source_manifest": f"../../../metadata/sources/hitachi-city-hall-{YEAR}.yaml",
            "generator": "scripts/import_hitachi_city_hall_1970.py",
            "observation_schedules": {
                key: FlowSequence(hours) for key, hours in SCHEDULES.items()},
            "source_table_layouts": layouts,
            "element_availability": {
                element_id: {"status": "not_available_for_period", **details}
                for element_id, details in manifest["not_available_for_period"].items()
            },
        },
        "observations": observations,
        "daily_summaries": summaries,
        "notes": month_notes(month, extractions),
    }


class ReadableYamlDumper(yaml.SafeDumper):
    def increase_indent(self, flow: bool = False, indentless: bool = False) -> None:
        return super().increase_indent(flow, False)


def _represent_string(dumper, value: str):
    style = '"' if len(value) == 10 and value[4] == "-" and value[7] == "-" else None
    return dumper.represent_scalar("tag:yaml.org,2002:str", value, style=style)


ReadableYamlDumper.add_representer(str, _represent_string)
ReadableYamlDumper.add_representer(
    FlowSequence,
    lambda dumper, value: dumper.represent_sequence(
        "tag:yaml.org,2002:seq", value, flow_style=True))


def write_yaml(path: Path, document: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.dump(document, Dumper=ReadableYamlDumper, allow_unicode=True,
                  sort_keys=False, width=100),
        encoding="utf-8")


def count_cells(extraction: ElementExtraction):
    non_null = sum(c.value is not None for c in extraction.cells.values())
    flag_counts: dict[str, int] = {}
    for cell in extraction.cells.values():
        if cell.flag is not None:
            flag_counts[cell.flag] = flag_counts.get(cell.flag, 0) + 1
    return non_null, len(extraction.cells) - non_null, flag_counts


def write_report(path: Path, month: int, target: Path, document,
                 extractions, source_rows) -> None:
    days = calendar.monthrange(YEAR, month)[1]
    lines = [
        f"# {YEAR}年{month}月データ検証報告", "", "## 検証結果", "",
        "- 判定：合格（原資料に明記された注記がある場合は未解釈事項として併記）",
        f"- YAML：`data/hitachi-city-hall/{YEAR}/{month:02d}.yaml`",
        f"- 日数：{days}",
        f"- 時刻レコード数：{len(document['observations'])}",
        f"- 日別集計数：{len(document['daily_summaries'])}",
        "- YAML再読込：生成直前のデータ構造と一致",
        "- 各月の観測時刻見出し：要素別に照合", "",
        "## 抽出セル数", "",
        "| 要素 | セル数 | 値あり | null | フラグ |", "|---|---:|---:|---:|---|",
    ]
    for extraction in extractions:
        non_null, null_count, flags = count_cells(extraction)
        label = ", ".join(f"`{k}`: {v}" for k, v in sorted(flags.items())) or "—"
        lines.append(f"| `{extraction.element_id}` | {len(extraction.cells)} | "
                     f"{non_null} | {null_count} | {label} |")
    lines.extend([
        "", "## 原資料の同一性", "",
        "原ZIPと内部ExcelのSHA-256をマニフェスト値と照合した。", "",
        "| 要素 | ZIP | 内部ファイル | ZIP SHA-256 | XLS SHA-256 | 判定 |",
        "|---|---|---|---|---|---|",
    ])
    for row in source_rows:
        lines.append(f"| {row['element']} | `{row['archive']}` | `{row['member']}` | "
                     f"`{row['archive_sha256']}` | `{row['member_sha256']}` | {row['status']} |")
    lines.extend([
        "", "## レイアウト上の注意", "",
        "- 気温・湿度・現地気圧・海面気圧の見出し時刻：3, 9, 15, 21時"
        "（1956年と同じ）。",
        "- 風速・風向・降水量は1〜24時、日照時間は4〜20時の見出しを照合した。",
        "- 天気シートの題字は「(13)天気（９時）」（全角）で、集計表の題字"
        "「天気の出現頻度（９時）」（全角）とも時刻は一致するため9時として記録した。",
        "- 数値0、空欄、ハイフン等は原資料上の状態を分けて保持した。",
        "- LibreOfficeで読取用XLSXへ変換して解析。原ZIP・原XLSは変更していない。",
    ])
    sea = {e.element_id: e for e in extractions}["sea_level_pressure_hpa"].cells
    if any(c.value is not None for c in sea.values()):
        lines.append(
            "- 海面気圧の時刻別欄はこの月、全日・全時刻（3・9・15・21時）に値がある。"
            "1958年1〜6月は全て空欄で同年7月から記録が始まり、1959〜1970年は全月値がある。")
    else:
        lines.append("- 海面気圧の時刻別欄はこの月、全日・全時刻で空欄である。")
    precip = {e.element_id: e for e in extractions}["precipitation_mm"].cells
    for element_id, label in (("precipitation_mm", "降水量"),
                              ("sunshine_duration_h", "日照時間")):
        cells = {e.element_id: e for e in extractions}[element_id].cells
        for (day, hour), cell in sorted(cells.items()):
            if cell.flag == "unrecognized_source_value":
                lines.append(
                    f"- {label}の{month}月{day}日{hour}時欄の文字列注記"
                    f"「{cell.raw_value}」は数値化せず、`null`と"
                    "`unrecognized_source_value`、`raw_values`の原文字列で保存した。"
                    "解釈せずセルの位置どおりに記録した。")
    station = {e.element_id: e for e in extractions}["station_pressure_hpa"].cells
    for (day, hour), cell in sorted(sea.items()):
        if cell.value is not None and (cell.value > 1040 or
                (station[(day, hour)].value is not None and
                 not 4 <= cell.value - station[(day, hour)].value <= 9)):
            lines.append(
                f"- 海面気圧の{month}月{day}日{hour}時欄は{cell.value}hPa、"
                f"同時刻の現地気圧は{station[(day, hour)].value}hPaと記録されており、"
                "両者の差は他のセルの約5〜8hPaと大きく異なる。"
                "原資料の日平均にも算入されている。誤記かどうかは確定できないため、"
                "変更せず原資料どおり記録した。")
    sun = {e.element_id: e for e in extractions}["sunshine_duration_h"].cells
    for (day, hour), cell in sorted(sun.items()):
        if cell.value is not None and cell.value > 1.0:
            lines.append(
                f"- 日照時間の{month}月{day}日{hour}時欄は{cell.value}時間と記録されており、"
                "1時間の欄の値を上回る。原資料の日合計にも算入されている。"
                "誤記かどうかは確定できないため、変更せず原資料どおり記録した。")
    if any(c.value is not None for c in precip.values()):
        lines.append(
            "- 降水量の時刻別欄はこの月、値のある日・時刻のみ記録されており、"
            "他のセルは空欄である。空欄を0と断定せず、`null`と`source_blank`で保存した。")
    else:
        lines.append(
            "- 降水量の時刻別欄はこの月、全日・全時刻で空欄である。"
            "日別集計のみ収録し、空欄は`null`と`source_blank`で保存した。")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--month", type=int, choices=range(1, 13))
    parser.add_argument("--source-directory", type=Path)
    parser.add_argument("--download-missing", action="store_true")
    args = parser.parse_args()
    directory = args.source_directory or ROOT / "build" / f"source-{YEAR}"
    manifest, source_paths, source_rows = prepare_sources(directory, args.download_missing)
    months = [args.month] if args.month else range(1, 13)
    for month in months:
        extractions = extract_month(source_paths, month)
        summaries = extract_daily_summaries(source_paths, month)
        document = assemble(month, extractions, summaries, manifest)
        target = ROOT / "data" / "hitachi-city-hall" / str(YEAR) / f"{month:02d}.yaml"
        report = ROOT / "reports" / f"validation-{YEAR}-{month:02d}.md"
        write_yaml(target, document)
        parsed = load_yaml_text(target.read_text(encoding="utf-8"))
        if parsed != document:
            raise ValueError(f"YAML round trip mismatch: {target}")
        write_report(report, month, target, document, extractions, source_rows)
        print(f"Generated and validated: data/hitachi-city-hall/{YEAR}/{month:02d}.yaml")
        print(f"Report: reports/validation-{YEAR}-{month:02d}.md")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
