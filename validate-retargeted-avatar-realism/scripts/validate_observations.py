#!/usr/bin/env python3
"""Validate completeness and verdict consistency of realism-review CSV files."""

from __future__ import annotations

import argparse
import csv
import re
import sys
from pathlib import Path


PREFLIGHT_FIELDS = {
    "check_id", "category", "source_value", "target_value", "status",
    "evidence", "correction", "notes",
}
OBSERVATION_FIELDS = {
    "motion_id", "start_time", "end_time", "view", "playback_speed",
    "region", "feature", "source_observation", "target_observation",
    "fidelity_status", "realism_status", "defect_labels", "severity",
    "confidence", "evidence_limitations",
}
SUMMARY_FIELDS = {
    "motion_id", "motion_description", "production_view", "balance",
    "pelvis_spine", "lower_limbs", "upper_limbs", "head_neck", "face_gaze",
    "contacts", "deformation", "temporal", "fidelity_overall",
    "realism_overall", "verdict", "limitations",
}
FINDING_STATUS = {
    "PASS", "MINOR", "MODERATE", "MAJOR", "CRITICAL",
    "NOT_OBSERVABLE", "INCOMPLETE_EVIDENCE",
}
PREFLIGHT_STATUS = {
    "PASS", "WARN", "FAIL", "NOT_OBSERVABLE", "INCOMPLETE_EVIDENCE",
}
SEVERITY = FINDING_STATUS
CONFIDENCE = {"LOW", "MEDIUM", "HIGH"}
VERDICTS = {
    "ACCEPT", "ACCEPT_WITH_WARNINGS", "REJECT", "INCOMPLETE", "SETUP_FAIL",
}
RATING_RANK = {"PASS": 0, "MINOR": 1, "MODERATE": 2, "MAJOR": 3, "CRITICAL": 4}
TIMECODE = re.compile(r"^(?:(\d+):)?(\d{1,2}):(\d{2}(?:\.\d+)?)$")


def read_csv(path: Path, required: set[str]) -> tuple[list[dict[str, str]], list[str]]:
    errors: list[str] = []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fields = set(reader.fieldnames or [])
            missing = sorted(required - fields)
            if missing:
                errors.append(f"{path}: missing columns: {', '.join(missing)}")
            rows = [dict(row) for row in reader]
    except (OSError, csv.Error) as exc:
        return [], [f"{path}: cannot read CSV: {exc}"]
    if not rows:
        errors.append(f"{path}: contains no data rows")
    return rows, errors


def present(row: dict[str, str], field: str) -> bool:
    value = (row.get(field) or "").strip()
    return bool(value) and value != "REPLACE"


def parse_timecode(value: str) -> float | None:
    match = TIMECODE.fullmatch(value.strip())
    if not match:
        return None
    hours = int(match.group(1) or 0)
    minutes = int(match.group(2))
    seconds = float(match.group(3))
    if minutes >= 60 or seconds >= 60:
        return None
    return hours * 3600 + minutes * 60 + seconds


def validate_preflight(rows: list[dict[str, str]]) -> tuple[list[str], bool, bool]:
    errors: list[str] = []
    has_fail = False
    has_incomplete = False
    seen: set[str] = set()
    for number, row in enumerate(rows, start=2):
        check_id = (row.get("check_id") or "").strip()
        if not check_id:
            errors.append(f"preflight row {number}: check_id is required")
        elif check_id in seen:
            errors.append(f"preflight row {number}: duplicate check_id {check_id!r}")
        seen.add(check_id)
        status = (row.get("status") or "").strip()
        if status not in PREFLIGHT_STATUS:
            errors.append(f"preflight row {number}: invalid status {status!r}")
        has_fail |= status == "FAIL"
        has_incomplete |= status in {"NOT_OBSERVABLE", "INCOMPLETE_EVIDENCE"}
        if status in {"PASS", "WARN", "FAIL"} and not present(row, "evidence"):
            errors.append(f"preflight row {number}: {status} requires evidence")
        if status == "WARN" and not present(row, "correction"):
            errors.append(f"preflight row {number}: WARN requires a documented correction")
    return errors, has_fail, has_incomplete


def validate_observations(rows: list[dict[str, str]]) -> tuple[list[str], set[str], set[str]]:
    errors: list[str] = []
    motions: set[str] = set()
    production_blockers: set[str] = set()
    for number, row in enumerate(rows, start=2):
        prefix = f"observations row {number}"
        required_values = (
            "motion_id", "start_time", "end_time", "view", "playback_speed",
            "region", "feature", "source_observation", "target_observation",
        )
        for field in required_values:
            if not present(row, field):
                errors.append(f"{prefix}: {field} is required")
        start = parse_timecode((row.get("start_time") or ""))
        end = parse_timecode((row.get("end_time") or ""))
        if start is None:
            errors.append(f"{prefix}: invalid start_time; use MM:SS.sss or HH:MM:SS.sss")
        if end is None:
            errors.append(f"{prefix}: invalid end_time; use MM:SS.sss or HH:MM:SS.sss")
        if start is not None and end is not None and end < start:
            errors.append(f"{prefix}: end_time precedes start_time")
        try:
            if float((row.get("playback_speed") or "")) <= 0:
                raise ValueError
        except ValueError:
            errors.append(f"{prefix}: playback_speed must be a positive number")
        motion = (row.get("motion_id") or "").strip()
        if motion and motion != "REPLACE":
            motions.add(motion)
        for field in ("fidelity_status", "realism_status"):
            value = (row.get(field) or "").strip()
            if value not in FINDING_STATUS:
                errors.append(f"{prefix}: invalid {field} {value!r}")
            if value in {"NOT_OBSERVABLE", "INCOMPLETE_EVIDENCE"} and not present(
                row, "evidence_limitations"
            ):
                errors.append(f"{prefix}: {value} requires evidence_limitations")
        severity = (row.get("severity") or "").strip()
        if severity not in SEVERITY:
            errors.append(f"{prefix}: invalid severity {severity!r}")
        confidence = (row.get("confidence") or "").strip()
        if confidence not in CONFIDENCE:
            errors.append(f"{prefix}: invalid confidence {confidence!r}")
        if severity in {"MINOR", "MODERATE", "MAJOR", "CRITICAL"} and not present(
            row, "defect_labels"
        ):
            errors.append(f"{prefix}: {severity} requires at least one defect label")
        rated = [
            (row.get(field) or "").strip()
            for field in ("fidelity_status", "realism_status")
            if (row.get(field) or "").strip() in RATING_RANK
        ]
        if rated:
            expected_severity = max(rated, key=RATING_RANK.get)
            if severity in RATING_RANK and severity != expected_severity:
                errors.append(
                    f"{prefix}: severity {severity} conflicts with worst rated status "
                    f"{expected_severity}"
                )
        if (row.get("view") or "").strip().lower() == "production" and severity in {
            "MAJOR", "CRITICAL"
        }:
            production_blockers.add(motion)
    return errors, motions, production_blockers


def validate_summary(
    rows: list[dict[str, str]], observed_motions: set[str],
    production_blockers: set[str], setup_fail: bool, setup_incomplete: bool,
) -> list[str]:
    errors: list[str] = []
    summary_motions: set[str] = set()
    assessment_fields = (
        "balance", "pelvis_spine", "lower_limbs", "upper_limbs", "head_neck",
        "face_gaze", "contacts", "deformation", "temporal", "fidelity_overall",
        "realism_overall",
    )
    for number, row in enumerate(rows, start=2):
        prefix = f"summary row {number}"
        motion = (row.get("motion_id") or "").strip()
        if not motion or motion == "REPLACE":
            errors.append(f"{prefix}: motion_id is required")
        elif motion in summary_motions:
            errors.append(f"{prefix}: duplicate motion_id {motion!r}")
        else:
            summary_motions.add(motion)
        for field in ("motion_description", "production_view"):
            if not present(row, field):
                errors.append(f"{prefix}: {field} is required")
        for field in assessment_fields:
            value = (row.get(field) or "").strip()
            if value not in FINDING_STATUS:
                errors.append(f"{prefix}: invalid {field} {value!r}")
            if value in {"NOT_OBSERVABLE", "INCOMPLETE_EVIDENCE"} and not present(
                row, "limitations"
            ):
                errors.append(f"{prefix}: {value} requires limitations")
        verdict = (row.get("verdict") or "").strip()
        if verdict not in VERDICTS:
            errors.append(f"{prefix}: invalid verdict {verdict!r}")
        if setup_fail and verdict != "SETUP_FAIL":
            errors.append(f"{prefix}: preflight FAIL requires SETUP_FAIL")
        if setup_incomplete and verdict in {"ACCEPT", "ACCEPT_WITH_WARNINGS"}:
            errors.append(f"{prefix}: incomplete preflight cannot produce {verdict}")
        if motion in production_blockers and verdict in {"ACCEPT", "ACCEPT_WITH_WARNINGS"}:
            errors.append(f"{prefix}: production-view major/critical defect requires REJECT")
    missing_summary = sorted(observed_motions - summary_motions)
    missing_observations = sorted(summary_motions - observed_motions)
    if missing_summary:
        errors.append("motions missing from summary: " + ", ".join(missing_summary))
    if missing_observations:
        errors.append("summary motions without observations: " + ", ".join(missing_observations))
    return errors


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--preflight", required=True, type=Path)
    parser.add_argument("--observations", required=True, type=Path)
    parser.add_argument("--summary", required=True, type=Path)
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    preflight, errors = read_csv(args.preflight, PREFLIGHT_FIELDS)
    observations, observation_read_errors = read_csv(args.observations, OBSERVATION_FIELDS)
    summary, summary_read_errors = read_csv(args.summary, SUMMARY_FIELDS)
    errors.extend(observation_read_errors)
    errors.extend(summary_read_errors)
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    preflight_errors, setup_fail, setup_incomplete = validate_preflight(preflight)
    observation_errors, motions, blockers = validate_observations(observations)
    summary_errors = validate_summary(summary, motions, blockers, setup_fail, setup_incomplete)
    errors = [*preflight_errors, *observation_errors, *summary_errors]
    if errors:
        for error in errors:
            print(f"ERROR: {error}", file=sys.stderr)
        return 1

    print(
        f"VALID: {len(preflight)} preflight checks, "
        f"{len(observations)} observations, {len(summary)} motion summaries"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
