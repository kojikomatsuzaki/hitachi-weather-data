"""Test older layout profiles and fail-closed source-bound approval sets."""
import copy
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from other_station_legacy_layout import wind_speed_columns, legacy_annual_precipitation_no_classes
from other_station_legacy_findings import (
    FOOTER_FLAG, DUPLICATE_FLAG, validate_legacy_finding, match_legacy_findings,
)

class Sheet:
    def __init__(self, name, rows):
        self.name, self.rows = name, rows
        self.nrows, self.ncols = len(rows), len(rows[0])
    def row_values(self, row):
        return self.rows[row]
    def cell_value(self, row, col):
        return self.rows[row][col]

class LegacyFindingsTests(unittest.TestCase):
    def test_wind_columns_require_both_header_rows(self):
        sheet=Sheet("4月", [
            [""]*25+["日平均","最大十分間風速","","","","最大瞬間風速","",""],
            [""]*25+["m/s","風向1","風速1","時刻1","日","風向2","風速2","時刻2"],
        ])
        self.assertEqual(wind_speed_columns(sheet,0,2011),(30,31,32,29))
        self.assertEqual(wind_speed_columns(sheet,0,2014),(29,30,31,None))
        sheet.rows[1][29]="不明"
        self.assertEqual(wind_speed_columns(sheet,0,2011),(29,30,31,None))

    def test_missing_annual_classes_only_exact_wholly_blank_tail(self):
        sheet=Sheet("年降水量",[[""]*13 for _ in range(45)])
        for r,label in enumerate(["月合計","上旬合計","中旬合計","下旬合計","日最大","最大１時間","最大10分間"],35):
            sheet.rows[r][0]=label
        self.assertTrue(legacy_annual_precipitation_no_classes(sheet,2002))
        self.assertFalse(legacy_annual_precipitation_no_classes(sheet,2003))
        sheet.rows[43][1]=0
        self.assertFalse(legacy_annual_precipitation_no_classes(sheet,2002))

    def test_approval_scope_and_raw_set_are_fail_closed(self):
        import hashlib
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/"source.xls";path.write_bytes(b"fixed")
            sha=hashlib.sha256(path.read_bytes()).hexdigest()
            item={"id":f"x-2008-09-{DUPLICATE_FLAG}-AA5-{sha[:12]}",
                  "source_element":"precipitation","sheet_scope":"monthly","source_month":9,
                  "source_sheet":"９月","source_cell":"AA5","source_sha256":sha,
                  "quality_flag":DUPLICATE_FLAG,"raw_value":0.0,"expected_value":2.0,"primary_cell":"A5"}
            approval=dict(item, status="owner_approved_source_structure_inconsistency",
                          approval_status="owner_approved", approved_by="owner",
                          approved_on="2026-12-28", detected_at="2026-12-28T12:00:00+09:00", reason_ja="raw")
            validate_legacy_finding(approval,2008,{"precipitation":sha})
            with patch("other_station_legacy_findings.observed_legacy_findings",return_value=[item]):
                self.assertEqual(match_legacy_findings(None,3,path,"x",2008,9,"precipitation",[approval]),[approval])
                for changes in ({}, {"raw_value":1.0},{"source_sha256":"0"*64},{"approval_status":"pending"},{"source_month":8},{"source_cell":"AA6"}):
                    mutated=dict(approval,**changes)
                    with self.assertRaises(ValueError):
                        match_legacy_findings(None,3,path,"x",2008,9,"precipitation",[mutated] if changes else [])
                with self.assertRaises(ValueError):
                    match_legacy_findings(None,3,path,"x",2008,9,"precipitation",[approval,approval])

if __name__=="__main__":
    unittest.main()
