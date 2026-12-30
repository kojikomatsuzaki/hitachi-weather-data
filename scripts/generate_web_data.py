#!/usr/bin/env python3
"""正本YAMLからGitHub Pages用のJSONを生成する。

既定の日立市役所観測所は従来どおり docs/data/<year>/<month>.json と
docs/data/index.json を生成し、既存の公開URLを維持する。その他の観測所は
--station で指定し、docs/data/<station_id>/<year>/<month>.json と
docs/data/<station_id>/index.json を生成する。既存の市役所用index.jsonには
他観測所の項目を混在させない。
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

if __package__:
    from .source_yaml import load_yaml_text
else:
    from source_yaml import load_yaml_text

from other_station_safety import checked_path, checked_write_path, validate_station_id, validate_year


REPOSITORY_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_STATION_ID = "hitachi-city-hall"


def canonical_data_root(station_id: str) -> Path:
    validate_station_id(station_id)
    return checked_path(REPOSITORY_ROOT, REPOSITORY_ROOT / "data" / station_id)


def web_data_root(station_id: str) -> Path:
    validate_station_id(station_id)
    if station_id == DEFAULT_STATION_ID:
        return checked_path(REPOSITORY_ROOT, REPOSITORY_ROOT / "docs" / "data")
    return checked_path(REPOSITORY_ROOT, REPOSITORY_ROOT / "docs" / "data" / station_id)


def generate_month_json(station_id: str, source_path: Path) -> Path:
    """YAMLを読み、意味を変えずに表示用JSONへ変換する。"""

    relative_path = source_path.relative_to(canonical_data_root(station_id))
    output_path = web_data_root(station_id) / relative_path.with_suffix(".json")
    output_path = checked_write_path(REPOSITORY_ROOT, output_path, "docs/data")
    document = load_yaml_text(checked_path(REPOSITORY_ROOT, source_path).read_text(encoding="utf-8"))

    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(document, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return output_path


def generate_station_index() -> Path:
    """観測所メタデータと公開済み月別indexから観測所一覧を生成する。"""
    data_root = checked_path(REPOSITORY_ROOT, REPOSITORY_ROOT / "docs" / "data")
    metadata_root = checked_path(REPOSITORY_ROOT, REPOSITORY_ROOT / "metadata")
    collection = load_yaml_text(checked_path(REPOSITORY_ROOT, metadata_root / "collection-status.yaml").read_text(encoding="utf-8"))
    station_order = [collection["scope"]["primary_station_id"]]
    station_order.extend(
        station["id"] for station in collection["scope"]["other_stations"]["stations"]
        if "id" in station
    )
    stations = []
    for station_id in station_order:
        validate_station_id(station_id)
        metadata_path = checked_path(REPOSITORY_ROOT, metadata_root / "stations" / f"{station_id}.yaml")
        index_path = checked_path(REPOSITORY_ROOT, web_data_root(station_id) / "index.json")
        if not metadata_path.exists() or not index_path.exists():
            continue
        datasets = json.loads(index_path.read_text(encoding="utf-8"))
        if not any(isinstance(dataset.get("month"), int) for dataset in datasets):
            continue
        metadata = load_yaml_text(metadata_path.read_text(encoding="utf-8"))
        source = metadata["source"]
        source_url = source.get("url") or source["landing_page"]
        if source.get("section_anchor"):
            source_url += "#" + source["section_anchor"]
        prefix = "" if station_id == DEFAULT_STATION_ID else f"{station_id}/"
        stations.append({
            "id": station_id,
            "name_ja": metadata["station"]["name_ja"],
            "source_title_ja": source["title_ja"],
            "source_url": source_url,
            "index_path": prefix + "index.json",
            "data_path_prefix": prefix,
        })
    output_path = checked_write_path(REPOSITORY_ROOT, data_root / "stations.json", "docs/data")
    output_path.write_text(json.dumps(stations, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return output_path


def load_location_period_names(station_id: str) -> dict[str, str]:
    """観測所メタデータの location_periods から id -> name_ja の対応を返す。"""
    validate_station_id(station_id)
    metadata_path = checked_path(REPOSITORY_ROOT, REPOSITORY_ROOT / "metadata" / "stations" / f"{station_id}.yaml")
    if not metadata_path.is_file():
        return {}
    metadata = load_yaml_text(metadata_path.read_text(encoding="utf-8"))
    if not isinstance(metadata, dict):
        return {}
    station_obj = metadata.get("station")
    periods = (
        station_obj.get("location_periods")
        if isinstance(station_obj, dict) and "location_periods" in station_obj
        else metadata.get("location_periods")
    )
    if not isinstance(periods, list):
        return {}
    names: dict[str, str] = {}
    for entry in periods:
        if isinstance(entry, dict) and isinstance(entry.get("id"), str) and isinstance(entry.get("name_ja"), str):
            pid = entry["id"].strip()
            name_ja = entry["name_ja"].strip()
            if pid and name_ja:
                names[pid] = name_ja
    return names


def extract_location_index_fields(doc: Any, period_names: dict[str, str]) -> dict[str, Any]:
    """正本YAMLの dataset から index.json 用の所在地履歴メタデータを抽出する。"""
    dataset = doc.get("dataset") if isinstance(doc, dict) else None
    if not isinstance(dataset, dict):
        return {}
    fields: dict[str, Any] = {}
    for key in ("location_period_id", "spans_multiple_location_periods", "location_periods"):
        if key in dataset:
            fields[key] = dataset[key]
    pid = fields.get("location_period_id")
    if isinstance(pid, str) and pid in period_names:
        fields["location_period_name_ja"] = period_names[pid]
    return fields


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--station",
        default=DEFAULT_STATION_ID,
        help="観測所ID。省略時は日立市役所観測所（従来の出力先）。",
    )
    parser.add_argument(
        "--year",
        type=int,
        help="指定年のJSONだけを再生成する。index.jsonは全収録年から再構成する。",
    )
    return parser.parse_args()


def main() -> None:
    arguments = parse_arguments()
    station_id = arguments.station
    if arguments.year is not None:
        validate_year(arguments.year)
    source_root = canonical_data_root(station_id)
    output_root = web_data_root(station_id)
    source_paths = sorted(source_root.glob("*/*.yaml"))
    if not source_paths:
        raise SystemExit("正本YAMLが見つかりません。")

    generation_paths = [
        source_path
        for source_path in source_paths
        if arguments.year is None or int(source_path.parent.name) == arguments.year
    ]
    for source_path in generation_paths:
        output_path = generate_month_json(station_id, source_path)
        print(f"Generated: {output_path.relative_to(REPOSITORY_ROOT)}")

    period_names = load_location_period_names(station_id) if station_id != DEFAULT_STATION_ID else {}

    def _location_index_fields(path: Path) -> dict:
        doc = load_yaml_text(path.read_text(encoding="utf-8"))
        return extract_location_index_fields(doc, period_names)

    available_datasets = []
    for source_path in source_paths:
        checked_path(REPOSITORY_ROOT, source_path)
        year = int(source_path.parent.name)
        validate_year(year)
        output_path = output_root / source_path.relative_to(source_root).with_suffix(".json")
        loc_fields = _location_index_fields(source_path) if station_id != DEFAULT_STATION_ID else {}
        if not source_path.stem.isdigit():
            # 年次集計シートの正本など、月単位でない文書。
            # JSONは生成するが、月別indexには混在させず種別を明示する。
            available_datasets.append(
                {
                    "station_id": station_id,
                    **loc_fields,
                    "year": year,
                    "month": None,
                    "document_type": source_path.stem,
                    "label": f"{year}年 年次集計シート",
                    "data_path": str(output_path.relative_to(output_root)),
                    "yaml_path": str(source_path.relative_to(REPOSITORY_ROOT)),
                }
            )
            continue
        month = int(source_path.stem)
        if station_id == DEFAULT_STATION_ID:
            entry = {
                "year": year,
                "month": month,
                "label": f"{year}年{month}月",
                "data_path": str(output_path.relative_to(output_root)),
                "yaml_path": str(source_path.relative_to(REPOSITORY_ROOT)),
                "report_path": (
                    f"reports/validation-{year}-{month:02d}.md"
                ),
            }
        else:
            entry = {
                "station_id": station_id,
                **loc_fields,
                "year": year,
                "month": month,
                "label": f"{year}年{month}月",
                "data_path": str(output_path.relative_to(output_root)),
                "yaml_path": str(source_path.relative_to(REPOSITORY_ROOT)),
                "report_path": (
                    f"reports/validation-{station_id}-{year}-{month:02d}.md"
                ),
            }
        available_datasets.append(entry)

    index_path = checked_write_path(REPOSITORY_ROOT, output_root / "index.json", "docs/data")
    index_path.parent.mkdir(parents=True, exist_ok=True)
    index_path.write_text(
        json.dumps(available_datasets, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    print(f"Generated: {index_path.relative_to(REPOSITORY_ROOT)}")
    station_index_path = generate_station_index()
    print(f"Generated: {station_index_path.relative_to(REPOSITORY_ROOT)}")


if __name__ == "__main__":
    main()
