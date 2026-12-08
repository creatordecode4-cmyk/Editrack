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
"""
import math
import random

import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import lib
from shots import s01, s04, s08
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


class Wave:
    """Precomputed profile bank over phase time; columns along X sample it with a peel offset."""

    def __init__(self, f0, f1, nu=150):
        self.f0, self.f1 = f0, f1
        self.bank_f = np.arange(f0 - 30, f1 + 31, 1.0)
        self.bank = np.array([profile_at(f) for f in self.bank_f])          # (nb, NV, 2)
        u = np.linspace(-1, 1, nu)
        self.x = 1.35 * u + 6.0 * u ** 5                                     # ~1.8 cm at the centre, 7.4 m out
        self.nu = nu
        self.peel = -16.0 * np.clip(self.x, -1.5, 1.5)                       # frames: the break peels toward -x
        self.hs = np.clip(1.0 - 0.10 * (self.x / 1.2) ** 2, 0.45, 1.0)
        rnd = np.random.default_rng(9)
        self.ph = rnd.uniform(0, 6.28, 6)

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
        # flats + bottom closure
        cols = []
        bq = np.array(BACK_FLAT); fq = np.array(FRONT_FLAT)
        Q = np.concatenate([np.repeat(bq[None], nu, 0), q, np.repeat(fq[None], nu, 0),
                            np.repeat(np.array([[fq[-1], fq[-1] * 0 + bq[0]]]), nu, 0)], axis=1)
        Z = np.concatenate([np.zeros((nu, len(bq))), z, np.zeros((nu, len(fq))), np.full((nu, 2), -0.8)], axis=1)
        Xa = np.repeat(self.x[:, None], Q.shape[1], axis=1)
        Yw = self.shift(f) - Q
        V = np.stack([Xa, Yw, Z], axis=2).reshape(-1, 3)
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

    def lip_points(self, f):
        """World points along the lip tip (front-most active profile point above z 0.15) per column."""
        P = self.column_profiles(f)
        out = []
        for i in range(self.nu):
            q, z = P[i, :, 0], P[i, :, 1]
            m = z > 0.15
            if not m.any():
                continue
            j = int(np.argmax(np.where(m, q, -9)))
            out.append((self.x[i], self.shift(f) - q[j], z[j]))
        return out

    def height_at(self, f, x, y):
        """Max liquid height over (x, y) (upper envelope) - for camera clearance checks."""
        P = profile_at(np.clip(f + float(np.interp(x, self.x, self.peel)), self.bank_f[0], self.bank_f[-1]))
        hs = float(np.interp(x, self.x, self.hs))
        q0 = self.shift(f) - y
        zs = [P[j, 1] * hs for j in range(len(P) - 1) if (P[j, 0] - q0) * (P[j + 1, 0] - q0) <= 0]
        return max(zs) if zs else 0.0


def mat_wave():
    """Big-body citrus liquid: s08.mat_juice + aerial perspective (the far sea melts into the taupe sky)."""
    m = s08.mat_juice("MAT_S9_Wave", density=3.0, emit=0.12, tint=(1.0, 0.66, 0.22), color=(1.0, 0.66, 0.22))
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Emission Color"].default_value = (1.0, 0.60, 0.12, 1)
    b.inputs["Specular IOR Level"].default_value = 0.35
    out = N["Material Output"]
    lp = N.new("ShaderNodeLightPath")
    mr = N.new("ShaderNodeMapRange"); mr.inputs["From Min"].default_value = 3.0; mr.inputs["From Max"].default_value = 11.0
    mr.interpolation_type = "SMOOTHSTEP"
    L(lp.outputs["Ray Length"], mr.inputs["Value"])
    cr = N.new("ShaderNodeMath"); cr.operation = "MULTIPLY"
    L(mr.outputs["Result"], cr.inputs[0]); L(lp.outputs["Is Camera Ray"], cr.inputs[1])
    haze = N.new("ShaderNodeEmission"); haze.inputs["Color"].default_value = (0.30, 0.19, 0.145, 1)
    haze.inputs["Strength"].default_value = 1.0
    mx = N.new("ShaderNodeMixShader")
    L(cr.outputs[0], mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(haze.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs["Surface"])
    return m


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
    frames = list(range(s - 1, e + 2, 2))
    juice = mat_wave()
    wo = s08.animated_mesh("FX_S9_Wave", wave.faces(), frames, wave.verts, juice)
    wo.visible_shadow = False
    wo.data.update()
    nrm = wo.data.polygons[0].normal                    # first quad: top of the far back sea
    if nrm.z < 0:
        wo.data.flip_normals()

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

    def can_center(f):
        if f <= LAUNCH_F:
            x, z = surf_xz(f)
            q = wave.face_q(f, x, z) + 0.034          # riding on the face: back + base in the liquid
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
    card = bpy.data.objects.get("SET_Card_Overhead")
    if card:
        card.hide_render = True              # its reflection would sit in the open sea
    print("S9 launch point", tuple(round(v, 3) for v in P_L), "end", tuple(round(v, 3) for v in can_center(e)))

    # ---------------------------------------------------------- spray
    rnd = random.Random(99)
    wmat = s01.mat_water_drop("MAT_S9_Water")
    jdrop = s08.mat_juice("MAT_S9_Drops", density=22.0, emit=0.14, tint=(1.0, 0.74, 0.40), color=(1.0, 0.60, 0.20),
                          emit_col=(1.0, 0.55, 0.10))
    drops = []
    # (1) launch burst: from the lip around the exit point, up + toward the camera
    for i in range(480):
        a = rnd.uniform(0, 2 * math.pi); r = abs(rnd.gauss(0, 0.05))
        p = P_L + Vector((r * math.cos(a), -0.02, 0.02 + r * math.sin(a) * 0.6))
        d = Vector((rnd.gauss(0.35, 0.45), -abs(rnd.gauss(0.45, 0.35)), abs(rnd.gauss(1.0, 0.35)))).normalized()
        spd = rnd.uniform(0.005, 0.034) * (0.6 + 0.4 * rnd.random())
        drops.append(dict(p=tuple(p), v=tuple(d * spd), t0=LAUNCH_F + rnd.uniform(-1.5, 3.0), life=200,
                          r=rnd.uniform(0.0006, 0.0030) ** 1.0 * (1.0 if rnd.random() < 0.8 else 2.4)))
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
        drops.append(dict(p=(x, y, z), v=tuple(v), t0=f0, life=120, r=rnd.uniform(0.0008, 0.004)))
    # (3) big foreground drops that the camera flies through (placed along the camera path)
    for i in range(70):
        f0 = rnd.uniform(1052, 1125)
        c_ = cam_path(f0 + 4) + Vector((rnd.gauss(-0.05, 0.08), rnd.uniform(0.06, 0.30), rnd.gauss(0.05, 0.08)))
        drops.append(dict(p=tuple(c_),
                          v=(rnd.gauss(0, 0.001), rnd.gauss(-0.002, 0.001), rnd.uniform(-0.001, 0.003)),
                          t0=f0, life=60, r=rnd.uniform(0.0015, 0.004)))
    spray = s08.ballistic_drops("FX_S9_Spray", drops, jdrop, gravity=-0.00020, stretch=0.7, subdiv=3)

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
                             s08.mat_juice("MAT_S9_Tail", density=18.0, emit=0.16, tint=(1.0, 0.64, 0.22),
                                           color=(1.0, 0.60, 0.16), emit_col=(1.0, 0.58, 0.12)))
    tail.visible_shadow = False
    lib.show_between(tail, LAUNCH_F, LAUNCH_F + 34)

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
        a = AIM[round(f * 2)].copy()
        if f < s + 5:                                             # whip-in from above (continues shot 8's tilt)
            a += Vector((0, 0, 0.9 * math.exp(-(f - s) / 1.1)))
        return a

    bake(cam, "location", cam_loc, s, e)
    bake(aim, "location", aim_loc, s, e)
    foc = bpy.data.objects.new("CAM_S9_Focus", None); sc.collection.objects.link(foc)
    bake(foc, "location", lambda f: can_center(f), s, e)
    cam.data.dof.focus_object = foc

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
           area("LGT_S9_Strip", (1.9, -0.2, 0.6), (-0.3, -0.4, 0.35), 2.2, 35.0, (1.0, 0.88, 0.78), size_y=0.12)]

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
    for o in (wo, spray, tail):
        liq_coll.objects.link(o)
    for l in ctx.lights:
        l.light_linking.receiver_collection = can_coll
    for l in big:
        l.light_linking.receiver_collection = liq_coll
    for l in big[:2]:
        l.visible_glossy = False             # no big softbox mirrors on the sea, the strip gives the crest glint
    for l in big:                            # wave lights only while the wave is in frame
        l.visible_transmission = False
        e0 = l.data.energy
        for f, v in ((s, e0), (1095, e0), (1118, 0.0)):
            l.data.energy = v; l.data.keyframe_insert("energy", frame=f)
