# Biomechanics observation rubric

## Contents

1. Interpretation boundary
2. Balance and support
3. Pelvis, spine, and trunk
4. Lower limbs and leg curvature
5. Upper limbs
6. Head, neck, gaze, and face
7. Deformation and temporal behavior
8. Defect vocabulary
9. Sources

## Interpretation boundary

Use biomechanics to organize observations, not to diagnose pathology or enforce one ideal body. Compare the target against both the source motion and the target's reference morphology.

Video supports an assessment of apparent balance. A defensible center-of-mass trajectory requires body-segment mass properties and kinematics; a mesh centroid or pelvis position is not equivalent. Dynamic stability also depends on center-of-mass velocity relative to the changing base of support.

## Balance and support

Observe:

- which foot or feet form the apparent base of support;
- whether body mass appears to transfer toward the support side;
- whether a turn is initiated and recovered coherently;
- unsupported leaning, floating, abrupt lateral displacement, or corrective stepping;
- excessive vertical or lateral oscillation;
- coordination between root path, pelvis, support foot, and torso.

When computed data exist, keep CoM position, velocity, and support measures separate from the visual judgment.

## Pelvis, spine, and trunk

Evaluate motion in three planes:

- sagittal: pelvic tilt, trunk flexion/extension, forward or backward lean;
- frontal: pelvic obliquity and lateral trunk tilt;
- transverse: pelvis, lumbar, thoracic, and shoulder-girdle axial rotation.

Compare both global trunk orientation and trunk relative to pelvis. Observe distribution across spinal segments, pelvis-thorax phase, counter-rotation, rigidity, excessive curvature, segment snapping, compression, stretching, and left/right asymmetry.

Do not assume minimum movement is best. Natural gait includes coordinated pelvic, spinal, shoulder, neck, and head motion whose amplitude changes with speed and task.

## Lower limbs and leg curvature

First describe static source and target morphology, then examine dynamic change.

Observe:

- hip-knee-ankle alignment;
- genu varum or outward knee alignment;
- genu valgum or inward knee alignment;
- knee hyperextension or backward collapse;
- femoral internal/external rotation;
- tibial twisting;
- toe-in, neutral, or toe-out foot progression;
- knee tracking relative to the foot during loading;
- heel strike, flat-foot support, heel rise, toe-off, and swing clearance;
- planted-foot sliding, rotation, penetration, or hovering;
- bilateral consistency and intentional asymmetry.

Separate skeletal alignment, mesh silhouette, and skinning deformation. A bowed silhouette may come from target morphology rather than retargeted joint rotation. Flag alignment introduced during motion that exists in neither reference pose.

## Upper limbs

Observe shoulder elevation and protraction, clavicle participation, arm-swing timing, elbow bend, forearm twist, wrist orientation, hand stability, finger pose, torso counter-rotation, symmetry, and self-intersection. For conversational framing, prioritize visible shoulders, hands, and gestures.

## Head, neck, gaze, and face

Observe head yaw, pitch, and roll relative to both space and upper torso. Check neck bending, twisting, compression, stretching, stiffness, jitter, and discontinuities. Natural head stabilization permits intentional turns and compensatory motion; it does not mean locking the head.

Observe gaze direction and stability, head-eye coordination, blink timing, eyelid closure, brow action, jaw motion, lip shape, expression identity and intensity, asymmetry, coefficient flicker, frozen regions, and expression transitions.

If the source contains no facial animation, test that the target remains intentionally neutral and stable rather than inventing motion.

## Deformation and temporal behavior

Observe joint-volume collapse, candy-wrapper twisting, stretching, penetration, silhouette discontinuity, texture sliding, frame-to-frame jitter, rotation flips, snapping, oscillation, phase discontinuity, and clip-boundary discontinuity.

## Defect vocabulary

Prefer concise labels:

`root_drift`, `ground_offset`, `foot_slide`, `foot_penetration`, `foot_hover`, `support_mismatch`, `weight_transfer_error`, `pelvis_snap`, `pelvis_thorax_phase_error`, `spine_rigid`, `spine_snap`, `excessive_trunk_tilt`, `dynamic_knee_valgus`, `dynamic_knee_varus`, `knee_hyperextension`, `tibial_twist`, `foot_progression_error`, `shoulder_pop`, `wrist_flip`, `head_bob`, `head_roll_reversal`, `neck_collapse`, `gaze_drift`, `blink_flicker`, `jaw_snap`, `expression_loss`, `expression_flicker`, `mesh_collapse`, `self_intersection`, `temporal_jitter`.

Add a new label when needed and define it in the report.

## Sources

- Bruijn et al., *Assessing the stability of human locomotion*: center of mass, velocity, and base-of-support concepts. https://pmc.ncbi.nlm.nih.gov/articles/PMC3645408/
- OpenSim BodyKinematics: segment and whole-body position, orientation, velocity, acceleration, and center-of-mass outputs. https://opensimconfluence.atlassian.net/wiki/spaces/OpenSim/pages/53089585
- Crosbie et al., *Kinematic aspects of trunk motion*: sagittal tilt, frontal obliquity, transverse rotation, and global versus pelvis-relative frames. https://pmc.ncbi.nlm.nih.gov/articles/PMC2843703/
- Arellano et al., *Locomotor coordination, visual perception and head stability*: coordination of head, neck, trunk, and lower limbs for head/gaze stabilization. https://pmc.ncbi.nlm.nih.gov/articles/PMC7139831/

Use these concepts as observation structure. Do not transplant population averages or clinical thresholds into a character-specific pass/fail rule without an explicit project requirement.
