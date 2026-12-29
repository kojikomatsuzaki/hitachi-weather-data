"""A missing station title is not a generic permission to bypass source identity."""
import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from other_station_legacy_layout import (
    UNNAMED_STATION_FLAG, match_listing_attribution, validate_listing_attribution,
)


class Sheet:
    name = "１月"
    def __init__(self, row):
        self.row = row
    def row_values(self, index):
        return self.row


class ListingAttributionTests(unittest.TestCase):
    def setUp(self):
        self.sha = "a" * 64
        row = [""] * 29
        row[1] = "気温（℃）"
        row[25:] = [2012.0, "年", 1.0, "月"]
        self.sheet = Sheet(row)
        self.finding = dict(
            quality_flag=UNNAMED_STATION_FLAG, source_element="temperature",
            source_sheet="１月", sheet_scope="monthly", source_month=1,
            source_cell="A1", raw_value="", raw_title_row=row.copy(),
            expected_value="南部", source_sha256=self.sha,
            approval_status="owner_approved", status="owner_approved_source_header_inconsistency",
            listing_attribution=dict(
                method="official_station_listing_link", station_id="nanbu",
                station_title_fragment="南部", section_title_ja="南部支所観測所",
                section_anchor="nannbu", year=2012, element="temperature",
                listing_url="https://tenki.city.hitachi.lg.jp/obs/contents/921",
                listing_sha256="b"*64, workbook_station_name_present=False,
                source_url="https://tenki.city.hitachi.lg.jp/source.xls",
                listing_row_evidence=[["2012","●","-","●","●","●"],
                                      [None,"/source.xls",None,"/p.xls","/w.xls","/d.xls"]],
            ),
        )
        self.manifest = dict(source_collection=dict(station_id="nanbu", year=2012,
            landing_page=self.finding["listing_attribution"]["listing_url"]),
            files=[dict(element="temperature", url=self.finding["listing_attribution"]["source_url"],
                        sha256=self.sha)])

    def match(self, records, sha=None, station="南部"):
        return match_listing_attribution(records, self.sheet, station, "temperature",
                                         2012, sha or self.sha, 1)

    def test_requires_specific_approval_and_source_sha(self):
        validate_listing_attribution(self.finding, 2012, "南部", self.manifest)
        self.assertIs(self.match([self.finding]), self.finding)
        self.assertIsNone(self.match([]))
        self.assertIsNone(self.match([self.finding], "c"*64))
        self.assertIsNone(self.match([dict(self.finding, approval_status="pending")]))
        with self.assertRaises(ValueError):
            self.match([self.finding], station="北部")

    def test_rejects_changed_title_and_listing(self):
        self.sheet.row[0] = "北部"
        self.assertIsNone(self.match([self.finding]))
        for key, value in (("source_url", "https://tenki.city.hitachi.lg.jp/wrong.xls"),
                           ("year", 2013), ("listing_sha256", ""), ("element", "wind_speed")):
            changed = copy.deepcopy(self.finding)
            changed["listing_attribution"][key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate_listing_attribution(changed, 2012, "南部", self.manifest)

    def test_annual_scope_and_raw_title(self):
        finding = copy.deepcopy(self.finding)
        finding.update(sheet_scope="annual", source_sheet="平均気温",
                       raw_value="（３）平均気温(℃)")
        finding.pop("source_month")
        row = [""]*10
        row[0] = finding["raw_value"]
        row[8:] = [2012.0, "年"]
        finding["raw_title_row"] = row
        sheet = Sheet(row)
        sheet.name = "平均気温"
        self.assertIs(match_listing_attribution([finding], sheet, "南部", "temperature",
                                               2012, self.sha), finding)
        self.assertIsNone(match_listing_attribution([finding], sheet, "南部", "temperature",
                                                   2012, self.sha, 1))
        with self.assertRaises(ValueError):
            validate_listing_attribution(dict(finding, raw_title_row=["北部"]), 2012, "南部")
