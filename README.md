# smplx-avatar-skills

AI skills for creating, testing, refining, and deploying neural avatars in real time.

## Skills

- [`validate-rigs-for-smplx`](validate-rigs-for-smplx/SKILL.md): compare exact source and SMPL-X rig structures and issue a layered compatibility verdict before attempting retargeting.
- [`validate-retargeted-avatar-realism`](validate-retargeted-avatar-realism/SKILL.md): compare synchronized source and target motion for fidelity and biomechanical realism in the production conversational view.

## Use a skill

Install or load this repository as a Codex skill source, then invoke the skill by name. For example:

```text
Use $validate-rigs-for-smplx to compare these source and SMPL-X rig manifests for body-and-hand compatibility.

Use $validate-retargeted-avatar-realism to evaluate this retargeted walking and turning footage for fidelity and realism.
```

SMPL-X model files are not included. Obtain them from the official SMPL-X project under the applicable license.
