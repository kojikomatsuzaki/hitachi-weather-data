#!/usr/bin/env python3
"""Generate the README and Pages coverage tables from authoritative archive metadata."""
from __future__ import annotations

import argparse
from collections import defaultdict
from dataclasses import dataclass
from html import escape
from pathlib import Path

if __package__:
    from .source_yaml import load_yaml_text
else:
    from source_yaml import load_yaml_text

ROOT = Path(__file__).resolve().parents[1]
START = "<!-- coverage:begin -->"
END = "<!-- coverage:end -->"
STATUS_URL = "https://github.com/kojikomatsuzaki/hitachi-weather-data/blob/main/metadata/collection-status.yaml"


@dataclass(frozen=True)
class StationCoverage:
    station_id: str
    name: str
    years: tuple[int, ...]
    elements_by_year: tuple[tuple[int, tuple[str, ...]], ...]
    held: tuple[tuple[int, str, str, str], ...]
    annual_detail: bool = False


def read_yaml(path):
    return load_yaml_text(path.read_text(encoding="utf-8"))


def year_ranges(years):
    """Keep real gaps visible instead of claiming a contiguous record."""
    grouped = []
    for year in sorted(set(years)):
        if grouped and year == grouped[-1][1] + 1:
            grouped[-1][1] = year
        else:
            grouped.append([year, year])
    return "・".join(f"{first}年" if first == last else f"{first}–{last}年" for first, last in grouped)


def complete_years(root, station):
    years = []
    for year_path in sorted((root / "data" / station).iterdir()):
        if not year_path.is_dir() or not year_path.name.isdigit():
            continue
        months = {p.stem for p in year_path.glob("*.yaml") if p.stem.isdigit()}
        if months != {f"{month:02d}" for month in range(1, 13)}:
            raise ValueError(f"Partial or invalid canonical year: {year_path}")
        years.append(int(year_path.name))
    return tuple(years)


def load_coverage(root=ROOT):
    status = read_yaml(root / "metadata/collection-status.yaml")
    element_registry = read_yaml(root / "metadata/elements.yaml")["elements"]
    labels = {key: entry["name_ja"] for key, entry in element_registry.items()}
    scope = status["scope"]
    primary = scope["primary_station_id"]
    primary_years = complete_years(root, primary)
    primary_held = []
    for path in sorted((root / "metadata/source-anomalies").glob("*.yaml")):
        anomaly = read_yaml(path)
        if anomaly.get("station_id") == primary and anomaly.get("status") == "import_held":
            label = labels.get(anomaly["element"], anomaly["element"])
            primary_held.append((anomaly["year"], f"{label}資料の確認待ち", anomaly["decision"],
                                 f"https://github.com/kojikomatsuzaki/hitachi-weather-data/blob/main/{path.relative_to(root).as_posix()}"))
    rows = [StationCoverage(primary, read_yaml(root / "metadata/stations" / f"{primary}.yaml")["station"]["name_ja"],
                            primary_years, (), tuple(sorted(primary_held)), True)]
    for station in scope["other_stations"]["stations"]:
        station_id = station["id"]
        years = tuple(sorted(station["collected_years"]))
        held_years = station["batch_held_years"]
        present = set(complete_years(root, station_id))
        if len(years) != len(set(years)) or not set(years).issubset(present) or set(years) & set(held_years):
            raise ValueError(f"Accepted years and canonical records disagree for {station_id}")
        held = tuple((year, station.get("batch_held_summary_ja", "採録保留"),
                      station.get("batch_held_reason_ja", "詳細は収録状況メタデータを参照"), STATUS_URL)
                     for year in sorted(held_years))
        year_elements = {}
        for period in station["listed_element_periods"]:
            for year in range(period["from_year"], period["through_year"] + 1):
                if year in year_elements:
                    raise ValueError(f"Overlapping listing periods: {station_id}/{year}")
                year_elements[year] = tuple(labels[element] for element in period["elements"])
        if not set(years).issubset(year_elements):
            raise ValueError(f"Missing listing period for {station_id}")
        name = read_yaml(root / "metadata/stations" / f"{station_id}.yaml")["station"]["name_ja"]
        rows.append(StationCoverage(station_id, name, years,
                                    tuple((year, year_elements[year]) for year in years if year <= 2013), held))
    if any(set(row.years) & {item[0] for item in row.held} for row in rows):
        raise ValueError("A held year is marked as collected")
    if len({row.station_id for row in rows}) != len(rows):
        raise ValueError("Duplicate station coverage")
    latest = max(status["publication_status"]["latest_published_year"],
                 scope["other_stations"]["source"]["latest_published_year"])
    return rows, latest


def element_lines(row):
    groups = defaultdict(list)
    for year, elements in row.elements_by_year:
        groups[elements].append(year)
    if len(groups) == 1:
        return ["・".join(next(iter(groups)))]
    return [f"{year_ranges(years)}：{'・'.join(elements)}" for elements, years in groups.items()]


def render_markdown(rows):
    lines = [f"日立市内{len(rows)}観測所・{sum(len(row.years) for row in rows)}観測所年を収録しています。", "",
             "| 観測所 | 収録年 | 2013年以前の掲載要素 | 保留年 |",
             "| --- | --- | --- | --- |"]
    for row in rows:
        elements = ("[年別掲載要素一覧](https://kojikomatsuzaki.github.io/hitachi-weather-data/city-hall-coverage.html)"
                    if row.annual_detail else "、".join(element_lines(row)) or "なし")
        held = "、".join(f"{year}年（[{label}]({url})）" for year, label, _, url in row.held) or "なし"
        coverage = year_ranges(row.years) or "なし"
        lines.append(f"| {row.name} | {coverage}（{len(row.years)}年分） | {elements} | {held} |")
    return "\n".join(lines)


def render_html(rows, latest):
    lines = [f'        <p>日立市内{len(rows)}観測所の気象観測データを収録しています（最新公開年：{latest}年）。</p>',
             '        <div class="coverage-table-scroll" role="region" aria-label="観測所別の収録状況（縦横スクロール）" tabindex="0">',
             '          <table class="coverage-table" aria-label="観測所別の収録状況">',
             '            <thead>', '              <tr>']
    lines.extend(f'                <th scope="col">{label}</th>' for label in ("観測所", "収録期間", "2013年以前の掲載要素", "保留年"))
    lines += ['              </tr>', '            </thead>', '            <tbody>']
    for row in rows:
        elements = ('<a href="city-hall-coverage.html">年代・原資料によって異なる（年別一覧）</a>'
                    if row.annual_detail else "<br>".join(map(escape, element_lines(row))) or "なし")
        held = "<br>".join(f'{year}年<br><span class="coverage-table__detail"><a href="{escape(url, quote=True)}" title="{escape(reason, quote=True)}">{escape(label)}</a></span>'
                           for year, label, reason, url in row.held) or "なし"
        lines.extend(['              <tr>',
                      f'                <th scope="row">{escape(row.name.removesuffix("観測所"))}</th>',
                      f'                <td>{year_ranges(row.years) or "なし"}<br><span class="coverage-table__detail">{len(row.years)}年分</span></td>',
                      f'                <td>{elements}</td>',
                      f'                <td>{held}</td>',
                      '              </tr>'])
    lines += ['            </tbody>', '          </table>', '        </div>']
    return "\n".join(lines)


def replace_region(source, generated, indentation=""):
    begin, end = indentation + START, indentation + END
    if source.count(begin + "\n") != 1 or source.count(end) != 1:
        raise ValueError("Expected exactly one generated coverage region")
    prefix, remainder = source.split(begin + "\n", 1)
    _, suffix = remainder.split(end, 1)
    return prefix + begin + "\n" + generated + "\n" + end + suffix


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Fail if committed coverage differs; do not write")
    args = parser.parse_args()
    rows, latest = load_coverage()
    outputs = [(ROOT / "README.md", render_markdown(rows), ""),
               (ROOT / "docs/index.html", render_html(rows, latest), "        ")]
    stale = []
    for path, generated, indentation in outputs:
        source = path.read_text(encoding="utf-8")
        expected = replace_region(source, generated, indentation)
        if expected != source:
            stale.append(path)
            if not args.check:
                path.write_text(expected, encoding="utf-8")
    if args.check and stale:
        print("Stale generated coverage:", *stale, sep="\n")
        return 1
    print(f"Coverage: {len(rows)} stations, {sum(len(row.years) for row in rows)} station-years")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
