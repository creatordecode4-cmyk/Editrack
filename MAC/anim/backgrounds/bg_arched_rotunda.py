"""MAC ATELIER, shots 6-7: a floating dodecagonal plaster rotunda of arched light-windows.

World-fixed set centred on the hang point (the can floats at the origin, base z ~0.5, in shots 6-7):
  - SET_BG_arched_rotunda_Facet00..11 : 12 linked duplicates of one facet slab (1.42 x 4.2 x 0.30 m,
        z -1.6..2.6), inner face at apothem 2.60 m, facet centres at phi_k = 16.5 + 30k deg + pivot rot
        (bearing from +Y toward +X). Each facet is pierced by one round-headed opening (0.56 m wide,
        sill z -0.45; spring/crown z 0.40/0.68 in shot 6 (50 mm, looks up early: tall windows run out of
        frame instead of clipped domes), 0.22/0.50 in shot 7 (100 mm: the head stays in frame)). The slab is built from a 2D curve with a hole (no
        booleans), plus a 0.04 m proud impost band at the spring line and a 0.06 m sill ledge, so the
        arches read as windows in a thick wall. The reveal faces carry MAT_BG_Rotunda_Reveal: darker
        at the wall face (0.55x s06, 0.50x s07), glowing warmer only toward the light-window (zero-noise shader spill).
  - SET_BG_arched_rotunda_Glow00..11  : arch-shaped emissive light-boxes behind each opening
        (apothem 3.00), peach at the sill -> light peach at the crown, with a visible soft hotspot.
        Seen, never sampled.
  - LGT_BG3_Top : one large overhead disk (open-roof skylight), receiver- AND blocker-linked to BG3,
        so the 48 m SET_Floor (kept for glossy/shadow rays by s06/s07) does not shadow the lower walls,
        and the approved can rig is untouched. Gives the wall a top-down skylight falloff.
Plaster shading cues (shader only): facet-corner crease (|x| > 0.59 m -> 0.86x), a per-facet tone from
its orientation (facet breaks register during the orbit), a faint halation around each opening and a
camera-ray-only -8 % corner vignette.
All facets / light-boxes hang off SET_BG_arched_rotunda_Pivot (keyed set rotation, see ROT_KEYS):
Shot 6: still through f600 (f580: two arches flank the can), eases to -7 deg by f640 so the can sits
on the pier between two arches. Hero priority (round 2): light-boxes 0.85x, peach crowns, every window
>= 10 % below the can body; low lift + upper-wall falloff (TOPFADE) restore depth (frame mean ~100-108,
std 35-39 luma, upper third ~15 % below the mid-wall). Crowns are peach.
Shot 7 (100 mm f/8): set rotation -5.8 (f694) -> -7.6 deg (f800): a full arch beside the intact cube at
f694, then the left jamb + dark reveal runs through the shard cluster (x ~0.58 at f740, ~0.70 at f800)
so the ice refracts a light/dark edge. Light-boxes 0.86x (~150 luma, <= 0.9x the can body), glow/wall
~1.45. SET_S6_RefractEnv (transmission-only cyc) is grown past the rotunda so ice/liquid refract the set.
Plaster noise lives in object space + a per-facet offset (no swimming while the set rotates).

Calibrated offline (see the notes at the constants). Cost ~ +0.9 s/frame at 480x270 8 spp
(s06 ~3.1 s, s07 ~3.6 s per frame total, 4 CPU cores).
"""
import math
import os

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector

SHOTS = [6, 7]
P = "SET_BG_arched_rotunda_"

APOTHEM = 2.60
THICK = 0.30
FACET_W = 1.42
Z_BOT, Z_TOP = -1.6, 2.6
PHI0 = [16.5 + 30.0 * k for k in range(12)]
# Set rotation (deg), keyed on SET_BG_arched_rotunda_Pivot. Shot 6: still through f600 (f580: two arches
# flank the can), then eases to -7 so at f640 the crown clears the can's top / tab (arches flank it
# again). Shot 7: ROT7_A + ROT7_B * k(u), k = the camera's own push/drift ease, so the arch opening
# stays centred behind the shard burst (x ~0.69-0.77 of frame) from the approach to f800 instead of
# sliding out to the right with the camera drift.
ROT_KEYS = {6: [(480, 0.0), (600, 0.0), (640, -7.0), (660, -7.0)]}
ROT7_A, ROT7_B = -5.4, -2.2
OPEN_HW = 0.28              # opening half width (= arch radius)
SILL, SPRING = -0.45, 0.22  # crown = SPRING + OPEN_HW = 0.50 (shot 7; shot 6 uses SPRING_SHOT)
# Shot 6 (50 mm) looks UP at the wall early in the orbit (frame bottom ~z 0.1 at f500): with a 0.50 m crown
# only the heads showed, clipped by the bottom edge (read as domes / tombstones). Taller openings there show
# head + jambs running out of frame = an arched window. Shot 7 (100 mm, frame z ~0.0-0.64) keeps 0.22 so
# the round head stays in frame.
SPRING_SHOT = {6: 0.40, 7: 0.22}
GLOW_R = 3.00               # light-box apothem
GLOW_SCALE = 1.70           # light-box outline vs opening (1.25 in the spec: oblique rays missed it)
GLOW_DROP = 0.35            # light-box continues below the sill (views looking down through the opening)
IMPOST_H, IMPOST_D = 0.05, 0.04    # string course at the spring line: height, projection into the room
SILL_H, SILL_D, SILL_HW = 0.06, 0.06, 0.36

# Plaster (spec) and calibrated light
PLASTER_RAMP = [(0.0, (0.36, 0.27, 0.22)), (0.45, (0.50, 0.39, 0.32)), (1.0, (0.55, 0.43, 0.35))]
LIFT = {6: 0.05, 7: 0.035}   # limewash glow = Base * LIFT (emission, not sampled)
BOUNCE = {6: 0.18, 7: 0.05}  # extra warm lift toward the void below (z 0.2 -> -1.2); shot 7 lower so the
                            # wall face around the opening drops ~20 % and the window reads through f/8
SECONDARY = {6: 0.30, 7: 0.40}   # non-camera rays: plaster radiance proxy = base * SECONDARY + lift
FLOOR_FILL = 0.06           # SET_Floor (hidden from the camera, kept for glossy/shadow rays) blocks world and
                            # rig light below z 0: cancels that step (otherwise it reads as a ledge)
CORNER = 0.86               # facet-corner crease: |x| 0.59 -> 0.71 smoothstep to this factor
ORIENT = 0.09               # per-facet tone: 1 + ORIENT * dot(N, ORIENT_DIR)
ORIENT_DIR = (-0.6, -0.8, 0.0)
# Render budget: the 3 cm trowel-grain bump is ~8 px and sits under 13-40 px of DOF blur in both shots
# (invisible) but cost ~0.6 s/frame: off. Mottling at detail 2 reads the same through the blur.
GRAIN = False
MOTTLE_DETAIL = 2.0
VIGNETTE = 0.92             # camera rays only: plaster at the frame corners
REVEAL_DARK = {6: 0.55, 7: 0.40}   # reveal base at the wall face (-> 1.0 at the window end): dark jambs
SPILL = (1.0 * 0.16, 0.74 * 0.16, 0.56 * 0.16)
HALO = (1.0 * 0.05, 0.80 * 0.05, 0.66 * 0.05)   # halation on the wall face around each opening
HALO_W = 0.12
TOP_W = {6: 70.0, 7: 118.0}   # LGT_BG3_Top (W)
TOP_COLOR = (1.0, 0.93, 0.86)
# light-box colours per shot: (sill, crown, gain)
# crowns are peach, never pearl: the pearl can keeps its own hue against the windows
# hero priority: every light-box measures >= 10 % below the can body (8-bit luma) in every test frame
# Round 3 (armillary): the light-boxes are dimmed x GLOW_DIM so the accelerator rings lead.
GLOW_DIM = 0.70
GLOW = {6: ((1.0 * 0.47, 0.64 * 0.47, 0.45 * 0.47), (1.0 * 0.47, 0.78 * 0.47, 0.62 * 0.47), 0.85 * GLOW_DIM),
        7: ((1.0 * 0.47, 0.62 * 0.47, 0.44 * 0.47), (1.0 * 0.50, 0.76 * 0.50, 0.60 * 0.50), 0.86 * GLOW_DIM)}
# upper-wall falloff (all rays): plaster albedo x 1 -> TOPFADE[2] from world z [0] -> [1]. The upper third of
# frame sits ~15 % below the mid-wall, so the frame keeps depth instead of a flat lifted field.
TOPFADE = {6: (0.25, 1.05, 0.84), 7: (0.20, 0.85, 0.80)}
# frames on/hold/off; window y y0 -> y1: x lo_k -> hi_k. Through f540 the arch heads rising from the
# bottom edge stay >= 10 % darker than the can body (measured) and warmer, so they read as window heads.
EARLY_FADE = {6: ((480, 540, 575), (0.0, 0.35, 0.88, 0.94))}
HOT_R, HOT_LO, HOT_HI = 0.60, 0.75, 1.15        # light-box hotspot (radius m, edge, centre)
# window_calm (shot 6 only): Window x 0-0.45, y 0.60-1.0, soft 0.12, floor 0.20
# The MG word "WAKE" was dropped with the VO (PROGRESS.md); no text zone lies in f480-810, so the
# upper-left calm mask is off (it turned the f640 arch into a featureless slab). Kept as a hook.
CALM = {}
REFRACT_SET = {6: 1.8, 7: 1.8}   # SET_S6_RefractEnv scale (see apply)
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
    # texture space: object coords + a per-facet offset (the set rotates in both shots, world-space
    # noise would swim across the plaster; linked duplicates would otherwise share one pattern)
    oi = nt.nodes.new("ShaderNodeObjectInfo")
    tex_p = g.vmath("ADD", tc.outputs["Object"], g.scale((37.0, 53.0, 11.0), oi.outputs["Random"]))
    tone = g.ramp(g.maprange(wz, -1.0, 2.0), PLASTER_RAMP)
    # limewash mottling: large soft clouds +-4 %, fine trowel grain, world-space so facets differ
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6
    nz.inputs["Detail"].default_value = MOTTLE_DETAIL; nz.inputs["Roughness"].default_value = 0.55
    nt.links.new(tex_p, nz.inputs["Vector"])
    k = g.maprange(nz.outputs["Fac"], 0.3, 0.7, 0.95, 1.04)
    # facet-corner crease (concave corner occlusion) and a per-facet tone from its orientation
    k = g.math("MULTIPLY", k, g.maprange(g.math("ABSOLUTE", lx), FACET_W / 2 - 0.12, FACET_W / 2,
                                          1.0, CORNER, interp="SMOOTHSTEP"))
    k = g.math("MULTIPLY", k, g.math("ADD", 1.0, g.math("MULTIPLY", ORIENT,
                                                       g.vmath("DOT_PRODUCT", geo.outputs["True Normal"],
                                                               Vector(ORIENT_DIR).normalized()))))
    if reveal:
        k = g.math("MULTIPLY", k, g.maprange(lz, -0.15, 0.12, REVEAL_DARK[shot], 1.0, interp="SMOOTHSTEP"))
    if shot in TOPFADE:
        z0, z1, f1 = TOPFADE[shot]
        k = g.math("MULTIPLY", k, g.maprange(wz, z0, z1, 1.0, f1, interp="SMOOTHSTEP"))
    base = g.scale(tone, k)
    if GRAIN:
        gr = nt.nodes.new("ShaderNodeTexNoise"); gr.inputs["Scale"].default_value = 38.0
        gr.inputs["Detail"].default_value = 6.0
        nt.links.new(tex_p, gr.inputs["Vector"])
        bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.08
        bump.inputs["Distance"].default_value = 0.002
        nt.links.new(gr.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    lift = g.math("ADD", LIFT[shot], g.maprange(wz, 0.2, -1.2, 0.0, BOUNCE[shot], interp="SMOOTHSTEP"))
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
    nt.links.new(g.vmath("ADD", g.scale(base, SECONDARY[shot]), em), proxy.inputs["Color"])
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
    # the visible part (through the opening) spans y 0 .. crown - sill: ramp across that, not the whole box
    vis_h = SPRING + OPEN_HW - SILL
    col = g.ramp(g.maprange(y, 0.0, vis_h), [(0.0, lo), (1.0, hi)])
    rel = g.vmath("SUBTRACT", tc.outputs["Object"], (0.0, 0.63 * vis_h, 0.0))
    gs = N.new("ShaderNodeTexGradient"); gs.gradient_type = "SPHERICAL"
    nt.links.new(g.scale(rel, 1.0 / HOT_R), gs.inputs["Vector"])
    hot = g.maprange(gs.outputs["Fac"], 0.0, 1.0, HOT_LO, HOT_HI, interp="SMOOTHSTEP")
    col = g.scale(col, g.math("MULTIPLY", hot, gain))
    if shot in EARLY_FADE:
        # opening frames of the orbit look up: only the arch heads rise from the bottom edge. Fade the
        # light-boxes toward the bottom of frame there so they read as window heads, not tombstones.
        (fa, fb, fc), (y0, y1, lo_k, hi_k) = EARLY_FADE[shot]
        t = N.new("ShaderNodeValue")
        for f, v in ((fa, 1.0), (fb, 1.0), (fc, 0.0)):
            t.outputs[0].default_value = v
            t.outputs[0].keyframe_insert("default_value", frame=f)
        wy = g.sep(tc.outputs["Window"])[1]
        fade = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", t.outputs[0],
                                              g.maprange(wy, y0, y1, 1.0 - lo_k, 1.0 - hi_k,
                                                         interp="SMOOTHSTEP")))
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
        if abs(pg.normal.z) < 0.3 and abs(c.x) < 0.30 and SILL - 0.02 < c.y < SPRING + OPEN_HW + 0.02:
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


def _rot_keys(shot):
    if shot == 7:
        s, e = 660, 810
        out = []
        for f in range(s, e + 1, 3):
            u = (f - s) / (e - s)
            k = 0.55 * u + 0.45 * (3 * u * u - 2 * u ** 3)      # = s07 camera push / drift ease
            out.append((f, ROT7_A + ROT7_B * k))
        return out, "LINEAR"
    return ROT_KEYS.get(shot, [(0, 0.0)]), None


# ================================================================== ROUND 3: THE ARMILLARY AT MACH
# Three colossal satin pearl-ceramic gimbal rings hang around the can (centre = the hang point HANG_C,
# camera ~0.52-0.61 m from it, i.e. INSIDE every ring: a ray meets a ring only on its far side, >= 0.84 m
# away, so a ring can never pass in front of the can). Section = rounded flat band (an armillary strip,
# not a pipe), its inner face toward the can with a recessed groove carrying a frosted light inlay.
# On every beat (k = 361 + 14.0625 k) a light comet (short head, long soft tail) is launched along the
# groove of a ring that is in frame, timed so the head enters frame within ~3 frames.
HANG_C = Vector((0.0, 0.0, 0.567))       # = can hang centre in s06 / s07 (base z 0.50 + CAN_H / 2)
BPM_F0, BPM_STEP = 361.0, 14.0625
# name: (major R, band half-width a (along the ring axis), half-depth b (radial), groove half-width g,
#        tilt deg, yaw deg at f480, precession deg/frame, comet speed deg/frame, comet direction)
# Orientations are solved for the s06 orbit (camera az -100 -> +80): a low tilt (22-30 deg) keeps the
# visible far side a 20-30 deg diagonal that sweeps UP / DOWN through the frame as the camera orbits
# (A f480-560, B f520-660, C f580-660), never parallel to the can (can roll <= 24 deg). The spec's
# 62/28/78 deg tilts read as near-vertical bars sliding sideways behind the can (tangent to its edges).
RINGS = {
    "A": dict(R=1.45, a=0.026, b=0.013, g=0.011, tilt=-16.4, yaw=91.7, prec=0.10, speed=6.4, dir=1.0),
    "B": dict(R=1.85, a=0.031, b=0.015, g=0.013, tilt=-23.4, yaw=25.9, prec=-0.08, speed=4.8, dir=-1.0),
    "C": dict(R=2.25, a=0.036, b=0.017, g=0.015, tilt=-16.8, yaw=50.8, prec=0.06, speed=3.2, dir=1.0),
}
GROOVE_D = 0.006            # recessed channel depth (m)
NSLOT = 3                   # comet slots per ring
COMET_LIFE, COMET_IN, COMET_OUT = 28.0, 2.0, 8.0
HEAD_W = 0.0083             # head gaussian width (rev) ~3 deg
TAIL_L = 0.111              # tail e-folding length (rev) ~40 deg
TAIL_K = 0.25               # tail level at the head, relative to the head peak
SHUTTER = 0.5               # head smear = travel during the shutter (analytic motion blur of the light)
INLAY_COL = (1.0, 0.80, 0.64)
CRACK_COL = (1.0, 0.93, 0.85)
INLAY_GAIN = {6: 3.0, 7: 3.0}   # linear emission per unit of inlay signal (calibrated: head ~190-200 sRGB)
BASE_GLOW = 0.06            # dormant groove glow (spec 0.18 of a head 1.0; re-scaled to keep the groove ~120 luma)
BODY_SPILL = 0.05           # comet light bleeding through the frosted inlay onto the band face
PEARL = (0.62, 0.53, 0.46)  # satin pearl ceramic albedo
PEARL_LIFT = {6: 0.04, 7: 0.035}   # pre-lit lift (emission = albedo * lift): never a dark band
TICK_DARK = 0.90            # engraved graduation ticks every 5 deg on the band face (instrument read)
# beats per shot: (k range, amplitude, amplitude after f740)
BEATS = {6: (range(9, 22), 1.0, 1.0), 7: (range(22, 32), 0.7, 0.5)}
# shot 6 upper-left soft calm (inlay x0.6): window x < 0.40, y > 0.60, soft 0.10
CALM6 = (0.0, 0.40, 0.60, 1.0, 0.10, 0.6)
# ---- shot 7 (100 mm f/8): ring C re-aimed through P* (screen point beside the shard burst at the hit)
S7_P = (0.62, 0.45)         # window coords (x right, y up) of P* at f694
S7_SLOPE = 25.0             # on-screen angle of ring C through P* (deg, rising to the right)
S7_YAW_OFF = {"A": 0.0, "B": 45.0}   # s07 is a cut: park A / B out of the 100 mm frame (one quiet ring)
S7_HIT = 694
S7_HIT_LAUNCH = 680
S7_SPEED_K = 1.0            # comet speeds ride the shot's slow-motion clock (s07.speed)
RINGOUT = (BASE_GLOW * 0.45 / 0.18, BASE_GLOW * 0.20 / 0.18, 12.0)   # inlay base peak (f694-696), settles to, decay tau (frames)
CRACK_GROW = (694, 699, 0.35)  # radius 0 -> 0.35 m
CRACK_KEYS = [(693, 0.0), (697, 1.0), (730, 0.35), (810, 0.35)]


def _beat(k):
    return BPM_F0 + BPM_STEP * k


def _ring_rot(rd, yaw):
    return Euler((math.radians(rd["tilt"]), 0.0, math.radians(yaw)), "XYZ").to_matrix()


def _band_section(a, b, g, n_corner=4):
    """Closed 2D section (rho radial offset, zeta axial), starting at the inner-face centre.
    Rounded flat band; the inner face (rho = -b) carries a groove of half-width g, depth GROOVE_D."""
    c = min(a, b) * 0.45                       # corner radius
    pts = []
    gd = GROOVE_D
    # inner face, groove floor first (centre), going toward +zeta
    pts += [(-b + gd, 0.0), (-b + gd, g * 0.55), (-b + gd * 0.75, g * 0.85), (-b, g), (-b, g + 0.003)]
    zs = [g + 0.003 + (a - c - g - 0.003) * t for t in (0.33, 0.66, 1.0)]
    pts += [(-b, z) for z in zs]
    def corner(cx, cz, a0, a1):
        out = []
        for i in range(1, n_corner + 1):
            t = a0 + (a1 - a0) * i / n_corner
            out.append((cx + c * math.cos(t), cz + c * math.sin(t)))
        return out
    pts += corner(-b + c, a - c, math.pi, math.pi / 2)            # inner/+z corner
    pts += [(0.0, a)]
    pts += corner(b - c, a - c, math.pi / 2, 0.0)                 # outer/+z corner
    pts += [(b, 0.0)]
    # walk: inner centre -> +zeta side -> outer centre -> mirrored -zeta side -> back to the start
    minus = [(r, -z) for r, z in reversed(pts[1:]) if abs(z) > 1e-9]
    seq = pts + minus
    return seq


def _ring_mesh(name, rd, nu=256):
    sec = _band_section(rd["a"], rd["b"], rd["g"])
    R = rd["R"]
    bm = bmesh.new()
    rows = []
    for i in range(nu):
        t = 2 * math.pi * i / nu
        ct, st = math.cos(t), math.sin(t)
        rows.append([bm.verts.new(((R + rho) * ct, (R + rho) * st, z)) for rho, z in sec])
    m = len(sec)
    for i in range(nu):
        r0, r1 = rows[i], rows[(i + 1) % nu]
        for j in range(m):
            j1 = (j + 1) % m
            bm.faces.new((r0[j], r1[j], r1[j1], r0[j1]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    me.shade_smooth()
    me.set_sharp_from_angle(angle=math.radians(50))
    return me


def _val(g, name, v=0.0):
    n = g.N.new("ShaderNodeValue"); n.name = name; n.label = name
    n.outputs[0].default_value = v
    return n


def mat_accel(name, shot, rd, crack_local=None):
    """Satin pearl ceramic band + frosted groove inlay carrying the comets (and the s07 crack).
    Camera rays: real Principled (lit by LGT_BG3_Top, coat for real glossy highlights) + emission;
    every other ray: an emission proxy (zero noise, terminates). Comet slots are Value nodes
    Head{j} (rev, unwrapped), Amp{j}, Len{j} (travelled rev, clips the tail), plus Base, CrackI, CrackR."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.38
    b.inputs["Coat Weight"].default_value = 0.45
    b.inputs["Coat Roughness"].default_value = 0.16
    b.inputs["Specular IOR Level"].default_value = 0.5
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ox, oy, oz = g.sep(tc.outputs["Object"])
    u = g.math("DIVIDE", g.math("ARCTAN2", oy, ox), 2 * math.pi)            # -0.5 .. 0.5 rev
    rho = g.math("SUBTRACT", g.vmath("LENGTH", g.comb(ox, oy, 0.0)), rd["R"])
    az = g.math("ABSOLUTE", oz)
    a_, b_, gw = rd["a"], rd["b"], rd["g"]
    groove = g.math("MULTIPLY", g.maprange(az, gw * 0.95, gw * 0.55, interp="SMOOTHSTEP"),
                    g.maprange(rho, -b_ + 0.001, -b_ + 0.004, interp="SMOOTHSTEP"))
    face = g.maprange(rho, -b_ + 0.004, -b_ + 0.012, 1.0, 0.0, interp="SMOOTHSTEP")   # inner face band
    # comets
    base = _val(g, "Base", BASE_GLOW)
    speed = rd["speed"] * (S7_SPEED_K if shot == 7 else 1.0)
    mb = speed * SHUTTER / 360.0
    sig = base.outputs[0]
    com = None
    for j in range(NSLOT):
        H = _val(g, f"Head{j}"); A = _val(g, f"Amp{j}"); Ln = _val(g, f"Len{j}")
        d = g.math("SUBTRACT", g.math("FRACT", g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", H.outputs[0], u),
                                                                                  rd["dir"]), 0.5)), 0.5)
        dd = g.math("SUBTRACT", d, g.math("MINIMUM", g.math("MAXIMUM", d, 0.0), mb))    # distance to the smear
        head = g.math("EXPONENT", g.math("MULTIPLY", -1.0, g.math("POWER", g.math("DIVIDE", dd, HEAD_W), 2.0)))
        tail = g.math("EXPONENT", g.math("DIVIDE", g.math("MAXIMUM", d, 0.0), -TAIL_L))
        tail = g.math("MULTIPLY", tail, g.math("MULTIPLY", g.math("GREATER_THAN", d, 0.0),
                                               g.maprange(d, Ln.outputs[0], g.math("SUBTRACT", Ln.outputs[0], 0.01),
                                                          interp="SMOOTHSTEP")))
        c = g.math("MULTIPLY", A.outputs[0], g.math("ADD", head, g.math("MULTIPLY", tail, TAIL_K)))
        com = c if com is None else g.math("ADD", com, c)
    sig = g.math("ADD", sig, com)
    gain = INLAY_GAIN[shot]
    calm = window_calm(g, *CALM6) if shot == 6 else None
    inlay = g.math("MULTIPLY", g.math("MULTIPLY", sig, groove), gain)
    spill = g.math("MULTIPLY", g.math("MULTIPLY", com, g.math("MULTIPLY", face, g.math("SUBTRACT", 1.0, groove))),
                   gain * BODY_SPILL)
    light = g.math("ADD", inlay, spill)
    crack_em = None
    if crack_local is not None:
        ci = _val(g, "CrackI"); cr = _val(g, "CrackR")
        vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 18.0
        vor.inputs["Randomness"].default_value = 1.0
        # jitter the crack lines a little (jagged, not polygonal)
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60.0
        nz.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        pv = g.vmath("ADD", tc.outputs["Object"], g.scale(g.vmath("SUBTRACT", nz.outputs["Color"], (0.5, 0.5, 0.5)), 0.012))
        nt.links.new(pv, vor.inputs["Vector"])
        lines = g.maprange(vor.outputs["Distance"], 0.06, 0.015, interp="SMOOTHSTEP")
        dist = g.vmath("DISTANCE", tc.outputs["Object"], tuple(crack_local))
        region = g.maprange(dist, cr.outputs[0], g.math("MULTIPLY", cr.outputs[0], 0.55), interp="SMOOTHSTEP")
        # brightest in the groove, 30 % spilling across the band face (|zeta| < 0.10 covers the face)
        where = g.math("ADD", groove, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, groove), g.math("MULTIPLY", face, 0.30)))
        # a soft hot core at P* (the impact point) under the crack network
        core = g.maprange(dist, 0.0, 0.06, 0.6, 0.0, interp="SMOOTHSTEP")
        k = g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", lines, region), g.math("MULTIPLY", core, groove)), where)
        crack_em = g.math("MULTIPLY", g.math("MULTIPLY", k, ci.outputs[0]), gain * 0.9)
    em_col = g.scale(INLAY_COL, light)
    if crack_em is not None:
        em_col = g.vmath("ADD", em_col, g.scale(CRACK_COL, crack_em))
    if calm is not None:
        em_col = g.scale(em_col, calm)
    # ceramic: engraved graduation ticks every 5 deg (long every 30) on the inner face outside the groove
    tick_u = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", g.math("MULTIPLY", u, 72.0)), 0.5))
    tick = g.maprange(tick_u, 0.5 - 0.035, 0.5 - 0.015, 0.0, 1.0, interp="SMOOTHSTEP")   # 1 between ticks
    tick_zone = g.math("MULTIPLY", face, g.maprange(az, gw + 0.004, gw + 0.007, interp="SMOOTHSTEP"))
    tick_zone = g.math("MULTIPLY", tick_zone, g.maprange(az, a_ * 0.62, a_ * 0.55, interp="SMOOTHSTEP"))
    tk = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, tick), g.math("MULTIPLY", tick_zone, 1.0 - TICK_DARK)))
    groove_alb = g.maprange(groove, 0.0, 1.0, 1.0, 0.6)
    alb = g.scale(PEARL, g.math("MULTIPLY", tk, groove_alb))
    nt.links.new(alb, b.inputs["Base Color"])
    em = g.vmath("ADD", g.scale(alb, PEARL_LIFT[shot]), em_col)
    nt.links.new(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    proxy = nt.nodes.new("ShaderNodeEmission"); proxy.inputs["Strength"].default_value = 1.0
    nt.links.new(g.vmath("ADD", g.scale(alb, 0.30), em), proxy.inputs["Color"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(proxy.outputs[0], mix.inputs[1]); nt.links.new(b.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    _no_light_sampling(m)
    return m


# ---------------------------------------------------------------- camera sampling / comet schedule
def _cam_cache(sc, cam, frames):
    out = {}
    for f in frames:
        sc.frame_set(f)
        out[f] = cam.matrix_world.copy()
    return out


def _project(cam, Mw, p):
    q = Mw.inverted_safe() @ p
    if q.z >= -1e-6:
        return None
    k = cam.data.lens / cam.data.sensor_width
    asp = bpy.context.scene.render.resolution_x / bpy.context.scene.render.resolution_y
    return (q.x / -q.z) * k + 0.5, (q.y / -q.z) * k * asp + 0.5


def _ring_point(rd, yaw, u):
    t = 2 * math.pi * u
    return HANG_C + _ring_rot(rd, yaw) @ Vector((rd["R"] * math.cos(t), rd["R"] * math.sin(t), 0.0))


def _visible_entry(cam, Mw, rd, yaw, margin=0.0, n=720):
    """Visible arc of a ring in this camera: returns (entry_u, arc_len_rev) in the comet's travel
    direction, or None. u in revs, -0.5..0.5."""
    Mi = Mw.inverted_safe()
    k = cam.data.lens / cam.data.sensor_width
    asp = bpy.context.scene.render.resolution_x / bpy.context.scene.render.resolution_y
    Rm = _ring_rot(rd, yaw)
    vis = []
    for i in range(n):
        t = 2 * math.pi * i / n
        q = Mi @ (HANG_C + Rm @ Vector((rd["R"] * math.cos(t), rd["R"] * math.sin(t), 0.0)))
        ok = False
        if q.z < -1e-6:
            x = (q.x / -q.z) * k + 0.5; y = (q.y / -q.z) * k * asp + 0.5
            ok = -margin <= x <= 1 + margin and -margin <= y <= 1 + margin
        vis.append(ok)
    if not any(vis):
        return None
    if all(vis):
        return (0.0, 1.0)
    # contiguous runs on the circle; take the longest
    runs, i0 = [], None
    start = vis.index(False)
    for s in range(1, n + 1):
        i = (start + s) % n
        if vis[i] and i0 is None:
            i0 = i
        if not vis[i] and i0 is not None:
            runs.append((i0, (i - 1) % n)); i0 = None
    i0, i1 = max(runs, key=lambda r: (r[1] - r[0]) % n)
    length = (((i1 - i0) % n) + 1) / n
    entry = i0 / n if rd["dir"] > 0 else i1 / n
    return entry, length


def _schedule(shot, cam, cams, s, e, tau=None, ring_yaw=None, extra=None):
    """Per-ring list of comets: dict(b=launch frame, u0, amp). Ring choice: k mod 3 if that ring is in
    frame when the head arrives, else the in-frame ring that fired longest ago."""
    ks, amp0, amp1 = BEATS[shot]
    comets = {n: [] for n in RINGS}
    last = {n: -1e9 for n in RINGS}
    names = list(RINGS)

    def clock(f):
        if tau is None:
            return f
        f0 = int(math.floor(f)); fr = f - f0
        return tau[f0] + (tau[f0 + 1] - tau[f0]) * fr

    for k in ks:
        b = _beat(k)
        if b < s or b > e - 3:
            continue
        fa = min(e, int(round(b + 3)))
        vis = {}
        for n in names:
            r = _visible_entry(cam, cams[fa], RINGS[n], ring_yaw(n, fa), margin=0.0)
            if r is not None and r[1] > 0.02:
                vis[n] = r
        if extra and any(lo - 4 <= b <= hi for lo, hi in extra.get("busy", [])):
            vis.pop(extra["ring"], None)          # the hit comet owns ring C around the impact
        pref = names[k % 3]
        if pref in vis:
            n = pref
        elif vis:
            n = min(vis, key=lambda x: last[x])
        else:
            continue                              # no ring in frame: the beat is carried by the others
        entry = vis[n][0]
        rd = RINGS[n]
        sp = rd["speed"] / 360.0 * (S7_SPEED_K if shot == 7 else 1.0)
        u0 = entry - rd["dir"] * sp * (clock(fa) - clock(b))
        amp = amp1 if b > 740 else amp0
        comets[n].append(dict(b=b, u0=u0, amp=amp, k=k))
        last[n] = b
    return comets


def _bake_comets(mat, rd, comets, s, e, shot, clock):
    nodes = mat.node_tree.nodes
    sp = rd["speed"] / 360.0 * (S7_SPEED_K if shot == 7 else 1.0)
    slots = [[] for _ in range(NSLOT)]
    for i, c in enumerate(sorted(comets, key=lambda c: c["b"])):
        slots[i % NSLOT].append(c)
    for j in range(NSLOT):
        H, A, L = (nodes[f"Head{j}"].outputs[0], nodes[f"Amp{j}"].outputs[0], nodes[f"Len{j}"].outputs[0])
        lastH = 0.0
        for f in range(s - 1, e + 2):
            h, a, ln = lastH, 0.0, 0.0
            for c in slots[j]:
                t = f - c["b"]
                if -1.0 < t < c.get("life", COMET_LIFE):
                    life = c.get("life", COMET_LIFE)
                    trav = sp * max(0.0, clock(f) - clock(c["b"]))
                    h = c["u0"] + rd["dir"] * trav
                    ln = trav
                    env = min(1.0, max(0.0, t / COMET_IN)) * min(1.0, max(0.0, (life - t) / COMET_OUT))
                    if "decay_from" in c and f > c["decay_from"]:
                        env *= math.exp(-(f - c["decay_from"]) / c["decay_tau"])
                    a = c["amp"] * env
            lastH = h
            H.default_value = h; A.default_value = a; L.default_value = ln
            for sock in (H, A, L):
                sock.keyframe_insert("default_value", frame=f)
    import lib
    lib.set_interp(mat.node_tree, "LINEAR")


def _key_value(mat, name, keys):
    sock = mat.node_tree.nodes[name].outputs[0]
    for f, v in keys:
        sock.default_value = v
        sock.keyframe_insert("default_value", frame=f)


def build_accelerator(ctx, shot, coll):
    import lib
    sc = ctx.sc; cam = ctx.cam
    s, e, _ = lib.SHOT_TABLE[shot]
    frames = list(range(s, e + 1))
    cams = _cam_cache(sc, cam, frames)
    tau = None
    yaw0 = {n: rd["yaw"] for n, rd in RINGS.items()}
    tilt = {n: rd["tilt"] for n, rd in RINGS.items()}
    crack_local = None
    hit = None
    if shot == 7:
        from shots import s07
        tau = s07.make_tau(s, e)
        for n, off in S7_YAW_OFF.items():
            yaw0[n] += off
        # ---- solve P*: camera ray through S7_P at the hit frame, on the sphere |p - C| = R_C
        Mw = cams[S7_HIT]
        k = cam.data.lens / cam.data.sensor_width
        asp = sc.render.resolution_x / sc.render.resolution_y
        dl = Vector(((S7_P[0] - 0.5) / k, (S7_P[1] - 0.5) / (k * asp), -1.0)).normalized()
        o = Mw.translation; dw = (Mw.to_3x3() @ dl).normalized()
        R_C = RINGS["C"]["R"]
        oc = o - HANG_C
        bq = oc.dot(dw); cq = oc.dot(oc) - R_C * R_C
        tq = -bq + math.sqrt(bq * bq - cq)
        Pst = o + dw * tq
        right = Mw.to_3x3().col[0].normalized(); up = Mw.to_3x3().col[1].normalized()
        tdir = right * math.cos(math.radians(S7_SLOPE)) + up * math.sin(math.radians(S7_SLOPE))
        nrm = (Pst - HANG_C).cross(tdir).normalized()
        if nrm.z < 0:
            nrm = -nrm
        tl = math.degrees(math.acos(max(-1.0, min(1.0, nrm.z))))
        yw = math.degrees(math.atan2(nrm.x, -nrm.y))
        tilt["C"] = tl
        yaw0["C"] = yw - RINGS["C"]["prec"] * (S7_HIT - 480)        # so yaw(S7_HIT) = yw exactly
        loc = (_ring_rot(dict(tilt=tl), yw).transposed() @ (Pst - HANG_C))
        u_star = math.atan2(loc.y, loc.x) / (2 * math.pi)
        rC = RINGS["C"]
        crack_local = Vector((math.cos(2 * math.pi * u_star), math.sin(2 * math.pi * u_star), 0.0)) * (rC["R"] - rC["b"])
        # comet direction on C: arrive from the right (with the incoming cube)
        p0 = _project(cam, Mw, _ring_point(dict(rC, tilt=tl), yw, u_star))
        p1 = _project(cam, Mw, _ring_point(dict(rC, tilt=tl), yw, u_star + 0.002))
        RINGS["C"]["dir"] = -1.0 if (p1[0] - p0[0]) > 0 else 1.0     # moving toward -x on screen
        hit = dict(u=u_star, P=Pst)
        print(f"[bg_arched_rotunda] s07 P* = {tuple(round(c, 3) for c in Pst)}  ring C tilt {tl:.1f} yaw {yw:.1f} "
              f"u* {u_star:.4f} screen {p0}")
    for n in RINGS:
        RINGS[n]["tilt"] = tilt[n]

    def ring_yaw(n, f):
        return yaw0[n] + RINGS[n]["prec"] * (f - 480)

    def clock(f):
        if tau is None:
            return f
        f0 = int(math.floor(f)); fr = f - f0
        f0 = max(min(tau), min(max(tau) - 1, f0))
        return tau[f0] + (tau[f0 + 1] - tau[f0]) * fr

    extra = dict(ring="C", busy=[(S7_HIT_LAUNCH, S7_HIT + 6)]) if shot == 7 else None
    comets = _schedule(shot, cam, cams, s, e, tau=tau, ring_yaw=ring_yaw, extra=extra)
    if shot == 7:
        rC = RINGS["C"]
        sp = rC["speed"] / 360.0 * S7_SPEED_K
        u0 = hit["u"] - rC["dir"] * sp * (clock(S7_HIT) - clock(S7_HIT_LAUNCH))
        comets["C"].append(dict(b=S7_HIT_LAUNCH, u0=u0, amp=1.0, k="hit", decay_from=S7_HIT, decay_tau=2.0,
                                life=40.0))
    for n, rd in RINGS.items():
        gim = bpy.data.objects.new(f"{P}Gimbal_{n}", None); coll.objects.link(gim)
        gim.location = HANG_C
        gim.rotation_mode = "XYZ"
        for f in (s - 1, e + 1):
            gim.rotation_euler = (math.radians(rd["tilt"]), 0.0, math.radians(ring_yaw(n, f)))
            gim.keyframe_insert("rotation_euler", frame=f)
        lib.set_interp(gim, "LINEAR")
        me = _ring_mesh(f"{P}Ring_{n}", rd)
        mat = mat_accel(f"MAT_BG_Accel_{n}", shot, rd, crack_local=crack_local if (n == "C" and shot == 7) else None)
        me.materials.append(mat)
        o = bpy.data.objects.new(f"{P}Ring_{n}", me); coll.objects.link(o)
        o.parent = gim
        o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
        o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
        _bake_comets(mat, rd, comets[n], s, e, shot, clock)
        if shot == 7:
            r0, r1, tr = RINGOUT
            keys = [(s - 1, BASE_GLOW), (S7_HIT, BASE_GLOW), (S7_HIT + 2, r0)]
            for f in range(S7_HIT + 3, e + 2):
                keys.append((f, r1 + (r0 - r1) * math.exp(-(f - S7_HIT - 2) / tr)))
            _key_value(mat, "Base", keys)
            if n == "C":
                f0, f1, rr = CRACK_GROW
                _key_value(mat, "CrackR", [(s - 1, 0.0), (f0, 0.0)] +
                           [(f, rr * (1 - (1 - (f - f0) / (f1 - f0)) ** 2)) for f in range(f0 + 1, f1 + 1)])
                ck = []
                for f in range(S7_HIT - 1, 731):
                    if f <= 693:
                        v = 0.0
                    elif f <= 697:
                        v = (f - 693) / 4.0
                    else:
                        v = 0.35 + 0.65 * math.exp(-(f - 697) / 9.0)
                    ck.append((f, v))
                ck.append((e + 1, 0.35)); ck.insert(0, (s - 1, 0.0))
                _key_value(mat, "CrackI", ck)
            lib.set_interp(mat.node_tree, "LINEAR")
        print(f"[bg_arched_rotunda] ring {n}: tilt {rd['tilt']:.1f} yaw0 {yaw0[n]:.1f} comets "
              + ", ".join(f"k{c['k']}@{c['b']:.1f}" for c in comets[n]))
    return comets


# ------------------------------------------------------------------ entry
def apply(ctx, shot):
    global SPRING
    SPRING = SPRING_SHOT.get(shot, SPRING)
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
    pivot = bpy.data.objects.new(P + "Pivot", None); coll.objects.link(pivot)
    for k, phi0 in enumerate(PHI0):
        o = bpy.data.objects.new(f"{P}Facet{k:02d}", me); coll.objects.link(o)
        o.parent = pivot
        o.matrix_basis = _basis(phi0, APOTHEM + THICK / 2)
        gl = bpy.data.objects.new(f"{P}Glow{k:02d}", glow_me); coll.objects.link(gl)
        M = _basis(phi0, GLOW_R); M.translation.z = SILL
        gl.parent = pivot
        gl.matrix_basis = M                       # +Z (normal) points outward: emission is two-sided
        _emitter_vis(gl)
    # bearing phi runs from +Y toward +X (clockwise from above) = a negative rotation about +Z
    keys, interp = _rot_keys(shot)
    for f, deg in keys:
        pivot.rotation_euler = (0.0, 0.0, -math.radians(deg))
        pivot.keyframe_insert("rotation_euler", index=2, frame=f)
    if interp:
        import lib
        lib.set_interp(pivot, interp)
    # The shots' refraction cyc (SET_S6_RefractEnv, r 2.0, transmission rays only) sits INSIDE the rotunda,
    # so ice / liquid / drops refracted a plain taupe sphere, not the set: shards on a flat field lose their
    # dark refraction edges. Grow it past the light-boxes (r 3.6): it stays the open sky / floor for rays
    # leaving through the roof or below, and the ice now refracts the jambs, reveals and windows.
    env = bpy.data.objects.get("SET_S6_RefractEnv")
    if env is not None and shot in REFRACT_SET:
        env.scale = (REFRACT_SET[shot],) * 3
    _area_disk(coll, "LGT_BG3_Top", (0.0, 0.0, 4.0), (0.0, 0.0, 0.0), 3.5, TOP_W[shot], TOP_COLOR,
               receivers=coll, blockers=coll, glossy=False)
    if os.environ.get("MAC_BG_RINGS", "on") != "off":
        build_accelerator(ctx, shot, coll)
    sc.frame_set(keep_f)
