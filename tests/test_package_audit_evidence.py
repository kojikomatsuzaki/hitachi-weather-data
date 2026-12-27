"""Tests for scripts/package_audit_evidence.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import package_audit_evidence as packager


class PackageAuditEvidenceTests(unittest.TestCase):
    def test_forbidden_paths_rejected(self) -> None:
        self.assertTrue(packager.is_forbidden_repo_path("build/source-hokubu-2025/temp.xls"))
        self.assertTrue(packager.is_forbidden_repo_path("data/raw.xls"))
        self.assertTrue(packager.is_forbidden_repo_path("data/raw.xlsx"))
        self.assertTrue(packager.is_forbidden_repo_path(".env"))
        self.assertTrue(packager.is_forbidden_repo_path(".env.local"))
        self.assertTrue(packager.is_forbidden_repo_path("keys/server.pem"))
        self.assertTrue(packager.is_forbidden_repo_path("scripts/__pycache__/foo.pyc"))
        self.assertFalse(packager.is_forbidden_repo_path("data/hokubu/2025/01.yaml"))
        self.assertFalse(packager.is_forbidden_repo_path("scripts/package_audit_evidence.py"))

    def _init_temp_repo(self, root: Path) -> str:
        subprocess.run(["git", "init", "-b", "main"], cwd=root, check=True, capture_output=True)
        subprocess.run(["git", "config", "user.name", "Test User"], cwd=root, check=True)
        subprocess.run(["git", "config", "user.email", "test@example.com"], cwd=root, check=True)
        (root / "README.md").write_text("# Demo\n", encoding="utf-8")
        subprocess.run(["git", "add", "README.md"], cwd=root, check=True)
        subprocess.run(["git", "commit", "-m", "Initial commit"], cwd=root, check=True, capture_output=True)
        return packager.run_git(root, "rev-parse", "HEAD").strip()

    def test_create_packages_produces_github_and_audit_bundles(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            base_sha = self._init_temp_repo(repo)

            (repo / "reports").mkdir()
            (repo / "reports" / "validation-hokubu-2025.md").write_text("# Report\nOK\n", encoding="utf-8")
            (repo / "metadata" / "sources").mkdir(parents=True)
            (repo / "metadata" / "sources" / "hokubu-2025.yaml").write_text("schema_version: 0.2.0\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Add hokubu 2025"], cwd=repo, check=True, capture_output=True)

            log_dir = tmp_path / "logs"
            log_dir.mkdir()
            (log_dir / "01_test.log").write_text("Ran 10 tests\nOK\n", encoding="utf-8")

            out_dir = tmp_path / "out"
            result = packager.create_packages(
                repo_root=repo,
                base_ref=base_sha,
                head_ref="HEAD",
                station_id="hokubu",
                year=2025,
                output_dir=out_dir,
                prefix="hokubu-2025",
                log_dir=log_dir,
            )

            self.assertTrue(result["github_delivery_zip"].is_file())
            self.assertTrue(result["audit_evidence_zip"].is_file())
            self.assertTrue(result["audit_evidence_md"].is_file())

            with zipfile.ZipFile(result["github_delivery_zip"], "r") as gzf:
                names = set(gzf.namelist())
                self.assertIn("README_APPLY.md", names)
                self.assertIn("CHANGED_FILES.txt", names)
                self.assertIn("SHA256SUMS.txt", names)
                self.assertIn("changed-files.zip", names)
                self.assertTrue(any(n.startswith("patches/0001-") and n.endswith(".patch") for n in names))

            md_text = result["audit_evidence_md"].read_text(encoding="utf-8")
            self.assertIn("Ran 10 tests", md_text)
            self.assertIn("reports/validation-hokubu-2025.md", md_text)

    def test_create_packages_rejects_xls_in_commit_range(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            base_sha = self._init_temp_repo(repo)

            (repo / "leak.xls").write_bytes(b"fake xls")
            subprocess.run(["git", "add", "leak.xls"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Accidental xls"], cwd=repo, check=True, capture_output=True)

            with self.assertRaises(ValueError):
                packager.create_packages(
                    repo_root=repo,
                    base_ref=base_sha,
                    head_ref="HEAD",
                    station_id="hokubu",
                    year=2025,
                    output_dir=tmp_path / "out",
                    prefix="hokubu-2025",
                )


if __name__ == "__main__":
    unittest.main()
