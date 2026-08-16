---
name: retarget-non-smplx-to-smplx
description: Retarget animation from an arbitrary non-SMPL-X humanoid skeleton to an SMPL-X target or SMPL-X parameter sequence. Use for FBX, BVH, glTF, USD, Blender, Maya, Unity, Unreal, motion-capture, or custom-rig workflows that require semantic joint mapping, rest-pose and coordinate conversion, root-motion scaling, twist or missing-joint handling, hand and face policy, contact cleanup, or retargeting validation.
---

# Retarget Non-SMPL-X to SMPL-X

Produce a reproducible retarget rather than copying bone rotations by name. Treat the source motion, source bind pose, target SMPL-X shape, coordinate conventions, and export format as an explicit contract.

## Gather the inputs

Collect or derive:

- the source skeleton, bind/rest pose, animated clip, frame rate, units, handedness, up axis, forward axis, and rotation convention;
- the SMPL-X model variant, fixed `betas`, hand configuration (`use_pca` and `flat_hand_mean`), and target rest pose;
- the intended output: an animated SMPL-X skeleton or named SMPL-X parameter tensors;
- whether body, root motion, hands, jaw, eyes, expressions, and ground contacts are in scope.

Do not infer a source joint from its name alone. Confirm it from hierarchy, bind position, child direction, and a one-joint rotation test. Preserve original files and write generated artifacts separately.

Read [references/smplx-retargeting-reference.md](references/smplx-retargeting-reference.md) before implementing joint order, transform conversion, packing, hierarchy-mismatch policy, or validation thresholds.

## Choose the coverage

Use one of these levels:

- **Body-only:** retarget pelvis plus the 21 SMPL-X body joints; keep hands, jaw, and eyes at the configured mean or neutral pose.
- **Body and hands:** additionally retarget 15 articulated joints per hand. Do not confuse fingertip landmarks with articulated joints.
- **Full articulated pose:** additionally retarget jaw and both eyes. Treat expression coefficients as a separate calibrated solve, not as bone rotations.

## Follow the procedure

### 1. Write the contract

Record source and target units, coordinate frames, matrix convention, quaternion order, rest-pose frame, frame rate, clip range, ground plane, root policy, target model settings, and output fields. Stop on ambiguous handedness or an unknown bind pose.

### 2. Inventory and map the rigs

Export each joint's name, parent, bind local/global transforms, bone length, and deform/helper status. Copy `assets/joint-map-template.csv` into the job output and fill it semantically.

Use `direct` for one-to-one mapping, `distributed` for rotation split over targets, `ik` for an end-effector solve, `neutral` for an intentionally unmapped target, and `ignore` only for an excluded target.

Validate the work-in-progress and release maps:

```bash
python scripts/validate_joint_map.py path/to/joint-map.csv --allow-unmapped
python scripts/validate_joint_map.py path/to/joint-map.csv
```

### 3. Canonicalize the rigs

Convert both rigs into one working coordinate frame with explicit matrices. Apply uniform unit scale once at the scene/root boundary. Do not apply non-uniform scale to animated joints. Resample motion with time-aware interpolation when frame rates differ.

Create a shared calibration stance while preserving both bind poses. Prefer the target's actual SMPL-X zero/mean pose over a guessed T-pose.

### 4. Compute rest-frame corrections

Use matrices or normalized quaternions internally. For the common active, column-vector convention, start from:

```text
D_source(t) = inverse(R_source_rest) * R_source(t)
D_target(t) = Q * D_source(t) * inverse(Q)
R_target(t) = R_target_rest * D_target(t)
```

Here `Q` aligns source-local axes to target-local axes. Adapt multiplication order to the host convention and prove it with positive X/Y/Z single-joint tests. When a source hierarchy skips a target joint, solve relative to the nearest mapped ancestor in global space, then reconstruct target locals.

### 5. Transfer root motion

Convert global orientation through the world-basis conversion and account for the SMPL-X pelvis rotation center. Remove initial source offset unless absolute placement is required.

Estimate one translation scale as the median of reliable target/source thigh, shin, upper-arm, and forearm length ratios. Reject outliers. Keep `betas` and target bone lengths fixed; do not reproduce source proportions with animated scale.

### 6. Resolve hierarchy mismatches

- Distribute torso rotation over `spine1`, `spine2`, and `spine3` when the source has fewer spine joints.
- Fold helper twist motion into the nearest anatomical SMPL-X parent or use it to estimate swing/twist.
- Preserve bend mainly on knees and elbows; clamp only after proving axis conventions.
- Split shoulder-girdle motion between collar and shoulder to avoid collapsed shoulders.
- Add foot or hand IK only after rotation transfer is stable.

### 7. Handle hands and face

Map each finger as a three-joint chain. Distribute curl when the source has fewer phalanges. Retain the configured SMPL-X hand mean when no finger motion exists. Use `use_pca=False` for direct 15-joint hand rotations, or explicitly project into a selected PCA basis.

Map jaw and eyes only from equivalent controls. Fit `expression` coefficients against calibrated shared landmarks or vertices; do not translate blendshape names blindly.

### 8. Add contact cleanup

Detect stance from low foot velocity and near-ground height. Pin ankle/foot goals during stance, solve leg IK, and blend at contact boundaries. Keep the base and contact-cleaned retargets separately comparable.

### 9. Export

For named SMPL-X tensors, emit `global_orient [T,3]`, `body_pose [T,63]`, `transl [T,3]`, and fixed `betas`. When in scope, emit uncompressed `left_hand_pose [T,45]`, `right_hand_pose [T,45]`, `jaw_pose [T,3]`, `leye_pose [T,3]`, and `reye_pose [T,3]`.

Keep fields named unless a consumer requires the official 165-scalar `full_pose` order. Document model version, gender, coefficient counts, `use_pca`, `flat_hand_mean`, units, axes, and frame rate. For skeletal export, keep SMPL-X bind transforms unchanged and re-import the baked clip for comparison.

### 10. Validate

Require:

1. **Structural:** the strict map validator passes; all values are finite; rotation determinants are near +1; target bone lengths and `betas` remain constant.
2. **Pose:** calibration-pose error is within the agreed threshold; axis tests bend expected limbs; left/right joints are correct.
3. **Motion:** quaternion signs are continuous; no one-frame spikes occur; ground penetration and contact slip meet tolerance; root speed and facing match after conversion.
4. **Visual:** compare rest pose, deepest crouch, widest arm pose, fastest turn, and at least two contacts from front, side, and perspective views.

Do not declare success from one overlay frame.

## Deliverables

Return:

- the retarget contract and completed joint map;
- rest-frame corrections or reproducible construction code;
- base and optional contact-cleaned outputs;
- the target skeletal clip or named SMPL-X tensors;
- a validation report with metrics, diagnostic frames, exceptions, and reproduction commands.

Do not redistribute license-restricted SMPL-X model files. Provide acquisition instructions and expected paths instead.
