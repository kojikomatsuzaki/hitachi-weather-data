#!/usr/bin/env python3
"""Inventory source-cell types and number formats without rewriting accepted data."""
from __future__ import annotations

import argparse
import calendar
from collections import defaultdict
import hashlib
import io
import json
import math
from pathlib import Path
import re
import struct
import time
import unicodedata
import zipfile

import xlrd
import yaml

if __package__:
    from .source_yaml import load_yaml_text
    from .biff7_source_reader import read_verified_bytes
else:
    from source_yaml import load_yaml_text
    from biff7_source_reader import read_verified_bytes

from ci_verify import LIMIT, retrieve
from other_station_safety import checked_path, checked_write_path, validate_official_url

ROOT = Path(__file__).resolve().parents[1]
ELEMENT_IDS = {
    "temperature": "temperature_c",
    "humidity": "relative_humidity_percent",
    "precipitation": "precipitation_mm",
    "wind_speed": "wind_speed_m_s",
}
CELL_TYPES = {
    xlrd.XL_CELL_TEXT: "text", xlrd.XL_CELL_NUMBER: "number",
    xlrd.XL_CELL_DATE: "date_or_time", xlrd.XL_CELL_BOOLEAN: "boolean",
    xlrd.XL_CELL_ERROR: "error", xlrd.XL_CELL_BLANK: "formatted_blank",
}


# ==========================================
# Read only checksum-verified official bytes
# ==========================================

def digest(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


def require_hash(content: bytes, expected: str) -> None:
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Missing or invalid expected SHA-256")
    if digest(content) != expected:
        raise ValueError("SHA-256 mismatch")


def supplemental_member_hash(root: Path, container_sha256: str, member: str):
    """Check accepted supplemental digests without rewriting source manifests."""
    ledger = root / "metadata/source-format-acceptance.yaml"
    if not ledger.is_file():
        return None
    ledger = checked_path(root, ledger)
    entries = read_yaml(ledger)["source_format_audit"]["supplemental_member_hashes"]
    matches = [entry["workbook_sha256"] for entry in entries
               if entry["container_sha256"] == container_sha256
               and entry["archive_member"] == member]
    if len(matches) > 1:
        raise ValueError("Duplicate supplemental member hash")
    return matches[0] if matches else None


def verified_workbook(root: Path, source: dict) -> tuple[bytes, dict]:
    """Archives are read in memory, never extracted into the repository."""
    url = source["url"]
    validate_official_url(url)
    member = source.get("archive_member")
    expected = source.get("archive_sha256") or source.get("sha256")
    if not isinstance(expected, str) or not re.fullmatch(r"[0-9a-f]{64}", expected):
        raise ValueError("Missing or invalid expected SHA-256")
    cache = checked_write_path(root, root / "build/source-format-cache" / expected, "build")
    if cache.exists():
        if cache.stat().st_size > LIMIT:
            raise ValueError("Cached source exceeds 64 MiB")
        content = cache.read_bytes()
    else:
        content = retrieve(url)
        require_hash(content, expected)
        cache.parent.mkdir(parents=True, exist_ok=True)
        with cache.open("xb") as stream:
            stream.write(content)
        # Avoid a burst of requests to the public municipal server.
        time.sleep(0.5)
    require_hash(content, expected)
    provenance = {"url": url, "container_sha256": expected}
    if member:
        with zipfile.ZipFile(io.BytesIO(content)) as archive:
            matches = [entry for entry in archive.infolist() if entry.filename == member]
            if len(matches) != 1 or matches[0].file_size > LIMIT:
                raise ValueError("Missing, ambiguous or oversized archive member")
            content = archive.read(matches[0])
        if source.get("member_sha256"):
            require_hash(content, source["member_sha256"])
        supplemental = supplemental_member_hash(root, expected, member)
        if supplemental is not None:
            require_hash(content, supplemental)
        provenance.update(archive_member=member,
                          member_hash_previously_recorded=bool(source.get("member_sha256")))
        if supplemental is not None:
            provenance["supplemental_member_hash_verified"] = supplemental
    provenance["workbook_sha256"] = digest(content)
    return content, provenance


# ==========================================
# Original workbook metadata (not observations)
# ==========================================

def float32_compatible(value: float) -> bool:
    """A numerical test only: it does NOT identify the BIFF storage encoding."""
    try:
        return math.isfinite(value) and struct.unpack(">f", struct.pack(">f", value))[0] == value
    except OverflowError:
        return False


def number_format(book, sheet, row, column):
    return book.format_map[book.xf_list[sheet.cell_xf_index(row, column)].format_key].format_str


def contiguous_ranges(numbers):
    """Inclusive ranges, preserving exact positions without one entry per cell."""
    result = []
    for n in sorted(set(numbers)):
        if result and result[-1][1] + 1 == n:
            result[-1][1] = n
        else:
            result.append([n, n])
    return result


def inventory_sheet(book, sheet):
    groups = {}
    for row in range(sheet.nrows):
        row_groups = defaultdict(list)
        for column in range(sheet.row_len(row)):
            cell = sheet.cell(row, column)
            if cell.ctype == xlrd.XL_CELL_EMPTY:
                continue
            kind = CELL_TYPES[cell.ctype]
            code = number_format(book, sheet, row, column)
            key = (kind, code)
            group = groups.setdefault(key, {"cell_type": kind, "number_format": code,
                                            "count": 0, "ranges": []})
            group["count"] += 1
            if kind == "number":
                group["float32_compatible_count"] = group.get("float32_compatible_count", 0) + int(float32_compatible(cell.value))
            row_groups[key].append(column)
        for key, columns in row_groups.items():
            for first, last in contiguous_ranges(columns):
                a, b = xlrd.cellname(row, first), xlrd.cellname(row, last)
                groups[key]["ranges"].append(a if a == b else f"{a}:{b}")
    return {"sheet": sheet.name, "rows": sheet.nrows, "columns": sheet.ncols,
            "groups": list(groups.values())}


# ==========================================
# Verified association with hourly observations
# ==========================================

def fixed_digits(code):
    """Only unambiguous fixed-decimal formats are supported by the web viewer."""
    return len(code.partition(".")[2]) if re.fullmatch(r"0(?:\.0{1,8})?", code) else None


def hourly_layout(book, year, month):
    target = f"{month}月"
    sheets = [s for s in book.sheets() if unicodedata.normalize("NFKC", s.name).strip() == target]
    if len(sheets) != 1:
        return None
    sheet = sheets[0]
    days = calendar.monthrange(year, month)[1]
    if sheet.ncols < 25:
        return None
    candidates = []
    for header in range(min(4, sheet.nrows)):
        if [sheet.cell_value(header, c) for c in range(1, 25)] != list(range(1, 25)):
            continue
        for first in (header + 1, header + 2):
            if first + days <= sheet.nrows and [sheet.cell_value(r, 0) for r in range(first, first + days)] == list(range(1, days + 1)):
                candidates.append(first)
    return (sheet, candidates[0]) if len(candidates) == 1 else None


def hourly_formats(book, year, month, element_id, observations):
    """Require exact source-cell equality before associating any display metadata."""
    layout = hourly_layout(book, year, month)
    if layout is None:
        return {"status": "layout_unverified"}
    sheet, first = layout
    values = {}
    for record in observations:
        value = record.get("values", {}).get(element_id)
        if type(value) in (int, float):
            key = (int(record["source_date"][-2:]), record["source_hour"])
            if key in values:
                return {"status": "duplicate_observation"}
            values[key] = value
    groups = defaultdict(list)
    checked = 0
    for day in range(1, calendar.monthrange(year, month)[1] + 1):
        for hour in range(1, 25):
            cell = sheet.cell(first + day - 1, hour)
            value = values.pop((day, hour), None)
            if cell.ctype == xlrd.XL_CELL_NUMBER:
                if value is None or cell.value != value:
                    return {"status": "value_mismatch", "cell": xlrd.cellname(first + day - 1, hour)}
                checked += 1
                code = number_format(book, sheet, first + day - 1, hour)
                if fixed_digits(code) is not None:
                    groups[code].append((day - 1) * 24 + hour - 1)
            elif value is not None:
                return {"status": "value_mismatch", "cell": xlrd.cellname(first + day - 1, hour)}
    if values:
        return {"status": "unmatched_observation"}
    return {"status": "verified", "numeric_cells": checked, "sheet": sheet.name,
            "first_day_cell": xlrd.cellname(first, 0),
            "groups": [{"number_format": code, "ranges": contiguous_ranges(indices)}
                       for code, indices in sorted(groups.items())]}


# ==========================================
# Audit candidates and derived display index
# ==========================================

def read_yaml(path):
    return load_yaml_text(path.read_text(encoding="utf-8"))


def accepted_manifests(root):
    for path in sorted((root / "metadata/sources").glob("*.yaml")):
        doc = read_yaml(path)
        station, year = (doc.get("source_collection", {}).get(k) for k in ("station_id", "year"))
        if not isinstance(station, str) or not re.fullmatch(r"[a-z0-9-]+", station) or type(year) is not int:
            continue
        if (root / "data" / station / str(year) / "01.yaml").is_file():
            yield path, doc, station, year


def audit_manifest(root, path, manifest, station, year):
    result = {"schema_version": "1.0", "station_id": station, "year": year,
              "source_manifest": path.relative_to(root).as_posix(),
              "source_manifest_sha256": digest(path.read_bytes()), "workbooks": [],
              "hourly_display": {}}
    observations = {}
    result["monthly_yaml_sha256"] = {}
    for source in manifest["files"]:
        item = {"element": source["element"]}
        result["workbooks"].append(item)
        if source.get("status") == "not_available_for_period":
            item.update(status="not_available_for_period", expected_member=source["expected_member"],
                        reason=source["reason"])
            continue
        try:
            content, identity = verified_workbook(root, source)
            item.update(identity)
            book, reader_evidence = read_verified_bytes(content)
            if reader_evidence["reader"] != "stock_xlrd":
                item["reader_evidence"] = reader_evidence
            item.update(status="inspected", biff_version=book.biff_version,
                        sheets=[inventory_sheet(book, sheet) for sheet in book.sheets()])
            element_id = ELEMENT_IDS.get(source["element"])
            # The historical city-hall layouts require separate mapping rules.
            if station != "hitachi-city-hall" and element_id:
                for month in range(1, 13):
                    if month not in observations:
                        monthly_path = root / "data" / station / str(year) / f"{month:02}.yaml"
                        result["monthly_yaml_sha256"][str(month)] = digest(monthly_path.read_bytes())
                        observations[month] = read_yaml(monthly_path)["observations"]
                    mapping = hourly_formats(book, year, month, element_id, observations[month])
                    result["hourly_display"].setdefault(str(month), {})[element_id] = mapping
        except Exception as error:
            item.update(status="failed", reason=f"{type(error).__name__}: {error}")
    return result


def display_document(audit):
    months = {}
    # Even if another workbook fails, never enable formats from a partial audit.
    if any(w["status"] == "failed" for w in audit["workbooks"]):
        return None
    for month, elements in audit["hourly_display"].items():
        selected = {element: mapping["groups"] for element, mapping in elements.items()
                    if mapping["status"] == "verified" and mapping["groups"]}
        if selected:
            months[month] = selected
    if not months:
        return None
    return {"station_id": audit["station_id"], "year": audit["year"], "months": months}


def write_document(root, path, text, subtree):
    path = checked_write_path(root, path, subtree)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def expected_web_documents(root):
    """Only reviewed metadata promoted under metadata/ is published."""
    index = {}
    documents = {}
    for path in sorted((root / "metadata/source-formats").glob("*/*.yaml")):
        audit = read_yaml(path)
        manifest = checked_path(root, root / audit["source_manifest"])
        require_hash(manifest.read_bytes(), audit["source_manifest_sha256"])
        doc = display_document(audit)
        if doc is None:
            continue
        station, year = doc["station_id"], doc["year"]
        if path.relative_to(root / "metadata/source-formats") != Path(station) / f"{year}.yaml":
            raise ValueError("Audit identity does not match filename")
        for month in doc["months"]:
            monthly_path = root / "data" / station / str(year) / f"{int(month):02}.yaml"
            require_hash(monthly_path.read_bytes(), audit["monthly_yaml_sha256"][month])
        relative = f"{station}/{year}.json"
        documents[relative] = json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n"
        index[f"{station}/{year}"] = relative
    documents["index.json"] = json.dumps(index, indent=2) + "\n"
    return documents


def generate_web(root):
    target = root / "docs/data/source-display-formats"
    for relative, content in expected_web_documents(root).items():
        write_document(root, target / relative, content, "docs/data")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--station")
    parser.add_argument("--year", type=int)
    parser.add_argument("--all", action="store_true", help="Inspect all accepted station-years sequentially")
    parser.add_argument("--generate-web", action="store_true", help="Generate display sidecars from reviewed metadata")
    args = parser.parse_args()
    if args.generate_web:
        if args.all or args.station or args.year:
            parser.error("--generate-web is a separate operation")
        generate_web(ROOT)
        return 0
    if not args.all and not args.station:
        parser.error("Specify --station (optionally --year), or --all")
    if args.all and (args.station or args.year):
        parser.error("--all cannot be combined with selection")
    failed = 0
    processed = 0
    manifests = list(accepted_manifests(ROOT))
    # A missing or duplicate manifest must not silently reduce an exhaustive run.
    expected = {(p.parent.parent.name, int(p.parent.name))
                for p in (ROOT / "data").glob("*/*/01.yaml") if p.parent.name.isdigit()}
    identities = [(station, year) for _, _, station, year in manifests]
    if len(identities) != len(set(identities)) or set(identities) != expected:
        raise ValueError("Accepted station-year and source-manifest inventories differ")
    for path, manifest, station, year in manifests:
        if not args.all and (station != args.station or (args.year is not None and year != args.year)):
            continue
        output = audit_manifest(ROOT, path, manifest, station, year)
        failures = sum(w["status"] == "failed" for w in output["workbooks"])
        failed += failures
        processed += 1
        target = ROOT / "build/source-format-audit" / station / f"{year}.yaml"
        write_document(ROOT, target, yaml.safe_dump(output, allow_unicode=True, sort_keys=False), "build")
        print(f"{station}/{year}: {len(output['workbooks'])} source entries, {failures} failed", flush=True)
    if not processed:
        parser.error("No accepted station-years match the selection")
    return int(failed > 0)


if __name__ == "__main__":
    raise SystemExit(main())
