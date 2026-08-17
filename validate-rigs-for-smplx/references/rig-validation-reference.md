# Rig Validation Reference

## Contents

1. [What this validation proves](#what-this-validation-proves)
2. [What counts as an SMPL-X articulated transform](#what-counts-as-an-smpl-x-articulated-transform)
3. [Exact canonical structure](#exact-canonical-structure)
4. [Rig manifest schema](#rig-manifest-schema)
5. [Semantic mapping evidence](#semantic-mapping-evidence)
6. [Validation layers](#validation-layers)
7. [Verdict rules](#verdict-rules)
8. [Known limitations](#known-limitations)

## What this validation proves

The procedure tests static structural compatibility. It can establish whether two skeletons have:

- internally valid hierarchies;
- sufficient anatomical semantics for a requested scope;
- parent-child paths that preserve anatomical ancestry;
- explicit topology mismatches;
- comparable bind evidence and coordinate metadata.

It cannot prove that a particular rotation-transfer formula, DCC retargeter, optimizer, or IK pass will produce acceptable animation. Treat STRUCTURE_PASS as permission to design and test a retargeting experiment, not as animation validation.

Bone count alone is descriptive. A 65-node source rig may still cover a 55-transform SMPL-X target when ten nodes are helpers. A 55-node source rig may be incompatible when branches or semantics differ.

## What counts as an SMPL-X articulated transform

The official SMPL-X implementation defines 54 non-root pose joints: 21 body, 30 hand, and 3 face joints. The global pelvis orientation adds one root transform, so full articulated pose contains 55 rotations and 165 axis-angle scalars.

Use these scope counts:

| Scope | Included groups | Articulated transforms |
| --- | --- | ---: |
| body | pelvis plus 21 body joints | 22 |
| body-hands | body plus 15 joints per hand | 52 |
| full | body-hands plus jaw and two eyes | 55 |

Do not count returned landmarks as bones. The model can append vertex-selected joints and facial landmarks to its returned joints array. A joint mapper can also reorder or replace returned points.

The official model code packs full pose as global orientation, 21 body joints, jaw, left eye, right eye, 15 left-hand joints, and 15 right-hand joints. The actual licensed model file supplies kintree_table; that table is authoritative for an instantiated target. The bundled canonical manifest encodes the expected standard hierarchy and must be checked against an actual target export when certainty matters.

Primary references:

- [Official SMPL-X repository](https://github.com/vchoutas/smplx)
- [Official body model implementation](https://github.com/vchoutas/smplx/blob/main/smplx/body_models.py)
- [Official joint-name definitions](https://github.com/vchoutas/smplx/blob/main/smplx/joint_names.py)

## Exact canonical structure

The full-pose index below is the rotation index, not an index into every returned joints array.

| Full-pose index | Joint | Parent | Group | Named field index |
| ---: | --- | --- | --- | --- |
| 0 | pelvis | — | body | global_orient[0] |
| 1 | left_hip | pelvis | body | body_pose[0] |
| 2 | right_hip | pelvis | body | body_pose[1] |
| 3 | spine1 | pelvis | body | body_pose[2] |
| 4 | left_knee | left_hip | body | body_pose[3] |
| 5 | right_knee | right_hip | body | body_pose[4] |
| 6 | spine2 | spine1 | body | body_pose[5] |
| 7 | left_ankle | left_knee | body | body_pose[6] |
| 8 | right_ankle | right_knee | body | body_pose[7] |
| 9 | spine3 | spine2 | body | body_pose[8] |
| 10 | left_foot | left_ankle | body | body_pose[9] |
| 11 | right_foot | right_ankle | body | body_pose[10] |
| 12 | neck | spine3 | body | body_pose[11] |
| 13 | left_collar | spine3 | body | body_pose[12] |
| 14 | right_collar | spine3 | body | body_pose[13] |
| 15 | head | neck | body | body_pose[14] |
| 16 | left_shoulder | left_collar | body | body_pose[15] |
| 17 | right_shoulder | right_collar | body | body_pose[16] |
| 18 | left_elbow | left_shoulder | body | body_pose[17] |
| 19 | right_elbow | right_shoulder | body | body_pose[18] |
| 20 | left_wrist | left_elbow | body | body_pose[19] |
| 21 | right_wrist | right_elbow | body | body_pose[20] |
| 22 | jaw | head | face | jaw_pose[0] |
| 23 | left_eye | head | face | leye_pose[0] |
| 24 | right_eye | head | face | reye_pose[0] |
| 25 | left_index1 | left_wrist | left_hand | left_hand_pose[0] |
| 26 | left_index2 | left_index1 | left_hand | left_hand_pose[1] |
| 27 | left_index3 | left_index2 | left_hand | left_hand_pose[2] |
| 28 | left_middle1 | left_wrist | left_hand | left_hand_pose[3] |
| 29 | left_middle2 | left_middle1 | left_hand | left_hand_pose[4] |
| 30 | left_middle3 | left_middle2 | left_hand | left_hand_pose[5] |
| 31 | left_pinky1 | left_wrist | left_hand | left_hand_pose[6] |
| 32 | left_pinky2 | left_pinky1 | left_hand | left_hand_pose[7] |
| 33 | left_pinky3 | left_pinky2 | left_hand | left_hand_pose[8] |
| 34 | left_ring1 | left_wrist | left_hand | left_hand_pose[9] |
| 35 | left_ring2 | left_ring1 | left_hand | left_hand_pose[10] |
| 36 | left_ring3 | left_ring2 | left_hand | left_hand_pose[11] |
| 37 | left_thumb1 | left_wrist | left_hand | left_hand_pose[12] |
| 38 | left_thumb2 | left_thumb1 | left_hand | left_hand_pose[13] |
| 39 | left_thumb3 | left_thumb2 | left_hand | left_hand_pose[14] |
| 40 | right_index1 | right_wrist | right_hand | right_hand_pose[0] |
| 41 | right_index2 | right_index1 | right_hand | right_hand_pose[1] |
| 42 | right_index3 | right_index2 | right_hand | right_hand_pose[2] |
| 43 | right_middle1 | right_wrist | right_hand | right_hand_pose[3] |
| 44 | right_middle2 | right_middle1 | right_hand | right_hand_pose[4] |
| 45 | right_middle3 | right_middle2 | right_hand | right_hand_pose[5] |
| 46 | right_pinky1 | right_wrist | right_hand | right_hand_pose[6] |
| 47 | right_pinky2 | right_pinky1 | right_hand | right_hand_pose[7] |
| 48 | right_pinky3 | right_pinky2 | right_hand | right_hand_pose[8] |
| 49 | right_ring1 | right_wrist | right_hand | right_hand_pose[9] |
| 50 | right_ring2 | right_ring1 | right_hand | right_hand_pose[10] |
| 51 | right_ring3 | right_ring2 | right_hand | right_hand_pose[11] |
| 52 | right_thumb1 | right_wrist | right_hand | right_hand_pose[12] |
| 53 | right_thumb2 | right_thumb1 | right_hand | right_hand_pose[13] |
| 54 | right_thumb3 | right_thumb2 | right_hand | right_hand_pose[14] |

The canonical graph has one root, pelvis. Body branches are:

~~~text
pelvis
├── left_hip -> left_knee -> left_ankle -> left_foot
├── right_hip -> right_knee -> right_ankle -> right_foot
└── spine1 -> spine2 -> spine3
    ├── neck -> head -> jaw / left_eye / right_eye
    ├── left_collar -> left_shoulder -> left_elbow -> left_wrist
    └── right_collar -> right_shoulder -> right_elbow -> right_wrist
~~~

Each wrist has five three-joint finger chains in index, middle, pinky, ring, thumb order.

## Rig manifest schema

Use schema_version 1.0. A manifest contains rig metadata and a bones array.

### Required rig metadata

| Field | Meaning |
| --- | --- |
| name | Stable human-readable identifier |
| source_path | Original file path when available |
| source_hash | File hash or unknown |
| source_format | FBX, BVH, glTF, USD, blend, Maya, or other |
| exporter | Tool, version, and export method |
| units | meters, centimeters, or explicit unit |
| handedness | right or left |
| up_axis | signed axis such as +Y |
| forward_axis | signed axis such as +Z |
| rest_pose | zero, bind, A, T, or documented custom pose |
| rest_pose_frame | frame/time or named bind source |

Use the literal value unknown when evidence is unavailable. Do not omit uncertainty.

### Bone fields

| Field | Required | Meaning |
| --- | --- | --- |
| name | yes | Unique node name |
| parent | yes | Parent name or null for the root |
| semantic | recommended | Anatomical role or unknown |
| kind | yes | deform, helper, control, or end |
| deforms_mesh | yes | Whether skin weights use the node |
| group | recommended | body, left_hand, right_hand, face, or other |
| source_index | recommended | Stable index from the source API |
| head | optional | Bind-space 3-vector |
| tail | optional | Bind-space 3-vector |
| local_matrix | optional | Bind local transform as 16 row-major values |
| notes | optional | Exporter-specific evidence |

Export every skeleton node. Do not pre-delete helpers before inventory, because intermediate nodes are needed to explain hierarchy paths.

Keep scene transforms outside the skeleton manifest unless they are actual ancestors of the animated root. If a scene node carries root motion, record that fact explicitly.

## Semantic mapping evidence

Use assets/semantic-map-template.csv. Required columns are:

| Column | Meaning |
| --- | --- |
| source_bone | Exact source manifest name; blank only for synthesize or neutral |
| target_bone | Exact target manifest name |
| relation | exact, ancestor-bridge, distribute, synthesize, or neutral |
| evidence | Hierarchy, bind location, child direction, skin influence, or isolated test |
| notes | Ambiguity or required follow-up |

Interpret relations as follows:

- exact: one source articulation corresponds to one target articulation.
- ancestor-bridge: mapped anatomical endpoints agree but extra source nodes lie between them.
- distribute: one source articulation would have to drive multiple targets.
- synthesize: the target articulation has no direct source node.
- neutral: the requested output intentionally leaves this target unmoved.

A target in the requested scope with neutral or no mapping fails semantic coverage. Distribute and synthesize are structural warnings because they require a later method decision.

## Validation layers

### Manifest integrity

Fail on duplicate names, nonexistent parents, multiple roots, cycles, disconnected nodes, invalid kinds, malformed vectors/matrices, or non-finite values.

### Inventory

Report counts by kind and group, root count, maximum depth, left/right counts, and semantic count. Do not fail merely because total counts differ.

### Semantic coverage

For the requested target scope, require every canonical target semantic to have a mapping. Report exact missing joints. Verify that one source joint is not silently assigned to unrelated target branches.

### Hierarchy-path consistency

For every mapped target edge parent -> child:

1. Find the mapped source parent and child.
2. Confirm the source parent is an ancestor of the source child.
3. Count intermediate source nodes.
4. Compare the mapping relation with the observed path.
5. Fail on reversed ancestry or cross-branch mapping.
6. Warn on unacknowledged intermediate nodes or synthesis/distribution.

An extra twist node between source elbow and wrist is usually an ancestor bridge. A source wrist mapped below a finger is ancestry reversal and must fail.

### Coordinate metadata

Pass when source and target axes, handedness, and units agree and are known. Warn when they differ but are explicit. Mark NOT_RUN when either is unknown.

### Bind geometry

Run only when both manifests have finite head/tail data for mapped bones.

Compute each nonzero bone length and mapped target/source ratio. Report the median ratio, minimum, maximum, and robust spread. Large spread is evidence that one uniform scale will not align all chains, but it is not automatically a topology failure.

Check zero-length bones, bilateral length differences, negative or singular matrix determinants, and rest-pose direction differences. Never compare raw coordinates until axes and units are known.

### Bilateral symmetry

Compare the presence and mapping status of left/right semantic pairs. Fail on crossed mappings. Warn when only one side is missing, bridged, or synthesized.

## Verdict rules

| Verdict | Rule |
| --- | --- |
| STRUCTURE_PASS | Manifests are valid, every required target semantic is mapped, and all mapped ancestry is consistent without unresolved structural relations |
| STRUCTURE_WARN | Coverage and ancestry are viable, but bridges, distribution, synthesis, explicit coordinate conversion, or significant geometry differences remain |
| STRUCTURE_FAIL | A manifest is invalid, a required target is unmapped, ancestry reverses, branches cross, or roots are structurally contradictory |
| INCOMPLETE | A required manifest, requested scope, or semantic evidence is absent, so coverage or ancestry cannot be evaluated |

Each layer must retain PASS, WARN, FAIL, or NOT_RUN even when the overall verdict is known. Evidence gaps belong in the report.

The structural verdict applies to the supplied manifests. Report asset provenance separately. If paths, hashes, or exporter identity are absent, label the claim as applying to manifest descriptions only; do not extend it to a real FBX, blend file, or instantiated SMPL-X asset.

## Known limitations

- The bundled SMPL-X manifest contains topology and pose-field order, not shape-dependent bind positions.
- An instantiated target export is required for bone lengths, axes, units, and rest matrices.
- Control-rig relationships, constraints, skin weights, and animation channels need additional fields or DCC inspection.
- A static manifest cannot reveal rotation-order bugs, gimbal behavior, contact quality, or animation discontinuities.
- Name-based automatic matching is acceptable only when both manifests already contain verified semantics. It is not anatomical evidence by itself.
- Full-manifest counts and requested-scope counts answer different questions. Always show both.
