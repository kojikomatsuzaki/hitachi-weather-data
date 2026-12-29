"""Regression guards for the identified legacy workbook layout profiles."""
import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"scripts"))
from other_station_legacy_layout import legacy_monthly_identity, legacy_annual_identity, temperature_minimum_columns
from import_other_station_year import legacy_integer_summary_cell
from verify_other_station_year import expected_int_cell


class Sheet:
    def __init__(self,name,rows):
        self.name=name
        self.rows=rows
    def row_values(self,row):
        return self.rows[row]


class Workbook:
    def __init__(self,sheets):
        self._sheets=sheets
    def sheets(self):
        return self._sheets


def title(month,station="南部",year=2011,element="風速"):
    r=[""]*33
    r[0]=station;r[1]=element;r[25]=float(year);r[26]="月";r[27]=float(month);r[28]="月"
    return r


class LegacyLayoutTests(unittest.TestCase):
    def test_wind_speed_december_requires_eleven_named_months(self):
        ss=[Sheet(f"{m}月",[title(m,station="" if m==12 else "南部")]) for m in range(1,13)]
        w=Workbook(ss)
        self.assertTrue(legacy_monthly_identity(w,ss[-1],"南部","wind_speed",2011,12))
        ss[4].rows[0][0]="北部"
        self.assertFalse(legacy_monthly_identity(w,ss[-1],"南部","wind_speed",2011,12))

    def test_shifted_temperature_identity_and_wrong_station(self):
        t=title(1,station="",element="気温（℃）")
        t[4]="南部支所"
        s=Sheet("1月",[t])
        w=Workbook([s])
        self.assertTrue(legacy_monthly_identity(w,s,"南部","temperature",2011,1))
        self.assertFalse(legacy_monthly_identity(w,s,"北部","temperature",2011,1))
        self.assertFalse(legacy_monthly_identity(w,s,"南部","temperature",2014,1))

    def test_annual_missing_station_requires_monthly_proof(self):
        ss=[]
        for m in range(1,13):
            t=title(m,station="",element="気温（℃）");t[4]="南部支所"
            ss.append(Sheet(f"{m}月",[t]))
        row=[""]*15;row[0]="（３）平均気温(℃)";row[8]=2011.0;row[9]="年"
        a=Sheet("平均気温",[row]);w=Workbook(ss+[a])
        self.assertTrue(legacy_annual_identity(w,a,"南部","temperature",2011))
        for s in ss:s.rows[0][4]=""
        self.assertFalse(legacy_annual_identity(w,a,"南部","temperature",2011))
        a.rows[0][0]="不明タイトル"
        self.assertFalse(legacy_annual_identity(w,a,"南部","temperature",2011))

    def test_exact_temperature_header_and_tokens(self):
        s=Sheet("1月",[[""]*25+["日平均","最高","時刻1","日","最低","時刻2"]])
        self.assertEqual(temperature_minimum_columns(s,0,2011),(29,30,28))
        self.assertEqual(temperature_minimum_columns(s,0,2014),(28,29,None))
        s.rows[0][28]="不明"
        self.assertEqual(temperature_minimum_columns(s,0,2011),(28,29,None))
        for raw in ("xx","****"):
            c=legacy_integer_summary_cell(raw)
            self.assertEqual((c.value,c.flag,c.raw_value),expected_int_cell(raw))


if __name__=="__main__":
    unittest.main()
