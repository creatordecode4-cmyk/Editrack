"""MAC ATELIER, shots 1-3, round 3 (creative pass): CONDENSATION GLASS THAT BREATHES.

The can's own cold sweat becomes the room. The plaster reed alcove of round 2 is rebuilt as back-lit
reeded, frosted cast glass beaded with big condensation drops, and the room answers the product's first
two sounds (the tink at f56, the pop at f243) and the 128 BPM grid (beat k = 361 + 14.0625 k).

Layout is unchanged from round 2 (it was placed for the locked lenses; see the bpy probe notes below):
  - SET_BG_fluted_alcove_Reeds : the two outer reed arcs (R 0.85, 60 mm pitch) are now back-lit reeded
                                 glass: each convex reed lenses the light box behind it into a soft vertical
                                 line, with condensation beads in object space (nothing swims in the glide).
  - SET_BG_fluted_alcove_Pier  : the pier behind the can (+ jambs + sill) stays matte mid-taupe limewash,
                                 unbeaded, so the can silhouette, lid rim and the can's own beads keep contrast.
  - SET_BG_fluted_alcove_Window: the two panes either side of the pier are reeded condensation glass
                                 (26 mm flutes, 8-16 mm beads). Shot 2: drops L1/R1 slip on beat k=-13
                                 (f178.2), L2 on k=-12 (f192.25), stick-slip, each on a fixed meandering path,
                                 wiping a clear (unfrosted, brighter) trail that fades over 40 frames and sweeps
                                 the beads out of its path. Beat k=-11 (f206.3): +6 % glint flick on all beads.
                                 The flute sparkle follows a key azimuth that turns 200 -> 220 deg over f90-300.
  - shot 1  SET_BG_fluted_alcove_S1Glow : frosted light-box card (camera-only). At the tink (f56) a warm ripple
            pulse runs out from the impact's projection on the card, with beat echoes on k=-21 (f65.7) and
            k=-20 (f79.75). At 100 mm f/7.1 the card is ~80 % of frame width out of focus, so this is designed
            as a TIMED warm luminance pulse in the corners, not as texture.
  - shot 3  SET_BG_fluted_alcove_S3Reeds: near reed arc (R 0.40) in reed glass at the round-2 plaster level.
            SET_BG_fluted_alcove_S3Lane* : three frosted light lanes (camera x 0.02 / 0.14 / 0.27). On the pop
            (f243) they clear top-down in a cascade starting nearest the can (+1 frame each), flare to 1.25x and
            settle; an 'exhale' wave rolls outward along the arc from behind the tab (+6 % cap at camera x>0.40).
Emitters are seen, never sampled (no new noise, no new sampled lights). All animation is keyframed on
material Value nodes / object props in GLOBAL frames.

Probe (bpy, thin lens, 36 mm sensor) of the locked cameras:
  s01 f0-89 : cam fixed, 100 mm f/7.1, focus 0.134 m; card at 0.38-0.52 m, blur 0.79-0.85 frame width; the
              frame's top corners hit card-local (+/-0.083, 0.016).
  s02 f168  : window 1.06 m, blur 0.43; f180: 1.23 m, blur 0.098; f195: 1.43 m, blur 0.044; f206: 1.49 m,
              blur 0.037 (24 px at 640). f206: outer reeds x<0.074 / x>0.926, panes 0.074-0.227 / 0.773-0.926,
              pier 0.227-0.773, can 0.382-0.618; ~1.2 px/mm on the window.
  s03 f230-264: arc 0.45-0.56 m, blur 0.27-0.35; only arc z < ~0.10 m is in frame (upper half).
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

SHOTS = [1, 2, 3]
P = "SET_BG_fluted_alcove_"


def beat(k):
    return 361 + 14.0625 * k


R = 0.85           # reed seam radius (m); crests bulge DEPTH toward the can
H = 0.45           # alcove height (under SET_Card_Overhead at z 0.50)
PITCH = 0.060
DEPTH = 0.018
SEG = 10
VIEW2 = 14.0                                   # shot 2 view bearing (deg): the can is centred on it
GAP = (0.0, 28.0)                              # window gap in the reed arc (deg)
PIER_HW = 9.5                                  # half-width of the pier behind the can (deg) -> 0.28 m
ARCS = [(-50.0, GAP[0]), (VIEW2 - PIER_HW, VIEW2 + PIER_HW), (GAP[1], 130.0)]
WIN_D = 0.875                                  # window plane distance from the can axis
WIN_Z0, WIN_Z1 = 0.03, 0.43
WIN_W = 2 * WIN_D * math.tan(math.radians((GAP[1] - GAP[0]) / 2)) + 0.02
WIN_H = WIN_Z1 - WIN_Z0
_b = math.radians(VIEW2)
WIN_C = Vector((WIN_D * math.sin(_b), WIN_D * math.cos(_b), (WIN_Z0 + WIN_Z1) / 2))
WIN_RIGHT = Vector((math.cos(_b), -math.sin(_b), 0.0))
WIN_N = Vector((-math.sin(_b), -math.cos(_b), 0.0))
COVE_R = 0.830

# ---- pier plaster (round-2 values, unchanged: mid taupe behind both can edges)
PLASTER = (0.36, 0.29, 0.24)
LIFT = 0.06
CREST = 0.30
RAKE_W = 7.0
COVE = (0.035, 0.40)                 # cove ribbon (height m, emission strength)
SPILL = (0.12, 0.10)
SPILL_COL = (1.0, 0.62, 0.42)
COVE_COL = (1.0, 0.66, 0.47)
EXCLUDE = {3: ["LGT_S3_FloorWash"]}

# ---- outer reed glass (back-lit): glow ramp peach foot -> pearl top, lensed crest line, beads
REED_PEACH = (0.50, 0.36, 0.28)
REED_PEARL = (0.44, 0.41, 0.38)
REED_LO, REED_HI = 0.48, 0.40       # seam level, crest (lens line) gain
REED_ALBEDO = (0.10, 0.085, 0.075)

# ---- window panes (shot 2 anchor)
WIN_PEACH = (0.62, 0.45, 0.36)
WIN_PEARL = (0.52, 0.47, 0.425)
WIN_KNEE, WIN_MAX = 0.62, 0.74      # soft per-channel shoulder (round 2 hard-clamped at 0.65)
WIN_BASE = 0.80                     # frosted level: leaves headroom so beads / wet trails read as brighter glass
PIER_X = WIN_D * math.tan(math.radians(PIER_HW))          # pier edge in window object x
PANE_X = (PIER_X + WIN_D * math.tan(math.radians((GAP[1] - GAP[0]) / 2))) / 2   # pane centre
FLUTE_P = 0.026                     # flute pitch (m): 31 px at f206, > the 24 px blur disc (12 mm would vanish)
BEAD_SCALE, BEAD_RMIN, BEAD_RMAX = 22.0, 0.008, 0.016
BEAD_CRESC, BEAD_CORE, BEAD_RIM = 0.70, 0.28, 0.30
BEAD_MARGIN = 0.015                 # bead-free margin beside each pier edge
GRAIN = 0.04
HEAD_R = 0.016
TRAIL_SIG = 0.0090
TRAIL_AMT = 0.85                    # a running drop wets the frost clear: the lamp behind reads brighter
TRAIL_FADE = 40.0
Z_START = 0.24
_K13, _K12, _K11 = beat(-13), beat(-12), beat(-11)
DROPS = [  # (name, lane x in window object space, [(frame, world z)], path phase)
    ("L1", -PANE_X, [(178, 0.24), (186, 0.20), (190, 0.20), (199, 0.13), (202, 0.13), (209, 0.08)], 0.3),
    ("R1", +PANE_X, [(180, 0.24), (188, 0.20), (192, 0.20), (201, 0.13), (204, 0.13), (211, 0.08)], 2.1),
    ("L2", -PANE_X + 0.022, [(192, 0.24), (200, 0.19), (204, 0.19), (209, 0.15)], 4.4),
]

# ---- shot 1 glow card + tink ripple
S1_DIST = 0.30
S1_W, S1_Z1 = 0.46, 0.17
S1_PEARL = (0.80, 0.76, 0.70)
S1_PEACH = (0.98, 0.66, 0.50)
S1_GRAD = 0.075
S1_LEVEL = 0.93                     # resting level: room for the pulse under the clamp
S1_CLAMP = (0.80, 0.70, 0.62)       # linear ceiling: keeps the corner pulse below the lit lid metal
S1_RING_W = 0.025
S1_WARM = (1.0, 0.93, 0.86)
S1_A = (0.36, 0.18, 0.09)           # ring amplitudes (tink, k=-21, k=-20); spec 0.22 raised per its risk note
S1_TAU = 14.0
S1_STARTS = (56.0, beat(-21), beat(-20))

# ---- shot 3 near reed arc + clearing lanes
S3_R, S3_H, S3_PITCH, S3_DEPTH = 0.40, 0.25, 0.14, 0.030
S3_ARC = (35.0, 100.0)
S3_PLASTER = (0.19, 0.155, 0.13)
S3_LIFT, S3_CREST = 0.03, 0.10
S3_SPILL = (0.05, 0.05)
S3_RAKE = 0.4
S3_REF_F = 248
POP = 243
S3_LANES = [(0.0, 2), (0.13, 1), (0.26, 0)]   # (frame x fraction, clear delay in frames: nearest the can first)
S3_LANE_W = 0.016
S3_SLOT_PEARL = (0.92, 0.86, 0.78)
S3_SLOT_PEACH = (0.98, 0.70, 0.54)
S3_FROST, S3_CLEAR = 0.55, 1.0
EXHALE_SIG, EXHALE_V = 0.06, 0.04
EXHALE_AMP, EXHALE_CAP = 0.16, 0.06


# ------------------------------------------------------------------ small helpers (module-local)
def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _obj(coll, name, me):
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _no_light_sampling(m):
    if hasattr(m, "emission_sampling"):
        m.emission_sampling = "NONE"
    else:
        m.cycles.emission_sampling = "NONE"


def emitter_vis(o, glossy=True, transmission=True):
    o.visible_camera = True; o.visible_glossy = glossy; o.visible_transmission = transmission
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    for m in o.data.materials:
        if m is not None:
            _no_light_sampling(m)


def _exclude_from(light_obj, coll):
    rc = light_obj.light_linking.receiver_collection
    if rc is None:
        rc = bpy.data.collections.new("BG1_Excl_" + light_obj.name)
        light_obj.light_linking.receiver_collection = rc
    if coll.name not in rc.children:
        rc.children.link(coll)
    for i, ch in enumerate(rc.children):
        if ch == coll:
            rc.collection_children[i].light_linking.link_state = "EXCLUDE"


def _area(coll, name, loc, target, size, size_y, energy, color, receivers=None, glossy=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"; ld.size = size; ld.size_y = size_y
    ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); coll.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False; o.visible_glossy = glossy
    if receivers is not None:
        o.light_linking.receiver_collection = receivers
    return o


def _fcurves(id_):
    ad = id_.animation_data
    if not ad or not ad.action:
        return []
    try:
        out = []
        for layer in ad.action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out
    except AttributeError:
        return list(ad.action.fcurves)


class _G:
    """Tiny node-graph builder for shader math."""

    def __init__(self, nt):
        self.nt = nt; self.N = nt.nodes; self.L = nt.links

    def _in(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.L.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0, c=None, clamp=False):
        n = self.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        self._in(n.inputs[0], a); self._in(n.inputs[1], b)
        if c is not None:
            self._in(n.inputs[2], c)
        return n.outputs[0]

    def add(self, a, b):
        return self.math("ADD", a, b)

    def mul(self, a, b):
        return self.math("MULTIPLY", a, b)

    def sub(self, a, b):
        return self.math("SUBTRACT", a, b)

    def vmath(self, op, a, b=(0, 0, 0), scale=None):
        n = self.N.new("ShaderNodeVectorMath"); n.operation = op
        self._in(n.inputs[0], a); self._in(n.inputs[1], b)
        if scale is not None:
            self._in(n.inputs["Scale"], scale)
        return n.outputs["Vector"] if op not in ("LENGTH", "DOT_PRODUCT", "DISTANCE") else n.outputs["Value"]

    def scale(self, vec, s):
        return self.vmath("SCALE", vec, scale=s)

    def maprange(self, v, f0, f1, t0=0.0, t1=1.0, interp="LINEAR"):
        n = self.N.new("ShaderNodeMapRange"); n.interpolation_type = interp; n.clamp = True
        self._in(n.inputs[0], v); self._in(n.inputs[1], f0); self._in(n.inputs[2], f1)
        self._in(n.inputs[3], t0); self._in(n.inputs[4], t1)
        return n.outputs[0]

    def mix(self, a, b, t):
        return self.vmath("ADD", a, self.scale(self.vmath("SUBTRACT", b, a), t))

    def lerp(self, a, b, t):
        return self.add(a, self.mul(self.sub(b, a), t))

    def gauss1(self, x, cx, sx):
        a = self.math("DIVIDE", self.sub(x, cx), sx)
        return self.math("EXPONENT", self.mul(self.mul(a, a), -1.0))

    def gauss(self, x, cx, sx, y, cy, sy):
        a = self.math("DIVIDE", self.sub(x, cx), sx)
        b = self.math("DIVIDE", self.sub(y, cy), sy)
        s = self.add(self.mul(a, a), self.mul(b, b))
        return self.math("EXPONENT", self.mul(s, -1.0))

    def sep(self, v):
        n = self.N.new("ShaderNodeSeparateXYZ"); self.L.new(v, n.inputs[0])
        return n.outputs["X"], n.outputs["Y"], n.outputs["Z"]

    def comb(self, x, y, z=0.0):
        n = self.N.new("ShaderNodeCombineXYZ")
        self._in(n.inputs[0], x); self._in(n.inputs[1], y); self._in(n.inputs[2], z)
        return n.outputs[0]

    def value(self, name, keys, interp="LINEAR"):
        """Value node keyed on GLOBAL frames [(frame, value)]. Returns its output socket."""
        n = self.N.new("ShaderNodeValue"); n.name = name; n.label = name
        for f, v in keys:
            n.outputs[0].default_value = v
            n.outputs[0].keyframe_insert("default_value", frame=f)
        path = f'nodes["{name}"].outputs[0].default_value'
        for fc in _fcurves(self.nt):
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    kp.interpolation = interp
        return n.outputs[0]

    def soft_clip(self, col, knee, top):
        """Per-channel soft shoulder: c below knee unchanged, above it rolls off to `top` (no hue flats)."""
        sx = self.N.new("ShaderNodeSeparateColor"); self.L.new(col, sx.inputs[0])
        outs = []
        w = top - knee
        for i in range(3):
            c = sx.outputs[i]
            over = self.math("MAXIMUM", self.sub(c, knee), 0.0)
            roll = self.mul(self.sub(1.0, self.math("EXPONENT", self.mul(self.math("DIVIDE", over, w), -1.0))), w)
            outs.append(self.add(self.math("MINIMUM", c, knee), roll))
        cc = self.N.new("ShaderNodeCombineColor")
        for i in range(3):
            self.L.new(outs[i], cc.inputs[i])
        return cc.outputs[0]


# ------------------------------------------------------------------ shared shader pieces
def _newmat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    return m


def _emission_out(nt, col, strength=1.0):
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
    if isinstance(col, bpy.types.NodeSocket):
        nt.links.new(col, e.inputs["Color"])
    else:
        e.inputs["Color"].default_value = (*col, 1)
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return e


def ng_bead_glass(g, u, v, bead_scale, rmin, rmax, keep=0.18, w=0.0):
    """Condensation beads on back-lit frosted glass, in object space (u across, v up, metres).
    Returns (factor_delta, core): factor = 1 + delta. A bead lenses the back-light: a bright crescent
    low in the bead, a slightly lifted core and a darker meniscus rim."""
    vo = g.N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "2D"; vo.feature = "F1"
    vo.inputs["Scale"].default_value = bead_scale; vo.inputs["Randomness"].default_value = 0.9
    g.L.new(g.comb(u, v, w), vo.inputs["Vector"])
    d = g.math("DIVIDE", vo.outputs["Distance"], bead_scale)
    _, py, _ = g.sep(vo.outputs["Position"])
    py = g.math("DIVIDE", py, bead_scale)
    cs = g.N.new("ShaderNodeSeparateColor"); g.L.new(vo.outputs["Color"], cs.inputs[0])
    r = g.lerp(rmin, rmax, cs.outputs[0])
    on = g.math("GREATER_THAN", cs.outputs[1], keep)
    core = g.maprange(d, g.mul(r, 0.6), r, 1.0, 0.0, "SMOOTHSTEP")
    rim = g.mul(g.maprange(d, g.mul(r, 0.6), r), g.maprange(d, r, g.mul(r, 1.2), 1.0, 0.0))
    cresc = g.mul(core, g.maprange(g.sub(py, v), 0.0, r))
    delta = g.add(g.add(g.mul(cresc, BEAD_CRESC), g.mul(core, BEAD_CORE)), g.mul(rim, -BEAD_RIM))
    return g.mul(delta, on), g.mul(core, on)


def _flute(g, x, key_az, pitch):
    """Reeded flute term for a flat back-lit pane: soft crest (lens line) + a narrow sparkle where the
    flute normal faces the key half-vector. key_az (deg, compass: 0 = +Y, 90 = +X) turns over the glide."""
    ph = g.mul(x, 2 * math.pi / pitch)
    crest = g.add(0.5, g.mul(0.5, g.math("COSINE", ph)))
    fl = g.add(0.93, g.mul(0.07, g.mul(crest, crest)))
    nx = g.mul(g.math("SINE", ph), -0.6)
    a = g.math("RADIANS", key_az)
    kx_w, ky_w = g.math("SINE", a), g.math("COSINE", a)
    # world key dir -> window object space (x = WIN_RIGHT, z = WIN_N)
    kx = g.add(g.mul(kx_w, WIN_RIGHT.x), g.mul(ky_w, WIN_RIGHT.y))
    kz = g.add(g.mul(kx_w, WIN_N.x), g.mul(ky_w, WIN_N.y))
    h = g.vmath("NORMALIZE", g.comb(kx, 0.0, g.add(kz, 1.0)))
    n = g.vmath("NORMALIZE", g.comb(nx, 0.0, 1.0))
    s = g.math("POWER", g.math("MAXIMUM", g.vmath("DOT_PRODUCT", n, h), 0.0), 30.0)
    return g.add(fl, g.mul(s, 0.08))


# ------------------------------------------------------------------ materials
def mat_plaster(name="MAT_BG_Alcove_Plaster", albedo=PLASTER, lift=LIFT, crest=CREST, spill=SPILL,
                spill_col=SPILL_COL):
    """Limewash plaster (the pier): emission = base*lift + base*crest*facing^4 + cove bounce at the foot."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.80
    b.inputs["Specular IOR Level"].default_value = 0.30
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0
    nz.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mott = g.maprange(nz.outputs["Fac"], 0.0, 1.0, 0.93, 1.04)
    base = g.scale(albedo, mott)
    nt.links.new(base, b.inputs["Base Color"])
    _, _, pz = g.sep(geo.outputs["Position"])
    radial = g.vmath("NORMALIZE", g.vmath("MULTIPLY", geo.outputs["Position"], (-1.0, -1.0, 0.0)))
    facing = g.math("MAXIMUM", g.vmath("DOT_PRODUCT", geo.outputs["Normal"], radial), 0.0)
    f2 = g.mul(facing, facing)
    glow = g.add(lift, g.mul(g.mul(f2, f2), crest))
    amp, width = spill
    zz = g.math("DIVIDE", pz, width)
    sp = g.math("EXPONENT", g.mul(g.mul(zz, zz), -1.0))
    em = g.vmath("ADD", g.scale(base, glow), g.scale(tuple(c * amp for c in spill_col), sp))
    nt.links.new(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def mat_reed_glass(name, r_seam, peach=REED_PEACH, pearl=REED_PEARL, lo=REED_LO, hi=REED_HI,
                   albedo=REED_ALBEDO, beads=True, z_top=0.24, exhale=None):
    """Back-lit reeded cast glass on real reed geometry. Each convex reed is a cylindrical lens that images
    the light box behind it as a soft vertical line on its crest (facing^3); the seams stay darker.
    A low-albedo glossy surface keeps real reflections of the rake light. Beads in (arc length, z).
    exhale: optional (s0, ExR socket builder) for shot 3's outward wave."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*albedo, 1)
    b.inputs["Roughness"].default_value = 0.28
    b.inputs["Specular IOR Level"].default_value = 0.5
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    px, py, pz = g.sep(geo.outputs["Position"])
    radial = g.vmath("NORMALIZE", g.vmath("MULTIPLY", geo.outputs["Position"], (-1.0, -1.0, 0.0)))
    facing = g.math("MAXIMUM", g.vmath("DOT_PRODUCT", geo.outputs["Normal"], radial), 0.0)
    lens = g.add(lo, g.mul(g.math("POWER", facing, 3.0), hi))
    t = g.maprange(pz, 0.02, z_top, interp="SMOOTHSTEP")
    col = g.scale(g.mix(peach, pearl, t), lens)
    s_arc = g.mul(g.math("ARCTAN2", px, py), r_seam)          # arc length (m), world-fixed
    fac = None
    if beads:
        delta, _ = ng_bead_glass(g, s_arc, pz, BEAD_SCALE, BEAD_RMIN, BEAD_RMAX)
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60.0
        nz.inputs["Detail"].default_value = 6.0
        nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
        grain = g.mul(g.sub(nz.outputs["Fac"], 0.5), 2 * GRAIN)
        fac = g.add(g.add(1.0, delta), grain)
    if exhale is not None:
        ex = exhale(g, s_arc)
        fac = ex if fac is None else g.mul(fac, ex)
    if fac is not None:
        col = g.scale(col, fac)
    nt.links.new(col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def _f_pass(g, z, keys):
    """Frame at which a drop head (piecewise-linear z keys, monotone down) passed height z."""
    acc = keys[0][0]
    out = None
    for (fa, za), (fb, zb) in zip(keys[:-1], keys[1:]):
        if abs(za - zb) < 1e-6:                    # hold: the head sat at za for fb-fa frames
            term = g.mul(g.math("LESS_THAN", z, za - 1e-4), fb - fa)
        else:
            term = g.maprange(z, za, zb, 0.0, fb - fa)
        out = term if out is None else g.add(out, term)
    return g.add(out, acc)


def mat_window():
    """Reeded condensation glass light box (emission only). Object coords: x across +/-WIN_W/2 (window
    right), y up (world z - WIN_C.z). Shot 2 sees world z ~0..0.225 of it."""
    m = _newmat("MAT_BG_Alcove_CondGlass")
    nt = m.node_tree; N = nt.nodes; g = _G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    x, y, _ = g.sep(tc.outputs["Object"])
    z = g.add(y, WIN_C.z)                                     # world height
    frame = g.value("Frame", [(0, 0.0), (1000, 1000.0)])
    key_az = g.value("KeyAz", [(90, 200.0), (300, 220.0)])
    glint = g.value("Glint", [(0, 0.0), (_K11, 0.0), (_K11 + 0.3, 0.06), (_K11 + 5.3, 0.0)])
    # back-light: peach at the sill -> pearl at the frame top, a soft lamp core in each pane
    hh = WIN_H / 2
    ytop = 0.22 - WIN_C.z
    t = g.maprange(y, -hh, ytop, interp="SMOOTHSTEP")
    base = g.mix(WIN_PEACH, WIN_PEARL, t)
    hot = g.vmath("ADD", g.scale((0.07, 0.065, 0.06), g.gauss(x, -PANE_X, 0.035, y, ytop - 0.05, 0.10)),
                  g.scale((0.09, 0.055, 0.03), g.gauss(x, PANE_X, 0.035, y, ytop - 0.08, 0.10)))
    base = g.scale(g.vmath("ADD", base, hot), WIN_BASE)
    base = g.scale(base, _flute(g, x, key_az, FLUTE_P))
    # ---- running drops: head + trail per lane, on a fixed meandering path (a real drop follows the
    # same wet track: stick-slip in time, wander in space)
    trail = None; head_m = None; head_d = None; sweep = None
    for i, (nm, lx, keys, phs) in enumerate(DROPS):
        dz = g.value("DropZ_" + nm, keys)
        xp = g.add(lx, g.add(g.mul(0.0020, g.math("SINE", g.add(g.mul(z, 2 * math.pi / 0.07), phs))),
                             g.mul(0.0010, g.math("SINE", g.add(g.mul(z, 2 * math.pi / 0.023), phs * 1.7)))))
        dx = g.sub(x, xp)
        lane = g.gauss1(dx, 0.0, TRAIL_SIG)
        above = g.mul(g.maprange(g.sub(z, dz), 0.0, 0.006), g.maprange(z, Z_START, Z_START - 0.01))
        age = g.sub(frame, _f_pass(g, z, keys))
        fade = g.maprange(age, 0.0, TRAIL_FADE, 1.0, 0.0, "SMOOTHSTEP")
        tm = g.mul(g.mul(lane, above), fade)
        # swept band (wider than the trail): beads already collected by the drop
        sw = g.mul(g.maprange(g.math("ABSOLUTE", dx), 0.014, 0.022, 1.0, 0.0), above)
        # head: a fat running drop, taller than wide, heavier low
        ex = g.math("DIVIDE", dx, HEAD_R)
        ez = g.math("DIVIDE", g.sub(z, dz), HEAD_R * 1.25)
        dd = g.math("SQRT", g.add(g.mul(ex, ex), g.mul(ez, ez)))
        core = g.maprange(dd, 0.6, 1.0, 1.0, 0.0, "SMOOTHSTEP")
        rim = g.mul(g.maprange(dd, 0.7, 1.0), g.maprange(dd, 1.0, 1.15, 1.0, 0.0))
        cres = g.mul(core, g.maprange(g.sub(dz, z), 0.0, HEAD_R))
        hd = g.add(g.add(g.mul(cres, 0.75), g.mul(core, 0.35)), g.mul(rim, -0.28))
        hm = g.maprange(dd, 1.0, 1.15, 1.0, 0.0)
        trail = tm if trail is None else g.math("MAXIMUM", trail, tm)
        sweep = sw if sweep is None else g.math("MAXIMUM", sweep, sw)
        head_m = hm if head_m is None else g.math("MAXIMUM", head_m, hm)
        head_d = g.mul(hd, hm) if head_d is None else g.add(head_d, g.mul(hd, hm))
    # ---- beads (object space), only on the panes, not inside the swept trails
    delta, bcore = ng_bead_glass(g, x, y, BEAD_SCALE, BEAD_RMIN, BEAD_RMAX)
    pane = g.maprange(g.math("ABSOLUTE", x), PIER_X + BEAD_MARGIN - 0.004, PIER_X + BEAD_MARGIN)
    bm = g.mul(pane, g.sub(1.0, sweep))
    nzn = N.new("ShaderNodeTexNoise"); nzn.inputs["Scale"].default_value = 60.0; nzn.inputs["Detail"].default_value = 6.0
    nt.links.new(tc.outputs["Object"], nzn.inputs["Vector"])
    grain = g.mul(g.mul(g.sub(nzn.outputs["Fac"], 0.5), 2 * GRAIN), g.sub(1.0, trail))
    fac = g.add(1.0, g.add(g.mul(delta, bm), grain))
    fac = g.add(fac, g.mul(trail, TRAIL_AMT))
    fac = g.add(g.mul(fac, g.sub(1.0, head_m)), g.add(head_m, head_d))     # head replaces what's under it
    fac = g.add(fac, g.mul(glint, g.math("MAXIMUM", g.mul(bcore, bm), head_m)))
    col = g.scale(base, fac)
    col = g.soft_clip(col, WIN_KNEE, WIN_MAX)
    _emission_out(nt, col)
    return m


def mat_s1_glow(c, name="MAT_BG_Alcove_S1Glow"):
    """Shot 1 frosted light-box card: pearl (left) -> peach (right), brighter toward the top. At the tink a
    warm ripple pulse runs out from c (the impact's projection on the card plane, card-local x, z), with two
    beat echoes. Pre-tink the room sits at 0.92 and breathes up to 1.0 as the drop lands (anticipation)."""
    m = _newmat(name)
    nt = m.node_tree; N = nt.nodes; g = _G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    x, y, _ = g.sep(tc.outputs["Object"])
    t = g.maprange(x, -S1_GRAD, S1_GRAD, interp="SMOOTHSTEP")
    col = g.mix(S1_PEARL, S1_PEACH, t)
    col = g.scale(col, g.maprange(y, 0.0, S1_Z1, 0.80 * S1_LEVEL, 1.05 * S1_LEVEL))
    pre = g.value("Pre", [(0, 0.92), (50, 0.92), (56, 1.0)], interp="BEZIER")
    rr = g.math("SQRT", g.add(g.mul(g.sub(x, c[0]), g.sub(x, c[0])), g.mul(g.sub(y, c[1]), g.sub(y, c[1]))))
    pulse = None
    for i, (a0, f0) in enumerate(zip(S1_A, S1_STARTS)):
        rk = [(0, 0.02), (f0, 0.02), (f0 + 34, 0.02 + 0.005 * 34)]
        ak = [(0, 0.0), (math.floor(f0), 0.0)]
        for k in range(0, 46):
            ff = f0 + k
            ak.append((ff, a0 * math.exp(-k / S1_TAU)))
        ak.append((f0 + 46, 0.0))
        ri = g.value(f"R{i}", rk); ai = g.value(f"A{i}", ak)
        ring = g.gauss1(rr, ri, S1_RING_W)
        p = g.mul(ai, ring)
        pulse = p if pulse is None else g.add(pulse, p)
    warm = g.vmath("ADD", (1.0, 1.0, 1.0), g.scale(S1_WARM, pulse))
    col = g.vmath("MULTIPLY", g.scale(col, pre), warm)
    col = g.vmath("MINIMUM", col, S1_CLAMP)
    _emission_out(nt, col)
    return m


def mat_s3_lane(name, f0):
    """Shot 3 frosted light lane: pearl top -> peach foot. Holds frosted (0.80) until the pop, then clears
    top-down over 6 frames (ease-out) from f0 and flares with the shared Gain (1.25 at f247 -> 1.05)."""
    m = _newmat(name)
    nt = m.node_tree; N = nt.nodes; g = _G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    _, y, _ = g.sep(tc.outputs["Object"])
    t = g.maprange(y, 0.02, 0.16, interp="SMOOTHSTEP")
    col = g.mix(S3_SLOT_PEACH, S3_SLOT_PEARL, t)
    wk = [(0, 0.0), (f0, 0.0)]
    for k in range(1, 7):
        u = k / 6.0
        wk.append((f0 + k, 0.25 * (1 - (1 - u) ** 2)))
    wipe = g.value("Wipe", wk)
    gain = g.value("Gain", [(0, 1.0), (POP - 1, 1.0), (POP + 4, 1.20), (POP + 23, 1.05)], interp="BEZIER")
    ztop = S3_H - 0.01
    clear = g.maprange(y, g.sub(ztop, wipe), g.add(g.sub(ztop, wipe), 0.02))
    lvl = g.lerp(S3_FROST, g.mul(S3_CLEAR, gain), clear)
    _emission_out(nt, g.scale(col, lvl))
    return m


# ------------------------------------------------------------------ geometry
def _pt(r, phi_deg, z):
    a = math.radians(phi_deg)
    return (r * math.sin(a), r * math.cos(a), z)


def _orient_inward(bm):
    bm.normal_update()
    for f in bm.faces:
        c = f.calc_center_median()
        if f.normal.dot(Vector((-c.x, -c.y, 0.0))) < 0:
            f.normal_flip()


def _reed_arc(bm, r_seam, a0, a1, pitch, depth, h):
    n = max(1, round(r_seam * math.radians(a1 - a0) / pitch))
    cols = []
    for i in range(n * SEG + 1):
        u = (i % SEG) / SEG
        if i == n * SEG:
            u = 1.0
        phi = a0 + (a1 - a0) * i / (n * SEG)
        r = r_seam - depth * math.sqrt(max(0.0, 1.0 - (2 * u - 1) ** 2))
        cols.append((bm.verts.new(_pt(r, phi, 0.0)), bm.verts.new(_pt(r, phi, h))))
        if i % SEG == 0 and 0 < i < n * SEG:
            cols.append((bm.verts.new(_pt(r, phi, 0.0)), bm.verts.new(_pt(r, phi, h))))
    for k in range(len(cols) - 1):
        (b0, t0), (b1, t1) = cols[k], cols[k + 1]
        if (b0.co - b1.co).length > 1e-7:
            bm.faces.new((b0, b1, t1, t0))


def _finish(coll, name, bm, mat):
    _orient_inward(bm)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.shade_smooth()
    o = _obj(coll, name, me); o.data.materials.append(mat)
    es = o.modifiers.new("EdgeSplit", "EDGE_SPLIT"); es.split_angle = math.radians(60)
    return o


def build_reeds(coll, glass, plaster):
    bm = bmesh.new()
    for a0, a1 in (ARCS[0], ARCS[2]):
        _reed_arc(bm, R, a0, a1, PITCH, DEPTH, H)
    reeds = _finish(coll, P + "Reeds", bm, glass)
    bm = bmesh.new()
    _reed_arc(bm, R, *ARCS[1], PITCH, DEPTH, H)
    for phi in (GAP[0], ARCS[1][0], ARCS[1][1], GAP[1]):          # window reveal jambs
        rr = WIN_D / math.cos(math.radians(phi - VIEW2)) + 0.004
        v = [bm.verts.new(_pt(R, phi, 0)), bm.verts.new(_pt(rr, phi, 0)),
             bm.verts.new(_pt(rr, phi, H)), bm.verts.new(_pt(R, phi, H))]
        bm.faces.new(v)
    c = WIN_C - WIN_N * 0.001                                     # sill strip under the window
    q = [c + WIN_RIGHT * sx * (WIN_W / 2 + 0.01) + Vector((0, 0, z - WIN_C.z)) for sx, z in
         ((-1, 0.0), (1, 0.0), (1, WIN_Z0 + 0.004), (-1, WIN_Z0 + 0.004))]
    bm.faces.new([bm.verts.new(p) for p in q])
    pier = _finish(coll, P + "Pier", bm, plaster)
    return reeds, pier


def _plane(coll, name, mat, w, h, M, y0=None):
    ya, yb = (-h / 2, h / 2) if y0 is None else (y0, y0 + h)
    me = bpy.data.meshes.new(name)
    me.from_pydata([(-w / 2, ya, 0), (w / 2, ya, 0), (w / 2, yb, 0), (-w / 2, yb, 0)], [], [(0, 1, 2, 3)])
    o = _obj(coll, name, me); o.data.materials.append(mat)
    o.matrix_world = M
    return o


def _facing_matrix(centre, right, normal):
    M = Matrix((right, Vector((0, 0, 1)), normal)).transposed().to_4x4()
    M.translation = centre
    return M


def build_window(coll):
    o = _plane(coll, P + "Window", mat_window(), WIN_W, WIN_H, _facing_matrix(WIN_C, WIN_RIGHT, WIN_N))
    assert WIN_N.dot(-Vector((WIN_C.x, WIN_C.y, 0))) > 0
    emitter_vis(o)
    return o


def build_cove(coll, mat, zh):
    bm = bmesh.new()
    for a0, a1 in (ARCS[0], ARCS[2]):
        n = max(2, int((a1 - a0) / 1.5))
        prev = None
        for i in range(n + 1):
            phi = a0 + (a1 - a0) * i / n
            col = (bm.verts.new(_pt(COVE_R, phi, 0.0)), bm.verts.new(_pt(COVE_R, phi, zh)))
            if prev:
                bm.faces.new((prev[0], col[0], col[1], prev[1]))
            prev = col
    _orient_inward(bm)
    me = bpy.data.meshes.new(P + "Cove"); bm.to_mesh(me); bm.free()
    o = _obj(coll, P + "Cove", me); o.data.materials.append(mat)
    emitter_vis(o)
    return o


def mat_emit(name, color, strength):
    m = _newmat(name)
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    _emission_out(nt, color, strength)
    return m


# ------------------------------------------------------------------ shot-specific pieces
def _cam_at(sc, f):
    keep = sc.frame_current
    sc.frame_set(f)
    cam = sc.camera
    M = cam.matrix_world.copy()
    frame = [M @ v for v in cam.data.view_frame(scene=sc)]   # tr, br, bl, tl
    sc.frame_set(keep)
    return M, frame


def _frame_ray(M, frame, xf, yf):
    tr, br, bl, tl = frame
    p = tl + (tr - tl) * xf + (bl - tl) * yf
    return M.translation.copy(), (p - M.translation).normalized()


def _shot_start(shot):
    import lib
    return lib.SHOT_TABLE[shot][0]


def build_s1_glow(ctx, coll):
    """Shot 1: card standing S1_DIST beyond the impact point along the view bearing, facing the camera.
    The tink ripple is centred where the camera->impact ray meets the card plane."""
    from shots import s01
    sc = ctx.sc
    M, _ = _cam_at(sc, _shot_start(1))
    fwd = -(M.to_3x3() @ Vector((0, 0, 1)))
    hdir = Vector((fwd.x, fwd.y, 0)).normalized()
    cam = M.translation
    t = (cam.z - 0.13) / max(1e-4, -fwd.z)
    hit = cam + fwd * t
    c = Vector((hit.x, hit.y, 0.0)) + hdir * S1_DIST
    right = Vector((hdir.y, -hdir.x, 0.0))
    Mc = _facing_matrix(c, right, -hdir)
    keep = sc.frame_current
    sc.frame_set(s01.IMPACT_F)
    imp = ctx.can.matrix_world @ Vector((*s01.IMPACT_LOCAL, s01.LID_Z))
    sc.frame_set(keep)
    d = (imp - cam).normalized()
    n = -hdir
    tt = (c - cam).dot(n) / d.dot(n)
    loc = Mc.inverted() @ (cam + d * tt)
    o = _plane(coll, P + "S1Glow", mat_s1_glow((loc.x, loc.y)), S1_W, S1_Z1 + 0.002, Mc, y0=-0.002)
    emitter_vis(o, glossy=False, transmission=False)
    print(f"[bg_fluted_alcove] s01 ripple centre card-local ({loc.x:.3f}, {loc.y:.3f})")
    return o


def _ray_circle(o, d, r):
    dx, dy = d.x, d.y
    n = math.hypot(dx, dy); dx /= n; dy /= n
    b = o.x * dx + o.y * dy
    c = o.x * o.x + o.y * o.y - r * r
    t = -b + math.sqrt(max(0.0, b * b - c))
    return Vector((o.x + dx * t, o.y + dy * t, 0.0))


def build_s3(ctx, coll):
    """Shot 3: near reed-glass arc filling the upper half of the 85 mm frame + three clearing lanes."""
    sc = ctx.sc
    M, frame = _cam_at(sc, S3_REF_F)
    # exhale source: the arc point straight behind the tab at the pop
    keep = sc.frame_current
    sc.frame_set(POP)
    Mp = sc.camera.matrix_world.copy()
    tab = ctx.tab.matrix_world.translation.copy()
    sc.frame_set(keep)
    src = _ray_circle(Mp.translation, (tab - Mp.translation).normalized(), S3_R)
    s0 = math.atan2(src.x, src.y) * S3_R

    def exhale(g, s_arc):
        exr = g.value("ExR", [(0, 0.0), (POP, 0.0), (POP + 15, EXHALE_V * 15)])
        env = g.value("ExEnv", [(0, 0.0), (POP, 0.0), (POP + 1, 1.0), (POP + 8, 1.0), (POP + 15, 0.0)])
        dist = g.math("ABSOLUTE", g.sub(s_arc, s0))
        wave = g.gauss1(dist, exr, EXHALE_SIG)
        tcw = g.N.new("ShaderNodeTexCoord")
        wx, _, _ = g.sep(tcw.outputs["Window"])
        amp = g.lerp(EXHALE_AMP, EXHALE_CAP, g.maprange(wx, 0.36, 0.40))
        return g.add(1.0, g.mul(g.mul(wave, env), amp))

    bm = bmesh.new()
    _reed_arc(bm, S3_R, S3_ARC[0], S3_ARC[1], S3_PITCH, S3_DEPTH, S3_H)
    glass = mat_reed_glass("MAT_BG_Alcove_S3ReedGlass", S3_R - S3_DEPTH / 2,
                           peach=(0.30, 0.22, 0.175), pearl=(0.27, 0.245, 0.225), lo=0.30, hi=0.34,
                           albedo=S3_PLASTER, beads=False, z_top=0.16, exhale=exhale)
    o = _finish(coll, P + "S3Reeds", bm, glass)
    o.visible_shadow = False
    for xf, delay in S3_LANES:
        org, d = _frame_ray(M, frame, xf, 0.2)
        p = _ray_circle(org, d, S3_R - S3_DEPTH - 0.004)
        inward = (-p).normalized()
        right = Vector((inward.y, -inward.x, 0.0))
        lm = mat_s3_lane(f"MAT_BG_Alcove_S3Lane{delay}", POP + delay)
        s = _plane(coll, f"{P}S3Lane{delay}", lm, S3_LANE_W, S3_H - 0.02, _facing_matrix(p, right, inward), y0=0.01)
        emitter_vis(s)
    fwd = -(M.to_3x3() @ Vector((0, 0, 1)))
    h = Vector((fwd.x, fwd.y, 0)).normalized()
    left = Vector((-h.y, h.x, 0.0))
    tgt = _ray_circle(M.translation, fwd, S3_R) + Vector((0, 0, 0.08))
    _area(coll, "LGT_BG1_S3Rake", left * 0.30 + h * 0.10 + Vector((0, 0, 0.30)), tgt, 0.25, 0.25, S3_RAKE,
          (1.0, 0.95, 0.90), receivers=coll, glossy=False)
    return o


# ------------------------------------------------------------------ entry
def apply(ctx, shot):
    sc = ctx.sc
    keep_f = sc.frame_current
    coll = _coll("BG1")
    build_reeds(coll, mat_reed_glass("MAT_BG_Alcove_ReedGlass", R - DEPTH / 2), mat_plaster())
    build_window(coll)
    zh, strength = COVE
    build_cove(coll, mat_emit("MAT_BG_Alcove_Cove", COVE_COL, strength), zh)
    _area(coll, "LGT_BG1_Rake", (-0.62, 0.12, 0.34), (0.30, 0.78, 0.15), 0.30, 0.30, RAKE_W,
          (1.0, 0.93, 0.86), receivers=coll, glossy=False)
    if shot == 1:
        build_s1_glow(ctx, coll)
    if shot == 3:
        build_s3(ctx, coll)
    for ln in EXCLUDE.get(shot, []):
        o = bpy.data.objects.get(ln)
        if o is not None and o.type == "LIGHT":
            _exclude_from(o, coll)
    sc.frame_set(keep_f)
