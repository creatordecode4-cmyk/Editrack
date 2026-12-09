"""MAC ATELIER, shots 10-11 (creative pass r3b): THE PEEL TWIST in a travertine apse.

Act 3 "the finish" ("Electric orange finish"): ONE continuous corkscrew of orange peel, the classic cocktail
twist blown up to architecture (~1:60), rises out of the floor on the right of the podium, coils up and arches
over the can, and hangs down on the left as a free corkscrew END. On the landing thud a light front races up
both ends of the twist (right foot / free end, a frame apart) like a pressure wave and the peel glows like a
twist held to the sun; during the turntable slow runs of light travel the coil against the can's spin.

World-fixed set (shot 11 turns the can and podium, never the set):
  - SET_BG_bg_travertine_apse_Apse : (kept from round 2) a 180 deg revolved profile about the vertical axis
        through (0, 0.10): 1 cm floor lip, a wide cove quarter-arc (r 1.15 -> 1.45) and a vertical wall to z 1.2.
        Honed travertine (strata, broad bedding, pores, drift) with a limewash lift and a cove fill, plus a peach
        spill that warms the stone behind the lit peel (same light runs, same path as the geometry).
  - SET_BG_bg_travertine_apse_Peel : a 7.6 cm x 1.2 cm strip of peel wound as a HELICAL COIL (radius 5.6 cm,
        pitch 12.5 cm, the strip face tangent to the coil cylinder, zest outside, pith inside) around a path:
        a vertical right leg at x +0.345 rising out of the floor, a wide shoulder (it bends inward at the frame top),
        a lintel at z 0.51 over the can (always out of frame: in s11 it must clear the can's tab), a tight corner and
        a free end hanging on the left at x -0.375 down to z 0.19 (the strip tapers to a cut point). The corkscrew silhouette reads through the 3-6 % depth-of-field blur where pores do not.
        Solidify 0.012 (zest = outside faces, pith = inside shell, cut rim = its own slot), subdivision 1.
        Materials: MAT_BG_Apse_Zest (peel orange, +-12 % mottle, pitted dimple bump that survives blur, oil-gland
        coat glints) and MAT_BG_Apse_Pith / _PithRim (pearl pith, fibre bump, additive glow = level(s, t) x edge).
        Ray visibility: no diffuse rays (no bounce on the can); it casts a REAL soft shadow of the Wash on the stone
        (shadow linking: excluded as a blocker from every other light) and is excluded as a receiver from every
        can-rig light.
  - LGT_BG_bg_travertine_apse_Wash : one AREA light raking the apse from camera-left, receiver-linked to the stone.
  - LGT_BG_bg_travertine_apse_PeelKey : the same light at 0.6x, receiver-linked to the peel only (headroom for the
        glow under the can body: peel p99.9 luminance 0.72-0.82x the can body in s10).

Peel parameter s: 0 at the right foot (floor), 1 at the free end; a = per-end parameter (0 at the foot / free
end, 1 at the crown).
Light timing (global frames, beat k = 361 + 14.0625 k):
  s10: idle 0.25. IMPACT 1233: a sharp light front with a hot leading band climbs each end (right IMPACT-1 ->
       IMPACT+14, left IMPACT -> IMPACT+15; it spends ~11 frames on the in-frame part of each end, the cut rim
       first and the faces 2 frames later). Holds at 1.0, re-pulses +10 % end -> crown on k = 64, 66, 68
       (f1261.0, 1289.1, 1317.25), then eases to 0.62 by f1409.
  s11: opens at 0.62, lower ends held at x0.6 until f1470 (LegCap), 0.75 by f1500, 0.72 at f1560. Counter-spin
       runs travel s 0 -> 1 (up the right leg, over the crown, down to the free end) on bars k = 76, 80, 84; the
       head spends ~75 % of each run on the in-frame segments; the last one is a coda landing on the free end at
       f1560. Nothing moves from f1560 (calm 100 mm push-in).
"""
import bisect
import math

import bpy
from mathutils import Vector

import lib
from shots import s10

SHOTS = [10, 11]
ID = "bg_travertine_apse"
PFX = f"SET_BG_{ID}_"
LPFX = f"LGT_BG_{ID}_"

IMPACT = s10.IMPACT_F                    # 1233, landing thud
AXIS_Y = 0.10                            # apse revolve axis (0, AXIS_Y)
R_LIP0, R_WALL = 1.14, 1.45
COVE_Z, COVE_R = 0.30, 0.30
LIP_Z = 0.0005
WALL_TOP = 1.2
R_COVE0 = R_WALL - COVE_R
SOLID_T = 0.06
TRAV_BASE = (0.47, 0.325, 0.265)         # rosy taupe (old world G/R ~0.76 sRGB)
STRATA_PERIOD = 0.12
BROAD_PERIOD = 0.33
VOID_SCALE, VOID_T = 25.0, 0.245
VOID_DARK, VOID_ROUGH = 0.88, 0.6
LIFT = 0.04
COVE_K, COVE_H = 0.15, 0.28
WASH_LOC, WASH_AIM = (-0.9, 0.35, 1.1), (0.2, 1.5, 0.10)
WASH_SIZE = (1.6, 0.5)
WASH_E = 3.0
WASH_RGB = (1.0, 0.89, 0.84)
PEEL_KEY = 0.60                          # the peel gets its own copy of the Wash at this fraction (glow headroom)

# ---- the peel: one corkscrew twist
PEEL_XR, PEEL_XL = 0.345, -0.375         # right leg / left free end (coil axis x)
PEEL_ZT = 0.51                           # lintel axis height (out of frame: its coil clears the can's tab in s11)
PEEL_RCX, PEEL_RCZ = 0.22, 0.28          # the right leg's wide shoulder (it visibly bends inward at the frame top)
PEEL_RCL = 0.10                          # tight left corner (keeps the s11 push-in clear)
PEEL_ZTIP = 0.19                         # the free end hangs down to here
PEEL_Y = 1.26
PEEL_FWD = 0.06                          # the crown leans toward the camera
PEEL_FOOT = -0.06                        # the coil runs into the floor/cove down to here
COIL_R = 0.056
COIL_PITCH = 0.125
COIL_W = 0.076
COIL_SEG = 44                            # samples per turn
COIL_PHI0 = 0.6
PEEL_T = 0.012
PEEL_CUP = 0.006                         # cross-section sagitta (zest convex)
TIP_LEN = 0.09                           # the strip tapers to a cut point over this length
ZEST_RGB = (0.86, 0.50, 0.30)
PITH_RGB = (0.93, 0.81, 0.69)
GLOW_RGB = (1.0, 0.82, 0.68)
GLOW_GAIN = 0.55                         # pith glow at level 1.0
ZEST_GLOW_RGB = (1.0, 0.55, 0.32)        # the zest glows orange when the light runs through the peel
ZEST_GLOW = 0.42
RIM_GLOW = 0.75
FACE_GLOW = 0.30
PITH_SELF = 0.06                         # constant warm translucency of the pith (it never reads as cold grey)
IDLE = 0.25
HOT = 0.35                               # leading hot band of the landing front (x level)
FRONT_W = 0.05                           # sharpness of the lit front (a units)
LAG = 0.13                               # faces light ~2 frames after the rim (a units)
SPILL_K, SPILL_W = 0.06, 0.12
SPILL_RGB = (1.0, 0.72, 0.52)


# ---------------------------------------------------------------- peel path (pure geometry, no bpy)
def _path_raw():
    """Dense centreline polyline: vertical right leg rising out of the floor -> wide elliptical shoulder ->
    lintel over the can (out of frame, bowing toward the camera) -> tight corner -> the free end hanging
    down on the left."""
    XR, XL, ZT = PEEL_XR, PEEL_XL, PEEL_ZT
    RX, RZ, RL = PEEL_RCX, PEEL_RCZ, PEEL_RCL
    P = []
    n = 300
    for i in range(n):
        P.append(Vector((XR, PEEL_Y, PEEL_FOOT + (ZT - RZ - PEEL_FOOT) * i / n)))
    for i in range(n):
        a = 0.5 * math.pi * i / n
        P.append(Vector((XR - RX + RX * math.cos(a), PEEL_Y, ZT - RZ + RZ * math.sin(a))))
    x0, x1 = XR - RX, XL + RL
    for i in range(2 * n):
        u = i / (2 * n)
        P.append(Vector((x0 + (x1 - x0) * u, PEEL_Y - PEEL_FWD * math.sin(math.pi * u), ZT)))
    for i in range(n + 1):
        a = 0.5 * math.pi + 0.5 * math.pi * i / n
        P.append(Vector((XL + RL + RL * math.cos(a), PEEL_Y, ZT - RL + RL * math.sin(a))))
    if PEEL_ZTIP < ZT - RL:
        for i in range(1, n + 1):
            P.append(Vector((XL, PEEL_Y, ZT - RL + (PEEL_ZTIP - (ZT - RL)) * i / n)))
    cum = [0.0]
    for i in range(1, len(P)):
        cum.append(cum[-1] + (P[i] - P[i - 1]).length)
    return P, cum


_PATH = _path_raw()
L0 = -PEEL_FOOT                                   # path length at the floor (s = 0)
LEND = _PATH[1][-1]
LS = LEND - L0                                    # s-length floor -> free end


def path_at(l):
    """Centre and unit tangent at path length l."""
    P, cum = _PATH
    l = min(max(l, 0.0), cum[-1])
    i = min(max(bisect.bisect_left(cum, l), 1), len(P) - 1)
    t = (l - cum[i - 1]) / max(cum[i] - cum[i - 1], 1e-9)
    C = P[i - 1].lerp(P[i], t)
    j0, j1 = max(i - 3, 0), min(i + 2, len(P) - 1)
    return C, (P[j1] - P[j0]).normalized()


def s_of_z(z, side):
    """Peel parameter s where the centreline crosses height z on the right (side=+1) or left (-1) end."""
    P, cum = _PATH
    best = None
    rng = range(len(P)) if side > 0 else range(len(P) - 1, -1, -1)
    for i in rng:
        if (P[i].x - 0.5 * (PEEL_XR + PEEL_XL)) * side > 0 and P[i].z >= z:
            best = i
            break
    if best is None:
        return 0.5
    return (cum[best] - L0) / LS


def _crown_s():
    P, cum = _PATH
    cx = 0.5 * (PEEL_XR + PEEL_XL)
    i = min(range(len(P)), key=lambda k: abs(P[k].x - cx) + 10 * abs(P[k].z - PEEL_ZT))
    return (cum[i] - L0) / LS


S_C = _crown_s()                                  # middle of the lintel ("crown")


def coil_samples():
    """Corkscrew strip samples along the path: list of (Hc, rhat, w, s) at COIL_SEG per turn."""
    nseg = int(math.ceil(LEND / COIL_PITCH * COIL_SEG))
    out = []
    up = Vector((0.0, -1.0, 0.0))
    for i in range(nseg + 1):
        l = LEND * i / nseg
        C, T = path_at(l)
        N1 = (up - T * T.dot(up)).normalized()
        B = T.cross(N1)
        ph = COIL_PHI0 + 2 * math.pi * l / COIL_PITCH
        r_hat = math.cos(ph) * N1 + math.sin(ph) * B
        tip = max(0.0, (l - (LEND - TIP_LEN)) / TIP_LEN)               # 0 .. 1 over the cut end
        tk = tip * tip * (3 - 2 * tip)
        r = COIL_R * (1.0 + 0.05 * math.sin(l * 9.1 + 0.4) - 0.22 * tk)
        w = COIL_W * (1.0 + 0.06 * math.sin(l * 23.0 + 1.3) + 0.03 * math.sin(l * 61.0)) * (1.0 - 0.88 * tk)
        out.append((C + r * r_hat, r_hat, w, (l - L0) / LS))
    return out


def coil_verts(nv=5):
    """Strip vertices (row-major: sample, across) + uv (s, v)."""
    smp = coil_samples()
    verts, uvs = [], []
    n = len(smp)
    for i, (H, rh, w, s) in enumerate(smp):
        Hn = smp[min(i + 1, n - 1)][0]; Hp = smp[max(i - 1, 0)][0]
        wd = rh.cross(Hn - Hp).normalized()             # across the strip, in the coil surface
        for j in range(nv):
            v = j / (nv - 1); q = 2.0 * v - 1.0
            verts.append(H + wd * (0.5 * w * q) + rh * (PEEL_CUP * (1.0 - q * q)))
            uvs.append((s, v))
    return verts, uvs, n


# ---------------------------------------------------------------- light timing
def beat(k):
    return 361.0 + 14.0625 * k


A_VR = s_of_z(0.37, +1) / S_C                     # in-frame top of the right leg (s10), a units
A_VL = (1.0 - s_of_z(0.37, -1)) / (1.0 - S_C)     # in-frame top of the free end (s10), a units
S_VR = s_of_z(0.30, +1)                           # s11 in-frame segments: s < S_VR and s > S_VL
S_VL = s_of_z(0.30, -1)
HOT_SIG_R = 0.05 / (S_C * LS)                     # 5 cm hot band, in a units of each end
HOT_SIG_L = 0.05 / ((1.0 - S_C) * LS)


def _runs11():
    """(start, duration) of the shot-11 counter-spin runs; the last one is a coda landing on f1560."""
    return [(beat(k), min(30.0, 1560.0 - beat(k))) for k in (76, 80, 84)]


def _head_keys(f, d):
    """The run head lingers on the in-frame segments (right leg, free end) and crosses the hidden lintel
    fast: 11/30 of the run up the right leg, 6/30 over the top, 13/30 down the free end."""
    return [(f, -0.05), (f + d * 11 / 30, S_VR), (f + d * 17 / 30, S_VL), (f + d, 1.05)]


PULSES = [beat(k) for k in (64, 66, 68)]
END = 1.0 + LAG + 0.3
KEYS = {
    10: dict(
        runR=[(IMPACT - 1, -0.12), (IMPACT + 10, A_VR + 0.02), (IMPACT + 14, END)],
        runL=[(IMPACT, -0.12), (IMPACT + 11, A_VL + 0.02), (IMPACT + 15, END)],
        glow=[(1200, 1.0), (IMPACT + 19, 1.0), (1340, 0.95), (1409, 0.62)],
        cap=[(1200, 1.0)],
        pulse_pos=[kv for f in PULSES for kv in ((f, -0.15), (f + 8, 1.15))],
        pulse_amp=[kv for f in PULSES for kv in ((f, 0.0), (f + 1.5, 0.10), (f + 6.5, 0.10), (f + 8, 0.0))],
        head=[(1200, -1.0)], run_amp=[(1200, 0.0)],
    ),
    11: dict(
        runR=[(1410, END + 1.0)], runL=[(1410, END + 1.0)],
        glow=[(1410, 0.62), (1500, 0.75), (1560, 0.72)],
        cap=[(1410, 0.60), (1440, 0.60), (1470, 1.0)],
        pulse_pos=[(1410, -1.0)], pulse_amp=[(1410, 0.0)],
        head=[kv for f, d in _runs11() for kv in _head_keys(f, d)],
        run_amp=[kv for (f, d), amp in zip(_runs11(), (1.0, 1.0, 0.7))           # the coda lands on the free end,
                 for kv in ((f, 0.0), (f + 3, amp), (f + d - 4, amp), (f + d, 0.0))],  # nearest the can: softer
    ),
}
RUN_HEAD, RUN_TAIL, RUN_SIG = 0.60, 0.18, 0.04   # light-run head, tail level, head width (s units)


# ---------------------------------------------------------------- small helpers (module-local)
def _coll(name, link=True):
    c = bpy.data.collections.new(name)
    if link:
        bpy.context.scene.collection.children.link(c)
    return c


def _obj(coll, name, me):
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _math(N, L, op, a, b=None, c=None, clamp=False):
    n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L(v, n.inputs[i])
    return n.outputs[0]


def _vm(N, L, op, a, b=None, scale=None):
    n = N.new("ShaderNodeVectorMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (tuple, list, Vector)):
            n.inputs[i].default_value = tuple(v)
        else:
            L(v, n.inputs[i])
    if scale is not None:
        if isinstance(scale, (int, float)):
            n.inputs["Scale"].default_value = scale
        else:
            L(scale, n.inputs["Scale"])
    return n.outputs[0]


def _smooth(N, L, x, lo, hi, to_lo=0.0, to_hi=1.0):
    """smoothstep map of x from [lo, hi] to [to_lo, to_hi]; any bound may be a socket."""
    n = N.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"
    for sock, v in (("From Min", lo), ("From Max", hi), ("To Min", to_lo), ("To Max", to_hi)):
        if isinstance(v, (int, float)):
            n.inputs[sock].default_value = v
        else:
            L(v, n.inputs[sock])
    L(x, n.inputs["Value"])
    return n.outputs["Result"]


def _gauss(N, L, x, mu, sig):
    d = _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", x, mu), sig)
    return _math(N, L, "EXPONENT", _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", d, d), -1.0))


def _no_light_sampling(m):
    try:
        m.emission_sampling = "NONE"
    except (AttributeError, TypeError):
        m.cycles.emission_sampling = "NONE"


def _area(coll, name, loc, target, size, size_y, energy, color, receivers=None, glossy=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"; ld.size = size; ld.size_y = size_y
    ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); coll.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False; o.visible_glossy = glossy; o.visible_transmission = False
    if receivers is not None:
        o.light_linking.receiver_collection = receivers
    return o


def _exclude_from(light_obj, coll, attr="receiver_collection"):
    """Remove `coll` from the receivers (or shadow blockers) of a can-rig light (keeps any existing list)."""
    rc = getattr(light_obj.light_linking, attr)
    if rc is None:
        rc = bpy.data.collections.new(("BG6_Excl_" if attr == "receiver_collection" else "BG6_NoBlk_") + light_obj.name)
        setattr(light_obj.light_linking, attr, rc)
    if coll.name not in rc.children:
        rc.children.link(coll)
    for i, ch in enumerate(rc.children):
        if ch == coll:
            rc.collection_children[i].light_linking.link_state = "EXCLUDE"


def _value_node(nt, name, keys, interp):
    """Animated Value node; keyframes on its output default_value (global frames)."""
    v = nt.nodes.new("ShaderNodeValue"); v.name = v.label = name
    for f, x in keys:
        v.outputs[0].default_value = x
        v.outputs[0].keyframe_insert("default_value", frame=f)
    ad = nt.animation_data
    if ad and ad.action:
        for fc in lib._fcurves(ad.action):
            if f'nodes["{name}"]' in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = interp
    return v.outputs[0]



# ---------------------------------------------------------------- the light state of the peel
def _peel_level(nt, keys, s, lag):
    """Scalar light level of the peel at parameter s (0 right foot, 1 free end).
    a = s / S_C on the right, (1 - s) / (1 - S_C) on the free end (0 at the end, 1 at the crown).
    P = RunR | RunL - lag (the climbing front). lit = 1 - smoothstep(P - FRONT_W, P, a), plus a hot band
    HOT g(a - P, sig) riding the front.
    level = Glow cap(a) (IDLE + (1 - IDLE) lit + HOT band) (1 + PulseAmp g(a - PulsePos, 0.08))
            + Glow RunAmp (RUN_HEAD g(s - Head, RUN_SIG) + RUN_TAIL exp(-(Head - s) / 0.15) [s < Head])"""
    N = nt.nodes; L = nt.links.new
    runR = _value_node(nt, "RunR", keys["runR"], "LINEAR")
    runL = _value_node(nt, "RunL", keys["runL"], "LINEAR")
    glow = _value_node(nt, "Glow", keys["glow"], "BEZIER")
    cap = _value_node(nt, "LegCap", keys["cap"], "BEZIER")
    ppos = _value_node(nt, "PulsePos", keys["pulse_pos"], "LINEAR")
    pamp = _value_node(nt, "PulseAmp", keys["pulse_amp"], "LINEAR")
    head = _value_node(nt, "Head", keys["head"], "LINEAR")
    ramp = _value_node(nt, "RunAmp", keys["run_amp"], "LINEAR")
    s = _math(N, L, "MINIMUM", _math(N, L, "MAXIMUM", s, 0.0), 1.0)
    a = _math(N, L, "MINIMUM", _math(N, L, "DIVIDE", s, S_C),
              _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", 1.0, s), 1.0 - S_C))
    left = _math(N, L, "GREATER_THAN", s, S_C)

    def side(vr, vl):
        mx = N.new("ShaderNodeMix"); mx.data_type = "FLOAT"
        L(left, mx.inputs["Factor"])
        for sock, v in (("A", vr), ("B", vl)):
            if isinstance(v, (int, float)):
                mx.inputs[sock].default_value = v
            else:
                L(v, mx.inputs[sock])
        return mx.outputs["Result"]

    P = _math(N, L, "SUBTRACT", side(runR, runL), lag)
    lit = _math(N, L, "SUBTRACT", 1.0, _smooth(N, L, a, _math(N, L, "SUBTRACT", P, FRONT_W), P))
    hot = _math(N, L, "MULTIPLY", _gauss(N, L, a, P, side(HOT_SIG_R, HOT_SIG_L)), HOT)
    base = _math(N, L, "ADD", _math(N, L, "MULTIPLY_ADD", lit, 1.0 - IDLE, IDLE), hot)
    pulse = _math(N, L, "MULTIPLY_ADD", _gauss(N, L, a, ppos, 0.08), pamp, 1.0)
    capf = _smooth(N, L, a, 0.45, 0.65, cap, 1.0)
    lvl = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", base, pulse), _math(N, L, "MULTIPLY", capf, glow))
    dh = _math(N, L, "SUBTRACT", head, s)                               # > 0 behind the head
    tail = _math(N, L, "MULTIPLY", _math(N, L, "EXPONENT", _math(N, L, "DIVIDE", dh, -0.15)),
                 _math(N, L, "GREATER_THAN", dh, 0.0))
    run = _math(N, L, "MULTIPLY_ADD", _gauss(N, L, s, head, RUN_SIG), RUN_HEAD, _math(N, L, "MULTIPLY", tail, RUN_TAIL))
    return _math(N, L, "MULTIPLY_ADD", _math(N, L, "MULTIPLY", run, ramp), glow, lvl)


# ---------------------------------------------------------------- geometry
def _profile():
    pts = [(R_LIP0, LIP_Z), (R_COVE0, LIP_Z)]
    for k in range(1, 11):
        t = math.radians(-90.0 + 90.0 * k / 10)
        pts.append((R_COVE0 + COVE_R * math.cos(t), COVE_Z + COVE_R * math.sin(t)))
    pts.append((R_WALL, WALL_TOP))
    return pts


def _apse_mesh(name):
    prof = _profile()
    phis = [math.radians(-90.0 + 180.0 * i / 72) for i in range(73)]
    verts = []
    for ph in phis:
        for r, z in prof:
            verts.append((r * math.sin(ph), AXIS_Y + r * math.cos(ph), z))
    n = len(prof)
    faces = []
    for i in range(len(phis) - 1):
        for j in range(n - 1):
            a = i * n + j
            faces.append((a, a + 1, a + n + 1, a + n))
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces); me.update()
    me.calc_loop_triangles()
    p = me.polygons[(len(phis) // 2) * (n - 1) + (n - 2)]
    c = p.center
    if p.normal.dot(Vector((0.0, AXIS_Y, c.z)) - c) < 0:
        me.flip_normals()
    me.shade_smooth()
    return me



def _peel_mesh(name):
    """The corkscrew strip (solidified later). Original faces = zest, facing out of the coil. UV = (s, v)."""
    nv = 5
    verts, uvs, n = coil_verts(nv)
    faces = []
    for i in range(n - 1):
        for j in range(nv - 1):
            a = i * nv + j
            faces.append((a, a + nv, a + nv + 1, a + 1))
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in verts], [], faces); me.update()
    uvl = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            uvl.data[li].uv = uvs[me.loops[li].vertex_index]
    # the zest must face out of the coil: compare a face normal with the coil's radial direction there
    smp = coil_samples()
    i = n // 5
    p = me.polygons[i * (nv - 1) + nv // 2 - 1]
    if p.normal.dot(smp[i][1]) < 0:
        me.flip_normals()
    me.shade_smooth()
    return me


# ---------------------------------------------------------------- materials
def mat_travertine(name, keys):
    """Honed travertine (round 2) + a peach spill that warms the stone behind the lit peel. (The peel's shadow
    is a real ray-traced shadow of the Wash.)"""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.60
    b.inputs["Specular IOR Level"].default_value = 0.40
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    X, Y, Z = sep.outputs["X"], sep.outputs["Y"], sep.outputs["Z"]
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 3.0; nz.inputs["Detail"].default_value = 1.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    ph = _math(N, L, "MULTIPLY_ADD", Z, 2 * math.pi / STRATA_PERIOD, _math(N, L, "MULTIPLY", nz.outputs["Fac"], 1.5))
    cs = _math(N, L, "COSINE", ph)
    mpv = N.new("ShaderNodeMapping"); mpv.inputs["Scale"].default_value = (0.5, 0.5, 5.0)
    L(tc.outputs["Object"], mpv.inputs["Vector"])
    nzv = N.new("ShaderNodeTexNoise"); nzv.inputs["Scale"].default_value = 1.4; nzv.inputs["Detail"].default_value = 2.0
    L(mpv.outputs["Vector"], nzv.inputs["Vector"])
    cs = _math(N, L, "MULTIPLY_ADD", _math(N, L, "SUBTRACT", nzv.outputs["Fac"], 0.5), 3.2, _math(N, L, "MULTIPLY", cs, 0.15))
    nzb = N.new("ShaderNodeTexNoise"); nzb.inputs["Scale"].default_value = 1.6; nzb.inputs["Detail"].default_value = 2.0
    L(tc.outputs["Object"], nzb.inputs["Vector"])
    cb = _math(N, L, "COSINE", _math(N, L, "MULTIPLY_ADD", Z, 2 * math.pi / BROAD_PERIOD, _math(N, L, "MULTIPLY", nzb.outputs["Fac"], 4.0)))
    cs = _math(N, L, "MULTIPLY_ADD", cb, 1.3, cs)
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0; mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.78; mr.inputs["To Max"].default_value = 1.15
    mr.clamp = True
    L(cs, mr.inputs["Value"])
    mpo = N.new("ShaderNodeMapping"); mpo.inputs["Scale"].default_value = (0.25, 0.25, 1.0)
    L(tc.outputs["Object"], mpo.inputs["Vector"])
    vor = N.new("ShaderNodeTexVoronoi"); vor.feature = "F1"; vor.inputs["Scale"].default_value = VOID_SCALE
    L(mpo.outputs["Vector"], vor.inputs["Vector"])
    void = _smooth(N, L, vor.outputs["Distance"], VOID_T - 0.05, VOID_T + 0.03, 1.0, 0.0)
    nzm = N.new("ShaderNodeTexNoise"); nzm.inputs["Scale"].default_value = 0.9; nzm.inputs["Detail"].default_value = 1.0
    L(tc.outputs["Object"], nzm.inputs["Vector"])
    mot = _math(N, L, "MULTIPLY_ADD", _math(N, L, "SUBTRACT", nzm.outputs["Fac"], 0.5), 0.24, 1.0)

    k = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", mr.outputs["Result"], mot),
              _math(N, L, "MULTIPLY_ADD", void, VOID_DARK - 1.0, 1.0))
    nzc = N.new("ShaderNodeTexNoise"); nzc.inputs["Scale"].default_value = 1.2; nzc.inputs["Detail"].default_value = 0.0
    L(tc.outputs["Object"], nzc.inputs["Vector"])
    dr = _math(N, L, "MULTIPLY", _math(N, L, "SUBTRACT", nzc.outputs["Fac"], 0.5), 0.18)
    tint = N.new("ShaderNodeCombineXYZ"); tint.inputs[0].default_value = 1.0
    L(_math(N, L, "ADD", dr, 1.0), tint.inputs[1]); L(_math(N, L, "ADD", _math(N, L, "MULTIPLY", dr, 1.2), 1.0), tint.inputs[2])
    base = _vm(N, L, "SCALE", _vm(N, L, "MULTIPLY", TRAV_BASE, tint.outputs[0]), scale=k)
    L(base, b.inputs["Base Color"])
    L(_math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY_ADD", void, VOID_ROUGH - 1.0, 1.0), 0.60), b.inputs["Roughness"])
    # ---- peach spill behind the lit peel: the wall point straight behind (x, z); the right leg (s = z / LS) and
    # the free end (s = 1 - (z - ZTIP) / LS) are the only parts of the coil that are ever in frame
    dR = _math(N, L, "SUBTRACT", X, PEEL_XR)
    dL = _math(N, L, "SUBTRACT", X, PEEL_XL)
    top = _smooth(N, L, Z, PEEL_ZT - PEEL_RCZ, PEEL_ZT + 0.05, 1.0, 0.0)
    gR = _math(N, L, "MULTIPLY", _gauss(N, L, dR, 0.0, SPILL_W), _math(N, L, "MULTIPLY", _smooth(N, L, Z, -0.03, 0.0), top))
    gL = _math(N, L, "MULTIPLY", _gauss(N, L, dL, 0.0, SPILL_W),
               _math(N, L, "MULTIPLY", _smooth(N, L, Z, PEEL_ZTIP - 0.10, PEEL_ZTIP), top))
    sR = _math(N, L, "DIVIDE", Z, LS)
    sL = _math(N, L, "SUBTRACT", 1.0, _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", Z, PEEL_ZTIP), LS))
    lvR = _peel_level(nt, keys, sR, 0.0)
    lvL = _peel_level(nt, keys, sL, 0.0)
    sp = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY_ADD", gR, lvR, _math(N, L, "MULTIPLY", gL, lvL)), SPILL_K)
    cove = _smooth(N, L, Z, 0.0, COVE_H, LIFT + COVE_K, LIFT)
    em = _vm(N, L, "ADD", _vm(N, L, "SCALE", base, scale=cove), _vm(N, L, "SCALE", SPILL_RGB, scale=sp))
    L(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def mat_zest(name, keys):
    """Orange zest (outside of the coil): orange with a +-12 % blotchy mottle, a pitted dimple relief big enough
    to survive the depth-of-field blur (the Wash breaks into a pitted orange-skin highlight streak), fine pores
    and oil glands (mirror-like coat spots). Backlit by the light run it glows orange (a twist held to the sun)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    tc = N.new("ShaderNodeTexCoord")
    nzm = N.new("ShaderNodeTexNoise"); nzm.inputs["Scale"].default_value = 6.0; nzm.inputs["Detail"].default_value = 3.0
    L(tc.outputs["Object"], nzm.inputs["Vector"])
    nzf = N.new("ShaderNodeTexNoise"); nzf.inputs["Scale"].default_value = 30.0; nzf.inputs["Detail"].default_value = 1.0
    L(tc.outputs["Object"], nzf.inputs["Vector"])
    mot = _math(N, L, "MULTIPLY_ADD", _math(N, L, "SUBTRACT", nzm.outputs["Fac"], 0.5), 0.48,          # +-12 %
                _math(N, L, "MULTIPLY_ADD", _math(N, L, "SUBTRACT", nzf.outputs["Fac"], 0.5), 0.12, 1.0))
    L(_vm(N, L, "SCALE", ZEST_RGB, scale=mot), b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Coat Weight"].default_value = 0.6
    # oil glands: small Voronoi cells -> mirror-like coat spots
    vg = N.new("ShaderNodeTexVoronoi"); vg.feature = "F1"; vg.inputs["Scale"].default_value = 70.0
    L(tc.outputs["Object"], vg.inputs["Vector"])
    L(_smooth(N, L, vg.outputs["Distance"], 0.05, 0.07, 0.04, 0.18), b.inputs["Coat Roughness"])
    # relief: big dimples (Voronoi F1 25 / m: pits of ~4 cm at this scale) + fine pores (Voronoi 120) + noise
    vd = N.new("ShaderNodeTexVoronoi"); vd.feature = "F1"; vd.inputs["Scale"].default_value = 25.0
    L(tc.outputs["Object"], vd.inputs["Vector"])
    bd = N.new("ShaderNodeBump"); bd.inputs["Strength"].default_value = 0.5; bd.inputs["Distance"].default_value = 0.004
    L(_smooth(N, L, vd.outputs["Distance"], 0.0, 0.55), bd.inputs["Height"])
    vp = N.new("ShaderNodeTexVoronoi"); vp.feature = "F1"; vp.inputs["Scale"].default_value = 120.0
    L(tc.outputs["Object"], vp.inputs["Vector"])
    nzb = N.new("ShaderNodeTexNoise"); nzb.inputs["Scale"].default_value = 40.0; nzb.inputs["Detail"].default_value = 1.0
    L(tc.outputs["Object"], nzb.inputs["Vector"])
    h = _math(N, L, "MULTIPLY_ADD", vp.outputs["Distance"], 0.25, _math(N, L, "MULTIPLY", nzb.outputs["Fac"], 0.08))
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.3; bp.inputs["Distance"].default_value = 0.0015
    L(h, bp.inputs["Height"]); L(bd.outputs["Normal"], bp.inputs["Normal"])
    L(bp.outputs["Normal"], b.inputs["Normal"])
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
    sep = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs["UV"], sep.inputs[0])
    lvl = _peel_level(nt, keys, sep.outputs["X"], LAG * 0.5)
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    f = lw.outputs["Fresnel"]
    edge = _math(N, L, "MULTIPLY_ADD", _math(N, L, "MULTIPLY", f, f), 0.6, 0.4)
    L(_vm(N, L, "SCALE", ZEST_GLOW_RGB, scale=_math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", lvl, edge), ZEST_GLOW)),
      b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def mat_pith(name, keys, rim):
    """Pearl pith (inside of the coil), fibrous (Wave bands along the strip), with the additive light-run glow.
    rim=True: the 1.2 cm cut edge (edge mask 1); False: the pith face (FACE_GLOW + Fresnel^2)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*PITH_RGB, 1.0)
    b.inputs["Roughness"].default_value = 0.62
    uv = N.new("ShaderNodeUVMap"); uv.uv_map = "UVMap"
    sep = N.new("ShaderNodeSeparateXYZ"); L(uv.outputs["UV"], sep.inputs[0])
    s = sep.outputs["X"]
    wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "Y"
    wv.inputs["Scale"].default_value = 15.0; wv.inputs["Distortion"].default_value = 4.0
    wv.inputs["Detail"].default_value = 1.0
    L(uv.outputs["UV"], wv.inputs["Vector"])
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.12; bp.inputs["Distance"].default_value = 0.001
    L(wv.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    lvl = _peel_level(nt, keys, s, 0.0 if rim else LAG)
    if rim:
        edge = RIM_GLOW
    else:
        lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
        f = lw.outputs["Fresnel"]
        edge = _math(N, L, "MULTIPLY_ADD", _math(N, L, "MULTIPLY", f, f), 1.0 - FACE_GLOW, FACE_GLOW)
    st = _math(N, L, "MULTIPLY", lvl, edge)
    L(_vm(N, L, "SCALE", GLOW_RGB, scale=_math(N, L, "MULTIPLY_ADD", st, GLOW_GAIN, PITH_SELF)), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


# ---------------------------------------------------------------- apply
def build_peel(coll, keys):
    me = _peel_mesh(PFX + "Peel")
    peel = _obj(coll, PFX + "Peel", me)
    for mt in (mat_zest("MAT_BG_Apse_Zest", keys), mat_pith("MAT_BG_Apse_Pith", keys, rim=False),
               mat_pith("MAT_BG_Apse_PithRim", keys, rim=True)):
        me.materials.append(mt)
    so = peel.modifiers.new("solidify", "SOLIDIFY")
    so.thickness = PEEL_T; so.offset = -1.0; so.use_even_offset = False; so.use_quality_normals = True
    so.material_offset = 1; so.material_offset_rim = 2
    sub = peel.modifiers.new("subsurf", "SUBSURF"); sub.levels = 1; sub.render_levels = 1
    peel.visible_diffuse = False; peel.visible_volume_scatter = False
    peel.visible_shadow = True                       # real soft shadow, but only from the Wash (shadow linking)
    return peel


def apply(ctx, shot):
    sc = ctx.sc
    f_keep = sc.frame_current
    keys = KEYS[shot]
    coll = _coll("BG6")

    apse = _obj(coll, PFX + "Apse", _apse_mesh(PFX + "Apse"))
    sol = apse.modifiers.new("solidify", "SOLIDIFY")
    sol.thickness = SOLID_T; sol.offset = -1.0; sol.use_even_offset = True
    lib.link(apse, mat_travertine("MAT_BG_Apse_Travertine", keys))

    peel = build_peel(coll, keys)
    excl = _coll("BG6_Peel", link=False)                  # exclusion handle: the peel only
    excl.objects.link(peel)

    stone = _coll("BG6_Stone", link=False)                # the Wash lights the stone only ...
    stone.objects.link(apse)
    wash = _area(coll, LPFX + "Wash", WASH_LOC, WASH_AIM, WASH_SIZE[0], WASH_SIZE[1], WASH_E,
                 WASH_RGB, receivers=stone, glossy=False)
    # ... and the peel gets the same raking light, dimmer, so its glow has headroom under the can's body
    pkey = _area(coll, LPFX + "PeelKey", WASH_LOC, WASH_AIM, WASH_SIZE[0], WASH_SIZE[1], WASH_E * PEEL_KEY,
                 WASH_RGB, receivers=excl, glossy=True)
    for o in list(sc.objects):
        if o.type == "LIGHT" and o not in (wash, pkey):
            _exclude_from(o, excl, "receiver_collection")   # the can rig never lights the peel
            _exclude_from(o, excl, "blocker_collection")    # ... and the peel never shadows the can rig
    sc.frame_set(f_keep)
