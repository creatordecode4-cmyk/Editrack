"""Shot 9 (f990-1200, 0:33-0:40) "Liquid wave surf" (MG later: "BREAK THROUGH").

A giant orange liquid wave rises out of a calm orange sea under the warm-taupe sky (floor hidden):
swell -> steepening face -> the lip pitches forward -> collapse. The can surfs the face, climbing
toward the lip (half submerged, leaning into its line), and on beat 49 (f1050) it bursts out
through the lip: spray burst, a liquid tail tears off behind it. A speed ramp (fast launch ->
slow-mo hang) carries it up over the crest; the 24 mm camera, low on the water at first, rushes
forward and up THROUGH the spray (drops crossing the lens) and ends level with the can near the
top of its arc, logo to camera, the can just starting to fall -> shot 10 (landing on the podium).
Opens with a whip-in from above (shot 8 ends on a whip-tilt down).

Wave: one closed liquid body (profile x extrusion) whose cross-section is a spline through
17 control points keyed in 5 phases (swell / steep / pitching / thrown / collapsed); the break
peels along the crest; ripples along the normal; baked as a shape-key flipbook (shots.s08.animated_mesh).
Spray: analytic ballistic droplets in geometry nodes (shots.s08.ballistic_drops).

Phase 3 fix item 18 (realism; light look unchanged):
  - liquid: fx.liquid_surf.mat_drink_wave: dense orange drink (transmission + absorption + light volume
    scatter = turbidity / subsurface glow) instead of a clear glass block that refracted the empty world
    as streaks; capillary chop + crest-parallel draw lines in the bump, a small glossy strip key for
    broken specular; foam / aeration driven by per-vertex data carried on a helper flipbook.
  - foam field (Wave.foam): thin crest line that spills as the lip pitches, a narrow torn lip edge, foam
    streaks dragged down the face, whitewater on the collapse (dissolves as the wave lights go off);
    aeration (milky, less transmission) in the throat / churn.
  - contact (Wave.contact): the can rides 28 mm off the face (was 34 mm = hovering), the face is deformed
    around it (meniscus collar, bow wave, trough) and carries a carved wake with foam edges; mesh columns
    are 8.5 mm apart over the surf / launch zone and the flipbook is keyed every frame through the launch.
  - spray: rooster tail + peeling bow sheet off the can, crest breakup (flattened sheet fragments +
    ligaments + droplets, fx.liquid_surf.shard_drops), torn lip sheet at the launch. Every new drop (and
    the lip spindrift) is rejected if it would cross the BREAK THROUGH claim zone (top-left, f1006-1122).

Round 2 (critic must-fix):
  - colour: saturated drink orange again (no turbidity milk), absorption 14, inner glow 0.12 (mat_wave);
    sharper skin + stronger bump; the glint key is a long thin strip (highlight lines, no white chips).
  - crest foam: narrow (h 0.97-0.995) until the lip breaks, clumped along the crest, lace-dominated shader
    (solid white only where F > 0.5); torn-lip foam only once the lip has thrown (the pre-break steep face
    made isolated chips); no baseline milk on the face; crest foam fades inside the claim box f1008-1050.
  - contact: collar 18 mm (liquid climbs the wall), thin broken meniscus foam instead of a white halo,
    the can's lower third sits IN the drink up to a broken foamy water line (FX_S9_CanFilm), the wake only
    marks the face it carved; the can tears a real notch (geometry) in the lip at the exit f1050-1062.
  - breakup: crest fragments 4-10 mm born just off the lip, spume off the crest top (silhouette), drops die
    when they fall back into the liquid (no dark specks inside the body); per-frame in-view counts printed.
  - spray: clear amber drink drops (fx.liquid_surf.mat_drop); the launch burst and the foreground drops are
    re-drawn when they would spread into the claim box (they may hug the can, which crosses the box edge).
  - cost: emission light sampling off for the glow materials, dense columns only where the can surfs
    (-0.95..0.15), flipbook every frame to f1064 then every 2nd, spray ico subdiv 2.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import lib
from fx import liquid_surf as LS
from shots import s01, s04, s06, s08
from shots.s08 import bake, smooth

SHOT = dict(id=9)
LEAN_X = 6.0                    # deg, surfing lean (+ = top toward the camera side / out of the face)

LAUNCH_F = 1050                 # beat 49 (361 + 49 * 14.0625 = 1050.1)
CAN_ROT_Z = -0.14
Y0, VW = 0.0, 0.0015            # wave frame: world y = Y0 - VW*(f-990) - q   (q: toward the camera)

# ------------------------------------------------------------------ wave profile (q, z), back -> front
PHASES = [
    (990, [(-2.5, 0), (-1.2, 0.03), (-0.7, 0.14), (-0.38, 0.33), (-0.15, 0.47), (0.02, 0.53), (0.12, 0.52),
           (0.20, 0.48), (0.26, 0.43), (0.30, 0.38), (0.34, 0.32), (0.38, 0.26), (0.43, 0.19), (0.50, 0.12),
           (0.65, 0.05), (0.9, 0.015), (2.0, 0)]),
    (1018, [(-2.5, 0), (-1.2, 0.03), (-0.7, 0.15), (-0.38, 0.37), (-0.12, 0.55), (0.06, 0.63), (0.18, 0.63),
            (0.27, 0.59), (0.32, 0.53), (0.32, 0.47), (0.31, 0.41), (0.31, 0.34), (0.33, 0.25), (0.39, 0.15),
            (0.55, 0.06), (0.85, 0.02), (2.0, 0)]),
    (1046, [(-2.5, 0), (-1.2, 0.03), (-0.7, 0.16), (-0.38, 0.40), (-0.10, 0.59), (0.12, 0.66), (0.32, 0.62),
            (0.46, 0.51), (0.52, 0.38), (0.46, 0.35), (0.38, 0.41), (0.29, 0.37), (0.25, 0.25), (0.32, 0.12),
            (0.50, 0.05), (0.85, 0.02), (2.0, 0)]),
    (1100, [(-2.5, 0), (-1.2, 0.03), (-0.7, 0.15), (-0.38, 0.36), (-0.08, 0.52), (0.15, 0.57), (0.40, 0.52),
            (0.58, 0.38), (0.64, 0.20), (0.57, 0.17), (0.47, 0.27), (0.34, 0.28), (0.28, 0.18), (0.33, 0.09),
            (0.48, 0.04), (0.85, 0.02), (2.0, 0)]),
    (1190, [(-2.5, 0), (-1.2, 0.02), (-0.7, 0.09), (-0.38, 0.20), (-0.08, 0.29), (0.15, 0.32), (0.38, 0.30),
            (0.55, 0.24), (0.66, 0.16), (0.70, 0.12), (0.74, 0.09), (0.78, 0.07), (0.82, 0.05), (0.88, 0.04),
            (0.98, 0.03), (1.2, 0.01), (2.0, 0)]),
]
NV_ACT = 230                    # profile samples on the active part (arc-length spaced)
BACK_FLAT = [-16.0, -9.0, -5.5, -3.6]
FRONT_FLAT = [2.8, 4.2, 6.5, 11.0]


def ctrl_at(f):
    """Control polygon at (fractional) frame f: smoothstep blend between neighbouring phases."""
    if f <= PHASES[0][0]:
        return np.array(PHASES[0][1], float)
    for (fa, pa), (fb, pb) in zip(PHASES[:-1], PHASES[1:]):
        if f <= fb:
            u = smooth(fa, fb, f)
            return (1 - u) * np.array(pa, float) + u * np.array(pb, float)
    return np.array(PHASES[-1][1], float)


def catmull(P, n_per=24):
    """Centripetal Catmull-Rom through P (k,2) -> dense polyline."""
    P = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        t0 = 0.0
        t1 = t0 + np.linalg.norm(p1 - p0) ** 0.5 + 1e-6
        t2 = t1 + np.linalg.norm(p2 - p1) ** 0.5 + 1e-6
        t3 = t2 + np.linalg.norm(p3 - p2) ** 0.5 + 1e-6
        for t in np.linspace(t1, t2, n_per, endpoint=False):
            a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
            a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
            a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
            b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
            b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
            out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    out.append(P[-2])
    return np.array(out)


def profile_at(f):
    """Arc-length resampled active profile (NV_ACT, 2) between control points 1 and 15."""
    C = ctrl_at(f)
    D = catmull(C[1:16])
    seg = np.linalg.norm(np.diff(D, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    ss = np.linspace(0, s[-1], NV_ACT)
    q = np.interp(ss, s, D[:, 0]); z = np.interp(ss, s, D[:, 1])
    return np.stack([q, z], axis=1)


def _ss(a, b, x):
    """Vectorised smoothstep (a > b allowed: falling edge)."""
    t = np.clip((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3 - 2 * t)


def column_x(dense=(-0.95, 0.15), dx=0.0085, grow=1.12, reach=7.4):
    """Column positions along the crest: 8.5 mm spacing where the can surfs / launches (contact
    detail, wake, collar), geometric growth outward to +-7.4 m (the far sea only needs the silhouette)."""
    xs = list(np.arange(dense[0], dense[1] + 1e-9, dx))
    step = dx
    while xs[-1] < reach:
        step = min(step * grow, 0.6); xs.append(min(xs[-1] + step, reach))
    step = dx
    while xs[0] > -reach:
        step = min(step * grow, 0.6); xs.insert(0, max(xs[0] - step, -reach))
    return np.array(xs)


class Wave:
    """Precomputed profile bank over phase time; columns along X sample it with a peel offset.

    Fix item 18: per vertex and frame it also produces the data the drink shader needs (foam / aeration
    amount, the can's wake, the arc-length surface coordinate) and it deforms the face around the surfing
    can (meniscus collar, bow wave ahead, trough + wake behind)."""

    def __init__(self, f0, f1):
        self.f0, self.f1 = f0, f1
        self.bank_f = np.arange(f0 - 30, f1 + 31, 1.0)
        self.bank = np.array([profile_at(f) for f in self.bank_f])          # (nb, NV, 2)
        self.x = column_x()
        self.nu = len(self.x)
        self.peel = -16.0 * np.clip(self.x, -1.5, 1.5)                       # frames: the break peels toward -x
        self.hs = np.clip(1.0 - 0.10 * (self.x / 1.2) ** 2, 0.45, 1.0)
        rnd = np.random.default_rng(9)
        self.ph = rnd.uniform(0, 6.28, 16)
        self.can_pose = None             # f -> (centre, axis, travel dir) world, set by build()
        self.calm_mask = None            # (f, X, Yw, Z) -> 0..1 inside the BREAK THROUGH claim box, set by build()
        self.data = {}                   # f -> (N, 3) float32 (foam coverage, aeration, s)

    def column_profiles(self, f):
        """(nu, NV, 2) active profiles at frame f."""
        fx = np.clip(f + self.peel, self.bank_f[0], self.bank_f[-1])
        i = np.clip(np.searchsorted(self.bank_f, fx) - 1, 0, len(self.bank_f) - 2)
        w = (fx - self.bank_f[i])[:, None, None]
        P = (1 - w) * self.bank[i] + w * self.bank[i + 1]
        P = P.copy()
        P[:, :, 1] *= self.hs[:, None]
        return P

    def shift(self, f):
        return Y0 - VW * (f - 990.0)

    # ---------------------------------------------------------------- foam / aeration field
    def foam(self, f, X, q, z, nz, s, front, Yw):
        x = self.x[:, None]; ph = self.ph
        fc = (f + self.peel)[:, None]
        br = _ss(1022.0, 1046.0, fc)                                          # lip pitching -> breaking
        col = _ss(1078.0, 1128.0, fc)                                         # collapse -> whitewater
        zmax = np.maximum(z.max(axis=1, keepdims=True), 1e-3)
        h = z / zmax
        # crest cap: a narrow band (h 0.97-0.995) until the lip is really breaking, widening as it spills,
        # broken along the crest into clumps (never one continuous stripe)
        lo = 0.97 - 0.05 * _ss(0.5, 0.9, br)
        clump = _ss(0.45, 0.70, 0.5 + 0.5 * np.sin(x * 37 + ph[8]) * np.sin(x * 11 + 0.03 * f + ph[9]))
        clump = clump * (0.55 + 0.45 * _ss(0.3, 0.7, 0.5 + 0.5 * np.sin(x * 97 + ph[10] - 0.05 * f)))
        cap = _ss(lo, 0.995, h) * (0.04 + 0.96 * br * br) * (0.10 + 0.90 * clump)
        over = _ss(0.15, -0.45, nz) * _ss(0.22, 0.42, h) * br                 # lip underside / falling curtain
        # torn lip edge: only once the lip has really thrown (tip near crest height); on the steep pre-break
        # face the front-most point jumps between ripple crests column to column -> isolated chips (removed)
        jt = np.argmax(np.where(h > 0.40, q, -9.0), axis=1)
        ar = np.arange(len(jt))
        s_t = s[ar, jt][:, None]; h_t = h[ar, jt][:, None]
        thrown = _ss(0.80, 0.93, h_t) * _ss(1030.0, 1046.0, fc)
        rag = 0.25 + 0.75 * _ss(0.35, 0.65, 0.5 + 0.5 * np.sin(x * 53 + ph[11]) * np.sin(x * 17 - 0.02 * f + ph[12]))
        tip = np.exp(-((s - s_t) / 0.028) ** 2) * br * thrown * rag
        drift = 0.012 * f
        st = (0.5 + 0.22 * np.sin(x * 61 + ph[3]) + 0.18 * np.sin(x * 143 + drift + ph[4])
              + 0.20 * np.sin(x * 23 - 0.6 * drift + ph[5]))
        st = np.clip((st - 0.42) / 0.5, 0.0, 1.0)                              # discrete streaks along x
        br_l = _ss(1034.0, 1058.0, fc)                                        # streaks only once the lip has thrown
        face = front * _ss(0.16, 0.55, h) * (1 - _ss(0.90, 0.98, h)) * st * (0.45 * br_l)
        wn = 0.5 + 0.5 * np.sin(x * 19 + s * 11 + ph[6] + 0.02 * f) * np.sin(x * 7.3 - s * 17 + ph[7])
        white = col * front * _ss(0.015, 0.09, z) * (0.30 + 0.70 * wn)       # whitewater on the collapsed wave
        F = np.maximum(cap, tip) + face + white
        if self.calm_mask is not None:                                        # BREAK THROUGH claim box f1008-1050
            mk = self.calm_mask(f, X, Yw, z)
            if mk is not None:
                F = F * (1.0 - 0.92 * mk)
        far = np.clip(2.2 - np.abs(x) / 2.0, 0.0, 1.0)                        # far columns sit in the haze
        far = far * (1.0 - smooth(1106, 1138, f))     # foam dissolves as the wave lights go off (f1095-1118)
        # aeration (milky, no white foam) only in the throat / falling curtain and the churned collapse;
        # the open face stays clear drink (no baseline milk)
        A = np.maximum(0.30 * over, 0.5 * white)
        return np.clip(F * far, 0.0, 1.0), np.clip(A * far, 0.0, 1.0)

    # ---------------------------------------------------------------- can contact
    def contact(self, f, X, Yw, z, front):
        """-> (normal displacement, wake foam) on the active part."""
        disp = np.zeros_like(z); W = np.zeros_like(z)
        if self.can_pose is None:
            return disp, W
        R, H2 = lib.CAN_R, lib.CAN_H / 2
        ph = self.ph
        wc = 1.0 - smooth(LAUNCH_F - 3, LAUNCH_F + 3, f)
        if wc > 0:
            c, a, vd = self.can_pose(f)
            vx, vy, vz = X - c.x, Yw - c.y, z - c.z
            t = vx * a.x + vy * a.y + vz * a.z
            rx, ry, rz = vx - t * a.x, vy - t * a.y, vz - t * a.z
            d = np.sqrt(rx * rx + ry * ry + rz * rz) + 1e-9
            win = _ss(H2 + 0.012, H2 - 0.004, np.abs(t)) * front
            lead = np.clip((rx * vd.x + ry * vd.y + rz * vd.z) / d, -1.0, 1.0)
            e1 = (vd - a * vd.dot(a)); e1 = e1.normalized() if e1.length > 1e-6 else Vector((1, 0, 0))
            e2 = a.cross(e1)
            ang = np.arctan2(rx * e2.x + ry * e2.y + rz * e2.z, rx * e1.x + ry * e1.y + rz * e1.z)
            # the liquid piles up around the can and climbs its wall (~16 mm at the sides, more on the
            # leading side), bow wave ahead, trough behind
            collar = 0.018 * np.exp(-((d - R - 0.008) / 0.012) ** 2)
            bow = 0.008 * np.exp(-((d - R - 0.012) / 0.016) ** 2) * np.clip(lead, 0, 1) ** 1.5
            trough = -0.008 * np.exp(-((d - R - 0.006) / 0.020) ** 2) * np.clip(-lead, 0, 1)
            disp += wc * win * (collar + bow + trough)
            # contact foam: a thin BROKEN meniscus line + a few bubbles on the bow, no halo
            brk = np.clip(0.2 + 0.8 * np.sin(ang * 5 + 0.7 * f + ph[13]) * np.sin(ang * 3 - 0.4 * f + ph[14]), 0, 1)
            brk2 = np.clip(0.5 + 0.5 * np.sin(ang * 9 - 0.9 * f + ph[15]), 0, 1)
            W = np.maximum(W, wc * win * (0.40 * np.exp(-((d - R - 0.002) / 0.005) ** 2) * (0.3 + 0.7 * brk)
                                          + 0.30 * np.exp(-((d - R - 0.022) / 0.010) ** 2)
                                          * np.clip(lead, 0, 1) * brk2))
        post = 1.0 - smooth(LAUNCH_F + 8, LAUNCH_F + 45, f)
        for k in range(2, 44, 2):                                              # wake: carved line + broken foam edges
            fk = f - k
            if fk > LAUNCH_F or fk < self.f0 - 14 or post <= 0:
                continue
            ck, _, _ = self.can_pose(fk)
            dy = np.maximum(np.abs(Yw - ck.y) - 0.06, 0.0)                     # only ON the face it carved
            dk = np.sqrt((X - ck.x) ** 2 + (z - ck.z) ** 2 + dy * dy)
            rk = 0.024 + 0.0016 * k
            age = np.exp(-k / 22.0) * post
            core = 0.06 * np.exp(-(dk / rk) ** 2)
            wa = np.arctan2(z - ck.z, X - ck.x)
            bk = np.clip(0.15 + 0.85 * np.sin(wa * 4 + k * 0.9 + ph[13]) * np.sin(wa * 7 - k * 0.5), 0, 1)
            edge = 0.55 * np.exp(-((dk - rk) / 0.006) ** 2) * bk
            W = np.maximum(W, front * age * np.maximum(core, edge))
            if k <= 14:
                disp -= front * 0.0045 * np.exp(-(dk / 0.022) ** 2) * np.exp(-k / 6.0) * post
        if LAUNCH_F - 1 <= f < LAUNCH_F + 40:                                   # the can tears a hole in the lip
            c, _, _ = self.can_pose(LAUNCH_F)
            dy = np.maximum(np.abs(Yw - c.y) - 0.05, 0.0)
            dl = np.sqrt((X - c.x) ** 2 + (z - c.z) ** 2 + dy * dy)
            u = (f - LAUNCH_F) / 40.0
            rh = 0.035 + 0.025 * float(np.clip((f - LAUNCH_F) / 10.0, 0.0, 1.0))
            amp = 0.026 * smooth(LAUNCH_F - 1, LAUNCH_F + 1, f) * (1.0 - smooth(LAUNCH_F + 6, LAUNCH_F + 16, f))
            disp -= front * amp * np.exp(-(dl / rh) ** 2)                     # real notch (geometry), not a decal
            wa = np.arctan2(z - c.z, X - c.x)
            bk = np.clip(0.25 + 0.75 * np.sin(wa * 6 + ph[14]) * np.sin(wa * 11 - 0.3 * f), 0, 1)
            W = np.maximum(W, front * (1 - u) * 0.85 * np.exp(-((dl - rh) / 0.012) ** 2) * bk)   # torn foam rim
        return disp, W

    def verts(self, f):
        P = self.column_profiles(f)                                           # (nu, NV, 2)
        nu, nv = P.shape[0], P.shape[1]
        # 2D normals of the profile (pointing out of the liquid: up/front)
        dq = np.gradient(P[:, :, 0], axis=1); dz = np.gradient(P[:, :, 1], axis=1)
        L = np.sqrt(dq ** 2 + dz ** 2) + 1e-9
        nq, nz = -dz / L, dq / L
        X = np.repeat(self.x[:, None], nv, axis=1)
        q, z = P[:, :, 0], P[:, :, 1]
        ph = self.ph; t = f
        rip = (0.0026 * np.sin(X * 23 + q * 17 - 0.09 * t + ph[0]) + 0.0022 * np.sin(X * 41 - q * 31 + 0.12 * t + ph[1])
               + 0.0012 * np.sin(X * 83 + q * 67 - 0.2 * t + ph[2]))
        rip *= np.clip(z / 0.05, 0.3, 1.0)                                    # calmer on the flat sea
        q = q + nq * rip; z = z + nz * rip
        # arc length along the profile + front side (past the crest top)
        seg = np.sqrt(np.diff(q, axis=1) ** 2 + np.diff(z, axis=1) ** 2)
        s = np.concatenate([np.zeros((nu, 1)), np.cumsum(seg, axis=1)], axis=1)
        jc = np.argmax(z, axis=1)
        s_c = s[np.arange(nu), jc][:, None]
        front = 1.0 / (1.0 + np.exp(-(s - s_c) / 0.012))
        F, A = self.foam(f, X, q, z, nz, s, front, self.shift(f) - q)
        disp, W = self.contact(f, X, self.shift(f) - q, z, front)
        F = np.clip(F + W, 0.0, 1.0); A = np.clip(A + 0.3 * W, 0.0, 1.0)
        q = q + nq * disp; z = z + nz * disp
        # flats + bottom closure
        bq = np.array(BACK_FLAT); fq = np.array(FRONT_FLAT)
        Q = np.concatenate([np.repeat(bq[None], nu, 0), q, np.repeat(fq[None], nu, 0),
                            np.repeat(np.array([[fq[-1], fq[-1] * 0 + bq[0]]]), nu, 0)], axis=1)
        Z = np.concatenate([np.zeros((nu, len(bq))), z, np.zeros((nu, len(fq))), np.full((nu, 2), -0.8)], axis=1)
        Xa = np.repeat(self.x[:, None], Q.shape[1], axis=1)
        Yw = self.shift(f) - Q
        V = np.stack([Xa, Yw, Z], axis=2).reshape(-1, 3)
        # shader data on the full loop (flats: no foam, s continues outward)
        zf = np.zeros((nu, len(fq)))
        Fd = np.concatenate([np.zeros((nu, len(bq))), F, zf, np.zeros((nu, 2))], axis=1)
        Wd = np.concatenate([np.zeros((nu, len(bq))), A, zf, np.zeros((nu, 2))], axis=1)
        Sd = np.concatenate([-(q[:, :1] - bq[None]), s, s[:, -1:] + (fq[None] - q[:, -1:]), np.zeros((nu, 2))], axis=1)
        self.data[f] = np.stack([Fd, Wd, Sd], axis=2).reshape(-1, 3).astype(np.float32)
        return V

    def loop_len(self):
        return len(BACK_FLAT) + NV_ACT + len(FRONT_FLAT) + 2

    def faces(self):
        nl = self.loop_len()
        F = []
        for i in range(self.nu - 1):
            a0, b0 = i * nl, (i + 1) * nl
            for j in range(nl):
                j2 = (j + 1) % nl
                F.append((a0 + j, a0 + j2, b0 + j2, b0 + j))
        return F

    def face_q(self, f, x, z_level):
        """q of the FRONT face (below the lip) at height z_level, at column x."""
        P = profile_at(np.clip(f + float(np.interp(x, self.x, self.peel)), self.bank_f[0], self.bank_f[-1]))
        hs = float(np.interp(x, self.x, self.hs))
        q, z = P[:, 0], P[:, 1] * hs
        # walk from the front (end) backward: first crossing of z_level
        for j in range(len(z) - 1, 0, -1):
            if (z[j] - z_level) * (z[j - 1] - z_level) <= 0 and z[j - 1] != z[j]:
                u = (z_level - z[j]) / (z[j - 1] - z[j])
                return q[j] + u * (q[j - 1] - q[j])
        return q[np.argmax(z)]

    def crest(self, f, x):
        P = profile_at(np.clip(f + float(np.interp(x, self.x, self.peel)), self.bank_f[0], self.bank_f[-1]))
        hs = float(np.interp(x, self.x, self.hs))
        j = int(np.argmax(P[:, 1]))
        return P[j, 0], P[j, 1] * hs

    def lip_points(self, f, with_dir=False):
        """World points along the lip tip (front-most active profile point above z 0.15) per column
        (+ the profile tangent there, pointing toward the tip, if with_dir)."""
        P = self.column_profiles(f)
        out = []
        for i in range(self.nu):
            q, z = P[i, :, 0], P[i, :, 1]
            m = z > 0.15
            if not m.any():
                continue
            j = int(np.argmax(np.where(m, q, -9)))
            p = (self.x[i], self.shift(f) - q[j], z[j])
            if with_dir:
                j0 = max(j - 3, 0)
                tq, tz = q[j] - q[j0], z[j] - z[j0]
                n = math.hypot(tq, tz) + 1e-9
                out.append((p, (0.0, -tq / n, tz / n)))
            else:
                out.append(p)
        return out

    def height_at(self, f, x, y):
        """Max liquid height over (x, y) (upper envelope) - for camera clearance checks."""
        P = profile_at(np.clip(f + float(np.interp(x, self.x, self.peel)), self.bank_f[0], self.bank_f[-1]))
        hs = float(np.interp(x, self.x, self.hs))
        q0 = self.shift(f) - y
        zs = [P[j, 1] * hs for j in range(len(P) - 1) if (P[j, 0] - q0) * (P[j + 1, 0] - q0) <= 0]
        return max(zs) if zs else 0.0


def mat_wave():
    """Big-body orange drink (fix item 18): dense drink (transmission + strong amber absorption + inner glow)
    instead of a clear glass block, capillary chop + crest-parallel draw lines in the bump, lacy foam /
    aeration from the carried per-vertex data, aerial perspective (the far sea melts into the taupe sky).

    Round 2 (critic): saturated drink orange, not pastel salmon. The volume scatter (turbidity) lit the body
    with the taupe sky (refraction blocks direct light), which was the milk: it is gone (also -1 s/frame).
    Absorption 8 -> 14 with less green absorbed (orange, not tomato red): the thick body goes deep orange
    with soft internal depth, the thin lip glows amber; inner glow 0.12 (the old value, constant: the
    settled sea at the end keeps the old vivid orange). Sharper skin (roughness 0.012), stronger bump."""
    m = LS.mat_drink_wave("MAT_S9_Wave", frames=(990, 1200), haze=((0.30, 0.19, 0.145), 3.0, 11.0),
                          tint=(1.0, 0.78, 0.42), pale=(1.0, 0.62, 0.28),
                          absorb=(1.0, 0.84, 0.20), absorb_density=14.0, scatter_density=0.0,
                          emit=(1.0, 0.62, 0.14), emit_strength=0.12,
                          rough=0.012, bump_strength=0.8, bump_dist=0.004, lace=True)
    _slim_deep_clone(m)
    return m


def _slim_deep_clone(m):
    """Phase 4: 'Maximum number of closures exceeded: 68 > 64' came from this material (3 Principled BSDFs + 2
    emissions; Cycles reserves the closures of every Principled lobe). The third Principled is only the cheap
    clone used for deep transmission bounces / shadow rays / glossy-seen liquid: a plain clear Principled
    (transmission 1, constant tint / roughness / IOR + the 0.12 inner glow). It becomes the equivalent
    Glass BSDF + Emission (same microfacet dielectric with Fresnel; same glow) -> well under the limit, the
    camera-seen shader (liquid + lacy foam) is untouched."""
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for b in list(N):
        if b.bl_idname != "ShaderNodeBsdfPrincipled":
            continue
        tw = b.inputs["Transmission Weight"]
        if tw.is_linked or tw.default_value < 0.999 or b.inputs["Base Color"].is_linked or b.inputs["Normal"].is_linked:
            continue
        g = N.new("ShaderNodeBsdfGlass"); g.distribution = "MULTI_GGX"
        g.inputs["Color"].default_value = b.inputs["Base Color"].default_value
        g.inputs["Roughness"].default_value = b.inputs["Roughness"].default_value
        g.inputs["IOR"].default_value = b.inputs["IOR"].default_value
        em = N.new("ShaderNodeEmission")
        em.inputs["Color"].default_value = b.inputs["Emission Color"].default_value
        es = b.inputs["Emission Strength"]
        if es.is_linked:
            L(es.links[0].from_socket, em.inputs["Strength"])
        else:
            em.inputs["Strength"].default_value = es.default_value
        ad = N.new("ShaderNodeAddShader"); L(g.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
        for lk in list(b.outputs[0].links):
            L(ad.outputs[0], lk.to_socket)
        N.remove(b)


P4_S9 = dict(key=2.0, rim=0.6, strip=1.0, backrim_tr=0.6,
             # item 23 caustics, gobo fallback: light bounced off the rippling settled sea dancing on the can's
             # lower body (rig space: can base origin, camera along -Y); on f1095 -> end
             gobo=dict(loc=(0.06, -0.30, -0.05), tgt=(0.0, 0.0, 0.035), energy=3.0, color=(1.0, 0.70, 0.40),
                       cone_deg=16.0, scale=40.0, lo=0.3, hi=2.8, width=0.07, rate=0.05))


# ------------------------------------------------------------------ build
def build(ctx):
    s, e, _ = lib.SHOT_TABLE[9]             # 990, 1200
    sc = ctx.sc
    ctx.floor.hide_render = True            # the orange sea replaces the studio table
    s04.cold_can(ctx, density=0.35)          # same sweating can (mostly washed off by the surf)
    s04.open_can(ctx)
    # light look: widen the warm-taupe sky glow and lift its dark edge (sea reflections look there)
    s01.world_glow(center=(0.5, 0.62), spread=1.5)
    s08.warm_edge()
    can = ctx.can
    sc.render.motion_blur_position = "START"

    wave = Wave(s, e)

    # ---------------------------------------------------------- camera path (24 mm), defined first
    CAM_KEYS = [
        (s, Vector((-0.20, -0.93, 0.15))),
        (1025, Vector((0.14, -0.93, 0.18))),
        (LAUNCH_F, Vector((0.45, -0.93, 0.22))),
        (1078, Vector((0.41, -0.99, 0.50))),
        (1108, Vector((0.44, -1.02, 0.84))),
        (1150, Vector((0.44, -0.99, 1.06))),
        (e, Vector((0.43, -0.98, 1.11))),
    ]

    def cam_path(f):
        ks = CAM_KEYS
        if f <= ks[0][0]:
            return ks[0][1].copy()
        for i in range(len(ks) - 1):
            fa, pa = ks[i]; fb, pb = ks[i + 1]
            if f <= fb:
                u = (f - fa) / (fb - fa)
                p0 = ks[max(i - 1, 0)][1]; p3 = ks[min(i + 2, len(ks) - 1)][1]
                u2, u3 = u * u, u * u * u
                return 0.5 * ((2 * pa) + (-p0 + pb) * u + (2 * p0 - 5 * pa + 4 * pb - p3) * u2
                              + (-p0 + 3 * pa - 3 * pb + p3) * u3)
        return ks[-1][1].copy()

    # ---------------------------------------------------------- can: surf -> launch -> slow-mo arc
    def tau(f):
        """Speed ramp after launch: full speed for the burst, easing into ~0.42x slow-mo."""
        t = f - LAUNCH_F
        if t <= 0:
            return t
        k = 22.0
        return 0.42 * t + (1 - 0.42) * k * (1 - math.exp(-t / k))

    def surf_xz(f):
        """The can rides along the face toward camera-right, climbing toward the lip."""
        u = (f - s) / (LAUNCH_F - s)
        x = -0.78 + 0.70 * (0.6 * u + 0.4 * u * u)
        z = 0.13 + 0.10 * smooth(0, 0.8, u) + 0.28 * smooth(0.78, 1.0, u)   # low in the barrel, then up through the lip
        return x, z

    xL, zL = surf_xz(LAUNCH_F)
    qL = wave.face_q(LAUNCH_F, xL, zL)
    P_L = Vector((xL, wave.shift(LAUNCH_F) - qL - 0.034, zL))
    V_L = Vector((0.0030, -0.0020, 0.0165))
    G = -0.00022

    def face_off(f):
        """Can axis offset in front of the undisturbed face: 28 mm while surfing (radius 26.5 mm: the back
        skims the surface and the displaced collar / bow wave wrap it, the base digs in; the old 34 mm left
        it hovering 8 mm off the face, deeper hides it behind the face for this side-on camera), easing to
        the old 34 mm over the last 10 frames so the launch point / post-launch arc are unchanged."""
        return 0.028 + 0.006 * smooth(LAUNCH_F - 10, LAUNCH_F, f)

    def can_center(f):
        if f <= LAUNCH_F:
            x, z = surf_xz(f)
            q = wave.face_q(f, x, z) + face_off(f)    # riding IN the face: back third + base in the liquid
            return Vector((x, wave.shift(f) - q, z))
        t = tau(f)
        return P_L + V_L * t + Vector((0, 0, 0.5 * G * t * t))

    def cam_az(f):
        d = cam_path(f) - can_center(f)
        return math.atan2(d.x, -d.y)

    def can_rot_m(f):
        az = cam_az(f)
        if f <= LAUNCH_F:
            u = (f - s) / (LAUNCH_F - s)
            lean_x = math.radians(LEAN_X + 3 * math.sin((f - s) / 11))   # rides upright, base in the face
            lean_y = math.radians(14 - 4 * u)                            # top toward the travel
            rz = CAN_ROT_Z + az + math.radians(-28)                     # 3/4: logo + lid lip to camera
            R = Matrix.Rotation(rz, 4, "Z")
            T = Matrix.Rotation(lean_y, 4, "Y") @ Matrix.Rotation(lean_x, 4, "X")
            return T @ R
        t = min(1.0, tau(f) / tau(1165))
        lean_x = math.radians(-14) * (1 - smooth(0, 1, t)) + math.radians(2.5 * math.sin(f / 13))
        lean_y = math.radians(10) * (1 - smooth(0, 1, t))
        spin = -2 * math.pi * (1 - smooth(0, 0.55, t))                  # one turn in the burst, then logo-on
        rz = CAN_ROT_Z + az + math.radians(-28) * (1 - smooth(0, 1, t)) + spin
        T = Matrix.Rotation(lean_y, 4, "Y") @ Matrix.Rotation(lean_x, 4, "X")
        return T @ Matrix.Rotation(rz, 4, "Z")

    MID = Vector((0, 0, lib.CAN_H / 2))

    def can_pose(f):
        """(centre, axis, travel direction) for the wave's contact deformation / wake."""
        c = can_center(f)
        a = can_rot_m(f).to_3x3() @ Vector((0, 0, 1))
        v = can_center(f + 0.5) - can_center(f - 0.5)
        return c, a.normalized(), (v.normalized() if v.length > 1e-7 else Vector((1, 0, 0)))

    wave.can_pose = can_pose
    # ---------------------------------------------------------- camera: 24 mm fly-through
    cam, aim = lib.camera_rig(ctx, lens=24.0, fstop=4.0)
    cam.data.clip_start = 0.01
    rj = random.Random(4)
    jit = [Vector((rj.uniform(-1, 1), rj.uniform(-1, 1), rj.uniform(-1, 1))) for _ in range(600)]

    # aim smoothing: lagged follow of the can (operator), whip-in from above at the head
    AIM = {}
    a1 = a2 = can_center(s)
    f2 = s * 2
    while f2 <= e * 2 + 2:
        f = f2 / 2
        tgt = can_center(f) + Vector((0, 0, 0.03 if f < LAUNCH_F else 0.0))
        if f < LAUNCH_F:          # frame the wave too: look a bit above / behind the can (the curl)
            tgt = tgt + Vector((-0.10, 0.05, 0.10)) * (1 - smooth(1025, LAUNCH_F, f))
        a1 = a1 + (tgt - a1) * 0.22
        a2 = a2 + (a1 - a2) * 0.22
        AIM[f2] = a2.copy()
        f2 += 1

    def cam_loc(f):
        c = cam_path(f)
        t = f - LAUNCH_F
        if 0 <= t < 4:                                            # 3-frame burst shake
            c = c + jit[int(f * 2) % 600] * 0.006 * (1 - t / 4)
        if 1060 <= f < 1125:                                      # buffeting in the spray
            c = c + jit[int(f * 2 + 300) % 600] * 0.0015
        return c

    def aim_loc(f):
        a = AIM[round(max(f, s) * 2)].copy()
        if f < s + 5:                                             # whip-in from above (continues shot 8's tilt)
            a += Vector((0, 0, 0.9 * math.exp(-(f - s) / 1.1)))
        return a

    bake(cam, "location", cam_loc, s, e)
    bake(aim, "location", aim_loc, s, e)
    foc = bpy.data.objects.new("CAM_S9_Focus", None); sc.collection.objects.link(foc)
    bake(foc, "location", lambda f: can_center(f), s, e)
    cam.data.dof.focus_object = foc

    # ---------------------------------------------------------- screen-space claim zone (BREAK THROUGH)
    sw = cam.data.sensor_width; tan_h = 0.5 * sw / cam.data.lens; tan_v = tan_h * 9.0 / 16.0

    def to_screen(p, f):
        """Window coords (x right, y up, 0..1) of world point p at frame f, analytic (track-to rig)."""
        c = cam_loc(f); fw = (aim_loc(f) - c).normalized()
        rt = fw.cross(Vector((0, 0, 1))).normalized(); up = rt.cross(fw)
        d = Vector(p) - c; zf = d.dot(fw)
        if zf <= 1e-4:
            return None
        return 0.5 + 0.5 * d.dot(rt) / (zf * tan_h), 0.5 + 0.5 * d.dot(up) / (zf * tan_v)

    can_scr = {}

    def crosses_calm(d, drag=0.0, box=(0.0, 0.57, 0.47, 1.0), frames=(1006, 1122), near_can=0.0):
        """True if drop d enters the claim box. near_can > 0: a drop still within that screen radius
        (width units, aspect-corrected) of the can does not count - the can itself flies through the
        box's right edge at the launch, so the burst may hug it but must not spread into the box."""
        p0, v0, t0 = Vector(d["p"]), Vector(d["v"]), d["t0"]
        f = max(t0, frames[0])
        while f <= min(t0 + d.get("life", 999), frames[1]):
            dt = f - t0
            k = (1 - math.exp(-drag * dt)) / drag if drag > 0 else dt
            p = p0 + v0 * k + Vector((0, 0, 0.5 * -0.00020 * dt * dt))
            sxy = to_screen(p, f)
            if sxy and box[0] <= sxy[0] <= box[1] and box[2] <= sxy[1] <= box[3]:
                if near_can <= 0:
                    return True
                if f not in can_scr:
                    can_scr[f] = to_screen(can_center(f), f)
                cs = can_scr[f]
                if cs is None or math.hypot(sxy[0] - cs[0], (sxy[1] - cs[1]) * 9.0 / 16.0) > near_can:
                    return True
            f += 2.0
        return False

    def calm_mask(f, X, Yw, Z):
        """Soft 0..1 weight of wave vertices inside the BREAK THROUGH claim box (top-left, x < 0.57,
        y-up > 0.47) while the text is being set up (f1008-1050, eased in/out): the crest foam fades there."""
        tw = smooth(998, 1008, f) * (1.0 - smooth(1050, 1062, f))
        if tw <= 0:
            return None
        c = cam_loc(f); fw = (aim_loc(f) - c).normalized()
        rt = fw.cross(Vector((0, 0, 1))).normalized(); up = rt.cross(fw)
        dx, dy, dz = X - c.x, Yw - c.y, Z - c.z
        zf = np.maximum(dx * fw.x + dy * fw.y + dz * fw.z, 1e-4)
        sx = 0.5 + 0.5 * (dx * rt.x + dy * rt.y + dz * rt.z) / (zf * tan_h)
        sy = 0.5 + 0.5 * (dx * up.x + dy * up.y + dz * up.z) / (zf * tan_v)
        return tw * _ss(0.63, 0.55, sx) * _ss(0.41, 0.49, sy)

    wave.calm_mask = calm_mask

    # shape keys: every frame while the can carves the face and tears the lip (contact features move
    # ~12 mm / frame), every 2nd frame once the can has left (the wake / hole only fade, slowly)
    frames = list(range(s - 1, LAUNCH_F + 15)) + list(range(LAUNCH_F + 16, e + 2, 2))
    juice = mat_wave()
    wo = s08.animated_mesh("FX_S9_Wave", wave.faces(), frames, wave.verts, juice)
    wo.visible_shadow = False
    wo.data.update()
    nrm = wo.data.polygons[0].normal                    # first quad: top of the far back sea
    if nrm.z < 0:
        wo.data.flip_normals()
    LS.carry_point_data(wo, "FX_S9_WaveData", frames, lambda f: wave.data[f], attr="fx")
    wave.data.clear()
    # report how deep the can's top / base sit in the face while surfing (q > 0 = outside, metres)
    for f in (995, 1015, 1035, 1049):
        R = can_rot_m(f).to_3x3(); c = can_center(f)
        out = []
        for zz in (-0.06, 0.0, 0.06):
            pnt = c + R @ Vector((0, 0, zz))
            x_ = pnt.x; q_ = wave.shift(f) - pnt.y
            out.append(round(q_ - wave.face_q(f, x_, pnt.z) - lib.CAN_R, 3))
        print("S9 surf depth f%d base/mid/top gap:" % f, out)

    def can_loc(f):
        R = can_rot_m(f)
        return can_center(f) - (R.to_3x3() @ MID)

    bake(can, "location", can_loc, s, e)
    prev = [None]

    def can_eul(f):
        eu = can_rot_m(f).to_euler("XYZ", prev[0]) if prev[0] is not None else can_rot_m(f).to_euler("XYZ")
        prev[0] = eu
        return eu

    bake(can, "rotation_euler", can_eul, s, e)
    lib.lights_follow(ctx)
    # the studio rig keeps its look relative to the camera (it was built for a camera at -Y)
    bake(ctx.rig, "rotation_euler", lambda f: (0.0, 0.0, cam_az(f)), s, e)
    # phase 4 item 23: the studio rig (can only, turns with the camera) gets the shots 6-8 layout: large softbox
    # key upper-left, peach rims behind, one long strip camera-right (shots.s06.p4_rig)
    s06.p4_rig(ctx, key_gain=P4_S9["key"], rim_gain=P4_S9["rim"], strip_gain=P4_S9["strip"])
    card = bpy.data.objects.get("SET_Card_Overhead")
    if card:
        card.hide_render = True              # its reflection would sit in the open sea
    print("S9 launch point", tuple(round(v, 3) for v in P_L), "end", tuple(round(v, 3) for v in can_center(e)))

    # ---------------------------------------------------------- wet water line on the can (contact)
    # a thin drink film over the can's lower third while it surfs: high on the face side and the leading
    # side (the liquid climbs the wall there), low and broken on the camera side, a lacy foam line on top;
    # it drains off in the first frames of the launch
    NA, VR = 72, [0.0, 0.30, 0.55, 0.72, 0.84, 0.92, 0.97, 1.0]
    RF = lib.CAN_R + 0.0007
    film_ph = [random.Random(31).uniform(0, 6.28) for _ in range(4)]

    def film_verts(f):
        c, a, vd = can_pose(f)
        ef = Vector((0, 1, 0)) - a * a.y; ef.normalize()                   # toward the face (+y)
        eb = a.cross(ef)
        el = vd - a * vd.dot(a); el = el.normalized() if el.length > 1e-6 else Vector((1, 0, 0))
        base = c - a * (lib.CAN_H / 2)
        drain = 1.0 - smooth(LAUNCH_F, LAUNCH_F + 6, f)
        V = []
        for v in VR:
            for i in range(NA):
                phi = 2 * math.pi * i / NA
                dr = ef * math.cos(phi) + eb * math.sin(phi)
                face_side = 0.5 + 0.5 * math.cos(phi)
                hw = (0.016 + 0.032 * face_side ** 1.5 + 0.012 * max(0.0, dr.dot(el)) ** 2
                      + 0.0035 * math.sin(5 * phi + 0.55 * f + film_ph[0]) + 0.0025 * math.sin(11 * phi - 0.9 * f + film_ph[1])
                      + 0.0015 * math.sin(23 * phi + 1.3 * f + film_ph[2]))
                hw = max(hw, 0.006) * drain
                z0 = 0.004 * drain
                rf = RF + 0.0035 * (1.0 - v) ** 2 * drain               # the liquid is thicker at the base
                V.append(tuple(base + a * (z0 + v * max(hw - z0, 0.0)) + dr * rf))
        return np.array(V)

    FF = []
    for j in range(len(VR) - 1):
        for i in range(NA):
            i2 = (i + 1) % NA
            FF.append((j * NA + i, j * NA + i2, (j + 1) * NA + i2, (j + 1) * NA + i))
    film = s08.animated_mesh("FX_S9_CanFilm", FF, list(range(s - 1, LAUNCH_F + 8)), film_verts,
                             LS.mat_film("MAT_S9_CanFilm", frames=(s, LAUNCH_F + 10)))
    fu = []
    for v in VR:
        for i in range(NA):
            fu.append((2 * math.pi * i / NA * lib.CAN_R, v, v))
    at_ = film.data.attributes.new("fu", "FLOAT_VECTOR", "POINT")
    at_.data.foreach_set("vector", np.asarray(fu, np.float32).ravel())
    film.visible_shadow = False
    lib.show_between(film, s - 5, LAUNCH_F + 7)

    # ---------------------------------------------------------- spray
    rnd = random.Random(99)
    # clear, lightly tinted drink drops (water-drop optics + amber volume absorption): colour from the path
    # length (1-3 mm drops pale gold and see-through, cm-size fragments / the tail saturated orange)
    jdrop = LS.mat_drop("MAT_S9_Drops", density=40.0)
    drops = []

    def keep(d, near_can=0.0):
        return not crosses_calm(d, near_can=near_can)

    # (1) launch burst: from the lip around the exit point, up + toward the camera; drops that would cross
    # the BREAK THROUGH claim box are re-drawn (the burst opens toward screen-right / down instead)
    n_ok, tries = 0, 0
    while n_ok < 480 and tries < 6000:
        tries += 1
        a = rnd.uniform(0, 2 * math.pi); r = abs(rnd.gauss(0, 0.05))
        p = P_L + Vector((r * math.cos(a), -0.02, 0.02 + r * math.sin(a) * 0.6))
        d = Vector((rnd.gauss(0.35, 0.45), -abs(rnd.gauss(0.45, 0.35)), abs(rnd.gauss(1.0, 0.35)))).normalized()
        spd = rnd.uniform(0.005, 0.034) * (0.6 + 0.4 * rnd.random())
        dr = dict(p=tuple(p), v=tuple(d * spd), t0=LAUNCH_F + rnd.uniform(-1.5, 3.0), life=200,
                  r=rnd.uniform(0.0006, 0.0030) ** 1.0 * (1.0 if rnd.random() < 0.8 else 2.4))
        if keep(dr, near_can=0.12):
            drops.append(dr); n_ok += 1
    print("S9 launch burst kept %d of %d" % (n_ok, tries))
    # (1b) surf spray: a fan thrown off behind the can while it rides the face
    for i in range(170):
        f0 = rnd.uniform(s - 4, LAUNCH_F)
        c = can_center(f0)
        v = Vector((-rnd.uniform(0.002, 0.007), -rnd.uniform(0.0, 0.004), rnd.uniform(0.003, 0.010)))
        drops.append(dict(p=tuple(c + Vector((-0.015, -0.02, -0.03))), v=tuple(v), t0=f0, life=45,
                          r=rnd.uniform(0.0007, 0.0028)))
    # (2) spindrift off the lip along the crest (continuous)
    for i in range(380):
        f0 = rnd.uniform(1020, 1185)
        lips = wave.lip_points(f0)
        lips = [p for p in lips if abs(p[0]) < 1.6]
        if not lips:
            continue
        x, y, z = lips[rnd.randrange(len(lips))]
        v = Vector((rnd.gauss(0, 0.001), -rnd.uniform(0.002, 0.007), rnd.uniform(0.002, 0.009)))
        drops.append(dict(p=(x, y, z), v=tuple(v), t0=f0, life=120, r=rnd.uniform(0.0008, 0.004), calm=True))
    # (3) big foreground drops that the camera flies through (placed along the camera path; re-drawn if
    # they would cross the claim box)
    n_ok, tries = 0, 0
    while n_ok < 70 and tries < 2000:
        tries += 1
        f0 = rnd.uniform(1052, 1125)
        c_ = cam_path(f0 + 4) + Vector((rnd.gauss(-0.05, 0.08), rnd.uniform(0.06, 0.30), rnd.gauss(0.05, 0.08)))
        dr = dict(p=tuple(c_), v=(rnd.gauss(0, 0.001), rnd.gauss(-0.002, 0.001), rnd.uniform(-0.001, 0.003)),
                  t0=f0, life=60, r=rnd.uniform(0.0015, 0.004))
        if keep(dr):
            drops.append(dr); n_ok += 1
    print("S9 foreground drops kept %d of %d" % (n_ok, tries))


    # liquid tail torn off behind the can at the launch (tapered tube along the recent path)
    def tail_verts(f):
        n_r, n_s = 28, 12
        age = f - LAUNCH_F
        L = min(1.0, max(0.0, age / 6.0)) * (1 - smooth(LAUNCH_F + 22, LAUNCH_F + 34, f))
        pts = []
        for k in range(n_r):
            u = k / (n_r - 1)
            ff = f - u * 9.0 * max(L, 0.02)
            c = can_center(max(ff, LAUNCH_F - 2)) - (can_rot_m(ff).to_3x3() @ MID) * 0.85
            pts.append(c)
        V = []
        for k in range(n_r):
            u = k / (n_r - 1)
            p = pts[k]
            tdir = (pts[min(k + 1, n_r - 1)] - pts[max(k - 1, 0)])
            tdir = tdir.normalized() if tdir.length > 1e-7 else Vector((0, 0, 1))
            a = tdir.orthogonal().normalized(); b = tdir.cross(a).normalized()
            rad = (0.016 * (1 - u) ** 0.7 + 0.002) * max(L, 0.001)
            rad *= 1.0 + 0.35 * math.sin(u * 17 + f * 0.5)          # necking / beads
            for j in range(n_s):
                ang = 2 * math.pi * j / n_s
                V.append(tuple(p + (a * math.cos(ang) + b * math.sin(ang)) * rad))
        return np.array(V)

    n_r, n_s = 28, 12
    TF = []
    for k in range(n_r - 1):
        for j in range(n_s):
            j2 = (j + 1) % n_s
            TF.append((k * n_s + j, k * n_s + j2, (k + 1) * n_s + j2, (k + 1) * n_s + j))
    tail = s08.animated_mesh("FX_S9_Tail", TF, [LAUNCH_F + 0.5 * i for i in range(0, 70)], tail_verts,
                             LS.mat_drop("MAT_S9_Tail", density=34.0, tint=(1.0, 0.84, 0.60), emit_strength=0.03))
    tail.visible_shadow = False
    lib.show_between(tail, LAUNCH_F, LAUNCH_F + 34)

    # ---------------------------------------------------------- fix 18: breakup + surf spray (new RNG stream)
    r2 = random.Random(1809)
    sd, sh = [], []                          # small ligament drops, flattened sheet shards
    n_face = Vector((0.0, -0.8, 0.6)).normalized()
    R = lib.CAN_R
    # (4) surf spray off the can: rooster tail from the trailing contact line, sheet peeling off the bow
    for i in range(1100):
        f0 = r2.uniform(s - 3, LAUNCH_F - 1)
        c, a, vd = can_pose(f0)
        p = c - vd * (R + 0.002) + a * r2.uniform(-0.030, 0.015) + n_face * r2.uniform(0.016, 0.026)   # off the collar
        v = (-vd * r2.uniform(0.003, 0.010) + n_face * r2.uniform(0.002, 0.007)
             + Vector((0, 0, r2.uniform(0.0, 0.005))) + Vector([r2.gauss(0, 0.0008) for _ in range(3)]))
        sd.append(dict(p=tuple(p), v=tuple(v), t0=f0, life=r2.uniform(16, 30), r=r2.uniform(0.0008, 0.0032)))
    for i in range(380):
        f0 = r2.uniform(s - 3, LAUNCH_F - 1)
        c, a, vd = can_pose(f0)
        side = r2.choice((-1.0, 1.0))
        p = c + vd * R * 0.6 + n_face * (R * 0.8 + 0.008) + a * r2.uniform(-0.03, 0.01)
        v = (vd * r2.uniform(0.001, 0.005) + n_face * r2.uniform(0.003, 0.008) + Vector((0, 0, r2.uniform(0.0, 0.004))))
        sh.append(dict(p=tuple(p), v=tuple(v), t0=f0, life=r2.uniform(12, 24), r=r2.uniform(0.0018, 0.0042),
                       fl=r2.uniform(0.22, 0.5), roll=r2.uniform(0, math.pi)))
    # (5) crest breakup: the pitching lip tears into sheet fragments + ligaments + droplets
    lip_cache = {}

    def lips_at(fi):
        if fi not in lip_cache:
            lip_cache[fi] = [(p, d) for (p, d) in wave.lip_points(fi, with_dir=True)
                             if abs(p[0]) < 1.4 and fi + float(np.interp(p[0], wave.x, wave.peel)) > 1032]
        return lip_cache[fi]

    # (sizes up: 4-10 mm sheet fragments, 1.2-4 mm ligaments / drops, so they read at 1 m through a 24 mm;
    # most of them while the lip throws in frame, f1036-1072)
    for i in range(2000):
        f0 = r2.uniform(1036, 1072) if r2.random() < 0.6 else r2.uniform(1028, 1135)
        L_ = lips_at(int(f0))
        if not L_:
            continue
        (x, y, z), (tx, ty, tz) = L_[r2.randrange(len(L_))]
        t_ = Vector((tx, ty, tz))
        v = (t_ * r2.uniform(0.004, 0.012) + Vector((r2.gauss(0, 0.0012), -r2.uniform(0.0, 0.004), r2.uniform(0.002, 0.008))))
        big = r2.random() < 0.40
        rr = r2.uniform(0.004, 0.010) if big else r2.uniform(0.0012, 0.004)
        # born just OFF the lip (radius + a few mm along the throw), never inside the liquid body
        p = tuple(Vector((x + r2.gauss(0, 0.004), y, z)) + t_ * (rr + 0.004) + Vector((0, -0.002, 0.003)))
        if big:
            sh.append(dict(p=p, v=tuple(v), t0=f0, life=70, r=rr, fl=r2.uniform(0.15, 0.30), roll=r2.uniform(0, math.pi),
                           crest=True))
        else:
            sd.append(dict(p=p, v=tuple(v), t0=f0, life=80, r=rr, crest=True))
    # (5b) spume off the crest TOP: as the lip throws, the crest ridge tears into ligaments and droplets
    # that fly up / back and fall behind - seen against the sky on the silhouette, where breakup reads
    top_cache = {}

    def crest_tops(fi):
        if fi not in top_cache:
            P = wave.column_profiles(fi)
            out = []
            for i in range(wave.nu):
                x = wave.x[i]
                if not (-1.0 < x < 0.35) or fi + wave.peel[i] < 1036:
                    continue
                j = int(np.argmax(P[i, :, 1]))
                out.append((x, wave.shift(fi) - P[i, j, 0], P[i, j, 1]))
            top_cache[fi] = out
        return top_cache[fi]

    for i in range(1300):
        f0 = r2.uniform(1038, 1078)
        T_ = crest_tops(int(f0))
        if not T_:
            continue
        x, y, z = T_[r2.randrange(len(T_))]
        lig = r2.random() < 0.3
        rr = r2.uniform(0.0025, 0.006) if lig else r2.uniform(0.0010, 0.0035)
        v = Vector((r2.gauss(0.0015, 0.0015), r2.uniform(0.0, 0.005), r2.uniform(0.004, 0.011)))
        p = (x + r2.gauss(0, 0.003), y + r2.gauss(0, 0.004), z + rr + 0.003)
        if lig:
            sh.append(dict(p=p, v=tuple(v), t0=f0, life=60, r=rr, fl=r2.uniform(0.2, 0.35), roll=r2.uniform(0, math.pi),
                           crest=True))
        else:
            sd.append(dict(p=p, v=tuple(v), t0=f0, life=60, r=rr, crest=True))
    # (6) the lip sheet the can rips open at the launch: flattened fragments thrown with the burst
    for i in range(240):
        a_ = r2.uniform(0, 2 * math.pi); rr = abs(r2.gauss(0, 0.035))
        p = P_L + Vector((rr * math.cos(a_), -0.015, 0.01 + rr * math.sin(a_) * 0.6))
        d = Vector((r2.gauss(0.3, 0.5), -abs(r2.gauss(0.35, 0.3)), abs(r2.gauss(0.9, 0.4)))).normalized()
        sh.append(dict(p=tuple(p), v=tuple(d * r2.uniform(0.004, 0.022)), t0=LAUNCH_F + r2.uniform(-1.0, 2.5), life=120,
                       r=r2.uniform(0.003, 0.008), fl=r2.uniform(0.15, 0.40), roll=r2.uniform(0, math.pi)))
    # drops that fall back INTO the wave die there (inside the dense body they rendered as dark specks)
    def inside_liquid(f, x, y, z):
        """Point-in-liquid test on the profile (vertical ray up: an odd number of surface crossings above
        the point = inside; the open barrel under the throwing lip has two -> outside)."""
        hs = float(np.interp(x, wave.x, wave.hs))
        fx = float(np.clip(f + np.interp(x, wave.x, wave.peel), wave.bank_f[0], wave.bank_f[-1]))
        i = int(np.clip(np.searchsorted(wave.bank_f, fx) - 1, 0, len(wave.bank_f) - 2))
        w = fx - wave.bank_f[i]
        P = (1 - w) * wave.bank[i] + w * wave.bank[i + 1]
        q0 = wave.shift(f) - y
        dq = P[:, 0] - q0
        k = np.where(dq[:-1] * dq[1:] <= 0)[0]
        if not len(k):
            return z < 0.0
        u = dq[k] / (dq[k] - dq[k + 1] + 1e-12)
        zc = (P[k, 1] + u * (P[k + 1, 1] - P[k, 1])) * hs
        return int(np.sum(zc > z)) % 2 == 1

    def clip_life(dl, drag=0.0):
        n = 0
        for d in dl:
            p0, v0, t0, r = Vector(d["p"]), Vector(d["v"]), d["t0"], d["r"]
            dt = 2.0
            while dt <= d.get("life", 999):
                k = (1 - math.exp(-drag * dt)) / drag if drag > 0 else dt
                p = p0 + v0 * k + Vector((0, 0, 0.5 * -0.00020 * dt * dt))
                if inside_liquid(t0 + dt, p.x, p.y, p.z + r):
                    d["life"] = dt; n += 1
                    break
                dt += 1.0
        return n

    print("S9 drops ending in the liquid: fine %d, shards %d" % (clip_life(sd), clip_life(sh, 0.015)))

    # keep the BREAK THROUGH claim zone calm (top-left, f1008-1120): drop anything that would cross it
    # (the new spray + the lip spindrift, whose emitters moved with the denser crest columns)
    n0 = len(sd) + len(sh) + len(drops)
    drops = [d for d in drops if not (d.get("calm") and crosses_calm(d))]
    spray = s08.ballistic_drops("FX_S9_Spray", drops, jdrop, gravity=-0.00020, stretch=0.7, subdiv=2)
    sd = [d for d in sd if d["life"] >= 3 and not crosses_calm(d)]                 # (life < 3: died in the liquid
    sh = [d for d in sh if d["life"] >= 3 and not crosses_calm(d, drag=0.015)]     #  at birth, never seen)
    print("S9 fix18 calm-zone + dead-at-birth rejects: %d" % (n0 - len(sd) - len(sh) - len(drops)))
    spray_s = LS.shard_drops("FX_S9_SprayFine", sd, jdrop, gravity=-0.00020, stretch=0.9, max_stretch=4.0, subdiv=2)
    shards = LS.shard_drops("FX_S9_Shards", sh, jdrop, gravity=-0.00020, stretch=1.6, max_stretch=5.0, subdiv=2,
                            drag=0.015)
    print("S9 fix18 drops %d shards %d" % (len(sd), len(sh)))

    def in_view(dl, f, drag=0.0):
        n = 0
        for d in dl:
            dt = f - d["t0"]
            if dt < 0 or dt > d.get("life", 999):
                continue
            k = (1 - math.exp(-drag * dt)) / drag if drag > 0 else dt
            p = Vector(d["p"]) + Vector(d["v"]) * k + Vector((0, 0, 0.5 * -0.00020 * dt * dt))
            sxy = to_screen(p, f)
            if sxy and 0 <= sxy[0] <= 1 and 0 <= sxy[1] <= 1:
                n += 1
        return n

    crest_sd = [d for d in sd if d.get("crest")]
    crest_sh = [d for d in sh if d.get("crest")]
    print("S9 crest fragments: %d, median life %.0f frames" % (len(crest_sh), float(np.median([d["life"] for d in crest_sh]))))
    for f in (1040, 1045, 1050, 1055, 1060):
        print("S9 crest breakup in view f%d: drops %d, sheet fragments %d"
              % (f, in_view(crest_sd, f), in_view(crest_sh, f, 0.015)))

    # clearance report (camera must never enter the liquid)
    worst = 9.0
    for f in range(s, e + 1, 3):
        c = cam_loc(f)
        h = wave.height_at(f, c.x, c.y)
        worst = min(worst, c.z - h)
    print("S9 camera min clearance above liquid: %.3f m" % worst)

    # ---------------------------------------------------------- big-scale wave lighting
    def area(name, loc, target, size, energy, color, size_y=None):
        ld = bpy.data.lights.new(name, "AREA"); ld.energy = energy; ld.color = color
        if size_y:
            ld.shape = "RECTANGLE"; ld.size = size; ld.size_y = size_y
        else:
            ld.size = size
        o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
        o.location = Vector(loc)
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        o.visible_camera = False
        return o

    big = [area("LGT_S9_SkyKey", (-1.4, -1.8, 2.6), (-0.3, -0.4, 0.3), 2.5, 70.0, (1.0, 0.93, 0.86)),
           area("LGT_S9_BackRim", (-1.2, 2.0, 1.4), (0, -0.4, 0.4), 3.0, 140.0, (1.0, 0.62, 0.38)),
           area("LGT_S9_Strip", (1.9, -0.2, 0.6), (-0.3, -0.4, 0.35), 2.2, 35.0, (1.0, 0.88, 0.78), size_y=0.12),
           # fix 18: glossy-only keys (the big softboxes stay glossy-invisible): long THIN strips, whose
           # reflections are highlight lines that follow the curvature and break up on the chop (a 6 cm wide
           # key mirrored in the defocused face read as flat white chips)
           area("LGT_S9_Glint", (-0.5, -1.9, 1.95), (0.0, -0.45, 0.3), 1.8, 50.0, (1.0, 0.95, 0.88), size_y=0.012),
           # lip glint: sparkle on the torn lip around the can as it bursts out
           area("LGT_S9_LipGlint", (-1.6, -0.7, 1.7), (-0.375, -0.34, 0.2), 1.2, 40.0, (1.0, 0.95, 0.88),
                size_y=0.012)]
    big[3].visible_diffuse = False
    big[4].visible_diffuse = False

    # light linking: the studio rig (follows the can) lights only the can -> no softbox reflections
    # floating on the open sea; the big wave lights light only the liquid -> the can keeps its look
    def descendants(o):
        out = [o]
        for c in o.children:
            out += descendants(c)
        return out

    can_coll = bpy.data.collections.new("LL_S9_Can")
    for o in descendants(can):
        if o.type in ("MESH", "CURVE"):
            can_coll.objects.link(o)
    liq_coll = bpy.data.collections.new("LL_S9_Liquid")
    for o in (wo, spray, tail, spray_s, shards, film):
        liq_coll.objects.link(o)
    can_coll.objects.link(film)              # the film sits on the can: lit by both rigs
    for l in ctx.lights:
        l.light_linking.receiver_collection = can_coll
    for l in big:
        l.light_linking.receiver_collection = liq_coll
    for l in big[:2]:
        l.visible_glossy = False             # no big softbox mirrors on the sea, the strip gives the crest glint
    # glint keys are flagged off where their only reflection in frame is a defocused smooth patch of the
    # trough (f1012-1040: white chips right of the can) or where they only make a patch on the lip above
    # the can (lip glint before the launch); fades of 4-8 frames under a moving camera
    glint_keys = {"LGT_S9_Glint": [(s, 1.0), (1008, 1.0), (1014, 0.0), (1036, 0.0), (1044, 1.0)],
                  "LGT_S9_LipGlint": [(s, 0.0), (1046, 0.0), (1050, 1.0), (1068, 1.0), (1080, 0.0)]}
    for l in big:                            # wave lights only while the wave is in frame
        l.visible_transmission = False
    # phase 4 item 23: a dim twin of the peach-orange back rim reaches the camera THROUGH the liquid (refraction
    # rays only), so the thin lip / spray / tail glow backlit amber; the full-power rim seen through the face
    # blew it out to pink-white under the PBR-Neutral view (tested), so the twin carries P4_S9["backrim_tr"]
    br = big[1]
    tw = area("LGT_P4_S9_BackTr", tuple(br.location), (0, -0.4, 0.4), 3.0, br.data.energy * P4_S9["backrim_tr"],
              tuple(br.data.color))
    for attr in ("visible_diffuse", "visible_glossy", "visible_volume_scatter"):
        setattr(tw, attr, False)
    thin = bpy.data.collections.new("LL_S9_ThinLiquid")     # round 2: spray / tail / fine spray / shards only
    for o in (spray, tail, spray_s, shards):                 # (the thick wave body stays deep orange)
        thin.objects.link(o)
    tw.light_linking.receiver_collection = thin
    big.append(tw)
    for l in big:
        e0 = l.data.energy
        keys = [(f, e0 * v) for f, v in glint_keys.get(l.name, [(s, 1.0)])]
        keys += [(1095, keys[-1][1] if l.name != "LGT_S9_Glint" else e0), (1118, 0.0)]
        for f, v in keys:
            l.data.energy = v; l.data.keyframe_insert("energy", frame=f)
    # phase 4 round 2 (item 23 caustics, gobo fallback): light bounced off the rippling settled sea dances on the
    # can's lower body once it hangs above the calm sea (MNEE / shadow-ray nets: nothing readable at 24 mm)
    gb = s06.p4_caustic_gobo(ctx, None, [(s, 0.0), (1095, 1.0)], name="LGT_P4_S9_SeaCaustic", **P4_S9["gobo"])
    gb.light_linking.receiver_collection = can_coll
