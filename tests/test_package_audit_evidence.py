"""Tests for scripts/package_audit_evidence.py."""

from __future__ import annotations

import io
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
        return packager.run_git_text(root, "rev-parse", "HEAD").strip()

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

            log_file = tmp_path / "01_test.log"
            log_file.write_text("Ran 10 tests\nOK\n", encoding="utf-8")

            out_dir = tmp_path / "out"
            result = packager.create_packages(
                repo_root=repo,
                base_ref=base_sha,
                head_ref="HEAD",
                station_id="hokubu",
                year=2025,
                output_dir=out_dir,
                prefix="hokubu-2025",
                log_files=[log_file],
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
            self.assertIn("[コミット由来]", md_text)
            self.assertIn("[ローカル実行補助ログ（未コミット・明示指定）]", md_text)

    def test_dirty_worktree_is_rejected(self) -> None:
        """AUD-HOKUBU-02: Uncommitted edits in tracked files must stop packaging."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            base_sha = self._init_temp_repo(repo)

            (repo / "notes.txt").write_text("committed\n", encoding="utf-8")
            subprocess.run(["git", "add", "notes.txt"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Add notes"], cwd=repo, check=True, capture_output=True)

            # Mutate tracked file without committing
            (repo / "notes.txt").write_text("uncommitted\n", encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "uncommitted changes"):
                packager.create_packages(
                    repo_root=repo,
                    base_ref=base_sha,
                    head_ref="HEAD",
                    station_id="hokubu",
                    year=2025,
                    output_dir=tmp_path / "out",
                    prefix="hokubu-2025",
                )

    def test_historical_head_reads_exact_commit_blobs_not_worktree(self) -> None:
        """AUD-HOKUBU-02: Specifying an earlier --head must read blobs from that commit, not HEAD/worktree."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            base_sha = self._init_temp_repo(repo)

            (repo / "reports").mkdir()
            (repo / "reports" / "validation-hokubu-2025.md").write_text("v1 committed\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Commit v1"], cwd=repo, check=True, capture_output=True)
            v1_sha = packager.run_git_text(repo, "rev-parse", "HEAD").strip()

            # Second commit overwrites report
            (repo / "reports" / "validation-hokubu-2025.md").write_text("v2 later commit\n", encoding="utf-8")
            subprocess.run(["git", "add", "."], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Commit v2"], cwd=repo, check=True, capture_output=True)

            result = packager.create_packages(
                repo_root=repo,
                base_ref=base_sha,
                head_ref=v1_sha,
                station_id="hokubu",
                year=2025,
                output_dir=tmp_path / "out",
                prefix="hokubu-2025",
            )

            with zipfile.ZipFile(result["github_delivery_zip"], "r") as gzf:
                with zipfile.ZipFile(io.BytesIO(gzf.read("changed-files.zip")), "r") as czf:
                    content = czf.read("reports/validation-hokubu-2025.md").decode("utf-8")
                    self.assertEqual(content, "v1 committed\n")
            md_text = result["audit_evidence_md"].read_text(encoding="utf-8")
            self.assertIn("v1 committed", md_text)
            self.assertNotIn("v2 later commit", md_text)

    def test_intermediate_commit_add_then_delete_forbidden_file_rejected(self) -> None:
        """AUD-HOKUBU-03: Forbidden file added in intermediate commit and deleted in HEAD must be rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            base_sha = self._init_temp_repo(repo)

            (repo / "dummy.xls").write_bytes(b"DUMMY NOT REAL SOURCE")
            subprocess.run(["git", "add", "dummy.xls"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Add dummy xls"], cwd=repo, check=True, capture_output=True)

            (repo / "dummy.xls").unlink()
            (repo / "ok.txt").write_text("clean\n", encoding="utf-8")
            subprocess.run(["git", "add", "-A"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Remove dummy xls"], cwd=repo, check=True, capture_output=True)

            with self.assertRaisesRegex(ValueError, "Forbidden file detected"):
                packager.create_packages(
                    repo_root=repo,
                    base_ref=base_sha,
                    head_ref="HEAD",
                    station_id="hokubu",
                    year=2025,
                    output_dir=tmp_path / "out",
                    prefix="hokubu-2025",
                )

    def test_rename_involving_forbidden_file_rejected(self) -> None:
        """AUD-HOKUBU-03: Renaming a file to or from a forbidden path must be rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            base_sha = self._init_temp_repo(repo)

            (repo / "notes.txt").write_text("payload\n", encoding="utf-8")
            subprocess.run(["git", "add", "notes.txt"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Add notes"], cwd=repo, check=True, capture_output=True)

            subprocess.run(["git", "mv", "notes.txt", "leak.xls"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Rename to xls"], cwd=repo, check=True, capture_output=True)

            with self.assertRaisesRegex(ValueError, "Forbidden file detected"):
                packager.create_packages(
                    repo_root=repo,
                    base_ref=base_sha,
                    head_ref="HEAD",
                    station_id="hokubu",
                    year=2025,
                    output_dir=tmp_path / "out",
                    prefix="hokubu-2025",
                )

    def test_symlink_git_mode_rejected(self) -> None:
        """AUD-HOKUBU-03: Symlinks (git mode 120000) in any commit must be rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            base_sha = self._init_temp_repo(repo)

            (repo / "link.txt").symlink_to("README.md")
            subprocess.run(["git", "add", "link.txt"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Add symlink"], cwd=repo, check=True, capture_output=True)

            with self.assertRaisesRegex(ValueError, "Disallowed git file mode '120000'"):
                packager.create_packages(
                    repo_root=repo,
                    base_ref=base_sha,
                    head_ref="HEAD",
                    station_id="hokubu",
                    year=2025,
                    output_dir=tmp_path / "out",
                    prefix="hokubu-2025",
                )

    def test_log_with_secret_pattern_rejected(self) -> None:
        """AUD-HOKUBU-03: Explicit logs containing secret patterns must be rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            base_sha = self._init_temp_repo(repo)

            (repo / "ok.txt").write_text("ok\n", encoding="utf-8")
            subprocess.run(["git", "add", "ok.txt"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Add ok"], cwd=repo, check=True, capture_output=True)

            bad_log = tmp_path / "leak.log"
            bad_log.write_text("token=ghp_1234567890abcdefghij1234567890\n", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "Potential secret detected"):
                packager.create_packages(
                    repo_root=repo,
                    base_ref=base_sha,
                    head_ref="HEAD",
                    station_id="hokubu",
                    year=2025,
                    output_dir=tmp_path / "out",
                    prefix="hokubu-2025",
                    log_files=[bad_log],
                )


    def test_merge_commit_in_range_is_rejected(self) -> None:
        """PR #12 follow-up: Merge commits in base..head must be safely rejected."""
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            repo = tmp_path / "repo"
            repo.mkdir()
            base_sha = self._init_temp_repo(repo)

            subprocess.run(["git", "checkout", "-b", "side"], cwd=repo, check=True, capture_output=True)
            (repo / "side.txt").write_text("side\n", encoding="utf-8")
            subprocess.run(["git", "add", "side.txt"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Side commit"], cwd=repo, check=True, capture_output=True)

            subprocess.run(["git", "checkout", "main"], cwd=repo, check=True, capture_output=True)
            (repo / "main.txt").write_text("main\n", encoding="utf-8")
            subprocess.run(["git", "add", "main.txt"], cwd=repo, check=True)
            subprocess.run(["git", "commit", "-m", "Main commit"], cwd=repo, check=True, capture_output=True)

            subprocess.run(
                ["git", "merge", "--no-ff", "side", "-m", "Merge side into main"],
                cwd=repo, check=True, capture_output=True,
            )

            with self.assertRaisesRegex(ValueError, "Merge commit"):
                packager.create_packages(
                    repo_root=repo,
                    base_ref=base_sha,
                    head_ref="HEAD",
                    station_id="hokubu",
                    year=2025,
                    output_dir=tmp_path / "out",
                    prefix="hokubu-2025",
                )


    def test_non_ancestor_base_is_rejected(self) -> None:
        """AUD-HOKUBU-BACKFILL-03: base が head の祖先でない分岐履歴は拒否される。"""
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            self._init_temp_repo(repo)
            # 共通親から main に base-only.txt を追加して base 確定
            (repo / "base-only.txt").write_text("only on base\n", encoding="utf-8")
            packager.run_git_text(repo, "add", "base-only.txt")
            packager.run_git_text(repo, "commit", "-m", "Add base-only on main")
            base_sha = packager.run_git_text(repo, "rev-parse", "HEAD").strip()

            # 共通親（base_sha~1）から side に分岐して head-only.txt を追加
            packager.run_git_text(repo, "checkout", "-b", "side", f"{base_sha}~1")
            (repo / "head-only.txt").write_text("only on side\n", encoding="utf-8")
            packager.run_git_text(repo, "add", "head-only.txt")
            packager.run_git_text(repo, "commit", "-m", "Add head-only on side")

            out_dir = Path(tmp) / "out"
            with self.assertRaisesRegex(ValueError, "not an ancestor"):
                packager.create_packages(
                    repo_root=repo,
                    base_ref=base_sha,
                    head_ref="HEAD",
                    station_id="hokubu",
                    year=2024,
                    output_dir=out_dir,
                    prefix="hokubu-diverged",
                )

    def test_multi_year_and_extra_evidence_included_and_forbidden_rejected(self) -> None:
        """複数年一括採録の年次マニフェスト・一括報告・追加証跡が監査ZIPとMarkdownに収録される。"""
        with tempfile.TemporaryDirectory() as tmp:
            repo = Path(tmp) / "repo"
            repo.mkdir()
            base_sha = self._init_temp_repo(repo)

            (repo / "reports").mkdir(parents=True, exist_ok=True)
            (repo / "metadata" / "sources").mkdir(parents=True, exist_ok=True)
            (repo / "reports" / "validation-hokubu-2024-2022.md").write_text("# Batch 2024-2022\n", encoding="utf-8")
            (repo / "reports" / "plan-legacy.md").write_text("# Legacy Plan\n", encoding="utf-8")
            for y in (2024, 2023, 2022):
                (repo / "metadata" / "sources" / f"hokubu-{y}.yaml").write_text(f"year: {y}\n", encoding="utf-8")
            packager.run_git_text(repo, "add", ".")
            packager.run_git_text(repo, "commit", "-m", "Add multi-year evidence")

            out_dir = Path(tmp) / "out"
            outputs = packager.create_packages(
                repo_root=repo,
                base_ref=base_sha,
                head_ref="HEAD",
                station_id="hokubu",
                year=2024,
                output_dir=out_dir,
                prefix="hokubu-batch",
                years=packager.parse_years_spec("2024..2022"),
                extra_evidence_paths=["reports/plan-legacy.md"],
            )
            with zipfile.ZipFile(outputs["audit_evidence_zip"]) as azf:
                names = set(azf.namelist())
                self.assertIn("repo-evidence/reports/validation-hokubu-2024-2022.md", names)
                self.assertIn("repo-evidence/reports/plan-legacy.md", names)
                for y in (2024, 2023, 2022):
                    self.assertIn(f"repo-evidence/metadata/sources/hokubu-{y}.yaml", names)
            md_text = outputs["audit_evidence_md"].read_text(encoding="utf-8")
            self.assertIn("2024〜2022年", md_text)
            self.assertIn("# Batch 2024-2022", md_text)
            self.assertIn("# Legacy Plan", md_text)
            self.assertIn("year: 2022", md_text)

            with self.assertRaisesRegex(ValueError, "Forbidden"):
                packager.create_packages(
                    repo_root=repo,
                    base_ref=base_sha,
                    head_ref="HEAD",
                    station_id="hokubu",
                    year=2024,
                    output_dir=out_dir,
                    prefix="hokubu-bad-extra",
                    extra_evidence_paths=["build/secret.xls"],
                )


if __name__ == "__main__":
    unittest.main()
