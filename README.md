# SVG Chain-of-Thought Image Generation

SVG-as-thinking layout reasoning before image generation.

## Working Idea

Use SVG as an explicit, renderable, and editable visual reasoning trace before
final image synthesis. The system first drafts an SVG scene plan, critiques and
repairs object placement / spatial relations / composition in vector space, and
then uses the rendered SVG or derived controls to guide a raster image generator.

## Layout

- `proposal/` for framing and hypothesis
- `experiment/` for evaluation and implementation plans
- `paper/` for paper-facing notes and drafts
