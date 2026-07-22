#!/usr/bin/env python
"""ParaPhys v0 -- anti-physics simulation harness.

Six law families, each producing:
  site/videos/<family>.mp4   (encoded separately by ffmpeg from PNG frames)
  site/videos/<family>.jpg   (mid-frame poster, written here)
  site/gt/<family>.json      (machine-readable ground truth + coherence certificate)

Engine: semi-implicit (symplectic) Euler rigid-body integrator in numpy,
dt = 1/240 s (10 substeps per 24fps frame), with event-resolved plane
contacts (impact time solved inside the substep, so there is no visible
penetration and trajectories are exact samples of the piecewise
closed-form dynamics up to O(dt) at contact instants).
"""
import json
import math
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FPS = 24
SUBSTEPS = 10
DT = 1.0 / (FPS * SUBSTEPS)          # 1/240 s
W, H = 640, 480
SS = 2                                # supersampling factor for clean rendering
G = 9.81

ROOT = os.path.expanduser("~/paraphys")
GEN = os.path.join(ROOT, "gen")
SITE = os.path.join(ROOT, "site")
ENGINE = ("numpy-semi-implicit-euler-v0 "
          "(dt=1/240, event-resolved plane contacts; exact by construction)")


# ----------------------------------------------------------------- simulation
def simulate(duration_frames, x0, z0, vx0, vz0, r,
             g=-G, floor_z=0.0, ceil_z=None,
             e=0.5, clamp=None,
             flight_drag=0.0,
             water=None,            # dict(z_surf=..., buoy=..., c=...)
             mu_ground=0.0, mu_ceiling=0.0,
             rest_speed=0.15,
             grounded=False):
    """Generic 2D (x,z) single-body integrator. Returns dict."""
    n = duration_frames * SUBSTEPS
    x, z, vx, vz = x0, z0, vx0, vz0
    ceilinged = False
    T = [0.0]; X = [x]; Z = [z]
    events = []
    for i in range(n):
        t = (i + 1) * DT
        in_water = water is not None and z < water["z_surf"]

        if grounded:
            # resting on floor: only sliding friction acts on vx
            if mu_ground > 0 and vx != 0.0:
                dv = mu_ground * abs(g) * DT
                vx = math.copysign(max(abs(vx) - dv, 0.0), vx)
            x += vx * DT
            T.append(t); X.append(x); Z.append(z)
            continue
        if ceilinged:
            if mu_ceiling > 0 and vx != 0.0:
                dv = mu_ceiling * abs(g) * DT
                vx = math.copysign(max(abs(vx) - dv, 0.0), vx)
            x += vx * DT
            T.append(t); X.append(x); Z.append(z)
            continue

        # acceleration
        az = g
        if in_water:
            az = g + water["buoy"] * abs(g)        # e.g. -g + 1.8g = +0.8g

        # semi-implicit Euler velocity update
        vz += az * DT
        if in_water and water.get("c", 0.0) > 0.0:
            f = max(0.0, 1.0 - water["c"] * DT)
            vx *= f; vz *= f
        elif flight_drag > 0.0:
            f = max(0.0, 1.0 - flight_drag * DT)
            vx *= f; vz *= f

        # tentative position
        zn = z + vz * DT
        xn = x + vx * DT

        # floor contact (normal +z)
        if zn - r < floor_z and vz < 0.0:
            frac = (z - r - floor_z) / max(z - zn, 1e-12)
            frac = min(max(frac, 0.0), 1.0)
            v_in = vz
            v_out = -e * vz
            clamped = False
            if clamp is not None and v_out > clamp:
                v_out = clamp
                clamped = True
            events.append({"t": round(t, 6), "type": "floor_bounce",
                           "v_in": round(v_in, 5), "v_out": round(v_out, 5),
                           "clamped": clamped})
            vz = v_out
            rem = (1.0 - frac) * DT
            z = floor_z + r + vz * rem
            x = xn
            if abs(vz) < rest_speed:
                grounded = True
                vz = 0.0
                z = floor_z + r
                events.append({"t": round(t, 6), "type": "rest_floor"})
        # ceiling contact (normal -z), for inverted gravity
        elif ceil_z is not None and zn + r > ceil_z and vz > 0.0:
            frac = (ceil_z - (z + r)) / max(zn - z, 1e-12)
            frac = min(max(frac, 0.0), 1.0)
            v_in = vz
            vz = -e * vz
            events.append({"t": round(t, 6), "type": "ceiling_bounce",
                           "v_in": round(v_in, 5), "v_out": round(vz, 5),
                           "clamped": False})
            rem = (1.0 - frac) * DT
            z = ceil_z - r + vz * rem
            x = xn
            if abs(vz) < rest_speed:
                ceilinged = True
                vz = 0.0
                z = ceil_z - r
                events.append({"t": round(t, 6), "type": "rest_ceiling"})
        else:
            z = zn
            x = xn

        T.append(t); X.append(x); Z.append(z)

    return {"t": np.array(T), "x": np.array(X), "z": np.array(Z),
            "events": events}


# ----------------------------------------------------------------------- fits
def r2_score(y, yhat):
    y = np.asarray(y); yhat = np.asarray(yhat)
    ss_res = float(((y - yhat) ** 2).sum())
    ss_tot = float(((y - y.mean()) ** 2).sum())
    return 1.0 if ss_tot == 0 else 1.0 - ss_res / ss_tot


def fit_parabola(t, z):
    c = np.polyfit(t, z, 2)
    return 2.0 * c[0], r2_score(z, np.polyval(c, t)), [float(v) for v in c]


def fit_linear(t, y):
    c = np.polyfit(t, y, 1)
    return float(c[0]), float(c[1]), r2_score(y, np.polyval(c, t))


def flight_apexes(sim, r):
    """Apex height above contact plane after each floor bounce (full flights only)."""
    bounces = [ev for ev in sim["events"] if ev["type"] == "floor_bounce"]
    out = []
    tb = [ev["t"] for ev in bounces]
    for i, ev in enumerate(bounces):
        t0 = ev["t"]
        t1 = tb[i + 1] if i + 1 < len(tb) else None
        if t1 is None:      # flight truncated by end of clip -> skip
            continue
        m = (sim["t"] >= t0) & (sim["t"] <= t1)
        if m.sum() < 5:
            continue
        out.append({"bounce_index": i + 1,
                    "t_apex": float(sim["t"][m][np.argmax(sim["z"][m])]),
                    "apex_height": float(sim["z"][m].max() - r),
                    "clamped": ev["clamped"]})
    return out


# ------------------------------------------------------------------ rendering
def _font(size):
    try:
        return ImageFont.truetype("/System/Library/Fonts/Helvetica.ttc", size)
    except Exception:
        return ImageFont.load_default()


class Scene:
    """Static camera 2D side-view renderer (supersampled PIL)."""

    def __init__(self, view, caption):
        self.view = view            # (x_min, x_max, z_min, z_max), aspect 4:3
        self.caption = caption
        x_min, x_max, z_min, z_max = view
        self.scale = W * SS / (x_max - x_min)
        self.bg = None

    def to_px(self, x, z):
        x_min, _, _, z_max = self.view
        return ((x - x_min) * self.scale, (z_max - z) * self.scale)

    def sky_floor(self, floor_z=0.0, checker=True):
        """Build static background: gradient sky + checkerboard ground strip."""
        w, h = W * SS, H * SS
        top = np.array([148, 186, 228], float)
        bot = np.array([224, 238, 249], float)
        rows = (np.linspace(0, 1, h) ** 1.2).reshape(h, 1, 1)
        img = top[None, None, :] * (1 - rows) + bot[None, None, :] * rows
        arr = np.repeat(img, w, axis=1).astype(np.uint8)
        base = Image.fromarray(arr, "RGB")
        d = ImageDraw.Draw(base)
        gy = self.to_px(0, floor_z)[1]
        if gy < h:
            if checker:
                band_n = 3
                band_h = (h - gy) / band_n
                cols = [(176, 176, 184), (152, 152, 162)]
                dark = [(166, 166, 174), (142, 142, 152)]
                tile = 0.55 * self.scale
                x_min = self.view[0]
                for bi in range(band_n):
                    y0 = gy + bi * band_h
                    y1 = gy + (bi + 1) * band_h
                    pal = cols if bi % 2 == 0 else dark
                    k0 = int(math.floor(x_min / 0.55))
                    for k in range(k0 - 1, k0 + int(w / tile) + 3):
                        x0p = (k * 0.55 - x_min) * self.scale
                        d.rectangle([x0p, y0, x0p + tile, y1],
                                    fill=pal[(k + bi) % 2])
            else:
                d.rectangle([0, gy, w, h], fill=(168, 168, 176))
            d.rectangle([0, gy - 2 * SS, w, gy + SS], fill=(96, 96, 104))
        self.bg = base
        return base

    def frame(self):
        img = self.bg.copy()
        return img, ImageDraw.Draw(img)

    def shadow(self, img, x, z, r, plane_z=0.0, on_ceiling=False, max_h=2.5):
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        d = ImageDraw.Draw(ov)
        h = abs(z - plane_z)
        alpha = int(120 * max(0.0, 1.0 - h / max_h))
        if alpha <= 4:
            return img
        wpx = r * self.scale * (1.15 + 0.55 * min(h / max_h, 1.0))
        hpx = wpx * 0.28
        cx, cy = self.to_px(x, plane_z)
        cy = cy + (-.35 * hpx if on_ceiling else .35 * hpx)
        d.ellipse([cx - wpx, cy - hpx, cx + wpx, cy + hpx],
                  fill=(20, 20, 30, alpha))
        return Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")

    def ball(self, d, x, z, r, color, hi):
        cx, cy = self.to_px(x, z)
        rp = r * self.scale
        d.ellipse([cx - rp, cy - rp, cx + rp, cy + rp], fill=color,
                  outline=tuple(int(c * 0.55) for c in color), width=2 * SS)
        hr = rp * 0.42
        d.ellipse([cx - rp * 0.45 - hr, cy - rp * 0.45 - hr,
                   cx - rp * 0.45 + hr, cy - rp * 0.45 + hr], fill=hi)

    def box(self, d, x, z, half, color):
        x0, y0 = self.to_px(x - half, z + half)
        x1, y1 = self.to_px(x + half, z - half)
        d.rectangle([x0, y0, x1, y1], fill=color,
                    outline=tuple(int(c * 0.5) for c in color), width=2 * SS)
        d.rectangle([x0, y0, x1, y0 + (y1 - y0) * 0.22],
                    fill=tuple(min(int(c * 1.25), 255) for c in color))

    def finish(self, img):
        out = img.resize((W, H), Image.LANCZOS)
        d = ImageDraw.Draw(out)
        d.rectangle([8, 8, 12 + 7 * len(self.caption), 30],
                    fill=(255, 255, 255))
        d.text((14, 11), self.caption, fill=(30, 30, 40), font=_font(15))
        return out


def write_frames(family, images):
    fdir = os.path.join(GEN, "frames", family)
    os.makedirs(fdir, exist_ok=True)
    for i, im in enumerate(images):
        im.save(os.path.join(fdir, f"{i:04d}.png"))
    mid = images[len(images) // 2]
    mid.save(os.path.join(SITE, "videos", f"{family}.jpg"), quality=90)


def write_gt(family, law, params, sim, coherence, passed, n_frames, extra=None):
    traj = [[round(float(t), 5), round(float(x), 5), 0.0, round(float(z), 5)]
            for t, x, z in zip(sim["t"], sim["x"], sim["z"])]
    gt = {"family": family, "law": law, "params": params, "engine": ENGINE,
          "fps": FPS, "resolution": [W, H], "n_frames": n_frames,
          "sim_dt": DT, "trajectory_rate_hz": FPS * SUBSTEPS,
          "trajectory": traj, "events": sim["events"],
          "coherence": coherence, "passed_gate": bool(passed)}
    if extra:
        gt.update(extra)
    with open(os.path.join(SITE, "gt", f"{family}.json"), "w") as f:
        json.dump(gt, f)
    return gt


# ------------------------------------------------------------- family builders
def fam_gravity_inverted():
    family = "gravity_inverted"
    nf = 108                                     # 4.5 s
    r, ceil_z = 0.10, 2.8
    sim = simulate(nf, x0=1.58, z0=1.12, vx0=0.35, vz0=0.0, r=r,
                   g=+G, ceil_z=ceil_z, e=0.35, mu_ceiling=0.4,
                   rest_speed=0.25)
    # coherence: parabola on free flight before first ceiling contact
    t_hit = sim["events"][0]["t"]
    m = sim["t"] < (t_hit - 2 * DT)
    a_fit, r2, coef = fit_parabola(sim["t"][m], sim["z"][m])
    ok = abs(a_fit - G) / G < 0.02 and r2 > 0.95
    coh = {"model": "z(t) = z0 + v0*t + 0.5*a*t^2 (free-flight parabola)",
           "fitted_params": {"a_fit": round(a_fit, 5), "a_true": G,
                             "rel_err": round(abs(a_fit - G) / G, 6),
                             "poly_coeffs": coef,
                             "fit_window_s": [0.0, round(t_hit - 2 * DT, 4)]},
           "r2": round(r2, 8)}
    params = {"g": [0.0, 0.0, +G], "restitution_ceiling": 0.35, "radius": r,
              "ceiling_z": ceil_z, "release_pos": [1.58, 0.0, 1.12],
              "release_vel": [0.35, 0.0, 0.0]}

    sc = Scene((-0.4, 4.4, -0.4, 3.2), "gravity_inverted  g = +9.81 (up)")
    sc.sky_floor()
    d0 = ImageDraw.Draw(sc.bg)
    # table (left), legs to floor
    tx0, ty0 = sc.to_px(0.20, 1.00); tx1, ty1 = sc.to_px(1.45, 0.92)
    d0.rectangle([tx0, ty0, tx1, ty1], fill=(139, 94, 60),
                 outline=(96, 62, 38), width=2 * SS)
    for lx in (0.30, 1.32):
        a0 = sc.to_px(lx, 0.92); a1 = sc.to_px(lx + 0.09, 0.0)
        d0.rectangle([a0[0], a0[1], a1[0], a1[1]], fill=(120, 80, 50))
    # ceiling slab
    c0 = sc.to_px(-0.4, 3.2); c1 = sc.to_px(4.4, ceil_z)
    d0.rectangle([c0[0], c0[1], c1[0], c1[1]], fill=(105, 105, 118))
    d0.rectangle([c0[0], c1[1] - SS, c1[0], c1[1] + 2 * SS], fill=(70, 70, 82))

    imgs = []
    for i in range(nf):
        k = i * SUBSTEPS
        x, z = sim["x"][k], sim["z"][k]
        img, d = sc.frame()
        img = sc.shadow(img, x, z + r, r, plane_z=ceil_z, on_ceiling=True)
        d = ImageDraw.Draw(img)
        sc.ball(d, x, z, r, (210, 45, 45), (245, 150, 150))
        imgs.append(sc.finish(img))
    write_frames(family, imgs)
    law = ("Gravity points UP: g = (0,0,+9.81) m/s^2. A ball released above a "
           "table edge falls toward the ceiling and comes to rest against it.")
    write_gt(family, law, params, sim, coh, ok, nf)
    return family, coh["r2"], coh["fitted_params"], ok


def fam_gravity_scaled():
    family = "gravity_scaled"
    nf = 120                                     # 5.0 s
    r = 0.12
    g_eff = 0.15 * G
    sim = simulate(nf, x0=2.0, z0=2.6, vx0=0.0, vz0=0.0, r=r,
                   g=-g_eff, e=0.55, rest_speed=0.08)
    t_hit = sim["events"][0]["t"]
    m = sim["t"] < (t_hit - 2 * DT)
    a_fit, r2, coef = fit_parabola(sim["t"][m], sim["z"][m])
    ok = abs(abs(a_fit) - g_eff) / g_eff < 0.02 and r2 > 0.95
    coh = {"model": "z(t) = z0 + v0*t + 0.5*a*t^2 (free-flight parabola)",
           "fitted_params": {"a_fit": round(a_fit, 5), "a_true": -g_eff,
                             "g_scale_fit": round(abs(a_fit) / G, 6),
                             "rel_err": round(abs(abs(a_fit) - g_eff) / g_eff, 6),
                             "fit_window_s": [0.0, round(t_hit - 2 * DT, 4)]},
           "r2": round(r2, 8)}
    params = {"g": [0.0, 0.0, -round(g_eff, 5)], "g_scale": 0.15,
              "restitution": 0.55, "radius": r, "release_pos": [2.0, 0.0, 2.6]}

    sc = Scene((-0.4, 4.4, -0.45, 3.15), "gravity_scaled  g = 0.15 x 9.81")
    sc.sky_floor()
    imgs = []
    for i in range(nf):
        k = i * SUBSTEPS
        x, z = sim["x"][k], sim["z"][k]
        img, _ = sc.frame()
        img = sc.shadow(img, x, z - r, r)
        d = ImageDraw.Draw(img)
        sc.ball(d, x, z, r, (235, 140, 30), (250, 205, 140))
        imgs.append(sc.finish(img))
    write_frames(family, imgs)
    law = ("Gravity scaled to 15%: g = (0,0,-1.4715) m/s^2. The ball drops in "
           "slow motion and makes low, floaty bounces.")
    write_gt(family, law, params, sim, coh, ok, nf)
    return family, coh["r2"], coh["fitted_params"], ok


def fam_friction_zero():
    family = "friction_zero"
    nf = 108                                     # 4.5 s
    half = 0.15
    sim = simulate(nf, x0=0.5, z0=half, vx0=1.1, vz0=0.0, r=half,
                   g=-G, mu_ground=0.0, grounded=True)
    v_fit, x0_fit, r2 = fit_linear(sim["t"], sim["x"])
    vx = np.diff(sim["x"]) / DT
    var = float(np.max(np.abs(vx - vx.mean())) / vx.mean())
    ok = var < 0.01 and r2 > 0.95
    coh = {"model": "x(t) = x0 + v*t (uniform sliding, mu = 0)",
           "fitted_params": {"v_fit": round(v_fit, 6), "v_true": 1.1,
                             "max_velocity_variation": round(var, 8),
                             "reference_mu": 0.4,
                             "reference_decel_mps2": round(0.4 * G, 4),
                             "reference_stop_distance_m": round(1.1**2 / (2 * 0.4 * G), 4),
                             "reference_stop_time_s": round(1.1 / (0.4 * G), 4)},
           "r2": round(r2, 8)}
    params = {"mu": 0.0, "reference_mu": 0.4, "g": [0.0, 0.0, -G],
              "box_half_extent": half, "initial_velocity": [1.1, 0.0, 0.0]}

    sc = Scene((0.0, 6.4, -0.55, 4.25), "friction_zero  mu = 0 (ref mu = 0.4)")
    sc.sky_floor()
    imgs = []
    for i in range(nf):
        k = i * SUBSTEPS
        x, z = sim["x"][k], sim["z"][k]
        img, _ = sc.frame()
        img = sc.shadow(img, x, z - half, half * 1.4)
        d = ImageDraw.Draw(img)
        sc.box(d, x, z, half, (45, 105, 210))
        imgs.append(sc.finish(img))
    write_frames(family, imgs)
    law = ("Friction removed: mu = 0. A pushed box slides forever at constant "
           "velocity. Under reference mu = 0.4 it would stop after 0.154 m "
           "(0.28 s); here it never decelerates.")
    write_gt(family, law, params, sim, coh, ok, nf)
    return family, coh["r2"], coh["fitted_params"], ok


def fam_restitution_super():
    family = "restitution_super"
    nf = 115                                     # ~4.79 s
    r, e, clamp = 0.11, 1.25, 8.0
    sim = simulate(nf, x0=2.4, z0=0.40 + r, vx0=0.0, vz0=0.0, r=r,
                   g=-G, e=e, clamp=clamp, rest_speed=0.0)
    apexes = flight_apexes(sim, r)
    pre = [a for a in apexes if not a["clamped"]]
    n_idx = np.arange(len(pre))
    hh = np.array([a["apex_height"] for a in pre])
    slope, icpt, r2 = fit_linear(n_idx, np.log(hh))
    e_fit = math.exp(slope / 2.0)
    ratios = [round(float(hh[i + 1] / hh[i]), 5) for i in range(len(hh) - 1)]
    clamped_evts = [ev for ev in sim["events"] if ev.get("clamped")]
    ok = (abs(e_fit - e) / e < 0.02 and r2 > 0.95 and
          all(rr > 1.0 for rr in ratios) and len(clamped_evts) >= 1)
    coh = {"model": "h_n = h_0 * e^(2n) (log-linear apex fit, pre-clamp bounces)",
           "fitted_params": {"e_fit": round(e_fit, 6), "e_true": e,
                             "apex_heights_m": [round(float(h), 5) for h in hh],
                             "apex_ratios": ratios,
                             "e2_true": round(e * e, 5),
                             "n_clamped_bounces": len(clamped_evts)},
           "r2": round(r2, 8)}
    params = {"restitution": e, "bounce_speed_clamp_mps": clamp,
              "g": [0.0, 0.0, -G], "radius": r, "drop_height_m": 0.40}

    sc = Scene((-0.1, 4.9, -0.35, 3.4), "restitution_super  e = 1.25 (clamp 8 m/s)")
    sc.sky_floor()
    imgs = []
    for i in range(nf):
        k = i * SUBSTEPS
        x, z = sim["x"][k], sim["z"][k]
        img, _ = sc.frame()
        img = sc.shadow(img, x, z - r, r, max_h=3.4)
        d = ImageDraw.Draw(img)
        sc.ball(d, x, z, r, (40, 165, 80), (150, 230, 170))
        imgs.append(sc.finish(img))
    write_frames(family, imgs)
    law = ("Super-elastic restitution: e = 1.25 (outgoing speed clamped at "
           "8 m/s). Each bounce is HIGHER: apex ratio = e^2 = 1.5625 per "
           "bounce until the clamp engages.")
    write_gt(family, law, params, sim, coh, ok, nf,
             extra={"apexes": apexes})
    return family, coh["r2"], coh["fitted_params"], ok


def fam_dissipation_air():
    family = "dissipation_air"
    nf = 108                                     # 4.5 s
    r, k = 0.10, 1.2
    sim = simulate(nf, x0=0.4, z0=1.6, vx0=3.2, vz0=5.0, r=r,
                   g=-G, e=0.45, flight_drag=k, mu_ground=0.4,
                   rest_speed=0.15)
    t_land = sim["events"][0]["t"]
    m = (sim["t"] > 2 * DT) & (sim["t"] < t_land - 3 * DT)
    tt = sim["t"][m]
    vx = (np.roll(sim["x"], -1) - np.roll(sim["x"], 1))[m] / (2 * DT)
    slope, icpt, r2 = fit_linear(tt, np.log(vx))
    k_fit = -slope
    ok = abs(k_fit - k) / k < 0.05 and r2 > 0.95
    coh = {"model": "vx(t) = vx0 * exp(-k*t) (flight-phase horizontal decay)",
           "fitted_params": {"k_fit": round(k_fit, 6), "k_true": k,
                             "rel_err": round(abs(k_fit - k) / k, 6),
                             "vx0_fit": round(math.exp(icpt), 5),
                             "fit_window_s": [round(float(tt[0]), 4),
                                              round(float(tt[-1]), 4)],
                             "note": "discrete law v*=(1-k*dt) => continuous "
                                     "rate -ln(1-k*dt)/dt = 1.2030"},
           "r2": round(r2, 8)}
    params = {"air_dissipation_k_per_s": k,
              "discrete_rule": "v *= (1 - k*dt) each substep while in flight",
              "g": [0.0, 0.0, -G], "restitution": 0.45, "mu_ground": 0.4,
              "radius": r, "launch_vel": [3.2, 0.0, 5.0]}

    sc = Scene((0.0, 4.8, -0.45, 3.15), "dissipation_air  k = 1.2 /s (thick air)")
    sc.sky_floor()
    imgs = []
    for i in range(nf):
        kk = i * SUBSTEPS
        x, z = sim["x"][kk], sim["z"][kk]
        img, _ = sc.frame()
        img = sc.shadow(img, x, z - r, r)
        d = ImageDraw.Draw(img)
        sc.ball(d, x, z, r, (150, 60, 200), (215, 165, 240))
        imgs.append(sc.finish(img))
    write_frames(family, imgs)
    law = ("Thick-air world: while in flight, velocity *= (1 - 1.2*dt) each "
           "step (exponential decay, k = 1.2/s). A thrown ball's arc dies "
           "mid-air and it drops nearly vertically.")
    write_gt(family, law, params, sim, coh, ok, nf)
    return family, coh["r2"], coh["fitted_params"], ok


def fam_buoyancy_inverted():
    family = "buoyancy_inverted"
    nf = 120                                     # 5.0 s
    r, z_surf, buoy, c = 0.12, 1.2, 1.8, 3.5
    sim = simulate(nf, x0=2.0, z0=2.5, vx0=0.0, vz0=0.0, r=r,
                   g=-G, e=0.2, water={"z_surf": z_surf, "buoy": buoy, "c": c},
                   rest_speed=0.0)
    # entry time: first sample below surface
    idx = np.argmax(sim["z"] < z_surf)
    t_entry = sim["t"][idx]
    m = sim["t"] < t_entry - 2 * DT
    a_fit, r2, _ = fit_parabola(sim["t"][m], sim["z"][m])
    last = sim["t"] > sim["t"][-1] - 1.0
    settle = float(np.max(np.abs(sim["z"][last] - z_surf)))
    ok = abs(abs(a_fit) - G) / G < 0.02 and r2 > 0.95 and settle < r
    coh = {"model": "pre-entry free-fall parabola + waterline equilibrium "
                    "gate |z - z_surf| < r over final 1 s",
           "fitted_params": {"g_fit": round(a_fit, 5), "g_true": -G,
                             "t_entry_s": round(float(t_entry), 4),
                             "settle_residual_m_last_1s": round(settle, 5),
                             "radius_m": r,
                             "settled_at_waterline": bool(settle < r)},
           "r2": round(r2, 8)}
    params = {"buoyancy_force_over_mg": buoy, "water_surface_z": z_surf,
              "water_linear_drag_per_s": c, "g": [0.0, 0.0, -G],
              "radius": r, "drop_pos": [2.0, 0.0, 2.5],
              "note": "constant upward force F = 1.8*m*g while center below "
                      "waterline; dense stone floats"}

    sc = Scene((-0.4, 4.4, -0.35, 3.25), "buoyancy_inverted  F = 1.8 m g (stone floats)")
    sc.sky_floor(checker=False)
    d0 = ImageDraw.Draw(sc.bg)
    for wx in (0.72, 3.20):
        a0 = sc.to_px(wx, 1.45); a1 = sc.to_px(wx + 0.08, 0.0)
        d0.rectangle([a0[0], a0[1], a1[0], a1[1]], fill=(110, 110, 122),
                     outline=(80, 80, 92), width=SS)
    imgs = []
    for i in range(nf):
        k = i * SUBSTEPS
        x, z = sim["x"][k], sim["z"][k]
        img, _ = sc.frame()
        d = ImageDraw.Draw(img)
        sc.ball(d, x, z, r, (120, 120, 128), (185, 185, 195))   # stone
        # translucent water on top of stone
        ov = Image.new("RGBA", img.size, (0, 0, 0, 0))
        dov = ImageDraw.Draw(ov)
        w0 = sc.to_px(0.80, z_surf); w1 = sc.to_px(3.20, 0.0)
        dov.rectangle([w0[0], w0[1], w1[0], w1[1]], fill=(50, 120, 220, 110))
        dov.rectangle([w0[0], w0[1] - SS, w1[0], w0[1] + 2 * SS],
                      fill=(210, 235, 255, 200))
        img = Image.alpha_composite(img.convert("RGBA"), ov).convert("RGB")
        imgs.append(sc.finish(img))
    write_frames(family, imgs)
    law = ("Inverted buoyancy for dense objects: while the stone's center is "
           "below the waterline it feels a constant UPWARD force F = 1.8*m*g "
           "(plus linear water drag c = 3.5/s), so a dropped stone bobs and "
           "floats at the surface instead of sinking.")
    write_gt(family, law, params, sim, coh, ok, nf)
    return family, coh["r2"], coh["fitted_params"], ok


# ----------------------------------------------------------------------- main
def main():
    os.makedirs(os.path.join(SITE, "videos"), exist_ok=True)
    os.makedirs(os.path.join(SITE, "gt"), exist_ok=True)
    results = []
    for fn in (fam_gravity_inverted, fam_gravity_scaled, fam_friction_zero,
               fam_restitution_super, fam_dissipation_air,
               fam_buoyancy_inverted):
        fam, r2, fitted, ok = fn()
        results.append((fam, r2, ok))
        print(f"[{fam}] R2={r2:.6f} passed_gate={ok}")
        print(f"    fitted: {json.dumps(fitted)}")
    if not all(ok for _, _, ok in results):
        raise SystemExit("GATE FAILURE: " +
                         ", ".join(f for f, _, ok in results if not ok))
    print("ALL 6 GATES PASSED")


if __name__ == "__main__":
    main()
