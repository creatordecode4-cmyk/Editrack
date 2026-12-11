"""MAC, shots 4-5 (round 3, creative pass): THE FROST BARRIER, BLOWN OPEN.

A curved screen of 27 tall honed-travertine louvre blades (0.23 x 0.05 x 7.4 m, 9 mm arrises) stands on
the floor 2.30 m behind the can, nearly closed (1.1 cm hairline light seams). Behind it, at R 2.65 m,
is a back wall of frosted condensation glass in 0.55 m panes, beaded with water, with the warm
pearl-peach light of "the other side" (a soft horizon of light) beyond it.

SHOT 4 (charge, 70 mm): frost crystallises up the back glass one step per beat (k = -4..-1), with a
bright crackle line at the growing front, so the warm view beyond is shut off beat by beat. The blades
turn open a step on each beat (0 -> 30 -> 45 -> 57 -> 66 deg, seams 1.1 -> 10 cm, outer blades leading), and light packets
race along the glass from both frame edges and converge on the can, faster every beat (3, 4, 6, 8
deg/frame, then two 12 deg/frame eighth-note pairs). f348-357 the blades tremble. f357.5-359.5 the
blades snap shut and the glass dims except for a column behind the can: the inhale.
SHOT 5 (SONIC BOOM, 35 mm, sharp): on the shot's own speed-ramp clock (s05.make_tau) the air shock
blows the blades open centre-out from the boom point (mirrored, parting away from it: 3 -> 86 deg in
3 sim frames, settling to 76; the blades behind the can stop at 50 so the can sits on stone). The
frost on the glass sheds in a slower expanding ring (a second, slower break) with a pushed-water
ridge, a refraction lip and shed flakes, so the barrier breaks in two layers. In the 0.1x hang the
ring's edge creeps across the left of frame, seen in slices between the blades, and the warm field
glows behind the can. f361 alone is a +12 % flash on the frost. In the 1.6x ramp / crane-up the
blades more than 24 deg from the can ease back to ~45 deg (half-open, spec) and frost re-forms from
the edges behind a ragged, glinting crystallising front. r3c (critic fixes): the breach is a real value
step (clear field ~176-183 sRGB, frost ~142-145 at f380/f420, measured with MAC_RLS_DBG=clear/frost,nofins),
a +35 % peach glow band in the field at z 1.3 m (the wall z the 35 mm camera sees, 0-2 m at f366-450),
lighten-only frost texture (pearl fern / rosettes, catch-lit beads, no dark mottles), a legible meniscus
wipe edge (5 cm lens, 4 cm dark rim, 12/m bead necklace, 8 cm lip), warmer frost / haze / spill (r2 chroma),
relief held at 0.8+ in the crane-up, a 16 deg can-dip column f361-372, and in shot 4 the pearl frost
in the slits capped (PEARL_K 0.78) so the slit band stays under the can's lit body.

Light hygiene / cost: everything is PRE-LIT emission (camera / glossy / transmission rays only, never
sampled, no diffuse / shadow visibility): the can rig is untouched, no noise, the floor reflects the
set, the vapour cone and shock rings refract it. The travertine keeps round 2's analytic
LGT_BG2_Wash softbox term (27 W, f361 bounce key, soft knee), 0.22 fill, vertical falloff, aerial
haze, keyed relief and per-shot exposure. MAC_BG2_LIT=bsdf builds the blades as Principled stone lit
by the real wash light (finals A/B). Blade rotations are keyed per half frame (LINEAR) so the
opening wave is motion-blurred, not strobed.

World-fixed layout, phi measured from +Y toward +X: point(r, phi) = (r sin phi, r cos phi).
"""
import math
import os

import bmesh
import bpy
from mathutils import Vector

import lib
from shots import s05

SHOTS = [4, 5]
ID = "bg_ribbed_light_slots"
PFX = f"SET_BG_{ID}_"

BOOM = s05.BOOM                                # 361


def beat(k):
    return 361.0 + 14.0625 * k


# ---------------------------------------------------------------- set geometry
R_FIN, FIN_W, FIN_D, FIN_H, FIN_BEV = 2.30, 0.23, 0.05, 7.4, 0.009
FIN_STEP = 6.0
FIN_PHIS = [-78.0 + FIN_STEP * k for k in range(27)]   # -78..+78: the f479 crane-up sees to -75 deg
R_GLASS, GLASS_PHI, GLASS_H = 2.65, 88.0, 7.5
PANE_STEP, PANE_OFF = 12.0, 3.0                # glazing joints every 12 deg (0.55 m panes)

# ---------------------------------------------------------------- look constants (round-2 machinery)
WASH_E = 27.0
WASH_LOC, WASH_AIM = (-1.6, 0.4, 2.6), (0.3, 2.2, 0.9)
WASH_KEYS = [(300, WASH_E), (BOOM - 1, WASH_E), (BOOM, WASH_E * 45 / 27), (BOOM + 3, WASH_E)]
WASH_RGB = (1.0, 0.91, 0.82)
WASH_A2, WASH_K, WASH_KNEE = 0.8, 1.09, 0.35
PRELIT = os.environ.get("MAC_BG2_LIT", "prelit") != "bsdf"
FILL, FILL_RGB = 0.30, (1.0, 0.95, 0.90)
FIN_RGB = (0.75, 0.64, 0.53)                    # honed travertine, warm (r3c: back to r2 chroma, not greige)
TINT_V = 0.03
HAZE_RGB = (0.40, 0.24, 0.15)          # aerial haze leans peach, not grey
HAZE_D = (2.0, 6.0, 0.06, 0.20)
VFALL = (1.8, 5.8, 1.0, 0.82)
RELIEF = 0.8                                   # blade facets read (flat honed louvres, not round posts)
RELIEF_KEYS = {4: [(300, RELIEF)], 5: [(360, RELIEF), (479, 0.85)]}   # facets + arrises read as stone through the crane-up
EXPO = {4: [(300, 1.0)], 5: [(360, 1.0), (366, 1.0), (380, 0.82), (479, 0.82)]}

# beyond-the-barrier field B(z) (linear, before CAL): warm horizon low, pearl higher up
B_RAMP = [(0.0, (1.0, 0.74, 0.52)), (0.6, (1.0, 0.79, 0.59)), (2.5, (0.86, 0.81, 0.75)), (7.0, (0.74, 0.71, 0.67))]
B_HORIZON = (0.55, 0.25, 0.15)                 # centre z, width, +15 %
# r3c: the horizon of light the 35 mm camera actually sees through the open blades (z 1.2-2.2 m at f366-450):
# +35 % glowing peach air, falling off to the pearl ramp above ~3 m
B_GLOW = (1.30, 0.50, 0.35, (1.0, 0.72, 0.52), 0.70)   # centre z, width, gain, colour, colour mix (measured: f380-450 see wall z 0-2.05)
CAL = {4: 0.62, 5: 0.70}                       # shot 5 clear field -> ~sRGB 175-190 away from the can
FROST_RGB = (0.96, 0.86, 0.76)                # warm pearl condensation, not grey smoke
FROST_MIX, FROST_K = 0.65, 0.60               # frosted layer sits a clear value step (>= 30 levels) under the breach
SPILL_K = 0.50
CAN_DIP, CAN_DIP_W = 0.50, math.radians(12.0)
PEARL_RGB = (1.0, 0.965, 0.915)                # shot 4: frost reads pale pearl-white against the warm field
CLAMP = 0.80
PEARL_K = 0.78                                 # shot 4 slit band stays >= 25 levels under the can body
GLASS_CLAMP = 0.70                             # glass ceiling (linear, after expo): never outshines the can's lit body


def point(r, phi_deg, z=0.0):
    p = math.radians(phi_deg)
    return Vector((r * math.sin(p), r * math.cos(p), z))


def _ss(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def _ease_out(x):
    x = min(1.0, max(0.0, x))
    return 1 - (1 - x) ** 3


def _pchip(pts, x):
    """Monotone cubic (Fritsch-Carlson) through pts [(x, y)], clamped at the ends."""
    xs = [p[0] for p in pts]; ys = [p[1] for p in pts]
    if x <= xs[0]:
        return ys[0]
    if x >= xs[-1]:
        return ys[-1]
    n = len(xs)
    d = [(ys[i + 1] - ys[i]) / (xs[i + 1] - xs[i]) for i in range(n - 1)]
    m = [d[0]] + [0.0 if d[i - 1] * d[i] <= 0 else 2 / (1 / d[i - 1] + 1 / d[i]) for i in range(1, n - 1)] + [d[-1]]
    i = max(j for j in range(n - 1) if xs[j] <= x)
    h = xs[i + 1] - xs[i]; t = (x - xs[i]) / h
    return ((2 * t ** 3 - 3 * t ** 2 + 1) * ys[i] + (t ** 3 - 2 * t ** 2 + t) * h * m[i]
            + (-2 * t ** 3 + 3 * t ** 2) * ys[i + 1] + (t ** 3 - t ** 2) * h * m[i + 1])


# ---------------------------------------------------------------- node builder
class G:
    def __init__(self, nt):
        self.nt, self.N, self.L = nt, nt.nodes, nt.links.new

    def _in(self, sock, v):
        if isinstance(v, (int, float)):
            sock.default_value = v
        elif isinstance(v, (tuple, list, Vector)):
            sock.default_value = tuple(v)
        else:
            self.L(v, sock)

    def m(self, op, a, b=None, c=None):
        n = self.N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is not None:
                self._in(n.inputs[i], v)
        return n.outputs[0]

    def v(self, op, a, b=None, scale=None, out=0):
        n = self.N.new("ShaderNodeVectorMath"); n.operation = op
        for i, x in enumerate((a, b)):
            if x is not None:
                self._in(n.inputs[i], x)
        if scale is not None:
            self._in(n.inputs["Scale"], scale)
        return n.outputs[out]

    def sc(self, vec, s):
        return self.v("SCALE", vec, scale=s)

    def mr(self, x, f0, f1, t0=0.0, t1=1.0, smooth=False, clamp=True):
        n = self.N.new("ShaderNodeMapRange"); n.clamp = clamp
        if smooth:
            n.interpolation_type = "SMOOTHSTEP"
        for s, val in (("Value", x), ("From Min", f0), ("From Max", f1), ("To Min", t0), ("To Max", t1)):
            self._in(n.inputs[s], val)
        return n.outputs["Result"]

    def mix(self, fac, a, b):
        n = self.N.new("ShaderNodeMix"); n.data_type = "FLOAT"; n.clamp_factor = True
        self._in(n.inputs["Factor"], fac); self._in(n.inputs["A"], a); self._in(n.inputs["B"], b)
        return n.outputs["Result"]

    def vmix(self, fac, a, b):
        n = self.N.new("ShaderNodeMix"); n.data_type = "VECTOR"; n.clamp_factor = True
        self._in(n.inputs["Factor"], fac); self._in(n.inputs[4], a); self._in(n.inputs[5], b)
        return n.outputs[1]

    def gauss(self, x, c, w):
        q = self.m("DIVIDE", self.m("SUBTRACT", x, c), w)
        return self.m("EXPONENT", self.m("MULTIPLY", self.m("MULTIPLY", q, q), -1.0))

    def xyz(self, x, y, z):
        n = self.N.new("ShaderNodeCombineXYZ")
        for i, val in enumerate((x, y, z)):
            self._in(n.inputs[i], val)
        return n.outputs[0]

    def val(self, name, keys, interp="LINEAR"):
        """Value node keyed on GLOBAL (possibly fractional) frames, baked straight into one F-curve."""
        n = self.N.new("ShaderNodeValue"); n.name = n.label = name
        _bake_socket(self.nt, n, keys, interp)
        return n.outputs[0]


def _bake_points(fc, keys, interp):
    dedup = {}
    for f, x in keys:
        dedup[round(float(f), 3)] = x
    keys = sorted(dedup.items())
    fc.keyframe_points.clear()
    fc.keyframe_points.add(len(keys))
    co = []
    for f, x in keys:
        co += [float(f), float(x)]
    fc.keyframe_points.foreach_set("co", co)
    for kp in fc.keyframe_points:
        kp.interpolation = interp
        kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
    fc.update()


def _bake_socket(nt, node, keys, interp):
    node.outputs[0].default_value = keys[0][1]
    node.outputs[0].keyframe_insert("default_value", frame=keys[0][0])
    dp = f'nodes["{node.name}"].outputs[0].default_value'
    fc = [c for c in lib._fcurves(nt.animation_data.action) if c.data_path == dp][0]
    _bake_points(fc, keys, interp)


def _bake_obj(obj, path, index, keys, interp="LINEAR"):
    getattr(obj, path)[index] = keys[0][1]
    obj.keyframe_insert(path, index=index, frame=keys[0][0])
    fc = [c for c in lib._fcurves(obj.animation_data.action) if c.data_path == path and c.array_index == index][0]
    _bake_points(fc, keys, interp)


# ---------------------------------------------------------------- shared shader pieces
def _beyond(g, z):
    """B(z): the warm light field beyond the barrier (linear RGB, before CAL)."""
    zz = g.m("DIVIDE", z, B_RAMP[-1][0])
    ramp = g.N.new("ShaderNodeValToRGB")
    el = ramp.color_ramp.elements
    el[0].position = 0.0; el[0].color = (*B_RAMP[0][1], 1)
    el[1].position = 1.0; el[1].color = (*B_RAMP[-1][1], 1)
    for zp, c in B_RAMP[1:-1]:
        e = el.new(zp / B_RAMP[-1][0]); e.color = (*c, 1)
    ramp.color_ramp.interpolation = "EASE"
    g.L(zz, ramp.inputs["Fac"])
    hb = g.m("MULTIPLY_ADD", g.gauss(z, B_HORIZON[0], B_HORIZON[1]), B_HORIZON[2], 1.0)
    zc, zw, gain, rgb, mx = B_GLOW
    band = g.gauss(z, zc, zw)
    col = g.vmix(g.m("MULTIPLY", band, mx), ramp.outputs["Color"], rgb)
    return g.sc(col, g.m("MULTIPLY", hb, g.m("MULTIPLY_ADD", band, gain, 1.0)))


def _look_post(g, z, col, expo, clamp=CLAMP):
    """Vertical falloff, aerial haze toward the world centre colour with camera distance, field
    exposure and a safety clamp (no background pixel blows out)."""
    vf = g.mr(z, VFALL[0], VFALL[1], VFALL[2], VFALL[3], smooth=True)
    col = g.sc(col, vf)
    tc = g.N.new("ShaderNodeTexCoord")
    dist = g.v("LENGTH", tc.outputs["Camera"], out="Value")
    hz = g.mr(dist, HAZE_D[0], HAZE_D[1], HAZE_D[2], HAZE_D[3])
    col = g.vmix(hz, col, HAZE_RGB)
    col = g.sc(col, expo)
    # hue-preserving soft ceiling: scale the whole colour by clamp / max(r, g, b) (a per-channel min would
    # turn the clipped peach toward yellow-green)
    sp = g.N.new("ShaderNodeSeparateXYZ"); g.L(col, sp.inputs[0])
    mx = g.m("MAXIMUM", g.m("MAXIMUM", sp.outputs[0], sp.outputs[1]), sp.outputs[2])
    return g.sc(col, g.m("MINIMUM", g.m("DIVIDE", clamp, g.m("MAXIMUM", mx, 1e-4)), 1.0))


def _emission_out(g, col):
    em = g.N.new("ShaderNodeEmission"); g.L(col, em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    g.L(em.outputs[0], g.N["Material Output"].inputs["Surface"])


def _newmat(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, G(m.node_tree)


# ---------------------------------------------------------------- travertine blades
def mat_blade(name, K, cal):
    """Honed travertine blade. Albedo: noise-wobbled horizontal strata + bedding veins + pores in OBJECT
    space (they turn with the blade), +/-3 % per-blade value (Object Info Random). Pre-lit: analytic
    LGT_BG2_Wash softbox + calibrated fill + floor contact AO, plus spill from the glowing glass on the
    faces that turn edge-on to the slits (|N . tangent|): the blades catch peach as they open."""
    m, g = _newmat(name)
    N, L = g.N, g.L
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.55; b.inputs["Specular IOR Level"].default_value = 0.40
    tc = N.new("ShaderNodeTexCoord")
    so = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], so.inputs[0])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 2.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    cs = g.m("COSINE", g.m("MULTIPLY_ADD", so.outputs["Z"], 2 * math.pi / 0.11, g.m("MULTIPLY", nz.outputs["Fac"], 7.0)))
    mpv = N.new("ShaderNodeMapping"); mpv.inputs["Scale"].default_value = (0.6, 0.6, 9.0)
    L(tc.outputs["Object"], mpv.inputs["Vector"])
    nzv = N.new("ShaderNodeTexNoise"); nzv.inputs["Scale"].default_value = 1.6; nzv.inputs["Detail"].default_value = 3.0
    L(mpv.outputs["Vector"], nzv.inputs["Vector"])
    cs = g.m("SUBTRACT", g.m("MULTIPLY_ADD", nzv.outputs["Fac"], 3.0, g.m("MULTIPLY", cs, 0.35)), 1.5)
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 9.0; nz2.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], nz2.inputs["Vector"])
    k = g.m("MULTIPLY", g.mr(cs, -1.0, 1.0, 0.92, 1.06, clamp=False), g.m("MULTIPLY_ADD", nz2.outputs["Fac"], 0.05, 0.975))
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (18.0, 18.0, 45.0)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    vo = N.new("ShaderNodeTexVoronoi"); L(mp.outputs["Vector"], vo.inputs["Vector"])
    k = g.m("MULTIPLY", k, g.mr(vo.outputs["Distance"], 0.06, 0.20, 0.80, 1.0))
    oi = N.new("ShaderNodeObjectInfo")
    k = g.m("MULTIPLY", k, g.m("MULTIPLY_ADD", oi.outputs["Random"], 2 * TINT_V, 1.0 - TINT_V))
    albedo = g.sc(FIN_RGB, k)
    geo = N.new("ShaderNodeNewGeometry")
    P, Nrm = geo.outputs["Position"], geo.outputs["Normal"]
    sp = N.new("ShaderNodeSeparateXYZ"); L(P, sp.inputs[0])
    z = sp.outputs["Z"]
    relief = g.val("Relief", K["Relief"])
    expo = g.val("Expo", K["Expo"])
    if not PRELIT:
        L(g.sc(albedo, expo), b.inputs["Base Color"])
        return m
    dL = g.v("SUBTRACT", WASH_LOC, P)
    dist2 = g.v("DOT_PRODUCT", dL, dL, out="Value")
    dh = g.v("NORMALIZE", dL)
    ldir = (Vector(WASH_AIM) - Vector(WASH_LOC)).normalized()
    nr = g.v("NORMALIZE", g.v("MULTIPLY", P, (-1.0, -1.0, 0.0)))                # flat-screen normal
    c_true = g.m("MAXIMUM", g.v("DOT_PRODUCT", Nrm, dh, out="Value"), 0.0)
    c_flat = g.m("MAXIMUM", g.v("DOT_PRODUCT", nr, dh, out="Value"), 0.0)
    cos_s = g.mix(relief, c_flat, c_true)
    cos_l = g.m("MAXIMUM", g.v("DOT_PRODUCT", tuple(-ldir), dh, out="Value"), 0.0)
    W = g.val("WashE", K["WashE"])
    wash = g.m("DIVIDE", g.m("MULTIPLY", g.m("MULTIPLY", cos_s, cos_l), W),
               g.m("MULTIPLY", g.m("ADD", dist2, WASH_A2), math.pi ** 2 / WASH_K))
    wash = g.m("DIVIDE", wash, g.m("SQRT", g.m("MULTIPLY_ADD", g.m("POWER", g.m("DIVIDE", wash, WASH_KNEE), 2.0), 1.0, 1.0)))
    ao = g.m("MULTIPLY_ADD", g.m("EXPONENT", g.m("DIVIDE", z, -0.12)), -0.18, 1.0)
    lit = g.v("ADD", g.sc(FILL_RGB, g.m("MULTIPLY", ao, FILL)), g.sc(WASH_RGB, g.m("MULTIPLY", wash, ao)))
    col = g.v("MULTIPLY", albedo, lit)
    lift = g.mr(z, 1.5, 6.0, 0.10, 0.30)
    col = g.v("ADD", col, g.sc(albedo, lift))
    # glass spill: faces turning edge-on to the slit see the glowing glass through it
    phi = g.m("ARCTAN2", sp.outputs["X"], sp.outputs["Y"])
    tan = g.xyz(g.m("COSINE", phi), g.m("MULTIPLY", g.m("SINE", phi), -1.0), 0.0)
    side = g.m("ABSOLUTE", g.v("DOT_PRODUCT", Nrm, tan, out="Value"))
    sg = g.val("SpillGain", K["SpillGain"])
    # ... strongest toward the blade's back edge (the slit mouth, nearest the glass): a backlit gradient
    rr = g.v("LENGTH", g.v("MULTIPLY", P, (1.0, 1.0, 0.0)), out="Value")
    grad = g.mr(rr, R_FIN - 0.11, R_FIN + 0.11, 0.15, 1.0, smooth=True)
    spill = g.sc(_beyond(g, z), g.m("MULTIPLY", g.m("MULTIPLY", g.m("MULTIPLY", side, grad), sg), SPILL_K * cal * 1.6))
    col = g.v("ADD", col, g.v("MULTIPLY", spill, g.v("ADD", albedo, (0.35, 0.35, 0.35))))
    # flagged wash behind the can (shot 5): the stone right behind the hero sits a step darker
    dphi = g.m("DIVIDE", g.m("SUBTRACT", phi, g.val("CanBearingF", K["CanBearingF"])), g.val("CanDipW", K["CanDipW"]))
    dzz = g.m("DIVIDE", g.m("SUBTRACT", z, g.val("CanZF", K["CanZF"])), g.val("CanZR", K["CanZR"]))
    canm = g.mr(g.m("SQRT", g.m("MULTIPLY_ADD", dphi, dphi, g.m("MULTIPLY", dzz, dzz))), 1.1, 0.45, smooth=True)
    col = g.sc(col, g.m("MULTIPLY_ADD", canm, g.m("MULTIPLY", g.val("BladeDip", K["BladeDip"]), -1.0), 1.0))
    N.remove(b)
    _emission_out(g, _look_post(g, z, col, expo))
    return m


# ---------------------------------------------------------------- frosted condensation glass
def mat_glass(name, K, C, cal):
    """Emission-only back glass. Clear = the beyond field B(z); frosted = B pushed toward a pearl taupe,
    dimmer, with feathered fern crystals, grain and condensation beads (little lenses showing the warm
    field, dark rim, a catch-light). Shot 4: frost grows to FrostH with a crackle band at the front and
    light packets race toward the can bearing. Shot 5: a ring wipe from C (WipeR) with a pushed-water
    ridge, refraction lip and shed flakes; Rmax lets frost re-form from the edges."""
    m, g = _newmat(name)
    N, L = g.N, g.L
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sp = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
    x, y, z = sp.outputs["X"], sp.outputs["Y"], sp.outputs["Z"]
    phi = g.m("ARCTAN2", x, y)
    u = g.m("MULTIPLY", phi, R_GLASS)
    uz = g.xyz(u, z, 0.0)
    canb = g.val("CanBearing", K["CanBearing"]); canz = g.val("CanZ", K["CanZ"]); canzr = g.val("CanZR", K["CanZR"])
    beyond_g = g.val("BeyondGain", K["BeyondGain"]); glass_g = g.val("GlassGain", K["GlassGain"])
    col_g = g.val("ColGain", K["ColGain"]); frost_h = g.val("FrostH", K["FrostH"]); crackle = g.val("Crackle", K["Crackle"])
    pk_d = g.val("PacketD", K["PacketD"]); pk_a = g.val("PacketAmp", K["PacketAmp"])
    wipe_r = g.val("WipeR", K["WipeR"]); rmax = g.val("Rmax", K["Rmax"]); flake_a = g.val("FlakeAmp", K["FlakeAmp"])
    flash = g.val("FlashGain", K["FlashGain"], interp="CONSTANT"); expo = g.val("Expo", K["Expo"])
    # ---- wipe geometry (shot 5): distance from the boom point on the glass
    rel = g.v("SUBTRACT", tc.outputs["Object"], tuple(C))
    d = g.v("LENGTH", rel, out="Value")
    dr = g.m("SUBTRACT", d, wipe_r)
    relz = N.new("ShaderNodeSeparateXYZ"); L(rel, relz.inputs[0])
    lip = g.m("MULTIPLY", g.m("MULTIPLY", g.m("DIVIDE", relz.outputs["Z"], g.m("MAXIMUM", d, 0.01)), 0.08), g.gauss(dr, 0.0, 0.05))
    zb = g.m("ADD", z, lip)                                           # refraction lip bends the horizon
    B = g.sc(_beyond(g, zb), cal)
    # can dip: soft ellipse around the can's backing point (bearing CanBearing, height CanZ)
    dphi = g.m("DIVIDE", g.m("SUBTRACT", phi, canb), g.val("CanDipW", K["CanDipW"]))
    dzz = g.m("DIVIDE", g.m("SUBTRACT", z, canz), canzr)
    e = g.m("SQRT", g.m("MULTIPLY_ADD", dphi, dphi, g.m("MULTIPLY", dzz, dzz)))
    canm = g.mr(e, 1.1, 0.45, smooth=True)
    dip = g.m("MULTIPLY_ADD", canm, -CAN_DIP, 1.0)
    clear_col = g.sc(B, g.m("MULTIPLY", beyond_g, dip))
    # ---- frosted layer: a dimmer warm-pearl sheet (a clear value step under the breach)
    gg = g.m("MAXIMUM", glass_g, g.m("MULTIPLY", canm, col_g))       # inhale: only the can column holds
    pearl = g.val("Pearl", K["Pearl"])
    fk = g.m("MULTIPLY", gg, dip)
    frost = g.sc(g.vmix(pearl, g.sc(g.vmix(FROST_MIX, B, FROST_RGB), FROST_K), g.sc(PEARL_RGB, PEARL_K)), fk)
    # crystal texture is LIGHTEN-ONLY (r3c): no dark mottles / grime. Fern crystals = warped Voronoi edges,
    # feathered by distorted wave bands, plus 20-35 cm frost rosettes, added in pearl at +8-12 %.
    wn = N.new("ShaderNodeTexNoise"); wn.inputs["Scale"].default_value = 3.0; L(uz, wn.inputs["Vector"])
    warp = g.v("ADD", uz, g.sc(g.v("SUBTRACT", wn.outputs["Color"], (0.5, 0.5, 0.5)), 0.25))
    fern = None
    for sc_, amp in ((4.0, 1.0), (10.0, 0.6)):
        vo = N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "2D"; vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = sc_
        L(warp, vo.inputs["Vector"])
        ln = g.mr(vo.outputs["Distance"], 0.0, 0.035, amp, 0.0, smooth=True)
        fern = ln if fern is None else g.m("MAXIMUM", fern, ln)
    wv = N.new("ShaderNodeTexWave"); wv.inputs["Scale"].default_value = 8.0; wv.inputs["Distortion"].default_value = 12.0
    L(uz, wv.inputs["Vector"])
    fern = g.m("MULTIPLY", fern, g.mr(wv.outputs["Fac"], 0.2, 0.9))
    ro = N.new("ShaderNodeTexVoronoi"); ro.voronoi_dimensions = "2D"; ro.feature = "DISTANCE_TO_EDGE"
    ro.inputs["Scale"].default_value = 3.2; L(warp, ro.inputs["Vector"])
    fern = g.m("MINIMUM", g.m("ADD", fern, g.mr(ro.outputs["Distance"], 0.0, 0.22, 0.45, 0.0, smooth=True)), 1.0)
    gn = N.new("ShaderNodeTexNoise"); gn.inputs["Scale"].default_value = 40.0; gn.inputs["Detail"].default_value = 3.0
    L(uz, gn.inputs["Vector"])
    frost = g.sc(frost, g.m("MULTIPLY_ADD", gn.outputs["Fac"], 0.05, 1.0))       # fine grain, lighten only
    frost = g.v("ADD", frost, g.sc(PEARL_RGB, g.m("MULTIPLY", fern, g.m("MULTIPLY", fk, 0.11 * 0.80))))
    # condensation beads: Voronoi cells (7 / m), 55 % hold a bead of radius 1.2-3 cm; each is a little lens
    # showing the brighter field behind (so it reads as water on glass), a soft rim and a +35 % catch-light
    bv = N.new("ShaderNodeTexVoronoi"); bv.voronoi_dimensions = "2D"; bv.inputs["Scale"].default_value = 7.0; bv.inputs["Randomness"].default_value = 0.9
    L(uz, bv.inputs["Vector"])
    bc = N.new("ShaderNodeSeparateColor"); L(bv.outputs["Color"], bc.inputs[0])
    br = g.m("MULTIPLY_ADD", bc.outputs[0], 0.018, 0.012)
    bdist = g.m("DIVIDE", bv.outputs["Distance"], 7.0)
    has = g.m("LESS_THAN", bc.outputs[1], 0.55)
    q = g.m("DIVIDE", bdist, br)
    inside = g.m("MULTIPLY", g.mr(q, 1.0, 0.85, smooth=True), has)
    rim = g.m("MULTIPLY", g.gauss(q, 0.95, 0.07), has)
    bpos = g.v("SUBTRACT", bv.outputs["Position"], uz)                          # cell centre - P (m)
    hl = g.v("ADD", g.v("DIVIDE", bpos, g.xyz(br, br, 1.0)), (-0.35, 0.40, 0.0))  # catch-light up-left
    hl = g.m("MULTIPLY", g.gauss(g.v("LENGTH", hl, out="Value"), 0.0, 0.30), has)
    frost = g.vmix(g.m("MULTIPLY", inside, 0.80), frost, g.sc(clear_col, 1.05))
    frost = g.sc(frost, g.m("MULTIPLY_ADD", rim, -0.12, g.m("MULTIPLY_ADD", hl, 0.35, 1.0)))
    # ---- shot 4 growth: frost below a ragged front; bright crackle band at the front
    fn = N.new("ShaderNodeTexNoise"); fn.inputs["Scale"].default_value = 1.0; fn.inputs["Detail"].default_value = 4.0
    L(g.xyz(g.m("MULTIPLY", u, 1.5), 0.0, 0.0), fn.inputs["Vector"])
    front = g.m("ADD", frost_h, g.m("MULTIPLY", g.m("SUBTRACT", fn.outputs["Fac"], 0.5), 0.24))
    dz_f = g.m("SUBTRACT", z, front)
    fmask = g.mr(dz_f, 0.012, -0.012, smooth=True)                     # 1 below the front
    crk = g.m("MULTIPLY", g.m("MULTIPLY", g.gauss(dz_f, -0.02, 0.02), crackle), 1.6)
    crk = g.m("MULTIPLY", crk, g.mr(fern, 0.0, 0.5, 0.6, 1.0))
    frost = g.v("ADD", frost, g.sc((0.98, 0.95, 0.91), g.m("MULTIPLY", crk, g.m("MULTIPLY", gg, cal))))
    # the crackle line is a thin transient glint: allow it local headroom above the field ceiling
    glass_clamp = g.m("MULTIPLY_ADD", g.m("MINIMUM", crk, 1.0), 0.22, GLASS_CLAMP)
    # ---- shot 5 wipe: clear inside WipeR (and inside the re-forming limit Rmax)
    rn = N.new("ShaderNodeTexNoise"); rn.inputs["Scale"].default_value = 1.4; rn.inputs["Detail"].default_value = 3.0
    L(uz, rn.inputs["Vector"])
    dm = g.m("ADD", d, g.m("MULTIPLY", g.m("SUBTRACT", rn.outputs["Fac"], 0.5), 1.1))
    rf = N.new("ShaderNodeTexNoise"); rf.inputs["Scale"].default_value = 7.0; rf.inputs["Detail"].default_value = 3.0
    L(uz, rf.inputs["Vector"])
    dm = g.m("ADD", dm, g.m("MULTIPLY", g.m("SUBTRACT", rf.outputs["Fac"], 0.5), 0.22))       # ragged re-forming front
    # the shed edge is not a perfect circle: +/-4 cm low-frequency wander (it is a physical front)
    rw = N.new("ShaderNodeTexNoise"); rw.inputs["Scale"].default_value = 2.5; rw.inputs["Detail"].default_value = 2.0
    L(uz, rw.inputs["Vector"])
    d = g.m("ADD", d, g.m("MULTIPLY", g.m("SUBTRACT", rw.outputs["Fac"], 0.5), 0.16))
    dr = g.m("SUBTRACT", d, wipe_r)
    keep = g.mr(dm, g.m("SUBTRACT", rmax, 0.08), rmax, 1.0, 0.0, smooth=True)
    cw = g.m("MULTIPLY", g.mr(d, g.m("SUBTRACT", wipe_r, 0.015), g.m("ADD", wipe_r, 0.01), 1.0, 0.0, smooth=True), keep)
    clear = g.m("MAXIMUM", g.m("SUBTRACT", 1.0, fmask), cw)
    out = g.vmix(clear, frost, clear_col)
    # re-forming frost front (crane-up): a bright crystallising line just inside Rmax, like shot 4's crackle
    ref = g.m("MULTIPLY", g.gauss(g.m("SUBTRACT", dm, rmax), -0.05, 0.035), g.val("ReformCrk", K["ReformCrk"]))
    out = g.v("ADD", out, g.sc(PEARL_RGB, g.m("MULTIPLY", ref, g.m("MULTIPLY", gg, cal * 0.45))))
    # pushed-water ridge (lens: bright lower crescent, dark rim just outside) and refraction lip
    low = g.mr(g.m("DIVIDE", relz.outputs["Z"], g.m("MAXIMUM", d, 0.01)), 0.3, -0.8, 0.55, 1.0)
    lens = g.m("MULTIPLY", g.m("MULTIPLY", g.gauss(dr, -0.03, 0.05), g.m("MULTIPLY", low, 1.6)), keep)
    ridge = g.m("MULTIPLY", g.m("MULTIPLY", g.gauss(dr, 0.075, 0.04), -0.30), keep)
    # bead line on the ridge: the pushed water breaks into a necklace of drops (3-4 px at 640 wide)
    nv = N.new("ShaderNodeTexVoronoi"); nv.voronoi_dimensions = "2D"; nv.inputs["Scale"].default_value = 12.0; L(uz, nv.inputs["Vector"])
    neck = g.m("MULTIPLY", g.mr(nv.outputs["Distance"], 0.32, 0.16, smooth=True), g.gauss(dr, 0.02, 0.06))
    ridge = g.m("ADD", ridge, g.m("MULTIPLY", g.m("MULTIPLY", neck, keep), 0.55))
    out = g.sc(out, g.m("ADD", ridge, 1.0))
    out = g.v("ADD", out, g.sc((1.0, 0.84, 0.68), g.m("MULTIPLY", g.m("MULTIPLY", lens, g.m("MULTIPLY", beyond_g, dip)), cal * 0.75)))
    # shed flakes just outside the ring
    fv = N.new("ShaderNodeTexVoronoi"); fv.voronoi_dimensions = "2D"; fv.inputs["Scale"].default_value = 40.0; L(uz, fv.inputs["Vector"])
    band = g.m("MULTIPLY", g.mr(dr, 0.0, 0.03, smooth=True), g.mr(dr, 0.25, 0.12, smooth=True))
    fl = g.m("MULTIPLY", g.m("MULTIPLY", g.mr(fv.outputs["Distance"], 0.16, 0.08, smooth=True), band), flake_a)
    out = g.v("ADD", out, g.sc((0.95, 0.90, 0.85), g.m("MULTIPLY", fl, 0.30)))
    # ---- light packets racing toward the can bearing (shot 4)
    ad = g.m("ABSOLUTE", g.m("SUBTRACT", phi, canb))
    pk = g.m("MULTIPLY", g.gauss(ad, pk_d, math.radians(3.5)), pk_a)
    out = g.v("ADD", out, g.sc(B, g.m("MULTIPLY", pk, 1.3)))
    # ---- glazing joints (0.55 m panes) and a transom at 2.4 m: architectural glass, not a gradient
    jd = g.m("MULTIPLY", g.m("ABSOLUTE", g.m("SUBTRACT", g.m("FRACT", g.m("ADD", g.m("DIVIDE", g.m("SUBTRACT", phi,
             math.radians(PANE_OFF)), math.radians(PANE_STEP)), 0.5)), 0.5)), math.radians(PANE_STEP) * R_GLASS)
    joint = g.m("MAXIMUM", g.gauss(jd, 0.0, 0.007), g.gauss(z, 2.4, 0.008))
    out = g.sc(out, g.m("MULTIPLY_ADD", joint, -0.30, 1.0))
    out = g.sc(out, flash)
    _emission_out(g, _look_post(g, z, out, expo, clamp=glass_clamp))
    return m


# ---------------------------------------------------------------- geometry
def _fin_mesh(name):
    """Box 0.23 (local X, tangential) x 0.05 (local Y, radial) x 7.4 m, origin at its base on the axis."""
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, verts=bm.verts, vec=(FIN_W, FIN_D, FIN_H))
    bmesh.ops.translate(bm, verts=bm.verts, vec=(0, 0, FIN_H / 2))
    bm.normal_update()
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if abs(f.normal.z) > 0.5], context="FACES_ONLY")
    vert = [e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1.0]
    bmesh.ops.bevel(bm, geom=vert, offset=FIN_BEV, segments=2, affect="EDGES", profile=0.5)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.shade_flat()
    return me


def _glass_mesh(name, segs=176):
    bm = bmesh.new()
    lo, hi = [], []
    for i in range(segs + 1):
        ph = -GLASS_PHI + 2 * GLASS_PHI * i / segs
        lo.append(bm.verts.new(point(R_GLASS, ph, 0.0))); hi.append(bm.verts.new(point(R_GLASS, ph, GLASS_H)))
    for i in range(segs):
        bm.faces.new((lo[i], hi[i], hi[i + 1], lo[i + 1]))
    bm.normal_update(); bm.faces.ensure_lookup_table()
    c = bm.faces[0].calc_center_median()
    if bm.faces[0].normal.dot(-Vector((c.x, c.y, 0.0))) < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    return me


def _emitter_vis(o):
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    for m in o.data.materials:
        try:
            m.emission_sampling = "NONE"
        except (AttributeError, TypeError):
            m.cycles.emission_sampling = "NONE"


# ---------------------------------------------------------------- camera measurements
def _ray_cyl(o, d, R):
    a = d.x * d.x + d.y * d.y; b = 2 * (o.x * d.x + o.y * d.y); c = o.x * o.x + o.y * o.y - R * R
    t = (-b + math.sqrt(max(0.0, b * b - 4 * a * c))) / (2 * a)
    return o + d * t


def _can_track(ctx, frames):
    """Per frame: the camera ray through the can centre, hit on the glass (R_GLASS) and on the blades (R_FIN)."""
    sc = ctx.sc
    out = {}
    for f in frames:
        sc.frame_set(f)
        o = ctx.cam.matrix_world.translation.copy()
        c = ctx.can.matrix_world @ Vector((0, 0, lib.CAN_H / 2))
        dd = (c - o).normalized()
        pg = _ray_cyl(o, dd, R_GLASS); pf = _ray_cyl(o, dd, R_FIN)
        out[f] = (math.atan2(pg.x, pg.y), pg.z, math.degrees(math.atan2(pf.x, pf.y)), pg, pf.z)
    return out


# ---------------------------------------------------------------- shot schedules
def _half(f0, f1):
    n = int(round((f1 - f0) * 2))
    return [f0 + 0.5 * i for i in range(n + 1)]


SHOT4_ANG = [0.0, 30.0, 45.0, 57.0, 66.0]      # blade angle after beats k = -4..-1 (seam 1.1 -> 1.7, 4.3, 7.4, 10 cm)


def _shot4(track):
    s, e = 300, 360
    beats = [beat(k) for k in (-4, -3, -2, -1)]
    cb = sum(track[f][2] for f in track) / len(track)           # can bearing on the blade ring (~6 deg)
    fins = {}
    for phi in FIN_PHIS:
        lead = math.floor(abs(phi - cb) / (3 * FIN_STEP))       # outer blades lead the centre
        seed = (phi + 90) * 0.37
        keys = []
        for f in _half(s, e):
            a = SHOT4_ANG[0]
            for i, bt in enumerate(beats):
                t = f - (bt - lead)
                if t >= 0:
                    a0, a1 = SHOT4_ANG[i], SHOT4_ANG[i + 1]
                    a = (a0 + (a1 + 1.0 - a0) * _ease_out(t / 3.0)) if t < 3 else a1 + 1.0 - _ss((t - 3) / 3.0)
            if 348 <= f < 357.5:                                 # tremble, 1.5 Hz-ish, per blade phase
                tt = f / 30.0
                a += 0.4 * math.sin(2 * math.pi * 1.5 * tt + seed) * min(1.0, (f - 348) / 2)
            if f >= 357.5:                                       # the inhale: snap shut
                a = a + (3.0 - a) * _ss((f - 357.5) / 2.0)
            keys.append((f, math.radians(a)))
        fins[phi] = keys
    # frost front, crackle, glass gain, packets
    fh = [(s, 0.10)]
    for i, bt in enumerate(beats):
        h0, h1 = 0.10 + 0.12 * i, 0.10 + 0.12 * (i + 1)      # 0.22 / 0.34 / 0.46 / 0.58: the visible glass is z 0-0.62
        fh += [(bt, h0)] + [(bt + j, h0 + (h1 - h0) * _ease_out(j / 6.0)) for j in (1, 2, 3, 4, 6)]
    fh += [(353.97, 0.58), (355.0, 0.80), (357.48, 1.0), (358.5, 1.2), (e, 1.2)]
    crk = []
    for f in _half(s, e):
        c = 0.0
        for bt, amp in [(b_, 1.0) for b_ in beats] + [(353.97, 0.6), (357.48, 0.8)]:
            if bt - 0.5 <= f <= bt + 8:
                c = max(c, amp * (1.0 - (f - bt) / 8.0) if f >= bt else amp * (f - bt + 0.5) / 0.5)
        crk.append((f, c))
    gains = [0.55, 0.60, 0.66, 0.72, 0.78]
    gg = [(s, gains[0])]
    for i, bt in enumerate(beats):
        gg += [(bt, gains[i]), (bt + 3, gains[i + 1])]
    gg += [(358.0, 0.78), (359.5, 0.20), (e, 0.20)]
    colg = [(s, 0.0), (357.4, 0.0), (357.5, 0.78), (e, 0.78)]
    # packets: a symmetric pair from 20 deg either side, arriving exactly on the beat
    runs = [(beats[0], 3.0), (beats[1], 4.0), (beats[2], 6.0), (beats[3], 8.0), (353.97, 12.0), (357.48, 12.0)]
    pd, pa = [], []
    for f in _half(s, e):
        dval, aval = 25.0, 0.0
        for bt, vel in runs:
            t0 = bt - 20.0 / vel
            if t0 - 1 <= f <= bt + 2:
                dval = max(0.0, 20.0 - vel * (f - t0))
                aval = _ss((f - t0 + 1) / 1.5) * (1.0 if f <= bt else 1.0 - (f - bt) / 2.0)
                break
        pd.append((f, math.radians(dval))); pa.append((f, max(0.0, aval)))
    K = dict(FrostH=fh, Crackle=crk, GlassGain=gg, ColGain=colg, PacketD=pd, PacketAmp=pa,
             BeyondGain=[(s, 1.0)], WipeR=[(s, -1.0)], Rmax=[(s, 99.0)], FlakeAmp=[(s, 0.0)],
             FlashGain=[(s, 1.0)], CanZR=[(s, 3.0)], SpillGain=[(f, v) for f, v in gg], Pearl=[(s, 1.0)],
             CanDipW=[(s, CAN_DIP_W)], ReformCrk=[(s, 0.0)], BladeDip=[(s, 0.0)])
    return fins, K


# shot 5: two breaks on the shot's own sim clock t (sim frames after the boom)
SHOCK_R = [(0.0, 0.0), (2.0, 1.1), (5.0, 2.6), (8.0, 3.6), (14.0, 5.5), (40.0, 12.0)]       # air shock (blades)
# the frost sheds more slowly than the air shock, so its ring edge stays in frame through the 0.1x hang and
# keeps >= 0.5 m ahead of the can's backing point (0.29 m from the boom point at f366, 0.65 f380, 1.27 f420, 1.79 f450)
WIPE_R = [(0.0, 0.0), (1.0, 0.42), (2.0, 0.70), (5.0, 1.05), (12.05, 1.32), (16.25, 1.85), (19.25, 2.30),
          (29.0, 3.3), (38.0, 4.6), (50.0, 6.0)]


def _shot5(track, C):
    s, e = 360, 480
    tau = s05.make_tau(s, e + 1)

    def t_of(f):
        f0 = math.floor(f); fr = f - f0
        return (tau[f0] + (tau[f0 + 1] - tau[f0]) * fr) - tau[BOOM]

    cb366 = track[366][2]
    cbf = {f: track[f][2] for f in track}

    def cb_at(f):
        f0 = min(max(math.floor(f), s), e - 1)
        return cbf[f0]

    fins = {}
    for phi in FIN_PHIS:
        pf = point(R_FIN, phi, C.z)
        D = (pf - C).length
        t_open = next(t / 50.0 for t in range(0, 2000) if _pchip(SHOCK_R, t / 50.0) >= D)
        near = abs(phi - cb366) <= 8.0
        rnd = math.sin((phi + 91.7) * 12.9898) * 43758.5453
        rnd = 2.0 * (rnd - math.floor(rnd)) - 1.0                # deterministic -1..1 per blade
        peak, settle = (56.0, 50.0) if near else (86.0 + 3.0 * rnd, 76.0 + 6.0 * rnd)
        shut = 45.0 + 3.0 * rnd                                 # crane-up end state (spec): half-open
        sgn = 1.0 if phi >= math.degrees(math.atan2(C.x, C.y)) else -1.0
        keys = []
        for f in _half(s, e):
            t = t_of(f) - t_open
            if t < 0:
                a = 3.0
            elif t < 3:
                a = 3.0 + (sgn * peak - 3.0) * _ease_out(t / 3.0)
            else:
                a = sgn * (peak + (settle - peak) * _ss((t - 3) / 8.0))
            if f >= 450:                                       # crane-up: blades > 24 deg from the can ease to 45
                w = _ss((abs(phi - cb_at(f)) - 20.0) / 8.0) * _ss((f - 450) / 29.0)
                a = a + (sgn * shut - a) * w
            keys.append((f, math.radians(a)))
        fins[phi] = keys
    hf = _half(s, e)
    wipe = [(f, -1.0 if t_of(f) < 0 else _pchip(WIPE_R, t_of(f))) for f in hf]
    rmax = [(f, 99.0 if f < 449 else 4.0 + 95.0 * (1 - _ss((f - 449) / 30.0)) ** 4) for f in hf]
    bg = ([(s, 0.6), (BOOM, 0.6)] + [(BOOM + j, 0.6 + 0.2 * _ease_out(j / 7.0)) for j in range(1, 8)]
          + [(372, 0.80)] + [(372 + j, 0.80 + 0.2 * _ss(j / 10.0)) for j in range(1, 11)] + [(e, 1.0)])
    K = dict(FrostH=[(s, 99.0)], Crackle=[(s, 0.0)], PacketD=[(s, 1.0)], PacketAmp=[(s, 0.0)],
             GlassGain=[(s, 0.20), (BOOM - 0.5, 0.20), (BOOM, 0.78), (e, 0.78)], ColGain=[(s, 0.78), (BOOM, 0.0)],
             BeyondGain=bg, WipeR=wipe, Rmax=rmax,
             FlakeAmp=[(s, 0.0), (BOOM, 0.0), (BOOM + 1, 1.0), (BOOM + 7, 0.0)],
             FlashGain=[(s, 1.0), (BOOM - 0.3, 1.12), (BOOM + 0.3, 1.0)], CanZR=[(s, 0.65)],
             # hero guard: a wider, deeper column behind the can while the blades blow open and the rings pass
             CanDipW=[(s, math.radians(16.0)), (372, math.radians(16.0)), (380, CAN_DIP_W)],
             BladeDip=[(s, 0.20), (BOOM, 0.32), (372, 0.32), (380, 0.20)],
             ReformCrk=[(s, 0.0), (452, 0.0), (462, 1.0), (e, 1.0)],
             SpillGain=[(s, 0.20), (BOOM, 0.6), (BOOM + 5, 0.95), (e, 0.95)], Pearl=[(s, 0.0)])
    return fins, K


# ---------------------------------------------------------------- apply
def apply(ctx, shot):
    sc = ctx.sc
    f_keep = sc.frame_current
    s, e, _ = lib.SHOT_TABLE[shot]
    coll = bpy.data.collections.new("BG3_FrostBarrier"); sc.collection.children.link(coll)
    track = _can_track(ctx, range(s, e))
    if shot == 5:
        C = track[BOOM][3].copy()                               # boom point on the glass (bearing ~15 deg)
        fins, K = _shot5(track, C)
    else:
        C = Vector((0.0, R_GLASS, -50.0))
        fins, K = _shot4(track)
    K["CanBearing"] = [(f, track[f][0]) for f in track]
    K["CanZ"] = [(f, track[f][1]) for f in track]
    K["CanBearingF"] = [(f, math.radians(track[f][2])) for f in track]
    K["CanZF"] = [(f, track[f][4]) for f in track]
    K["Relief"] = RELIEF_KEYS[shot]; K["Expo"] = EXPO[shot]
    K["WashE"] = WASH_KEYS

    dbg = os.environ.get("MAC_RLS_DBG", "")                   # calibration only: clear / frost everywhere
    if "clear" in dbg:
        K["WipeR"] = [(s, 50.0)]; K["Rmax"] = [(s, 99.0)]; K["FrostH"] = [(s, -5.0)]
    elif "frost" in dbg:
        K["WipeR"] = [(s, -1.0)]; K["FrostH"] = [(s, 99.0)]
    glass = bpy.data.objects.new(PFX + "FrostGlass", _glass_mesh(PFX + "FrostGlass")); coll.objects.link(glass)
    lib.link(glass, mat_glass("MAT_BG_ribbed_light_slots_FrostGlass", K, C, CAL[shot]))
    _emitter_vis(glass)
    wc = bpy.data.objects.new("RLS_WipeC", None); coll.objects.link(wc); wc.location = C

    me = _fin_mesh(PFX + "FinMesh")
    mb = mat_blade("MAT_BG_ribbed_light_slots_Travertine", K, CAL[shot])
    me.materials.append(mb)
    for i, phi in enumerate(FIN_PHIS):
        o = bpy.data.objects.new(PFX + f"Fin{i:02d}", me); coll.objects.link(o)
        o.location = point(R_FIN, phi, 0.0)
        o.rotation_euler = (0.0, 0.0, -math.radians(phi))      # wide face tangent, local -Y toward the can
        _bake_obj(o, "delta_rotation_euler", 2, fins[phi])
        if PRELIT:
            _emitter_vis(o)
        if "nofins" in dbg:
            o.hide_render = True
    if not PRELIT:
        ld = bpy.data.lights.new(PFX + "Wash", "AREA"); ld.shape = "RECTANGLE"; ld.size = 2.4; ld.size_y = 0.8
        ld.color = WASH_RGB
        lo = bpy.data.objects.new(PFX + "Wash", ld); coll.objects.link(lo)
        lo.location = Vector(WASH_LOC)
        lo.rotation_euler = (Vector(WASH_AIM) - Vector(WASH_LOC)).to_track_quat("-Z", "Y").to_euler()
        lo.visible_camera = False; lo.visible_glossy = False; lo.visible_transmission = False
        lo.light_linking.receiver_collection = coll
        for f, en in WASH_KEYS:
            ld.energy = en; ld.keyframe_insert("energy", frame=f)
        for o in coll.objects:
            if o.name.startswith(PFX + "Fin"):
                o.visible_shadow = False
    sc.frame_set(f_keep)
