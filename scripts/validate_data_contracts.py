#!/usr/bin/env python3
"""Read-only validation of archive YAML syntax and documented core data contracts."""
from __future__ import annotations

import argparse
import calendar
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
import json
import math
from pathlib import Path
import re

if __package__:
    from .source_yaml import load_yaml_text
else:
    from source_yaml import load_yaml_text

ROOT = Path(__file__).resolve().parents[1]
TYPE_MAP = {"mapping": dict, "sequence": list, "string": str, "integer": int}
HASH_PATTERN = re.compile(r"[0-9a-f]{64}")
YEAR_PATTERN = re.compile(r"\d{4}")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def apply_contract(document, contract):
    """Validate named fields, not unknown extensions in historical documents."""
    for field, expected_type in contract.items():
        value = document
        for part in field.split("."):
            require(isinstance(value, dict) and part in value, f"Missing field: {field}")
            value = value[part]
        require(type(value) is TYPE_MAP[expected_type], f"{field}: expected {expected_type}")


def classify(path):
    parts = path.parts
    if parts[0] == "data":
        return "annual" if path.stem == "annual-workbook-summaries" else "monthly"
    if parts[:2] == ("metadata", "sources") and path.name != "hitachi-city-hall-historical-archives.yaml":
        return "source_manifest"
    if parts[:2] == ("metadata", "stations"):
        return "station"
    if parts[:2] == ("metadata", "source-formats"):
        return "format_audit"
    if path.as_posix() == "metadata/collection-status.yaml":
        return "collection"
    if path.as_posix() == "metadata/elements.yaml":
        return "element_registry"
    return "syntax_only"


def validate_document(path, document, contracts, elements, legacy_text=()):
    kind = classify(path)
    if kind == "syntax_only":
        return kind
    apply_contract(document, contracts[kind])
    if kind in ("monthly", "annual"):
        dataset = document["dataset"]
        station, year = path.parts[1:3]
        require(dataset["station_id"] == station and str(dataset["year"]) == year, "Dataset identity differs from path")
        require(dataset["year"] >= 1 and dataset["timezone"], "Invalid dataset year or timezone")
        if kind == "monthly":
            month = dataset["month"]
            require(1 <= month <= 12 and path.stem == f"{month:02d}", "Dataset month differs from path")
            days = calendar.monthrange(dataset["year"], month)[1]
            valid_dates = {f"{year}-{month:02d}-{day:02d}" for day in range(1, days + 1)}
            seen = set()
            allowed_text = {tuple(entry) for entry in legacy_text}
            require(len(allowed_text) == len(legacy_text), "Duplicate legacy text exception")
            used_text = set()
            for record in document["observations"]:
                apply_contract(record, contracts["hourly_record"])
                day, hour = record["source_date"], record["source_hour"]
                require(day in valid_dates and 1 <= hour <= 24, f"Invalid source date/hour: {day} / {hour}")
                require((day, hour) not in seen, f"Duplicate observation: {day} / {hour}")
                seen.add((day, hour))
                for key, value in record["values"].items():
                    require(key in elements, f"Unknown observation element: {key}")
                    if value is None:
                        continue
                    value_type = elements[key]["value_type"]
                    if value_type == "number":
                        if type(value) is str and (day, hour, key, value) in allowed_text:
                            used_text.add((day, hour, key, value))
                        else:
                            require(type(value) in (int, float) and math.isfinite(value), f"{key}: expected finite number or null at {day}/{hour}")
                    elif value_type == "code":
                        require(type(value) in (int, str), f"{key}: expected code or null")
                    else:
                        raise ValueError(f"Unsupported element value_type: {value_type}")
            require(used_text == allowed_text, "Unused legacy text exception; review the exception register")
        else:
            require(dataset["document_type"] == "annual_workbook_summaries", "Unknown annual document type")
    elif kind == "source_manifest":
        collection = document["source_collection"]
        require(path.stem == f"{collection['station_id']}-{collection['year']}", "Manifest identity differs from path")
        seen = set()
        for entry in document["files"]:
            apply_contract(entry, contracts["source_entry"])
            element = entry["element"]
            require(element not in seen, f"Duplicate source element: {element}")
            seen.add(element)
            status = entry.get("status")
            require(status in (None, "available", "not_available_for_period"), "Unexpected source status")
            require(entry["url"].startswith("https://tenki.city.hitachi.lg.jp/"), "Unexpected source origin")
            hashes = [entry[key] for key in ("sha256", "archive_sha256", "member_sha256") if key in entry]
            require(hashes and all(isinstance(h, str) and HASH_PATTERN.fullmatch(h) for h in hashes), "Missing or invalid SHA-256")
            if status == "not_available_for_period":
                require(entry.get("expected_member") and entry.get("reason"), "Missing unavailable-source evidence")
    elif kind == "station":
        require(document["station"]["id"] == path.stem, "Station identity differs from path")
    elif kind == "format_audit":
        require(document["station_id"] == path.parts[2] and str(document["year"]) == path.stem, "Format audit identity differs from path")
        require(HASH_PATTERN.fullmatch(document["source_manifest_sha256"]), "Invalid source manifest SHA-256")
    return kind


def inspect_file(arguments):
    root, path, contracts, elements, legacy_text = arguments
    try:
        document = load_yaml_text((root / path).read_text(encoding="utf-8"))
        return path, validate_document(path, document, contracts, elements, legacy_text), None
    except Exception as error:
        return path, None, f"{type(error).__name__}: {error}"


def archive_paths(root):
    # Source YAML and CI configuration are included; ignored build caches are not.
    paths = [path for directory in ("data", "metadata", "config", ".github", "examples")
             for path in (root / directory).rglob("*")
             if path.is_file() and path.suffix in (".yaml", ".yml")]
    return sorted(path.relative_to(root) for path in paths)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--jobs", type=int, default=2, choices=(1, 2, 3, 4))
    args = parser.parse_args()
    contracts = json.loads((ROOT / "config/data-contracts.json").read_text(encoding="utf-8"))["contracts"]
    elements = load_yaml_text((ROOT / "metadata/elements.yaml").read_text(encoding="utf-8"))["elements"]
    legacy = json.loads((ROOT / "config/legacy-numeric-text.json").read_text(encoding="utf-8"))["files"]
    paths = archive_paths(ROOT)
    require(set(legacy).issubset({path.as_posix() for path in paths}), "Legacy exception points to absent source")
    require(paths, "No YAML found")
    counters, errors = Counter(), []
    work = ((ROOT, path, contracts, elements, legacy.get(path.as_posix(), ())) for path in paths)
    with ProcessPoolExecutor(max_workers=args.jobs) as pool:
        for index, (path, kind, error) in enumerate(pool.map(inspect_file, work, chunksize=8), 1):
            if error:
                errors.append(path)
                print(f"FAIL {path}: {error}", flush=True)
            else:
                counters[kind] += 1
            if index % 250 == 0:
                print(f"Checked {index}/{len(paths)} YAML files", flush=True)
    print(f"YAML files: {len(paths)}, passed: {sum(counters.values())}, failed: {len(errors)}")
    print("Contract coverage:", dict(sorted(counters.items())))
    return int(bool(errors))


if __name__ == "__main__":
    raise SystemExit(main())
