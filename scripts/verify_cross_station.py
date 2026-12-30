#!/usr/bin/env python3
"""同一観測所内の疑義を台帳へ追記し、特異日だけ観測所横断照合する。

原観測値の書換えは行わない。異なる観測所の値の差は傍証であり、
不一致の大小を根拠に誤りを自動判定しない。
"""
from __future__ import annotations

import argparse
import calendar
from datetime import datetime
from functools import lru_cache
import math
from pathlib import Path
from typing import Any

import yaml

if __package__:
    from .source_yaml import load_yaml_text
else:
    from source_yaml import load_yaml_text

from other_station_safety import checked_path, checked_write_path, validate_station_id, validate_year

ROOT = Path(__file__).resolve().parent.parent
REGISTER = Path("metadata/anomaly-register.yaml")
REPORT = Path("reports/cross-station-validation.yaml")
REPORT_MD = Path("reports/cross-station-validation.md")
FLAG = "suspected_source_extreme_occurrence_inconsistent"
ELEMENT = "precipitation_mm"
TOLERANCE = 1e-9


# ==========================================
# Source provenance and conservative detection
# ==========================================

def load_yaml(root: Path, path: Path) -> dict[str, Any]:
    """Guard even direct helper calls, not only the command-line entry point."""
    path = checked_path(root, path)
    return load_yaml_text(path.read_text(encoding="utf-8"))


class ReadableDumper(yaml.SafeDumper):
    """台帳内の来歴を参照アンカーで省略せず、各記録から読める形にする。"""
    def ignore_aliases(self, data):
        return True


def write_yaml(root: Path, path: Path, document: dict[str, Any]) -> None:
    """The cross-check writes only its ledger and YAML report, never observations."""
    path = checked_path(root, path)
    relative = path.relative_to(root.resolve())
    if relative not in {REGISTER, REPORT}:
        raise ValueError(f"Cross-station YAML output not allowed: {path}")
    path = checked_write_path(root, path, str(relative.parent))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.dump(document, Dumper=ReadableDumper, allow_unicode=True, sort_keys=False, width=100), encoding="utf-8")


def numeric(value: Any) -> bool:
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def same(a: Any, b: Any) -> bool:
    return numeric(a) and numeric(b) and abs(a - b) <= TOLERANCE


def precipitation_source(root: Path, station: str, year: int) -> dict[str, Any] | None:
    validate_station_id(station)
    validate_year(year)
    path = checked_path(root, root / "metadata/sources" / f"{station}-{year}.yaml")
    if not path.is_file():
        return None
    manifest = load_yaml(root, path)
    source = next((f for f in manifest["files"] if f["element"] == "precipitation"), None)
    if source is None:
        return None
    return {"manifest": str(path.relative_to(root)), "url": source["url"],
            "sha256": source["sha256"],
            "retrieved_date": str(manifest["source_collection"]["retrieved_date"])}


def hourly_by_day(document: dict[str, Any]) -> dict[str, dict[int, Any]]:
    result: dict[str, dict[int, Any]] = {}
    for row in document.get("observations", []):
        day = str(row["source_date"])
        hour = row["source_hour"]
        hours = result.setdefault(day, {})
        if hour in hours:
            raise ValueError(f"重複時刻: {day} {hour}")
        hours[hour] = row.get("values", {}).get(ELEMENT)
    return result


def inspect_month(document: dict[str, Any], source: dict[str, Any],
                  detected_at: str) -> list[dict[str, Any]]:
    """比較可能性を厳しく確認してから発生日だけに疑義を付ける。

    月の全時刻値と日合計が数値で、日合計が時刻値合計と一致する場合のみ。
    最大1時間は日別最大値も固定時刻別最大値に一致する場合に限定する。
    移動1時間値など定義が異なり得る資料はこの規則で判定しない。
    """
    ds = document["dataset"]
    station, year, month = ds["station_id"], ds["year"], ds["month"]
    days = calendar.monthrange(year, month)[1]
    dates = [f"{year:04}-{month:02}-{day:02}" for day in range(1, days + 1)]
    hourly = hourly_by_day(document)
    daily = {str(row["date"]): row.get("precipitation", {}) for row in document.get("daily_summaries", [])}
    if set(hourly) != set(dates) or set(daily) != set(dates):
        return []
    if any(set(hourly[d]) != set(range(1, 25)) or not all(numeric(v) for v in hourly[d].values()) for d in dates):
        return []
    if not all(same(daily[d].get("total_mm"), sum(hourly[d].values())) for d in dates):
        return []
    totals = {d: daily[d]["total_mm"] for d in dates}
    maxima = {d: max(hourly[d].values()) for d in dates}
    extrema = document.get("monthly_summary", {}).get("precipitation", {}).get("extremes", {})
    findings = []
    for name, values in (("maximum_daily_total", totals), ("maximum_one_hour", maxima)):
        if name == "maximum_one_hour" and not all(
            same(daily[d].get("maximum_one_hour", {}).get("value_mm"), maxima[d]) for d in dates
        ):
            continue
        record = extrema.get(name, {})
        maximum = max(values.values())
        day = record.get("day")
        if not same(record.get("value_mm"), maximum) or maximum <= 0 or type(day) is not int or not 1 <= day <= days:
            continue
        actual_days = [d for d in dates if same(values[d], maximum)]
        reported_date = dates[day - 1]
        if reported_date in actual_days:
            continue
        candidates = [{"source_date": d, **({"source_hour": h} if h is not None else {})}
                      for d in actual_days
                      for h in ([h for h, v in sorted(hourly[d].items()) if same(v, maximum)]
                                if name == "maximum_one_hour" else [None])]
        field = f"precipitation.extremes.{name}.day"
        findings.append({
            "id": f"{station}-{year}-{month:02}-{name}-{source['sha256'][:12]}",
            "station_id": station, "year": year, "month": month,
            "element_id": ELEMENT, "field": f"monthly_summary.{field}",
            "quality_flag": FLAG, "status": "suspected_source_inconsistency",
            "reported_occurrence": {"source_date": reported_date, "source_day": day,
                                    **({"source_time_raw": record.get("time")} if name == "maximum_one_hour" else {}),
                                    "value_mm": record["value_mm"]},
            "recalculated": {"value_mm": maximum, "candidate_occurrences": candidates,
                             "reported_date_value_mm": values[reported_date]},
            "reason_ja": "月別極値の値は再計算値と一致するが、原資料の発生日は同じ極値を記録した日付のいずれとも一致しない。原資料の発生日・時刻・数値は変更しない。",
            "detected_at": detected_at, "source_revision": source,
            "canonical_path": f"data/{station}/{year}/{month:02}.yaml",
        })
    return findings


def load_register(root: Path) -> dict[str, Any]:
    path = checked_path(root, root / REGISTER)
    return load_yaml(root, path) if path.is_file() else {"schema_version": "0.1.0", "scans": [], "findings": []}


def register_findings(root: Path, findings: list[dict[str, Any]], scan: dict[str, Any] | None = None) -> dict[str, Any]:
    """同じ出典版の再検知は冪等。既存記録を上書きせず版ごとに追記する。"""
    register = load_register(root)
    existing = {f["id"]: f for f in register["findings"]}
    if len(existing) != len(register["findings"]):
        raise ValueError("疑義IDの重複")
    for finding in findings:
        old = existing.get(finding["id"])
        if old:
            fields = ("field", "reported_occurrence", "recalculated", "source_revision")
            # 取得日の再確認で原資料の同一版を別版として扱わない。
            if any(old[key] != finding[key] for key in fields if key != "source_revision") or old["source_revision"]["sha256"] != finding["source_revision"]["sha256"]:
                raise ValueError(f"同一版の疑義が変化: {finding['id']}")
        else:
            register["findings"].append(finding)
    scans = register.setdefault("scans", [])
    if scan is not None:
        previous = next((s for s in scans if s["id"] == scan["id"]), None)
        if previous is None:
            scans.append(scan)
        elif previous["finding_ids"] != scan["finding_ids"]:
            raise ValueError(f"同一版の検出結果が変化: {scan['id']}")
    write_yaml(root, root / REGISTER, register)
    return register


def annotate_registered_findings(document: dict[str, Any], root: Path) -> None:
    """台帳参照だけを付与する。採録された値・原表記は一切変更しない。"""
    ds = document["dataset"]
    station, year, month = ds["station_id"], ds["year"], ds["month"]
    register = load_register(root)
    relevant = [f for f in register["findings"] if (f["station_id"], f["year"], f["month"]) == (station, year, month)]
    if not relevant:
        return
    source = precipitation_source(root, station, year)
    if source is None:
        raise ValueError("疑義を参照する出典がない")
    active = [f for f in relevant if f["source_revision"]["sha256"] == source["sha256"]]
    if not active:
        return
    detected = {f["id"]: f for f in inspect_month(document, source, active[0]["detected_at"])}
    for finding in active:
        current = detected.get(finding["id"])
        if not current or current["reported_occurrence"] != finding["reported_occurrence"] or current["recalculated"] != finding["recalculated"]:
            raise ValueError(f"疑義と観測値が対応しない: {finding['id']}")
        field = finding["field"].removeprefix("monthly_summary.")
        summary = document["monthly_summary"]
        flags = summary.setdefault("quality_flags", {})
        if field in flags and flags[field] != FLAG:
            raise ValueError(f"既存品質フラグと衝突: {field}")
        flags[field] = FLAG
        summary.setdefault("quality_finding_refs", {})[field] = finding["id"]


# ==========================================
# Cross-station evidence (no value substitution)
# ==========================================

def day_evidence(document: dict[str, Any], date: str) -> dict[str, Any]:
    ds = document["dataset"]
    if ds.get("element_availability", {}).get(ELEMENT, {}).get("status") == "not_available_for_period":
        return {"status": "not_available_for_period"}
    hours = hourly_by_day(document).get(date, {})
    if not hours:
        return {"status": "date_not_collected"}
    observed = {h: v for h, v in sorted(hours.items()) if numeric(v)}
    daily = next((r.get("precipitation", {}) for r in document.get("daily_summaries", []) if str(r["date"]) == date), {})
    value = daily.get("total_mm")
    return {
        "status": "available" if observed or numeric(value) else "no_numeric_values",
        "source_daily_total_mm": value if numeric(value) else None,
        "numeric_hourly_sum_mm": sum(observed.values()) if observed else None,
        "numeric_hourly_max_mm": max(observed.values()) if observed else None,
        "numeric_hours": len(observed),
        "blank_or_non_numeric_hours": sorted(h for h, v in hours.items() if not numeric(v)),
        "unrecorded_hours": sorted(set(range(1, 25)) - set(hours)),
        "source_daily_maximum_one_hour_mm": daily.get("maximum_one_hour", {}).get("value_mm"),
    }


def compare_register(root: Path, register: dict[str, Any], checked_at: str) -> dict[str, Any]:
    @lru_cache(maxsize=256)
    def month(station: str, year: str, mm: str) -> dict[str, Any] | None:
        validate_station_id(station)
        validate_year(int(year))
        if mm not in {f"{month:02}" for month in range(1, 13)}:
            raise ValueError(f"Invalid month: {mm!r}")
        path = checked_path(root, root / "data" / station / year / f"{mm}.yaml")
        return load_yaml(root, path) if path.is_file() else None

    stations = sorted(p.name for p in checked_path(root, root / "data").iterdir() if p.is_dir())
    dates: dict[str, set[str]] = {}
    skipped = []
    for f in register["findings"]:
        src = precipitation_source(root, f["station_id"], f["year"])
        if not src or src["sha256"] != f["source_revision"]["sha256"]:
            skipped.append({"id": f["id"], "status": "source_revision_not_current"})
            continue
        for day in {f["reported_occurrence"]["source_date"], *(x["source_date"] for x in f["recalculated"]["candidate_occurrences"])}:
            dates.setdefault(day, set()).add(f["id"])
    rows = []
    for day, ids in sorted(dates.items()):
        year, mm, _ = day.split("-")
        evidence = {}
        for station in stations:
            doc = month(station, year, mm)
            item = day_evidence(doc, day) if doc else {"status": "not_collected"}
            if doc:
                item["canonical_path"] = f"data/{station}/{year}/{mm}.yaml"
                item["source_revision"] = precipitation_source(root, station, int(year))
            evidence[station] = item
        rows.append({"source_date": day, "finding_ids": sorted(ids), "stations": evidence})
    return {"schema_version": "0.1.0", "checked_at": checked_at,
            "method": "numeric_hourly_and_source_daily_aggregates_evidence_only",
            "policy_ja": "観測所間の差は傍証。空欄は0に置換せず、数値のみの小計と観測カバレッジを明示する。正誤の自動判定は行わない。",
            "skipped_findings": skipped, "dates": rows}


def render_report(report: dict[str, Any], register: dict[str, Any]) -> str:
    lines = ["# 観測所間の特異日照合", "", f"照合日時：{report['checked_at']}",
             f"登録疑義：{len(register['findings'])}件。照合対象日：{len(report['dates'])}日。",
             "", report["policy_ja"], "",
             "## 原資料の疑義（観測値を改変しない）", "",
             "| 観測所 | 月・項目 | 原資料の発生日 | 再計算候補日（時刻別は時欄） | 値 mm |",
             "|---|---|---|---|---:|"]
    for f in register["findings"]:
        candidates = "、".join(x["source_date"] + (f" {x['source_hour']}時欄" if "source_hour" in x else "") for x in f["recalculated"]["candidate_occurrences"])
        lines.append(f"| {f['station_id']} | {f['year']}-{f['month']:02} {f['field'].split('.')[-2]} | {f['reported_occurrence']['source_date']} | {candidates} | {f['reported_occurrence']['value_mm']} |")
    lines += ["", "## 特異日の観測所別比較", "",
              "日合計欄が採録されていない場合は「—」。時刻別小計は数値の記録がある時刻のみの合計で、空欄を0として扱わない。数値記録時刻数を併記する。",
              "", "| 日付 | 観測所 | 日合計（原資料）mm | 時刻別小計 mm | 時刻別最大 mm | 数値時刻数 | 状態 |",
              "|---|---|---:|---:|---:|---:|---|"]
    def show(value): return "—" if value is None else str(value)
    for row in report["dates"]:
        for station, item in row["stations"].items():
            lines.append("| " + " | ".join([row["source_date"], station, *(show(item.get(k)) for k in ("source_daily_total_mm", "numeric_hourly_sum_mm", "numeric_hourly_max_mm", "numeric_hours")), item["status"]]) + " |")
    lines += ["", "出典・出典版・時刻別空欄等の詳細は [照合結果YAML](cross-station-validation.yaml) と [疑義台帳](../metadata/anomaly-register.yaml) を参照。", "",
              f"現行出典版と異なる等のため照合を保留した疑義：{len(report['skipped_findings'])}件。", ""]
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--detect-station")
    parser.add_argument("--year", type=int)
    parser.add_argument("--checked-at", required=True, help="ISO 8601、タイムゾーン付き。照合実行日時を明示する。")
    parser.add_argument("--register-detected", action="store_true", help="新規疑義を台帳へ追記する。観測データは変更しない。")
    args = parser.parse_args()
    stamp = datetime.fromisoformat(args.checked_at)
    if stamp.utcoffset() is None:
        parser.error("--checked-at にタイムゾーンが必要")
    register = load_register(ROOT)
    if args.register_detected:
        if not args.detect_station or args.year is None:
            parser.error("--register-detected には --detect-station と --year が必要")
        validate_station_id(args.detect_station)
        validate_year(args.year)
        source = precipitation_source(ROOT, args.detect_station, args.year)
        if not source:
            parser.error("降水量の出典が確認できない")
        findings = []
        for m in range(1, 13):
            path = checked_path(ROOT, ROOT / "data" / args.detect_station / str(args.year) / f"{m:02}.yaml")
            if not path.is_file():
                parser.error(f"月正本がない: {path}")
            findings.extend(inspect_month(load_yaml(ROOT, path), source, args.checked_at))
        scan = {"id": f"{args.detect_station}-{args.year}-{source['sha256'][:12]}",
                "station_id": args.detect_station, "year": args.year,
                "source_revision": source, "detected_at": args.checked_at,
                "months_inspected": list(range(1, 13)),
                "finding_ids": sorted(f["id"] for f in findings),
                "scope_ja": "全月を検査。比較条件を満たさない月・項目は検出対象外。"}
        register = register_findings(ROOT, findings, scan)
        print(f"検出 {len(findings)}件／台帳 {len(register['findings'])}件")
    elif args.detect_station or args.year:
        parser.error("検出には --register-detected が必要（照合のみの場合は指定不要）")
    report = compare_register(ROOT, register, args.checked_at)
    write_yaml(ROOT, ROOT / REPORT, report)
    checked_write_path(ROOT, ROOT / REPORT_MD, "reports").write_text(render_report(report, register), encoding="utf-8")
    print(f"照合 {len(report['dates'])}日、検知済み疑義 {len(register['findings'])}件。観測値は変更していない。")


if __name__ == "__main__":
    main()
