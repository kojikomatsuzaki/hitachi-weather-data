#!/usr/bin/env python3
"""GitHub反映用パッケージおよび検収・証跡監査用パッケージを生成する再利用可能スクリプト。

GitHubへの直接Pushができない環境でも、独立検収担当（GitHub反映・PR作成・CI確認）
および証跡監査担当へ一貫した形式で成果物を引き渡せるように、以下を自動生成する。

- A. GitHub反映用パッケージ（`<prefix>-github-delivery.zip`）
  - 基準コミットSHA・ローカルコミット一覧
  - `git format-patch` 形式のパッチ群
  - 新規・変更ファイル一式のZIP（`changed-files.zip`）
  - 変更ファイル一覧（`CHANGED_FILES.txt`）および各ファイルのSHA-256（`SHA256SUMS.txt`）
  - パッチ適用手順（`README_APPLY.md`）
- B. 検収・証跡監査用パッケージ（`<prefix>-audit-evidence.zip` および `<prefix>-audit-evidence.md`）
  - コミット由来証跡（検証報告書・出典マニフェスト・観測所メタデータ等）と
    明示指定されたローカル実行ログ（機密点検済み）を区別して集約

設計上の理由:
- AUD-HOKUBU-02対策: パッチ・`changed-files.zip`・`SHA256SUMS.txt`・リポジトリ内証跡は
  すべて作業ツリーではなく同一の確定コミット（`head_sha`）のGitオブジェクトから直接読み取る。
  また作業ツリーがdirtyな状態での誤実行をデフォルトで拒否する。
- AUD-HOKUBU-03対策: 最終差分だけでなく `base..head` の全コミットの差分（追加・削除・
  改名の両側を含む）をNUL区切り（`-z`）で検査し、通常ファイル（`100644`/`100755`）以外の
  Gitモード（シンボリックリンク `120000`、gitlink `160000` 等）および禁止ファイルを拒否する。
- ログは明示指定されたファイルのみを収録し、認証情報・秘密鍵パターンを自動点検する。
"""

from __future__ import annotations

import argparse
import hashlib
import re
import subprocess
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]

# 再配布禁止の原資料、ビルド一時領域、認証情報等の混入を防ぐ拒否ルール。
FORBIDDEN_SUFFIXES = (".xls", ".xlsx", ".xlsm", ".pem", ".key", ".p12", ".pfx", ".jks", ".kdbx")
FORBIDDEN_PATH_PARTS = ("build", ".git", "__pycache__", ".venv", "venv")
FORBIDDEN_BASENAMES = (".env", ".netrc", "id_rsa", "id_ed25519", "id_ecdsa", "credentials.json")
ALLOWED_GIT_MODES = frozenset({"000000", "100644", "100755"})

# 明示指定されたローカルログへ機密情報が混入していないか点検するためのパターン。
SECRET_PATTERNS = (
    re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"(?i)\bAuthorization\s*:\s*Bearer\s+\S+"),
    re.compile(r"\bAKIA[0-9A-Z]{16}\b"),
)


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    return sha256_bytes(path.read_bytes())


def is_forbidden_repo_path(rel_path: str) -> bool:
    """原Excel・一時領域・認証情報に該当するリポジトリ相対パスを拒否する。"""
    p = Path(rel_path)
    lower_name = p.name.lower()
    if lower_name in FORBIDDEN_BASENAMES or lower_name.startswith(".env."):
        return True
    if p.suffix.lower() in FORBIDDEN_SUFFIXES:
        return True
    if any(part in FORBIDDEN_PATH_PARTS for part in p.parts):
        return True
    return False


def scan_text_for_secrets(text: str, label: str) -> None:
    """ローカルログ等に機密パターンが含まれる場合は即座に停止する。"""
    for pattern in SECRET_PATTERNS:
        if pattern.search(text):
            raise ValueError(f"Potential secret detected in log '{label}'; refusing to package")


def run_git_text(repo_root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def run_git_bytes(repo_root: Path, *args: str) -> bytes:
    result = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        check=True,
    )
    return result.stdout


def ensure_clean_worktree(repo_root: Path) -> None:
    """作業ツリーに未コミット変更（tracked変更・ステージ済み変更）があれば拒否する。"""
    status = run_git_text(repo_root, "status", "--porcelain", "--untracked-files=no")
    if status.strip():
        raise ValueError(
            "Working tree has uncommitted changes; commit or clean changes before packaging:\n"
            + status.strip()
        )


def git_read_blob(repo_root: Path, commit_sha: str, rel_path: str) -> bytes | None:
    """確定コミットのGitオブジェクトからファイル内容を直接読み取る（作業ツリーは参照しない）。"""
    result = subprocess.run(
        ["git", "cat-file", "-p", f"{commit_sha}:{rel_path}"],
        cwd=repo_root,
        capture_output=True,
    )
    if result.returncode != 0:
        return None
    return result.stdout


def _parse_raw_diff_z(raw_bytes: bytes) -> list[dict]:
    """`git diff --raw -M -C -z` / `git diff-tree --raw -M -C -z` の出力を厳格に解析する。"""
    if not raw_bytes:
        return []
    tokens = raw_bytes.split(b"\x00")
    entries: list[dict] = []
    idx = 0
    while idx < len(tokens):
        header = tokens[idx].decode("utf-8", errors="surrogateescape")
        idx += 1
        if not header:
            continue
        if not header.startswith(":"):
            raise ValueError(f"Unexpected git raw diff header: {header!r}")
        parts = header[1:].split()
        if len(parts) != 5:
            raise ValueError(f"Malformed git raw diff metadata: {header!r}")
        old_mode, new_mode, old_blob, new_blob, status = parts
        status_code = status[0]
        if status_code in ("R", "C"):
            if idx + 1 >= len(tokens):
                raise ValueError("Truncated rename/copy entry in git diff -z output")
            old_path = tokens[idx].decode("utf-8", errors="surrogateescape")
            new_path = tokens[idx + 1].decode("utf-8", errors="surrogateescape")
            idx += 2
            entries.append(
                {
                    "old_mode": old_mode,
                    "new_mode": new_mode,
                    "old_blob": old_blob,
                    "new_blob": new_blob,
                    "status": status,
                    "old_path": old_path,
                    "new_path": new_path,
                }
            )
        else:
            if idx >= len(tokens):
                raise ValueError("Truncated path entry in git diff -z output")
            path = tokens[idx].decode("utf-8", errors="surrogateescape")
            idx += 1
            entries.append(
                {
                    "old_mode": old_mode,
                    "new_mode": new_mode,
                    "old_blob": old_blob,
                    "new_blob": new_blob,
                    "status": status,
                    "old_path": path,
                    "new_path": path,
                }
            )
    return entries


def _validate_diff_entries(entries: list[dict], context_label: str) -> None:
    """すべての差分エントリに対し、許可モード（通常ファイル）と禁止パスを検査する。"""
    for entry in entries:
        for mode_label in ("old_mode", "new_mode"):
            mode = entry[mode_label]
            if mode not in ALLOWED_GIT_MODES:
                raise ValueError(
                    f"Disallowed git file mode {mode!r} in {context_label} "
                    f"for {entry['new_path']!r} (only regular files are allowed)"
                )
        for path_label in ("old_path", "new_path"):
            path = entry[path_label]
            if is_forbidden_repo_path(path):
                raise ValueError(
                    f"Forbidden file detected in {context_label}: {path!r}"
                )


def collect_commit_range(
    repo_root: Path,
    base_ref: str,
    head_ref: str = "HEAD",
    *,
    require_clean_worktree: bool = True,
) -> dict:
    """基準コミットから対象コミットまでの全コミット差分を検査し、最終変更一覧を返す。"""
    if require_clean_worktree:
        ensure_clean_worktree(repo_root)

    base_sha = run_git_text(repo_root, "rev-parse", "--verify", f"{base_ref}^{{commit}}").strip()
    head_sha = run_git_text(repo_root, "rev-parse", "--verify", f"{head_ref}^{{commit}}").strip()
    branch_name = run_git_text(repo_root, "rev-parse", "--abbrev-ref", head_ref).strip()

    # AUD-HOKUBU-BACKFILL-03: base が head の祖先でない分岐履歴では git diff と
    # git format-patch の内容が一致しないため、祖先関係を厳格に検証して拒否する。
    ancestor_check = subprocess.run(
        ["git", "merge-base", "--is-ancestor", base_sha, head_sha],
        cwd=repo_root,
        capture_output=True,
    )
    if ancestor_check.returncode != 0:
        raise ValueError(
            f"Base commit {base_sha[:7]} is not an ancestor of {head_sha[:7]}; "
            "diverged history cannot be packaged consistently with format-patch"
        )

    log_lines = [
        line
        for line in run_git_text(
            repo_root, "log", "--reverse", "--format=%H\t%h\t%s", f"{base_sha}..{head_sha}"
        ).splitlines()
        if line.strip()
    ]
    commits = []
    for line in log_lines:
        full_sha, short_sha, subject = line.split("\t", 2)
        commits.append({"sha": full_sha, "short_sha": short_sha, "subject": subject})

    if not commits:
        raise ValueError(f"No commits found in range {base_ref}..{head_ref}")

    # PR #12 独立再検収申し送り対応: マージコミットを含む履歴では git format-patch が
    # マージ差分を欠落させるため、線形履歴のみ許容しマージコミットを安全に拒否する。
    merge_commits = [
        line.strip()
        for line in run_git_text(
            repo_root, "rev-list", "--merges", f"{base_sha}..{head_sha}"
        ).splitlines()
        if line.strip()
    ]
    if merge_commits:
        short_merges = ", ".join(sha[:7] for sha in merge_commits)
        raise ValueError(
            f"Merge commit(s) detected in range {base_sha[:7]}..{head_sha[:7]} "
            f"({short_merges}); linear history is required for format-patch packaging"
        )

    # AUD-HOKUBU-03: 範囲内の全コミットを個別に検査（中間追加→削除・改名・シンボリックリンク等を検出）
    for commit in commits:
        per_commit_raw = run_git_bytes(
            repo_root,
            "diff-tree",
            "--no-commit-id",
            "-r",
            "--raw",
            "-M",
            "-C",
            "-z",
            "--root",
            commit["sha"],
        )
        per_commit_entries = _parse_raw_diff_z(per_commit_raw)
        _validate_diff_entries(per_commit_entries, f"commit {commit['short_sha']}")

    # 最終差分（base_sha..head_sha）も同様にNUL区切りで厳格解析・検査
    final_raw = run_git_bytes(
        repo_root, "diff", "--raw", "-M", "-C", "-z", f"{base_sha}..{head_sha}"
    )
    final_entries = _parse_raw_diff_z(final_raw)
    _validate_diff_entries(final_entries, f"range {base_sha[:7]}..{head_sha[:7]}")

    changed_files: list[tuple[str, str]] = [
        (entry["status"], entry["new_path"]) for entry in final_entries
    ]

    return {
        "base_sha": base_sha,
        "head_sha": head_sha,
        "branch": branch_name,
        "commits": commits,
        "changed_files": changed_files,
        "commit_stat": run_git_text(repo_root, "log", "--reverse", "--stat", f"{base_sha}..{head_sha}"),
    }


def build_readme_apply(info: dict, patch_names: list[str]) -> str:
    commit_rows = "\n".join(
        f"- `{c['short_sha']}` (`{c['sha']}`): {c['subject']}" for c in info["commits"]
    )
    patch_list = "\n".join(f"  - `patches/{name}`" for name in patch_names)
    return f"""# GitHub反映・パッチ適用手順

- 基準 `main` コミットSHA: `{info['base_sha']}`
- ローカルブランチ名: `{info['branch']}`
- 対象確定コミットSHA: `{info['head_sha']}`

## 含まれるローカルコミット（適用順）

{commit_rows}

## パッチ一覧

{patch_list}

## 適用手順（`git am` 推奨）

```bash
git fetch origin
git checkout -b {info['branch']} {info['base_sha']}
git am patches/*.patch
```

適用後、以下を確認してください。

1. `git log --oneline {info['base_sha']}..HEAD` で上記コミット群が順に反映されていること。
2. `sha256sum -c SHA256SUMS.txt` で全変更ファイルのSHA-256が一致すること。
3. `python3 -m unittest discover -s tests -v` が全件合格すること。
4. GitHubへPush・PR作成後、GitHub Actions（`verification-tests.yml` / `verification-originals.yml`）の通過を確認すること。

※本パッケージの `changed-files.zip`・`SHA256SUMS.txt`・パッチはすべて同一の確定コミット（`{info['head_sha']}`）のGitオブジェクトから生成しており、作業ツリーの未コミット変更・原Excel（`.xls`）・`build/`・シンボリックリンク・認証情報は含まれていません。
"""


def parse_years_spec(spec: str) -> list[int]:
    """年指定（例: '2024..2014' または '2024,2023,2022'）を年リストへ展開する。"""
    spec = spec.strip()
    if ".." in spec:
        parts = spec.split("..", 1)
        start_y, end_y = int(parts[0].strip()), int(parts[1].strip())
        step = -1 if start_y >= end_y else 1
        return list(range(start_y, end_y + step, step))
    return [int(tok.strip()) for tok in spec.split(",") if tok.strip()]


def _resolve_repo_evidence_specs(
    station_id: str,
    year: int,
    years: list[int] | None = None,
    extra_evidence_paths: list[str] | None = None,
) -> list[tuple[str, str, str]]:
    """監査ZIPおよび集約Markdownに収録するコミット由来証跡の定義リストを返す。"""
    target_years = list(dict.fromkeys(years)) if years else [year]
    specs: list[tuple[str, str, str]] = []
    seen_paths: set[str] = set()

    def add(title: str, rel_path: str, lang: str) -> None:
        if rel_path in seen_paths:
            return
        if is_forbidden_repo_path(rel_path):
            raise ValueError(f"Forbidden extra evidence path: {rel_path!r}")
        seen_paths.add(rel_path)
        specs.append((title, rel_path, lang))

    if len(target_years) > 1:
        hi, lo = max(target_years), min(target_years)
        add(
            f"一括採録検証報告書 (`reports/validation-{station_id}-{hi}-{lo}.md`)",
            f"reports/validation-{station_id}-{hi}-{lo}.md",
            "markdown",
        )
    add(
        f"検証報告書 (`reports/validation-{station_id}-{year}.md`)",
        f"reports/validation-{station_id}-{year}.md",
        "markdown",
    )
    for y in target_years:
        add(
            f"出典マニフェスト (`metadata/sources/{station_id}-{y}.yaml`)",
            f"metadata/sources/{station_id}-{y}.yaml",
            "yaml",
        )
    add(
        f"観測所メタデータ (`metadata/stations/{station_id}.yaml`)",
        f"metadata/stations/{station_id}.yaml",
        "yaml",
    )
    add(
        "観測所間横断照合報告 (`reports/cross-station-validation.md`)",
        "reports/cross-station-validation.md",
        "markdown",
    )
    for rel in extra_evidence_paths or []:
        rel_norm = rel.strip().lstrip("/")
        if not rel_norm:
            continue
        suffix = Path(rel_norm).suffix.lower()
        lang = "markdown" if suffix == ".md" else ("yaml" if suffix in (".yaml", ".yml") else "text")
        add(f"追加証跡 (`{rel_norm}`)", rel_norm, lang)
    return specs


def build_consolidated_markdown(
    repo_root: Path,
    info: dict,
    station_id: str,
    year: int,
    sha_lines: list[str],
    verified_logs: list[tuple[str, str]],
    *,
    years: list[int] | None = None,
    extra_evidence_paths: list[str] | None = None,
) -> str:
    generated_at = datetime.now(ZoneInfo("Asia/Tokyo")).isoformat(timespec="seconds")
    target_years = list(dict.fromkeys(years)) if years else [year]
    period_label = f"{max(target_years)}〜{min(target_years)}年" if len(target_years) > 1 else f"{year}年"
    sections: list[str] = []
    sections.append(
        f"""# 検収・証跡監査用 集約ドキュメント（{station_id} / {period_label}）

- 生成日時（JST）: `{generated_at}`
- 基準 `main` コミットSHA: `{info['base_sha']}`
- 対象確定コミットSHA: `{info['head_sha']}`
- ローカルブランチ: `{info['branch']}`

> **証跡区分について**: 本ドキュメントでは、確定コミット `{info['head_sha']}` のGitオブジェクトから直接抽出した「コミット由来証跡」と、ローカル実行環境で採取し明示指定・機密点検のうえ添付した「ローカル実行補助ログ（未コミット）」を明確に区別しています。

## 1. コミット構成

"""
        + "\n".join(
            f"- `{c['short_sha']}` (`{c['sha']}`): {c['subject']}" for c in info["commits"]
        )
    )

    # コミット由来証跡（確定コミットのGit blobから直接取得）
    repo_docs = _resolve_repo_evidence_specs(
        station_id,
        year,
        years=years,
        extra_evidence_paths=extra_evidence_paths,
    )
    section_num = 2
    for title, rel_path, lang in repo_docs:
        blob = git_read_blob(repo_root, info["head_sha"], rel_path)
        if blob is not None:
            content = blob.decode("utf-8").strip()
            if lang == "markdown":
                sections.append(f"## {section_num}. [コミット由来] {title}\n\n{content}")
            else:
                sections.append(f"## {section_num}. [コミット由来] {title}\n\n```{lang}\n{content}\n```")
            section_num += 1

    # ローカル実行補助ログ（明示指定・機密点検済み）
    if verified_logs:
        log_blocks = [f"## {section_num}. [ローカル実行補助ログ（未コミット・明示指定）]"]
        for log_name, text in verified_logs:
            log_blocks.append(f"### `{log_name}`\n\n```text\n{text.strip()}\n```")
        sections.append("\n\n".join(log_blocks))
        section_num += 1

    sections.append(
        f"## {section_num}. [コミット由来] 変更ファイル一覧・SHA-256（コミット `{info['head_sha'][:7]}` 時点）\n\n```text\n"
        + "\n".join(sha_lines)
        + "\n```"
    )
    return "\n\n".join(sections) + "\n"


def _load_explicit_logs(log_files: list[Path] | None) -> list[tuple[str, str]]:
    """明示指定されたローカルログのみを読み込み、機密パターン点検を行う。"""
    if not log_files:
        return []
    seen_names: set[str] = set()
    loaded: list[tuple[str, str]] = []
    for log_path in log_files:
        resolved = log_path.resolve()
        if not resolved.is_file():
            raise FileNotFoundError(f"Explicit log file not found: {log_path}")
        if is_forbidden_repo_path(resolved.name):
            raise ValueError(f"Forbidden log file name: {resolved.name}")
        if resolved.name in seen_names:
            raise ValueError(f"Duplicate log filename specified: {resolved.name}")
        seen_names.add(resolved.name)
        text = resolved.read_text(encoding="utf-8", errors="replace")
        scan_text_for_secrets(text, resolved.name)
        loaded.append((resolved.name, text))
    return loaded


def create_packages(
    repo_root: Path,
    base_ref: str,
    head_ref: str,
    station_id: str,
    year: int,
    output_dir: Path,
    prefix: str,
    log_files: list[Path] | None = None,
    *,
    years: list[int] | None = None,
    extra_evidence_paths: list[str] | None = None,
    require_clean_worktree: bool = True,
) -> dict[str, Path]:
    """Package A（GitHub反映用ZIP）とPackage B（監査証跡ZIP＋集約Markdown）を生成する。"""
    output_dir.mkdir(parents=True, exist_ok=True)
    info = collect_commit_range(
        repo_root, base_ref, head_ref, require_clean_worktree=require_clean_worktree
    )
    verified_logs = _load_explicit_logs(log_files)

    changed_list_lines = [f"{status}\t{rel}" for status, rel in info["changed_files"]]
    sha_lines: list[str] = []
    blob_entries: list[tuple[str, bytes]] = []
    for status, rel in info["changed_files"]:
        if status.startswith("D"):
            continue
        blob = git_read_blob(repo_root, info["head_sha"], rel)
        if blob is None:
            raise FileNotFoundError(f"Changed file missing in commit {info['head_sha']}: {rel}")
        sha_lines.append(f"{sha256_bytes(blob)}  {rel}")
        blob_entries.append((rel, blob))

    github_zip_path = output_dir / f"{prefix}-github-delivery.zip"
    audit_zip_path = output_dir / f"{prefix}-audit-evidence.zip"
    audit_md_path = output_dir / f"{prefix}-audit-evidence.md"

    with tempfile.TemporaryDirectory() as tmp:
        tmp_dir = Path(tmp)
        patches_dir = tmp_dir / "patches"
        patches_dir.mkdir()
        subprocess.run(
            ["git", "format-patch", "-o", str(patches_dir), f"{info['base_sha']}..{info['head_sha']}"],
            cwd=repo_root,
            check=True,
            capture_output=True,
            text=True,
        )
        patch_files = sorted(patches_dir.glob("*.patch"))
        patch_names = [p.name for p in patch_files]

        # 新規・変更ファイル一式のZIP（確定コミットのGit blobから直接生成）
        changed_files_zip = tmp_dir / "changed-files.zip"
        with zipfile.ZipFile(changed_files_zip, "w", compression=zipfile.ZIP_DEFLATED) as czf:
            for rel, blob in blob_entries:
                czf.writestr(rel, blob)

        readme_apply = build_readme_apply(info, patch_names)

        # Package A: GitHub反映用ZIP
        with zipfile.ZipFile(github_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as gzf:
            gzf.writestr("README_APPLY.md", readme_apply)
            gzf.writestr("COMMITS.txt", info["commit_stat"])
            gzf.writestr("CHANGED_FILES.txt", "\n".join(changed_list_lines) + "\n")
            gzf.writestr("SHA256SUMS.txt", "\n".join(sha_lines) + "\n")
            for pf in patch_files:
                gzf.write(pf, arcname=f"patches/{pf.name}")
            gzf.write(changed_files_zip, arcname="changed-files.zip")

    # 集約Markdown（単体出力＋監査ZIP内へも同梱）
    # 明示指定の追加証跡パスは事前に禁止パス・存在チェックを行う
    for rel in extra_evidence_paths or []:
        rel_norm = rel.strip().lstrip("/")
        if is_forbidden_repo_path(rel_norm):
            raise ValueError(f"Forbidden extra evidence path: {rel_norm!r}")
        if git_read_blob(repo_root, info["head_sha"], rel_norm) is None:
            raise FileNotFoundError(f"Extra evidence path missing in commit {info['head_sha']}: {rel_norm}")

    consolidated_md = build_consolidated_markdown(
        repo_root=repo_root,
        info=info,
        station_id=station_id,
        year=year,
        sha_lines=sha_lines,
        verified_logs=verified_logs,
        years=years,
        extra_evidence_paths=extra_evidence_paths,
    )
    audit_md_path.write_text(consolidated_md, encoding="utf-8")

    # Package B: 検収・証跡監査用ZIP
    with zipfile.ZipFile(audit_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as azf:
        azf.writestr(audit_md_path.name, consolidated_md)
        azf.writestr("COMMITS.txt", info["commit_stat"])
        azf.writestr("CHANGED_FILES.txt", "\n".join(changed_list_lines) + "\n")
        azf.writestr("SHA256SUMS.txt", "\n".join(sha_lines) + "\n")

        evidence_repo_paths = list(
            dict.fromkeys(
                [
                    *[
                        rel
                        for _, rel, _ in _resolve_repo_evidence_specs(
                            station_id,
                            year,
                            years=years,
                            extra_evidence_paths=extra_evidence_paths,
                        )
                    ],
                    "metadata/collection-status.yaml",
                    "reports/cross-station-validation.yaml",
                ]
            )
        )
        for rel in evidence_repo_paths:
            blob = git_read_blob(repo_root, info["head_sha"], rel)
            if blob is not None:
                azf.writestr(f"repo-evidence/{rel}", blob)

        for log_name, text in verified_logs:
            azf.writestr(f"local-logs/{log_name}", text.encode("utf-8"))

    return {
        "github_delivery_zip": github_zip_path,
        "audit_evidence_zip": audit_zip_path,
        "audit_evidence_md": audit_md_path,
    }


def parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="GitHub反映用パッケージおよび検収・証跡監査用パッケージを生成する。"
    )
    parser.add_argument("--base", required=True, help="基準コミットSHAまたはブランチ名")
    parser.add_argument("--head", default="HEAD", help="対象コミットSHAまたはブランチ名（既定: HEAD）")
    parser.add_argument("--station", required=True, help="観測所ID（例: hokubu）")
    parser.add_argument("--year", type=int, required=True, help="対象年（例: 2025）")
    parser.add_argument("--output-dir", type=Path, required=True, help="成果物出力先ディレクトリ")
    parser.add_argument("--prefix", help="出力ファイル名の接頭辞（既定: <station>-<year>）")
    parser.add_argument(
        "--years",
        help="複数年一括採録の対象年範囲（例: 2024..2014 または 2024,2023）。指定時は全対象年のマニフェストと一括検証報告書を主要証跡に含める",
    )
    parser.add_argument(
        "--extra-evidence",
        action="append",
        dest="extra_evidence",
        default=[],
        help="確定コミットから監査ZIPおよび集約Markdownへ追加収録するリポジトリ相対パス（複数指定可）",
    )
    parser.add_argument(
        "--log",
        action="append",
        dest="logs",
        type=Path,
        default=[],
        help="監査証跡へ明示的に添付するローカル実行ログファイル（複数指定可）",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_arguments()
    prefix = args.prefix or f"{args.station}-{args.year}"
    years_list = parse_years_spec(args.years) if args.years else None
    outputs = create_packages(
        repo_root=REPOSITORY_ROOT,
        base_ref=args.base,
        head_ref=args.head,
        station_id=args.station,
        year=args.year,
        output_dir=args.output_dir,
        prefix=prefix,
        log_files=args.logs,
        years=years_list,
        extra_evidence_paths=args.extra_evidence,
    )
    for label, path in outputs.items():
        print(f"{label}: {path} ({path.stat().st_size} bytes, sha256={sha256_file(path)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
