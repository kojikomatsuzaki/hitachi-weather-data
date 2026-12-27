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
  - 検証報告書、原資料出典マニフェスト、観測所メタデータ、各種生ログをZIPと単一Markdownの両形式で集約

設計上の理由:
- 原Excel（`.xls` / `.xlsx`）、`build/` 配下、認証情報・一時ファイルの混入をコードレベルで
  禁止し、再配布禁止・機密保護の原則を自動担保する。
- `git diff --name-status <base>..HEAD` を基準にすることで、作業ツリー上の未追跡一時ファイル
  ではなく、コミット済みかつ再現可能な状態のみをパッケージ化する。
"""

from __future__ import annotations

import argparse
import hashlib
import subprocess
import tempfile
import zipfile
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

REPOSITORY_ROOT = Path(__file__).resolve().parents[1]

# 再配布禁止の原資料、ビルド一時領域、認証情報等の混入を防ぐ拒否ルール。
FORBIDDEN_SUFFIXES = (".xls", ".xlsx", ".xlsm", ".pem", ".key", ".p12")
FORBIDDEN_PATH_PARTS = ("build", ".git", "__pycache__", ".venv", "venv")
FORBIDDEN_BASENAMES = (".env", ".netrc", "id_rsa", "id_ed25519")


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


def run_git(repo_root: Path, *args: str) -> str:
    result = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        capture_output=True,
        text=True,
        check=True,
    )
    return result.stdout


def collect_commit_range(repo_root: Path, base_ref: str, head_ref: str = "HEAD") -> dict:
    """基準コミットからHEADまでのコミット一覧と変更ファイル一覧を取得する。"""
    base_sha = run_git(repo_root, "rev-parse", base_ref).strip()
    head_sha = run_git(repo_root, "rev-parse", head_ref).strip()
    branch_name = run_git(repo_root, "rev-parse", "--abbrev-ref", head_ref).strip()

    log_lines = [
        line
        for line in run_git(
            repo_root, "log", "--reverse", "--format=%H\t%h\t%s", f"{base_sha}..{head_sha}"
        ).splitlines()
        if line.strip()
    ]
    commits = []
    for line in log_lines:
        full_sha, short_sha, subject = line.split("\t", 2)
        commits.append({"sha": full_sha, "short_sha": short_sha, "subject": subject})

    diff_lines = [
        line
        for line in run_git(
            repo_root, "diff", "--name-status", f"{base_sha}..{head_sha}"
        ).splitlines()
        if line.strip()
    ]
    changed_files: list[tuple[str, str]] = []
    for line in diff_lines:
        parts = line.split("\t")
        status = parts[0]
        rel_path = parts[-1]
        if is_forbidden_repo_path(rel_path):
            raise ValueError(f"Forbidden file detected in commit range: {rel_path}")
        changed_files.append((status, rel_path))

    return {
        "base_sha": base_sha,
        "head_sha": head_sha,
        "branch": branch_name,
        "commits": commits,
        "changed_files": changed_files,
        "commit_stat": run_git(repo_root, "log", "--reverse", "--stat", f"{base_sha}..{head_sha}"),
    }


def build_readme_apply(info: dict, patch_names: list[str]) -> str:
    commit_rows = "\n".join(
        f"- `{c['short_sha']}` (`{c['sha']}`): {c['subject']}" for c in info["commits"]
    )
    patch_list = "\n".join(f"  - `patches/{name}`" for name in patch_names)
    return f"""# GitHub反映・パッチ適用手順

- 基準 `main` コミットSHA: `{info['base_sha']}`
- ローカルブランチ名: `{info['branch']}`
- 最新ローカルコミットSHA: `{info['head_sha']}`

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

※本パッケージには原Excelファイル（`.xls`）、`build/` 配下、認証情報・一時ファイルは一切含まれていません。
"""


def build_consolidated_markdown(
    repo_root: Path,
    info: dict,
    station_id: str,
    year: int,
    sha_lines: list[str],
    log_dir: Path | None,
) -> str:
    generated_at = datetime.now(ZoneInfo("Asia/Tokyo")).isoformat(timespec="seconds")
    sections: list[str] = []
    sections.append(
        f"""# 検収・証跡監査用 集約ドキュメント（{station_id} / {year}年）

- 生成日時（JST）: `{generated_at}`
- 基準 `main` コミットSHA: `{info['base_sha']}`
- 最新ローカルコミットSHA: `{info['head_sha']}`
- ローカルブランチ: `{info['branch']}`

## 1. コミット構成

"""
        + "\n".join(
            f"- `{c['short_sha']}` (`{c['sha']}`): {c['subject']}" for c in info["commits"]
        )
    )

    # リポジトリ内の主要テキスト証跡を順に取り込む
    repo_docs = [
        (f"検証報告書 (`reports/validation-{station_id}-{year}.md`)", repo_root / "reports" / f"validation-{station_id}-{year}.md", "markdown"),
        (f"出典マニフェスト (`metadata/sources/{station_id}-{year}.yaml`)", repo_root / "metadata" / "sources" / f"{station_id}-{year}.yaml", "yaml"),
        (f"観測所メタデータ (`metadata/stations/{station_id}.yaml`)", repo_root / "metadata" / "stations" / f"{station_id}.yaml", "yaml"),
        ("観測所間横断照合報告 (`reports/cross-station-validation.md`)", repo_root / "reports" / "cross-station-validation.md", "markdown"),
    ]
    section_num = 2
    for title, path, lang in repo_docs:
        if path.exists():
            content = path.read_text(encoding="utf-8").strip()
            if lang == "markdown":
                sections.append(f"## {section_num}. {title}\n\n{content}")
            else:
                sections.append(f"## {section_num}. {title}\n\n```{lang}\n{content}\n```")
            section_num += 1

    # 実行ログ群（log_dir配下の .log / .txt ファイル）
    if log_dir and log_dir.exists():
        log_files = sorted(
            p for p in log_dir.iterdir()
            if p.is_file() and p.suffix.lower() in (".log", ".txt") and not p.name.startswith("hdr_")
        )
        if log_files:
            log_blocks = [f"## {section_num}. 実行生ログ一覧"]
            for lf in log_files:
                text = lf.read_text(encoding="utf-8", errors="replace").strip()
                log_blocks.append(f"### `{lf.name}`\n\n```text\n{text}\n```")
            sections.append("\n\n".join(log_blocks))
            section_num += 1

    sections.append(
        f"## {section_num}. 変更ファイル一覧・SHA-256\n\n```text\n"
        + "\n".join(sha_lines)
        + "\n```"
    )
    return "\n\n".join(sections) + "\n"


def create_packages(
    repo_root: Path,
    base_ref: str,
    head_ref: str,
    station_id: str,
    year: int,
    output_dir: Path,
    prefix: str,
    log_dir: Path | None = None,
) -> dict[str, Path]:
    """Package A（GitHub反映用ZIP）とPackage B（監査証跡ZIP＋集約Markdown）を生成する。"""
    output_dir.mkdir(parents=True, exist_ok=True)
    info = collect_commit_range(repo_root, base_ref, head_ref)
    if not info["commits"]:
        raise ValueError(f"No commits found in range {base_ref}..{head_ref}")

    changed_list_lines = [f"{status}\t{rel}" for status, rel in info["changed_files"]]
    sha_lines: list[str] = []
    existing_changed_relpaths: list[str] = []
    for status, rel in info["changed_files"]:
        if status.startswith("D"):
            continue
        file_path = repo_root / rel
        if not file_path.is_file():
            raise FileNotFoundError(f"Changed file missing in working tree: {rel}")
        sha_lines.append(f"{sha256_file(file_path)}  {rel}")
        existing_changed_relpaths.append(rel)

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

        # 新規・変更ファイル一式のZIP
        changed_files_zip = tmp_dir / "changed-files.zip"
        with zipfile.ZipFile(changed_files_zip, "w", compression=zipfile.ZIP_DEFLATED) as czf:
            for rel in existing_changed_relpaths:
                czf.write(repo_root / rel, arcname=rel)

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
    consolidated_md = build_consolidated_markdown(
        repo_root=repo_root,
        info=info,
        station_id=station_id,
        year=year,
        sha_lines=sha_lines,
        log_dir=log_dir,
    )
    audit_md_path.write_text(consolidated_md, encoding="utf-8")

    # Package B: 検収・証跡監査用ZIP
    with zipfile.ZipFile(audit_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as azf:
        azf.writestr(audit_md_path.name, consolidated_md)
        azf.writestr("COMMITS.txt", info["commit_stat"])
        azf.writestr("CHANGED_FILES.txt", "\n".join(changed_list_lines) + "\n")
        azf.writestr("SHA256SUMS.txt", "\n".join(sha_lines) + "\n")

        evidence_repo_paths = [
            f"reports/validation-{station_id}-{year}.md",
            f"metadata/sources/{station_id}-{year}.yaml",
            f"metadata/stations/{station_id}.yaml",
            "metadata/collection-status.yaml",
            "reports/cross-station-validation.md",
            "reports/cross-station-validation.yaml",
        ]
        for rel in evidence_repo_paths:
            p = repo_root / rel
            if p.is_file():
                azf.write(p, arcname=f"repo-evidence/{rel}")

        if log_dir and log_dir.exists():
            for lf in sorted(log_dir.iterdir()):
                if lf.is_file() and lf.suffix.lower() in (".log", ".txt") and not lf.name.startswith("hdr_"):
                    azf.write(lf, arcname=f"logs/{lf.name}")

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
    parser.add_argument("--log-dir", type=Path, help="実行生ログを格納したディレクトリ")
    return parser.parse_args()


def main() -> int:
    args = parse_arguments()
    prefix = args.prefix or f"{args.station}-{args.year}"
    outputs = create_packages(
        repo_root=REPOSITORY_ROOT,
        base_ref=args.base,
        head_ref=args.head,
        station_id=args.station,
        year=args.year,
        output_dir=args.output_dir,
        prefix=prefix,
        log_dir=args.log_dir,
    )
    for label, path in outputs.items():
        print(f"{label}: {path} ({path.stat().st_size} bytes, sha256={sha256_file(path)})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
