# InfiniteWorld — Parallel-Physics Worlds Video Benchmark (v0 pilot)

[Project page](https://infiniteworld.stonezhang.com/) | [Paper (PDF)](https://infiniteworld.stonezhang.com/paper.pdf)

InfiniteWorld is a benchmark of short videos rendered from worlds whose physical laws have been systematically modified — gravity points up, friction is gone, bounces gain energy — generated directly by a physics engine so that every clip ships with exact per-frame ground truth (240 Hz state trajectories) and passes an **analytic coherence gate**: a closed-form model of the modified law is fit to the ground-truth trajectory of each clip, and the clip is only admitted if the fitted parameter recovers the set parameter (R² per clip reported below). v0 is a small demo pilot: 6 single-law families, one scene each, planar dynamics, numpy semi-implicit Euler engine (dt = 1/240, event-resolved contacts).

Corresponding author: Yun Peng.

## v0 families

| Family | Modified law | Set param | Fitted param | R² |
|---|---|---|---|---|
| `gravity_inverted` | Gravity points up: g = (0, 0, +9.81) m/s² | a = +9.81 | a_fit = +9.8100 (0.0% err) | 1.000000 |
| `gravity_scaled` | Gravity at 15%: g = (0, 0, −1.4715) m/s² | g_scale = 0.15 | g_scale_fit = 0.1500 (0.0% err) | 1.000000 |
| `friction_zero` | Friction removed (μ = 0); pushed box never decelerates (reference μ = 0.4 would stop it in 0.154 m) | v = 1.10 m/s | v_fit = 1.100000 (velocity variation 0.0) | 1.000000 |
| `restitution_super` | Super-elastic bounces: e = 1.25, apex ratio e² = 1.5625 per bounce (speed clamp 8 m/s) | e = 1.25 | e_fit = 1.248555 (0.11% err) | 0.999930 |
| `dissipation_air` | Thick air: in-flight velocity decays, v ∗= (1 − k·dt), k = 1.2/s (exact continuous rate 1.2030/s) | k = 1.2030 | k_fit = 1.20301 (0.25% err) | 1.000000 |
| `buoyancy_inverted` | Inverted buoyancy: submerged dense stone feels F = 1.8·m·g upward (+ linear drag), floats at the waterline | F/mg = 1.8 | pre-entry g_fit = −9.8100; settle residual 0.0095 m < r = 0.12 m | 1.000000 |

All 6 clips pass their gates (`passed_gate: true` in every ground-truth file).

## Layout

- `gen/` — generation harness: `simulate.py` (simulation + coherence gates; exits nonzero if any gate fails, CI-ready), `README.md` (regeneration + ffmpeg encode commands), `grids/` (frame-grid inspection images). Intermediate per-frame PNGs (`gen/frames/`) are gitignored and regenerable.
- `site/` — self-contained static bundle for public deployment: `index.html` gallery, `videos/*.mp4` (+ `.jpg` posters; h264, 640×480, 24 fps, 4.5–5.0 s), `gt/*.json` ground truth (schema: `family, law, params, engine, fps, resolution, n_frames, trajectory[[t,x,y,z] @ 240 Hz], events, coherence{model, fitted_params, r2}, passed_gate`).

## Roadmap

- **Multi-law factorial**: cross modified laws (e.g. inverted gravity × zero friction) with per-factor coherence gates, plus a normal-physics control set with identical scenes.
- **Law-induction tasks**: held-out QA/prediction tasks — infer the modified law from the clip, predict future frames, detect which law was changed.
- **Scale**: many seeds and camera jitter per family, 3D scenes and renderer (pybullet path on Python ≤ 3.13), longer clips and object diversity.

*v0 is a demo pilot — single scenes, planar dynamics, illustrative rendering.*
