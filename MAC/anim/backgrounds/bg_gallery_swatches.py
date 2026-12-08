"""MAC ATELIER, shot 8: beat-cut gallery, one light-and-material swatch per cut.

Each beat cut of s08 lands on a different vignette of the same plaster/travertine gallery, placed
camera-relative from the cut's own CAM_Main pose (so a re-timed s08 keeps the design right):
  A  logo macro   _A_Lightbox : dark reeded light-box 1.4 x 0.6 m, 1.0 m from the lens, with two cool-pearl
                  blades placed (by screen ray) in the slivers beside the can: dark-light-can-light-dark.
  B  rim / lid    LGT_BG4_B_Pool : a defined warm spot pool (9 cm, blend 0.25) on the table beside the can,
                  lower-left (screen-placed so claim 1's upper-left stays flat across the whole cut);
                  receiver-linked to SET_Floor only (collection BG4_FloorOnly). No geometry.
  C  liquid wave  _C_Wall plaster 2.6 x 0.5 m at 1.7 m + _C_Slot, a thin 1.5 cm horizontal glint on the
                  wall's right half (peak below the can body); window_calm keeps the upper-left calm.
  D  rings        _D_ColumnL/R fluted travertine columns (12 flutes, 0.8 m) + darker _D_Back plaster wall,
                  grazed by LGT_BG4_D_Rake (receiver-linked to BG4_D). The column bases and their long floor
                  reflections, bent by the refractive shockwave rings, carry the cut.
  E  drip         _E_Wall deeper-tone plaster at 0.65 m (less defocus than 1.25 m) + _E_Arch, a tall
                  round-topped light niche centred on the camera->drop line, crown just under the drop:
                  a soft dome-topped glow the drop hangs over. Left half hard-masked (claim 2).
Every object and light renders only inside its cut (lib.show_between). Emitters are seen, never
sampled; spill on the plaster is shader emission (zero noise). Masked emitters (window_calm) fade to
transparent, so the plaster behind shows instead of a black hole. The approved can rig is untouched.

Measured (640x360 16 spp, MAC_BG on vs off): can-body mean changes <= 0.8 % on every frame where the probe
box is on the can; A blade peak sRGB ~185 (frame edge ~130); C slot peak 172-174 (can body ~190);
D flutes alternate 112-190 across a column; E arch core 199 vs wall 143; text-zone std-dev ratio
1.01-1.05 (claim 1, f840/845/852), 0.92-0.96 (f868/880), 0.48-0.49 (claim 2, f924/950).
Cost ~ +0.4 s/frame at 480x270 8 spp.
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

# ------------------------------------------------------------------ calibrated values
PLASTER = (0.52, 0.41, 0.34)
PLASTER_LIFT = 0.10
BACK_LIFT_D = 0.12       # D back wall: darker than the columns so they (and their reflections) separate
TRAV = (0.56, 0.44, 0.35)
TRAV_PERIOD = 0.06
# A: dark reeded field + two cool-pearl blades centred in the slivers beside the can (screen x below)
LB_REEDS = (0.11, 0.092, 0.083)
LB_BLADE = (0.76, 0.69, 0.63)
LB_BLADE_SX, LB_BLADE_W = (0.09, 0.91), 0.03   # blade centres in screen x at the sample frame; width (m)
SLOT_COL, SLOT_S, SLOT_H = (1.0, 0.70, 0.50), 1.25, 0.015   # C: thin glint, peak below the can body
SLOT_Z = 0.085
SLOT_SPILL = 0.025
# E: tall arched niche on a nearer wall, centred behind the falling drop, crown just under the can dome
E_D = 0.65                                     # wall distance from the lens (m): blur 25 % instead of 33 %
ARCH_COL, ARCH_S = (1.0, 0.74, 0.56), 0.8
ARCH_W_FR, ARCH_CROWN_SY = 0.28, 0.36          # arch width (fraction of frame width), crown screen y (from bottom)
ARCH_SPILL = 0.05
E_TONE, E_LIFT = 0.62, 0.06                    # E wall sits 0.65 m out, close to the key: deeper plaster tone
E_GRAD = 0.06                                  # faint vertical plaster gradient (lift +/-3 %) so E is not a CG void
# B: a defined pool of light on the table, beside the lid in the free lower-left (claim 1 keeps the upper-left)
POOL_W, POOL_COL = 100.0, (1.0, 0.76, 0.58)
POOL_SXY, POOL_DIAM, POOL_H, POOL_BLEND = (0.36, 0.13), 0.09, 1.0, 0.25
RAKE_W, RAKE_COL, RAKE_SIZE = 7.0, (1.0, 0.91, 0.82), 0.3
FLUTES, FLUTE_DEPTH, COL_H = 12, 0.010, 0.8
# window_calm (x0, x1, y0, y1, soft, floor) in screen (Window) coords, y up
CALM_C = (0.0, 0.45, 0.50, 1.0, 0.12, 0.0)
CALM_E = (0.0, 0.50, 0.0, 1.0, 0.10, 0.0)

# probed reference positions (spec set_elements), for the placement check only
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


def _emitter_vis(o):
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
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
    return me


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

    def gauss1(self, x, c, s):
        a = self.math("DIVIDE", self.math("SUBTRACT", x, c), s)
        return self.math("EXPONENT", self.math("MULTIPLY", self.math("MULTIPLY", a, a), -1.0))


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


def _emission_out(nt, col, fade=None):
    """Emission-only surface. fade (socket): 1 = emitter, 0 = transparent (the wall behind shows)."""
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
    if fade is not None:
        tr = N.new("ShaderNodeBsdfTransparent")
        mx = N.new("ShaderNodeMixShader")
        nt.links.new(fade, mx.inputs[0]); nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(sh, mx.inputs[2])
        sh = mx.outputs[0]
    nt.links.new(sh, out.inputs["Surface"])


# ------------------------------------------------------------------ materials
def mat_plaster(name, spill=None, lift=PLASTER_LIFT, grad=0.0, tone=1.0):
    """Warm limewash plaster: Base * soft mottling, rough 0.85, spec 0.30, limewash lift as emission.
    spill(g, ox, oz) -> RGB socket added to the emission (shader spill, zero noise)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Specular IOR Level"].default_value = 0.30
    o = g.obj()
    nz = g.N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2
    nz.inputs["Detail"].default_value = 3.0; nz.inputs["Roughness"].default_value = 0.5
    g.L.new(o, nz.inputs["Vector"])
    base = g.scale(tuple(c * tone for c in PLASTER), g.maprange(nz.outputs["Fac"], 0.3, 0.7, 0.95, 1.04))
    g.L.new(base, b.inputs["Base Color"])
    gr = g.N.new("ShaderNodeTexNoise"); gr.inputs["Scale"].default_value = 40.0
    gr.inputs["Detail"].default_value = 6.0
    g.L.new(o, gr.inputs["Vector"])
    bump = g.N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.002
    g.L.new(gr.outputs["Fac"], bump.inputs["Height"]); g.L.new(bump.outputs["Normal"], b.inputs["Normal"])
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
    nz = g.N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0; nz.inputs["Detail"].default_value = 2.0
    g.L.new(o, nz.inputs["Vector"])
    ph = g.math("ADD", g.math("MULTIPLY", oz, 2 * math.pi / TRAV_PERIOD), g.math("MULTIPLY", nz.outputs["Fac"], 5.0))
    cs = g.math("COSINE", ph)
    mpv = g.N.new("ShaderNodeMapping"); mpv.inputs["Scale"].default_value = (1.0, 1.0, 14.0)
    g.L.new(o, mpv.inputs["Vector"])
    nzv = g.N.new("ShaderNodeTexNoise"); nzv.inputs["Scale"].default_value = 3.0; nzv.inputs["Detail"].default_value = 3.0
    g.L.new(mpv.outputs["Vector"], nzv.inputs["Vector"])
    v = g.math("ADD", g.math("MULTIPLY", cs, 0.35), g.math("MULTIPLY", g.math("SUBTRACT", nzv.outputs["Fac"], 0.5), 3.0))
    k = g.maprange(v, -1.0, 1.0, 0.93, 1.04)
    nz2 = g.N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 30.0; nz2.inputs["Detail"].default_value = 4.0
    g.L.new(o, nz2.inputs["Vector"])
    k = g.math("MULTIPLY", k, g.maprange(nz2.outputs["Fac"], 0.3, 0.7, 0.97, 1.03))
    base = g.scale(TRAV, k)
    g.L.new(base, b.inputs["Base Color"])
    g.L.new(g.scale(base, 0.08), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def mat_lightbox(name, xl, xr):
    """A: reeded backlit light-box with two soft blades at local x = xl, xr (Object coords, x across, z up)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    x, _, z = g.sep(g.obj())
    reeds = g.math("ADD", 0.88, g.math("MULTIPLY", g.math("COSINE", g.math("MULTIPLY", x, 2 * math.pi / 0.06)), 0.12))
    blades = g.math("ADD", g.gauss1(x, xl, LB_BLADE_W), g.gauss1(x, xr, LB_BLADE_W))
    blades = g.math("MULTIPLY", blades, g.maprange(z, 0.0, 0.6, 0.7, 1.0))
    col = g.vmath("ADD", g.scale(LB_REEDS, reeds), g.scale(LB_BLADE, blades))
    col = g.vmath("MINIMUM", col, (0.9, 0.9, 0.9))
    _emission_out(nt, col)
    _no_light_sampling(m)
    return m


def mat_slot(name):
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    _emission_out(nt, g.scale(SLOT_COL, SLOT_S), fade=window_calm(g, *CALM_C))
    _no_light_sampling(m)
    return m


def mat_arch(name, centre_z, radius):
    """E: arched niche glow, hottest at the centre (spherical gradient 1 -> 0.7 at the edge)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    rel = g.vmath("SUBTRACT", g.obj(), (0.0, 0.0, centre_z))
    gs = g.N.new("ShaderNodeTexGradient"); gs.gradient_type = "SPHERICAL"
    g.L.new(g.scale(rel, 1.0 / radius), gs.inputs["Vector"])
    soft = g.maprange(gs.outputs["Fac"], 0.0, 0.6, 0.85, 1.0)
    _emission_out(nt, g.scale(ARCH_COL, g.math("MULTIPLY", soft, ARCH_S)), fade=window_calm(g, *CALM_E))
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


def _arch_mesh(name, hw=0.11, spring=0.12, n=12, y=-0.003):
    pts = [(-hw, 0.0), (hw, 0.0), (hw, spring)]
    for i in range(1, n):
        a = math.pi * i / n
        pts.append((hw * math.cos(a), spring + hw * math.sin(a)))
    pts.append((-hw, spring))
    me = bpy.data.meshes.new(name)
    # order so the normal faces the camera (-Y): (x, z) counter-clockwise seen from -Y
    me.from_pydata([(x, y, z) for x, z in pts], [], [list(range(len(pts)))])
    me.update()
    if me.polygons[0].normal.y > 0:
        me.flip_normals()
    return me


# ------------------------------------------------------------------ variants
def _check(tag, xy):
    ref = REF.get(tag)
    if ref:
        d = (Vector(xy[:2]) - Vector(ref)).length
        print(f"BG4 {tag}: placed at ({xy[0]:.3f}, {xy[1]:.3f}), {d * 100:.1f} cm from the probed design"
              + ("" if d < 0.03 else "  [s08 camera changed: camera-relative placement kept]"))


def _fix_quad_normal(me):
    me.update()
    if me.polygons[0].normal.y > 0:
        me.flip_normals()


def build_A(ctx, coll, a, b, fs, sfx):
    Pc, fh, rh = cam_basis(ctx, fs)
    c = Pc + fh * 1.0
    if not sfx:
        _check("A", c)
    xs = []
    for sx in LB_BLADE_SX:                       # blades centred in the slivers beside the can, in screen terms
        o_, d_ = screen_ray(ctx, fs, sx, 0.75)
        xs.append((hit_plane(o_, d_, Vector((c.x, c.y, 0.0)), fh) - c).dot(rh))
    print(f"BG4 A: blades at local x {xs[0]:+.3f} / {xs[1]:+.3f} m")
    o = _card(coll, P + f"A_Lightbox{sfx}", 1.4, 0.6, c, fh, rh, mat_lightbox(f"MAT_BG_Swatch_Lightbox{sfx}", *xs))
    _fix_quad_normal(o.data)
    _emitter_vis(o)
    return [o]


def build_B(ctx, coll, a, b, fs, sfx, floor_only):
    Pc, fh, rh = cam_basis(ctx, fs)
    o_, d_ = screen_ray(ctx, fs, *POOL_SXY)
    pool = hit_plane(o_, d_, Vector((0.0, 0.0, 0.0)), Z)
    pool.z = 0.0
    print(f"BG4 B: pool at ({pool.x:.3f}, {pool.y:.3f}), {(pool - Pc).dot(fh):.2f} m ahead of the lens")
    loc = pool - rh * 0.12 - fh * 0.05 + Z * POOL_H
    cone = 2 * math.atan(POOL_DIAM / 2 / (loc - pool).length)
    lt = _light(coll, f"LGT_BG4_B_Pool{sfx}", "SPOT", loc, pool, POOL_W, POOL_COL, receivers=floor_only,
                glossy=False, spot_size=cone, spot_blend=POOL_BLEND, shadow_soft_size=0.02)
    return [lt]


def build_C(ctx, coll, a, b, fs, sfx):
    Pc, fh, rh = cam_basis(ctx, fs)
    c = Pc + fh * 1.7
    if not sfx:
        _check("C", c)

    def spill(g, ox, oz):
        s = g.math("MULTIPLY", g.gauss1(oz, SLOT_Z, 0.05), g.maprange(ox, -0.10, 0.0, 0.0, 1.0))
        s = g.math("MULTIPLY", g.math("MULTIPLY", s, SLOT_SPILL), window_calm(g, *CALM_C))
        return g.scale(SLOT_COL, s)

    w = _card(coll, P + f"C_Wall{sfx}", 2.6, 0.5, c, fh, rh, mat_plaster(f"MAT_BG_Swatch_PlasterC{sfx}", spill))
    _fix_quad_normal(w.data)
    sm = _quad_mesh(P + f"C_Slot{sfx}", -0.05, 1.30, SLOT_Z - SLOT_H / 2, SLOT_Z + SLOT_H / 2, y=-0.003,
                    mat=mat_slot(f"MAT_BG_Swatch_Slot{sfx}"))
    _fix_quad_normal(sm)
    s = _obj(coll, P + f"C_Slot{sfx}", sm)
    s.matrix_world = _frame(c, fh, rh)
    _emitter_vis(s)
    return [w, s]


def build_D(ctx, coll, a, b, fs, sfx):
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
    w = _card(coll, P + f"D_Back{sfx}", 3.0, 0.8, back, fh, rh, mat_plaster(f"MAT_BG_Swatch_PlasterD{sfx}", lift=BACK_LIFT_D))
    _fix_quad_normal(w.data)
    out.append(w)
    m0 = Vector((mid.x, mid.y, 0.0))
    loc = m0 - rh * 0.95 - fh * 0.25 + Z * 0.35         # grazing from screen-left: flutes alternate light/shade
    aim = m0 + rh * 0.014 + fh * 0.039 + Z * 0.08
    lt = _light(coll, f"LGT_BG4_D_Rake{sfx}", "AREA", loc, aim, RAKE_W, RAKE_COL, receivers=coll,
                glossy=True, shape="SQUARE", size=RAKE_SIZE)
    out.append(lt)
    return out


def build_E(ctx, coll, a, b, fs, sfx):
    Pc, fh, rh = cam_basis(ctx, fs)
    c = Pc + fh * E_D
    c.z = 0.0
    # arch centred on the camera -> drop line (so the drop carries an inverted arch), crown just under the can
    sc = ctx.sc; keep = sc.frame_current; sc.frame_set(fs)
    drop = bpy.data.objects.get("FX_S8_DripBead")
    dw = drop.matrix_world.translation.copy() if drop is not None else None
    Mc = ctx.cam.matrix_world.copy()
    sc.frame_set(keep)
    if dw is not None:
        hit = hit_plane(Mc.translation, (dw - Mc.translation).normalized(), c, fh)
        v = Mc.inverted() @ dw
        tr, br, bl, tl = ctx.cam.data.view_frame(scene=sc)
        sxd = (v.x / -v.z * -bl.z - bl.x) / (br.x - bl.x)
    else:
        hit, sxd = c + rh * 0.13, 0.68
    AX = (hit - c).dot(rh)
    o_, d_ = screen_ray(ctx, fs, sxd, ARCH_CROWN_SY)
    crown = hit_plane(o_, d_, c, fh).z
    o0, d0 = screen_ray(ctx, fs, 0.0, 0.5); o1, d1 = screen_ray(ctx, fs, 1.0, 0.5)
    fw = (hit_plane(o1, d1, c, fh) - hit_plane(o0, d0, c, fh)).length
    HW = ARCH_W_FR * fw / 2
    SPRING = crown - HW
    AZ = SPRING
    print(f"BG4 E: wall {E_D} m, frame {fw:.3f} m wide; arch x {AX:+.3f} hw {HW:.3f} crown z {crown:.3f} "
          f"(drop screen x {sxd:.2f})")

    def spill(g, ox, oz):
        dx = g.math("SUBTRACT", ox, AX); dz = g.math("SUBTRACT", oz, AZ)
        d2 = g.math("ADD", g.math("MULTIPLY", dx, dx), g.math("MULTIPLY", dz, dz))
        s = g.math("EXPONENT", g.math("MULTIPLY", d2, -1.0 / (2.2 * HW) ** 2))
        s = g.math("MULTIPLY", g.math("MULTIPLY", s, ARCH_SPILL), window_calm(g, *CALM_E))
        return g.scale((1.0, 0.72, 0.54), s)

    w = _card(coll, P + f"E_Wall{sfx}", 2.0, 0.8, c, fh, rh,
              mat_plaster(f"MAT_BG_Swatch_PlasterE{sfx}", spill, lift=E_LIFT, grad=E_GRAD, tone=E_TONE))
    _fix_quad_normal(w.data)
    am = _arch_mesh(P + f"E_Arch{sfx}", hw=HW, spring=SPRING, n=16)
    am.materials.append(mat_arch(f"MAT_BG_Swatch_Arch{sfx}", AZ, HW * 1.6))
    ar = _obj(coll, P + f"E_Arch{sfx}", am)
    ar.matrix_world = _frame(c, fh, rh) @ Matrix.Translation((AX, 0.0, 0.0))
    _emitter_vis(ar)
    return [w, ar]


def _cut_plan():
    """[(a, b, variant, sample_frame)]. s08 has five cuts; if it is re-cut (CUT_F/CUT_G), cycle
    [A,B,C,D,E,A,E]; any cut inside the claim-2 window (f924-978) uses E (left kept plain)."""
    end = lib.SHOT_TABLE[8][1]
    starts = [s08.CUT_A, s08.CUT_B, s08.CUT_C, s08.CUT_D, s08.CUT_E]
    for nm in ("CUT_F", "CUT_G"):
        if hasattr(s08, nm):
            starts.append(getattr(s08, nm))
    starts = sorted(starts)
    bounds = list(zip(starts, starts[1:] + [end]))
    if len(bounds) == 5:
        tags = ["A", "B", "C", "D", "E"]
        sample = [825, 853, 881, 909, 950]
        sample = [min(max(s, a), b - 1) for s, (a, b) in zip(sample, bounds)]
    else:
        tags = ["A", "B", "C", "D", "E", "A", "E"][:len(bounds)]
        sample = [(a + b) // 2 for a, b in bounds]
    plan = []
    for (a, b), t, fs in zip(bounds, tags, sample):
        if a < 978 and b > 924:
            t = "E"
        plan.append((a, b, t, fs))
    return plan


def apply(ctx, shot):
    sc = ctx.sc
    keep = sc.frame_current
    root = _coll("BG4_gallery_swatches")
    floor_only = bpy.data.collections.new("BG4_FloorOnly")        # light-linking set, not in the scene tree
    floor_only.objects.link(ctx.floor)
    seen = {}
    for a, b, tag, fs in _cut_plan():
        n = seen.get(tag, 0); seen[tag] = n + 1
        sfx = "" if n == 0 else f"_{n + 1}"
        coll = _coll(f"BG4_{tag}{sfx}", root)
        if tag == "B":
            objs = build_B(ctx, coll, a, b, fs, sfx, floor_only)
        else:
            objs = {"A": build_A, "C": build_C, "D": build_D, "E": build_E}[tag](ctx, coll, a, b, fs, sfx)
        for o in objs:
            lib.show_between(o, a, b)
        print(f"BG4 cut {tag}{sfx}: f{a}-{b - 1} ({len(objs)} items, placed from f{fs})")
    sc.frame_set(keep)
