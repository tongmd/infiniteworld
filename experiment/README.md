# Experiment

## Setup

### Baselines

1. Direct text-to-image prompt.
2. Text chain-of-thought prompt followed by image generation.
3. LLM-generated bounding-box layout followed by grounded generation.
4. One-shot SVG plan followed by image generation.
5. SVG plan + critic/repair loop followed by image generation.

### Candidate Image Backends

- Diffusion backend with ControlNet sketch / edge / segmentation controls.
- GLIGEN or box-grounded generation backend for object placement.
- Commercial or hosted image APIs if local controllable backends are not stable.

## Metrics

- GenEval-style object correctness: object existence, count, position, color.
- T2I-CompBench-style compositional alignment: attribute binding, spatial
  relations, complex compositions.
- SVG-plan constraint satisfaction before synthesis: count, relation, overlap,
  balance, and prompt coverage.
- Final image quality: aesthetic score, CLIP/TIFA/VQA-style prompt adherence,
  and human preference when needed.
- Edit efficiency: number of SVG repair iterations and whether the final image
  preserves the repaired plan.

## Runs

### Pilot

Use 50-100 prompts focused on spatial relations, counting, and multi-object
layout. For each prompt, generate one image per baseline with a fixed seed or a
fixed sample budget.

### Ablations

- SVG primitive set: boxes only vs boxes + arrows + masks + depth/occlusion.
- Critic loop: no critic vs text critic vs rendered-SVG VLM critic.
- Control signal: rendered SVG sketch vs edge map vs object masks vs boxes.
- Plan visibility: hidden internal plan vs user-editable SVG plan.
