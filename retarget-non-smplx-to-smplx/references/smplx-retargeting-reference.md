# SMPL-X Retargeting Reference

## Contents

1. [Authoritative implementation notes](#authoritative-implementation-notes)
2. [Articulated pose contract](#articulated-pose-contract)
3. [Canonical semantic hierarchy](#canonical-semantic-hierarchy)
4. [Transform conventions](#transform-conventions)
5. [Mapping policies](#mapping-policies)
6. [Root motion and scale](#root-motion-and-scale)
7. [Validation metrics](#validation-metrics)
8. [Failure diagnosis](#failure-diagnosis)

## Authoritative implementation notes

Use the official [SMPL-X implementation](https://github.com/vchoutas/smplx) and the model files obtained under their applicable license. The implementation exposes named arguments for global orientation, body pose, hands, jaw, eyes, translation, shape, and expression. Prefer those named fields over an undocumented flat vector.

The official model code describes 21 body joints after the root, 15 joints per hand, and 3 face joints (jaw plus two eyes). It builds `full_pose` with 55 axis-angle rotations, or 165 scalars, in this order:

```text
global_orient (1)
body_pose (21)
jaw_pose (1)
leye_pose (1)
reye_pose (1)
left_hand_pose (15)
right_hand_pose (15)
```

This packed pose order is not the same thing as every returned `joints` array. The implementation can append vertex-selected joints and facial landmarks or apply a `joint_mapper`. Inspect the actual model and mapper before indexing returned joints.

The implementation uses axis-angle inputs by default. A layer can accept rotation matrices when `pose2rot=False`. The code adds a hand mean unless `flat_hand_mean=True`; zero hand parameters therefore do not always mean a geometrically flat hand.

## Articulated pose contract

Use these shapes for a sequence of `T` frames when hands are not PCA-compressed:

| Field | Shape | Meaning |
| --- | --- | --- |
| `global_orient` | `[T, 3]` | Pelvis-centered global axis-angle rotation |
| `body_pose` | `[T, 63]` | 21 local body joint rotations |
| `jaw_pose` | `[T, 3]` | Local jaw rotation |
| `leye_pose` | `[T, 3]` | Local left-eye rotation |
| `reye_pose` | `[T, 3]` | Local right-eye rotation |
| `left_hand_pose` | `[T, 45]` | 15 local left-hand rotations |
| `right_hand_pose` | `[T, 45]` | 15 local right-hand rotations |
| `transl` | `[T, 3]` | Model translation in declared units |
| `betas` | `[1, B]` or `[T, B]` | Identity shape; keep constant over the clip |
| `expression` | `[T, E]` | Expression coefficients, solved separately |

Record `B`, `E`, `use_pca`, `num_pca_comps`, `flat_hand_mean`, gender, age, model file/version, dtype, units, axes, and frame rate. Consumers vary in whether they broadcast `[1, B]`; make the choice explicit.

Within `body_pose`, use this semantic order:

```text
left_hip, right_hip, spine1,
left_knee, right_knee, spine2,
left_ankle, right_ankle, spine3,
left_foot, right_foot, neck,
left_collar, right_collar, head,
left_shoulder, right_shoulder,
left_elbow, right_elbow,
left_wrist, right_wrist
```

Within each hand, use:

```text
index1, index2, index3,
middle1, middle2, middle3,
pinky1, pinky2, pinky3,
ring1, ring2, ring3,
thumb1, thumb2, thumb3
```

Prefix hand names with `left_` or `right_` in a semantic map.

## Canonical semantic hierarchy

The retarget map uses this hierarchy:

```text
pelvis
├── left_hip ─ left_knee ─ left_ankle ─ left_foot
├── right_hip ─ right_knee ─ right_ankle ─ right_foot
└── spine1 ─ spine2 ─ spine3
    ├── neck ─ head
    │   ├── jaw
    │   ├── left_eye
    │   └── right_eye
    ├── left_collar ─ left_shoulder ─ left_elbow ─ left_wrist
    │   ├── left_index1 ─ left_index2 ─ left_index3
    │   ├── left_middle1 ─ left_middle2 ─ left_middle3
    │   ├── left_pinky1 ─ left_pinky2 ─ left_pinky3
    │   ├── left_ring1 ─ left_ring2 ─ left_ring3
    │   └── left_thumb1 ─ left_thumb2 ─ left_thumb3
    └── right_collar ─ right_shoulder ─ right_elbow ─ right_wrist
        ├── right_index1 ─ right_index2 ─ right_index3
        ├── right_middle1 ─ right_middle2 ─ right_middle3
        ├── right_pinky1 ─ right_pinky2 ─ right_pinky3
        ├── right_ring1 ─ right_ring2 ─ right_ring3
        └── right_thumb1 ─ right_thumb2 ─ right_thumb3
```

Treat toe tips, heels, fingertips, ears, nose, face-contour points, and similar outputs as landmarks rather than articulated pose joints unless the target implementation proves otherwise.

## Transform conventions

Write down all choices before coding:

- row versus column vectors;
- pre- versus post-multiplication;
- local transform definition and parent composition order;
- right- versus left-handed coordinates;
- world up and character forward axes;
- degrees versus radians;
- quaternion order (`wxyz` or `xyzw`);
- active versus passive rotation interpretation;
- bind pose versus inverse-bind matrices;
- centimeters, meters, or another unit.

Use a 3-by-3 orthonormal basis conversion `C` with determinant `+1` for rotations. Convert a world rotation as `C R C^-1` under the common active, column-vector convention. Do not repair a handedness change by accepting a reflection matrix as a rotation; include the required axis sign change in the complete coordinate conversion and verify determinants afterward.

For each mapped joint, compute a rest-frame alignment `Q`. The exact expression depends on how joint frames are stored. Validate the implementation with synthetic +X, +Y, and +Z rotations on one joint at a time. A correct rest overlay is necessary but does not prove the animated multiplication order.

Maintain rotations as matrices or unit quaternions during solving. Normalize quaternions, choose consecutive signs so their dot product is non-negative, and convert to axis-angle only at the SMPL-X boundary. Avoid Euler filtering as a substitute for fixing a bad frame conversion.

## Mapping policies

### Different spine counts

When one source spine joint drives multiple SMPL-X joints, decompose its relative rotation into swing and twist or use a quaternion logarithm. Apply normalized distribution weights whose sum is 1 over `spine1`, `spine2`, and `spine3`. Tune weights from landmark error and visual shoulder stability, not from joint names.

When multiple source spine joints drive fewer target joints, compose their relative rotations in hierarchy order before expressing the result in the target local frame.

### Clavicles and shoulders

Preserve clavicle elevation/protraction separately from upper-arm swing when the source exposes both. If it does not, solve clavicle and shoulder jointly from shoulder, elbow, and wrist directions. Limit clavicle contribution gradually instead of hard-clamping a single axis.

### Twist/helper bones

Exclude non-deforming controls. For deforming twist bones, accumulate their net rotation into the anatomical parent or use them to estimate axial twist. Do not add target joints that do not exist in SMPL-X. Validate forearm pronation and upper-arm axial rotation using mesh deformation, not only joint locations.

### Missing joints

Use `neutral` for optional unmapped joints. Synthesize required intermediate joints from the nearest mapped ancestor and descendant, or use an IK solve with documented weights. Never fill a missing rotation by copying the parent's local rotation; that doubles motion down the chain.

### Fingers

Retarget finger chains by semantics and observed curl direction. Thumb bases often use a different local-axis orientation from other fingers. Use separate rest-frame corrections for every phalanx. If the source has one curl control, distribute it over the three target joints and validate fingertip paths.

### Face

Jaw and eye rotations can be retargeted as joints. Expression coefficients are model-space deformations and require a calibrated fitting objective. Keep them at zero or a declared neutral value when no fit is available.

## Root motion and scale

Compute uniform scale robustly:

```text
s = median(
  target_thigh / source_thigh,
  target_shin / source_shin,
  target_upper_arm / source_upper_arm,
  target_forearm / source_forearm
)
```

Omit missing or unreliable segments and reject ratios that are clear outliers. Use bind-pose joint centers in one coordinate frame. Do not use mesh bounding-box height when hair, shoes, props, or crouched calibration poses are present.

For source root position `p_s(t)`, initial position `p_s(0)`, basis conversion `C`, target initial pelvis `p_t(0)`, and unit/anthropometric scale `s`, a common relative policy is:

```text
p_t(t) = p_t(0) + s * C * (p_s(t) - p_s(0))
```

Adjust the formula only when absolute placement is required. SMPL-X global rotation is pelvis-centered; converting rotation as though the origin were the floor or world origin produces an orbiting offset.

## Validation metrics

Set tolerances from the target scale and downstream use. Suggested starting gates are:

| Check | Suggested starting tolerance |
| --- | --- |
| Rotation orthogonality `||R^T R - I||_F` | `< 1e-4` |
| Rotation determinant | `abs(det(R) - 1) < 1e-4` |
| Quaternion norm | `abs(||q|| - 1) < 1e-5` |
| Constant target bone length drift | `< 0.1%` of bind length |
| Calibration-pose joint error | `< 1%` of target body height for core joints |
| Planted-foot horizontal slip | `< 1%` of target leg length per contact |
| Ground penetration | `< 0.5%` of target leg length |

Also report:

- maximum and percentile joint-position error after forward kinematics;
- maximum frame-to-frame geodesic rotation change per joint;
- root displacement and speed error after scale conversion;
- contact slip per stance interval;
- frames with joint-limit or self-intersection warnings;
- any joints using `distributed`, `ik`, `neutral`, or `ignore` modes.

Use thresholds as release criteria only after the team agrees that they fit the application. Real-time control, offline rendering, and dataset conversion often need different tolerances.

## Failure diagnosis

| Symptom | Likely cause | First check |
| --- | --- | --- |
| Mirrored motion | Handedness or left/right mapping error | Basis determinant and semantic map |
| Correct rest pose, wrong bends | Rest-frame multiplication order or joint axis error | Single-axis unit test |
| Limbs spiral | Euler conversion or unhandled twist bones | Quaternion continuity and twist policy |
| Shoulders collapse | Clavicle omitted or upper arm mapped directly | Clavicle/shoulder distribution |
| Feet skate | Root scale error or no contact solve | Segment scale ratios and stance detector |
| Character orbits while turning | Pelvis-centered global rotation mishandled | Root pivot and initial offset |
| Fingers curl sideways | Thumb/finger axis assumptions | Per-phalanx rest corrections |
| Hands differ at zero pose | SMPL-X hand mean/PCA settings | `flat_hand_mean`, `use_pca`, and means |
| Mesh shape changes per frame | Animated `betas` or joint scale | Identity parameter and scale channels |
| Correct DCC result, wrong export | Exporter axis/unit conversion | Re-import and compare baked transforms |
