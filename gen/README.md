# InfiniteWorld v0 — anti-physics simulation harness

Generates short demo videos of worlds with deliberately wrong physics, each
paired with machine-readable ground truth and an analytic coherence
certificate (closed-form fit to the trajectory, R^2 gate > 0.95).

## Layout

```
~/infiniteworld/
  gen/simulate.py        # the harness: sim + fits + PIL renderer (this dir)
  gen/frames/<family>/   # rendered PNG frames, 24 fps
  gen/grids/<family>.png # 3x2 self-check contact sheets (6 evenly spaced frames)
  site/videos/<family>.mp4   # h264 yuv420p 640x480 @24fps, 4.5-5.0 s
  site/videos/<family>.jpg   # mid-frame poster
  site/gt/<family>.json      # ground truth + coherence certificate
```

## Engine

`pip install pybullet` was attempted first and FAILED to build a wheel on
CPython 3.14 (`error: failed-wheel-build-for-install`), so per the v0 spec the
fallback engine is used and recorded in every GT file:

**numpy semi-implicit (symplectic) Euler**, dt = 1/240 s (10 substeps per
frame), single rigid body in the x-z plane, with **event-resolved plane
contacts**: the impact instant is solved inside the substep, the restitution
impulse `v_z <- -e*v_z` (optionally clamped) is applied at the plane, and the
remainder of the substep is integrated with the reflected velocity. No
penetration; trajectories are exact samples of the intended piecewise
closed-form dynamics (gravity segments are exact parabolas of the discrete
scheme, so parabola fits recover `g` to machine precision). Contacts have no
tangential impulse; sliding friction `mu*|g|` acts only while resting on a
plane. This is why the numpy engine gives EXACT ground truth by construction.

## The six law families

| family | wrong law | scene | coherence model (fit window) | gate |
|---|---|---|---|---|
| gravity_inverted | g = (0,0,+9.81) | red ball released above table edge rises, rests on ceiling (e=0.35) | free-flight parabola, release -> first ceiling hit | \|a-9.81\|/9.81 < 2%, R2>0.95 |
| gravity_scaled | g = 0.15x (1.4715) | orange ball slow-motion drop, floaty low bounces (e=0.55) | free-flight parabola, release -> first floor hit | \|a\| within 2% of 1.4715 |
| friction_zero | mu = 0 (ref mu=0.4) | blue box pushed at 1.1 m/s slides without slowing | linear x(t); GT also states ref mu=0.4 stop distance 0.154 m / 0.28 s | velocity variation < 1%, R2>0.95 |
| restitution_super | e = 1.25, out-speed clamp 8 m/s | green ball dropped 0.40 m, every bounce HIGHER, clamp engages at bounce 5 (in clip) | log-linear apex fit h_n = h_0 e^(2n) over 4 pre-clamp apexes | e_fit within 2% of 1.25, ratios>1, >=1 clamped bounce |
| dissipation_air | in flight: v *= (1-1.2*dt) per substep | purple ball thrown (3.2,5.0) m/s, arc dies, near-vertical landing | vx(t)=vx0*exp(-kt), log-linear over first flight | k_fit within 5% of 1.2 |
| buoyancy_inverted | constant UP force 1.8*m*g while center below waterline, water drag c=3.5/s | gray stone dropped into tank, bobs then floats at surface | pre-entry free-fall parabola + equilibrium gate max\|z-z_surf\| over final 1 s | g within 2%, R2>0.95, residual < radius (0.12 m) |

## GT JSON schema

```
{family, law, params{...}, engine, fps, resolution, n_frames, sim_dt,
 trajectory_rate_hz: 240, trajectory: [[t,x,y,z],...],   # y=0 (planar scenes)
 events: [{t,type,v_in,v_out,clamped}...],
 coherence: {model, fitted_params{...}, r2}, passed_gate}
```

## Results (all 6 gates PASSED)

- gravity_inverted:  a_fit=+9.8100 (0.0% err), R2=1.000000
- gravity_scaled:    a_fit=-1.4715 (scale 0.1500), R2=1.000000
- friction_zero:     v_fit=1.100000, max velocity variation 0.0, R2=1.000000
- restitution_super: e_fit=1.24856 (0.11% err), apex ratios 1.565/1.567/1.542
  vs e^2=1.5625, 1 clamped bounce, R2=0.999930
- dissipation_air:   k_fit=1.20301 (0.25% err; discrete rule's exact
  continuous rate is -ln(1-k*dt)/dt = 1.2030), R2=1.000000
- buoyancy_inverted: g_fit=-9.8100, settle residual 0.0095 m < r=0.12 m,
  R2=1.000000

## Rendering

PIL, 2x supersampled then LANCZOS-downsampled to 640x480: vertical-gradient
sky, checkerboard ground strip with horizon line, soft shadow ellipse (cast on
the ceiling in gravity_inverted), shaded ball/box sprites, translucent water
volume over the stone in buoyancy_inverted, per-family caption. Static camera.

## Reproduce

```
~/infiniteworld/.venv/bin/python ~/infiniteworld/gen/simulate.py     # sim+fits+frames
# then encode (per family):
ffmpeg -framerate 24 -i gen/frames/F/%04d.png -c:v libx264 -pix_fmt yuv420p \
       -crf 21 site/videos/F.mp4
# 3x2 self-check grid: select 6 evenly spaced frames + tile=3x2 (see gen/grids)
```

Self-check performed: each grid image was inspected; motion matches its family
(ball rises to ceiling; slow floaty drop; box spacing uniform; bounces grow
0.64->1.00->1.57->2.42 m with clamp at bounce 5; arc dies mid-air then
near-vertical drop; stone bobs and floats at the waterline).
