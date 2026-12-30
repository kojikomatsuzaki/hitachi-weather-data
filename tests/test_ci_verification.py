"""Offline checks of the CI controller rather than the target's domain tests."""
import sys
import json
import urllib.error
import urllib.request
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, MagicMock

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import ci_verify as ci


class ControllerTests(unittest.TestCase):
    def test_profile_exact_commit(self):
        config = ci.read_yaml(ci.CONFIG)
        profile = config["profiles"]["pr9-juo-io"]
        self.assertEqual(ci.profile_for(config, "pr9-juo-io", profile["target_commit"]), profile)
        with self.assertRaises(RuntimeError):
            ci.profile_for(config, "pr9-juo-io", "0" * 40)
        with self.assertRaises(KeyError):
            ci.profile_for(config, "not-approved", profile["target_commit"])

    def test_v26_multi_station_profile_inventory_and_commit(self):
        config = ci.read_yaml(ci.CONFIG)
        profile = config["profiles"]["v26-backfill-2013-2000"]
        self.assertEqual(ci.profile_for(config, "v26-backfill-2013-2000", profile["target_commit"]), profile)
        targets = ci.profile_targets(profile)
        self.assertEqual(len(targets), 68)
        self.assertEqual({t["station"] for t in targets}, {"hokubu", "motoyama", "seibu", "suwa", "nanbu"})
        self.assertEqual(sum(len(t["elements"]) for t in targets), 117)
        self.assertEqual(sum(t["expected_comparisons"] for t in targets), 3203001)
        self.assertEqual(profile["expected_total_comparisons"], 3203001)
        self.assertEqual(len(ci.profile_regenerate_targets(profile)), 4)
        self.assertEqual(len(set(profile["invariant_files"])), profile["expected_invariant_count"])
        self.assertEqual(len(ci.expected_unit_files(config, profile)), 8)
        self.assertEqual(profile["expected_tests"], 111)
        with self.assertRaises(RuntimeError):
            ci.profile_for(config, "v26-backfill-2013-2000", "f" * 40)

    def test_multi_station_schema_fails_closed(self):
        valid_target = {"station": "seibu", "year": 2000, "elements": ["precipitation"],
                        "expected_comparisons": 100, "expected_mismatches": 0}
        # Both targets and years
        with self.assertRaises(RuntimeError):
            ci.profile_targets({"targets": [valid_target], "years": [{"year": 2000, "elements": ["precipitation"]}]})
        # Top-level station with targets
        with self.assertRaises(RuntimeError):
            ci.profile_targets({"station": "seibu", "targets": [valid_target]})
        # Duplicate (station, year)
        with self.assertRaises(RuntimeError):
            ci.profile_targets({"targets": [valid_target, valid_target]})
        # Unknown element
        with self.assertRaises(RuntimeError):
            ci.profile_targets({"targets": [dict(valid_target, elements=["pressure"])]})
        # Invalid station ID
        with self.assertRaises(RuntimeError):
            ci.profile_targets({"targets": [dict(valid_target, station="../bad")]})
        # Regenerate target not in targets
        with self.assertRaises(RuntimeError):
            ci.profile_regenerate_targets({"targets": [valid_target],
                                           "regenerate_targets": [{"station": "seibu", "year": 2001}]})

    def test_path_refuses_traversal_and_symlinks(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            self.assertEqual(ci.checked_target_path(root, "build/a.xls"), root / "build/a.xls")
            for name in ("../outside", "/tmp/a", ".git/config"):
                with self.subTest(name=name), self.assertRaises(RuntimeError):
                    ci.checked_target_path(root, name)
            (root / "link").symlink_to(root / "inexistent")
            with self.assertRaises(RuntimeError):
                ci.checked_target_path(root, "link")

    def test_url_refuses_before_network(self):
        with patch("ci_verify.urllib.request.build_opener") as opener:
            for url in ("http://tenki.city.hitachi.lg.jp/a.xls", "https://example.org/a.xls",
                        "https://tenki.city.hitachi.lg.jp@example.org/a.xls"):
                with self.subTest(url=url), self.assertRaises(RuntimeError):
                    ci.retrieve(url)
            opener.assert_not_called()

    def test_inventory(self):
        p = ci.read_yaml(ci.CONFIG)["profiles"]["pr9-juo-io"]
        self.assertEqual(len(set(p["invariant_files"])), p["expected_invariant_count"])
        self.assertEqual(sum(y["expected_comparisons"] for y in p["years"]), p["expected_total_comparisons"])

    def test_redirect_rejects_official_host_escape(self):
        request = urllib.request.Request("https://tenki.city.hitachi.lg.jp/a.xls")
        with self.assertRaises(RuntimeError):
            ci.OfficialRedirect().redirect_request(request, None, 302, "Found", {},
                                                   "https://example.org/a.xls")

    def test_download_capacity_bound_and_timeout(self):
        url = "https://tenki.city.hitachi.lg.jp/a.xls"
        response = MagicMock()
        response.geturl.return_value = url
        with patch("ci_verify.LIMIT", 4), patch("ci_verify.urllib.request.build_opener") as build:
            opener = build.return_value
            opener.open.return_value.__enter__.return_value = response
            response.read.return_value = b"1234"
            self.assertEqual(ci.retrieve(url), b"1234")
            opener.open.assert_called_once()
            self.assertEqual(opener.open.call_args.kwargs["timeout"], 60)
            response.read.assert_called_with(5)
            response.read.return_value = b"12345"
            with self.assertRaisesRegex(RuntimeError, "64 MiB"):
                ci.retrieve(url)

    def test_retrieve_retries_transient_503_and_fails_fast_on_404(self):
        url = "https://tenki.city.hitachi.lg.jp/a.xls"
        response = MagicMock()
        response.geturl.return_value = url
        response.read.return_value = b"ok"
        ctx = MagicMock()
        ctx.__enter__.return_value = response

        err_503 = urllib.error.HTTPError(url, 503, "Service Unavailable", {}, None)
        with patch("ci_verify.urllib.request.build_opener") as build, patch("ci_verify.time.sleep") as sleep:
            opener = build.return_value
            opener.open.side_effect = [err_503, err_503, ctx]
            self.assertEqual(ci.retrieve(url), b"ok")
            self.assertEqual(opener.open.call_count, 3)
            self.assertEqual(sleep.call_count, 2)

        err_404 = urllib.error.HTTPError(url, 404, "Not Found", {}, None)
        with patch("ci_verify.urllib.request.build_opener") as build, patch("ci_verify.time.sleep") as sleep:
            opener = build.return_value
            opener.open.side_effect = err_404
            with self.assertRaises(urllib.error.HTTPError):
                ci.retrieve(url)
            self.assertEqual(opener.open.call_count, 1)
            sleep.assert_not_called()

    @staticmethod
    def passing_unit_result(total=45):
        return {"total": total, "passed": total, "failures": 0, "errors": 0, "skipped": 0,
                "expected_failures": 0, "unexpected_successes": 0}

    def test_skips_and_failures_cannot_pass(self):
        config = ci.read_yaml(ci.CONFIG)
        profile = config["profiles"]["pr9-juo-io"]
        ci.validate_unit_result(self.passing_unit_result(), config, profile)
        for category in ("failures", "errors", "skipped", "expected_failures", "unexpected_successes"):
            with self.subTest(category=category), self.assertRaises(RuntimeError):
                ci.validate_unit_result(dict(self.passing_unit_result(), **{category: 1}), config, profile)
        with self.assertRaises(RuntimeError):
            ci.validate_unit_result(dict(self.passing_unit_result(), total=44, passed=44), config, profile)

    def test_comparison_output_must_be_unique_and_complete(self):
        valid = "照合件数: 24063\n不一致: 0\n"
        self.assertEqual(ci.parse_comparison_counts(valid), [24063, 0])
        for invalid in ("", "照合件数: 24063", valid + valid, "照合件数: x\n不一致: 0"):
            with self.subTest(invalid=invalid), self.assertRaises(RuntimeError):
                ci.parse_comparison_counts(invalid)

    def test_dirty_tree_forces_failure(self):
        report = {"status": "PASS"}
        ci.record_worktree(report, "")
        self.assertTrue(report["worktree_clean"])
        ci.record_worktree(report, "?? unexpected.txt")
        self.assertFalse(report["worktree_clean"])
        self.assertEqual(report["status"], "FAIL")

    def test_evidence_directory_outside_checkout(self):
        with tempfile.TemporaryDirectory() as work:
            root = Path(work) / "target"
            root.mkdir()
            with self.assertRaises(RuntimeError):
                ci.checked_evidence_directory(root, root / "logs")
            self.assertEqual(ci.checked_evidence_directory(root, Path(work) / "logs"), Path(work) / "logs")

    def test_manifest_landing_page_rejected_before_fetch_and_mkdir(self):
        profile = {"station": "test", "years": [{"year": 2013, "elements": ["precipitation"]}]}
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            manifest = root / "metadata/sources/test-2013.yaml"
            manifest.parent.mkdir(parents=True)
            manifest.write_text("""source_collection:
  station_id: test
  year: 2013
  landing_page: https://example.org/invalid
files:
  - element: precipitation
    url: https://tenki.city.hitachi.lg.jp/a.xls
    sha256: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
""")
            with patch("ci_verify.retrieve") as retrieve:
                with self.assertRaisesRegex(RuntimeError, "outside official origin"):
                    ci.get_sources(root, profile, {})
                retrieve.assert_not_called()
                self.assertFalse((root / "build").exists())

    def test_multi_station_manifest_prevalidates_all_targets_before_fetch(self):
        profile = {"targets": [
            {"station": "hokubu", "year": 2000, "elements": ["precipitation"]},
            {"station": "seibu", "year": 2000, "elements": ["precipitation"]},
        ]}
        with tempfile.TemporaryDirectory() as work:
            root = Path(work)
            (root / "metadata/sources").mkdir(parents=True)
            (root / "metadata/sources/hokubu-2000.yaml").write_text("""source_collection:
  station_id: hokubu
  year: 2000
  landing_page: https://tenki.city.hitachi.lg.jp/obs/contents/921
files:
  - element: precipitation
    url: https://tenki.city.hitachi.lg.jp/hokubu.xls
    sha256: "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"
""")
            (root / "metadata/sources/seibu-2000.yaml").write_text("""source_collection:
  station_id: seibu
  year: 2000
  landing_page: https://tenki.city.hitachi.lg.jp/obs/contents/921
files:
  - element: precipitation
    url: https://example.org/evil.xls
    sha256: "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"
""")
            with patch("ci_verify.retrieve") as retrieve:
                with self.assertRaisesRegex(RuntimeError, "outside official origin"):
                    ci.get_sources(root, profile, {})
                retrieve.assert_not_called()
                self.assertFalse((root / "build").exists())

    def test_evidence_requires_current_pass_artifact_and_matching_unit_result(self):
        config = ci.read_yaml(ci.CONFIG)
        workflow = ci.CONTROL / ".github/workflows/verification-tests.yml"
        commit = "a" * 40
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            with self.assertRaisesRegex(RuntimeError, "Missing evidence"):
                ci.check_evidence(out, commit, "unit", workflow, config)
            unit = self.passing_unit_result()
            report = {"status": "PASS", "mode": "unit", "worktree_clean": True, "unit": unit,
                      "metadata": {"head": commit, "local_fixtures": False,
                                   "run_id": "123", "run_attempt": "2",
                                   "workflow_sha256": ci.sha256(workflow),
                                   "profile_sha256": ci.sha256(ci.CONFIG),
                                   "controller_sha256": ci.sha256(Path(ci.__file__)),
                             "yaml_loader_sha256": ci.sha256(Path(ci.__file__).with_name("source_yaml.py"))}}
            for name in ("report.md", "unittest.log", "pip-freeze.log", "git-status.log", "git-diff-stat.log"):
                (out / name).write_text("test fixture")
            ci.write_json(out / "unittest.json", unit)
            ci.write_json(out / "report.json", report)
            with patch.dict("os.environ", {"GITHUB_RUN_ID": "123", "GITHUB_RUN_ATTEMPT": "2"}):
                self.assertTrue(ci.check_evidence(out, commit, "unit", workflow, config))
                with self.assertRaises(RuntimeError):
                    ci.check_evidence(out, "b" * 40, "unit", workflow, config)
                with patch.dict("os.environ", {"GITHUB_RUN_ATTEMPT": "3"}):
                    with self.assertRaisesRegex(RuntimeError, "Stale evidence"):
                        ci.check_evidence(out, commit, "unit", workflow, config)
                for status in ("FAIL", "SKIP"):
                    ci.write_json(out / "report.json", dict(report, status=status))
                    with self.assertRaisesRegex(RuntimeError, "did not pass"):
                        ci.check_evidence(out, commit, "unit", workflow, config)
                ci.write_json(out / "report.json", report)
                (out / "unittest.log").unlink()
                with self.assertRaisesRegex(RuntimeError, "Missing evidence"):
                    ci.check_evidence(out, commit, "unit", workflow, config)

    def test_full_evidence_rejects_incomplete_or_inconsistent_replay(self):
        config = ci.read_yaml(ci.CONFIG)
        profile = config["profiles"]["pr9-juo-io"]
        workflow = ci.CONTROL / ".github/workflows/verification-originals.yml"
        commit = profile["target_commit"]
        digest = "a" * 64
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            unit = self.passing_unit_result()
            hashes = dict.fromkeys(profile["invariant_files"], digest)
            report = {
                "status": "PASS", "mode": "full", "worktree_clean": True, "unit": unit,
                "verification_scope": "fixed reviewed target replay; not an independent reimplementation",
                "unit_files": config["unit"]["required_files"] + config["unit"]["additional_files"],
                "metadata": {"head": commit, "base": profile["base_commit"], "merge_base": profile["base_commit"],
                             "local_fixtures": False, "run_id": "123", "run_attempt": "1",
                             "workflow_sha256": ci.sha256(workflow), "profile_sha256": ci.sha256(ci.CONFIG),
                             "controller_sha256": ci.sha256(Path(ci.__file__)),
                             "yaml_loader_sha256": ci.sha256(Path(ci.__file__).with_name("source_yaml.py"))},
                "comparisons": [{"year": y["year"], "actual": [y["expected_comparisons"], 0], "match": True}
                                for y in profile["years"]],
                "sources": [{"path": f"build/ci-sources/{profile['station']}/{y['year']}/{e}.xls",
                             "expected_sha256": digest, "actual_sha256": digest, "match": True}
                            for y in profile["years"] for e in y["elements"]],
                "invariant_files": [{"path": f, "before": digest, "after": digest, "match": True}
                                    for f in profile["invariant_files"]],
                "cross_station_checked_at": profile["cross_station_checked_at"],
                "regression": {"findings": profile["expected_findings"], "dates": profile["expected_dates"]},
            }
            for name in ("report.md", "unittest.log", "pip-freeze.log", "git-status.log", "git-diff-stat.log",
                         "target-diff-stat.log", "cross-station.log", "verify-2013.log", "verify-2014.log",
                         "verify-2025.log", "import-2013.log", "web-2013.log"):
                (out / name).write_text("synthetic test evidence")
            ci.write_json(out / "unittest.json", unit)
            ci.write_json(out / "sha256_before.json", hashes)
            ci.write_json(out / "sha256_after.json", hashes)
            ci.write_json(out / "report.json", report)
            with patch.dict("os.environ", {"GITHUB_RUN_ID": "123", "GITHUB_RUN_ATTEMPT": "1"}):
                self.assertTrue(ci.check_evidence(out, commit, "full", workflow, config, profile))
                for invalid in (dict(report, comparisons=report["comparisons"][:-1]),
                                dict(report, sources=report["sources"][:-1]),
                                dict(report, verification_scope="independent reimplementation"),
                                dict(report, metadata=dict(report["metadata"], local_fixtures=True))):
                    ci.write_json(out / "report.json", invalid)
                    with self.assertRaises(RuntimeError):
                        ci.check_evidence(out, commit, "full", workflow, config, profile)
                ci.write_json(out / "report.json", report)
                ci.write_json(out / "sha256_after.json", dict(hashes, **{next(iter(hashes)): "b" * 64}))
                with self.assertRaisesRegex(RuntimeError, "Incomplete invariant evidence"):
                    ci.check_evidence(out, commit, "full", workflow, config, profile)

    def test_v26_multi_station_full_evidence_contract(self):
        config = ci.read_yaml(ci.CONFIG)
        profile = config["profiles"]["v26-backfill-2013-2000"]
        workflow = ci.CONTROL / ".github/workflows/verification-originals.yml"
        commit = profile["target_commit"]
        digest = "c" * 64
        targets = ci.profile_targets(profile)
        with tempfile.TemporaryDirectory() as temp:
            out = Path(temp)
            unit = self.passing_unit_result(profile["expected_tests"])
            hashes = dict.fromkeys(profile["invariant_files"], digest)
            report = {
                "status": "PASS", "mode": "full", "worktree_clean": True, "unit": unit,
                "verification_scope": "fixed reviewed target replay; not an independent reimplementation",
                "unit_files": ci.expected_unit_files(config, profile),
                "metadata": {"head": commit, "base": profile["base_commit"], "merge_base": profile["base_commit"],
                             "local_fixtures": False, "run_id": "456", "run_attempt": "1",
                             "workflow_sha256": ci.sha256(workflow), "profile_sha256": ci.sha256(ci.CONFIG),
                             "controller_sha256": ci.sha256(Path(ci.__file__)),
                             "yaml_loader_sha256": ci.sha256(Path(ci.__file__).with_name("source_yaml.py"))},
                "comparisons": [{"station": t["station"], "year": t["year"],
                                 "actual": [t["expected_comparisons"], 0], "match": True}
                                for t in targets],
                "sources": [{"path": f"build/ci-sources/{t['station']}/{t['year']}/{e}.xls",
                             "expected_sha256": digest, "actual_sha256": digest, "match": True}
                            for t in targets for e in t["elements"]],
                "invariant_files": [{"path": f, "before": digest, "after": digest, "match": True}
                                    for f in profile["invariant_files"]],
                "cross_station_checked_at": profile["cross_station_checked_at"],
                "regression": {"findings": profile["expected_findings"], "dates": profile["expected_dates"]},
            }
            for name in ("report.md", "unittest.log", "pip-freeze.log", "git-status.log", "git-diff-stat.log",
                         "target-diff-stat.log", "cross-station.log"):
                (out / name).write_text("synthetic v26 evidence")
            for t in targets:
                (out / f"verify-{t['station']}-{t['year']}.log").write_text("verify log")
            for st, yr in ci.profile_regenerate_targets(profile):
                (out / f"import-{st}-{yr}.log").write_text("import log")
                (out / f"web-{st}-{yr}.log").write_text("web log")
            ci.write_json(out / "unittest.json", unit)
            ci.write_json(out / "sha256_before.json", hashes)
            ci.write_json(out / "sha256_after.json", hashes)
            ci.write_json(out / "report.json", report)
            with patch.dict("os.environ", {"GITHUB_RUN_ID": "456", "GITHUB_RUN_ATTEMPT": "1"}):
                self.assertTrue(ci.check_evidence(out, commit, "full", workflow, config, profile))
                # Missing one station-year comparison must fail
                ci.write_json(out / "report.json", dict(report, comparisons=report["comparisons"][:-1]))
                with self.assertRaisesRegex(RuntimeError, "Comparison evidence mismatch"):
                    ci.check_evidence(out, commit, "full", workflow, config, profile)
                # Missing one verify log must fail
                ci.write_json(out / "report.json", report)
                (out / "verify-nanbu-2013.log").unlink()
                with self.assertRaisesRegex(RuntimeError, "Missing evidence"):
                    ci.check_evidence(out, commit, "full", workflow, config, profile)


    def test_regenerate_schema_symmetric_and_non_empty(self):
        config = ci.read_yaml(ci.CONFIG)
        legacy = dict(config["profiles"]["pr9-juo-io"])
        # Legacy profile with regenerate_targets added must fail closed (V26-CI-02)
        with self.assertRaises(RuntimeError):
            ci.profile_regenerate_targets(dict(legacy, regenerate_targets=[{"station": "juo-community-center", "year": 2013}]))
        # Legacy profile with empty regenerate_years must fail closed
        with self.assertRaises(RuntimeError):
            ci.profile_regenerate_targets(dict(legacy, regenerate_years=[]))
        # Multi-station profile with regenerate_years added must fail closed
        multi = dict(config["profiles"]["v26-backfill-2013-2000"])
        with self.assertRaises(RuntimeError):
            ci.profile_regenerate_targets(dict(multi, regenerate_years=[2000]))
        # Multi-station profile with empty regenerate_targets must fail closed
        with self.assertRaises(RuntimeError):
            ci.profile_regenerate_targets(dict(multi, regenerate_targets=[]))

    def test_retrieve_retries_transient_url_and_timeout_errors(self):
        url = "https://tenki.city.hitachi.lg.jp/a.xls"
        response = MagicMock()
        response.geturl.return_value = url
        response.read.return_value = b"recovered"
        ctx = MagicMock()
        ctx.__enter__.return_value = response

        with patch("ci_verify.urllib.request.build_opener") as build, patch("ci_verify.time.sleep") as sleep:
            opener = build.return_value
            opener.open.side_effect = [urllib.error.URLError("temporary reset"), TimeoutError("timed out"), ctx]
            self.assertEqual(ci.retrieve(url), b"recovered")
            self.assertEqual(opener.open.call_count, 3)
            self.assertEqual(sleep.call_count, 2)

        with patch("ci_verify.urllib.request.build_opener") as build, patch("ci_verify.time.sleep") as sleep:
            opener = build.return_value
            opener.open.side_effect = TimeoutError("persistent timeout")
            with self.assertRaises(TimeoutError):
                ci.retrieve(url)
            self.assertEqual(opener.open.call_count, ci.RETRY_ATTEMPTS)
            self.assertEqual(sleep.call_count, ci.RETRY_ATTEMPTS - 1)

    def test_full_suite_and_pages_workflow_contract(self):
        wf_path = ci.CONTROL / ".github/workflows/full-suite-and-pages.yml"
        self.assertTrue(wf_path.is_file())
        raw = wf_path.read_text(encoding="utf-8")
        wf = ci.read_yaml(wf_path)
        self.assertIn("full-suite", wf["jobs"])
        self.assertIn("evidence-gate", wf["jobs"])
        self.assertIn("python -m unittest discover -s tests -v", raw)
        self.assertIn("node --test tests/test_daily_chart_axis.js", raw)
        self.assertIn("python-full-discovery.log", raw)
        self.assertIn("pages-node-test.log", raw)

if __name__ == "__main__":
    unittest.main()
