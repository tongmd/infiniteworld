# Literature Review

Date: 2026-06-13

## Working Question

Can SVG act as an externalized chain-of-thought representation for image
generation: first reason and repair layout in SVG, then use that SVG as a
control signal for final raster synthesis?

## Closest Related Work

### SVG reasoning and SVG generation

- SVGThinker: Instruction-Aligned and Reasoning-Driven Text-to-SVG Generation
  - Link: https://arxiv.org/abs/2509.24299
  - Uses CoT-style reasoning and structured annotations to generate SVG code.
  - Gap for this project: SVG is the final output, not an intermediate control
    representation for raster image generation.

- Reason-SVG: Enhancing Structured Reasoning for Vector Graphics Generation
  - Link: https://arxiv.org/abs/2505.24499
  - Introduces "Drawing-with-Thought": explicit design rationales plus SVG code.
  - Gap: focuses on vector graphics quality and reasoning inside SVG generation,
    not pre-synthesis layout repair for text-to-image systems.

- CTRL-S: Reliable Reasoning in SVG-LLMs via Multi-Task Multi-Reward RL
  - Link: https://arxiv.org/abs/2603.16189
  - Adds CoT and multi-reward RL for SVG generation and refinement.
  - Gap: again final SVG generation, not SVG as a planning substrate for a
    separate image generator.

- Chat2SVG
  - Link: https://arxiv.org/abs/2411.16602
  - Combines LLM planning with image diffusion models for text-to-SVG.
  - Useful because it decomposes objects and layout before SVG script generation.

- SVGCraft
  - Link: https://arxiv.org/abs/2404.00412
  - Uses an LLM-generated layout and diffusion mechanisms for multi-object
    text-to-SVG scene synthesis.
  - Useful evidence that comprehensive canvas layout matters for SVG scenes.

- SVGenius
  - Link: https://arxiv.org/abs/2506.03139
  - Benchmark for SVG understanding, editing, and generation.
  - Useful as an evaluation source for SVG-plan validity and complexity.

- VCode: SVG as Symbolic Visual Representation
  - Link: https://openreview.net/pdf?id=5fd401152aaadd8fe09734cdebc896588a36cf09
  - Treats SVG as a symbolic visual representation and studies VLM/LLM fidelity.
  - Useful for arguing that SVG can be a bridge between language and vision.

### Visual chain-of-thought and sketch reasoning

- Visual Sketchpad
  - Link: https://arxiv.org/abs/2406.09403
  - Gives multimodal LMs a drawing workspace with lines, boxes, marks, and
    specialist vision tools. Improves visual/math reasoning.
  - Gap: the sketchpad is for solving reasoning tasks, not for controlling image
    synthesis.

- Canvas-of-Thought
  - Link: https://arxiv.org/abs/2602.10494
  - Uses a virtual canvas / notebook for visual reasoning and image-to-SVG tasks.
  - Relevant as another example of visual external memory for reasoning.

### Layout planning before image generation

- LayoutGPT
  - Link: https://arxiv.org/abs/2305.15393
  - Uses LLMs as visual planners that generate layouts from text conditions.
  - Gap: layout is mostly boxes / style-sheet-like planning, not a full SVG
    visual plan with repairable geometry and rendered critique.

- LLM-grounded Diffusion
  - Link: https://arxiv.org/abs/2305.13655
  - Two-stage process: LLM creates captioned bounding boxes, then a diffusion
    controller generates the image.
  - Gap: bounding boxes are coarse; SVG can encode masks, arrows, relations,
    depth hints, text, and composition guides.

- PlanGen
  - Link: https://arxiv.org/abs/2503.10127
  - Unified autoregressive model that performs layout planning and image
    generation.
  - Gap: not designed around editable SVG plans or test-time human/model repair.

- GLIGEN
  - Link: https://arxiv.org/abs/2301.07093
  - Adds grounding inputs such as boxes to text-to-image diffusion.
  - Useful as a backend bridge from SVG-derived boxes to image generation.

- ControlNet
  - Link: https://arxiv.org/abs/2302.05543
  - Adds conditional controls such as edges, depth, pose, and segmentation to
    text-to-image diffusion.
  - Useful as a backend bridge from rendered SVG sketches, edges, or masks to
    image generation.

### Chain-of-thought for image generation

- Can We Generate Images with CoT? Let's Verify and Reinforce Image Generation
  Step by Step
  - Link: https://arxiv.org/abs/2501.13926
  - Studies verification, test-time computation, DPO, and reward models for
    autoregressive image generation.
  - Gap: CoT is not an explicit editable visual plan like SVG.

- ImageGen-CoT: Enhancing Text-to-Image In-context Learning with Chain-of-Thought
  Reasoning
  - Link: https://arxiv.org/abs/2503.19312
  - Introduces a structured thought process before image generation for
    text-to-image in-context learning.
  - Gap: the thought is a generated reasoning sequence, not a geometric SVG
    artifact that can be rendered, inspected, and converted into controls.

- T2I-R1: Reinforcing Image Generation with Collaborative Semantic-level and
  Token-level CoT
  - Link: https://arxiv.org/abs/2505.00703
  - Uses semantic-level CoT for high-level planning and token-level CoT for
    low-level patch generation, optimized with RL.
  - Gap: improves internal generation reasoning, but does not expose an
    editable vector-space plan for pre-generation layout repair.

- Towards Enhanced Image Generation via Multi-modal Chain of Thought in Unified
  Generative Models
  - Link: https://arxiv.org/abs/2503.01298
  - Frames image generation as planning, acting, reflection, and correction
    within a multimodal CoT workflow.
  - Gap: multi-step reasoning is model-internal / multimodal, not an SVG-based
    external state with deterministic geometric validation.

### Evaluation benchmarks

- T2I-CompBench
  - Link: https://arxiv.org/abs/2307.06350
  - Evaluates compositional text-to-image generation over attributes,
    relations, and complex compositions.

- GenEval
  - Link: https://arxiv.org/abs/2310.11513
  - Object-focused evaluation for existence, count, position, and color.

- GenAI-Bench / VQAScore
  - Link: https://arxiv.org/abs/2404.01291
  - Uses image-to-text VQA scoring for compositional text-to-visual generation.

## Gap Summary

The literature already supports three premises:

1. LLM-generated layouts improve compositional text-to-image generation.
2. Visual sketchpads improve multimodal reasoning.
3. SVG generation benefits from explicit reasoning and rendering feedback.

The missing piece is a system and evaluation where SVG is not the final image
artifact, but an intermediate visual thought: a symbolic, renderable plan that
can be repaired before expensive or irreversible raster synthesis.

## Candidate Paper Positioning

Working title:

**SVG-CoT: Renderable Vector Plans for Compositional Image Generation**

Target angle:

- Main venue: CVPR 2027 / ICCV 2027 / ICLR 2027.
- Strongest framing: controllable compositional image generation with an
  inspectable intermediate representation.
- Backup framing: benchmark and analysis paper on whether vector visual plans
  outperform text-only and box-only planning.
