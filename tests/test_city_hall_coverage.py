"""The public annual table is a reproducible view of existing source metadata."""

import json
import unittest

from scripts import generate_city_hall_coverage as coverage


class CityHallCoverageTests(unittest.TestCase):
    def test_committed_page_matches_source_metadata(self):
        self.assertEqual(coverage.OUTPUT.read_text(encoding="utf-8"), coverage.render_page())

    def test_historical_source_absences_not_fabricated(self):
        self.assertNotIn("solar_radiation", coverage.read_source_elements(1980))
        self.assertIn("solar_radiation", coverage.read_source_elements(1981))
        self.assertNotIn("dew_point_temperature", coverage.read_source_elements(1982))
        self.assertIn("dew_point_temperature", coverage.read_source_elements(1983))
        self.assertIn("sunshine_duration", coverage.read_source_elements(1976))
        self.assertNotIn("sunshine_duration", coverage.read_source_elements(1977))
        self.assertIn("sunshine_duration", coverage.read_source_elements(1978))

    def test_every_indexed_year_is_linked_and_no_gap_is_marked_collected(self):
        index = json.loads((coverage.ROOT / "docs/data/index.json").read_text(encoding="utf-8"))
        years = {entry["year"] for entry in index}
        html = coverage.render_page()
        for year in range(min(years), max(years) + 1):
            link = f'hitachi-city-hall-{year}.yaml">{year}</a>'
            self.assertEqual(link in html, year in years, year)
        self.assertEqual(html.count('scope="row"'), max(years) - min(years) + 1)


if __name__ == "__main__":
    unittest.main()
