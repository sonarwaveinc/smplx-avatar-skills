#!/usr/bin/env python3
"""Compare a source rig manifest with an SMPL-X target manifest."""

from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any


ALLOWED_KINDS = {"deform", "helper", "control", "end"}
ALLOWED_RELATIONS = {
    "exact",
    "ancestor-bridge",
    "distribute",
    "synthesize",
    "neutral",
}
UNKNOWN = {None, "", "unknown"}
SCOPE_GROUPS = {
    "body": {"body"},
    "body-hands": {"body", "left_hand", "right_hand"},
    "full": {"body", "left_hand", "right_hand", "face"},
}


@dataclass
class ManifestInfo:
    label: str
    path: Path
    data: dict[str, Any]
    bones: list[dict[str, Any]]
    by_name: dict[str, dict[str, Any]]
    errors: list[str]
    warnings: list[str]
    counts: dict[str, Any]
    depths: dict[str, int]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Source rig manifest JSON")
    parser.add_argument(
        "--target",
        type=Path,
        help="Target rig manifest JSON; defaults to canonical SMPL-X topology",
    )
    parser.add_argument("--mapping", type=Path, help="Semantic mapping CSV")
    parser.add_argument(
        "--scope",
        choices=sorted(SCOPE_GROUPS),
        default="body",
        help="Requested SMPL-X coverage",
    )
    parser.add_argument(
        "--format",
        choices=("json", "markdown"),
        default="json",
        help="Report format",
    )
    parser.add_argument("--output", type=Path, help="Optional report output path")
    return parser.parse_args()


def load_json(path: Path) -> dict[str, Any]:
    try:
        value = json.loads(path.read_text(encoding="utf-8-sig"))
    except OSError as exc:
        raise ValueError(f"cannot read {path}: {exc}") from exc
    except json.JSONDecodeError as exc:
        raise ValueError(f"invalid JSON in {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise ValueError(f"{path}: manifest root must be an object")
    return value


def is_finite_vector(value: Any, size: int) -> bool:
    return (
        isinstance(value, list)
        and len(value) == size
        and all(
            isinstance(item, (int, float)) and math.isfinite(float(item))
            for item in value
        )
    )


def matrix_determinant(matrix: list[float]) -> float:
    a, b, c = matrix[0], matrix[1], matrix[2]
    d, e, f = matrix[4], matrix[5], matrix[6]
    g, h, i = matrix[8], matrix[9], matrix[10]
    return a * (e * i - f * h) - b * (d * i - f * g) + c * (d * h - e * g)


def validate_manifest(path: Path, label: str) -> ManifestInfo:
    data = load_json(path)
    errors: list[str] = []
    warnings: list[str] = []
    if data.get("schema_version") != "1.0":
        errors.append("schema_version must be 1.0")

    rig = data.get("rig")
    if not isinstance(rig, dict):
        errors.append("rig must be an object")
        rig = {}

    bones_raw = data.get("bones")
    if not isinstance(bones_raw, list):
        errors.append("bones must be an array")
        bones_raw = []

    bones: list[dict[str, Any]] = []
    by_name: dict[str, dict[str, Any]] = {}
    semantic_names: dict[str, str] = {}
    negative_determinants: list[str] = []

    for index, raw in enumerate(bones_raw):
        where = f"bones[{index}]"
        if not isinstance(raw, dict):
            errors.append(f"{where} must be an object")
            continue
        bone = dict(raw)
        name = bone.get("name")
        if not isinstance(name, str) or not name.strip():
            errors.append(f"{where}.name must be a non-empty string")
            continue
        name = name.strip()
        bone["name"] = name
        if name in by_name:
            errors.append(f"duplicate bone name: {name}")
            continue
        by_name[name] = bone
        bones.append(bone)

        parent = bone.get("parent")
        if parent is not None and (not isinstance(parent, str) or not parent.strip()):
            errors.append(f"{name}: parent must be a name or null")
        kind = bone.get("kind")
        if kind not in ALLOWED_KINDS:
            errors.append(f"{name}: kind must be one of {sorted(ALLOWED_KINDS)}")
        if not isinstance(bone.get("deforms_mesh"), bool):
            errors.append(f"{name}: deforms_mesh must be boolean")

        semantic = bone.get("semantic")
        if isinstance(semantic, str) and semantic not in UNKNOWN:
            if semantic in semantic_names:
                errors.append(
                    f"duplicate semantic {semantic}: {semantic_names[semantic]} and {name}"
                )
            else:
                semantic_names[semantic] = name

        for field, size in (("head", 3), ("tail", 3), ("local_matrix", 16)):
            value = bone.get(field)
            if value is not None and not is_finite_vector(value, size):
                errors.append(f"{name}: {field} must be null or {size} finite numbers")

        matrix = bone.get("local_matrix")
        if is_finite_vector(matrix, 16):
            determinant = matrix_determinant([float(item) for item in matrix])
            if abs(determinant) < 1e-10:
                errors.append(f"{name}: local_matrix has a singular 3x3 basis")
            elif determinant < 0:
                negative_determinants.append(name)

    for bone in bones:
        parent = bone.get("parent")
        if isinstance(parent, str) and parent not in by_name:
            errors.append(f"{bone['name']}: parent {parent} does not exist")

    roots = [bone["name"] for bone in bones if bone.get("parent") is None]
    if len(roots) != 1:
        errors.append(f"expected exactly one root, found {len(roots)}")

    depths: dict[str, int] = {}
    visiting: set[str] = set()

    def depth(name: str) -> int:
        if name in depths:
            return depths[name]
        if name in visiting:
            errors.append(f"cycle detected at {name}")
            return 0
        visiting.add(name)
        parent = by_name[name].get("parent")
        value = 0
        if isinstance(parent, str) and parent in by_name:
            value = depth(parent) + 1
        visiting.remove(name)
        depths[name] = value
        return value

    for name in by_name:
        depth(name)

    kind_counts = Counter(str(bone.get("kind")) for bone in bones)
    group_counts = Counter(str(bone.get("group", "unknown")) for bone in bones)
    semantic_count = sum(
        isinstance(bone.get("semantic"), str) and bone.get("semantic") not in UNKNOWN
        for bone in bones
    )
    counts = {
        "total_nodes": len(bones),
        "deform": kind_counts["deform"],
        "helper": kind_counts["helper"],
        "control": kind_counts["control"],
        "end": kind_counts["end"],
        "deforms_mesh": sum(bool(bone.get("deforms_mesh")) for bone in bones),
        "roots": len(roots),
        "max_depth": max(depths.values(), default=0),
        "verified_semantics": semantic_count,
        "left_semantics": sum(
            str(bone.get("semantic", "")).startswith("left_") for bone in bones
        ),
        "right_semantics": sum(
            str(bone.get("semantic", "")).startswith("right_") for bone in bones
        ),
        "groups": dict(sorted(group_counts.items())),
    }
    if negative_determinants:
        warnings.append(
            "negative local-matrix determinants: " + ", ".join(negative_determinants)
        )

    return ManifestInfo(
        label=label,
        path=path,
        data=data,
        bones=bones,
        by_name=by_name,
        errors=sorted(set(errors)),
        warnings=sorted(set(warnings)),
        counts=counts,
        depths=depths,
    )


def required_target_bones(target: ManifestInfo, scope: str) -> list[dict[str, Any]]:
    groups = SCOPE_GROUPS[scope]
    return [bone for bone in target.bones if bone.get("group") in groups]


def read_mapping(path: Path) -> tuple[list[dict[str, str]], list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    try:
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            required = {"source_bone", "target_bone", "relation", "evidence", "notes"}
            missing = sorted(required - set(reader.fieldnames or []))
            if missing:
                return [], [f"mapping missing columns: {', '.join(missing)}"], []
            rows = [
                {key: (value or "").strip() for key, value in row.items()}
                for row in reader
            ]
    except (OSError, csv.Error) as exc:
        return [], [f"cannot read mapping: {exc}"], []

    seen_targets: Counter[str] = Counter()
    source_relations: dict[str, set[str]] = {}
    for line, row in enumerate(rows, start=2):
        target = row["target_bone"]
        source = row["source_bone"]
        relation = row["relation"]
        if not target:
            errors.append(f"mapping line {line}: target_bone is required")
        seen_targets[target] += 1
        if relation not in ALLOWED_RELATIONS:
            errors.append(
                f"mapping line {line}: relation must be one of {sorted(ALLOWED_RELATIONS)}"
            )
        if not source and relation not in {"synthesize", "neutral"}:
            errors.append(
                f"mapping line {line}: blank source requires synthesize or neutral"
            )
        if source:
            source_relations.setdefault(source, set()).add(relation)
        if not row["evidence"]:
            warnings.append(f"mapping line {line}: evidence is blank")

    for target, count in sorted(seen_targets.items()):
        if target and count > 1:
            errors.append(f"target bone appears {count} times in mapping: {target}")
    for source, relations in sorted(source_relations.items()):
        count = sum(row["source_bone"] == source for row in rows)
        if count > 1 and relations != {"distribute"}:
            errors.append(
                f"source bone {source} maps to {count} targets without distribute"
            )
    return rows, sorted(set(errors)), sorted(set(warnings))


def automatic_mapping(
    source: ManifestInfo,
    target_required: list[dict[str, Any]],
) -> tuple[list[dict[str, str]], bool]:
    source_by_semantic: dict[str, str] = {}
    duplicate: set[str] = set()
    for bone in source.bones:
        semantic = bone.get("semantic")
        if not isinstance(semantic, str) or semantic in UNKNOWN:
            continue
        if semantic in source_by_semantic:
            duplicate.add(semantic)
        else:
            source_by_semantic[semantic] = bone["name"]
    for semantic in duplicate:
        source_by_semantic.pop(semantic, None)

    rows: list[dict[str, str]] = []
    complete = True
    for target in target_required:
        semantic = target.get("semantic")
        source_name = source_by_semantic.get(str(semantic))
        if not source_name:
            complete = False
            continue
        rows.append(
            {
                "source_bone": source_name,
                "target_bone": target["name"],
                "relation": "exact",
                "evidence": "verified semantic field in both manifests",
                "notes": "automatic semantic match",
            }
        )
    return rows, complete


def ancestor_path(info: ManifestInfo, ancestor: str, child: str) -> list[str] | None:
    if ancestor == child:
        return [ancestor]
    path = [child]
    seen = {child}
    current = child
    while current in info.by_name:
        parent = info.by_name[current].get("parent")
        if not isinstance(parent, str):
            return None
        if parent in seen:
            return None
        path.append(parent)
        if parent == ancestor:
            return list(reversed(path))
        seen.add(parent)
        current = parent
    return None


def bone_length(bone: dict[str, Any]) -> float | None:
    head = bone.get("head")
    tail = bone.get("tail")
    if not is_finite_vector(head, 3) or not is_finite_vector(tail, 3):
        return None
    return math.sqrt(sum((float(tail[i]) - float(head[i])) ** 2 for i in range(3)))


def status_from_messages(fails: list[str], warns: list[str], not_run: bool = False) -> str:
    if fails:
        return "FAIL"
    if warns:
        return "WARN"
    if not_run:
        return "NOT_RUN"
    return "PASS"


def assess_provenance(info: ManifestInfo) -> dict[str, Any]:
    rig = info.data.get("rig", {})
    if rig.get("source_format") == "canonical-reference":
        return {
            "status": "PASS",
            "applies_to": "canonical topology only",
            "warnings": [],
            "gaps": [],
        }

    gaps: list[str] = []
    source_path = rig.get("source_path")
    source_hash = rig.get("source_hash")
    exporter = rig.get("exporter")
    if source_path in UNKNOWN:
        gaps.append("source_path")
    if source_hash in UNKNOWN or source_hash == "not-applicable":
        gaps.append("source_hash")
    if exporter in UNKNOWN:
        gaps.append("exporter")
    return {
        "status": "NOT_RUN" if gaps else "PASS",
        "applies_to": "identified asset" if not gaps else "manifest description only",
        "warnings": [],
        "gaps": gaps,
    }


def compare(
    source: ManifestInfo,
    target: ManifestInfo,
    mapping_path: Path | None,
    scope: str,
) -> dict[str, Any]:
    target_required = required_target_bones(target, scope)
    report: dict[str, Any] = {
        "scope": scope,
        "source": {
            "name": source.data.get("rig", {}).get("name", source.path.name),
            "path": str(source.path.resolve()),
            "counts": source.counts,
        },
        "target": {
            "name": target.data.get("rig", {}).get("name", target.path.name),
            "path": str(target.path.resolve()),
            "counts": target.counts,
            "required_for_scope": len(target_required),
        },
        "checks": {},
        "mapping_results": [],
        "evidence_gaps": [],
    }

    manifest_fails = [
        *(f"source: {item}" for item in source.errors),
        *(f"target: {item}" for item in target.errors),
    ]
    manifest_warns = [
        *(f"source: {item}" for item in source.warnings),
        *(f"target: {item}" for item in target.warnings),
    ]
    report["checks"]["manifest_integrity"] = {
        "status": status_from_messages(manifest_fails, manifest_warns),
        "failures": manifest_fails,
        "warnings": manifest_warns,
    }
    source_provenance = assess_provenance(source)
    target_provenance = assess_provenance(target)
    provenance_gaps = [
        *(f"source {item}" for item in source_provenance["gaps"]),
        *(f"target {item}" for item in target_provenance["gaps"]),
    ]
    provenance_status = "NOT_RUN" if provenance_gaps else "PASS"
    report["checks"]["asset_provenance"] = {
        "status": provenance_status,
        "source": source_provenance,
        "target": target_provenance,
        "gaps": provenance_gaps,
    }
    if provenance_gaps:
        report["evidence_gaps"].append(
            "asset provenance is incomplete: " + ", ".join(provenance_gaps)
        )
    provenance_scopes = {
        source_provenance["applies_to"],
        target_provenance["applies_to"],
    }
    if provenance_status != "PASS":
        report["claim_scope"] = "manifest descriptions only"
    elif provenance_scopes == {"identified asset"}:
        report["claim_scope"] = "identified assets"
    elif provenance_scopes == {"canonical topology only"}:
        report["claim_scope"] = "canonical topology description only"
    else:
        report["claim_scope"] = "identified asset against canonical topology description"
    report["checks"]["inventory"] = {
        "status": "PASS",
        "source": source.counts,
        "target": target.counts,
        "full_manifest_node_count_delta": (
            source.counts["total_nodes"] - target.counts["total_nodes"]
        ),
        "note": (
            "Full-manifest count differences are diagnostic. Use scope_inventory "
            "for the requested comparison."
        ),
    }

    mapping_errors: list[str] = []
    mapping_warnings: list[str] = []
    mapping_complete = True
    mapping_source = "explicit"
    if mapping_path is not None:
        rows, mapping_errors, mapping_warnings = read_mapping(mapping_path)
    else:
        rows, mapping_complete = automatic_mapping(source, target_required)
        mapping_source = "automatic verified semantics"
        if not mapping_complete:
            report["evidence_gaps"].append(
                "semantic mapping CSV is absent and source semantics do not cover the scope"
            )

    target_required_names = {bone["name"] for bone in target_required}
    target_rows = {row["target_bone"]: row for row in rows if row.get("target_bone")}

    for row in rows:
        source_name = row.get("source_bone", "")
        target_name = row.get("target_bone", "")
        if target_name and target_name not in target.by_name:
            mapping_errors.append(f"mapping target does not exist: {target_name}")
        if source_name and source_name not in source.by_name:
            mapping_errors.append(f"mapping source does not exist: {source_name}")

    missing = sorted(target_required_names - set(target_rows))
    neutral = sorted(
        name
        for name in target_required_names
        if name in target_rows and target_rows[name].get("relation") == "neutral"
    )
    if mapping_path is not None:
        mapping_errors.extend(f"required target is unmapped: {name}" for name in missing)
    if neutral:
        mapping_errors.extend(
            f"required target is neutral instead of mapped: {name}" for name in neutral
        )

    coverage_not_run = mapping_path is None and not mapping_complete
    coverage_status = status_from_messages(
        mapping_errors,
        mapping_warnings,
        not_run=coverage_not_run,
    )
    if coverage_not_run and not mapping_errors:
        coverage_status = "NOT_RUN"
    report["checks"]["semantic_coverage"] = {
        "status": coverage_status,
        "mapping_source": mapping_source,
        "required": len(target_required_names),
        "mapped_rows": len(target_required_names & set(target_rows)),
        "missing": missing,
        "neutral": neutral,
        "failures": sorted(set(mapping_errors)),
        "warnings": sorted(set(mapping_warnings)),
    }

    hierarchy_fails: list[str] = []
    hierarchy_warns: list[str] = []
    hierarchy_not_run = coverage_not_run or bool(source.errors or target.errors)
    if not hierarchy_not_run:
        for target_name in sorted(target_required_names):
            child_row = target_rows.get(target_name)
            target_bone = target.by_name.get(target_name)
            if not child_row or not target_bone:
                continue
            target_parent = target_bone.get("parent")
            if not isinstance(target_parent, str) or target_parent not in target_required_names:
                continue
            parent_row = target_rows.get(target_parent)
            if not parent_row:
                continue
            source_child = child_row.get("source_bone", "")
            source_parent = parent_row.get("source_bone", "")
            relation = child_row.get("relation", "")
            result = {
                "target_edge": [target_parent, target_name],
                "source_edge": [source_parent or None, source_child or None],
                "relation": relation,
            }
            if not source_child or not source_parent:
                result["status"] = "WARN"
                result["detail"] = "source endpoint is synthesized or absent"
                hierarchy_warns.append(
                    f"{target_parent} -> {target_name}: source endpoint absent"
                )
                report["mapping_results"].append(result)
                continue
            if source_child not in source.by_name or source_parent not in source.by_name:
                continue
            path = ancestor_path(source, source_parent, source_child)
            if path is None:
                result["status"] = "FAIL"
                result["detail"] = "mapped source parent is not an ancestor"
                hierarchy_fails.append(
                    f"{target_parent} -> {target_name}: "
                    f"{source_parent} is not an ancestor of {source_child}"
                )
            else:
                intermediates = path[1:-1]
                result["source_path"] = path
                result["intermediate_source_bones"] = intermediates
                if intermediates:
                    result["status"] = "WARN"
                    result["detail"] = "source path contains intermediate bones"
                    hierarchy_warns.append(
                        f"{target_parent} -> {target_name}: intermediate source bones "
                        + ", ".join(intermediates)
                    )
                    if relation == "exact":
                        hierarchy_warns.append(
                            f"{target_name}: relation exact conflicts with ancestor bridge"
                        )
                else:
                    result["status"] = "PASS"
                    result["detail"] = "direct source ancestry matches"
                    if relation == "ancestor-bridge":
                        hierarchy_warns.append(
                            f"{target_name}: ancestor-bridge declared but path is direct"
                        )
                if relation in {"distribute", "synthesize"}:
                    result["status"] = "WARN"
                    hierarchy_warns.append(
                        f"{target_name}: unresolved structural relation {relation}"
                    )

            target_semantic = str(target_bone.get("semantic", ""))
            if source_child in source.by_name:
                source_semantic = str(source.by_name[source_child].get("semantic", ""))
                crossed = (
                    target_semantic.startswith("left_")
                    and source_semantic.startswith("right_")
                ) or (
                    target_semantic.startswith("right_")
                    and source_semantic.startswith("left_")
                )
                if crossed:
                    result["status"] = "FAIL"
                    hierarchy_fails.append(
                        f"{target_name}: crossed-side source semantic {source_semantic}"
                    )
            report["mapping_results"].append(result)

    report["checks"]["hierarchy_paths"] = {
        "status": status_from_messages(
            hierarchy_fails, hierarchy_warns, not_run=hierarchy_not_run
        ),
        "failures": sorted(set(hierarchy_fails)),
        "warnings": sorted(set(hierarchy_warns)),
    }
    mapped_source_bones = {
        row.get("source_bone")
        for target_name, row in target_rows.items()
        if target_name in target_required_names and row.get("source_bone")
    }
    intermediate_source_bones = {
        bone
        for result in report["mapping_results"]
        for bone in result.get("intermediate_source_bones", [])
    }
    report["scope_inventory"] = {
        "target_required_articulations": len(target_required_names),
        "mapped_source_articulations": len(mapped_source_bones),
        "intermediate_source_nodes_on_mapped_paths": len(intermediate_source_bones),
        "source_nodes_relevant_to_scope": len(
            mapped_source_bones | intermediate_source_bones
        ),
        "intermediate_source_bone_names": sorted(intermediate_source_bones),
    }

    source_rig = source.data.get("rig", {})
    target_rig = target.data.get("rig", {})
    coordinate_keys = ("units", "handedness", "up_axis", "forward_axis")
    coordinate_unknown = [
        key
        for key in coordinate_keys
        if source_rig.get(key) in UNKNOWN or target_rig.get(key) in UNKNOWN
    ]
    coordinate_warns: list[str] = []
    if not coordinate_unknown:
        for key in coordinate_keys:
            if source_rig.get(key) != target_rig.get(key):
                coordinate_warns.append(
                    f"{key} differs: {source_rig.get(key)} vs {target_rig.get(key)}"
                )
    if (
        source_rig.get("rest_pose") not in UNKNOWN
        and target_rig.get("rest_pose") not in UNKNOWN
        and source_rig.get("rest_pose") != target_rig.get("rest_pose")
    ):
        coordinate_warns.append(
            f"rest_pose differs: {source_rig.get('rest_pose')} "
            f"vs {target_rig.get('rest_pose')}"
        )
    if coordinate_unknown:
        report["evidence_gaps"].append(
            "coordinate comparison not run; unknown: " + ", ".join(coordinate_unknown)
        )
    report["checks"]["coordinate_metadata"] = {
        "status": status_from_messages([], coordinate_warns, bool(coordinate_unknown)),
        "unknown": coordinate_unknown,
        "warnings": coordinate_warns,
    }

    geometry_pairs: list[dict[str, Any]] = []
    ratios: list[float] = []
    if not hierarchy_not_run:
        for target_name in sorted(target_required_names):
            row = target_rows.get(target_name)
            if not row or not row.get("source_bone"):
                continue
            source_bone = source.by_name.get(row["source_bone"])
            target_bone = target.by_name.get(target_name)
            if not source_bone or not target_bone:
                continue
            source_length = bone_length(source_bone)
            target_length = bone_length(target_bone)
            if source_length is None or target_length is None:
                continue
            pair = {
                "source_bone": source_bone["name"],
                "target_bone": target_name,
                "source_length": source_length,
                "target_length": target_length,
            }
            if source_length <= 1e-12 or target_length <= 1e-12:
                pair["status"] = "WARN"
                pair["detail"] = "zero-length bone"
            else:
                ratio = target_length / source_length
                ratios.append(ratio)
                pair["ratio_target_over_source"] = ratio
                pair["status"] = "PASS"
            geometry_pairs.append(pair)

    geometry_warns: list[str] = []
    geometry_summary: dict[str, Any] = {"pairs": geometry_pairs}
    if ratios:
        median_ratio = statistics.median(ratios)
        deviations = [abs(value - median_ratio) for value in ratios]
        relative_mad = (
            statistics.median(deviations) / median_ratio
            if abs(median_ratio) > 1e-12
            else None
        )
        geometry_summary.update(
            {
                "ratio_count": len(ratios),
                "median_target_over_source": median_ratio,
                "min_ratio": min(ratios),
                "max_ratio": max(ratios),
                "relative_mad": relative_mad,
            }
        )
        if relative_mad is not None and relative_mad > 0.25:
            geometry_warns.append(
                f"mapped bone-length ratio spread is high: relative MAD {relative_mad:.3f}"
            )
    else:
        report["evidence_gaps"].append(
            "bind geometry not run; mapped source and target head/tail pairs are absent"
        )
    report["checks"]["bind_geometry"] = {
        "status": status_from_messages([], geometry_warns, not ratios),
        **geometry_summary,
        "warnings": geometry_warns,
    }

    symmetry_fails: list[str] = []
    symmetry_warns: list[str] = []
    for target_name in sorted(target_required_names):
        if not target_name.startswith("left_"):
            continue
        right_name = "right_" + target_name[len("left_") :]
        if right_name not in target_required_names:
            continue
        left_row = target_rows.get(target_name)
        right_row = target_rows.get(right_name)
        if bool(left_row) != bool(right_row):
            symmetry_warns.append(
                f"asymmetric mapping coverage: {target_name} vs {right_name}"
            )
        for expected, row in (("left_", left_row), ("right_", right_row)):
            if not row or not row.get("source_bone"):
                continue
            source_bone = source.by_name.get(row["source_bone"])
            source_semantic = str(source_bone.get("semantic", "")) if source_bone else ""
            opposite = "right_" if expected == "left_" else "left_"
            if source_semantic.startswith(opposite):
                symmetry_fails.append(
                    f"{row['target_bone']} maps to crossed semantic {source_semantic}"
                )
    report["checks"]["bilateral_symmetry"] = {
        "status": status_from_messages(
            symmetry_fails, symmetry_warns, not_run=coverage_not_run
        ),
        "failures": sorted(set(symmetry_fails)),
        "warnings": sorted(set(symmetry_warns)),
    }

    fail_statuses = {
        value["status"]
        for key, value in report["checks"].items()
        if key != "inventory"
        and isinstance(value, dict)
        and value.get("status") == "FAIL"
    }
    if fail_statuses:
        verdict = "STRUCTURE_FAIL"
    elif coverage_not_run:
        verdict = "INCOMPLETE"
    elif any(
        value.get("status") == "WARN"
        for value in report["checks"].values()
        if isinstance(value, dict)
    ):
        verdict = "STRUCTURE_WARN"
    else:
        verdict = "STRUCTURE_PASS"
    report["verdict"] = verdict
    return report


def render_markdown(report: dict[str, Any]) -> str:
    lines = [
        f"# Rig compatibility report: {report['verdict']}",
        "",
        f"Scope: {report['scope']}",
        "",
        f"Claim applies to: {report['claim_scope']}.",
        "",
        "## Inventory",
        "",
        "| Metric | Source | Target |",
        "| --- | ---: | ---: |",
    ]
    source_counts = report["source"]["counts"]
    target_counts = report["target"]["counts"]
    for key in (
        "total_nodes",
        "deform",
        "helper",
        "control",
        "end",
        "deforms_mesh",
        "roots",
        "max_depth",
        "verified_semantics",
    ):
        lines.append(f"| {key} | {source_counts.get(key)} | {target_counts.get(key)} |")

    scoped = report["scope_inventory"]
    lines.extend(
        [
            "",
            "### Requested-scope inventory",
            "",
            "| Metric | Count |",
            "| --- | ---: |",
            f"| Target required articulations | {scoped['target_required_articulations']} |",
            f"| Mapped source articulations | {scoped['mapped_source_articulations']} |",
            "| Intermediate source nodes on mapped paths | "
            f"{scoped['intermediate_source_nodes_on_mapped_paths']} |",
            f"| Source nodes relevant to scope | {scoped['source_nodes_relevant_to_scope']} |",
        ]
    )

    lines.extend(["", "## Checks", "", "| Layer | Status |", "| --- | --- |"])
    for name, check in report["checks"].items():
        lines.append(f"| {name} | {check.get('status', 'NOT_RUN')} |")

    coverage = report["checks"]["semantic_coverage"]
    if coverage.get("missing"):
        lines.extend(
            [
                "",
                "## Missing required targets",
                "",
                *[f"- {name}" for name in coverage["missing"]],
            ]
        )

    failures: list[str] = []
    warnings: list[str] = []
    for check in report["checks"].values():
        failures.extend(check.get("failures", []))
        warnings.extend(check.get("warnings", []))
    if failures:
        lines.extend(["", "## Failures", "", *[f"- {item}" for item in failures]])
    if warnings:
        lines.extend(["", "## Warnings", "", *[f"- {item}" for item in warnings]])
    if report["evidence_gaps"]:
        lines.extend(
            [
                "",
                "## Evidence gaps",
                "",
                *[f"- {item}" for item in report["evidence_gaps"]],
            ]
        )

    lines.extend(["", "## Hierarchy paths", ""])
    if report["mapping_results"]:
        lines.extend(
            [
                "| Target edge | Source path | Relation | Status |",
                "| --- | --- | --- | --- |",
            ]
        )
        for item in report["mapping_results"]:
            target_edge = " -> ".join(item["target_edge"])
            source_path = " -> ".join(item.get("source_path", [])) or "not available"
            lines.append(
                f"| {target_edge} | {source_path} | "
                f"{item.get('relation', '')} | {item.get('status', '')} |"
            )
    else:
        lines.append("NOT_RUN")
    return "\n".join(lines) + "\n"


def main() -> int:
    args = parse_args()
    default_target = (
        Path(__file__).resolve().parent.parent / "assets" / "smplx-articulated-rig.json"
    )
    target_path = args.target or default_target
    try:
        source = validate_manifest(args.source, "source")
        target = validate_manifest(target_path, "target")
        report = compare(source, target, args.mapping, args.scope)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    output = (
        json.dumps(report, indent=2, sort_keys=True) + "\n"
        if args.format == "json"
        else render_markdown(report)
    )
    if args.output:
        args.output.write_text(output, encoding="utf-8")
    else:
        print(output, end="")

    if report["verdict"] == "STRUCTURE_FAIL":
        return 1
    if report["verdict"] == "INCOMPLETE":
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
