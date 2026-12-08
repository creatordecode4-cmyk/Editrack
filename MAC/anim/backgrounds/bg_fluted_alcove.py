"""MAC ATELIER, shots 1-3: fluted plaster alcove with a frosted condensation window.

World-fixed set around the can axis (the can stands at the origin in shots 1-3):
  - SET_BG_fluted_alcove_Reeds : arc of convex limewash reeds, R 0.85 m, H 0.45 m, 60 mm pitch,
                                 phi -50..+130 deg (bearing from +Y toward +X), open for the window
                                 at phi +3.5..+24.5 (shot 2's final view axis, bearing 14 deg).
  - SET_BG_fluted_alcove_Window: frosted, back-lit condensation light-box 0.32 x 0.43 m with
                                 shader bokeh orbs and two wiped drop lanes (emission only).
  - SET_BG_fluted_alcove_Cove  : thin peach cove LED ribbon along the reed foot (emission only).
  - LGT_BG1_Rake               : small area light raking the reeds from the key side
                                 (receiver-linked to BG1, invisible to camera and glossy).
The cove's bounce on the plaster is shader emission (zero noise). Emitters are seen, never sampled.

Calibrated offline (EXR patch means / PNG stats, 16 spp): at f206 the reeds read linear lum ~0.20-0.25
(R>G>B), the window 0.20-0.28 (brighter outer sides + frosted edge so the pane reads) with orbs <= 0.46,
the cove peak 0.49. Shot 3 (f264): reed field above the band sRGB ~90-110, the soft cove band ~160,
R/B ~1.35; LGT_S3_FloorWash is light-link-excluded from the set.
The can body changes < 1 % (f206) and < 3 % (shot 1 lid). Cost ~ +0.05-0.4 s/frame at 480x270 8 spp.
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
DEPTH = 0.018      # reed bulge (spec 14 mm; 18 mm gives each reed a clearer rounded roll)
SEG = 10
ARCS = [(-50.0, 3.5), (24.5, 130.0)]          # deg; the gap holds the window
WIN_C = Vector((0.208, 0.834, 0.235))
WIN_W, WIN_H = 0.32, 0.43
WIN_RIGHT = Vector((0.970, -0.242, 0.0))
WIN_N = Vector((-0.242, -0.970, 0.0))
COVE_R = 0.830
RAKE_W = 4.2       # calibrated: ~+0.1 linear on the reeds at f206 (formula start value 1.2 W gave +0.03)
PLASTER = (0.315, 0.215, 0.173)   # calibrated albedo: the base rig alone lights the reeds to K ~0.7
LIFT = 0.05                       # limewash glow (Base * LIFT as emission)
# cove ribbon (height m, emission strength) per shot. In shot 3 the ribbon sits 6-30 % down the frame
# (f210-f298), defocused: it makes a soft warm horizon band (sRGB ~160) that backlights the plume.
# Taller + dimmer than a 2 cm line (same flux) so the defocused ribbon does not turn grainy at low spp.
COVE = {1: (0.008, 0.75), 2: (0.008, 0.75), 3: (0.035, 0.60)}
# cove-LED bounce painted into the plaster: amplitude * exp(-(z/width)^2)
# Shot 3's frame meets the reed foot at z 0..0.06 (exactly the spill peak), so there the spill is
# cut and tightened and the lift dropped: the cove ribbon is the only bright element (AD fix).
SPILL = {1: (0.12, 0.05), 2: (0.12, 0.05), 3: (0.035, 0.02)}
LIFT_S = {1: LIFT, 2: LIFT, 3: 0.02}
SPILL_COL = (1.0, 0.62, 0.42)
CORNER_GLOW = (0.06, 0.05, 0.042)   # window outer-side warmth (linear add)
EDGE_GLOW = (0.10, 0.09, 0.08)      # frosted pane edge
EDGE_W = 0.012
# shot lights that must not touch the set (they light the product / floor only)
# (LGT_S3_FloorWash is a 0.6 m peach area 8 cm inside the reeds: it washed the whole alcove orange.)
EXCLUDE = {3: ["LGT_S3_FloorWash"]}
RAKE_S = {1: RAKE_W, 2: RAKE_W, 3: 3.6}
# shot 3 sees only a defocused field of plaster + cove: slightly less orange albedo/LED keeps R/B ~1.35
PLASTER_S = {1: PLASTER, 2: PLASTER, 3: (0.29, 0.215, 0.18)}
COVE_COL = {1: (1.0, 0.66, 0.47), 2: (1.0, 0.66, 0.47), 3: (1.0, 0.74, 0.60)}


# ------------------------------------------------------------------ small helpers (module-local)
def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _obj(coll, name, me):
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _emitter_vis(o):
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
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
        return n.outputs["Vector"] if op != "LENGTH" else n.outputs["Value"]

    def scale(self, vec, s):
        return self.vmath("SCALE", vec, scale=s)

    def maprange(self, v, f0, f1, t0=0.0, t1=1.0, interp="LINEAR"):
        n = self.N.new("ShaderNodeMapRange"); n.interpolation_type = interp; n.clamp = True
        self._in(n.inputs[0], v); self._in(n.inputs[1], f0); self._in(n.inputs[2], f1)
        self._in(n.inputs[3], t0); self._in(n.inputs[4], t1)
        return n.outputs[0]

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


def mat_plaster(name="MAT_BG_Alcove_Plaster", albedo=PLASTER, lift=LIFT, spill=(0.12, 0.05), spill_col=SPILL_COL):
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.80
    b.inputs["Specular IOR Level"].default_value = 0.30
    tc = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 6.0
    nz.inputs["Detail"].default_value = 3.0
    nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
    mott = g.maprange(nz.outputs["Fac"], 0.0, 1.0, 0.93, 1.04)
    base = g.scale(albedo, mott)
    nt.links.new(base, b.inputs["Base Color"])
    # emission: lift (limewash glow) + cove LED bounce, Object Z == world z (object at origin)
    sep = nt.nodes.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    amp, width = spill
    zz = g.math("DIVIDE", sep.outputs["Z"], width)
    sp = g.math("EXPONENT", g.math("MULTIPLY", g.math("MULTIPLY", zz, zz), -1.0))
    em = g.vmath("ADD", g.scale(base, lift), g.scale(tuple(c * amp for c in spill_col), sp))
    nt.links.new(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    _no_light_sampling(m)          # the lift/spill is seen, never sampled as a light (no noise)
    return m


def mat_cove(name="MAT_BG_Alcove_Cove", strength=0.75, color=(1.0, 0.66, 0.47)):
    m = _newmat(name)
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission")
    e.inputs["Color"].default_value = (*color, 1); e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def mat_frost(name="MAT_BG_Alcove_Frost", base_top=(0.33, 0.25, 0.20)):
    """Back-lit frosted condensation glass (emission only). Object coords: x across +/-0.16, y up +/-0.215."""
    m = _newmat(name)
    nt = m.node_tree; N = nt.nodes; g = _G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); nt.links.new(tc.outputs["Object"], sep.inputs[0])
    x, y = sep.outputs["X"], sep.outputs["Y"]
    # base gradient (bottom -> top)
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0.22, 0.165, 0.135, 1)
    rp.color_ramp.elements[1].color = (*base_top, 1)
    nt.links.new(g.maprange(y, -0.215, 0.215), rp.inputs["Fac"])
    base = rp.outputs["Color"]
    # light hotspots behind the glass: peach (right/high) + pearl (left)
    hot = g.vmath("ADD", g.scale((0.16, 0.08, 0.045), g.gauss(x, 0.08, 0.09, y, 0.08, 0.12)),
                  g.scale((0.07, 0.065, 0.06), g.gauss(x, -0.09, 0.07, y, 0.10, 0.08)))
    # frost grain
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
    keep = g.math("GREATER_THAN", cg, 0.60)
    orb = g.math("MULTIPLY", g.math("ADD", disc, rim), keep)
    pearl, peach = Vector((0.26, 0.24, 0.22)), Vector((0.30, 0.18, 0.12))
    ocol = g.vmath("ADD", pearl, g.scale(tuple(peach - pearl), cb))
    mask = g.math("MULTIPLY", g.maprange(g.math("ABSOLUTE", x), 0.07, 0.12), g.maprange(y, 0.17, 0.12))
    # wiped drop lanes (clear glass where two drops ran down)
    wob = g.math("MULTIPLY", g.math("SINE", g.math("MULTIPLY", y, 60.0)), 0.003)
    lanes = None
    for xi, wi, yt in ((-0.115, 0.009, 0.20), (0.125, 0.008, 0.12)):
        dx = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("SUBTRACT", x, xi), wob))
        ln = g.math("MULTIPLY", g.maprange(dx, wi, 0.0, interp="SMOOTHSTEP"), g.maprange(y, yt, yt - 0.02))
        lanes = ln if lanes is None else g.math("MAXIMUM", lanes, ln)
    inv_l = g.math("SUBTRACT", 1.0, lanes)
    # pane read: warmer glow toward the outer sides (light-box lamps behind the frame) + a thin
    # bright frosted edge where the glass meets the jamb
    corner = g.maprange(g.math("ABSOLUTE", x), 0.085, 0.15, interp="SMOOTHSTEP")
    edist = g.math("MINIMUM", g.math("SUBTRACT", 0.16, g.math("ABSOLUTE", x)),
                   g.math("SUBTRACT", 0.215, g.math("ABSOLUTE", y)))
    edge = g.maprange(edist, EDGE_W, 0.0, interp="SMOOTHSTEP")
    diffuse = g.vmath("ADD", diffuse, g.vmath("ADD", g.scale(CORNER_GLOW, corner), g.scale(EDGE_GLOW, edge)))
    col = g.vmath("ADD", g.scale(diffuse, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", lanes, 0.25))),
                  g.scale(ocol, g.math("MULTIPLY", g.math("MULTIPLY", orb, mask), inv_l)))
    col = g.vmath("MINIMUM", col, (0.62, 0.62, 0.62))
    e = N.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = 1.0
    nt.links.new(col, e.inputs["Color"])
    nt.links.new(e.outputs[0], N["Material Output"].inputs["Surface"])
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


def build_reeds(coll, mat):
    bm = bmesh.new()
    for a0, a1 in ARCS:
        n = max(1, round(R * math.radians(a1 - a0) / PITCH))
        cols = []
        for i in range(n * SEG + 1):
            u = (i % SEG) / SEG
            if i == n * SEG:
                u = 1.0
            phi = a0 + (a1 - a0) * i / (n * SEG)
            r = R - DEPTH * math.sqrt(max(0.0, 1.0 - (2 * u - 1) ** 2))
            cols.append((bm.verts.new(_pt(r, phi, 0.0)), bm.verts.new(_pt(r, phi, H))))
            if i % SEG == 0 and 0 < i < n * SEG:
                # duplicate seam column so each reed is its own smooth surface (crease between reeds)
                cols.append((bm.verts.new(_pt(r, phi, 0.0)), bm.verts.new(_pt(r, phi, H))))
        k = 0
        while k < len(cols) - 1:
            (b0, t0), (b1, t1) = cols[k], cols[k + 1]
            if (b0.co - b1.co).length > 1e-7:
                bm.faces.new((b0, b1, t1, t0))
            k += 1
    # window reveal: jambs at the gap ends + a sill strip under the window
    plane_d = WIN_C.xy.length
    for phi in (ARCS[0][1], ARCS[1][0]):
        rr = plane_d / math.cos(math.radians(phi - 14.0)) + 0.004
        v = [bm.verts.new(_pt(R, phi, 0)), bm.verts.new(_pt(rr, phi, 0)),
             bm.verts.new(_pt(rr, phi, H)), bm.verts.new(_pt(R, phi, H))]
        bm.faces.new(v)
    zb = WIN_C.z - WIN_H / 2
    c = WIN_C - WIN_N * 0.001
    q = [c + WIN_RIGHT * sx * (WIN_W / 2 + 0.01) + Vector((0, 0, z - WIN_C.z)) for sx, z in
         ((-1, 0.0), (1, 0.0), (1, zb + 0.004), (-1, zb + 0.004))]
    bm.faces.new([bm.verts.new(p) for p in q])
    _orient_inward(bm)
    me = bpy.data.meshes.new(P + "Reeds"); bm.to_mesh(me); bm.free()
    me.shade_smooth()
    o = _obj(coll, P + "Reeds", me); o.data.materials.append(mat)
    es = o.modifiers.new("EdgeSplit", "EDGE_SPLIT"); es.split_angle = math.radians(60)
    return o


def build_window(coll, mat):
    w, h = WIN_W / 2, WIN_H / 2
    me = bpy.data.meshes.new(P + "Window")
    me.from_pydata([(-w, -h, 0), (w, -h, 0), (w, h, 0), (-w, h, 0)], [], [(0, 1, 2, 3)])
    o = _obj(coll, P + "Window", me); o.data.materials.append(mat)
    M = Matrix((WIN_RIGHT, Vector((0, 0, 1)), WIN_N)).transposed().to_4x4()
    M.translation = WIN_C
    o.matrix_world = M
    assert WIN_N.dot(-Vector((WIN_C.x, WIN_C.y, 0))) > 0
    _emitter_vis(o)
    return o


def build_cove(coll, mat, zh):
    bm = bmesh.new()
    for a0, a1 in ARCS:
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


# ------------------------------------------------------------------ entry
def apply(ctx, shot):
    sc = ctx.sc
    keep_f = sc.frame_current
    coll = _coll("BG1")
    build_reeds(coll, mat_plaster(albedo=PLASTER_S.get(shot, PLASTER), lift=LIFT_S.get(shot, LIFT),
                                     spill=SPILL.get(shot, (0.12, 0.05))))
    build_window(coll, mat_frost())
    zh, strength = COVE.get(shot, (0.008, 0.75))
    build_cove(coll, mat_cove(strength=strength, color=COVE_COL.get(shot, (1.0, 0.66, 0.47))), zh)
    _area(coll, "LGT_BG1_Rake", (-0.62, 0.12, 0.34), (0.30, 0.78, 0.15), 0.30, 0.30, RAKE_S.get(shot, RAKE_W),
          (1.0, 0.93, 0.86), receivers=coll, glossy=False)
    for ln in EXCLUDE.get(shot, []):
        o = bpy.data.objects.get(ln)
        if o is not None and o.type == "LIGHT":
            _exclude_from(o, coll)
    sc.frame_set(keep_f)
