"""MAC ATELIER, shots 6-7: a floating dodecagonal plaster rotunda of arched light-windows.

World-fixed set centred on the hang point (the can floats at the origin, base z ~0.5, in shots 6-7):
  - SET_BG_arched_rotunda_Facet00..11 : 12 linked duplicates of one facet slab (1.42 x 4.2 x 0.30 m,
        z -1.6..2.6), inner face at apothem 2.60 m, facet centres at phi_k = 16.5 + 30k deg + ROT[shot]
        (bearing from +Y toward +X). Each facet is pierced by one round-headed opening (0.56 m wide,
        sill z -0.45, spring z 0.22, crown z 0.50). The slab is built from a 2D curve with a hole (no
        booleans), plus a 0.04 m proud impost band at the spring line and a 0.06 m sill ledge, so the
        arches read as windows in a thick wall. The reveal faces carry MAT_BG_Rotunda_Reveal: darker
        at the wall face (0.72x), glowing warmer only toward the light-window (zero-noise shader spill).
  - SET_BG_arched_rotunda_Glow00..11  : arch-shaped emissive light-boxes behind each opening
        (apothem 3.00), peach at the sill -> pearl at the crown, with a visible soft hotspot.
        Seen, never sampled.
  - LGT_BG3_Top : one large overhead disk (open-roof skylight), receiver- AND blocker-linked to BG3,
        so the 48 m SET_Floor (kept for glossy/shadow rays by s06/s07) does not shadow the lower walls,
        and the approved can rig is untouched. Gives the wall a top-down skylight falloff.
Plaster shading cues (shader only): facet-corner crease (|x| > 0.59 m -> 0.86x), a per-facet tone from
its orientation (facet breaks register during the orbit), a faint halation around each opening and a
camera-ray-only -8 % corner vignette.
Shot 6: a screen-space window_calm mask dims glows/spill/halation in the upper-left 'WAKE' zone.
Shot 7: the rotunda is turned -6 deg (the arch opens right of the can, behind the shard burst; the
left arch stays out of the can silhouette until the cut) and the light-boxes run 0.80x, peachier, so
the pearl can always separates by value and hue.

Calibrated offline (see the notes at the constants). Cost ~ +0.3-0.9 s/frame at 480x270 8 spp.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

SHOTS = [6, 7]
P = "SET_BG_arched_rotunda_"

APOTHEM = 2.60
THICK = 0.30
FACET_W = 1.42
Z_BOT, Z_TOP = -1.6, 2.6
PHI0 = [16.5 + 30.0 * k for k in range(12)]
ROT = {6: 0.0, 7: -6.0}     # shot 7: arch opening starts just right of the can at the impact
OPEN_HW = 0.28              # opening half width (= arch radius)
SILL, SPRING = -0.45, 0.22  # crown = SPRING + OPEN_HW = 0.50
GLOW_R = 3.00               # light-box apothem
GLOW_SCALE = 1.70           # light-box outline vs opening (1.25 in the spec: oblique rays missed it)
GLOW_DROP = 0.35            # light-box continues below the sill (views looking down through the opening)
IMPOST_H, IMPOST_D = 0.05, 0.04    # string course at the spring line: height, projection into the room
SILL_H, SILL_D, SILL_HW = 0.06, 0.06, 0.36

# Plaster (spec) and calibrated light
PLASTER_RAMP = [(0.0, (0.36, 0.27, 0.22)), (0.45, (0.50, 0.39, 0.32)), (1.0, (0.55, 0.43, 0.35))]
LIFT = 0.10                 # limewash glow = Base * LIFT (emission, not sampled)
BOUNCE = 0.15               # extra warm lift toward the void below (z 0.2 -> -1.2); was 0.36 (flattened
                            # the skylight falloff)
SECONDARY = 0.40            # non-camera rays: plaster radiance proxy = base * SECONDARY + lift
FLOOR_FILL = 0.06           # SET_Floor (hidden from the camera, kept for glossy/shadow rays) blocks world and
                            # rig light below z 0: cancels that step (otherwise it reads as a ledge)
CORNER = 0.86               # facet-corner crease: |x| 0.59 -> 0.71 smoothstep to this factor
ORIENT = 0.09               # per-facet tone: 1 + ORIENT * dot(N, ORIENT_DIR)
ORIENT_DIR = (-0.6, -0.8, 0.0)
VIGNETTE = 0.92             # camera rays only: plaster at the frame corners
REVEAL_DARK = 0.72          # reveal base at the wall face (-> 1.0 at the window end)
SPILL = (1.0 * 0.16, 0.74 * 0.16, 0.56 * 0.16)
HALO = (1.0 * 0.05, 0.80 * 0.05, 0.66 * 0.05)   # halation on the wall face around each opening
HALO_W = 0.12
TOP_W = 130.0               # LGT_BG3_Top (W)
TOP_COLOR = (1.0, 0.93, 0.86)
# light-box colours per shot: (sill, crown, gain)
GLOW = {6: ((1.0 * 0.47, 0.64 * 0.47, 0.45 * 0.47), (1.0 * 0.60, 0.90 * 0.60, 0.82 * 0.60), 1.0),
        7: ((1.0 * 0.47, 0.62 * 0.47, 0.44 * 0.47), (1.0 * 0.60, 0.76 * 0.60, 0.60 * 0.60), 0.80)}
EARLY_FADE = {6: ((480, 525, 560), (0.0, 0.30, 0.55))}   # frames on/hold/off; window y 0->0.30: x0.55->1
HOT_R, HOT_LO, HOT_HI = 0.60, 0.75, 1.15        # light-box hotspot (radius m, edge, centre)
# window_calm (shot 6 only): Window x 0-0.45, y 0.60-1.0, soft 0.12, floor 0.20
CALM = {6: (0.0, 0.45, 0.60, 1.0, 0.12, 0.20)}   # floor 0.35 in the spec measured 1.36x std at f640
CALM_FIELD = (0.25, 0.163, 0.125)  # ~ the wall's linear value around the arch crowns in the WAKE zone


# ------------------------------------------------------------------ small helpers (module-local)
def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _no_light_sampling(m):
    try:
        m.emission_sampling = "NONE"
    except (AttributeError, TypeError):
        m.cycles.emission_sampling = "NONE"


def _emitter_vis(o):
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    for m in o.data.materials:
        if m is not None:
            _no_light_sampling(m)


def _area_disk(coll, name, loc, target, size, energy, color, receivers=None, blockers=None, glossy=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "DISK"; ld.size = size
    ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); coll.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False; o.visible_glossy = glossy
    if receivers is not None:
        o.light_linking.receiver_collection = receivers
    if blockers is not None:
        o.light_linking.blocker_collection = blockers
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
        return n.outputs["Value"] if op in ("DOT_PRODUCT", "LENGTH", "DISTANCE") else n.outputs["Vector"]

    def scale(self, vec, s):
        return self.vmath("SCALE", vec, scale=s)

    def maprange(self, v, f0, f1, t0=0.0, t1=1.0, interp="LINEAR"):
        n = self.N.new("ShaderNodeMapRange"); n.interpolation_type = interp; n.clamp = True
        self._in(n.inputs[0], v); self._in(n.inputs[1], f0); self._in(n.inputs[2], f1)
        self._in(n.inputs[3], t0); self._in(n.inputs[4], t1)
        return n.outputs[0]

    def sep(self, vec):
        n = self.N.new("ShaderNodeSeparateXYZ"); self._in(n.inputs[0], vec)
        return n.outputs["X"], n.outputs["Y"], n.outputs["Z"]

    def comb(self, x, y, z):
        n = self.N.new("ShaderNodeCombineXYZ")
        self._in(n.inputs[0], x); self._in(n.inputs[1], y); self._in(n.inputs[2], z)
        return n.outputs[0]

    def ramp(self, fac, stops):
        n = self.N.new("ShaderNodeValToRGB"); cr = n.color_ramp
        cr.elements[0].position = stops[0][0]; cr.elements[0].color = (*stops[0][1], 1)
        cr.elements[1].position = stops[-1][0]; cr.elements[1].color = (*stops[-1][1], 1)
        for pos, col in stops[1:-1]:
            e = cr.elements.new(pos); e.color = (*col, 1)
        self._in(n.inputs["Fac"], fac)
        return n.outputs["Color"]


def window_calm(g, x0, x1, y0, y1, soft, floor):
    """Screen-space calm mask: 1 outside the text zone, `floor` inside (soft edges). Multiply ONLY
    light/detail terms by it. Exact for camera rays; approximate in reflections."""
    tc = g.N.new("ShaderNodeTexCoord")
    x, y, _ = g.sep(tc.outputs["Window"])
    # the soft edge lies OUTSIDE the zone, so the whole text zone gets the full calm
    ix = g.math("MULTIPLY", g.maprange(x, x0 - soft, x0, interp="SMOOTHSTEP"),
                g.maprange(x, x1 + soft, x1, interp="SMOOTHSTEP"))
    iy = g.math("MULTIPLY", g.maprange(y, y0 - soft, y0, interp="SMOOTHSTEP"),
                g.maprange(y, y1 + soft, y1, interp="SMOOTHSTEP"))
    inside = g.math("MULTIPLY", ix, iy)
    return g.maprange(inside, 0.0, 1.0, 1.0, floor)


def _vignette(g):
    tc = g.N.new("ShaderNodeTexCoord")
    d = g.vmath("LENGTH", g.vmath("SUBTRACT", tc.outputs["Window"], (0.5, 0.5, 0.0)))
    return g.maprange(d, 0.30, 0.71, 1.0, VIGNETTE, interp="SMOOTHSTEP")


def _arch_sdf(g, x, y):
    """Signed distance (m) from the round-headed opening outline, in facet-local x / y (y = world z)."""
    yy = g.math("MAXIMUM", g.math("SUBTRACT", y, SPRING), 0.0)
    d = g.math("SUBTRACT", g.vmath("LENGTH", g.comb(x, yy, 0.0)), OPEN_HW)
    return g.math("MAXIMUM", d, g.math("SUBTRACT", SILL, y))


# ------------------------------------------------------------------ materials
def _newmat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    return m


def mat_plaster(name, shot, reveal=False, calm=None):
    """Warm limewash plaster. Height tone from world z (the void below reads deeper taupe, never black).
    reveal=True: faces inside the openings, darker at the wall face and glowing warmer toward the
    light-window, where local Z of the facet slab is its extrusion axis (+ outward)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.85
    b.inputs["Specular IOR Level"].default_value = 0.30
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    _, _, wz = g.sep(geo.outputs["Position"])
    tc = nt.nodes.new("ShaderNodeTexCoord")
    lx, ly, lz = g.sep(tc.outputs["Object"])
    tone = g.ramp(g.maprange(wz, -1.0, 2.0), PLASTER_RAMP)
    # limewash mottling: large soft clouds +-4 %, fine trowel grain, world-space so facets differ
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = 4.0; nz.inputs["Roughness"].default_value = 0.55
    nt.links.new(geo.outputs["Position"], nz.inputs["Vector"])
    k = g.maprange(nz.outputs["Fac"], 0.3, 0.7, 0.95, 1.04)
    # facet-corner crease (concave corner occlusion) and a per-facet tone from its orientation
    k = g.math("MULTIPLY", k, g.maprange(g.math("ABSOLUTE", lx), FACET_W / 2 - 0.12, FACET_W / 2,
                                          1.0, CORNER, interp="SMOOTHSTEP"))
    k = g.math("MULTIPLY", k, g.math("ADD", 1.0, g.math("MULTIPLY", ORIENT,
                                                       g.vmath("DOT_PRODUCT", geo.outputs["True Normal"],
                                                               Vector(ORIENT_DIR).normalized()))))
    if reveal:
        k = g.math("MULTIPLY", k, g.maprange(lz, -0.15, 0.12, REVEAL_DARK, 1.0, interp="SMOOTHSTEP"))
    base = g.scale(tone, k)
    gr = nt.nodes.new("ShaderNodeTexNoise"); gr.inputs["Scale"].default_value = 38.0
    gr.inputs["Detail"].default_value = 6.0
    nt.links.new(geo.outputs["Position"], gr.inputs["Vector"])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.08
    bump.inputs["Distance"].default_value = 0.002
    nt.links.new(gr.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    lift = g.math("ADD", LIFT, g.maprange(wz, 0.2, -1.2, 0.0, BOUNCE, interp="SMOOTHSTEP"))
    lift = g.math("ADD", lift, g.maprange(wz, 0.0, -0.01, 0.0, FLOOR_FILL))
    gain = GLOW[shot][2]
    mask = window_calm(g, *calm) if calm is not None else None
    if reveal:
        w = g.maprange(lz, 0.03, 0.15, 0.0, 1.0, interp="SMOOTHSTEP")
        add = g.scale(SPILL, g.math("MULTIPLY", w, gain))
    else:
        # halation: the bright window blooms faintly onto the wall face around the opening
        h = g.maprange(_arch_sdf(g, lx, ly), 0.0, HALO_W, 1.0, 0.0)
        h = g.math("MULTIPLY", g.math("MULTIPLY", h, h), g.maprange(lz, -0.10, -0.13, 0.0, gain))
        add = g.scale(HALO, h)
    if mask is not None:
        add = g.scale(add, mask)
    em = g.vmath("ADD", g.scale(base, lift), add)
    # camera rays: a soft corner vignette on the plaster (the set's own depth, not a post effect)
    vig = _vignette(g)
    base_cam = g.scale(base, vig)
    nt.links.new(base_cam, b.inputs["Base Color"])
    nt.links.new(g.scale(em, vig), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    # Render budget: a closed room makes every background path bounce wall-to-wall up to max_bounces
    # (+3 s/frame measured). Camera rays get the real plaster BSDF; every other ray (diffuse bounce,
    # the can's glossy reflection) sees a matching radiance proxy and terminates there: zero noise.
    proxy = nt.nodes.new("ShaderNodeEmission"); proxy.inputs["Strength"].default_value = 1.0
    nt.links.new(g.vmath("ADD", g.scale(base, SECONDARY), em), proxy.inputs["Color"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(proxy.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    _no_light_sampling(m)          # lift/spill/proxy are seen, never sampled as lights (no noise)
    return m


def mat_glow(name, shot, calm=None):
    """Arched light-box (emission only). Object coords: x across, y up from the sill (local Y = world up)."""
    lo, hi, gain = GLOW[shot]
    m = _newmat(name)
    nt = m.node_tree; N = nt.nodes; g = _G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    x, y, _ = g.sep(tc.outputs["Object"])
    # the visible part (through the opening) spans y 0 .. 0.95 m: ramp across that, not the whole box
    col = g.ramp(g.maprange(y, 0.0, 0.95), [(0.0, lo), (1.0, hi)])
    rel = g.vmath("SUBTRACT", tc.outputs["Object"], (0.0, 0.60, 0.0))
    gs = N.new("ShaderNodeTexGradient"); gs.gradient_type = "SPHERICAL"
    nt.links.new(g.scale(rel, 1.0 / HOT_R), gs.inputs["Vector"])
    hot = g.maprange(gs.outputs["Fac"], 0.0, 1.0, HOT_LO, HOT_HI, interp="SMOOTHSTEP")
    col = g.scale(col, g.math("MULTIPLY", hot, gain))
    if shot in EARLY_FADE:
        # opening frames of the orbit look up: only the arch heads rise from the bottom edge. Fade the
        # light-boxes toward the bottom of frame there so they read as window heads, not tombstones.
        (fa, fb, fc), (y0, y1, lo_k) = EARLY_FADE[shot]
        t = N.new("ShaderNodeValue")
        for f, v in ((fa, 1.0), (fb, 1.0), (fc, 0.0)):
            t.outputs[0].default_value = v
            t.outputs[0].keyframe_insert("default_value", frame=f)
        wy = g.sep(tc.outputs["Window"])[1]
        fade = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", t.outputs[0],
                                              g.maprange(wy, y0, y1, 1.0 - lo_k, 0.0, interp="SMOOTHSTEP")))
        col = g.scale(col, fade)
    if calm is not None:
        # calm the contrast, not the light: pull the glow toward the wall field (a plain multiply
        # would turn the arch into a dark hole inside the text zone, which is just as busy)
        k = window_calm(g, *calm)
        col = g.vmath("ADD", CALM_FIELD, g.scale(g.vmath("SUBTRACT", col, CALM_FIELD), k))
    e = N.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = 1.0
    nt.links.new(col, e.inputs["Color"])
    nt.links.new(e.outputs[0], N["Material Output"].inputs["Surface"])
    _no_light_sampling(m)
    return m


# ------------------------------------------------------------------ geometry
def _arch_outline(hw, sill, spring, n=16):
    pts = [(-hw, sill), (hw, sill), (hw, spring)]
    for i in range(1, n):
        a = math.pi * i / n
        pts.append((hw * math.cos(a), spring + hw * math.sin(a)))
    pts.append((-hw, spring))
    return pts


def _box(bm, x0, x1, y0, y1, z0, z1):
    vs = [bm.verts.new((x, y, z)) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    i = lambda a, b, c: vs[a * 4 + b * 2 + c]
    quads = [(i(0, 0, 0), i(0, 0, 1), i(0, 1, 1), i(0, 1, 0)), (i(1, 0, 0), i(1, 1, 0), i(1, 1, 1), i(1, 0, 1)),
             (i(0, 0, 0), i(1, 0, 0), i(1, 0, 1), i(0, 0, 1)), (i(0, 1, 0), i(0, 1, 1), i(1, 1, 1), i(1, 1, 0)),
             (i(0, 0, 0), i(0, 1, 0), i(1, 1, 0), i(1, 0, 0)), (i(0, 0, 1), i(1, 0, 1), i(1, 1, 1), i(0, 1, 1))]
    return [bm.faces.new(q) for q in quads]


def _facet_mesh(mats):
    cu = bpy.data.curves.new(P + "FacetCurve", "CURVE")
    cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = THICK / 2; cu.resolution_u = 12
    hw = FACET_W / 2
    for pts in ([(-hw, Z_BOT), (hw, Z_BOT), (hw, Z_TOP), (-hw, Z_TOP)],
                list(reversed(_arch_outline(OPEN_HW, SILL, SPRING)))):
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for p, (x, y) in zip(sp.points, pts):
            p.co = (x, y, 0.0, 1.0)
        sp.use_cyclic_u = True
    tmp = bpy.data.objects.new(P + "FacetTmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    me.name = P + "Facet"
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    me.materials.clear()
    for m in mats:
        me.materials.append(m)
    n_rev = 0
    for pg in me.polygons:
        c = pg.center
        if abs(pg.normal.z) < 0.3 and abs(c.x) < 0.30 and -0.47 < c.y < 0.52:
            pg.material_index = 1; n_rev += 1
        else:
            pg.material_index = 0
    assert n_rev > 0, "arch opening filled: reverse the hole spline"
    # architectural cues: impost band (string course) at the spring line, broken by the opening with a
    # 1 cm return into it, and a projecting sill ledge. Local -Z = into the room; inner face at -THICK/2.
    zin = -THICK / 2
    bm = bmesh.new(); bm.from_mesh(me)
    new = []
    for x0, x1 in ((-hw, -OPEN_HW + 0.012), (OPEN_HW - 0.012, hw)):
        new += _box(bm, x0, x1, SPRING - IMPOST_H / 2, SPRING + IMPOST_H / 2, zin - IMPOST_D, zin + 0.05)
    sill_top = SILL + 0.01
    sill = _box(bm, -SILL_HW, SILL_HW, sill_top - SILL_H, sill_top, zin - SILL_D, THICK / 2 - 0.005)
    bmesh.ops.recalc_face_normals(bm, faces=new + sill)
    for f in new + sill:
        f.normal_update()
        f.material_index = 1 if (f in sill and f.normal.y > 0.9) else 0   # sill top takes the spill
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(35))
    return me


def _glow_mesh(name):
    s = GLOW_SCALE
    pts = [(x * s, (y - SILL) * s) for x, y in _arch_outline(OPEN_HW, SILL, SPRING, n=24)]
    pts[0] = (pts[0][0], -GLOW_DROP); pts[1] = (pts[1][0], -GLOW_DROP)   # runs on below the sill
    me = bpy.data.meshes.new(name)
    me.from_pydata([(x, y, 0.0) for x, y in pts], [], [list(range(len(pts)))])
    return me


def _basis(phi_deg, r):
    a = math.radians(phi_deg)
    rad = Vector((math.sin(a), math.cos(a), 0.0))
    tan = Vector((-math.cos(a), math.sin(a), 0.0))
    up = Vector((0.0, 0.0, 1.0))
    M = Matrix((tan, up, rad)).transposed().to_4x4()      # local X = t, Y = up, Z = +radial (t x up = r)
    M.translation = rad * r
    return M


# ------------------------------------------------------------------ entry
def apply(ctx, shot):
    sc = ctx.sc
    keep_f = sc.frame_current
    assert ctx.floor.visible_camera is False, "s06/s07 hide SET_Floor from the camera; never re-enable it"
    coll = _coll("BG3")
    calm = CALM.get(shot)
    plaster = mat_plaster("MAT_BG_Rotunda_Plaster", shot, calm=calm)
    reveal = mat_plaster("MAT_BG_Rotunda_Reveal", shot, reveal=True, calm=calm)
    me = _facet_mesh([plaster, reveal])
    glow_m = mat_glow("MAT_BG_Rotunda_ArchGlow", shot, calm=calm)
    glow_me = _glow_mesh(P + "GlowMesh"); glow_me.materials.append(glow_m)
    for k, phi0 in enumerate(PHI0):
        phi = phi0 + ROT.get(shot, 0.0)
        o = bpy.data.objects.new(f"{P}Facet{k:02d}", me); coll.objects.link(o)
        o.matrix_world = _basis(phi, APOTHEM + THICK / 2)
        gl = bpy.data.objects.new(f"{P}Glow{k:02d}", glow_me); coll.objects.link(gl)
        M = _basis(phi, GLOW_R); M.translation.z = SILL
        gl.matrix_world = M                       # +Z (normal) points outward: emission is two-sided
        _emitter_vis(gl)
    _area_disk(coll, "LGT_BG3_Top", (0.0, 0.0, 4.0), (0.0, 0.0, 0.0), 3.5, TOP_W, TOP_COLOR,
               receivers=coll, blockers=coll, glossy=False)
    sc.frame_set(keep_f)
