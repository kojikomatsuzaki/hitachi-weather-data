"""Guard the archive contract against silent input changes."""
from pathlib import Path
import json
import unittest

from scripts.source_yaml import load_yaml_text
from scripts.validate_data_contracts import validate_document

ROOT = Path(__file__).resolve().parents[1]


class DataContractTests(unittest.TestCase):
    def setUp(self):
        self.contracts = json.loads((ROOT / "config/data-contracts.json").read_text())["contracts"]
        self.elements = load_yaml_text((ROOT / "metadata/elements.yaml").read_text())["elements"]

    def test_duplicate_keys_rejected_even_nested(self):
        for source in ("a: 1\na: 2\n", "outer: {a: 1, a: 2}"):
            with self.subTest(source=source), self.assertRaisesRegex(Exception, "Duplicate YAML key"):
                load_yaml_text(source)

    def test_unsafe_tags_and_implicit_merges_rejected(self):
        for source in ("!!python/object:example {}", "base: &base {x: 1}\nchild: {<<: *base}\n"):
            with self.subTest(source=source), self.assertRaises(Exception):
                load_yaml_text(source)

    def test_preserve_safe_scalar_types(self):
        self.assertEqual(load_yaml_text('date: "2011-06-01"\nnumber: 7.769999980926514\nblank: null\n'),
                         {"date": "2011-06-01", "number": 7.769999980926514, "blank": None})

    def test_monthly_rejects_wrong_date_duplicate_and_boolean(self):
        path = Path("data/motoyama/2011/01.yaml")
        document = load_yaml_text((ROOT / path).read_text())
        self.assertEqual(validate_document(path, document, self.contracts, self.elements), "monthly")
        record = document["observations"][0]
        original_date = record["source_date"]
        record["source_date"] = "2011-02-01"
        with self.assertRaisesRegex(ValueError, "Invalid source date"):
            validate_document(path, document, self.contracts, self.elements)
        record["source_date"] = original_date
        document["observations"].append(record)
        with self.assertRaisesRegex(ValueError, "Duplicate observation"):
            validate_document(path, document, self.contracts, self.elements)
        document["observations"].pop()
        record["values"]["temperature_c"] = True
        with self.assertRaisesRegex(ValueError, "finite number"):
            validate_document(path, document, self.contracts, self.elements)

    def test_manifest_invalid_hash_rejected(self):
        path = Path("metadata/sources/motoyama-2011.yaml")
        document = load_yaml_text((ROOT / path).read_text())
        self.assertEqual(validate_document(path, document, self.contracts, self.elements), "source_manifest")
        document["files"][0]["sha256"] = "invalid"
        with self.assertRaisesRegex(ValueError, "Invalid SHA-256|invalid SHA-256"):
            validate_document(path, document, self.contracts, self.elements)

    def test_legacy_exception_matches_exact_original_position(self):
        path = Path("data/hitachi-city-hall/2006/11.yaml")
        legacy = json.loads((ROOT / "config/legacy-numeric-text.json").read_text())["files"][path.as_posix()]
        document = load_yaml_text((ROOT / path).read_text())
        self.assertEqual(validate_document(path, document, self.contracts, self.elements, legacy), "monthly")
        with self.assertRaisesRegex(ValueError, "finite number"):
            validate_document(path, document, self.contracts, self.elements)
        document["observations"][0]["values"]["temperature_c"] = "****"
        with self.assertRaisesRegex(ValueError, "finite number"):
            validate_document(path, document, self.contracts, self.elements, legacy)
