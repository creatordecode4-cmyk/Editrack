"""MAC ATELIER, shots 1-3: fluted plaster alcove with twin frosted light panes (round 2: placed for the lens).

Round 1 placed the set for a wide lens. These are 85-100 mm macro shots focused 0.13-0.60 m away, so the
set was outside the frustum (shot 1), only a sliver at the top (shot 3), or too dim to read (shot 2).
Round 2 places a piece inside each shot's real frustum and gives it a LOW-FREQUENCY luminance design
(big gradients, wide light panes, crest highlights) that still reads after 4-68 % of frame-width blur.

World-fixed set around the can axis (the can stands at the origin in shots 1-3):
  - SET_BG_fluted_alcove_Reeds : arc of convex limewash reeds, R 0.85 m, H 0.45 m, 60 mm pitch, with a
                                 window gap at phi 0..28 deg (shot 2's view bearing is 14 deg) and a
                                 fluted PIER at phi 14 +/- 9.5 deg behind the can, wide enough (round 3)
                                 that both can edges and the lid rim sit on mid taupe (L ~140-165) at
                                 f180 and f206 while the panes glow beyond them (L ~180-187).
  - SET_BG_fluted_alcove_Window: frosted back-lit light-box behind the gap (two bright panes either side
                                 of the pier): pearl top -> peach sill, bokeh orbs, two wiped drop lanes.
  - SET_BG_fluted_alcove_Cove  : peach cove LED ribbon along the reed foot (emission only).
  - LGT_BG1_Rake               : area light raking the reeds from the key side (light-linked to BG1).
Shot-specific pieces (placed from the shot camera at apply time, world-fixed for the whole shot):
  - shot 1  SET_BG_fluted_alcove_S1Glow  : 100 mm, el -29 deg, focus 0.134 m: the reed wall is never in
            frame, only the top corners / left edge see past the lid. A frosted light-box card 0.30 m
            beyond the lid fills exactly those rays: pearl (left) -> peach (right) gradient, camera-only.
  - shot 3  SET_BG_fluted_alcove_S3Reeds : 85 mm, el -14 deg, focus 0.16 m: a near reed arc at R 0.40 m
            (bearings 35-100 deg, 0.14 m pitch, 0.25 m high) that fills the upper half of frame.
            SET_BG_fluted_alcove_S3Slot* : two narrow pearl->peach light slots placed by camera x-fraction
            (0 and 21 %), 0.053 m apart (> the 0.040 m blur disc) so two soft bars and a darker seam survive
            the defocus; x 40-100 % (tab + plume) stays plain mid taupe (L ~120-130).
Emitters are seen, never sampled (no noise). Plaster crest highlights are partly shader emission.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

SHOTS = [1, 2, 3]
P = "SET_BG_fluted_alcove_"

R = 0.85           # reed seam radius (m); crests bulge DEPTH toward the can
H = 0.45           # alcove height (under SET_Card_Overhead at z 0.50)
PITCH = 0.060
DEPTH = 0.018
SEG = 10
VIEW2 = 14.0                                   # shot 2 view bearing (deg): the can is centred on it
GAP = (0.0, 28.0)                              # window gap in the reed arc (deg)
PIER_HW = 9.5                                  # half-width of the pier behind the can (deg) -> 0.28 m
# (f180: can 0.053 m at 0.35 m = 271 px, pier 0.28 m at 1.2 m = 420 px -> ~75 px mid-taupe each side;
#  f206: can 155 px, pier 345 px; background blur disc 43 px / 20 px)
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

# ---- plaster per shot: albedo, lift (limewash glow = base*lift), crest (flute highlight = base*crest*facing^4)
PLASTER = (0.36, 0.29, 0.24)
LIFT = 0.06
CREST = 0.30
PLASTER_S = {1: PLASTER, 2: PLASTER, 3: PLASTER}
LIFT_S = {1: LIFT, 2: LIFT, 3: LIFT}
CREST_S = {1: CREST, 2: CREST, 3: CREST}
RAKE_W = 7.0
RAKE_S = {1: RAKE_W, 2: RAKE_W, 3: RAKE_W}
# cove ribbon (height m, emission strength): tall + dim so the defocused ribbon is a soft band, not a line
COVE = {1: (0.035, 0.40), 2: (0.035, 0.40), 3: (0.035, 0.40)}
SPILL = {1: (0.12, 0.10), 2: (0.12, 0.10), 3: (0.12, 0.10)}   # cove bounce on the plaster: amp, width
SPILL_COL = (1.0, 0.62, 0.42)
COVE_COL = (1.0, 0.66, 0.47)
EXCLUDE = {3: ["LGT_S3_FloorWash"]}

# ---- window (shot 2 anchor): base ramp peach sill -> pearl top of frame, orbs, clamp
WIN_PEACH = (0.62, 0.45, 0.36)
WIN_PEARL = (0.50, 0.47, 0.44)
ORB_GAIN = 0.65
ORB_PEARL = (0.24, 0.20, 0.17)
ORB_PEACH = (0.30, 0.18, 0.12)
WIN_CLAMP = 0.65
PIER_X = WIN_D * math.tan(math.radians(PIER_HW))          # pier edge in window object x
PANE_X = (PIER_X + WIN_D * math.tan(math.radians((GAP[1] - GAP[0]) / 2))) / 2   # pane centre

# ---- shot 1 glow card
S1_DIST = 0.30                     # horizontal distance beyond the camera->impact point (m)
S1_W, S1_Z1 = 0.46, 0.17
S1_PEARL = (0.80, 0.76, 0.70)
S1_PEACH = (0.98, 0.66, 0.50)
S1_STRENGTH = 1.0
S1_GRAD = 0.075                    # half-span of the pearl->peach ramp (corner rays sit at about +/-0.08 m)

# ---- shot 3 near reed arc + light slots
S3_R, S3_H, S3_PITCH, S3_DEPTH = 0.40, 0.25, 0.14, 0.030
S3_ARC = (35.0, 100.0)
S3_PLASTER = (0.19, 0.155, 0.13)
S3_LIFT, S3_CREST = 0.03, 0.10
S3_SPILL = (0.05, 0.05)
S3_RAKE = 0.4
S3_REF_F = 264                     # camera used to place the slots
# The arc is ~0.57 m from the camera, focus 0.158 m, 85 mm f/5.6: blur disc ~0.040 m = 16 % of frame width
# (~105 px at 640). Two NARROW bars 0.053 m apart (> 1 disc) keep a dark plaster seam between them after
# the blur; both sit in x 0-31 % so x 40-100 % (tab + plume) stays plain mid taupe.
S3_SLOTS = [(0.0, 0.016), (0.21, 0.016)]    # (frame x fraction, slot width m)
S3_SLOT_PEARL = (0.92, 0.86, 0.78)          # top of the slot
S3_SLOT_PEACH = (0.98, 0.70, 0.54)          # foot of the slot
S3_SLOT_STRENGTH = 1.1


# ------------------------------------------------------------------ small helpers (module-local)
def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _obj(coll, name, me):
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _emitter_vis(o, glossy=True, transmission=True):
    o.visible_camera = True; o.visible_glossy = glossy; o.visible_transmission = transmission
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    for m in o.data.materials:
        if m is not None:
            _no_light_sampling(m)


def _exclude_from(light_obj, coll):
    """Light-link exclusion: light_obj keeps lighting everything except collection coll."""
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
        return n.outputs["Vector"] if op not in ("LENGTH", "DOT_PRODUCT") else n.outputs["Value"]

    def scale(self, vec, s):
        return self.vmath("SCALE", vec, scale=s)

    def maprange(self, v, f0, f1, t0=0.0, t1=1.0, interp="LINEAR"):
        n = self.N.new("ShaderNodeMapRange"); n.interpolation_type = interp; n.clamp = True
        self._in(n.inputs[0], v); self._in(n.inputs[1], f0); self._in(n.inputs[2], f1)
        self._in(n.inputs[3], t0); self._in(n.inputs[4], t1)
        return n.outputs[0]

    def mix(self, a, b, t):
        """a + (b - a) * t for vectors/colours."""
        return self.vmath("ADD", a, self.scale(self.vmath("SUBTRACT", b, a), t))

    def gauss(self, x, cx, sx, y, cy, sy):
        a = self.math("DIVIDE", self.math("SUBTRACT", x, cx), sx)
        b = self.math("DIVIDE", self.math("SUBTRACT", y, cy), sy)
        s = self.math("ADD", self.math("MULTIPLY", a, a), self.math("MULTIPLY", b, b))
        return self.math("EXPONENT", self.math("MULTIPLY", s, -1.0))


# ------------------------------------------------------------------ materials
def _newmat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    return m


def _no_light_sampling(m):
    if hasattr(m, "emission_sampling"):
        m.emission_sampling = "NONE"
    else:
        m.cycles.emission_sampling = "NONE"


def _emission_out(nt, col, strength=1.0):
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
    if isinstance(col, bpy.types.NodeSocket):
        nt.links.new(col, e.inputs["Color"])
    else:
        e.inputs["Color"].default_value = (*col, 1)
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return e


def mat_plaster(name="MAT_BG_Alcove_Plaster", albedo=PLASTER, lift=LIFT, crest=CREST, spill=(0.12, 0.10),
                spill_col=SPILL_COL):
    """Limewash plaster. Emission = base*lift (glow) + base*crest*facing^4 (flute crest highlight, the
    readable vertical stripe pattern) + cove-LED bounce near the foot. The set is centred on the can axis,
    so 'facing' = dot(shading normal, inward radial) is 1 on every reed crest and ~0 in the seams."""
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
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(geo.outputs["Position"], sep.inputs[0])
    radial = g.vmath("NORMALIZE", g.vmath("MULTIPLY", geo.outputs["Position"], (-1.0, -1.0, 0.0)))
    facing = g.math("MAXIMUM", g.vmath("DOT_PRODUCT", geo.outputs["Normal"], radial), 0.0)
    f2 = g.math("MULTIPLY", facing, facing)
    f4 = g.math("MULTIPLY", f2, f2)
    glow = g.math("ADD", lift, g.math("MULTIPLY", f4, crest))
    amp, width = spill
    zz = g.math("DIVIDE", sep.outputs["Z"], width)
    sp = g.math("EXPONENT", g.math("MULTIPLY", g.math("MULTIPLY", zz, zz), -1.0))
    em = g.vmath("ADD", g.scale(base, glow), g.scale(tuple(c * amp for c in spill_col), sp))
    nt.links.new(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)
    return m


def mat_emit(name, color, strength):
    m = _newmat(name)
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    _emission_out(nt, color, strength)
    return m


def mat_frost(name="MAT_BG_Alcove_Frost"):
    """Back-lit frosted glass (emission only). Object coords: x across +/-WIN_W/2, y up +/-WIN_H/2.
    Shot 2 sees world z 0..0.22 of it (object y -0.20..-0.01): the ramp runs peach at the sill to pearl at
    the frame top, so the two panes either side of the pier are the brightest, creamiest shapes in frame."""
    m = _newmat(name)
    nt = m.node_tree; N = nt.nodes; g = _G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    x, y = sep.outputs["X"], sep.outputs["Y"]
    hh = WIN_H / 2
    ytop = 0.22 - (WIN_Z0 + WIN_Z1) / 2           # object y at the top of shot 2's frame
    t = g.maprange(y, -hh, ytop, interp="SMOOTHSTEP")
    base = g.mix(WIN_PEACH, WIN_PEARL, t)
    # light-box lamps behind the glass: a soft brighter core in each pane (pearl left, peach right)
    px = PANE_X
    hot = g.vmath("ADD", g.scale((0.07, 0.065, 0.06), g.gauss(x, -px, 0.035, y, ytop - 0.05, 0.10)),
                  g.scale((0.09, 0.055, 0.03), g.gauss(x, px, 0.035, y, ytop - 0.08, 0.10)))
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 40.0; nz.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    grain = g.scale(base, g.math("MULTIPLY", g.math("SUBTRACT", nz.outputs["Fac"], 0.5), 0.05))
    diffuse = g.vmath("ADD", g.vmath("ADD", base, hot), grain)
    # bokeh orbs (condensation drops out of focus): Voronoi 2D F1, 5.5 cm cells
    vo = N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "2D"; vo.feature = "F1"
    vo.inputs["Scale"].default_value = 18.0; vo.inputs["Randomness"].default_value = 0.85
    nt.links.new(tc.outputs["Object"], vo.inputs["Vector"])
    cs = N.new("ShaderNodeSeparateColor"); nt.links.new(vo.outputs["Color"], cs.inputs[0])
    cr, cg, cb = cs.outputs[0], cs.outputs[1], cs.outputs[2]
    rad = g.math("MULTIPLY_ADD", cr, 0.22)
    rad.node.inputs[2].default_value = 0.10
    d = vo.outputs["Distance"]
    disc = g.maprange(d, rad, g.math("SUBTRACT", rad, 0.05))
    rim = g.math("MULTIPLY", g.math("MULTIPLY", g.maprange(d, g.math("SUBTRACT", rad, 0.10),
                                                           g.math("SUBTRACT", rad, 0.02)), disc), 0.35)
    keep = g.math("GREATER_THAN", cg, 0.55)
    orb = g.math("MULTIPLY", g.math("ADD", disc, rim), keep)
    pearl, peach = Vector(ORB_PEARL) * ORB_GAIN, Vector(ORB_PEACH) * ORB_GAIN
    ocol = g.vmath("ADD", tuple(pearl), g.scale(tuple(peach - pearl), cb))
    # orbs only on the panes (the pier hides the centre) and inside the frame
    # (orbs stay >= 0.06 m below the frame top so none sits beside the lid rim)
    mask = g.math("MULTIPLY", g.maprange(g.math("ABSOLUTE", x), PIER_X + 0.005, PIER_X + 0.02),
                  g.maprange(y, ytop - 0.05, ytop - 0.08))
    # (round-1 wiped drop lanes removed: at this focus they read as dark cracks across the panes)
    col = g.vmath("ADD", diffuse, g.scale(ocol, g.math("MULTIPLY", orb, mask)))
    col = g.vmath("MINIMUM", col, (WIN_CLAMP, WIN_CLAMP, WIN_CLAMP))
    _emission_out(nt, col)
    return m


def mat_s1_glow(name="MAT_BG_Alcove_S1Glow"):
    """Frosted light-box card for shot 1: horizontal pearl (camera-left) -> peach (camera-right),
    a little brighter toward the top so the corner glow has a sense of a lit wall, not a flat fill."""
    m = _newmat(name)
    nt = m.node_tree; N = nt.nodes; g = _G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    x, y = sep.outputs["X"], sep.outputs["Y"]
    t = g.maprange(x, -S1_GRAD, S1_GRAD, interp="SMOOTHSTEP")
    col = g.mix(S1_PEARL, S1_PEACH, t)
    v = g.maprange(y, 0.0, S1_Z1, 0.80, 1.05)
    col = g.scale(col, g.math("MULTIPLY", v, S1_STRENGTH))
    _emission_out(nt, col)
    return m


def mat_s3_slot(name="MAT_BG_Alcove_S3Slot"):
    """Recessed light slot: pearl at the top -> peach at the foot (object y 0.01..S3_H-0.01)."""
    m = _newmat(name)
    nt = m.node_tree; N = nt.nodes; g = _G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    t = g.maprange(sep.outputs["Y"], 0.02, 0.16, interp="SMOOTHSTEP")
    col = g.scale(g.mix(S3_SLOT_PEACH, S3_SLOT_PEARL, t), S3_SLOT_STRENGTH)
    _emission_out(nt, col)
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


def build_reeds(coll, mat):
    bm = bmesh.new()
    for a0, a1 in ARCS:
        _reed_arc(bm, R, a0, a1, PITCH, DEPTH, H)
    # window reveal: jambs at every arc end that borders the gap (outer jambs + both pier sides)
    for phi in (GAP[0], ARCS[1][0], ARCS[1][1], GAP[1]):
        rr = WIN_D / math.cos(math.radians(phi - VIEW2)) + 0.004
        v = [bm.verts.new(_pt(R, phi, 0)), bm.verts.new(_pt(rr, phi, 0)),
             bm.verts.new(_pt(rr, phi, H)), bm.verts.new(_pt(R, phi, H))]
        bm.faces.new(v)
    # sill strip under the window
    c = WIN_C - WIN_N * 0.001
    q = [c + WIN_RIGHT * sx * (WIN_W / 2 + 0.01) + Vector((0, 0, z - WIN_C.z)) for sx, z in
         ((-1, 0.0), (1, 0.0), (1, WIN_Z0 + 0.004), (-1, WIN_Z0 + 0.004))]
    bm.faces.new([bm.verts.new(p) for p in q])
    _orient_inward(bm)
    me = bpy.data.meshes.new(P + "Reeds"); bm.to_mesh(me); bm.free()
    me.shade_smooth()
    o = _obj(coll, P + "Reeds", me); o.data.materials.append(mat)
    es = o.modifiers.new("EdgeSplit", "EDGE_SPLIT"); es.split_angle = math.radians(60)
    return o


def _plane(coll, name, mat, w, h, M, y0=None):
    """Quad in object XY (x across +/-w/2, y from y0..y0+h, or centred), placed by matrix M."""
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


def build_window(coll, mat):
    o = _plane(coll, P + "Window", mat, WIN_W, WIN_H, _facing_matrix(WIN_C, WIN_RIGHT, WIN_N))
    assert WIN_N.dot(-Vector((WIN_C.x, WIN_C.y, 0))) > 0
    _emitter_vis(o)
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
    _emitter_vis(o)
    return o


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


def build_s1_glow(ctx, coll):
    """Shot 1: card standing S1_DIST beyond the impact point along the view bearing, facing the camera."""
    sc = ctx.sc
    M, _ = _cam_at(sc, lib_shot_start(1))
    fwd = -(M.to_3x3() @ Vector((0, 0, 1)))
    hdir = Vector((fwd.x, fwd.y, 0)).normalized()
    cam = M.translation
    # impact point = where the view axis meets the lid plane (z ~ 0.13)
    t = (cam.z - 0.13) / max(1e-4, -fwd.z)
    hit = cam + fwd * t
    c = Vector((hit.x, hit.y, 0.0)) + hdir * S1_DIST
    right = Vector((hdir.y, -hdir.x, 0.0))
    o = _plane(coll, P + "S1Glow", mat_s1_glow(), S1_W, S1_Z1 + 0.002,
               _facing_matrix(c, right, -hdir), y0=-0.002)
    _emitter_vis(o, glossy=False, transmission=False)
    return o


def lib_shot_start(shot):
    import lib
    return lib.SHOT_TABLE[shot][0]


def _ray_circle(o, d, r):
    """Horizontal intersection of ray o+t*d (xy only) with circle radius r about the origin (far root)."""
    dx, dy = d.x, d.y
    n = math.hypot(dx, dy); dx /= n; dy /= n
    b = o.x * dx + o.y * dy
    c = o.x * o.x + o.y * o.y - r * r
    t = -b + math.sqrt(max(0.0, b * b - c))
    return Vector((o.x + dx * t, o.y + dy * t, 0.0))


def build_s3(ctx, coll):
    """Shot 3: near reed arc that fills the upper half of the 85 mm frame + pearl light slots."""
    sc = ctx.sc
    bm = bmesh.new()
    _reed_arc(bm, S3_R, S3_ARC[0], S3_ARC[1], S3_PITCH, S3_DEPTH, S3_H)
    _orient_inward(bm)
    me = bpy.data.meshes.new(P + "S3Reeds"); bm.to_mesh(me); bm.free()
    me.shade_smooth()
    o = _obj(coll, P + "S3Reeds", me)
    o.data.materials.append(mat_plaster("MAT_BG_Alcove_S3Plaster", albedo=S3_PLASTER, lift=S3_LIFT,
                                        crest=S3_CREST, spill=S3_SPILL))
    es = o.modifiers.new("EdgeSplit", "EDGE_SPLIT"); es.split_angle = math.radians(60)
    # the arc stands between LGT_S3_FloorWash and the floor it washes: do not let it shadow the floor
    o.visible_shadow = False
    # slots: vertical emissive strips just proud of the reed seams, placed by frame x-fraction
    M, frame = _cam_at(sc, S3_REF_F)
    smat = mat_s3_slot()
    for i, (xf, w) in enumerate(S3_SLOTS):
        org, d = _frame_ray(M, frame, xf, 0.2)
        p = _ray_circle(org, d, S3_R - S3_DEPTH - 0.004)
        inward = (-p).normalized()
        right = Vector((inward.y, -inward.x, 0.0))
        s = _plane(coll, f"{P}S3Slot{i}", smat, w, S3_H - 0.02, _facing_matrix(p, right, inward), y0=0.01)
        _emitter_vis(s)
    # rake for the near arc from camera-left, light-linked to the set only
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
    build_reeds(coll, mat_plaster(albedo=PLASTER_S[shot], lift=LIFT_S[shot], crest=CREST_S[shot],
                                  spill=SPILL[shot]))
    build_window(coll, mat_frost())
    zh, strength = COVE[shot]
    build_cove(coll, mat_emit("MAT_BG_Alcove_Cove", COVE_COL, strength), zh)
    _area(coll, "LGT_BG1_Rake", (-0.62, 0.12, 0.34), (0.30, 0.78, 0.15), 0.30, 0.30, RAKE_S[shot],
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
