# Preflight normalization

## Contents

1. Purpose
2. Coordinate and placement checks
3. Canonical reference pose
4. Failure rules

## Purpose

Separate setup failures from motion-quality failures. Normalization establishes a shared comparison frame without destroying each asset's bind pose or intended root motion.

## Coordinate and placement checks

At the documented reference frame, record:

- file or scene origin;
- skeleton root and pelvis transforms;
- ground-plane height;
- up and forward axes and handedness;
- linear units and applied scale;
- avatar facing direction;
- parent transforms above the skeleton;
- negative or non-uniform scale;
- intended root-motion representation.

Place the designated reference root at the project origin, align feet to the common ground plane, normalize units, and face both characters along the canonical forward axis. Preserve intended root translation after reference-frame normalization; do not zero the root on every animation frame.

Do not equate file origin, object pivot, skeleton root, and pelvis. Record their relationships.

The glTF 2.0 specification defines metres, a right-handed system, +Y up, and +Z forward. Other pipelines may convert these values, so inspect loaded transforms rather than assuming the extension guarantees the working scene convention: https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html#coordinate-system-and-units

## Canonical reference pose

Use a project-defined T-pose as a correspondence reference:

- head upright and facing forward;
- arms extended along the lateral axis;
- elbows and wrists neutral;
- palms and thumbs set to the documented convention;
- legs in the avatar's neutral anatomical alignment;
- feet flat and facing the documented direction;
- jaw, eyes, and expression neutral when included.

Preserve natural morphology. Do not force genu varum, genu valgum, limb curvature, or asymmetry into an artificial straight silhouette.

Preserve the original bind/rest pose. Store the correction from each rig's bind pose to the canonical pose, and keep inverse-bind data consistent. A visually imposed T-pose without corresponding transform treatment can create a new error.

Autodesk HumanIK documents a T-stance as essential characterization information for skeleton proportions and joint transforms: https://help.autodesk.com/cloudhelp/2026/ENU/Maya-CharacterAnimation/files/GUID-8D27BAFD-7785-4173-860E-515FEB2E9C98.htm

## Failure rules

Use `SETUP_FAIL` for unresolved mismatched ground, units, axes, facing direction, scale, root placement, or corrupt reference-pose correction that contaminates the comparison.

Use `INCOMPLETE_EVIDENCE` when required values or reference-pose evidence are absent, and issue the final verdict `INCOMPLETE`. A setup warning may remain when conversion is explicit, reproducible, and verified.
