"""Offline regression tests for source-format inventory and derived metadata."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest
from unittest.mock import patch
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import audit_source_formats as audit


class SourceFormatTests(unittest.TestCase):
    def test_numeric_compatibility_is_not_storage_type(self):
        self.assertTrue(audit.float32_compatible(7.769999980926514))
        self.assertFalse(audit.float32_compatible(7.77))
        self.assertFalse(audit.float32_compatible(float("inf")))

    def test_fixed_decimal_formats_are_narrowly_supported(self):
        for code, digits in [("0", 0), ("0.0", 1), ("0.00", 2), ("0.000", 3)]:
            self.assertEqual(audit.fixed_digits(code), digits)
        for code in ("General", "0%", "hh:mm", "#,##0.0", "0.0;[Red]-0.0", "0.000000000"):
            self.assertIsNone(audit.fixed_digits(code))

    def test_ranges_do_not_bridge_missing_cells(self):
        self.assertEqual(audit.contiguous_ranges([1, 0, 3, 3, 4, 7]), [[0, 1], [3, 4], [7, 7]])

    def test_source_hash_rejects_inconsistent_bytes(self):
        with self.assertRaises(ValueError):
            audit.require_hash(b"changed", audit.digest(b"original"))

    def test_supplemental_hash_is_bound_to_container_and_member(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            ledger = root / "metadata/source-format-acceptance.yaml"
            ledger.parent.mkdir()
            ledger.write_text(
                "source_format_audit:\n  supplemental_member_hashes:\n"
                "    - container_sha256: container\n"
                "      archive_member: source.xls\n"
                "      workbook_sha256: digest\n",
                encoding="utf-8",
            )
            self.assertEqual(audit.supplemental_member_hash(root, "container", "source.xls"), "digest")
            self.assertIsNone(audit.supplemental_member_hash(root, "different", "source.xls"))
            self.assertIsNone(audit.supplemental_member_hash(root, "container", "different.xls"))

    def test_hourly_mapping_refuses_a_single_mismatch(self):
        class Sheet:
            name = "6月"
            def cell(self, row, column):
                return SimpleNamespace(ctype=audit.xlrd.XL_CELL_NUMBER, value=7.25)
        observations = [
            {"source_date": f"2011-06-{day:02}", "source_hour": hour,
             "values": {"temperature_c": 7.25}}
            for day in range(1, 31) for hour in range(1, 25)
        ]
        with patch.object(audit, "hourly_layout", return_value=(Sheet(), 2)), patch.object(audit, "number_format", return_value="0.0"):
            result = audit.hourly_formats(object(), 2011, 6, "temperature_c", observations)
            self.assertEqual(result["numeric_cells"], 720)
            self.assertEqual(result["groups"][0]["ranges"], [[0, 719]])
            observations[2]["values"]["temperature_c"] = 7.5
            rejected = audit.hourly_formats(object(), 2011, 6, "temperature_c", observations)
            self.assertEqual(rejected, {"status": "value_mismatch", "cell": "D3"})

    def test_partial_failed_audit_cannot_publish_formats(self):
        self.assertIsNone(audit.display_document({"workbooks": [{"status": "failed"}]}))

    def test_reviewed_metadata_generates_exact_published_sidecars(self):
        target = ROOT / "docs/data/source-display-formats"
        expected = audit.expected_web_documents(ROOT)
        self.assertTrue(expected)
        self.assertEqual({p.relative_to(target).as_posix() for p in target.rglob("*.json")}, set(expected))
        for relative, content in expected.items():
            self.assertEqual((target / relative).read_text(encoding="utf-8"), content)

    def test_pilot_preserves_exception_and_audits_both_originals(self):
        doc = audit.read_yaml(ROOT / "metadata/source-formats/motoyama/2011.yaml")
        self.assertEqual([w["status"] for w in doc["workbooks"]], ["inspected", "inspected"])
        mapping = doc["hourly_display"]["6"]["temperature_c"]
        self.assertEqual(mapping["numeric_cells"], 720)
        self.assertEqual(mapping["first_day_cell"], "A3")
        groups = mapping["groups"]
        self.assertEqual([g["number_format"] for g in groups], ["0.0"])
        positions = {i for start, end in groups[0]["ranges"] for i in range(start, end + 1)}
        self.assertIn(0, positions)  # B3
        self.assertNotIn(41, positions)  # S4: General, no forced rounding
        self.assertEqual(len(positions), 719)
        self.assertEqual(doc["hourly_display"]["6"]["precipitation_mm"]["groups"], [])


if __name__ == "__main__":
    unittest.main()
