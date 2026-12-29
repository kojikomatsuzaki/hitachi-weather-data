"""Exact, source-bound approvals for older monthly workbook structures.

This module shares only finding identity/guard logic between importer and
verifier. Numeric extraction and YAML comparisons remain separate.
"""
from __future__ import annotations

import calendar
import hashlib
import math
from datetime import date, datetime
from pathlib import Path
import re

import xlrd
from other_station_legacy_layout import wind_speed_columns, normalized

FOOTER_FLAG = "source_legacy_precipitation_footer_label_inconsistent"
DUPLICATE_FLAG = "source_legacy_duplicate_day_inconsistent"
TITLE_FLAG = "source_legacy_ancillary_title_inconsistent"
ANNUAL_BLANK_FLAG = "source_legacy_annual_month_total_blank"
WIND_HEADING_FLAG = "source_legacy_wind_frequency_unknown_category"
SOURCE_DASH_CATEGORY = "SOURCE_DASH"
LEGACY_FINDING_FLAGS = frozenset({FOOTER_FLAG, DUPLICATE_FLAG, TITLE_FLAG, ANNUAL_BLANK_FLAG, WIND_HEADING_FLAG})


def validate_legacy_finding(finding, year, sha_by_element):
    """Reject arbitrary or misplaced exception kinds, coordinates and approvals."""
    flag = finding["quality_flag"]
    element = finding.get("source_element")
    month = finding.get("source_month")
    cell = finding.get("source_cell")
    if not (
        year < 2014 and type(month) is int and 1 <= month <= 12
        and finding.get("sheet_scope") == "monthly"
        and normalized(finding.get("source_sheet")) == f"{month}月"
        and finding.get("source_sha256") == sha_by_element.get(element)
        and isinstance(finding.get("source_sha256"), str)
        and re.fullmatch("[0-9a-f]{64}", finding["source_sha256"])
        and finding.get("status") == "owner_approved_source_structure_inconsistency"
        and finding.get("approval_status") == "owner_approved"
        and isinstance(finding.get("approved_by"), str) and finding["approved_by"].strip()
        and isinstance(finding.get("reason_ja"), str) and finding["reason_ja"].strip()
    ):
        raise ValueError("旧帳票構造疑義の承認・出典・scopeが不正")
    date.fromisoformat(str(finding.get("approved_on")))
    if datetime.fromisoformat(str(finding.get("detected_at"))).utcoffset() is None:
        raise ValueError("旧帳票構造疑義の検知日時にTZがない")
    if flag == FOOTER_FLAG:
        valid = (element == "precipitation" and cell == "A35"
                 and finding.get("raw_value") == "月平均"
                 and finding.get("expected_value") == "月合計"
                 and type(finding.get("reported_total")) in (int, float))
    elif flag == DUPLICATE_FLAG:
        valid = (
            (element == "wind_speed" and month == 4 and cell in {"AD20","AD27","AD28","AD29","AD30"}
             or element == "precipitation" and (
                 (month == 9 and cell in {f"AA{r}" for r in range(4,34)})
                 or (month == 5 and cell in {"AA25","AA26","AA27","AA28"})
                 or (month == 8 and cell == "AA31")))
            and type(finding.get("raw_value")) in (int, float)
            and type(finding.get("expected_value")) in (int, float)
            and finding["raw_value"] != finding["expected_value"]
            and finding.get("primary_cell") == "A" + re.sub(r"^[A-Z]+", "", cell)
        )
    elif flag == ANNUAL_BLANK_FLAG:
        valid = (element == "precipitation" and month in (2,3) and cell == "Z35"
                 and finding.get("raw_value") == 0 and finding.get("expected_value") == ""
                 and finding.get("numeric_day_count") == 0
                 and finding.get("annual_sheet") == "年降水量"
                 and finding.get("annual_cell") == f"{chr(65+month)}36")
    elif flag == WIND_HEADING_FLAG:
        valid = (element == "wind_direction" and cell == "R36"
                 and finding.get("raw_value") == "-"
                 and finding.get("expected_value") == SOURCE_DASH_CATEGORY)
    elif flag == TITLE_FLAG:
        valid = (element == "wind_direction" and month == 5 and cell == "A1"
                 and finding.get("raw_value") == "ee" and finding.get("expected_value") == ""
                 and isinstance(finding.get("station_cell_raw"), str)
                 and finding["station_cell_raw"].startswith("【"))
    else:
        valid = False
    if not valid:
        raise ValueError("旧帳票構造疑義の原セル・種別が許容範囲外")


def observed_legacy_findings(sheet, start, path, station_id, year, month, element):
    """Discover only the known old-form discrepancies, without editing originals."""
    if year >= 2014:
        return []
    observations = []
    digest = hashlib.sha256(Path(path).read_bytes()).hexdigest()

    def add(flag, cell, raw, expected, **extra):
        observations.append({
            "id": f"{station_id}-{year}-{month:02}-{flag}-{cell}-{digest[:12]}",
            "source_element": element, "sheet_scope": "monthly",
            "source_month": month, "source_sheet": sheet.name, "source_cell": cell,
            "source_sha256": digest, "quality_flag": flag,
            "raw_value": raw, "expected_value": expected, **extra,
        })

    if element == "precipitation":
        labels = [sheet.cell_value(r, 0) for r in range(sheet.nrows)]
        if "月合計" not in labels and "月平均" in labels:
            # The raw footer is accepted as a total only when the annual total
            # and an independent sum of the daily numeric totals both agree.
            if labels.count("月平均") != 1 or labels.index("月平均") != 34:
                raise ValueError("旧降水量帳票の集計欄位置不一致")
            total = sheet.cell_value(34, 25)
            vals = [sheet.cell_value(start + day - 1, 25)
                    for day in range(1, calendar.monthrange(year, month)[1]+1)]
            numeric = [v for v in vals if type(v) in (float, int)]
            annual = xlrd.open_workbook(path).sheet_by_name("年降水量")
            total_rows = [r for r in range(annual.nrows) if annual.cell_value(r, 0) == "月合計"]
            if len(total_rows) != 1:
                raise ValueError("旧降水量年次月合計欄を一意に特定できない")
            annual_total = annual.cell_value(total_rows[0], month)
            # No numeric daily values is not a sum of zero: in this
            # exact blank-year layout it is explicitly flagged instead.
            confirmed = (bool(numeric) and type(total) in (int,float)
                         and type(annual_total) in (int,float)
                         and math.isclose(sum(numeric),total,rel_tol=0,abs_tol=1e-7)
                         and math.isclose(annual_total,total,rel_tol=0,abs_tol=1e-7))
            blank_year = (not numeric and annual_total == "" and total == 0
                          and month in (2,3) and total_rows[0] == 35)
            if not (confirmed or blank_year):
                raise ValueError("旧降水量集計の月合計・日合計・年次集計が不一致")
            add(FOOTER_FLAG, "A35", "月平均", "月合計", reported_total=total)
            if annual_total == "":
                add(ANNUAL_BLANK_FLAG, "Z35", total, "", annual_sheet=annual.name,
                    annual_cell=f"{chr(65+month)}36", numeric_day_count=0)
        # Only the explicitly investigated duplicate-day positions can ever
        # become approvals. Other mismatches still stop in the importer.
        candidate_rows = ({5: range(24,28), 8: [30], 9: range(3,33)}).get(month, [])
        for row in candidate_rows:
            if not start <= row < start + calendar.monthrange(year,month)[1]:
                continue
            raw, primary = sheet.cell_value(row,26), sheet.cell_value(row,0)
            if raw != "" and type(raw) in (float,int) and raw != primary:
                add(DUPLICATE_FLAG, f"AA{row+1}", raw, primary, primary_cell=f"A{row+1}")
    elif element == "wind_speed" and wind_speed_columns(sheet, start-2, year)[3] is not None:
        for day in range(1, calendar.monthrange(year, month)[1]+1):
            row = start+day-1
            raw = sheet.cell_value(row,29)
            if raw != day:
                add(DUPLICATE_FLAG, f"AD{row+1}", raw, float(day), primary_cell=f"A{row+1}")
    elif element == "wind_direction":
        if sheet.cell_value(0,0) == "ee":
            add(TITLE_FLAG, "A1", "ee", "", station_cell_raw=sheet.cell_value(0,2))
        if sheet.nrows >= 69 and sheet.cell_value(35,17) == "-":
            if sheet.cell_value(35,18) != "最多風向" or sheet.cell_value(35,1) != "北":
                raise ValueError("旧風向頻度表の見出し位置を特定できない")
            add(WIND_HEADING_FLAG, "R36", "-", SOURCE_DASH_CATEGORY)
    return observations


def match_legacy_findings(sheet, start, path, station_id, year, month, element, approved):
    """Require exact two-way equality with the raw, SHA-bound approval set."""
    observed = observed_legacy_findings(sheet, start, path, station_id, year, month, element)
    expected = [f for f in approved if f.get("quality_flag") in LEGACY_FINDING_FLAGS
                and f.get("source_month") == month and f.get("source_element") == element]
    for f in expected:
        validate_legacy_finding(f, year, {element: hashlib.sha256(Path(path).read_bytes()).hexdigest()})
    if len(observed) != len(expected) or any(
        sum(all(f.get(k) == v for k,v in item.items()) for f in expected) != 1
        for item in observed
    ):
        raise ValueError(f"{station_id} {year}-{month:02} {element}: 旧帳票原セル・承認集合不一致 {observed!r}")
    return expected
