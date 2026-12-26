#!/usr/bin/env python3
"""Trusted CI controller: fixed profile, evidence, fail-closed acceptance."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import urllib.request
from urllib.parse import urlsplit

import yaml

CONTROL = Path(__file__).resolve().parents[1]
CONFIG = CONTROL / "config/verification-expectations.yaml"
HOST = "tenki.city.hitachi.lg.jp"
LIMIT = 64 * 1024 * 1024


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def sha256(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()


def read_yaml(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def checked_target_path(root, relative):
    relative = Path(relative)
    require(not relative.is_absolute() and ".." not in relative.parts and ".git" not in relative.parts,
            f"Invalid relative path: {relative}")
    path = root / relative
    require(path.resolve().is_relative_to(root), f"Path outside target: {relative}")
    for item in [path, *path.parents]:
        if item == root:
            break
        require(not item.is_symlink(), f"Symlink forbidden: {item}")
    return path


def validate_url(url):
    parts = urlsplit(url)
    require(parts.scheme == "https" and parts.netloc in {HOST, HOST + ":443"}
            and not parts.fragment and not any(ord(c) < 32 or ord(c) == 127 for c in url),
            f"Source URL outside official origin: {url}")


class OfficialRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        validate_url(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def retrieve(url):
    validate_url(url)
    opener = urllib.request.build_opener(OfficialRedirect())
    request = urllib.request.Request(url, headers={"User-Agent": "hitachi-weather-data-ci/1.0"})
    with opener.open(request, timeout=60) as response:
        validate_url(response.geturl())
        content = response.read(LIMIT + 1)
    require(len(content) <= LIMIT, "Source exceeds 64 MiB")
    return content


def profile_for(config, name, commit):
    profile = config["profiles"][name]
    require(re.fullmatch(r"[0-9a-f]{40}", commit) and commit == profile["target_commit"],
            "Requested commit does not match the reviewed profile")
    return profile


def run(command, root, log=None, allowed=(0,)):
    output = subprocess.run(command, cwd=root, text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, check=False)
    if log is not None:
        log.write_text("$ " + " ".join(map(str, command)) + f"\n[exit={output.returncode}]\n[stdout]\n" + output.stdout + "\n[stderr]\n" + output.stderr, encoding="utf-8")
    require(output.returncode in allowed, f"Command failed ({output.returncode}): {command[0]} — {log}")
    return output.stdout


def git(root, *args):
    return run(["git", *args], root).strip()


def hashes(root, files):
    return {file: sha256(checked_target_path(root, file)) for file in files}


def write_json(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def unit_tests(root, out, config, report, profile=None, base=None):
    files = list(config["unit"]["required_files"])
    for name in config["unit"]["additional_files"]:
        present = (root / "tests" / name).is_file()
        # After the new safety tests enter main, removing them must fail CI.
        if profile or (base and subprocess.run(
                ["git", "cat-file", "-e", f"{base}:tests/{name}"],
                cwd=root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0):
            require(present, f"Required test file missing: {name}")
        if present:
            files.append(name)
    for name in files:
        require(re.fullmatch(r"test_[a-z0-9_]+\.py", name), "Invalid test filename")
        require(checked_target_path(root, "tests/" + name).is_file(), f"Missing test file {name}")
    result_path = out / "unittest.json"
    report["unit_files"] = files
    run([sys.executable, str(CONTROL / "scripts/ci_unittest_worker.py"),
         "--target", str(root), "--result", str(result_path), *files],
        root, out / "unittest.log", allowed=(0, 1))
    result = json.loads(result_path.read_text())
    report["unit"] = result
    require(result["total"] == result["passed"], "Non-passing tests")
    if profile:
        require(result["total"] == profile["expected_tests"], "Test count mismatch")
    else:
        require(result["total"] >= config["unit"]["minimum_tests"], "Too few smoke tests")


def get_sources(root, profile, report, fixture_root=None):
    station = profile["station"]
    require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", station), "Invalid station ID")
    report["sources"] = []
    directories = {}
    for spec in profile["years"]:
        year = spec["year"]
        manifest_path = checked_target_path(root, f"metadata/sources/{station}-{year}.yaml")
        manifest = read_yaml(manifest_path)
        identity = manifest["source_collection"]
        require(identity["station_id"] == station and identity["year"] == year,
                "Manifest identity mismatch")
        files = manifest["files"]
        require(sorted(f["element"] for f in files) == sorted(spec["elements"]), "Manifest elements mismatch")
        require(len({f["url"] for f in files}) == len(files), "Duplicate URLs")
        # Pre-validate the whole year, before making any requests.
        for entry in files:
            validate_url(entry["url"])
            require(re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]), "Invalid expected SHA")
        directory = checked_target_path(root, f"build/ci-sources/{station}/{year}")
        directory.mkdir(parents=True, exist_ok=True)
        directories[year] = directory
        for entry in files:
            element = entry["element"]
            require(element in {"temperature", "humidity", "precipitation", "wind_speed", "wind_direction"},
                    "Invalid element")
            relative = f"build/ci-sources/{station}/{year}/{element}.xls"
            path = checked_target_path(root, relative)
            if fixture_root is not None:
                content = (fixture_root / str(year) / (element + ".xls")).read_bytes()
            else:
                content = retrieve(entry["url"])
            actual = hashlib.sha256(content).hexdigest()
            report["sources"].append({"path": relative, "url": entry["url"],
                                      "expected_sha256": entry["sha256"], "actual_sha256": actual,
                                      "match": actual == entry["sha256"]})
            require(actual == entry["sha256"], f"Source hash mismatch: {relative}")
            with path.open("xb") as file:
                file.write(content)
    return directories


def audit_data(root, out, profile, report, fixture_root=None):
    station = profile["station"]
    directories = get_sources(root, profile, report, fixture_root)
    report["comparisons"] = []
    for spec in profile["years"]:
        year = spec["year"]
        output = run([sys.executable, "scripts/verify_other_station_year.py", "--station", station,
                      "--year", str(year), "--source-directory", str(directories[year])],
                     root, out / f"verify-{year}.log")
        counts = re.findall(r"^照合件数:\s*(\d+)\s*$", output, re.M)
        mismatches = re.findall(r"^不一致:\s*(\d+)\s*$", output, re.M)
        require(len(counts) == len(mismatches) == 1, "Missing/ambiguous verifier counts")
        pair = [int(counts[0]), int(mismatches[0])]
        expected = [spec["expected_comparisons"], spec["expected_mismatches"]]
        report["comparisons"].append({"year": year, "actual": pair, "expected": expected, "match": pair == expected})
        require(pair == expected and pair[1] == 0, f"Comparison mismatch: {year}")
    require(sum(item["actual"][0] for item in report["comparisons"]) ==
            profile["expected_total_comparisons"], "Total comparison count mismatch")
    files = profile["invariant_files"]
    require(len(files) == len(set(files)) == profile["expected_invariant_count"], "Invalid invariant inventory")
    before = hashes(root, files)
    write_json(out / "sha256_before.json", before)
    for year in profile["regenerate_years"]:
        run([sys.executable, "scripts/import_other_station_year.py", "--station", station,
             "--year", str(year), "--source-directory", str(directories[year])],
            root, out / f"import-{year}.log")
        run([sys.executable, "scripts/generate_web_data.py", "--station", station, "--year", str(year)],
            root, out / f"web-{year}.log")
    timestamp = profile["cross_station_checked_at"]
    report["cross_station_checked_at"] = timestamp
    run([sys.executable, "scripts/verify_cross_station.py", "--checked-at", timestamp],
        root, out / "cross-station.log")
    after = hashes(root, files)
    write_json(out / "sha256_after.json", after)
    report["invariant_files"] = [{"path": file, "before": before[file], "after": after[file],
                                  "match": before[file] == after[file]} for file in files]
    require(before == after, "Regenerated hashes changed")
    findings = len(read_yaml(root / "metadata/anomaly-register.yaml")["findings"])
    dates = len(read_yaml(root / "reports/cross-station-validation.yaml")["dates"])
    report["regression"] = {"findings": findings, "expected_findings": profile["expected_findings"],
                            "dates": dates, "expected_dates": profile["expected_dates"],
                            "known_observations": profile["known_observations"]}
    require(findings == profile["expected_findings"] and dates == profile["expected_dates"],
            "Anomaly/cross-station totals changed")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["validate-profile", "unit", "full"])
    parser.add_argument("--target", type=Path)
    parser.add_argument("--out", type=Path)
    parser.add_argument("--profile", default="pr9-juo-io")
    parser.add_argument("--commit", default="")
    parser.add_argument("--base", default="")
    parser.add_argument("--workflow", type=Path)
    # Local rehearsal only. CI workflows never supply this option.
    parser.add_argument("--local-fixtures", type=Path)
    args = parser.parse_args()
    config = read_yaml(CONFIG)
    profile = profile_for(config, args.profile, args.commit) if args.mode != "unit" else None
    if args.mode == "validate-profile":
        print(profile["target_commit"])
        return 0
    root, out = args.target.resolve(), args.out.resolve()
    require(not out.is_relative_to(root), "Evidence must be outside tested checkout")
    out.mkdir(parents=True, exist_ok=True)
    report = {"status": "FAIL", "mode": args.mode, "started_at": datetime.now(timezone.utc).isoformat()}
    try:
        head = git(root, "rev-parse", "HEAD")
        base = profile["base_commit"] if profile else args.base
        report["metadata"] = {
            "head": head, "base": base, "control_head": git(CONTROL, "rev-parse", "HEAD"),
            "run_id": os.getenv("GITHUB_RUN_ID"), "run_attempt": os.getenv("GITHUB_RUN_ATTEMPT"),
            "workflow_ref": os.getenv("GITHUB_WORKFLOW_REF"), "workflow_sha": os.getenv("GITHUB_WORKFLOW_SHA"),
            "pr_head": os.getenv("PR_HEAD_SHA"), "runner_os": os.getenv("RUNNER_OS"), "platform": platform.platform(),
            "python": platform.python_version(), "workflow_sha256": sha256(args.workflow),
            "profile_sha256": sha256(CONFIG), "controller_sha256": sha256(Path(__file__)),
            "local_fixtures": bool(args.local_fixtures),
        }
        run([sys.executable, "-m", "pip", "freeze"], root, out / "pip-freeze.log")
        require(platform.python_version() == config["python_version"], "Python version mismatch")
        dependencies = {}
        for line in (CONTROL / "config/verification-requirements.txt").read_text().splitlines():
            if line.strip() and not line.startswith("#"):
                name, expected = line.split("==")
                actual = importlib.metadata.version(name)
                dependencies[name] = {"expected": expected, "actual": actual}
                require(actual == expected, f"Dependency version mismatch: {name}")
        report["metadata"]["dependencies"] = dependencies
        if profile and os.getenv("GITHUB_ACTIONS") == "true":
            require(report["metadata"]["workflow_sha"] == report["metadata"]["control_head"],
                    "Controller checkout does not match workflow definition commit")
        require(head == args.commit, "Checked-out SHA mismatch")
        require(not git(root, "status", "--short", "--untracked-files=all"), "Dirty initial checkout")
        if base:
            require(re.fullmatch(r"[0-9a-f]{40}", base), "Invalid base SHA")
            if profile:
                require(git(root, "merge-base", head, base) == base, "Base is not ancestor")
            report["metadata"]["merge_base"] = git(root, "merge-base", head, base)
            run(["git", "diff", "--stat", base, head], root, out / "target-diff-stat.log")
        unit_tests(root, out, config, report, profile, base)
        if profile:
            audit_data(root, out, profile, report, args.local_fixtures)
        report["status"] = "PASS"
    except Exception as error:
        report["error"] = str(error)
    finally:
        try:
            status = run(["git", "status", "--short", "--untracked-files=all"], root, out / "git-status.log")
            run(["git", "diff", "--stat"], root, out / "git-diff-stat.log")
            report["worktree_clean"] = not status.strip()
            if status.strip():
                report["status"] = "FAIL"
                report["dirty_worktree"] = status.strip()
        except Exception as error:
            report["status"] = "FAIL"
            report["worktree_error"] = str(error)
        report["finished_at"] = datetime.now(timezone.utc).isoformat()
        write_json(out / "report.json", report)
        summary = f"# CI verification: {report['status']}\n\n"
        for key, value in report.get("metadata", {}).items():
            summary += f"- {key}: {value}\n"
        if "unit" in report:
            summary += f"\n## Unit tests\n\n{report['unit']}\n"
        if "comparisons" in report:
            summary += "\n## Source comparisons\n\n| Year | Expected (count, mismatches) | Actual | Match |\n|---|---|---|---|\n"
            for item in report["comparisons"]:
                summary += f"| {item['year']} | {item['expected']} | {item['actual']} | {item['match']} |\n"
        if "sources" in report:
            summary += "\n## Source hashes\n\n| Path | Expected SHA-256 | Actual SHA-256 | Match |\n|---|---|---|---|\n"
            for item in report["sources"]:
                summary += f"| {item['path']} | {item['expected_sha256']} | {item['actual_sha256']} | {item['match']} |\n"
        if "invariant_files" in report:
            summary += "\n## Regeneration hashes\n\n| Path | Before SHA-256 | After SHA-256 | Match |\n|---|---|---|---|\n"
            for item in report["invariant_files"]:
                summary += f"| {item['path']} | {item['before']} | {item['after']} | {item['match']} |\n"
        for key in ("cross_station_checked_at", "regression", "worktree_clean", "error", "dirty_worktree", "worktree_error"):
            if key in report:
                summary += f"\n- {key}: {report[key]}\n"
        summary += "\nSee report.json and individual logs for detailed evidence.\n"
        (out / "report.md").write_text(summary, encoding="utf-8")
        if os.getenv("GITHUB_STEP_SUMMARY"):
            with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as file:
                file.write(summary)
        print(summary)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
