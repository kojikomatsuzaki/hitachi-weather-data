"""Identify legacy titles without inventing an observation-station name.

Alternate title locations are narrowly defined by workbook element and era.
An unnamed annual summary is attributed only to the same workbook whose
monthly titles have been verified; wholly unnamed workbooks require separate,
version-bound official listing attribution and owner approval.
The 12th-month wind-speed template is the sole partly unnamed monthly layout.
"""
from __future__ import annotations
import unicodedata

MONTHLY_TITLE_ELEMENT = {"temperature":"気温","precipitation":"降水量","wind_speed":"風速","wind_direction":"風向"}
ANNUAL_TITLES = {
    ("temperature","平均気温"):"(3)平均気温(°C)",
    ("temperature","最高気温"):"(4)最高気温(°C)",
    ("temperature","最低気温"):"(5)最低気温(°C)",
    ("precipitation","年降水量"):"(7)降水量(mm)",
    ("wind_speed","平均風速"):"(10)平均風速(m/s)",
    ("wind_speed","最大風速"):"10.最大風速(m/s)",
    ("wind_speed","最大瞬間風速"):"10.最大瞬間風速(m/s)",
    ("wind_direction","風向頻度"):"(12)風向別出現頻度(%)",
}


def normalized(value):
    return unicodedata.normalize("NFKC",str(value)).strip()


def monthly_named(sheet, station, element, year, month):
    """Require an exact name at the designated cell and verify date/element."""
    if year >= 2014 or element not in MONTHLY_TITLE_ELEMENT:
        return False
    row=sheet.row_values(0)
    if year not in row or month not in row or MONTHLY_TITLE_ELEMENT[element] not in str(row[1]):
        return False
    if str(row[0]).strip()==station:
        return True
    if row[0]!="" and not (element=="wind_direction" and month==5 and row[0]=="ee"):
        return False
    column={"temperature":4,"precipitation":5,"wind_direction":2}.get(element)
    if column is None or len(row)<=column:
        return False
    names={station} if element=="temperature" else {f"【{station}観測所】"}
    if element=="temperature":
        names.add(station+"支所")
    return row[column] in names


def monthly_sheet(workbook, month):
    matches=[s for s in workbook.sheets() if normalized(s.name)==f"{month}月"]
    return matches[0] if len(matches)==1 else None


def legacy_monthly_identity(workbook, sheet, station, element, year, month):
    if monthly_named(sheet,station,element,year,month):
        return True
    # A blank title on every month is not evidence of identity. These older
    # wind-speed books have a distinct 12th-month template with A1 omitted.
    if not (year < 2014 and element=="wind_speed" and month==12):
        return False
    row=sheet.row_values(0)
    if [(i,x) for i,x in enumerate(row) if x!=""] != [(1,"風速"),(25,float(year)),(26,"月"),(27,12.0),(28,"月")]:
        return False
    return all((s:=monthly_sheet(workbook,m)) is not None and monthly_named(s,station,element,year,m) for m in range(1,12))


def legacy_annual_identity(workbook, sheet, station, element, year):
    if year>=2014 or (element,sheet.name) not in ANNUAL_TITLES:
        return False
    row=sheet.row_values(0)
    if normalized(row[0])!=ANNUAL_TITLES[element,sheet.name] or year not in row:
        return False
    # Check the title row's nonblank text, not merely a substring match. The
    # only allowed ancillary text is the year marker, Japanese era note and
    # (for these two layouts) the explicit station name at its designated cell.
    station_col={"precipitation":3,"wind_direction":5}.get(element)
    if station_col is not None and row[station_col]!=f"【{station}観測所】":
        return False
    for i,value in enumerate(row):
        if i==0 or i==station_col or value=="" or value==float(year) or value=="年":
            continue
        if isinstance(value,str) and normalized(value).startswith("(平成") and normalized(value).endswith("年)"):
            continue
        return False
    return all((s:=monthly_sheet(workbook,m)) is not None and legacy_monthly_identity(workbook,s,station,element,year,m) for m in range(1,13))


def temperature_minimum_columns(sheet, header_row, year):
    """The old daily header contains an additional '日' before the minimum.
    Never infer a shift from positions alone: require the entire header tuple.
    """
    if year < 2014 and tuple(sheet.row_values(header_row)[25:]) == ("日平均","最高","時刻1","日","最低","時刻2"):
        return 29,30,28
    return 28,29,None


def wind_speed_columns(sheet, header_row, year):
    """Return instantaneous direction/speed/time columns and optional duplicate day."""
    if year < 2014 and (
        tuple(sheet.row_values(header_row)[25:]) ==
        ("日平均", "最大十分間風速", "", "", "", "最大瞬間風速", "", "")
        and tuple(sheet.row_values(header_row + 1)[25:]) ==
        ("m/s", "風向1", "風速1", "時刻1", "日", "風向2", "風速2", "時刻2")
    ):
        return 30, 31, 32, 29
    return 29, 30, 31, None


def legacy_annual_precipitation_no_classes(sheet, year):
    """Recognize a complete older annual layout that never contains class rows.

    The seven documented aggregate rows must be present in their exact positions.
    Every cell after them must be blank except an exact documentary note;
    partially present class rows are rejected.
    No missing class count is synthesized.
    """
    return (
        2000 <= year <= 2002 and sheet.name == "年降水量"
        and sheet.nrows == 45 and sheet.ncols == 13
        and tuple(sheet.cell_value(row, 0) for row in range(35, 42)) ==
        ("月合計","上旬合計","中旬合計","下旬合計","日最大","最大１時間","最大10分間")
        and (
            all(cell == "" for row in range(42,45) for cell in sheet.row_values(row))
            or (year == 2000 and sheet.cell_value(43,2) == "註：１月１６日から３月３１日まで、プリンター故障により欠測"
                and all(cell == "" for row in range(42,45) for col,cell in enumerate(sheet.row_values(row))
                        if (row,col) != (43,2)))
        )
    )


# ==========================================
# Attribution through the publisher's listing
# ==========================================

UNNAMED_STATION_FLAG = "source_header_station_name_absent"


def validate_listing_attribution(finding, year, station, manifest=None):
    """Require provenance for a specific source version, never a general waiver."""
    import re
    from urllib.parse import urlsplit

    evidence = finding.get("listing_attribution")
    element = finding.get("source_element")
    scope = finding.get("sheet_scope")
    month = finding.get("source_month")
    sheet = finding.get("source_sheet")
    if not isinstance(evidence, dict):
        raise ValueError("Missing official listing attribution")
    if (year >= 2014 or element not in ("temperature", "wind_speed", "wind_direction")
        or not station or finding.get("expected_value") != station
        or finding.get("source_cell") != "A1"
        or evidence.get("year") != year or evidence.get("element") != element
        or evidence.get("method") != "official_station_listing_link"
        or evidence.get("station_title_fragment") != station
        or evidence.get("workbook_station_name_present") is not False):
        raise ValueError("Invalid attribution scope")
    for key in ("station_id", "section_anchor", "section_title_ja", "listing_url", "source_url"):
        if not isinstance(evidence.get(key), str) or not evidence[key].strip():
            raise ValueError(f"Missing listing evidence: {key}")
    for key in ("listing_url", "source_url"):
        url = urlsplit(evidence[key])
        if url.scheme != "https" or url.hostname != "tenki.city.hitachi.lg.jp":
            raise ValueError("Not an official source URL")
    if not re.fullmatch(r"[0-9a-f]{64}", str(evidence.get("listing_sha256", ""))):
        raise ValueError("Invalid listing hash")
    row = evidence.get("listing_row_evidence")
    column = {"temperature": 1, "wind_speed": 4, "wind_direction": 5}[element]
    if (not isinstance(row, list) or len(row) != 2
        or any(not isinstance(part, list) or len(part) != 6 for part in row)
        or row[0][0] != str(year) or row[0][column] != "●"
        or row[1][column] != urlsplit(evidence["source_url"]).path):
        raise ValueError("Listing row does not identify the source")
    raw = finding.get("raw_title_row")
    if not isinstance(raw, list) or not raw or raw[0] != finding.get("raw_value"):
        raise ValueError("Missing raw title row")
    if scope == "monthly":
        if type(month) is not int or not 1 <= month <= 12 or normalized(sheet) != f"{month}月":
            raise ValueError("Invalid monthly attribution")
        date_col = 19 if element == "wind_direction" else 25
        expected = [(1, "気温（℃）" if element == "temperature" else MONTHLY_TITLE_ELEMENT[element]),
                    (date_col, float(year)), (date_col + 1, "年"),
                    (date_col + 2, float(month)), (date_col + 3, "月")]
    elif scope == "annual":
        if month is not None or (element, sheet) not in ANNUAL_TITLES:
            raise ValueError("Invalid annual attribution")
        if normalized(raw[0]) != ANNUAL_TITLES[element, sheet]:
            raise ValueError("Unexpected annual title")
        date_col = 9 if element == "wind_direction" else 8
        expected = [(0, raw[0]), (date_col, float(year)), (date_col + 1, "年")]
    else:
        raise ValueError("Invalid attribution scope")
    if [(i, value) for i, value in enumerate(raw) if value != ""] != expected:
        raise ValueError("Title row is not the approved unnamed layout")
    if manifest is not None:
        collection = manifest["source_collection"]
        entries = [f for f in manifest["files"] if f["element"] == element]
        if (collection["station_id"] != evidence["station_id"] or collection["year"] != year
            or collection["landing_page"] != evidence["listing_url"]
            or len(entries) != 1 or entries[0]["url"] != evidence["source_url"]
            or entries[0]["sha256"] != finding.get("source_sha256")):
            raise ValueError("Listing evidence does not match source manifest")


def match_listing_attribution(findings, sheet, station, element, year, sha, month=None):
    """Accept only the exact approved sheet and original title row."""
    matches = []
    for finding in findings or []:
        if (finding.get("quality_flag") != UNNAMED_STATION_FLAG
            or finding.get("source_element") != element
            or finding.get("source_sheet") != sheet.name
            or finding.get("source_month") != month
            or finding.get("sheet_scope") != ("annual" if month is None else "monthly")
            or finding.get("source_sha256") != sha
            or finding.get("approval_status") != "owner_approved"
            or finding.get("status") != "owner_approved_source_header_inconsistency"):
            continue
        validate_listing_attribution(finding, year, station)
        if sheet.row_values(0) == finding["raw_title_row"]:
            matches.append(finding)
    if len(matches) > 1:
        raise ValueError("Multiple listing attributions for one sheet")
    return matches[0] if matches else None
