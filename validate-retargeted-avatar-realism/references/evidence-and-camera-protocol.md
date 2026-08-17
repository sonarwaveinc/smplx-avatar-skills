# Evidence and camera protocol

## Contents

1. Evidence package
2. Synchronization
3. Camera tiers
4. Observation discipline
5. Evidence sufficiency

## Evidence package

Record source and target asset identity, motion identifier, evaluated interval, frame rate, resampling, camera description, playback speed, ground plane, framing, and post-processing. Prefer synchronized side-by-side playback. If proportions differ, match intended production framing rather than forcing identical pixel coordinates.

## Synchronization

Confirm that the same motion event occurs at corresponding times. Use first movement, heel contact, turn initiation, or head-turn onset as anchors. Report temporal offsets instead of silently realigning clips. If alignment cannot be established, mark timing and phase comparisons `INCOMPLETE_EVIDENCE`.

## Camera tiers

### Tier 1: production evidence

Use for every evaluated motion. Reproduce the camera through which users experience the conversational avatar. The normal-speed production view determines the product-facing verdict.

### Tier 2: focused crop or one diagnostic view

Use only to resolve an observed or suspected defect. A crop from sufficiently detailed footage is not a new render.

| Question | Minimum useful evidence |
| --- | --- |
| Face, jaw, blink, gaze | production view or head-and-shoulders crop |
| Head roll/yaw/pitch | front three-quarter; side if pitch is ambiguous |
| Spine forward tilt | side |
| Spine lateral tilt | front or rear |
| Spine axial rotation | three-quarter or skeletal data |
| Varus/valgus and bilateral alignment | front full body |
| Knee hyperextension | side full body |
| Foot contact and sliding | full body with visible ground |
| Turn path and support | full body; top view only if still ambiguous |

### Tier 3: release diagnostics

Use full-body views for a compact locomotion set: idle, start, straight walk, stop, left turn, right turn, and 180-degree turn. Do not require every diagnostic angle for every clip.

## Observation discipline

1. Watch the source alone and record its baseline.
2. Watch the target alone and record obvious plausibility issues.
3. Compare synchronized source and target at normal speed.
4. Use slow motion to localize an issue, not to inflate imperceptible differences.
5. Step frames around contacts, turn initiation, expression changes, and visible discontinuities.
6. State observation before interpretation.
7. Use `NOT_OBSERVABLE` when occlusion, framing, resolution, or projection prevents a conclusion.

Do not infer depth or axial rotation confidently from a single frontal view. Do not claim foot contact quality from a bust shot. Do not infer a physical center of mass from mesh pixels.

## Evidence sufficiency

Evidence is sufficient for a scoped production verdict when the clips are synchronized, production framing is represented, the relevant region is visible, the motion contains the evaluated event, and playback treatment is documented.

Request one targeted additional view when it could change the verdict. Otherwise record the limitation rather than expanding the test matrix.
