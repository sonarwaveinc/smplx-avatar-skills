#!/usr/bin/env python3
"""Validate a semantic non-SMPL-X to SMPL-X joint-map CSV."""

from __future__ import annotations

import argparse
import csv
import json
import math
import sys
from collections import Counter
from pathlib import Path


PARENTS = {
    "pelvis": "",
    "left_hip": "pelvis", "right_hip": "pelvis", "spine1": "pelvis",
    "left_knee": "left_hip", "right_knee": "right_hip", "spine2": "spine1",
    "left_ankle": "left_knee", "right_ankle": "right_knee", "spine3": "spine2",
    "left_foot": "left_ankle", "right_foot": "right_ankle", "neck": "spine3",
    "left_collar": "spine3", "right_collar": "spine3", "head": "neck",
    "left_shoulder": "left_collar", "right_shoulder": "right_collar",
    "left_elbow": "left_shoulder", "right_elbow": "right_shoulder",
    "left_wrist": "left_elbow", "right_wrist": "right_elbow",
    "jaw": "head", "left_eye": "head", "right_eye": "head",
}

for side in ("left", "right"):
    for finger in ("index", "middle", "pinky", "ring", "thumb"):
        PARENTS[f"{side}_{finger}1"] = f"{side}_wrist"
        PARENTS[f"{side}_{finger}2"] = f"{side}_{finger}1"
        PARENTS[f"{side}_{finger}3"] = f"{side}_{finger}2"

BODY_JOINTS = set(list(PARENTS)[:22])
REQUIRED_COLUMNS = {
    "source_joint", "target_joint", "source_parent", "target_parent",
    "required", "mode", "weight", "twist_axis", "notes",
}
MODES = {"direct", "distributed", "ik", "neutral", "ignore"}
BOOLS = {"true": True, "false": False}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv_path", type=Path, help="Joint-map CSV to validate")
    parser.add_argument(
        "--allow-unmapped",
        action="store_true",
        help="Permit blank source joints while building the map",
    )
    parser.add_argument("--json", action="store_true", help="Emit JSON")
    return parser.parse_args()


def validate(path: Path, allow_unmapped: bool) -> dict[str, object]:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            fields = set(reader.fieldnames or [])
            missing_columns = sorted(REQUIRED_COLUMNS - fields)
            if missing_columns:
                return {
                    "valid": False,
                    "errors": [f"missing columns: {', '.join(missing_columns)}"],
                    "warnings": [],
                    "rows": 0,
                }
            rows = list(reader)
    except (OSError, csv.Error) as exc:
        return {"valid": False, "errors": [str(exc)], "warnings": [], "rows": 0}

    seen_targets: Counter[str] = Counter()
    source_modes: dict[str, set[str]] = {}
    missing_required: list[str] = []

    for line_number, row in enumerate(rows, start=2):
        values = {key: (value or "").strip() for key, value in row.items()}
        target = values["target_joint"]
        source = values["source_joint"]
        mode = values["mode"].lower()
        required_raw = values["required"].lower()

        if target not in PARENTS:
            errors.append(f"line {line_number}: unknown target_joint '{target}'")
            continue
        seen_targets[target] += 1

        if values["target_parent"] != PARENTS[target]:
            errors.append(
                f"line {line_number}: target_parent for {target} must be "
                f"'{PARENTS[target]}'"
            )
        if required_raw not in BOOLS:
            errors.append(f"line {line_number}: required must be true or false")
            required = False
        else:
            required = BOOLS[required_raw]
        if mode not in MODES:
            errors.append(f"line {line_number}: unsupported mode '{mode}'")

        try:
            weight = float(values["weight"])
            if not math.isfinite(weight) or not 0.0 <= weight <= 1.0:
                raise ValueError
        except ValueError:
            errors.append(f"line {line_number}: weight must be finite and within [0, 1]")

        if required and not source:
            missing_required.append(target)
            if not allow_unmapped:
                errors.append(f"line {line_number}: required target {target} has no source_joint")
        if source:
            source_modes.setdefault(source, set()).add(mode)
            if mode in {"neutral", "ignore"}:
                warnings.append(
                    f"line {line_number}: source_joint is set while mode is {mode}"
                )
        elif mode in {"direct", "distributed", "ik"} and not allow_unmapped:
            errors.append(f"line {line_number}: mode {mode} requires source_joint")

    for target, count in sorted(seen_targets.items()):
        if count > 1:
            errors.append(f"target_joint {target} appears {count} times")

    missing_body = sorted(BODY_JOINTS - set(seen_targets))
    if missing_body:
        errors.append(f"missing SMPL-X body rows: {', '.join(missing_body)}")

    for source, modes in sorted(source_modes.items()):
        target_count = sum(
            1 for row in rows
            if (row.get("source_joint") or "").strip() == source
        )
        if target_count > 1 and modes != {"distributed"}:
            errors.append(
                f"source_joint {source} drives {target_count} targets "
                "but every mode is not distributed"
            )

    for target in seen_targets:
        if target.startswith("left_"):
            counterpart = "right_" + target[len("left_"):]
            if counterpart in PARENTS and counterpart not in seen_targets:
                warnings.append(f"missing symmetric counterpart {counterpart}")
        elif target.startswith("right_"):
            counterpart = "left_" + target[len("right_"):]
            if counterpart in PARENTS and counterpart not in seen_targets:
                warnings.append(f"missing symmetric counterpart {counterpart}")

    if allow_unmapped and missing_required:
        warnings.append("unmapped required targets: " + ", ".join(missing_required))

    return {
        "valid": not errors,
        "errors": errors,
        "warnings": warnings,
        "rows": len(rows),
        "mapped": sum(
            bool((row.get("source_joint") or "").strip()) for row in rows
        ),
    }


def main() -> int:
    args = parse_args()
    result = validate(args.csv_path, args.allow_unmapped)
    if args.json:
        print(json.dumps(result, indent=2, sort_keys=True))
    else:
        status = "PASS" if result["valid"] else "FAIL"
        print(
            f"{status}: {args.csv_path} "
            f"({result['rows']} rows, {result.get('mapped', 0)} mapped)"
        )
        for warning in result["warnings"]:
            print(f"WARNING: {warning}")
        for error in result["errors"]:
            print(f"ERROR: {error}")
    return 0 if result["valid"] else 1


if __name__ == "__main__":
    sys.exit(main())
