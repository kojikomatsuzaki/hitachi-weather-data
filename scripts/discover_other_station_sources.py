#!/usr/bin/env python3
"""公式「その他の観測所」一覧から観測所・年別Excel出典を発見する。

観測所固有の情報（掲載節のアンカー、節名、出典ページ）は
metadata/stations/<station_id>.yaml から読む。表の列見出しから
要素との対応を決め、「-」の列はその年に提供されていない要素として扱う。
原Excel自体は保存せず、URLと取得時のSHA-256を出典マニフェストへ記録する。

安全装置（AUD-02・AUD-03）：
- 複数の要素が同一URLを指す場合は、リンクの貼り間違いを疑って
  取得前に停止する（日立市役所2018年の風速・風向同一URL問題の再発防止）。
- 既存マニフェストとURLまたはSHA-256が異なる場合は、原資料が
  差し替えられた可能性を疑って停止し、既存マニフェストを上書きしない。
  変更前後の来歴は、検知日と変更内容のハッシュで識別する別ファイルへ
  記録する。同日に複数回変更があっても既存の履歴を上書きしない
  （AUD-02a）。同じ変更を再検知した場合は同じファイルを指す。
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

import yaml

if __package__:
    from .source_yaml import load_yaml_text
else:
    from source_yaml import load_yaml_text

from other_station_safety import checked_path, checked_write_path, validate_station_id, validate_year, validate_official_url, fetch_official_bytes


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]

# 公式一覧の列見出し（日本語）から出典マニフェストの要素キーへの対応。
HEADER_ELEMENTS = {
    "気温": "temperature",
    "湿度": "humidity",
    "降水量": "precipitation",
    "風速": "wind_speed",
    "風向": "wind_direction",
}


class SectionTableParser(HTMLParser):
    """アンカーで指定した節の最初の表だけを行単位で取り出す。"""

    def __init__(self, anchor: str) -> None:
        super().__init__()
        self.anchor = anchor
        self.in_section = False
        self.section_done = False
        self.in_row = False
        self.rows: list[tuple[list[str], list[str | None]]] = []
        self.row_cells: list[str] = []
        self.row_links: list[str | None] = []
        self.cell_text: list[str] = []
        self.cell_link: str | None = None
        self.in_cell = False
        self.page_text: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attributes = dict(attrs)
        if tag == "a" and attributes.get("name") == self.anchor:
            self.in_section = True
            return
        if self.in_section and tag == "a" and attributes.get("name"):
            # 次の観測所の節に入ったら対象節は終了する。
            self.in_section = False
            self.section_done = True
            return
        if not self.in_section:
            return
        if tag == "tr":
            self.in_row = True
            self.row_cells = []
            self.row_links = []
        elif self.in_row and tag in ("td", "th"):
            self.in_cell = True
            self.cell_text = []
            self.cell_link = None
        elif self.in_cell and tag == "a" and attributes.get("href"):
            self.cell_link = attributes["href"]

    def handle_endtag(self, tag: str) -> None:
        if not self.in_section:
            return
        if tag in ("td", "th") and self.in_cell:
            self.row_cells.append("".join(self.cell_text).strip())
            self.row_links.append(self.cell_link)
            self.in_cell = False
        elif tag == "tr" and self.in_row:
            self.rows.append((self.row_cells.copy(), self.row_links.copy()))
            self.in_row = False

    def handle_data(self, data: str) -> None:
        text = data.strip()
        if text:
            self.page_text.append(text)
        if self.in_cell:
            self.cell_text.append(data)


def fetch(url: str) -> bytes:
    return fetch_official_bytes(url)


def load_station(station_id: str) -> dict:
    validate_station_id(station_id)
    path = checked_path(REPOSITORY_ROOT, REPOSITORY_ROOT / "metadata" / "stations" / f"{station_id}.yaml")
    if not path.exists():
        raise SystemExit(f"観測所メタデータがありません: {path}")
    document = load_yaml_text(path.read_text(encoding="utf-8"))
    if document["station"]["id"] != station_id:
        raise SystemExit(f"観測所IDが一致しません: {path}")
    return document


def parse_listing(
    html: bytes, landing_page: str, anchor: str
) -> tuple[dict[int, list[tuple[str, str]]], str | None]:
    validate_official_url(landing_page)
    parser = SectionTableParser(anchor)
    parser.feed(html.decode("utf-8", errors="replace"))
    if not parser.rows:
        raise SystemExit(f"公式一覧に節 {anchor!r} の表が見つかりませんでした。")

    header_cells, _ = parser.rows[0]
    elements: list[str | None] = []
    for header in header_cells[1:]:
        element = HEADER_ELEMENTS.get(header)
        if element is None:
            raise SystemExit(f"未知の列見出しです。取り込みを保留します: {header!r}")
        elements.append(element)

    years: dict[int, list[tuple[str, str]]] = {}
    for cells, links in parser.rows[1:]:
        if not cells or not re.fullmatch(r"\d{4}", cells[0]):
            continue
        entries: list[tuple[str, str]] = []
        for element, cell, link in zip(elements, cells[1:], links[1:], strict=True):
            if cell == "-" and link is None:
                continue
            if link is None:
                raise SystemExit(
                    f"{cells[0]}年 {element} のセルにリンクがありません: {cell!r}"
                )
            # Keep raw links until the requested year is selected. An old
            # malformed or off-host link must not prevent another year
            # from being imported.
            entries.append((element, link))
        years[int(cells[0])] = entries

    page_text = " ".join(parser.page_text)
    updated = re.search(r"更\s*新日[：:]?\s*(\d{4})/(\d{1,2})/(\d{1,2})", page_text)
    updated_date = (
        f"{int(updated.group(1)):04d}-{int(updated.group(2)):02d}-"
        f"{int(updated.group(3)):02d}"
        if updated
        else None
    )
    return years, updated_date


def validate_entries(entries: list[tuple[str, str]]) -> None:
    """要素の重複とURLの重複を取得前に検知して停止する（AUD-03）。"""

    seen_elements: dict[str, str] = {}
    seen_urls: dict[str, str] = {}
    for element, url in entries:
        if element in seen_elements:
            raise SystemExit(
                f"要素 {element} が重複しています。取り込みを停止します。"
            )
        seen_elements[element] = url
        if url in seen_urls:
            raise SystemExit(
                f"要素 {seen_urls[url]} と {element} が同一URLを指しています: "
                f"{url}。リンクの貼り間違いを疑い、取得前に停止します。"
            )
        seen_urls[url] = element


def record_source_change(
    station_id: str,
    year: int,
    previous: dict,
    detected_files: list[dict],
    updated_date: str | None,
) -> Path:
    """原資料の変更検知時に、変更前後の来歴を別ファイルへ残す（AUD-02）。

    ファイル名は検知日と、変更前後の内容から決定的に計算する
    ハッシュで識別する（AUD-02a）。同日に異なる変更が複数回
    あっても別ファイルになり、既存の履歴を上書きしない。同じ
    変更を再検知した場合は既存の同じファイルを指し、重複して
    作らない。
    """

    detected_date = datetime.now(ZoneInfo("Asia/Tokyo")).date().isoformat()
    identity = {
        "station_id": station_id,
        "year": year,
        "detected_date": detected_date,
        "published_update_date": updated_date,
        "previous_source_collection": previous.get("source_collection"),
        "previous_files": previous.get("files"),
        "detected_files": detected_files,
    }
    digest = hashlib.sha256(
        json.dumps(
            identity,
            ensure_ascii=False,
            sort_keys=True,
            separators=(",", ":"),
            default=str,
        ).encode("utf-8")
    ).hexdigest()
    document = {
        "schema_version": "0.2.0",
        "source_change_detection": {
            "record_id": digest,
            "station_id": station_id,
            "year": year,
            "detected_date": detected_date,
            "published_update_date": updated_date,
            "action": "stopped_without_overwriting_manifest",
            "previous_source_collection": previous.get("source_collection"),
            "previous_files": previous.get("files"),
            "detected_files": detected_files,
        },
        "notes": [
            "既存の出典マニフェストとURLまたはSHA-256が異なったため、"
            "原資料の差し替えを疑って処理を停止した。",
            "既存マニフェストは上書きしていない。変更の経緯を確認し、"
            "新しい原資料を採用する場合は来歴を明記してマニフェストを更新すること。",
            "この履歴ファイルは検知日と変更内容のハッシュ（record_id）で"
            "識別する。同日の別の変更は別ファイルとして記録される。",
        ],
    }
    text = yaml.safe_dump(document, allow_unicode=True, sort_keys=False)
    directory = checked_write_path(REPOSITORY_ROOT, REPOSITORY_ROOT / "metadata" / "sources", "metadata/sources")
    directory.mkdir(parents=True, exist_ok=True)
    stem = f"{station_id}-{year}.source-change-{detected_date}-{digest[:12]}"
    # ハッシュの衝突や手作業で置かれた同名ファイルがあっても、
    # 既存の履歴を上書きせず、決定的な連番で回避する。
    for sequence in range(1, 1000):
        suffix = "" if sequence == 1 else f"-{sequence}"
        path = checked_write_path(REPOSITORY_ROOT, directory / f"{stem}{suffix}.yaml", "metadata/sources")
        if not path.exists():
            path.write_text(text, encoding="utf-8")
            return path
        if path.read_text(encoding="utf-8") == text:
            return path
    raise SystemExit(
        "原資料変更履歴の保存先を確保できませんでした。"
        "既存の履歴は上書きしていません。"
    )


def write_manifest(
    station_id: str,
    station: dict,
    year: int,
    entries: list[tuple[str, str]],
    updated_date: str | None,
) -> Path:
    validate_station_id(station_id)
    validate_year(year)
    landing_page = station["source"]["landing_page"]
    validate_official_url(landing_page)
    entries = [(element, urljoin(landing_page, link)) for element, link in entries]
    validate_entries(entries)
    for _, url in entries:
        validate_official_url(url)
    files = []
    for element, url in entries:
        files.append(
            {
                "element": element,
                "url": url,
                "sha256": hashlib.sha256(fetch(url)).hexdigest(),
            }
        )

    path = (
        REPOSITORY_ROOT
        / "metadata"
        / "sources"
        / f"{station_id}-{year}.yaml"
    )
    path = checked_write_path(REPOSITORY_ROOT, path, "metadata/sources")
    previous = (
        load_yaml_text(path.read_text(encoding="utf-8")) if path.exists() else None
    )
    if previous is not None and previous.get("files") != files:
        record_path = record_source_change(
            station_id, year, previous, files, updated_date
        )
        raise SystemExit(
            "既存の出典マニフェストとURLまたはSHA-256が異なります。"
            "原資料の差し替えを疑い、マニフェストを上書きせず停止します。"
            f"変更前後の来歴: {record_path.relative_to(REPOSITORY_ROOT)}"
        )
    unchanged_sources = previous and previous.get("files") == files
    previous_collection = previous.get("source_collection", {}) if previous else {}
    retrieved_date = (
        previous_collection.get("retrieved_date")
        if unchanged_sources
        else datetime.now(ZoneInfo("Asia/Tokyo")).date().isoformat()
    )
    document = {
        "schema_version": "0.2.0",
        "source_collection": {
            "id": f"{station_id}-{year}",
            "station_id": station_id,
            "year": year,
            "publisher_ja": "日立市天気相談所",
            "landing_page": landing_page,
            "published_update_date": updated_date,
            "retrieved_date": retrieved_date,
            "format": "application/vnd.ms-excel",
        },
        "files": files,
        "notes": [
            "公式のその他の観測所一覧から、観測所の節と年の行によりURLを取得した。",
            "URLのファイル名は内容を示さないため、表の列見出しによりelementとの対応を記録した。",
            "原Excelは再配布せず、公式URLと取得時のSHA-256を記録する。",
            "複数要素が同一URLを指す場合は取得前に停止する。",
            "既存マニフェストとURLまたはSHA-256が異なる場合は上書きせず停止し、"
            "変更前後の来歴を別ファイルへ記録する。",
            "原資料変更履歴は検知日と変更内容のハッシュで識別し、"
            "同日複数回の変更でも既存の履歴を上書きしない。",
        ],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        yaml.safe_dump(document, allow_unicode=True, sort_keys=False),
        encoding="utf-8",
    )
    return path


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--station", required=True, help="観測所ID")
    parser.add_argument("--year", type=int, help="省略時は公式ページの最新公開年")
    parser.add_argument("--print-year", action="store_true")
    return parser.parse_args()


def main() -> int:
    arguments = parse_arguments()
    station = load_station(arguments.station)
    landing_page = station["source"]["landing_page"]
    years, updated_date = parse_listing(
        fetch(landing_page), landing_page, station["source"]["section_anchor"]
    )
    if not years:
        raise SystemExit("公式ページから年別Excelの一覧を取得できませんでした。")
    year = arguments.year if arguments.year is not None else max(years)
    validate_year(year)
    if year not in years:
        raise SystemExit(
            f"{year}年は公式ページにありません。公開年: {min(years)}-{max(years)}"
        )
    if arguments.print_year:
        print(year)
        return 0
    path = write_manifest(
        arguments.station, station, year, years[year], updated_date
    )
    print(f"Discovered {arguments.station} {year}: {path.relative_to(REPOSITORY_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
