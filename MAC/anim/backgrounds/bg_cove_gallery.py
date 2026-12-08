"""MAC ATELIER, shots 12-13: cove-lit gallery wall for the packshot and the end card.

The close is deliberately quiet: one limewash wall 2.7 m behind the podium, joined to the glossy
floor by a soft quarter-cove sweep and grazed from above by a hidden ceiling cove light (warm at
the top of frame, settling into deeper taupe in the cove).
  - SET_BG_cove_gallery_WallCove : one extruded profile, x -3..+3 m: matte floor lip y 2.20-2.45,
                                   quarter cove (centre y 2.45 / z 0.25, r 0.25), wall at y 2.70 to z 1.8.
  - LGT_BG7_CeilingCove          : 5.0 x 0.10 m area strip high above frame (z 1.10) and 30 cm off the
                                   wall, grazing it (top-down falloff over the whole frame height, no
                                   hot band); receiver-linked to BG7, invisible to camera AND glossy.
                                   The plaster carries a painted tone gradient (deeper toward the cove,
                                   up-facing lip a touch deeper still) so the wash settles monotonically
                                   from the lit top into deeper taupe with no bump on the lip.
  - SET_BG_cove_gallery_Slot     : shot 13 only. One slim 4 cm peach light slot at x +0.30, right of the
                                   can, running down the wall and following the cove sweep to the
                                   floor (one unbroken line from frame top to its floor reflection).
                                   Additive emission film (no dark line while it ramps), switches on
                                   f1716-1734. Its bounce on the plaster is shader emission (zero noise);
                                   window_calm-masked for screen x < 0.52 (MAC ENERGY / Coming soon).
In reflections the plaster is seen at keep(z) (GLOSSY_KEEP, like s12.dim_in_reflections): the cove
stays ~full strength near the horizon, the upper wall fades so the frame bottom (tagline) keeps its
natural darkening. The lip's front edge dissolves into the floor over LIP_FADE (no tide-line).
Emitters are seen, never sampled (emission_sampling NONE). Nothing is light-linked except the
cove strip. Floor/world untouched; shot 12's LetterWash / LetterRim and the lifted podium rig are
untouched.
"""
import math

import bmesh
import bpy
from mathutils import Vector

import lib

SHOTS = [12, 13]
P = "SET_BG_cove_gallery_"

# ---- geometry (m)
LIP_Y0, COVE_Y, WALL_Y = 2.20, 2.45, 2.70
LIP_Z = 0.0005
COVE_R = 0.25
WALL_TOP = 1.8
X0, X1 = -3.0, 3.0
ARC_STEPS = 10

# ---- plaster
PLASTER = (0.53, 0.39, 0.29)      # warm limewash (R/B ~1.5 on screen, like the approved taupe world)
LIFT = 0.08                        # limewash glow: Base * LIFT as (unsampled) emission
# limewash tone gradient (painted, like a graded studio sweep): the plaster deepens toward the cove
# so the wall settles monotonically from the lit top into deeper taupe, with no bump on the up-facing lip
GRAD_Z = (0.0, 0.50)               # object Z (== world Z) range of the tone gradient
GRAD_V = (0.42, 1.08)              # albedo/glow multiplier at the cove foot / at the top of frame
UP_DAMP = 0.85                     # up-facing plaster (lip, lower cove) a touch deeper still: it faces the cove light
# the wall seen in the glossy floor: shot 12 keeps its lower third (tagline) as calm and dark at the
# frame bottom as before; shot 13 can carry a little more of the warm wall into the floor
# keep(z): the cove/lip (reflected near the horizon) stays nearly full strength so the floor under the
# wall is not a dark band; the upper wall (reflected toward the frame bottom, where the hot strip
# near the cove light would brighten the tagline zone) fades, restoring the natural edge darkening.
GLOSSY_Z = (0.05, 0.50)
GLOSSY_KEEP = {12: (0.95, 0.15), 13: (0.95, 0.35)}
LIP_FADE = 0.16                    # the lip's front edge melts into the glossy floor over 16 cm

# ---- ceiling cove strip (calibrated, see module notes in apply())
COVE_LOC = (0.0, 2.40, 1.10)       # high and 30 cm off the wall: falloff spans the whole frame, no hot band
COVE_AIM = (0.0, 2.70, 0.25)
COVE_W = 30.0
COVE_COL = (1.0, 0.86, 0.72)

# ---- shot 13 slot
SLOT_X, SLOT_W, SLOT_TOP = 0.30, 0.04, 1.77
SLOT_OFF = 0.003                   # the diffuser sits 3 mm proud of the plaster
SLOT_COL = (1.0, 0.68, 0.48)
SLOT_S = 0.35
SLOT_PROF = (0.02, 0.48, 0.80, 1.0)                  # z0, z1, factor at z0, factor at z1
SPILL_COL = (1.0, 0.70, 0.50)
SPILL_S = 0.035
SPILL_SX = 0.07
CALM_13 = (0.0, 0.52, 0.0, 1.0, 0.10, 0.0)          # window_calm: x0, x1, y0, y1, soft, floor
SLOT_ON = ((1711, 0.0), (1716, 0.0), (1734, 1.0))     # soft switch-on after the cut (global frames)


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
        return n.outputs["Vector"]

    def scale(self, vec, s):
        return self.vmath("SCALE", vec, scale=s)

    def maprange(self, v, f0, f1, t0=0.0, t1=1.0, interp="LINEAR"):
        n = self.N.new("ShaderNodeMapRange"); n.interpolation_type = interp; n.clamp = True
        self._in(n.inputs[0], v); self._in(n.inputs[1], f0); self._in(n.inputs[2], f1)
        self._in(n.inputs[3], t0); self._in(n.inputs[4], t1)
        return n.outputs[0]

    def sep(self, vec):
        n = self.N.new("ShaderNodeSeparateXYZ"); self._in(n.inputs[0], vec)
        return n.outputs[0], n.outputs[1], n.outputs[2]

    def value(self, v):
        n = self.N.new("ShaderNodeValue"); n.outputs[0].default_value = v
        return n.outputs[0]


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


def _key_value(nt, sock, keys, interp="BEZIER"):
    for f, v in keys:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=f)
    ad = nt.animation_data
    if ad and ad.action:
        for fc in lib._fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = interp


def _newmat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    return m


# ------------------------------------------------------------------ materials
def mat_plaster(slot_spill=False, glossy_keep=(0.95, 0.42), name="MAT_BG_CoveGallery_Plaster"):
    """Warm limewash: low-frequency mottle on the base, a whisper of bump, limewash glow as
    unsampled emission, and (shot 13) the slot's soft spill as zero-noise shader emission."""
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
    ox, oy, oz = g.sep(tc.outputs["Object"])          # object sits at the origin: Object == world
    tone = g.maprange(oz, GRAD_Z[0], GRAD_Z[1], GRAD_V[0], GRAD_V[1])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    _, _, nzc = g.sep(geo.outputs["Normal"])
    tone = g.math("MULTIPLY", tone, g.maprange(nzc, 0.0, 1.0, 1.0, UP_DAMP))
    base = g.scale(PLASTER, g.math("MULTIPLY", mott, tone))
    nt.links.new(base, b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.03
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    em = g.scale(base, LIFT)
    on = None
    if slot_spill:
        x, y = ox, oy
        a = g.math("DIVIDE", g.math("SUBTRACT", x, SLOT_X), SPILL_SX)
        gx = g.math("EXPONENT", g.math("MULTIPLY", g.math("MULTIPLY", a, a), -1.0))
        gz = g.maprange(y, LIP_Y0 + 0.05, COVE_Y, 0.0, 1.0, "SMOOTHSTEP")   # fades out on the lip
        on = g.value(0.0)
        s = g.math("MULTIPLY", g.math("MULTIPLY", gx, gz), g.math("MULTIPLY", on, SPILL_S))
        s = g.math("MULTIPLY", s, window_calm(g, *CALM_13))
        em = g.vmath("ADD", em, g.scale(SPILL_COL, s))
    nt.links.new(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    # reflections: the floor/pearl see the wall slightly darker (same idea as s12.dim_in_reflections),
    # so the bottom-centre tagline zone does not gain contrast from a now-lit backdrop
    out = nt.nodes["Material Output"]
    lp = nt.nodes.new("ShaderNodeLightPath")
    keep = g.maprange(oz, GLOSSY_Z[0], GLOSSY_Z[1], glossy_keep[0], glossy_keep[1])
    fac = g.math("MULTIPLY", lp.outputs["Is Glossy Ray"], g.math("SUBTRACT", 1.0, keep))
    dark = nt.nodes.new("ShaderNodeEmission"); dark.inputs["Strength"].default_value = 0.0
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(fac, mx.inputs["Fac"]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(dark.outputs[0], mx.inputs[2])
    # the lip's front edge dissolves into the floor (no crisp tide-line at the horizon)
    a = g.maprange(oy, LIP_Y0, LIP_Y0 + LIP_FADE, 0.0, 1.0, "SMOOTHSTEP")
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    mx2 = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(a, mx2.inputs["Fac"]); nt.links.new(tr.outputs[0], mx2.inputs[1]); nt.links.new(mx.outputs[0], mx2.inputs[2])
    nt.links.new(mx2.outputs[0], out.inputs["Surface"])
    _no_light_sampling(m)
    return m, on


def mat_slot(name="MAT_BG_CoveGallery_Slot"):
    """Light slot as an additive emission film on the plaster: soft fade toward the top, edges a
    touch softer than the core, hard-masked out of the left-half text zone."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    for n in list(nt.nodes):
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    _, _, z = g.sep(tc.outputs["Object"])
    uvx, uvv, _ = g.sep(tc.outputs["UV"])           # u across the 4 cm face, v = metres from the foot
    prof = g.maprange(z, SLOT_PROF[0], SLOT_PROF[1], SLOT_PROF[2], SLOT_PROF[3], "SMOOTHSTEP")   # lit by the same cove: top 1.0 -> horizon 0.8
    # frosted diffuser: the 4 cm face is brightest in the middle, slightly softer at its edges
    edge = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", g.math("POWER", g.math("ABSOLUTE",
                  g.math("SUBTRACT", g.math("MULTIPLY", uvx, 2.0), 1.0)), 2.0), 0.25))
    foot = g.maprange(uvv, 0.0, 0.06, 0.35, 1.0, "SMOOTHSTEP")    # the line eases out at the cove foot
    on = g.value(0.0)
    s = g.math("MULTIPLY", g.math("MULTIPLY", prof, edge), g.math("MULTIPLY", foot, SLOT_S))
    s = g.math("MULTIPLY", g.math("MULTIPLY", s, on), window_calm(g, *CALM_13))
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*SLOT_COL, 1)
    nt.links.new(s, e.inputs["Strength"])
    # additive light film over the plaster: switched off it is invisible (no dark line during the ramp)
    tr = nt.nodes.new("ShaderNodeBsdfTransparent")
    add = nt.nodes.new("ShaderNodeAddShader")
    nt.links.new(tr.outputs[0], add.inputs[0]); nt.links.new(e.outputs[0], add.inputs[1])
    nt.links.new(add.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    _no_light_sampling(m)
    return m, on


# ------------------------------------------------------------------ geometry
def _profile():
    """(y, z) section: floor lip -> quarter cove (tangent to lip and wall) -> vertical wall."""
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
    xs = [X0, 0.0, X1]                           # 2 columns
    rows = [[bm.verts.new((x, y, z)) for x in xs] for (y, z) in prof]
    for r in range(len(rows) - 1):
        for c in range(len(xs) - 1):
            bm.faces.new((rows[r][c], rows[r][c + 1], rows[r + 1][c + 1], rows[r + 1][c]))
    bm.normal_update()
    # normals toward the camera (-Y) on the wall and up on the lip
    bm.faces.ensure_lookup_table()
    ref = bm.faces[len(bm.faces) - 1]
    if ref.normal.y > 0:
        bmesh.ops.reverse_faces(bm, faces=list(bm.faces))
    me = bpy.data.meshes.new(P + "WallCove")
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    me.materials.append(mat)
    o = bpy.data.objects.new(P + "WallCove", me); coll.objects.link(o)
    return o


def build_slot(coll, mat):
    """The slot runs down the wall and follows the cove sweep to its foot: one continuous peach line
    from the top of frame to the floor (offset SLOT_OFF along the surface normal)."""
    prof = [p for p in _profile()[1:] if p[1] <= SLOT_TOP + 1e-6]          # cove foot -> wall
    prof = prof + [(WALL_Y, SLOT_TOP)]
    pts = []
    for i, (y, z) in enumerate(prof):
        if z <= COVE_R + 1e-6 and y < WALL_Y - 1e-6:                        # on the arc: radial normal
            n = Vector((0.0, COVE_Y - y, COVE_R - z)).normalized()
        else:
            n = Vector((0.0, -1.0, 0.0))
        pts.append(Vector((0.0, y, z)) + n * SLOT_OFF)
    w = SLOT_W / 2
    verts, faces, vs = [], [], [0.0]
    for i in range(1, len(pts)):
        vs.append(vs[-1] + (pts[i] - pts[i - 1]).length)
    for p in pts:
        verts += [(SLOT_X - w, p.y, p.z), (SLOT_X + w, p.y, p.z)]
    for i in range(len(pts) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    me = bpy.data.meshes.new(P + "Slot")
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            vi = me.loops[li].vertex_index
            uv.data[li].uv = (vi % 2, vs[vi // 2])
    me.update()
    # face the room (-Y / up)
    if me.polygons[len(me.polygons) - 1].normal.y > 0:
        me.flip_normals()
    me.shade_smooth()
    me.materials.append(mat)
    o = bpy.data.objects.new(P + "Slot", me); coll.objects.link(o)
    _emitter_vis(o)
    return o


# ------------------------------------------------------------------ entry point
def apply(ctx, shot):
    """Calibration (640x360 16 spp, sRGB luma of 7-px columns): wall in the gaps (shot 12, x 95 %)
    150 at the top of frame falling monotonically to ~105-97 at the cove foot; shot 13 left edge
    151 -> 110 (cove top) -> 95 (cove foot), floor under the wall ~75 (as MAC_BG=off). Wall R/B 1.61
    (approved world 1.52). Shot 12 bottom 10 % within -4 luma of MAC_BG=off and darkening toward the
    edge. Can body changes < 0.05 %. Slot peak sRGB (210,172,142) near the top, ~0.9x at the horizon."""
    coll = _coll("BG7")
    plaster, spill_on = mat_plaster(slot_spill=(shot == 13), glossy_keep=GLOSSY_KEEP[shot])
    build_wall(coll, plaster)
    _area(coll, "LGT_BG7_CeilingCove", COVE_LOC, COVE_AIM, 5.0, 0.10, COVE_W, COVE_COL,
          receivers=coll, glossy=False)
    if shot == 13:
        smat, slot_on = mat_slot()
        build_slot(coll, smat)
        _key_value(plaster.node_tree, spill_on, SLOT_ON)
        _key_value(smat.node_tree, slot_on, SLOT_ON)
    s, _, _ = lib.SHOT_TABLE[shot]
    ctx.sc.frame_set(s)
