"""Exact old missing-data note and unknown frequency classification regressions."""
import hashlib
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from other_station_legacy_findings import (
    observed_legacy_findings, match_legacy_findings, WIND_HEADING_FLAG,
    SOURCE_DASH_CATEGORY, ANNUAL_BLANK_FLAG, validate_legacy_finding,
)
from other_station_legacy_layout import legacy_annual_precipitation_no_classes

class Sheet:
    def __init__(self,name,rows):
        self.name,self.rows=name,rows
        self.nrows,self.ncols=len(rows),len(rows[0])
    def row_values(self,row):return self.rows[row]
    def cell_value(self,row,col):return self.rows[row][col]

def approved(f):
    return dict(f,status="owner_approved_source_structure_inconsistency",
                approval_status="owner_approved",approved_by="owner",
                approved_on="2026-12-28",detected_at="2026-12-28T12:00:00+09:00",
                reason_ja="原表記を保存")

class Phase4Tests(unittest.TestCase):
    def test_documentary_note_is_not_a_class_row(self):
        sheet=Sheet("年降水量",[[""]*13 for _ in range(45)])
        for row,label in enumerate(["月合計","上旬合計","中旬合計","下旬合計","日最大","最大１時間","最大10分間"],35):
            sheet.rows[row][0]=label
        sheet.rows[43][2]="註：１月１６日から３月３１日まで、プリンター故障により欠測"
        self.assertTrue(legacy_annual_precipitation_no_classes(sheet,2000))
        self.assertFalse(legacy_annual_precipitation_no_classes(sheet,2001))
        sheet.rows[43][3]=0
        self.assertFalse(legacy_annual_precipitation_no_classes(sheet,2000))

    def test_unknown_category_is_bound_to_original_header(self):
        sheet=Sheet("1月",[[""]*31 for _ in range(69)])
        sheet.rows[35][1]="北";sheet.rows[35][17]="-";sheet.rows[35][18]="最多風向"
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"source.xls";path.write_bytes(b"source")
            args=(sheet,3,path,"nanbu",2001,1,"wind_direction")
            items=observed_legacy_findings(*args);self.assertEqual(len(items),1)
            self.assertEqual(items[0]["quality_flag"],WIND_HEADING_FLAG)
            self.assertEqual(items[0]["expected_value"],SOURCE_DASH_CATEGORY)
            self.assertNotEqual(SOURCE_DASH_CATEGORY,"CALM")
            finding=approved(items[0])
            self.assertEqual(match_legacy_findings(*args,[finding]),[finding])
            for wrong in ([],[dict(finding,expected_value="CALM")],[dict(finding,source_sha256="0"*64)]):
                with self.assertRaises(ValueError):match_legacy_findings(*args,wrong)
            sheet.rows[35][17]="静穏"
            with self.assertRaises(ValueError):match_legacy_findings(*args,[finding])

    def test_blank_annual_must_have_zero_numeric_days(self):
        sha="a"*64
        f=approved(dict(quality_flag=ANNUAL_BLANK_FLAG,source_element="precipitation",source_month=2,
            sheet_scope="monthly",source_sheet="２月",source_cell="Z35",source_sha256=sha,
            raw_value=0.0,expected_value="",annual_sheet="年降水量",annual_cell="C36",numeric_day_count=0))
        validate_legacy_finding(f,2000,{"precipitation":sha})
        for changes in ({"numeric_day_count":1},{"expected_value":0},{"annual_cell":"D36"}):
            with self.assertRaises(ValueError):validate_legacy_finding(dict(f,**changes),2000,{"precipitation":sha})

if __name__=="__main__":unittest.main()
