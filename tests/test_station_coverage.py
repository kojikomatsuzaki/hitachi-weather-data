"""Static coverage must follow accepted metadata without hiding gaps."""
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from scripts.generate_station_coverage import (
    ROOT, complete_years, load_coverage, render_html, render_markdown, replace_region, year_ranges,
)


class StationCoverageTests(unittest.TestCase):
    def test_year_ranges_do_not_bridge_missing_years(self):
        self.assertEqual(year_ranges([2000, 2001, 2003]), "2000–2001年・2003年")

    def test_partial_months_fail_closed(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            year = root / "data/test/2000"
            year.mkdir(parents=True)
            (year / "01.yaml").write_text("example: true\n")
            with self.assertRaisesRegex(ValueError, "Partial"):
                complete_years(root, "test")

    def test_views_match_and_held_years_are_excluded(self):
        rows, latest = load_coverage()
        for row in rows:
            self.assertTrue(set(row.years).isdisjoint({item[0] for item in row.held}))
        markdown = (ROOT / "README.md").read_text()
        html = (ROOT / "docs/index.html").read_text()
        self.assertEqual(replace_region(markdown, render_markdown(rows)), markdown)
        self.assertEqual(replace_region(html, render_html(rows, latest), "        "), html)
        self.assertIn("city-hall-coverage.html", html)

    def test_only_generated_region_is_replaced(self):
        source = "before\n<!-- coverage:begin -->\nold\n<!-- coverage:end -->\nafter\n"
        self.assertEqual(replace_region(source, "new"), source.replace("old", "new"))
        with self.assertRaises(ValueError):
            replace_region("no markers", "new")
