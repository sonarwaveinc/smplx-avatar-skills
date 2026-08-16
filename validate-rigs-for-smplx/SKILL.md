---
name: validate-rigs-for-smplx
description: Validate whether a non-SMPL-X source rig and an SMPL-X target rig are structurally compatible enough to attempt retargeting. Use when comparing FBX, BVH, glTF, USD, Blender, Maya, Unity, Unreal, motion-capture, or custom humanoid rigs by exact bone inventory, articulated/deform/helper counts, hierarchy paths, semantic coverage, bilateral symmetry, bind-pose geometry, axes, units, and rest transforms before selecting or implementing a retargeting method.
---

# Validate Rigs for SMPL-X

Determine what is known about two rig structures before proposing retargeting. Produce evidence and a structural verdict; do not prescribe rotation transfer, IK, or cleanup.

## Apply the core rule

Never treat equal bone counts as proof of compatibility. Count differences are useful diagnostics, but semantic coverage and parent-child paths decide whether a mapping is structurally credible.

Never report that retargeting works from static validation. A successful result means only that the rigs are structurally ready for a separately tested retargeting experiment.

## Gather evidence

Require:

- a source-rig manifest;
- an actual target-rig manifest when bind geometry matters, or the bundled canonical manifest for topology-only comparison;
- a requested scope: body, body-hands, or full;
- a semantic mapping CSV when source and target names or semantics differ;
- file identity, exporter/tool version, units, handedness, up axis, forward axis, and bind/rest-pose provenance.

If only raw rig files are available, inspect them with the owning DCC or SDK and export the fields defined in [references/rig-validation-reference.md](references/rig-validation-reference.md). Do not parse binary rig formats with text heuristics. Copy assets/rig-manifest-template.json for each rig.

Read the reference completely before interpreting SMPL-X counts, joint order, manifest fields, or verdicts.

## Run the validation procedure

### 1. Freeze the inputs

Record absolute paths, hashes when possible, modification times, selected armature/skeleton, animation take, and the exact frame used as bind/rest evidence. Keep control rigs, scene nodes, and articulated deform bones distinguishable.

### 2. Validate each manifest internally

Check:

- unique bone names and semantic roles;
- exactly one skeleton root;
- every parent reference exists;
- the graph is connected and acyclic;
- bone kinds are deform, helper, control, or end;
- bind positions and matrices, when present, contain finite values;
- all metadata is explicit or marked unknown.

Manifest errors are blockers. Do not guess a missing parent or silently drop a node.

### 3. Inventory both rigs

Report total nodes, deform bones, helpers/twist bones, controls, end sites, roots, maximum depth, bilateral counts, and body/hand/face semantic counts. Show both the full manifests and a scope-filtered inventory. Do not present the full 55-transform target count as the body-hands comparison count.

Compare with the requested SMPL-X scope:

- body: 22 articulated transforms including the pelvis root;
- body-hands: 52 articulated transforms;
- full: 55 articulated transforms including pelvis, jaw, and both eyes.

Keep returned SMPL-X landmarks separate from articulated transforms.

### 4. Verify the target structure

Compare the actual target manifest with assets/smplx-articulated-rig.json. Require the expected semantic joints and hierarchy for the requested scope. Report exporter-created helpers or end nodes separately instead of changing the canonical articulated count.

If no actual target manifest exists, label bind-pose, axes, units, and bone-length checks NOT_RUN. The canonical asset proves only expected topology.

### 5. Establish semantic correspondence

Copy assets/semantic-map-template.csv and map source bones to target bones using hierarchy, bind position, child direction, skin influence, or isolated rotation tests.

Classify every mapping:

- exact: one anatomical source bone corresponds to one target bone;
- ancestor-bridge: extra source bones occur between mapped anatomical joints;
- distribute: one source articulation would need several target joints;
- synthesize: no direct source bone exists;
- neutral: the target is intentionally outside delivered motion.

Do not accept names alone as evidence.

### 6. Compare hierarchy paths

For each mapped target child whose target parent is mapped, confirm that the mapped source parent is an ancestor of the mapped source child.

Report direct matches, intermediate source bones, missing target articulations, branch changes, crossed sides, reversed ancestry, and one-to-many or many-to-one regions. Reversed ancestry or crossed branches are structural failures. Extra helper/twist bones are not failures when the anatomical path remains intact.

### 7. Compare bind evidence

When both manifests provide bind heads/tails or local matrices:

- compare mapped bone lengths and ratios;
- identify zero-length or non-finite bones;
- report length-ratio spread instead of expecting equal proportions;
- compare left/right length symmetry;
- detect non-uniform or negative scale and singular transforms;
- report A-pose, T-pose, or other rest-pose differences.

Axes, units, or rest pose may differ without making the rigs incompatible, but every conversion requirement must be explicit.

### 8. Produce a layered verdict

Use:

- STRUCTURE_PASS: required semantics are covered and mapped ancestry is consistent.
- STRUCTURE_WARN: documented bridges, distribution, synthesis, metadata conversion, or notable proportion differences remain.
- STRUCTURE_FAIL: manifests are invalid, required semantics are missing, roots/branches conflict, ancestry reverses, or left/right mapping crosses.
- INCOMPLETE: required manifests, mapping evidence, or scope information is absent.

List every check as PASS, WARN, FAIL, or NOT_RUN. Never collapse missing evidence into a pass.

Add an asset-provenance layer. State whether the verdict applies to identified files with hashes or only to the supplied manifest descriptions. Incomplete provenance does not change the graph result, but it forbids claiming that an unverified real asset has that structure.

## Use the comparator

Run a topology-only comparison against the bundled canonical target:

~~~bash
python scripts/compare_rig_manifests.py source-rig.json \
  --mapping semantic-map.csv \
  --scope body-hands \
  --format markdown
~~~

Run a geometry-aware comparison against an actual target export:

~~~bash
python scripts/compare_rig_manifests.py source-rig.json \
  --target actual-smplx-rig.json \
  --mapping semantic-map.csv \
  --scope body-hands \
  --format json
~~~

The script defaults to the canonical target. Exit status is 0 for structural pass/warn, 1 for structural fail, and 2 for incomplete evidence.

## Deliver the report

Return:

- provenance for both manifests;
- a side-by-side inventory table;
- the exact requested SMPL-X joint list and hierarchy;
- semantic coverage and unmapped required joints;
- per-mapping ancestry/path results;
- coordinate, bind-pose, scale, and symmetry findings;
- unresolved one-to-many or missing-joint regions;
- a layered verdict and evidence gaps;
- the minimal evidence needed before testing any retargeting method.

Do not include a retargeting implementation unless the user separately asks for one after reviewing the report.
