"""特異日台帳と横断検証の回帰試験。原数値の保持を確認する。"""
from copy import deepcopy
from pathlib import Path
import sys
import tempfile
import unittest
import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import verify_cross_station as cross

STAMP = "2026-12-27T07:00:00+09:00"


def sample():
    days = [f"2013-02-{i:02}" for i in range(1, 29)]
    observations = [{"source_date": day, "source_hour": hour,
                     "values": {"precipitation_mm": 10.0 if day == days[1] and hour == 24 else 0.0}}
                    for day in days for hour in range(1, 25)]
    daily = [{"date": day, "precipitation": {"total_mm": 10.0 if day == days[1] else 0.0,
                                          "maximum_one_hour": {"value_mm": 10.0 if day == days[1] else 0.0}}}
             for day in days]
    return {"dataset": {"station_id": "test", "year": 2013, "month": 2},
            "observations": observations, "daily_summaries": daily,
            "monthly_summary": {"precipitation": {"extremes": {
                "maximum_one_hour": {"value_mm": 10.0, "day": 3, "time": 0.5},
                "maximum_daily_total": {"value_mm": 10.0, "day": 3}}}}}


def write_fixture(path, document):
    """Fixture creation is independent of the restricted production writer."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump(document, allow_unicode=True), encoding="utf-8")


class CrossStationTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.root = Path(self.temp.name)
        self.manifest = self.root / "metadata/sources/test-2013.yaml"
        write_fixture(self.manifest, {"source_collection": {"retrieved_date": "2026-12-27"},
                                         "files": [{"element": "precipitation", "url": "https://example.org/test.xls", "sha256": "a" * 64}]})
        self.source = cross.precipitation_source(self.root, "test", 2013)

    def tearDown(self):
        self.temp.cleanup()

    def test_detect_and_preserve_candidate_24_hour(self):
        doc = sample()
        before = deepcopy(doc)
        findings = cross.inspect_month(doc, self.source, STAMP)
        self.assertEqual(len(findings), 2)
        self.assertEqual(findings[1]["recalculated"]["candidate_occurrences"],
                         [{"source_date": "2013-02-02", "source_hour": 24}])
        self.assertEqual(doc, before)

    def test_missing_observation_not_zero_or_detected(self):
        doc = sample()
        doc["observations"][0]["values"]["precipitation_mm"] = None
        self.assertEqual(cross.inspect_month(doc, self.source, STAMP), [])
        ev = cross.day_evidence(doc, "2013-02-01")
        self.assertEqual(ev["numeric_hours"], 23)
        self.assertEqual(ev["blank_or_non_numeric_hours"], [1])
        self.assertEqual(ev["numeric_hourly_sum_mm"], 0)

    def test_all_null_does_not_become_zero(self):
        doc = sample()
        for row in doc["observations"][:24]:
            row["values"]["precipitation_mm"] = None
        doc.pop("daily_summaries")
        ev = cross.day_evidence(doc, "2013-02-01")
        self.assertEqual(ev["status"], "no_numeric_values")
        self.assertIsNone(ev["numeric_hourly_sum_mm"])
        self.assertIsNone(ev["numeric_hourly_max_mm"])

    def test_moving_interval_not_assumed_equivalent(self):
        doc = sample()
        doc["daily_summaries"][1]["precipitation"]["maximum_one_hour"]["value_mm"] = 11
        findings = cross.inspect_month(doc, self.source, STAMP)
        self.assertEqual(len(findings), 1)
        self.assertIn("maximum_daily_total", findings[0]["id"])

    def test_correct_source_date_is_not_flagged(self):
        doc = sample()
        for item in doc["monthly_summary"]["precipitation"]["extremes"].values():
            item["day"] = 2
        self.assertEqual(cross.inspect_month(doc, self.source, STAMP), [])

    def test_registry_idempotent_version_bound_and_annotations_only(self):
        doc = sample()
        before = deepcopy(doc)
        findings = cross.inspect_month(doc, self.source, STAMP)
        cross.register_findings(self.root, findings)
        register_before = (self.root / cross.REGISTER).read_bytes()
        cross.register_findings(self.root, cross.inspect_month(doc, self.source, "2026-12-28T07:00:00+09:00"))
        self.assertEqual(register_before, (self.root / cross.REGISTER).read_bytes())
        cross.annotate_registered_findings(doc, self.root)
        self.assertEqual(len(doc["monthly_summary"]["quality_finding_refs"]), 2)
        self.assertEqual(set(doc["monthly_summary"]["quality_flags"].values()), {cross.FLAG})
        doc["monthly_summary"].pop("quality_finding_refs")
        doc["monthly_summary"].pop("quality_flags")
        self.assertEqual(doc, before)
        manifest = cross.load_yaml(self.root, self.manifest)
        manifest["files"][0]["sha256"] = "b" * 64
        write_fixture(self.manifest, manifest)
        cross.annotate_registered_findings(doc, self.root)
        self.assertEqual(doc, before)
        self.assertEqual(register_before, (self.root / cross.REGISTER).read_bytes())

    def test_cross_station_does_not_judge_differences(self):
        doc = sample()
        cross.register_findings(self.root, cross.inspect_month(doc, self.source, STAMP))
        write_fixture(self.root / "data/test/2013/02.yaml", doc)
        other = sample()
        other["dataset"]["station_id"] = "other"
        for row in other["observations"]:
            row["values"]["precipitation_mm"] = 0.0
        other.pop("daily_summaries")
        write_fixture(self.root / "data/other/2013/02.yaml", other)
        register = cross.load_register(self.root)
        report = cross.compare_register(self.root, register, STAMP)
        self.assertEqual(len(report["dates"]), 2)
        self.assertEqual(report["dates"][0]["stations"]["other"]["numeric_hourly_sum_mm"], 0)
        self.assertNotIn("error", report["dates"][0]["stations"]["other"])
        self.assertEqual(len(register["findings"]), 2)


if __name__ == "__main__":
    unittest.main()
