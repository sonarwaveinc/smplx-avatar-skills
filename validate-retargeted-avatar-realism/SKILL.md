---
name: validate-retargeted-avatar-realism
description: Compare synchronized source and retargeted avatar motion for perceptual fidelity and biomechanical realism, especially conversational avatars and locomotion. Use for paired source/target videos, renders, image sequences, or joint trajectories when evaluating idle, walking, starts, stops, turns, posture, apparent balance, pelvis-spine coordination, leg alignment, contacts, head and neck motion, gaze, facial expression, deformation, or temporal stability after retargeting.
---

# Validate Retargeted Avatar Realism

Judge whether a completed retarget preserves the source motion and looks plausible on the target. Keep this post-retarget evaluation separate from rig-topology compatibility.

## Apply the core rules

- Describe the source before judging the target.
- Evaluate fidelity to the source and target realism separately.
- Treat the production conversational camera as the primary evidence.
- Add diagnostic views only when required by a criterion or ambiguity.
- Report `NOT_OBSERVABLE`; never convert missing evidence into a pass.
- Use apparent balance for video-only evidence. Claim center-of-mass measurements only when valid mass and kinematic data exist.
- Respect source and target morphology. Do not assume straight legs, a motionless head, or identical silhouettes are universally correct.
- Attach every defect to a time range, view, body region, severity, confidence, and evidence statement.

## Gather the evidence

Request:

- synchronized source and target clips with matching motion intervals;
- motion name and intended behavior;
- frame rate, playback speed, and camera description;
- the real production conversational view;
- source and target reference-pose evidence;
- full-body diagnostic evidence only for locomotion, ground contact, balance, or lower-limb questions;
- optional joint transforms, ground-contact flags, or mass-model results.

Read [references/evidence-and-camera-protocol.md](references/evidence-and-camera-protocol.md) completely before deciding whether the evidence is sufficient.

## Run the evaluation

Select motion cases from [assets/motion-test-matrix.csv](assets/motion-test-matrix.csv). Use the core tier for routine validation, add release cases before delivery, and use extended cases only when relevant to the product. Do not infer that an untested case passed.

### 1. Define the claim scope

State which motions, time intervals, views, body regions, and evidence types the verdict covers. A close-up verdict must not imply that feet, contacts, or whole-body balance passed.

### 2. Run the normalization gate

Read [references/preflight-normalization.md](references/preflight-normalization.md) completely. Record source and target origin, skeleton root, ground plane, units, scale, axes, facing direction, reference pose, bind-pose provenance, and root-motion treatment in a copy of [assets/preflight-template.csv](assets/preflight-template.csv).

Stop with `SETUP_FAIL` when an unresolved normalization error contaminates the comparison. Mark missing preflight evidence `INCOMPLETE_EVIDENCE` and issue the final verdict `INCOMPLETE`.

### 3. Establish the source baseline

For each motion, describe only observable source behavior:

- action, direction, path, speed, cadence, and phase;
- posture, anatomical alignment, apparent stability, and weight transfer;
- existing foot sliding, jitter, deformation, asymmetry, or facial noise;
- head, gaze, expression, and conversational engagement;
- intentionally stylized or character-specific behavior.

Do not attribute an existing source defect to retargeting.

### 4. Compare target fidelity

Determine whether the target preserves source intent, timing, trajectory, phase, posture, coordination, gaze, expression, and stylistic detail. Describe the visible difference rather than inferring a cause.

### 5. Evaluate target realism

Read [references/biomechanics-observation-rubric.md](references/biomechanics-observation-rubric.md) completely. Inspect in this order:

1. task intent and root trajectory;
2. apparent balance, support, and weight transfer;
3. ground contacts;
4. pelvis and spine in sagittal, frontal, and transverse planes;
5. hip-knee-ankle alignment and leg curvature;
6. feet and foot progression;
7. shoulders, arms, and hands;
8. neck, head stabilization, and gaze;
9. jaw and facial expression;
10. mesh deformation and temporal continuity.

Use source-relative and target-relative judgments. A target can faithfully reproduce an implausible source defect, or look smooth while changing the source motion.

### 6. Escalate cameras economically

Always review the production view at normal speed. Use slow motion or frame stepping to locate a suspected defect. Add one view that can resolve the ambiguity:

- side for sagittal spine, neck, knee, or foot-contact questions;
- front or front three-quarter for symmetry, lateral tilt, varus/valgus, and gaze;
- full body for support, contact, root trajectory, or leg alignment;
- head-and-shoulders crop for gaze, jaw, expression, and facial stability.

Reserve rear and top views for targeted debugging. Do not multiply every motion by every camera.

### 7. Record findings

Copy [assets/observation-record-template.csv](assets/observation-record-template.csv). Create one row per distinct finding. Include source observation, target observation, fidelity status, realism status, defect labels, severity, confidence, and limitations.

Use:

- `PASS`: no material visible discrepancy in the reviewed evidence;
- `MINOR`: visible only in close inspection or slow motion;
- `MODERATE`: visible at normal speed but the action remains credible;
- `MAJOR`: clearly damages fidelity, stability, or plausibility;
- `CRITICAL`: unusable collapse, inversion, persistent instability, or corrupted motion;
- `NOT_OBSERVABLE`: the view cannot support a conclusion;
- `INCOMPLETE_EVIDENCE`: required material is absent or unsynchronized.

Do not average away a major or critical production-view defect.

### 8. Summarize by motion

Copy [assets/motion-summary-template.csv](assets/motion-summary-template.csv). Keep body-region findings visible and issue separate fidelity and realism conclusions.

Use a scoped final verdict:

- `ACCEPT`: no unresolved major or critical defect in the claimed production scope;
- `ACCEPT_WITH_WARNINGS`: only documented minor or moderate limitations remain;
- `REJECT`: a major or critical defect affects the production experience;
- `INCOMPLETE`: evidence cannot support the requested claim;
- `SETUP_FAIL`: normalization invalidates the comparison.

Run the deterministic completeness check:

~~~bash
python scripts/validate_observations.py \
  --preflight preflight.csv \
  --observations observations.csv \
  --summary summary.csv
~~~

The script validates evidence structure and verdict consistency; it does not decide whether motion looks realistic.

## Deliver the report

Return:

- evidence and claim scope;
- preflight normalization table;
- tested and untested motion cases;
- source baseline per motion;
- timestamped detailed findings;
- motion-by-region summary matrix;
- separate fidelity and realism conclusions;
- blocking defects and targeted diagnostic requests;
- explicit unobserved regions;
- a scoped verdict for the conversational production view.

Avoid medical diagnosis and universal anatomical claims. Describe visible kinematics, morphology, coordination, and deformation.
