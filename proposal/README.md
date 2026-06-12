# Proposal

## Problem

Text-to-image models still fail on complex prompts involving counting, spatial
relations, attribute binding, and multi-object composition. Text-only chain of
thought can describe a plan, but it is not directly renderable or spatially
verifiable. Bounding-box layouts improve control, but they are too coarse for
many visual constraints.

## Hypothesis

SVG can serve as a better intermediate "visual thought" representation:

1. It is symbolic enough for LLMs to edit and reason about.
2. It is geometric enough to check spatial constraints before pixel generation.
3. It is renderable into sketch, edge, mask, or layout controls for downstream
   image generators.
4. It gives users and evaluators an inspectable plan, unlike latent-only image
   generation.

## Initial Plan

1. Prompt -> scene graph / object list / constraints.
2. Scene graph -> coarse SVG plan with layers, labels, bounding geometry, and
   style hints.
3. Render SVG and run a critic loop that checks count, relations, occlusion,
   canvas balance, and prompt coverage.
4. Feed the repaired SVG render into a controllable image generator through
   ControlNet-style sketch/edge controls or GLIGEN-style object boxes.
5. Evaluate against text-only prompting, text CoT prompting, and bbox-only LLM
   layout planning.

## Preliminary Novelty Claim

Prior work either generates SVG as the final artifact, uses sketches for
multimodal reasoning tasks, or uses LLM-generated bounding boxes to control
diffusion. The proposed project studies SVG as a pre-generation reasoning and
layout-repair substrate for raster image generation.
