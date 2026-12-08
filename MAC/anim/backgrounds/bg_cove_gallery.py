"""MAC ATELIER, shots 12-13: cove-lit gallery wall with a LIT PORTAL (rectilinear light reveals).

One limewash wall 2.7 m behind the podium, joined to the glossy floor by a soft quarter-cove sweep
and grazed from above by a hidden ceiling cove light. Inlaid in the plaster: a rectilinear portal of
slim cream-peach light reveals (two jambs + a lintel). The jambs run down the wall AND follow the cove
sweep to the floor, so each lands as a lit foot on the sweep with its reflection in the glossy floor.
Rectilinear, limewash, frame-not-arch: deliberately unlike the travertine halo apse of shots 10-11.
  - SET_BG_cove_gallery_WallCove : one extruded profile, x -3..+3 m: matte floor lip y 2.20-2.45,
                                   quarter cove (centre y 2.45 / z 0.25, r 0.25), wall at y 2.70 to z 1.8.
  - LGT_BG7_CeilingCove          : 5.0 x 0.10 m area strip high above frame (z 1.10), 30 cm off the wall;
                                   receiver-linked to BG7, invisible to camera AND glossy. The plaster carries
                                   a painted tone gradient (GRAD_V, deeper toward the cove).
  - SET_BG_cove_gallery_PortalJambL/R, _PortalLintel : additive emission films 3 mm proud of the plaster
                                   (MAT_BG_CoveGallery_PortalLine), never light-sampled. Their light on
                                   the plaster (lintel down-wash, jamb grazing spill) is zero-noise shader
                                   emission in the plaster. In the floor they are seen at a height-faded
                                   strength (LINE_GLOSSY): full near the horizon, faint toward the frame bottom.
  Shot 12 (85 mm f/2.8 from y -1.30, letters at y 1.90 hide most of the wall): NO frame-edge lintel. Two
       TALL reveals at x +-0.55 (screen x ~0.17 / ~0.83, inside title-safe) placed where the letters leave
       the wall visible: the left one in the M's lower notch, the right one through the open mouth of the C;
       both rise past the letter tops to the frame top. A sill reveal on the cove sweep (z 0.065) runs from
       each jamb's foot inward and fades out at |x| 0.27-0.45 (nothing crosses behind the can): two lit corner
       brackets peeking around the letters, plus long reflections in the glossy floor under the baselines.
       Wide grazing spill (jamb sigma 0.13) lifts the C mouth / M notch; between the reveals the plaster is a
       deeper niche tone (0.80). Plaster top GRAD_V 0.75 and a softer ceiling cove (20 W): no hot top band.
       Ignites with the letters' rise (f1592 -> f1618).
  Shot 13 (85 mm f/4, can on the right third): a NARROW recessed niche centred on the can (the can projects
       to wall x ~0.07): jambs at x -0.18 / +0.32 (screen x ~0.54 / ~0.85), a slim lintel at z 0.452
       (screen y ~3 %, >= 25 px of plain plaster above the tab at 360p), niche interior a deeper limewash
       (0.76) washed down from the lintel. Everything at screen x < 0.50 (MAC ENERGY / Coming soon) is
       window_calm-masked. Opens at 0.70 on the cut and is full by f1721.
In reflections the plaster is seen at keep(z) (GLOSSY_KEEP, like s12.dim_in_reflections). The lip's front
edge dissolves into the floor over LIP_FADE (no tide-line). Floor/world untouched; shot 12's LetterWash /
LetterRim and the lifted podium rig are untouched.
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
GRAD_V = {12: (0.42, 0.75), 13: (0.42, 1.08)}   # albedo/glow multiplier at the cove foot / top of frame
                                   # (shot 12: top back near the old value so the letters + portal carry it)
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
COVE_W = {12: 20.0, 13: 30.0}
COVE_COL = (1.0, 0.86, 0.72)

# ---- lit portal: a rectilinear frame of slim peach light reveals inlaid in the plaster (two jambs
# that run down the wall AND follow the cove sweep to the floor, joined by a lintel). Shot 12: a wide
# portal that frames the giant letters (lintel above the letter tops, jambs in the side gaps); shot 13:
# a narrow recessed niche behind / right of the can (the end-card text keeps the calm left half).
LINE_OFF = 0.003                   # the diffusers sit 3 mm proud of the plaster
LINE_COL = (1.0, 0.76, 0.56)       # cream-peach (#FFDCBA family): reads against the peach letter faces
SPILL_COL = (1.0, 0.72, 0.52)
PORTAL = {
    #        jamb x            lintel z  width  line S  wash S  wash sigma  jamb S  jamb sigma  niche tone  lintel
    # shot 12: two TALL reveals (no lintel, they rise past the frame top) placed where the giant letters
    # leave the wall visible: right one through the open mouth of the C, left one in the M's lower notch
    12: dict(xs=(-0.55, 0.55), top=0.62, w=0.06, s=0.95, wash=0.0, wsig=0.10, jamb=0.16, jsig=0.13, niche=0.80,
             lintel=False),
    # shot 13: a narrow niche centred on the can (can -> wall x ~0.07), lintel high with air above the tab
    13: dict(xs=(-0.18, 0.32), top=0.452, w=0.045, s=0.50, wash=0.09, wsig=0.14, jamb=0.05, jsig=0.07, niche=0.76,
             lintel=True),
}
# shot 12 sill: a lit reveal along the cove sweep (z SILL_Z) from each jamb's foot inward; it fades out
# toward the centre (|x| SILL_FADE) so nothing crosses behind the can. With the jambs it reads as two lit
# corner brackets peeking around the letters (M's lower notch, the C's mouth) and as a horizon line in
# the glossy floor under the letter baselines.
SILL = {12: dict(z=0.065, w=0.045, fade=(0.27, 0.45), spill=0.10, ssig=0.06)}
LINE_PROF = (0.02, 0.40, 0.85, 1.0)                  # z0, z1, factor at z0, factor at z1 (a touch softer on the sweep)
LINE_GLOSSY = {12: (0.05, 0.30, 1.0, 0.25), 13: (0.08, 0.40, 1.0, 0.30)}   # z0, z1, keep at z0, keep at z1
CALM_13 = (0.0, 0.50, 0.0, 1.0, 0.06, 0.0)          # window_calm: x0, x1, y0, y1, soft, floor
LINE_ON = {12: ((1592, 0.0), (1600, 0.15), (1618, 1.0)),      # ignites with the letters' rise
           13: ((1710, 0.70), (1721, 1.0))}                    # end card opens on the design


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
def _smooth_box(g, v, a, b, e):
    """~1 for a < v < b with soft edges of half-width e."""
    return g.math("MULTIPLY", g.maprange(v, a - e, a + e, 0.0, 1.0, "SMOOTHSTEP"),
                  g.maprange(v, b - e, b + e, 1.0, 0.0, "SMOOTHSTEP"))


def _gauss(g, v, c, sig):
    a = g.math("DIVIDE", g.math("SUBTRACT", v, c), sig)
    return g.math("EXPONENT", g.math("MULTIPLY", g.math("MULTIPLY", a, a), -1.0))


def mat_plaster(shot, name="MAT_BG_CoveGallery_Plaster"):
    """Warm limewash: low-frequency mottle on the base, a whisper of bump, limewash glow as
    unsampled emission, the portal's niche tone and the portal's light on the plaster (lintel down-wash
    and jamb spill) as zero-noise shader emission."""
    P_ = PORTAL[shot]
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
    gv = GRAD_V[shot]
    tone = g.maprange(oz, GRAD_Z[0], GRAD_Z[1], gv[0], gv[1])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    _, _, nzc = g.sep(geo.outputs["Normal"])
    tone = g.math("MULTIPLY", tone, g.maprange(nzc, 0.0, 1.0, 1.0, UP_DAMP))
    # portal masks
    x0, x1 = P_["xs"]; top = P_["top"]
    lipf = g.maprange(oy, LIP_Y0 + 0.05, COVE_Y, 0.0, 1.0, "SMOOTHSTEP")         # nothing on the lip
    inx = _smooth_box(g, ox, x0, x1, 0.015)
    below = g.maprange(oz, top + 0.01, top - 0.01, 0.0, 1.0, "SMOOTHSTEP")
    if P_["niche"] < 1.0:      # the niche inside the frame is a deeper limewash (reads as a recess)
        nmask = g.math("MULTIPLY", g.math("MULTIPLY", inx, below), lipf)
        tone = g.math("MULTIPLY", tone, g.maprange(nmask, 0.0, 1.0, 1.0, P_["niche"]))
    base = g.scale(PLASTER, g.math("MULTIPLY", mott, tone))
    nt.links.new(base, b.inputs["Base Color"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.03
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    em = g.scale(base, LIFT)
    # the portal's own light on the plaster: the lintel washes down into the frame (gaussian, wide
    # below / tight above), each jamb grazes a soft band either side; both scale with the switch
    d = g.math("SUBTRACT", top, oz)                                           # > 0 below the lintel
    sig = g.math("ADD", 0.025, g.math("MULTIPLY", g.math("GREATER_THAN", d, 0.0), P_["wsig"] - 0.025))
    a = g.math("DIVIDE", d, sig)
    wash = g.math("EXPONENT", g.math("MULTIPLY", g.math("MULTIPLY", a, a), -1.0))
    wash = g.math("MULTIPLY", g.math("MULTIPLY", wash, _smooth_box(g, ox, x0, x1, 0.05)), P_["wash"])
    jz = g.maprange(oz, top + 0.04, top, 0.0, 1.0, "SMOOTHSTEP")
    jam = g.math("ADD", _gauss(g, ox, x0, P_["jsig"]), _gauss(g, ox, x1, P_["jsig"]))
    jam = g.math("MULTIPLY", g.math("MULTIPLY", jam, jz), P_["jamb"])
    on = g.value(0.0)
    lit = g.math("ADD", wash, jam)
    if shot in SILL:
        S_ = SILL[shot]
        sx = g.maprange(g.math("ABSOLUTE", ox), S_["fade"][0], S_["fade"][1], 0.0, 1.0, "SMOOTHSTEP")
        sx = g.math("MULTIPLY", sx, g.maprange(g.math("ABSOLUTE", ox), x1 + 0.02, x1 - 0.02, 0.0, 1.0, "SMOOTHSTEP"))
        lit = g.math("ADD", lit, g.math("MULTIPLY", g.math("MULTIPLY", _gauss(g, oz, S_["z"], S_["ssig"]), sx),
                                        S_["spill"]))
    sp = g.math("MULTIPLY", g.math("MULTIPLY", lit, lipf), on)
    if shot == 13:
        sp = g.math("MULTIPLY", sp, window_calm(g, *CALM_13))
    em = g.vmath("ADD", em, g.scale(SPILL_COL, sp))
    nt.links.new(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    # reflections: the floor/pearl see the wall slightly darker (same idea as s12.dim_in_reflections),
    # so the bottom-centre tagline zone does not gain contrast from a now-lit backdrop
    out = nt.nodes["Material Output"]
    lp = nt.nodes.new("ShaderNodeLightPath")
    gk = GLOSSY_KEEP[shot]
    keep = g.maprange(oz, GLOSSY_Z[0], GLOSSY_Z[1], gk[0], gk[1])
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


def mat_line(shot, name="MAT_BG_CoveGallery_PortalLine"):
    """Portal light reveal as an additive emission film on the plaster (frosted diffuser: core a touch
    brighter than its edges), a touch softer down the cove sweep, easing out at the cove foot; seen
    in the glossy floor near the horizon only (fades with height, so the frame bottom stays calm)."""
    P_ = PORTAL[shot]
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    for n in list(nt.nodes):
        if n.bl_idname == "ShaderNodeBsdfPrincipled":
            nt.nodes.remove(n)
    tc = nt.nodes.new("ShaderNodeTexCoord")
    _, _, z = g.sep(tc.outputs["Object"])
    uvx, uvv, _ = g.sep(tc.outputs["UV"])           # u across the face, v = metres along the line
    prof = g.maprange(z, LINE_PROF[0], LINE_PROF[1], LINE_PROF[2], LINE_PROF[3], "SMOOTHSTEP")
    edge = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", g.math("POWER", g.math("ABSOLUTE",
                  g.math("SUBTRACT", g.math("MULTIPLY", uvx, 2.0), 1.0)), 2.0), 0.30))
    foot = g.maprange(z, 0.0, 0.05, 0.35, 1.0, "SMOOTHSTEP")      # the line eases out at the cove foot
    on = g.value(0.0)
    s = g.math("MULTIPLY", g.math("MULTIPLY", prof, edge), g.math("MULTIPLY", foot, P_["s"]))
    s = g.math("MULTIPLY", s, on)
    if shot in SILL:
        ox_, _, _ = g.sep(tc.outputs["Object"])
        s = g.math("MULTIPLY", s, g.maprange(g.math("ABSOLUTE", ox_), SILL[shot]["fade"][0], SILL[shot]["fade"][1],
                                             0.0, 1.0, "SMOOTHSTEP"))
    if shot == 13:
        s = g.math("MULTIPLY", s, window_calm(g, *CALM_13))
    lg = LINE_GLOSSY[shot]
    lp = nt.nodes.new("ShaderNodeLightPath")
    keep = g.maprange(z, lg[0], lg[1], lg[2], lg[3], "SMOOTHSTEP")
    s = g.math("MULTIPLY", s, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", lp.outputs["Is Glossy Ray"],
                                                                 g.math("SUBTRACT", 1.0, keep))))
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*LINE_COL, 1)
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


def _strip(coll, mat, name, verts, uvs):
    """Quad strip from vertex pairs; uvs per vertex (u across, v along)."""
    faces = [(2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2) for i in range(len(verts) // 2 - 1)]
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    uv = me.uv_layers.new(name="UVMap")
    for poly in me.polygons:
        for li in poly.loop_indices:
            uv.data[li].uv = uvs[me.loops[li].vertex_index]
    me.update()
    if me.polygons[len(me.polygons) - 1].normal.y > 0:     # face the room (-Y / up)
        me.flip_normals()
    me.shade_smooth()
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    _emitter_vis(o)
    return o


def build_jamb(coll, mat, name, x, w, top):
    """A jamb runs down the wall and follows the cove sweep to its foot: one continuous line from
    the lintel to the floor (offset LINE_OFF along the surface normal)."""
    prof = [p for p in _profile()[1:] if p[1] <= top + 1e-6] + [(WALL_Y, top)]   # cove foot -> lintel
    pts = []
    for (y, z) in prof:
        if z <= COVE_R + 1e-6 and y < WALL_Y - 1e-6:                        # on the arc: radial normal
            n = Vector((0.0, COVE_Y - y, COVE_R - z)).normalized()
        else:
            n = Vector((0.0, -1.0, 0.0))
        pts.append(Vector((0.0, y, z)) + n * LINE_OFF)
    vs = [0.0]
    for i in range(1, len(pts)):
        vs.append(vs[-1] + (pts[i] - pts[i - 1]).length)
    verts, uvs = [], []
    for p, v in zip(pts, vs):
        verts += [(x - w / 2, p.y, p.z), (x + w / 2, p.y, p.z)]
        uvs += [(0.0, v), (1.0, v)]
    return _strip(coll, mat, name, verts, uvs)


def build_lintel(coll, mat, name, x0, x1, z, w):
    """Horizontal reveal between the jambs' inner edges (no overlap: the film is additive)."""
    y = WALL_Y - LINE_OFF
    verts = [(x0, y, z - w / 2), (x0, y, z + w / 2), (x1, y, z - w / 2), (x1, y, z + w / 2)]
    uvs = [(0.0, 0.0), (1.0, 0.0), (0.0, x1 - x0), (1.0, x1 - x0)]
    return _strip(coll, mat, name, verts, uvs)


def build_sill(coll, mat, name, x0, x1, zc, w):
    """Horizontal reveal ON the cove sweep at height zc (band +-w/2 measured along the arc), offset
    LINE_OFF along the radial normal; split into 3 columns so the x fade has vertices to ride on."""
    def arc_pt(z):
        a = math.asin(max(-1.0, min(1.0, (z - COVE_R) / COVE_R)))
        y, zz = COVE_Y + COVE_R * math.cos(a), COVE_R + COVE_R * math.sin(a)
        n = Vector((0.0, COVE_Y - y, COVE_R - zz)).normalized()
        return Vector((0.0, y, zz)) + n * LINE_OFF
    lo, hi = arc_pt(zc - w / 2), arc_pt(zc + w / 2)
    xs = [x0 + (x1 - x0) * i / 12 for i in range(13)]
    verts, uvs = [], []
    for x in xs:                       # pairs (lo, hi) along x: u across the band, v = metres along x
        verts += [(x, lo.y, lo.z), (x, hi.y, hi.z)]
        uvs += [(0.0, x - x0), (1.0, x - x0)]
    return _strip(coll, mat, name, verts, uvs)


# ------------------------------------------------------------------ entry point
def apply(ctx, shot):
    coll = _coll("BG7")
    plaster, spill_on = mat_plaster(shot)
    build_wall(coll, plaster)
    _area(coll, "LGT_BG7_CeilingCove", COVE_LOC, COVE_AIM, 5.0, 0.10, COVE_W[shot], COVE_COL,
          receivers=coll, glossy=False)
    P_ = PORTAL[shot]
    lmat, line_on = mat_line(shot)
    (xa, xb), w, top = P_["xs"], P_["w"], P_["top"]
    build_jamb(coll, lmat, P + "PortalJambL", xa, w, top + w / 2)
    build_jamb(coll, lmat, P + "PortalJambR", xb, w, top + w / 2)
    if P_["lintel"]:
        build_lintel(coll, lmat, P + "PortalLintel", xa + w / 2, xb - w / 2, top, w)
    if shot in SILL:
        build_sill(coll, lmat, P + "PortalSill", xa + w / 2, xb - w / 2, SILL[shot]["z"], SILL[shot]["w"])
    _key_value(plaster.node_tree, spill_on, LINE_ON[shot])
    _key_value(lmat.node_tree, line_on, LINE_ON[shot])
    s, _, _ = lib.SHOT_TABLE[shot]
    ctx.sc.frame_set(s)
