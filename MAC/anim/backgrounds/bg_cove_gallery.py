"""MAC ATELIER, shots 12-13 (creative round 3): "ICE-COLD CITRUS, SEALED".

The limewash cove gallery of round 2 stays (one plaster wall 2.7 m behind the podium, joined to the glossy
floor by a quarter-cove sweep, grazed by a hidden ceiling cove light), but the plaster light reveals are
gone. In their place, two pieces of CLEAR CAST ICE close the film's cold-glass / ice motif:

  Shot 12 (packshot, giant MAC letters): SET_BG_cove_gallery_IceSill, a low sill of clear cast ice on the
       far floor lip (x -3..+3, y 2.28-2.36, z 0..0.118, joints every 0.60 m). Its top edge sits 2 mm under
       the camera's eye height, so the light-piped top edge is a razor horizon line that passes exactly
       through the letters' gaps (M notch, A, C mouth, edge strips). On beat 88 (f1598.5), while the letters
       rise through it, the line ignites outward from behind the can and races to both frame edges; two beat
       echoes (k 89, 90) run out along it, then it holds still under the tagline, its reflection lying in the
       glossy floor. One glint sweep crosses the ice face on k 94-95. The line breaks behind the can (|x| <
       0.20 m) so nothing halos the can's silhouette. The light-pipe also washes the cove just above it.
  Shot 13 (end card): the left half stays plain limewash (CALM_13). Behind the can on the right stands
       SET_BG_cove_gallery_IceSlab, one tall slab of the same ice with a citrus slice frozen inside it
       (true ray/plane parallax through the ice, tilted 25 deg, under a frost veil). On beat 98 (f1739.1) a
       single condensation drop runs down the slab with stick-slip, across the frozen slice, leaving a clear
       line through the frost: the bookend to the drop that tinks on the lid in shot 1.

The ice is PRE-LIT (no transmission rays): Fresnel(1.31) mix of an emission "body" (what light piped
through the ice looks like) and a GGX 0.03 glossy layer that picks up the real rig/letter-light glints.
All interior features (bubble trails, fracture veils, the slice) are evaluated at a refracted parallax point
inside the block, so they slide against the surface as the camera moves. Emission is never light-sampled;
the ice is invisible to diffuse/shadow rays (clear ice casts no shadow on the lit can).
"""
import math

import bmesh
import bpy
from mathutils import Euler, Vector

import lib

SHOTS = [12, 13]
P = "SET_BG_cove_gallery_"


def beat(k):
    return 361.0 + 14.0625 * k


# ---- wall geometry (m), as round 2
LIP_Y0, COVE_Y, WALL_Y = 2.20, 2.45, 2.70
LIP_Z = 0.0005
COVE_R = 0.25
WALL_TOP = 1.8
X0, X1 = -3.0, 3.0
ARC_STEPS = 10

# ---- plaster (round 2 values)
PLASTER = (0.53, 0.39, 0.29)
LIFT = 0.08
GRAD_Z = (0.0, 0.50)
GRAD_V = {12: (0.42, 0.75), 13: (0.42, 1.08)}
UP_DAMP = 0.85
GLOSSY_Z = (0.05, 0.50)
GLOSSY_KEEP = {12: (0.95, 0.24), 13: (0.95, 0.35)}   # s12: no reveal reflections now, a touch more wall
LIP_FADE = 0.16
COVE_LOC = (0.0, 2.40, 1.10)
COVE_AIM = (0.0, 2.70, 0.25)
COVE_W = {12: 20.0, 13: 30.0}
COVE_COL = (1.0, 0.86, 0.72)
CALM_13 = (0.0, 0.50, 0.0, 1.0, 0.06, 0.0)          # window_calm: x0, x1, y0, y1, soft, floor

# ---- clear cast ice (shared look)
ICE_IOR = 1.31
PAR_DEPTH = 0.05                   # parallax depth of the generic interior (bubbles, veils)
# Clear ice reads as the warm wall seen THROUGH it (a touch lighter, less saturated: pearl), defined by
# its glowing light-piped edges, cloudy cast feathers and the frost veil, not by an opaque body colour.
ICE = {
    #     foot (warm floor light piped in)  top (pearl)                 frost veil colour       frost amt
    12: dict(foot=(0.100, 0.074, 0.056), top=(0.140, 0.112, 0.092), frost=(0.170, 0.150, 0.135), famt=0.22),
    13: dict(foot=(0.190, 0.140, 0.104), top=(0.300, 0.232, 0.178), frost=(0.380, 0.330, 0.290), famt=0.24),
}
PIPE_COL = (1.0, 0.89, 0.78)
SPILL_COL = (1.0, 0.72, 0.52)

# ---- shot 12 sill
SILL_Y = (2.28, 2.36)
SILL_H = 0.118                     # camera eye at z 0.120: top face 2 mm below eye height
SILL_PITCH, SILL_GAP = 0.60, 0.02
SILL_BEVEL = 0.006
PIPE_K = 1.90
LINE_LVL = 0.55
HEAD_SIG = 0.12
HALO_K = 0.10
GLINT_K = 0.25

# ---- shot 13 slab
SLAB_X0 = -0.155                   # left edge -> screen x ~0.54 (CALM_13 soft edge ends at 0.56)
SLAB_W, SLAB_D, SLAB_H = 0.755, 0.12, 0.95
SLAB_Y = (2.24, 2.36)
SLICE_C = (0.352, 2.30, 0.205)     # world centre -> screen ~(0.89, 0.30)
SLICE_R = 0.148
SLICE_SEGS = 10
SLICE_ROT = (math.radians(-8.0), 0.0, math.radians(25.0))
SLICE_GLOW = 0.60
DROP_X = 0.322                     # lane (world x) -> screen ~0.86, across the slice right of centre
DROP_R = 0.012
TRAIL_W = 0.012                    # half-width of the cleared trail


# ------------------------------------------------------------------ small helpers (module-local)
def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _no_light_sampling(m):
    if hasattr(m, "emission_sampling"):
        m.emission_sampling = "NONE"
    else:
        m.cycles.emission_sampling = "NONE"


def _emitter_vis(o):
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    for m in o.data.materials:
        if m is not None:
            _no_light_sampling(m)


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


class _G:
    """Tiny node-graph builder for shader math."""

    def __init__(self, nt):
        self.nt = nt; self.N = nt.nodes; self.L = nt.links

    def _in(self, sock, v):
        if isinstance(v, bpy.types.NodeSocket):
            self.L.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=0.0):
        n = self.N.new("ShaderNodeMath"); n.operation = op
        self._in(n.inputs[0], a); self._in(n.inputs[1], b)
        return n.outputs[0]

    def vmath(self, op, a, b=(0, 0, 0), scale=None):
        n = self.N.new("ShaderNodeVectorMath"); n.operation = op
        self._in(n.inputs[0], a); self._in(n.inputs[1], b)
        if scale is not None:
            self._in(n.inputs["Scale"], scale)
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]

    def scale(self, vec, s):
        return self.vmath("SCALE", vec, scale=s)

    def add(self, *xs):
        out = xs[0]
        for x in xs[1:]:
            out = self.math("ADD", out, x)
        return out

    def mul(self, *xs):
        out = xs[0]
        for x in xs[1:]:
            out = self.math("MULTIPLY", out, x)
        return out

    def maprange(self, v, f0, f1, t0=0.0, t1=1.0, interp="LINEAR"):
        n = self.N.new("ShaderNodeMapRange"); n.interpolation_type = interp; n.clamp = True
        self._in(n.inputs[0], v); self._in(n.inputs[1], f0); self._in(n.inputs[2], f1)
        self._in(n.inputs[3], t0); self._in(n.inputs[4], t1)
        return n.outputs[0]

    def ss(self, v, e0, e1):
        return self.maprange(v, e0, e1, 0.0, 1.0, "SMOOTHSTEP")

    def sep(self, vec):
        n = self.N.new("ShaderNodeSeparateXYZ"); self._in(n.inputs[0], vec)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def comb(self, x, y, z):
        n = self.N.new("ShaderNodeCombineXYZ")
        self._in(n.inputs[0], x); self._in(n.inputs[1], y); self._in(n.inputs[2], z)
        return n.outputs[0]

    def mixv(self, fac, a, b):
        n = self.N.new("ShaderNodeMix"); n.data_type = "VECTOR"; n.clamp_factor = True
        self._in(n.inputs[0], fac); self._in(n.inputs[4], a); self._in(n.inputs[5], b)
        return n.outputs[1]

    def value(self, v, label=None):
        n = self.N.new("ShaderNodeValue"); n.outputs[0].default_value = v
        if label:
            n.name = n.label = label
        return n.outputs[0]


def window_calm(g, x0, x1, y0, y1, soft, floor):
    """Screen-space calm mask: 1 outside the text zone, `floor` inside (soft edge OUTSIDE the zone)."""
    tc = g.N.new("ShaderNodeTexCoord")
    x, y, _ = g.sep(tc.outputs["Window"])
    ix = g.math("MULTIPLY", g.maprange(x, x0 - soft, x0, interp="SMOOTHSTEP"),
                g.maprange(x, x1 + soft, x1, interp="SMOOTHSTEP"))
    iy = g.math("MULTIPLY", g.maprange(y, y0 - soft, y0, interp="SMOOTHSTEP"),
                g.maprange(y, y1 + soft, y1, interp="SMOOTHSTEP"))
    return g.maprange(g.math("MULTIPLY", ix, iy), 0.0, 1.0, 1.0, floor)


def _newmat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    return m


def _smooth_box(g, v, a, b, e):
    return g.math("MULTIPLY", g.maprange(v, a - e, a + e, 0.0, 1.0, "SMOOTHSTEP"),
                  g.maprange(v, b - e, b + e, 1.0, 0.0, "SMOOTHSTEP"))


def _gauss(g, v, c, sig):
    a = g.math("DIVIDE", g.math("SUBTRACT", v, c), sig)
    return g.math("EXPONENT", g.math("MULTIPLY", g.math("MULTIPLY", a, a), -1.0))


def _key(sock, keys):
    """Keyframe a Value-node output on GLOBAL frames. keys: (frame, value[, interp of the segment after])."""
    path = sock.path_from_id("default_value")
    for k in keys:
        sock.default_value = k[1]
        sock.keyframe_insert("default_value", frame=k[0])
    ad = sock.id_data.animation_data
    for fc in lib._fcurves(ad.action):
        if fc.data_path != path:
            continue
        kps = sorted(fc.keyframe_points, key=lambda kp: kp.co[0])
        for kp, k in zip(kps, sorted(keys, key=lambda kk: kk[0])):
            kp.interpolation = k[2] if len(k) > 2 else "LINEAR"
            if kp.interpolation == "BEZIER":
                kp.handle_left_type = kp.handle_right_type = "AUTO_CLAMPED"
        fc.update()


# ------------------------------------------------------------------ shot 12: horizon line level
# Lvl(x) = LineA*0.55*gate*(|x| < Front, soft 0.05) + sum_h A_h*exp(-((|x|-F_h)/0.12)^2)*gate
B88, B89, B90 = beat(88), beat(89), beat(90)
SPEED = 0.10                        # m / frame
LVL_KEYS = {
    "Front": ((B88 - 1, 0.20, "CONSTANT"), (B88, 0.20), (B88 + 32, 3.40, "CONSTANT")),
    "LineA": ((B88 - 0.5, 0.0), (B88 + 1.0, 1.0, "CONSTANT")),
    "A0": ((B88 - 0.5, 0.0), (B88 + 0.5, 0.45, "BEZIER"), (B88 + 9, 0.20, "BEZIER"), (B88 + 18, 0.0, "CONSTANT")),
    "E1F": ((B89 - 1, 0.20, "CONSTANT"), (B89, 0.20), (B89 + 32, 3.40, "CONSTANT")),
    "E1A": ((B89 - 0.5, 0.0), (B89 + 0.5, 0.18, "BEZIER"), (B89 + 12, 0.0, "CONSTANT")),
    "E2F": ((B90 - 1, 0.20, "CONSTANT"), (B90, 0.20), (B90 + 32, 3.40, "CONSTANT")),
    "E2A": ((B90 - 0.5, 0.0), (B90 + 0.5, 0.11, "BEZIER"), (B90 + 12, 0.0, "CONSTANT")),
}
SWEEP_KEYS = {
    "Sweep": ((1683, -0.95), (1697, 0.95, "CONSTANT")),
    "GlintA": ((1682, 0.0), (1684, 1.0), (1696, 1.0), (1698, 0.0, "CONSTANT")),
}


def _lvl(g, ax):
    """Returns (Lvl socket, {name: value socket}) for |x| = ax."""
    v = {k: g.value(0.0, "BG7_" + k) for k in LVL_KEYS}
    gate = g.ss(ax, 0.20, 0.25)                       # zero behind the can: the line breaks there
    line = g.mul(v["LineA"], LINE_LVL, gate,
                 g.maprange(ax, g.math("SUBTRACT", v["Front"], 0.05), v["Front"], 1.0, 0.0, "SMOOTHSTEP"))
    heads = g.add(g.mul(v["A0"], _gauss(g, ax, v["Front"], HEAD_SIG)),
                  g.mul(v["E1A"], _gauss(g, ax, v["E1F"], HEAD_SIG)),
                  g.mul(v["E2A"], _gauss(g, ax, v["E2F"], HEAD_SIG)))
    heads = g.mul(heads, g.ss(ax, 0.15, 0.25))
    return g.add(line, heads), v


def _key_all(socks, table):
    for k, s in socks.items():
        _key(s, table[k])


# ------------------------------------------------------------------ plaster
def mat_plaster(shot, name="MAT_BG_CoveGallery_Plaster"):
    """Warm limewash (round 2) without the portal reveals. Shot 12: the sill's light-pipe washes the cove
    just above the horizon line (zero-noise shader emission, same Lvl(x) as the line)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.90
    b.inputs["Specular IOR Level"].default_value = 0.25
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4.0
    nz.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mott = g.maprange(nz.outputs["Fac"], 0.0, 1.0, 0.95, 1.03)
    ox, oy, oz = g.sep(tc.outputs["Object"])
    gv = GRAD_V[shot]
    tone = g.maprange(oz, GRAD_Z[0], GRAD_Z[1], gv[0], gv[1])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    _, _, nzc = g.sep(geo.outputs["Normal"])
    tone = g.math("MULTIPLY", tone, g.maprange(nzc, 0.0, 1.0, 1.0, UP_DAMP))
    base = g.scale(PLASTER, g.math("MULTIPLY", mott, tone))
    nt.links.new(base, b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.03
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    em = g.scale(base, LIFT)
    socks = {}
    if shot == 12:
        lvl, socks = _lvl(g, g.math("ABSOLUTE", ox))
        # light from the pipe on the cove right behind/above the sill: soft gaussian above the line
        halo = g.mul(lvl, _gauss(g, oz, SILL_H + 0.02, 0.07), g.ss(oy, SILL_Y[1] + 0.03, SILL_Y[1] + 0.10), HALO_K)
        em = g.vmath("ADD", em, g.scale(SPILL_COL, halo))
    nt.links.new(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    out = nt.nodes["Material Output"]
    lp = nt.nodes.new("ShaderNodeLightPath")
    gk = GLOSSY_KEEP[shot]
    keep = g.maprange(oz, GLOSSY_Z[0], GLOSSY_Z[1], gk[0], gk[1])
    fac = g.math("MULTIPLY", lp.outputs["Is Glossy Ray"], g.math("SUBTRACT", 1.0, keep))
    dark = nt.nodes.new("ShaderNodeEmission"); dark.inputs["Strength"].default_value = 0.0
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(dark.outputs[0], mx.inputs[2])
    a = g.maprange(oy, LIP_Y0, LIP_Y0 + LIP_FADE, 0.0, 1.0, "SMOOTHSTEP")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx2 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a, mx2.inputs["Fac"]); nt.links.new(tr.outputs[0], mx2.inputs[1]); nt.links.new(mx.outputs[0], mx2.inputs[2])
    nt.links.new(mx2.outputs[0], out.inputs["Surface"])
    _no_light_sampling(m)
    return m, socks


# ------------------------------------------------------------------ clear cast ice
def mat_ice(shot, name, loc, height, t_frames):
    """Pre-lit clear cast ice. Object at `loc`, unrotated, unit scale (object space == world - loc).
    Returns (material, {name: keyable value socket})."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    for n in list(nt.nodes):
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            nt.nodes.remove(n)
    socks = {}
    tc = nt.nodes.new("ShaderNodeTexCoord")
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    Pobj = tc.outputs["Object"]
    px, py, pz = g.sep(Pobj)
    wx = g.math("ADD", px, loc[0])                       # world x
    N = geo.outputs["Normal"]
    D = g.scale(geo.outputs["Incoming"], -1.0)           # view ray direction (camera -> surface)
    dn = g.vmath("DOT_PRODUCT", D, N)                    # < 0 on faces seen from the front
    Dt = g.vmath("SUBTRACT", D, g.scale(N, dn))
    Dr = g.vmath("ADD", g.scale(Dt, 1.0 / ICE_IOR), g.scale(N, dn))      # refracted into the ice
    adn = g.math("MAXIMUM", g.math("ABSOLUTE", dn), 0.2)
    Pin = g.vmath("ADD", Pobj, g.scale(Dr, g.math("DIVIDE", PAR_DEPTH, adn)))
    _, ny, nzn = g.sep(N)
    front = g.ss(g.math("MULTIPLY", ny, -1.0), 0.5, 0.8)

    # ---- body: light piped through the block, warm at the foot, pearl toward the top
    hz = g.maprange(pz, 0.0, height if shot == 12 else 0.55, 0.0, 1.0, "SMOOTHSTEP")
    IC = ICE[shot]
    body = g.mixv(hz, IC["foot"], IC["top"])
    # interior, evaluated at the parallax point
    t = g.value(0.0, "BG7_IceTime")                      # metres of bubble drift (5 mm/s)
    _key(t, ((t_frames[0], 0.0, "LINEAR"), (t_frames[1], 0.005 * (t_frames[1] - t_frames[0]) / 30.0, "LINEAR")))
    ix, iy, iz = g.sep(Pin)
    wave = nt.nodes.new("ShaderNodeTexWave"); wave.wave_type = "BANDS"; wave.bands_direction = "DIAGONAL"
    wave.inputs["Scale"].default_value = 2.0; wave.inputs["Distortion"].default_value = 8.0
    wave.inputs["Detail"].default_value = 2.0
    nt.links.new(Pin, wave.inputs["Vector"])
    veil = g.mul(_smooth_box(g, wave.outputs["Factor"], 0.58, 0.82, 0.08), 0.09)
    vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.inputs["Scale"].default_value = 1.0
    nt.links.new(g.comb(g.math("MULTIPLY", ix, 160.0), g.math("MULTIPLY", iy, 160.0),
                        g.math("MULTIPLY", g.math("SUBTRACT", iz, t), 55.0)), vor.inputs["Vector"])
    cols = nt.nodes.new("ShaderNodeTexNoise"); cols.inputs["Scale"].default_value = 1.0
    cols.inputs["Detail"].default_value = 1.0
    nt.links.new(g.comb(g.math("MULTIPLY", ix, 6.0), 0.0, 0.0), cols.inputs["Vector"])
    bub = g.mul(g.maprange(vor.outputs["Distance"], 0.05, 0.02, 0.0, 1.0), g.ss(cols.outputs["Fac"], 0.55, 0.62), 0.08)
    # thickness: a clear block looks a touch deeper in its core than toward its faces
    # cast clear ice freezes directionally: soft vertical cloudy feathers (survive the background blur)
    fe = nt.nodes.new("ShaderNodeTexNoise"); fe.inputs["Scale"].default_value = 1.0
    fe.inputs["Detail"].default_value = 3.0; fe.inputs["Roughness"].default_value = 0.55
    nt.links.new(g.comb(g.math("MULTIPLY", ix, 9.0), g.math("MULTIPLY", iy, 9.0), g.math("MULTIPLY", iz, 1.4)),
                 fe.inputs["Vector"])
    feather = g.maprange(fe.outputs["Fac"], 0.35, 0.70, -0.06, 0.13, "SMOOTHSTEP")
    lift = g.add(1.0, veil, bub, feather)
    interior = g.scale(body, lift)
    trail = None
    if shot == 13:
        interior, trail, extra = _slab_interior(g, nt, interior, Pobj, Dr, px, pz, socks)
    # ---- frost veil on the surface (cleared along the drop's trail)
    fr = nt.nodes.new("ShaderNodeTexNoise"); fr.inputs["Scale"].default_value = 70.0
    fr.inputs["Detail"].default_value = 3.0
    nt.links.new(Pobj, fr.inputs["Vector"])
    famt = g.mul(g.maprange(fr.outputs["Fac"], 0.30, 0.70, 0.55, 1.0), IC["famt"])
    if trail is not None:
        famt = g.mul(famt, g.math("SUBTRACT", 1.0, trail))
    col = g.mixv(famt, interior, IC["frost"])
    if shot == 13:
        col = g.vmath("ADD", col, extra)
        # left edge: an unlit 2 cm bevel (TIR makes a clear edge read deeper) with only a faint glint
        ex = g.math("SUBTRACT", px, -SLAB_W / 2)
        col = g.scale(col, g.maprange(ex, 0.0, 0.025, 0.86, 1.0, "SMOOTHSTEP"))
        col = g.vmath("ADD", col, g.scale((1.0, 0.95, 0.90), g.mul(_gauss(g, ex, 0.004, 0.003), 0.10)))
        # a soft vertical softbox reflection in the face (slides with the view), right of the slice
        ix_, _, _ = g.sep(geo.outputs["Incoming"])
        bx = g.math("ADD", wx, g.mul(ix_, 1.2))
        col = g.scale(col, g.add(1.0, g.mul(_gauss(g, bx, 0.62, 0.05), 0.07)))
        # warm foot: light from the floor up-light strip piped into the base of the block
        col = g.vmath("ADD", col, g.scale((1.0, 0.70, 0.48), g.mul(g.maprange(pz, 0.0, 0.06, 0.07, 0.0, "SMOOTHSTEP"), 1.0)))
        op = g.value(1.0, "BG7_Open"); socks["Open"] = op
        col = g.scale(col, op)
    em_body = nt.nodes.new("ShaderNodeEmission"); em_body.inputs["Strength"].default_value = 1.0
    nt.links.new(col, em_body.inputs["Color"])
    gl = nt.nodes.new("ShaderNodeBsdfGlossy"); gl.distribution = "GGX"
    gl.inputs["Roughness"].default_value = 0.03
    fres = nt.nodes.new("ShaderNodeFresnel"); fres.inputs["IOR"].default_value = ICE_IOR
    mxf = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fres.outputs[0], mxf.inputs["Fac"]); nt.links.new(em_body.outputs[0], mxf.inputs[1])
    nt.links.new(gl.outputs[0], mxf.inputs[2])
    surf = mxf.outputs[0]

    if shot == 12:
        # ---- light-pipe: top face, front-top bevel and a 1 cm band of the front face below the edge
        pipe = g.ss(pz, height - 0.013, height - 0.005)
        lvl, lv = _lvl(g, g.math("ABSOLUTE", wx))
        socks.update(lv)
        pv = nt.nodes.new("ShaderNodeTexNoise"); pv.inputs["Scale"].default_value = 1.0
        pv.inputs["Detail"].default_value = 2.0
        nt.links.new(g.comb(g.mul(wx, 3.0), 0.0, 0.0), pv.inputs["Vector"])
        pipe = g.add(pipe, g.mul(g.maprange(pz, 0.0, 0.006, 1.0, 0.0, "SMOOTHSTEP"), 0.18))   # foot edge
        ps = g.mul(pipe, lvl, PIPE_K, g.maprange(pv.outputs["Fac"], 0.3, 0.7, 0.86, 1.08))
        sw = {k: g.value(0.0, "BG7_" + k) for k in SWEEP_KEYS}
        socks.update(sw)
        glint = g.mul(_gauss(g, wx, sw["Sweep"], 0.03), sw["GlintA"], front, GLINT_K)
        em2 = nt.nodes.new("ShaderNodeEmission"); em2.inputs["Strength"].default_value = 1.0
        nt.links.new(g.vmath("ADD", g.scale(PIPE_COL, ps), g.scale((1.0, 0.96, 0.92), glint)), em2.inputs["Color"])
        ad = nt.nodes.new("ShaderNodeAddShader")
        nt.links.new(surf, ad.inputs[0]); nt.links.new(em2.outputs[0], ad.inputs[1])
        surf = ad.outputs[0]

    # ---- reflections: the floor sees the ice slightly fainter (the tagline zone stays calm)
    lp = nt.nodes.new("ShaderNodeLightPath")
    keep = 0.55
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(g.mul(lp.outputs["Is Glossy Ray"], 1.0 - keep), mx.inputs["Fac"])
    nt.links.new(surf, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    _no_light_sampling(m)
    return m, socks


def _slab_interior(g, nt, interior, Pobj, Dr, px, pz, socks):
    """Shot 13: the frozen citrus slice (true ray/plane intersection through the refracted ray), the
    running drop and its cleared trail. Returns (interior colour, trail mask, additive surface colour)."""
    loc = _slab_loc()
    C = Vector(SLICE_C) - loc
    R = Euler(SLICE_ROT, "XYZ").to_matrix()
    U, V, Nn = R @ Vector((1, 0, 0)), R @ Vector((0, 0, 1)), R @ Vector((0, -1, 0))
    # t = dot(C - P, n) / dot(Dr, n)
    num = g.vmath("DOT_PRODUCT", g.vmath("SUBTRACT", tuple(C), Pobj), tuple(Nn))
    den = g.vmath("DOT_PRODUCT", Dr, tuple(Nn))
    den = g.math("MINIMUM", den, -0.2)                   # Dr runs into the ice, n faces the camera
    tt = g.math("DIVIDE", num, den)
    Ps = g.vmath("ADD", Pobj, g.scale(Dr, tt))
    q = g.vmath("SUBTRACT", Ps, tuple(C))
    u = g.math("DIVIDE", g.vmath("DOT_PRODUCT", q, tuple(U)), SLICE_R)
    v = g.math("DIVIDE", g.vmath("DOT_PRODUCT", q, tuple(V)), SLICE_R)
    r = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", u, u), g.math("MULTIPLY", v, v)))
    ang = g.math("ARCTAN2", v, u)
    seg = g.math("FRACT", g.math("MULTIPLY", g.math("ADD", ang, math.pi), SLICE_SEGS / (2.0 * math.pi)))
    dseg = g.math("MINIMUM", seg, g.math("SUBTRACT", 1.0, seg))
    dm = g.mul(dseg, r, 2.0 * math.pi * SLICE_R / SLICE_SEGS)                 # metres to the nearest membrane
    memb = g.maprange(dm, 0.0028, 0.0065, 1.0, 0.0, "SMOOTHSTEP")
    hub = g.maprange(r, 0.06, 0.12, 1.0, 0.0, "SMOOTHSTEP")
    # vesicles: radial teardrop cells
    vv = nt.nodes.new("ShaderNodeTexVoronoi"); vv.inputs["Scale"].default_value = 1.0
    nt.links.new(g.comb(g.mul(r, 22.0), g.mul(seg, 6.0), 0.0), vv.inputs["Vector"])
    ves = g.maprange(vv.outputs["Distance"], 0.0, 0.6, 1.06, 0.86)
    flesh = g.scale((1.0, 0.54, 0.30), ves)
    pearl = (0.96, 0.86, 0.74)
    rind = (0.92, 0.46, 0.24)
    sc = g.mixv(g.math("MAXIMUM", memb, hub), flesh, pearl)
    sc = g.mixv(g.ss(r, 0.85, 0.87), sc, pearl)                         # pith ring 0.86-0.93
    sc = g.mixv(g.ss(r, 0.92, 0.94), sc, rind)                          # rind 0.93-1.0
    sc = g.scale(sc, g.maprange(r, 0.94, 1.0, 1.0, 0.75))               # rind edge a touch deeper
    disk = g.maprange(r, 0.985, 1.01, 0.88, 0.0, "SMOOTHSTEP")
    breath = g.value(0.0, "BG7_SliceBreath"); socks["SliceBreath"] = breath
    # ---- the drop and its trail (on the surface)
    dz = g.value(0.60, "BG7_DropZ"); socks["DropZ"] = dz
    ha = g.value(0.0, "BG7_HeadA"); socks["HeadA"] = ha
    ta = g.value(0.0, "BG7_TrailA"); socks["TrailA"] = ta
    lane = DROP_X - loc.x
    mx_ = g.math("SUBTRACT", g.math("SUBTRACT", px, lane), g.mul(g.math("SINE", g.mul(pz, 47.0)), 0.0025))
    above = g.ss(pz, g.math("ADD", dz, 0.004), g.math("ADD", dz, 0.016))
    trail = g.mul(g.maprange(g.math("ABSOLUTE", mx_), TRAIL_W * 0.55, TRAIL_W, 1.0, 0.0, "SMOOTHSTEP"), above, ta)
    glow = g.mul(SLICE_GLOW, g.add(1.0, breath), g.add(1.0, g.mul(trail, 0.15)))
    sl = g.scale(sc, glow)
    # frozen INSIDE the block: the part of the slice deeper in the ice is hazier (ray length through the
    # ice to the slice plane), and trapped air leaves a faint whitish halo around the rind
    haze = g.maprange(tt, 0.0, 0.12, 0.06, 0.40)
    sl = g.mixv(haze, sl, interior)
    interior = g.scale(interior, g.add(1.0, g.mul(_gauss(g, r, 1.07, 0.09), 0.10)))                                     # seen through 5 cm of ice
    interior = g.scale(interior, g.add(1.0, g.mul(trail, -0.12)))       # the clear line sees deeper ice
    interior = g.mixv(disk, interior, sl)
    # drop head: a small water lens (bright cap highlight, deeper rim)
    hx = g.math("SUBTRACT", px, lane); hz_ = g.math("SUBTRACT", pz, dz)
    hd = g.math("DIVIDE", g.math("SQRT", g.add(g.mul(hx, hx), g.mul(hz_, hz_))), DROP_R)
    head = g.mul(g.maprange(hd, 0.8, 1.0, 1.0, 0.0, "SMOOTHSTEP"), ha)
    rim = g.mul(_gauss(g, hd, 0.85, 0.12), ha)
    hl = g.mul(_gauss(g, g.math("SQRT", g.add(g.mul(g.math("ADD", hx, 0.004), g.math("ADD", hx, 0.004)),
                                             g.mul(g.math("SUBTRACT", hz_, 0.005), g.math("SUBTRACT", hz_, 0.005)))),
                      0.0, 0.0035), ha)
    interior = g.scale(interior, g.add(1.0, g.mul(head, 0.40), g.mul(rim, -0.20)))
    extra = g.scale((1.0, 0.96, 0.92), g.mul(hl, 2.5))
    return interior, trail, extra


# ------------------------------------------------------------------ geometry
def _profile():
    pts = [(LIP_Y0, LIP_Z), (COVE_Y, LIP_Z)]
    for i in range(1, ARC_STEPS + 1):
        a = math.radians(-90.0 + 90.0 * i / ARC_STEPS)
        pts.append((COVE_Y + COVE_R * math.cos(a), max(LIP_Z, COVE_R + COVE_R * math.sin(a))))
    pts[-1] = (WALL_Y, COVE_R)
    pts.append((WALL_Y, 0.55)); pts.append((WALL_Y, WALL_TOP))
    return pts


def build_wall(coll, mat):
    prof = _profile()
    bm = bmesh.new()
    xs = [X0, 0.0, X1]
    rows = [[bm.verts.new((x, y, z)) for x in xs] for (y, z) in prof]
    for r in range(len(rows) - 1):
        for c in range(len(xs) - 1):
            bm.faces.new((rows[r][c], rows[r][c + 1], rows[r + 1][c + 1], rows[r + 1][c]))
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    if bm.faces[len(bm.faces) - 1].normal.y > 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(P + "WallCove")
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    me.materials.append(mat)
    o = bpy.data.objects.new(P + "WallCove", me); coll.objects.link(o)
    return o


def _boxes(coll, name, loc, boxes, mat, bevel, segs=2):
    """One mesh object at `loc` holding several axis-aligned boxes (local min/max corners), bevelled."""
    bm = bmesh.new()
    for (a, b) in boxes:
        r = bmesh.ops.create_cube(bm, size=1.0)
        for v in r["verts"]:
            v.co = Vector((a[0] if v.co.x < 0 else b[0], a[1] if v.co.y < 0 else b[1], a[2] if v.co.z < 0 else b[2]))
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o.location = loc
    bv = o.modifiers.new("bevel", "BEVEL"); bv.width = bevel; bv.segments = segs; bv.limit_method = "NONE"
    me.shade_smooth()
    try:
        o.modifiers.new("wn", "WEIGHTED_NORMAL").keep_sharp = True
    except Exception:
        pass
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
    return o


def build_sill(coll):
    loc = Vector((0.0, 0.5 * (SILL_Y[0] + SILL_Y[1]), 0.0))
    hy = 0.5 * (SILL_Y[1] - SILL_Y[0])
    s, e, _ = lib.SHOT_TABLE[12]
    mat, socks = mat_ice(12, "MAT_BG_Cove_FrozenIce", loc, SILL_H, (s, e))
    boxes = []
    edges = [-3.0] + [SILL_PITCH * (k + 0.5) for k in range(-5, 5)] + [3.0]   # joints at +-0.30, +-0.90 ...
    for a, b in zip(edges[:-1], edges[1:]):
        a2 = a + (SILL_GAP / 2 if a > -3.0 else 0.0)
        b2 = b - (SILL_GAP / 2 if b < 3.0 else 0.0)
        boxes.append(((a2, -hy, 0.0), (b2, hy, SILL_H)))
    o = _boxes(coll, P + "IceSill", loc, boxes, mat, SILL_BEVEL)
    # peach floor up-light strip behind the sill foot (what the pipe's warm foot glow comes from);
    # hidden by the sill itself except through the 2 cm joints
    sm = _newmat("MAT_BG_Cove_UpLight")
    snt = sm.node_tree
    for n in list(snt.nodes):
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            snt.nodes.remove(n)
    em = snt.nodes.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (1.0, 0.72, 0.52, 1)
    snt.links.new(em.outputs[0], snt.nodes["Material Output"].inputs["Surface"])
    on = snt.nodes.new("ShaderNodeValue"); on.name = "BG7_UpLight"
    mul = snt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 0.5
    snt.links.new(on.outputs[0], mul.inputs[0]); snt.links.new(mul.outputs[0], em.inputs["Strength"])
    _key(on.outputs[0], ((B88 - 0.5, 0.0), (B88 + 3, 1.0, "CONSTANT")))
    y0 = SILL_Y[1] + 0.012
    me = bpy.data.meshes.new(P + "UpLight")
    me.from_pydata([(-3, y0, 0.0012), (3, y0, 0.0012), (3, y0 + 0.03, 0.0012), (-3, y0 + 0.03, 0.0012)], [], [(0, 1, 2, 3)])
    me.materials.append(sm)
    so = bpy.data.objects.new(P + "UpLight", me); coll.objects.link(so)
    _emitter_vis(so)
    return o, socks


def _slab_loc():
    return Vector((SLAB_X0 + SLAB_W / 2, 0.5 * (SLAB_Y[0] + SLAB_Y[1]), 0.0))


def build_slab(coll):
    loc = _slab_loc()
    s, e, _ = lib.SHOT_TABLE[13]
    mat, socks = mat_ice(13, "MAT_BG_Cove_FrozenIce", loc, SLAB_H, (s, e))
    hx, hy = SLAB_W / 2, 0.5 * (SLAB_Y[1] - SLAB_Y[0])
    o = _boxes(coll, P + "IceSlab", loc, [((-hx, -hy, 0.0), (hx, hy, SLAB_H))], mat, 0.02, segs=3)
    # slice centre marker (for reference in the .blend)
    emp = bpy.data.objects.new("CG_SliceC", None); coll.objects.link(emp)
    emp.location = SLICE_C; emp.rotation_euler = SLICE_ROT; emp.empty_display_size = SLICE_R
    # ---- motion: one drop on beat 98, stick-slip down across the slice; a breath on the slice at k 100
    b98, b100 = beat(98), beat(100)
    _key(socks["DropZ"], ((b98 - 2.5, 0.60, "LINEAR"), (b98 - 0.1, 0.42, "BEZIER"), (1745, 0.36, "CONSTANT"),
                          (1749, 0.36, "BEZIER"), (1756, 0.24, "CONSTANT"), (1759, 0.24, "BEZIER"),
                          (1768, 0.02, "CONSTANT")))
    _key(socks["HeadA"], ((b98 - 2.6, 0.0), (b98 - 1.5, 1.0, "CONSTANT"), (1768, 1.0), (1776, 0.35, "CONSTANT")))
    _key(socks["TrailA"], ((b98 - 2.6, 0.0), (b98 - 1.5, 1.0, "CONSTANT"), (1768, 1.0), (1800, 0.70, "CONSTANT")))
    _key(socks["SliceBreath"], ((b100 - 4, 0.0, "BEZIER"), (b100 + 2, 0.03, "BEZIER"), (b100 + 14, 0.0, "CONSTANT")))
    # the end card opens on the cut (as round 2): the slab's light comes up from 0.85 to full by f1721
    _key(socks["Open"], ((s, 0.85, "BEZIER"), (1721, 1.0, "CONSTANT")))
    return o, socks


# ------------------------------------------------------------------ entry point
def apply(ctx, shot):
    coll = _coll("BG7")
    plaster, psocks = mat_plaster(shot)
    build_wall(coll, plaster)
    _area(coll, "LGT_BG7_CeilingCove", COVE_LOC, COVE_AIM, 5.0, 0.10, COVE_W[shot], COVE_COL,
          receivers=coll, glossy=False)
    if shot == 12:
        _, socks = build_sill(coll)
        _key_all({k: v for k, v in socks.items() if k in LVL_KEYS}, LVL_KEYS)
        _key_all({k: v for k, v in socks.items() if k in SWEEP_KEYS}, SWEEP_KEYS)
        _key_all(psocks, LVL_KEYS)
    else:
        build_slab(coll)
    s, _, _ = lib.SHOT_TABLE[shot]
    ctx.sc.frame_set(s)
