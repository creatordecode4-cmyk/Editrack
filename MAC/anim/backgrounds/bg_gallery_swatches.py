"""MAC ATELIER, shot 8: beat-cut gallery, one light-and-material swatch per beat.

Seven swatches, one per beat (the brief's cuts f811+28k). s08 itself has five camera set-ups; its long drip tail
(f924-989) carries swatches E, F and G, switched ON THE BEAT (f952 detach, f980 whip) like a light cue, with the
left half of the frame identical across the E->F switch (claim 2 text, f924-978). If s08 is ever re-cut to seven
set-ups (CUT_F / CUT_G), every cut simply gets the next swatch. All pieces are placed camera-relative from the cut's
own CAM_Main pose (screen rays), so a re-timed s08 keeps the design right.

  A  f810-838  PEARL REEDED GLASS  backlit reeded pearl panel 1.0 m out, two warm blades in the slivers beside the
                                   can (the old near-black reeds are gone: frame edges stay warm pearl, sRGB > 150).
  B  f839-866  PEACH + BLUSH PEARL a blush-pearl satin lacquer table top (r 2.5 m) replaces the whole floor in view
                                   (frame-wide, flat: claim-1 upper-left lifted ~+65 sRGB, std unchanged), lift grows on
                                   the far floor so the whip-out (f862-866) stays light (top ~144 sRGB, old 71); plus a
                                   champagne-peach lacquer block (glow #F7BC9E -> #FFE4CC, clear of the tab hue) 0.4 m out
                                   on the right, its left edge at screen x 0.60 (clear of the tab silhouette).
  C  f867-894  SAND                sandstone-sand plaster wall (1.7 m) + a 14 cm warm light band on the right half
                                   (window_calm keeps claim 1's upper-left plain).
  D  f895-923  TRAVERTINE          fluted travertine columns + plaster back wall, raked from screen-left (unchanged).
  E  f924-951  CITRUS CREAM        citrus-cream plaster wall 0.65 m out + a round-topped glowing niche behind the drop.
  F  f952-979  FROSTED GLASS       same wall; on the detach beat the niche gives way to a tall three-pane frosted glass
                                   screen (cool pearl-white backlight) on the right half, behind the falling drop.
  G  f980-989  BRUSHED METAL       a spun, polished-brushed champagne-metal floor disc under the can for the whip-down:
                                   rough 0.10 radial anisotropy, so the can's streaked reflection stays readable
                                   (can-column std ~21 vs 8.7 in round 1; frame mean ~192 vs 226).
Every object renders only inside its window (lib.show_between). Emitters are seen, never sampled (no noise, no
light on the can's diffuse); spill is shader emission. Masked emitters (window_calm) fade to transparent.

Measured (640x360 16 spp, MAC_BG on vs off; round 1 unless noted): can-body mean change <= 0.06 %; claim-1 upper-left
std-dev ratio 0.83-0.88 (f840/845/852, round 2), 0.42-0.92 (f868/880); claim-2 left-half ratio 0.26-0.63 (f924-975); background mean
outside the can between neighbouring set-ups A->B 38, B->C 27, C->D 25, D->E 40 sRGB; E->F right half 34 (warm -> cool).
A frame edges ~170 warm pearl. Round 2: B UL 108 -> 176 sRGB, f866 top 71 -> 144, F f965/975 delivered, G whip
streaks restored. Cost: ~2.4 s/frame at 480x270 8 spp (4.5 s for build + first frame).
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

import lib
from shots import s08

SHOTS = [8]
ID = "gallery_swatches"
P = f"SET_BG_{ID}_"
Z = Vector((0.0, 0.0, 1.0))


def _lin(hexs):
    def c(v):
        v /= 255.0
        return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4
    return tuple(c(int(hexs[i:i + 2], 16)) for i in (0, 2, 4))


# ------------------------------------------------------------------ calibrated values
PLASTER = (0.52, 0.41, 0.34)
PLASTER_LIFT = 0.10
BACK_LIFT_D = 0.12
TRAV = (0.56, 0.44, 0.35)
TRAV_PERIOD = 0.06
# A: pearl reeded glass
LB_REEDS = (0.47, 0.39, 0.34)
LB_PEARL = (0.03, 0.0, 0.02)                  # faint pearlescent rose/champagne drift across the panel
LB_BLADE = (0.34, 0.27, 0.20)
LB_BLADE_SX, LB_BLADE_W = (0.09, 0.91), 0.03
# B: peach lacquer block
B_D, B_H, B_W, B_DEPTH = 0.40, 0.08, 0.55, 0.06  # front face distance from the lens (m), height, width, depth
B_SX0, B_EDGE_BACK = 0.60, 5                     # left edge at screen x B_SX0 on frame (cut end - B_EDGE_BACK):
                                                 # the orbit slides it left during the cut, so it never enters claim 1
B_LO, B_HI = _lin("F7BC9E"), _lin("FFE4CC")     # champagne-peach glow (clear of the tab's #FAA488 hue)
B_BASE = (0.80, 0.60, 0.47)
B_EMIT = 0.22
# B: blush-pearl satin lacquer table top (the whole floor in view, whip frames included)
BF_BASE = (0.44, 0.35, 0.31)
BF_LIFT = 0.10
BF_R = 2.5
BF_FAR = 5.5                                     # lift x5.5 on the far floor (whip-out frames)
# C: sand wall + warm light band
SAND = (0.70, 0.51, 0.35)
SAND_LIFT = 0.34
BAND_COL, BAND_S = (1.0, 0.80, 0.56), 0.55
BAND_Z, BAND_H, BAND_SX0 = 0.075, 0.12, 0.50
# E/F: citrus-cream wall 0.65 m out
E_D = 0.65
CREAM = (0.66, 0.55, 0.42)
E_TONE, E_LIFT, E_GRAD = 0.85, 0.10, 0.06
ARCH_COL, ARCH_S = (1.0, 0.82, 0.56), 0.80
ARCH_W_FR, ARCH_CROWN_SY = 0.28, 0.36
ARCH_SPILL = 0.06
# F: frosted glass screen
F_COL, F_S = (1.0, 0.95, 0.90), 1.05
F_SX0, F_SX1, F_PANES, F_MULL = 0.55, 1.10, 3, 0.012
F_SPILL = 0.05
# G: spun brushed champagne metal disc
G_R, G_COL = 0.55, (0.82, 0.70, 0.56)
G_ROUGH, G_LIFT = 0.10, 0.05
# D rake
RAKE_W, RAKE_COL, RAKE_SIZE = 7.0, (1.0, 0.91, 0.82), 0.3
FLUTES, FLUTE_DEPTH, COL_H = 12, 0.010, 0.8
# window_calm (x0, x1, y0, y1, soft, floor) in screen (Window) coords, y up
CALM_B = (0.0, 0.45, 0.50, 1.0, 0.08, 0.0)
CALM_C = (0.0, 0.45, 0.50, 1.0, 0.12, 0.0)
CALM_E = (0.0, 0.50, 0.0, 1.0, 0.10, 0.0)

REF = {"A": (0.049, 0.774), "C": (0.520, 1.220), "D": (-0.016, 0.975)}


# ------------------------------------------------------------------ small helpers (module-local)
def _coll(name, parent=None):
    c = bpy.data.collections.new(name)
    (parent or bpy.context.scene.collection).children.link(c)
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


def _emitter_vis(o, shadow=False):
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
    o.visible_diffuse = False; o.visible_shadow = shadow; o.visible_volume_scatter = False
    for m in o.data.materials:
        if m is not None:
            _no_light_sampling(m)


def _light(coll, name, kind, loc, target, energy, color, receivers=None, glossy=True, **kw):
    ld = bpy.data.lights.new(name, kind)
    ld.energy = energy; ld.color = color
    for k, v in kw.items():
        setattr(ld, k, v)
    o = bpy.data.objects.new(name, ld); coll.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False; o.visible_glossy = glossy
    if receivers is not None:
        o.light_linking.receiver_collection = receivers
    return o


def cam_basis(ctx, f):
    """(pos, F_h, R_h) of CAM_Main at frame f (read after frame_set: TRACK_TO constraints)."""
    sc = ctx.sc
    keep = sc.frame_current
    sc.frame_set(f)
    M = ctx.cam.matrix_world.copy()
    sc.frame_set(keep)
    pos = M.translation.copy()
    fwd = -M.col[2].xyz
    fh = Vector((fwd.x, fwd.y, 0.0)).normalized()
    rh = fh.cross(Z).normalized()
    return pos, fh, rh


def screen_ray(ctx, f, sx, sy):
    """(origin, dir) of the CAM_Main ray through screen point (sx, sy) (0..1, y up) at frame f."""
    sc = ctx.sc
    keep = sc.frame_current
    sc.frame_set(f)
    M = ctx.cam.matrix_world.copy()
    tr, br, bl, tl = ctx.cam.data.view_frame(scene=sc)
    sc.frame_set(keep)
    p = bl + (br - bl) * sx + (tl - bl) * sy
    return M.translation.copy(), (M.to_3x3() @ p).normalized()


def to_screen(ctx, f, w):
    """World point -> (sx, sy) on CAM_Main at frame f."""
    from bpy_extras.object_utils import world_to_camera_view
    sc = ctx.sc
    keep = sc.frame_current
    sc.frame_set(f)
    v = world_to_camera_view(sc, ctx.cam, Vector(w))
    sc.frame_set(keep)
    return v.x, v.y


def hit_plane(o, d, p0, n):
    t = (p0 - o).dot(n) / d.dot(n)
    return o + d * t


def _frame(centre_xy, fh, rh, z0=0.0, depth=0.0):
    """Object matrix: local X = right_h, Y = away from the lens (F_h), Z = world up. Metres."""
    M = Matrix((rh, fh, Z)).transposed().to_4x4()
    M.translation = Vector((centre_xy[0], centre_xy[1], z0)) + fh * depth
    return M


def _quad_mesh(name, x0, x1, z0, z1, y=0.0, mat=None):
    """Vertical quad in local XZ, normal toward the camera (-Y)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x0, y, z0), (x0, y, z1), (x1, y, z1), (x1, y, z0)], [], [(0, 1, 2, 3)])
    if mat:
        me.materials.append(mat)
    _fix_quad_normal(me)
    return me


def _fix_quad_normal(me):
    me.update()
    if me.polygons[0].normal.y > 0:
        me.flip_normals()


def _card(coll, name, w, h, centre_xy, fh, rh, mat, z0=0.0):
    o = _obj(coll, name, _quad_mesh(name, -w / 2, w / 2, 0.0, h, mat=mat))
    o.matrix_world = _frame(centre_xy, fh, rh, z0)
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

    def math(self, op, a, b=0.0, clamp=False):
        n = self.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        self._in(n.inputs[0], a); self._in(n.inputs[1], b)
        return n.outputs[0]

    def vmath(self, op, a, b=(0, 0, 0), scale=None):
        n = self.N.new("ShaderNodeVectorMath"); n.operation = op
        self._in(n.inputs[0], a); self._in(n.inputs[1], b)
        if scale is not None:
            self._in(n.inputs["Scale"], scale)
        return n.outputs["Value"] if op in ("LENGTH", "DOT_PRODUCT") else n.outputs["Vector"]

    def scale(self, vec, s):
        return self.vmath("SCALE", vec, scale=s)

    def mixcol(self, fac, a, b):
        n = self.N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.clamp_factor = True
        self._in(n.inputs[0], fac); self._in(n.inputs[6], (*a, 1) if not isinstance(a, bpy.types.NodeSocket) else a)
        self._in(n.inputs[7], (*b, 1) if not isinstance(b, bpy.types.NodeSocket) else b)
        return n.outputs[2]

    def maprange(self, v, f0, f1, t0=0.0, t1=1.0, interp="LINEAR"):
        n = self.N.new("ShaderNodeMapRange"); n.interpolation_type = interp; n.clamp = True
        self._in(n.inputs[0], v); self._in(n.inputs[1], f0); self._in(n.inputs[2], f1)
        self._in(n.inputs[3], t0); self._in(n.inputs[4], t1)
        return n.outputs[0]

    def sep(self, v):
        n = self.N.new("ShaderNodeSeparateXYZ"); self._in(n.inputs[0], v)
        return n.outputs["X"], n.outputs["Y"], n.outputs["Z"]

    def obj(self):
        return self.N.new("ShaderNodeTexCoord").outputs["Object"]

    def noise(self, vec, scale, detail=2.0):
        n = self.N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = scale
        n.inputs["Detail"].default_value = detail
        self._in(n.inputs["Vector"], vec)
        return n.outputs["Fac"]

    def gauss1(self, x, c, s):
        a = self.math("DIVIDE", self.math("SUBTRACT", x, c), s)
        return self.math("EXPONENT", self.math("MULTIPLY", self.math("MULTIPLY", a, a), -1.0))

    def box1(self, x, x0, x1, soft):
        """Soft 0..1 window [x0, x1] with smoothstep edges of width soft."""
        return self.math("MULTIPLY", self.maprange(x, x0 - soft, x0 + soft, interp="SMOOTHSTEP"),
                         self.maprange(x, x1 + soft, x1 - soft, interp="SMOOTHSTEP"))


def window_calm(g, x0, x1, y0, y1, soft, floor):
    """Screen-space calm mask: 1 outside the text zone, `floor` inside (soft edge OUTSIDE the zone).
    Multiply ONLY light/detail terms by it. Exact for camera rays; approximate in reflections."""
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


def _emission_out(nt, col, fade=None, additive=False):
    """Emission-only surface. fade (socket): 1 = emitter, 0 = transparent (the wall behind shows).
    additive: transparent + emission (a halo / spill laid over whatever is behind)."""
    N = nt.nodes
    for n in list(N):
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            N.remove(n)
    e = N.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = 1.0
    if isinstance(col, bpy.types.NodeSocket):
        nt.links.new(col, e.inputs["Color"])
    else:
        e.inputs["Color"].default_value = (*col, 1)
    out = [n for n in N if n.bl_idname == "ShaderNodeOutputMaterial"][0]
    sh = e.outputs[0]
    if additive:
        tr = N.new("ShaderNodeBsdfTransparent")
        ad = N.new("ShaderNodeAddShader")
        nt.links.new(tr.outputs[0], ad.inputs[0]); nt.links.new(sh, ad.inputs[1])
        sh = ad.outputs[0]
    elif fade is not None:
        tr = N.new("ShaderNodeBsdfTransparent")
        mx = N.new("ShaderNodeMixShader")
        nt.links.new(fade, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(sh, mx.inputs[2])
        sh = mx.outputs[0]
    nt.links.new(sh, out.inputs["Surface"])


# ------------------------------------------------------------------ materials
def mat_plaster(name, spill=None, lift=PLASTER_LIFT, grad=0.0, tone=1.0, base_col=PLASTER, mottle=(0.95, 1.04)):
    """Warm limewash plaster: Base * soft mottling, rough 0.85, spec 0.30, limewash lift as emission.
    spill(g, ox, oz) -> RGB socket added to the emission (shader spill, zero noise)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Specular IOR Level"].default_value = 0.30
    o = g.obj()
    nz = g.noise(o, 2.2, 3.0)
    base = g.scale(tuple(c * tone for c in base_col), g.maprange(nz, 0.3, 0.7, *mottle))
    g.L.new(base, b.inputs["Base Color"])
    gr = g.noise(o, 40.0, 6.0)
    bump = g.N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.002
    g.L.new(gr, bump.inputs["Height"]); g.L.new(bump.outputs["Normal"], b.inputs["Normal"])
    if grad:
        _, _, gz = g.sep(o)
        em = g.scale(base, g.math("MULTIPLY", lift, g.maprange(gz, 0.0, 0.3, 1.0 - grad / 2, 1.0 + grad / 2)))
    else:
        em = g.scale(base, lift)
    if spill is not None:
        ox, _, oz = g.sep(o)
        em = g.vmath("ADD", em, spill(g, ox, oz))
    g.L.new(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def mat_travertine(name):
    """Honed travertine: noise-wobbled horizontal strata (period TRAV_PERIOD), bedding veins, low sheen."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.50
    b.inputs["Specular IOR Level"].default_value = 0.40
    o = g.obj()
    _, _, oz = g.sep(o)
    nz = g.noise(o, 6.0, 2.0)
    ph = g.math("ADD", g.math("MULTIPLY", oz, 2 * math.pi / TRAV_PERIOD), g.math("MULTIPLY", nz, 5.0))
    cs = g.math("COSINE", ph)
    mpv = g.N.new("ShaderNodeMapping"); mpv.inputs["Scale"].default_value = (1.0, 1.0, 14.0)
    g.L.new(o, mpv.inputs["Vector"])
    nzv = g.noise(mpv.outputs["Vector"], 3.0, 3.0)
    v = g.math("ADD", g.math("MULTIPLY", cs, 0.35), g.math("MULTIPLY", g.math("SUBTRACT", nzv, 0.5), 3.0))
    k = g.maprange(v, -1.0, 1.0, 0.93, 1.04)
    k = g.math("MULTIPLY", k, g.maprange(g.noise(o, 30.0, 4.0), 0.3, 0.7, 0.97, 1.03))
    base = g.scale(TRAV, k)
    g.L.new(base, b.inputs["Base Color"])
    g.L.new(g.scale(base, 0.08), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def mat_lightbox(name, xl, xr):
    """A: backlit pearl reeded glass, two soft warm blades at local x = xl, xr (Object coords, x across, z up)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    x, _, z = g.sep(g.obj())
    reeds = g.math("ADD", 0.93, g.math("MULTIPLY", g.math("COSINE", g.math("MULTIPLY", x, 2 * math.pi / 0.03)), 0.07))
    pearl = g.scale(LB_PEARL, g.math("SINE", g.math("MULTIPLY", x, 4.0)))
    field = g.vmath("ADD", g.scale(LB_REEDS, g.math("MULTIPLY", reeds, g.maprange(z, 0.0, 0.5, 0.92, 1.04))), pearl)
    blades = g.math("ADD", g.gauss1(x, xl, LB_BLADE_W), g.gauss1(x, xr, LB_BLADE_W))
    blades = g.math("MULTIPLY", blades, g.maprange(z, 0.0, 0.6, 0.7, 1.0))
    col = g.vmath("ADD", field, g.scale(LB_BLADE, blades))
    col = g.vmath("MINIMUM", col, (0.9, 0.9, 0.9))
    _emission_out(nt, col)
    _no_light_sampling(m)
    return m


def mat_lacquer(name, h):
    """B: peach lacquer: glossy coated peach body with a soft inner glow #FAA488 (base) -> #FFDCBA (top)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*B_BASE, 1)
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Coat Weight"].default_value = 1.0
    b.inputs["Coat Roughness"].default_value = 0.04
    o = g.obj()
    _, _, oz = g.sep(o)
    t = g.maprange(oz, 0.0, h, 0.0, 1.0, interp="SMOOTHSTEP")
    col = g.mixcol(t, B_LO, B_HI)
    k = g.math("MULTIPLY", B_EMIT, g.maprange(g.noise(o, 8.0, 2.0), 0.3, 0.7, 0.96, 1.04))
    k = g.math("MULTIPLY", k, window_calm(g, *CALM_B))
    g.L.new(g.scale(col, k), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def mat_pearl_floor(name):
    """B: blush-pearl satin lacquer table top: warm pearl base, clear coat (reflects the can and the peach block),
    a very slow pearlescent rose/champagne drift, limewash-like emission lift (uniform: claim-1 stays calm)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Specular IOR Level"].default_value = 0.35
    b.inputs["Coat Weight"].default_value = 0.4
    b.inputs["Coat Roughness"].default_value = 0.05
    o = g.obj()
    drift = g.scale((0.025, 0.0, 0.015), g.math("SUBTRACT", g.noise(g.scale(o, 0.35), 1.0, 1.0), 0.5))
    base = g.vmath("ADD", BF_BASE, drift)
    g.L.new(base, b.inputs["Base Color"])
    far = g.maprange(g.vmath("LENGTH", o), 0.40, 1.0, 1.0, BF_FAR, interp="SMOOTHSTEP")
    g.L.new(g.scale(base, g.math("MULTIPLY", BF_LIFT, far)), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def mat_band(name, z0, z1):
    """C: warm light band (local z0..z1) with soft top/bottom falloff, hottest just above its centre."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    x, _, z = g.sep(g.obj())
    prof = g.math("MULTIPLY", g.box1(z, z0, z1, 0.02), g.maprange(z, z0, z1, 0.75, 1.0))
    prof = g.math("MULTIPLY", prof, g.maprange(x, -0.05, 0.15, 0.0, 1.0, interp="SMOOTHSTEP"))
    _emission_out(nt, g.scale(BAND_COL, g.math("MULTIPLY", prof, BAND_S)),
                  fade=g.math("MULTIPLY", window_calm(g, *CALM_C), g.math("MINIMUM", g.math("MULTIPLY", prof, 3.0), 1.0)))
    _no_light_sampling(m)
    return m


def mat_halo(name, col, cx, cz, rx, rz, strength, calm):
    """Additive soft spill (transparent + emission): an elliptical gaussian on the wall around a light."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    x, _, z = g.sep(g.obj())
    a = g.math("DIVIDE", g.math("SUBTRACT", x, cx), rx)
    b = g.math("DIVIDE", g.math("SUBTRACT", z, cz), rz)
    s = g.math("EXPONENT", g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", a, a), g.math("MULTIPLY", b, b)), -1.0))
    s = g.math("MULTIPLY", g.math("MULTIPLY", s, strength), window_calm(g, *calm))
    _emission_out(nt, g.scale(col, s), additive=True)
    _no_light_sampling(m)
    return m


def mat_arch(name, centre_z, radius):
    """E: arched niche glow, hottest at the centre (spherical gradient 1 -> 0.85 at the edge)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    rel = g.vmath("SUBTRACT", g.obj(), (0.0, 0.0, centre_z))
    gs = g.N.new("ShaderNodeTexGradient"); gs.gradient_type = "SPHERICAL"
    g.L.new(g.scale(rel, 1.0 / radius), gs.inputs["Vector"])
    soft = g.maprange(gs.outputs["Fac"], 0.0, 0.6, 0.85, 1.0)
    _emission_out(nt, g.scale(ARCH_COL, g.math("MULTIPLY", soft, ARCH_S)), fade=window_calm(g, *CALM_E))
    _no_light_sampling(m)
    return m


def mat_frosted(name, x0, x1, z1):
    """F: backlit frosted-glass screen, F_PANES panes between x0..x1 with thin mullions; brighter towards the top,
    fine acid-etch stipple, slight per-pane tone shift (cool pearl)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    o = g.obj()
    x, _, z = g.sep(o)
    pw = (x1 - x0) / F_PANES
    u = g.math("DIVIDE", g.math("SUBTRACT", x, x0), pw)
    fr = g.math("FRACT", u)
    mull = g.math("MULTIPLY", g.maprange(fr, 0.0, F_MULL / pw, 0.30, 1.0), g.maprange(fr, 1.0, 1.0 - F_MULL / pw, 0.30, 1.0))
    tone = g.maprange(g.math("FLOOR", u), 0.0, F_PANES - 1.0, 0.97, 1.03)
    vert = g.maprange(z, 0.0, z1, 0.80, 1.0)
    etch = g.maprange(g.noise(o, 400.0, 1.0), 0.3, 0.7, 0.97, 1.03)
    k = g.math("MULTIPLY", g.math("MULTIPLY", mull, tone), g.math("MULTIPLY", vert, etch))
    _emission_out(nt, g.scale(F_COL, g.math("MULTIPLY", k, F_S)), fade=window_calm(g, *CALM_E))
    _no_light_sampling(m)
    return m


def mat_spun_metal(name):
    """G: spun / brushed champagne metal (circular anisotropy around the disc centre) with a faint warm lift."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Metallic"].default_value = 0.85
    b.inputs["Roughness"].default_value = G_ROUGH
    b.inputs["Anisotropic"].default_value = 0.90
    o = g.obj()
    tg = g.N.new("ShaderNodeTangent"); tg.direction_type = "RADIAL"; tg.axis = "Z"
    g.L.new(tg.outputs[0], b.inputs["Tangent"])
    r = g.vmath("LENGTH", o)
    rr = g.N.new("ShaderNodeTexNoise"); rr.noise_dimensions = "1D"; rr.inputs["Scale"].default_value = 260.0
    rr.inputs["Detail"].default_value = 4.0
    g.L.new(r, rr.inputs["W"])
    k = g.maprange(rr.outputs["Fac"], 0.3, 0.7, 0.86, 1.06)
    base = g.scale(G_COL, k)
    g.L.new(base, b.inputs["Base Color"])
    g.L.new(g.scale(base, G_LIFT), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


# ------------------------------------------------------------------ geometry
def _column_mesh(name, r=0.08, depth=FLUTE_DEPTH, flutes=FLUTES, segs=96, h=COL_H):
    bm = bmesh.new()
    rings = []
    for zz in (0.0, h):
        ring = []
        for i in range(segs):
            t = 2 * math.pi * i / segs
            rr = r - depth * abs(math.sin(flutes / 2 * t))
            ring.append(bm.verts.new((rr * math.cos(t), rr * math.sin(t), zz)))
        rings.append(ring)
    for i in range(segs):
        j = (i + 1) % segs
        bm.faces.new((rings[0][i], rings[0][j], rings[1][j], rings[1][i]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[1])
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(50))
    return me


def _box_mesh(name, x0, x1, y0, y1, z0, z1, bevel=0.004):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((x0 if v.co.x < 0 else x1, y0 if v.co.y < 0 else y1, z0 if v.co.z < 0 else z1))
    if bevel:
        bmesh.ops.bevel(bm, geom=list(bm.edges), offset=bevel, segments=3, affect="EDGES", profile=0.5)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(40))
    return me


def _arch_mesh(name, hw=0.11, spring=0.12, n=12, y=-0.003):
    pts = [(-hw, 0.0), (hw, 0.0), (hw, spring)]
    for i in range(1, n):
        a = math.pi * i / n
        pts.append((hw * math.cos(a), spring + hw * math.sin(a)))
    pts.append((-hw, spring))
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, z) for x, z in pts], [], [list(range(len(pts)))])
    _fix_quad_normal(me)
    return me


def _disc_mesh(name, r, segs=128):
    bm = bmesh.new()
    bmesh.ops.create_circle(bm, cap_ends=True, radius=r, segments=segs)
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.update()
    if me.polygons[0].normal.z < 0:
        me.flip_normals()
    return me


# ------------------------------------------------------------------ variants
def _check(tag, xy):
    ref = REF.get(tag)
    if ref:
        d = (Vector(xy[:2]) - Vector(ref)).length
        print(f"BG4 {tag}: placed at ({xy[0]:.3f}, {xy[1]:.3f}), {d * 100:.1f} cm from the probed design"
              + ("" if d < 0.03 else "  [s08 camera changed: camera-relative placement kept]"))


def _x_on_plane(ctx, f, sx, sy, c, fh, rh):
    o_, d_ = screen_ray(ctx, f, sx, sy)
    return (hit_plane(o_, d_, Vector((c.x, c.y, 0.0)), fh) - c).dot(rh)


def build_A(ctx, coll, a, b, fs, sfx, sh):
    Pc, fh, rh = cam_basis(ctx, fs)
    c = Pc + fh * 1.0
    c.z = 0.0
    if not sfx:
        _check("A", c)
    xs = [_x_on_plane(ctx, fs, sx, 0.75, c, fh, rh) for sx in LB_BLADE_SX]
    print(f"BG4 A: blades at local x {xs[0]:+.3f} / {xs[1]:+.3f} m")
    o = _card(coll, P + f"A_Lightbox{sfx}", 1.4, 0.6, c, fh, rh, mat_lightbox(f"MAT_BG_Swatch_PearlReeds{sfx}", *xs))
    _emitter_vis(o)
    return [o]


def build_B(ctx, coll, a, b, fs, sfx, sh):
    """Peach lacquer block standing on the floor B_D m from the lens, its left edge at screen x B_SX0."""
    Pc, fh, rh = cam_basis(ctx, fs)
    c = Pc + fh * B_D
    c.z = 0.0
    # left edge: where the ray through (B_SX0, 0.8) meets the block's front plane
    xl = _x_on_plane(ctx, b - B_EDGE_BACK, B_SX0, 0.8, c, fh, rh)
    me = _box_mesh(P + f"B_Lacquer{sfx}", xl, xl + B_W, 0.0, B_DEPTH, 0.0, B_H)
    me.materials.append(mat_lacquer(f"MAT_BG_Swatch_PeachLacquer{sfx}", B_H))
    o = _obj(coll, P + f"B_Lacquer{sfx}", me)
    o.matrix_world = _frame(c, fh, rh)
    o.visible_diffuse = False; o.visible_shadow = False
    for f in (a, fs, b - B_EDGE_BACK, b - 1):
        w = o.matrix_world @ Vector((xl, 0.0, B_H))
        sx, sy = to_screen(ctx, f, w)
        print(f"BG4 B: lacquer top-left corner at f{f}: screen ({sx:.2f}, {sy:.2f})")
    # blush-pearl table top under the can: the whole floor in view (and the whip-out) becomes the new set
    fl = _obj(coll, P + f"B_PearlTop{sfx}", _disc_mesh(P + f"B_PearlTop{sfx}", BF_R))
    fl.data.materials.append(mat_pearl_floor(f"MAT_BG_Swatch_BlushPearl{sfx}"))
    fl.location = (0.0, 0.0, 0.0002)
    fl.visible_diffuse = False; fl.visible_shadow = False
    return [o, fl]


def build_C(ctx, coll, a, b, fs, sfx, sh):
    Pc, fh, rh = cam_basis(ctx, fs)
    c = Pc + fh * 1.7
    c.z = 0.0
    if not sfx:
        _check("C", c)
    xl = _x_on_plane(ctx, fs, BAND_SX0, 0.75, c, fh, rh)
    z0, z1 = BAND_Z - BAND_H / 2, BAND_Z + BAND_H / 2

    def spill(g, ox, oz):
        s = g.math("MULTIPLY", g.gauss1(oz, BAND_Z, BAND_H * 0.9), g.maprange(ox, xl - 0.15, xl + 0.05, 0.0, 1.0))
        s = g.math("MULTIPLY", g.math("MULTIPLY", s, 0.05), window_calm(g, *CALM_C))
        return g.scale(BAND_COL, s)

    w = _card(coll, P + f"C_Wall{sfx}", 2.6, 0.5, c, fh, rh,
              mat_plaster(f"MAT_BG_Swatch_Sand{sfx}", spill, lift=SAND_LIFT, base_col=SAND, mottle=(0.93, 1.06)))
    bm_ = _quad_mesh(P + f"C_Band{sfx}", xl - 0.05, xl + 1.4, z0 - 0.03, z1 + 0.03, y=-0.003,
                     mat=mat_band(f"MAT_BG_Swatch_SandBand{sfx}", z0 + 0.0, z1))
    s = _obj(coll, P + f"C_Band{sfx}", bm_)
    s.matrix_world = _frame(c, fh, rh) @ Matrix.Translation((0.0, 0.0, 0.0))
    _emitter_vis(s)
    return [w, s]


def build_D(ctx, coll, a, b, fs, sfx, sh):
    Pc, fh, rh = cam_basis(ctx, fs)
    mid = Pc + fh * 1.4
    cl = mid - rh * 0.25
    cr = mid + rh * 0.27
    cl.z = cr.z = 0.0
    if not sfx:
        _check("D", cl)
    trav = mat_travertine(f"MAT_BG_Swatch_Travertine{sfx}")
    out = []
    me = _column_mesh(P + f"D_Column{sfx}")
    me.materials.append(trav)
    for nm, loc, rz in (("L", cl, 0.0), ("R", cr, math.radians(9.0))):
        o = _obj(coll, P + f"D_Column{nm}{sfx}", me)
        o.location = loc; o.rotation_euler = (0, 0, rz)
        out.append(o)
    back = Pc + fh * 2.2
    back.z = 0.0
    w = _card(coll, P + f"D_Back{sfx}", 3.0, 0.8, back, fh, rh, mat_plaster(f"MAT_BG_Swatch_PlasterD{sfx}", lift=BACK_LIFT_D))
    out.append(w)
    m0 = Vector((mid.x, mid.y, 0.0))
    loc = m0 - rh * 0.95 - fh * 0.25 + Z * 0.35
    aim = m0 + rh * 0.014 + fh * 0.039 + Z * 0.08
    lt = _light(coll, f"LGT_BG4_D_Rake{sfx}", "AREA", loc, aim, RAKE_W, RAKE_COL, receivers=coll,
                glossy=True, shape="SQUARE", size=RAKE_SIZE)
    out.append(lt)
    return out


def _cream_wall(ctx, coll, fs, sfx, sh):
    """E/F shared citrus-cream wall (one object, so the claim-2 left half never pops on the E->F switch)."""
    if "wall" in sh:
        return sh["wall"], None
    Pc, fh, rh = cam_basis(ctx, fs)
    c = Pc + fh * E_D
    c.z = 0.0
    w = _card(coll, P + f"E_Wall{sfx}", 2.0, 0.8, c, fh, rh,
              mat_plaster(f"MAT_BG_Swatch_CitrusCream{sfx}", lift=E_LIFT, grad=E_GRAD, tone=E_TONE, base_col=CREAM))
    sh["wall"] = (c, fh, rh, fs)
    return sh["wall"], w


def build_E(ctx, coll, a, b, fs, sfx, sh):
    (c, fh, rh, fw_), w = _cream_wall(ctx, coll, fs, sfx, sh)
    sc = ctx.sc; keep = sc.frame_current; sc.frame_set(fs)
    drop = bpy.data.objects.get("FX_S8_DripBead")
    dw = drop.matrix_world.translation.copy() if drop is not None else None
    Mc = ctx.cam.matrix_world.copy()
    sc.frame_set(keep)
    if dw is not None:
        hit = hit_plane(Mc.translation, (dw - Mc.translation).normalized(), c, fh)
        sxd = to_screen(ctx, fs, dw)[0]
    else:
        hit, sxd = c + rh * 0.13, 0.68
    AX = (hit - c).dot(rh)
    o_, d_ = screen_ray(ctx, fs, sxd, ARCH_CROWN_SY)
    crown = hit_plane(o_, d_, c, fh).z
    o0, d0 = screen_ray(ctx, fs, 0.0, 0.5); o1, d1 = screen_ray(ctx, fs, 1.0, 0.5)
    fw = (hit_plane(o1, d1, c, fh) - hit_plane(o0, d0, c, fh)).length
    HW = ARCH_W_FR * fw / 2
    SPRING = crown - HW
    print(f"BG4 E: wall {E_D} m, frame {fw:.3f} m wide; arch x {AX:+.3f} hw {HW:.3f} crown z {crown:.3f} "
          f"(drop screen x {sxd:.2f})")
    am = _arch_mesh(P + f"E_Arch{sfx}", hw=HW, spring=SPRING, n=16)
    am.materials.append(mat_arch(f"MAT_BG_Swatch_Arch{sfx}", SPRING, HW * 1.6))
    ar = _obj(coll, P + f"E_Arch{sfx}", am)
    ar.matrix_world = _frame(c, fh, rh) @ Matrix.Translation((AX, 0.0, 0.0))
    _emitter_vis(ar)
    hm = _quad_mesh(P + f"E_Halo{sfx}", -4 * HW, 4 * HW, 0.0, SPRING + 4 * HW, y=-0.0015,
                    mat=mat_halo(f"MAT_BG_Swatch_ArchSpill{sfx}", (1.0, 0.76, 0.52), 0.0, SPRING, 2.0 * HW, 2.4 * HW,
                                 ARCH_SPILL, CALM_E))
    hl = _obj(coll, P + f"E_Halo{sfx}", hm)
    hl.matrix_world = ar.matrix_world.copy()
    _emitter_vis(hl)
    out = [ar, hl]
    if w is not None:
        out.append(w)
    return out


def build_F(ctx, coll, a, b, fs, sfx, sh):
    (c, fh, rh, fw_), w = _cream_wall(ctx, coll, fs, sfx, sh)
    x0 = _x_on_plane(ctx, fs, F_SX0, 0.6, c, fh, rh)
    x1 = _x_on_plane(ctx, fs, F_SX1, 0.6, c, fh, rh)
    z1 = 0.32
    print(f"BG4 F: frosted screen x {x0:+.3f}..{x1:+.3f} on the cream wall (from f{fs})")
    gm = _quad_mesh(P + f"F_Frosted{sfx}", x0, x1, 0.0, z1, y=-0.004, mat=mat_frosted(f"MAT_BG_Swatch_Frosted{sfx}", x0, x1, z1))
    gl = _obj(coll, P + f"F_Frosted{sfx}", gm)
    gl.matrix_world = _frame(c, fh, rh)
    _emitter_vis(gl)
    cx, hw = (x0 + x1) / 2, (x1 - x0) / 2
    hm = _quad_mesh(P + f"F_Halo{sfx}", x0 - 0.25, x1 + 0.1, 0.0, z1 + 0.15, y=-0.002,
                    mat=mat_halo(f"MAT_BG_Swatch_FrostedSpill{sfx}", (0.95, 0.92, 0.90), cx, z1 * 0.6, hw * 1.5, z1,
                                 F_SPILL, CALM_E))
    hl = _obj(coll, P + f"F_Halo{sfx}", hm)
    hl.matrix_world = _frame(c, fh, rh)
    _emitter_vis(hl)
    out = [gl, hl]
    if w is not None:
        out.append(w)
    return out


def build_G(ctx, coll, a, b, fs, sfx, sh):
    """Spun champagne-metal disc on the floor under the subject."""
    sc = ctx.sc; keep = sc.frame_current; sc.frame_set(fs)
    tgt = ctx.can.matrix_world.translation.copy()
    sc.frame_set(keep)
    o = _obj(coll, P + f"G_SpunDisc{sfx}", _disc_mesh(P + f"G_SpunDisc{sfx}", G_R))
    o.data.materials.append(mat_spun_metal(f"MAT_BG_Swatch_SpunMetal{sfx}"))
    o.location = (tgt.x, tgt.y, 0.0003)
    o.visible_shadow = False
    print(f"BG4 G: spun metal disc r {G_R} at ({tgt.x:.3f}, {tgt.y:.3f})")
    return [o]


BUILD = {"A": build_A, "B": build_B, "C": build_C, "D": build_D, "E": build_E, "F": build_F, "G": build_G}


def _cut_plan():
    """[(a, b, tag, sample_frame, wall_until)]. Seven swatches A..G, one per beat.
    s08 today: five set-ups; the drip tail (f924-989) is split on its beats: E f924-951, F f952-979
    (detach beat, same wall), G f980-989 (whip-down). With seven real cuts each gets the next swatch."""
    end = lib.SHOT_TABLE[8][1]
    starts = [s08.CUT_A, s08.CUT_B, s08.CUT_C, s08.CUT_D, s08.CUT_E]
    for nm in ("CUT_F", "CUT_G"):
        if hasattr(s08, nm):
            starts.append(getattr(s08, nm))
    starts = sorted(starts)
    if len(starts) == 5:
        starts += [s08.DETACH_F, s08.WHIP_F]
        sample = [825, 853, 881, 909, 950, 965, 984]
    else:
        sample = None
    starts = sorted(starts)[:7]
    bounds = list(zip(starts, starts[1:] + [end]))
    if sample is None:
        sample = [(a + b) // 2 for a, b in bounds]
    sample = [min(max(s, a), b - 1) for s, (a, b) in zip(sample, bounds)]
    tags = "ABCDEFG"[:len(bounds)]
    return [(a, b, t, fs) for (a, b), t, fs in zip(bounds, tags, sample)]


def apply(ctx, shot):
    sc = ctx.sc
    keep = sc.frame_current
    root = _coll("BG4_gallery_swatches")
    plan = _cut_plan()
    sh = {}
    for i, (a, b, tag, fs) in enumerate(plan):
        coll = _coll(f"BG4_{tag}", root)
        if tag in "EF":
            # the shared wall lives through E and F (continuous camera, no cut on the detach beat)
            ef = [p for p in plan if p[2] in "EF"]
            wa, wb = ef[0][0], ef[-1][1]
            contiguous = len(ef) == 2 and ef[0][1] == ef[1][0] and s08.CUT_E <= wa and \
                not hasattr(s08, "CUT_F")
            if not contiguous:
                sh.pop("wall", None)
        objs = BUILD[tag](ctx, coll, a, b, fs, "", sh)
        for o in objs:
            if o.name.startswith(P + "E_Wall") and tag == "E" and contiguous:
                lib.show_between(o, wa, wb)
            else:
                lib.show_between(o, a, b)
        print(f"BG4 cut {tag}: f{a}-{b - 1} ({len(objs)} items, placed from f{fs})")
    sc.frame_set(keep)
