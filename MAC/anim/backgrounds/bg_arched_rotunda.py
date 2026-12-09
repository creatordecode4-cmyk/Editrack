"""MAC ATELIER, shots 6-7: THE ARMILLARY AT MACH (round 3) inside the dimmed plaster rotunda (round 2).

Round 3 (creative pass): three colossal satin pearl-ceramic gimbal bands (SET_BG_arched_rotunda_Ring_A/B/C,
R 1.45 / 1.85 / 2.25 m, centred on the can's hang point) orbit the spiralling can like an armillary /
particle accelerator built by a jeweller. Each band's inner face carries a recessed groove with a frosted
light inlay (MAT_BG_Accel_*); on every 128 BPM beat a light comet (short head, long soft tail) is launched
along the groove of a band that is in frame. Shot 7: one band only (ring C, re-aimed through P*), comets
ride the slow-motion clock, a comet lands exactly behind the ice hit at f694, all grooves ring out and the
groove cracks with a glowing scar. Light-boxes dimmed x0.70 so the bands lead. See build_accelerator().
MAC_BG_RINGS=off renders the round-2 rotunda only (with the dimmed light-boxes).

Round 2 rotunda (unchanged geometry / ROT_KEYS):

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

Calibrated offline (see the notes at the constants). Round 3 measured at 480x270 8 spp, 4 cores, render
only (other builders running): s06 ~3.2 s (rotunda alone 2.9), s07 ~3.8 s (rotunda alone 3.4) per frame.
The bands add ~0.3-0.4 s/frame; the per-frame camera sampling + comet bake adds ~2.3 s once per run.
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
GLOW7_DIM = 0.88   # s07: back near r2 (0.86) so the shards refract the window's light/dark edge again
GLOW = {6: ((1.0 * 0.47, 0.64 * 0.47, 0.45 * 0.47), (1.0 * 0.47, 0.78 * 0.47, 0.62 * 0.47), 0.85 * GLOW_DIM),
        7: ((1.0 * 0.47, 0.62 * 0.47, 0.44 * 0.47), (1.0 * 0.50, 0.76 * 0.50, 0.60 * 0.50), 0.86 * GLOW7_DIM)}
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


# ================================================================== ROUND 3b: THE ARMILLARY AT MACH
# Round 3 put three huge rings (R 1.45-2.25) around the can with the camera INSIDE them: seen from inside, a
# ring's far side projects as a near-straight line (measured: <= 2 % sagitta at any radius / tilt with the
# camera 0.56 m from the centre), so they read as pipes / handrails. Round 3b: the rings are seen from
# OUTSIDE. A nested 3-ring armillary sphere (satin pearl ceramic, R 0.38 / 0.325 / 0.27 m, pinned gimbals)
# floats ~2 m behind the can, left of it on screen, and turns around the can with the orbit (the assembly
# yaws about the hang axis at the camera's own orbit rate), so every frame shows three full ellipses
# (curvature reads as an instrument) while the rotunda sweeps behind. The inner rings swing on their pins
# (B 63 -> 48 deg, C -80 -> -34 deg over the shot: a gyroscope in motion). Placement / gimbal angles were
# solved against the real s06 camera every 6 frames: no ring ever crosses the can or the helix zone (can
# half-width x 2.3 + 3 % of frame), so no crossing / tangency with the hero; every ring stays >= 0.25 open
# (no edge-on slivers) and >= ~75 % in frame.
# Each ring's section is a rounded square with a recessed groove (dark lips) on all four faces carrying a
# frosted light inlay; on every beat a light comet (short bead + ~40 deg soft tail) runs round one ring.
# Shot 7 (100 mm f/8): one ring of the set, re-placed so its groove passes through P* at the ice hit and
# arcs up / down behind the shard cluster as a '(' ; a comet lands on P* at f694, the grooves ring out and
# the groove cracks (glowing scar).
HANG_C = Vector((0.0, 0.0, 0.567))       # = can hang centre in s06 / s07 (base z 0.50 + CAN_H / 2)
BPM_F0, BPM_STEP = 361.0, 14.0625
ARM_AZ0_F = 570                           # assembly frame = camera azimuth frame at this frame
ARM_C = (-0.4290, 2.0098, -0.0627)        # centre, relative to HANG_C, in the f570 frame
ARM_M0 = ((-0.39409, 0.18721, -0.89980),  # ring A basis (columns: in-plane u, in-plane v, normal)
          (-0.81878, -0.51623, 0.25120),
          (-0.41748, 0.83574, 0.35672))
ARM_KAPPA = 1.0                           # assembly yaw = kappa x camera orbit azimuth (it orbits the can)
G1 = ((-0.78435, 0.62032, 0.0), 63.18, 48.03)    # ring B pin axis (A-local) and swing angle f480 -> f660
G2 = ((-0.62032, -0.78435, 0.0), -80.50, -34.02)  # ring C pin axis (B-local) and swing angle
# name: R, section half-size (axial a, radial b), comet speed deg/frame, direction
RINGS = {
    "A": dict(R=0.380, speed=6.4, dir=1.0),
    "B": dict(R=0.305, speed=4.8, dir=-1.0),
    "C": dict(R=0.230, speed=3.2, dir=1.0),
}
SEC_A, SEC_B = 0.040, 0.010      # hoop section: an 8 cm wide, 2 cm thick band (armillary strip; rings 7.5 cm apart)
SEC_CR = 0.0045                  # corner radius
GROOVE_G = 0.0150                # groove half-width (3 cm channel of the 8 cm band: ~11 px at 640 in s06, ~28 px in s07)
GROOVE_D = 0.0030                # groove depth
LIP_W = 0.0040                   # dark lip either side of the channel
NSLOT = 3                        # comet slots per ring
COMET_LIFE, COMET_IN, COMET_OUT = 28.0, 2.0, 8.0
HEAD_W = 0.0065                  # head gaussian width (rev): a short bead (~3 % of frame incl. smear)
TAIL_L = 0.111                   # tail e-folding (rev) ~40 deg
TAIL_K = 0.60                    # tail level at the head, relative to the head peak
SHUTTER = 0.5
INLAY_COL = (1.0, 0.64, 0.45)
CRACK_COL = (1.0, 0.93, 0.85)
PEARL = (0.70, 0.665, 0.635)     # satin pearl ceramic albedo: cooler than the plaster, still warm-pearl
PEARL_LIFT = {6: 0.085, 7: 0.07}  # pre-lit lift (emission = albedo * lift)
GLAZE = (0.10, 0.095, 0.09)        # glazed rim: room reflection at grazing angles (fresnel), camera rays
SHEEN = (0.14, 0.13, 0.12)       # skylight sheen on up-facing rounded edges
GROOVE_ALB = 0.50
GLINT = (0.55, 0.53, 0.50)       # skylight glint strength (camera rays), see mat_accel
GLINT_DIR, GLINT_EXP = (0.0, 0.0, 1.0), 24.0
INNER_K = 0.80                   # inner (concave) faces darker than the outer: the bands read as strips
LIP_ALB = 0.45
TICK_DARK = 0.88                 # engraved 5-deg graduations on the flat faces
INLAY_GAIN = {6: 0.9, 7: 0.45}    # linear emission per unit inlay signal (calibrated at 640x360 16 spp)
BASE_GLOW = {6: 0.35, 7: 0.25}   # dormant groove glow, relative to a comet head of 1.0
HEAD_SPILL = 0.35                # the head's light bleeding through the frosted inlay onto the faces (reads through the DOF)
TAIL_SPILL = 0.40                # the tail's share on the faces
BEATS = {6: (range(9, 22), 1.0, 1.0), 7: (range(22, 32), 0.7, 0.5)}
CALM6 = (0.0, 0.40, 0.60, 1.0, 0.10, 0.7)   # shot 6 upper-left soft calm on the inlay (no MG text in 6-7)
# ---- shot 7 (100 mm f/8): one ring through P* at the hit, a '(' arc behind the shard cluster
S7_P = (0.62, 0.45)              # window coords (x right, y up) of P* at f694
S7_DEPTH = 1.90                  # distance along the camera ray to P* (m)
S7_R = 0.30
S7_OPEN = 42.0                   # ring normal turned from the view axis about the camera up (deg): an ellipse, not a flat disc
S7_HIT, S7_HIT_LAUNCH = 694, 680
S7_DIR_DOWN = True               # the hit comet comes down onto P* (top of the '(')
RINGOUT = (2.5, 1.11, 12.0)      # base glow multiplier peak (f694-696), settles to, decay tau (frames)
CRACK_GROW = (694, 699, 0.060)   # crack radius 0 -> 0.06 m around P* (+-11 deg of arc)
CRACK_GAIN = 0.4


def _beat(k):
    return BPM_F0 + BPM_STEP * k


def _axis_rot(axis, deg):
    return Matrix.Rotation(math.radians(deg), 3, Vector(axis).normalized())


def _section(a, b, cr, g, gd, n_face=14, n_corner=5):
    """Closed (rho, zeta) polygon of a rounded-rect hoop section (a axial, b radial half-sizes), a groove of
    half-width g / depth gd along the centre of the outer and inner (broad) faces."""
    def depth(s):
        t = min(1.0, max(0.0, (g - abs(s)) / (0.3 * g)))
        return gd * t * t * (3 - 2 * t)
    pts = []
    # each face: (origin, along, inward normal), s from -(half - cr) .. +(half - cr)
    faces = [((b, 0.0), (0.0, 1.0), (-1.0, 0.0), a),     # outer (+rho), going +zeta
             ((0.0, a), (-1.0, 0.0), (0.0, -1.0), b),    # top (+zeta), going -rho
             ((-b, 0.0), (0.0, -1.0), (1.0, 0.0), a),    # inner (-rho), going -zeta
             ((0.0, -a), (1.0, 0.0), (0.0, 1.0), b)]     # bottom (-zeta), going +rho
    corners = [(b - cr, a - cr, 0.0), (-b + cr, a - cr, 90.0), (-b + cr, -a + cr, 180.0), (b - cr, -a + cr, 270.0)]
    for fi, ((o, al, inw, half), (cx, cz, a0)) in enumerate(zip(faces, corners)):
        L = half - cr
        grooved = fi in (0, 2)
        nf = n_face if grooved else 2
        ss = [-L + 2 * L * i / nf for i in range(nf + 1)]
        if grooved:
            ss = sorted(set(ss + [-g, -0.85 * g, -0.7 * g, 0.7 * g, 0.85 * g, g]))
        for s_ in ss[:-1]:
            dd = depth(s_) if grooved else 0.0
            pts.append((o[0] + al[0] * s_ + inw[0] * dd, o[1] + al[1] * s_ + inw[1] * dd))
        for i in range(n_corner + 1):
            t = math.radians(a0 + 90.0 * i / n_corner)
            pts.append((cx + cr * math.cos(t), cz + cr * math.sin(t)))
        pts.pop()        # the last corner point = the next face's first point
    return pts


def _ring_mesh(name, R, nu=240):
    sec = _section(SEC_B, SEC_A, SEC_CR, GROOVE_G, GROOVE_D)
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
    me.set_sharp_from_angle(angle=math.radians(40))
    return me


def _val(g, name, v=0.0):
    n = g.N.new("ShaderNodeValue"); n.name = name; n.label = name
    n.outputs[0].default_value = v
    return n


def mat_accel(name, shot, R, speed, direction, crack_local=None):
    """Satin pearl ceramic ring + frosted groove inlay carrying the comets (and the s07 crack).
    Camera rays: real Principled (coat for a crisp glossy line) + pre-lit emission; other rays: emission proxy.
    Value nodes: Head{j} (rev), Amp{j}, Len{j} (travelled rev), Base, (CrackI, CrackR)."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.30
    b.inputs["Coat Weight"].default_value = 0.70
    b.inputs["Coat Roughness"].default_value = 0.10
    b.inputs["Specular IOR Level"].default_value = 0.55
    tc = nt.nodes.new("ShaderNodeTexCoord")
    ox, oy, oz = g.sep(tc.outputs["Object"])
    u = g.math("DIVIDE", g.math("ARCTAN2", oy, ox), 2 * math.pi)                 # -0.5 .. 0.5 rev
    rho = g.math("SUBTRACT", g.vmath("LENGTH", g.comb(ox, oy, 0.0)), R)
    arho = g.math("ABSOLUTE", rho); az = g.math("ABSOLUTE", oz)
    gw = GROOVE_G
    on_cyl = g.maprange(arho, SEC_B * 0.45, SEC_B * 0.65, interp="SMOOTHSTEP")  # outer / inner faces
    groove = g.math("MULTIPLY", g.maprange(az, gw, gw * 0.75, interp="SMOOTHSTEP"), on_cyl)   # broad faces only

    def lip(x, onf):
        return g.math("MULTIPLY", g.math("MULTIPLY", g.maprange(x, gw + LIP_W, gw + 0.0008, interp="SMOOTHSTEP"),
                                         g.maprange(x, gw * 0.75, gw, interp="SMOOTHSTEP")), onf)
    lips = lip(az, on_cyl)
    # comets
    base = _val(g, "Base", BASE_GLOW[shot])
    mb = speed * SHUTTER / 360.0
    com = None; head_sum = None
    for j in range(NSLOT):
        H = _val(g, f"Head{j}"); A = _val(g, f"Amp{j}"); Ln = _val(g, f"Len{j}")
        d = g.math("SUBTRACT", g.math("FRACT", g.math("ADD", g.math("MULTIPLY", g.math("SUBTRACT", H.outputs[0], u),
                                                                                  direction), 0.5)), 0.5)
        dd = g.math("SUBTRACT", d, g.math("MINIMUM", g.math("MAXIMUM", d, 0.0), mb))     # distance to the smear
        head = g.math("EXPONENT", g.math("MULTIPLY", -1.0, g.math("POWER", g.math("DIVIDE", dd, HEAD_W), 2.0)))
        tail = g.math("EXPONENT", g.math("DIVIDE", g.math("MAXIMUM", d, 0.0), -TAIL_L))
        tail = g.math("MULTIPLY", tail, g.math("MULTIPLY", g.math("GREATER_THAN", d, 0.0),
                                               g.maprange(d, Ln.outputs[0], g.math("SUBTRACT", Ln.outputs[0], 0.01),
                                                          interp="SMOOTHSTEP")))
        c = g.math("MULTIPLY", A.outputs[0], g.math("ADD", head, g.math("MULTIPLY", tail, TAIL_K)))
        hs = g.math("MULTIPLY", A.outputs[0], head)
        com = c if com is None else g.math("ADD", com, c)
        head_sum = hs if head_sum is None else g.math("ADD", head_sum, hs)
    sig = g.math("ADD", base.outputs[0], com)
    gain = INLAY_GAIN[shot]
    inlay = g.math("MULTIPLY", g.math("MULTIPLY", sig, groove), gain)
    # the bead's light diffuses through the frosted inlay into the glaze around it (reads through the blur)
    spill = g.math("ADD", g.math("MULTIPLY", head_sum, HEAD_SPILL),
                   g.math("MULTIPLY", g.math("SUBTRACT", com, head_sum), TAIL_SPILL))
    spill = g.math("MULTIPLY", g.math("MULTIPLY", spill, g.math("SUBTRACT", 1.0, groove)), gain)
    light = g.math("ADD", inlay, spill)
    em_col = g.scale(INLAY_COL, light)
    if crack_local is not None:
        ci = _val(g, "CrackI"); cr = _val(g, "CrackR")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 90.0
        nz.inputs["Detail"].default_value = 3.0
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        pv = g.vmath("ADD", tc.outputs["Object"], g.scale(g.vmath("SUBTRACT", nz.outputs["Color"], (0.5, 0.5, 0.5)), 0.010))
        vor = nt.nodes.new("ShaderNodeTexVoronoi"); vor.feature = "DISTANCE_TO_EDGE"
        vor.inputs["Scale"].default_value = 32.0
        vor.inputs["Randomness"].default_value = 1.0
        nt.links.new(pv, vor.inputs["Vector"])
        lines = g.maprange(vor.outputs["Distance"], 0.16, 0.04, interp="SMOOTHSTEP")
        dist = g.vmath("DISTANCE", tc.outputs["Object"], tuple(crack_local))
        region = g.maprange(dist, cr.outputs[0], g.math("MULTIPLY", cr.outputs[0], 0.45), interp="SMOOTHSTEP")
        core = g.maprange(dist, 0.0, g.math("MULTIPLY", cr.outputs[0], 0.55), 1.0, 0.0, interp="SMOOTHSTEP")
        where = g.math("ADD", 0.45, g.math("MULTIPLY", groove, 0.55))         # brightest in the groove
        k = g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", lines, region), g.math("MULTIPLY", core, 0.7)), where)
        crack_em = g.math("MULTIPLY", g.math("MULTIPLY", k, ci.outputs[0]), CRACK_GAIN)
        em_col = g.vmath("ADD", em_col, g.scale(CRACK_COL, crack_em))
    if shot == 6:
        em_col = g.scale(em_col, window_calm(g, *CALM6))
    # ceramic: graduations every 5 deg (long every 30) on the flat faces, outside the groove
    tick_u = g.math("ABSOLUTE", g.math("SUBTRACT", g.math("FRACT", g.math("MULTIPLY", u, 72.0)), 0.5))
    tick = g.maprange(tick_u, 0.5 - 0.05, 0.5 - 0.02, 0.0, 1.0, interp="SMOOTHSTEP")      # 1 between ticks
    tick_zone = g.math("MULTIPLY", on_cyl, g.maprange(az, gw + LIP_W + 0.001, gw + LIP_W + 0.003, interp="SMOOTHSTEP"))
    tick_zone = g.math("MULTIPLY", tick_zone, g.maprange(az, SEC_A - 0.006, SEC_A - 0.009, interp="SMOOTHSTEP"))
    tk = g.math("SUBTRACT", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", 1.0, tick), g.math("MULTIPLY", tick_zone, 1.0 - TICK_DARK)))
    alb_k = g.math("MULTIPLY", tk, g.maprange(groove, 0.0, 1.0, 1.0, GROOVE_ALB))
    alb_k = g.math("MULTIPLY", alb_k, g.maprange(lips, 0.0, 1.0, 1.0, LIP_ALB))
    alb_k = g.math("MULTIPLY", alb_k, g.maprange(rho, -0.004, 0.004, INNER_K, 1.0))   # inner faces sit in the sphere's shade
    alb = g.scale(PEARL, alb_k)
    nt.links.new(alb, b.inputs["Base Color"])
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    nz_ = g.sep(geo.outputs["Normal"])[2]
    sheen = g.math("POWER", g.math("MAXIMUM", nz_, 0.0), 3.0)
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    glaze = g.math("MULTIPLY", lw.outputs["Fresnel"], g.math("SUBTRACT", 1.0, groove))
    em = g.vmath("ADD", g.scale(alb, PEARL_LIFT[shot]), g.scale(SHEEN, sheen))
    em = g.vmath("ADD", em, g.scale(GLAZE, glaze))
    # studio glint: the skylight's reflection along each band (a crisp glossy line = glazed ceramic, not plastic)
    refl = g.vmath("REFLECT", geo.outputs["Incoming"], geo.outputs["Normal"])
    spec = g.math("POWER", g.math("MAXIMUM", g.vmath("DOT_PRODUCT", refl, Vector(GLINT_DIR).normalized()), 0.0), GLINT_EXP)
    spec = g.math("MULTIPLY", spec, g.math("SUBTRACT", 1.0, groove))
    em = g.vmath("ADD", em, g.scale(GLINT, spec))
    em = g.vmath("ADD", em, em_col)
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


def mat_pin(name):
    m = _newmat(name)
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.86, 0.74, 0.62, 1.0)      # satin champagne metal
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Roughness"].default_value = 0.28
    b.inputs["Emission Color"].default_value = (0.10, 0.085, 0.07, 1.0)
    b.inputs["Emission Strength"].default_value = 1.0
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
    return (q.x / -q.z) * k + 0.5, (q.y / -q.z) * k * (16.0 / 9.0) + 0.5


def _bake_comets(mat, speed, direction, comets, s, e, clock):
    nodes = mat.node_tree.nodes
    sp = speed / 360.0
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
                life = c.get("life", COMET_LIFE)
                if -1.0 < t < life:
                    trav = sp * max(0.0, clock(f) - clock(c["b"]))
                    h = c["u0"] + direction * trav
                    ln = trav
                    env = min(1.0, max(0.0, t / COMET_IN)) * min(1.0, max(0.0, (life - t) / COMET_OUT))
                    if "decay_from" in c and f > c["decay_from"]:
                        env *= math.exp(-(f - c["decay_from"]) / c["decay_tau"])
                    a = c["amp"] * env * (0.0 if os.environ.get("MAC_ACCEL_NOCOMET") else 1.0)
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


def _ring_object(coll, name, R, mat, parent):
    me = _ring_mesh(name, R)
    me.materials.append(mat)
    o = bpy.data.objects.new(name, me); coll.objects.link(o)
    o.parent = parent
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    o.rotation_mode = "QUATERNION"
    return o


def _pin(coll, name, mat, parent, axis_local, r0, r1):
    """Gimbal pin (satin metal) along a ring-local axis between radii r0 and r1, at both ends."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=16, radius1=0.011, radius2=0.011,
                          depth=(r1 - r0) + 0.03)
    bm.to_mesh(me); bm.free()
    me.materials.append(mat)
    me.shade_smooth()
    ax = Vector(axis_local).normalized()
    rot = ax.to_track_quat("Z", "Y").to_matrix().to_4x4()
    out = []
    for sgn in (1.0, -1.0):
        o = bpy.data.objects.new(f"{name}_{'p' if sgn > 0 else 'n'}", me); coll.objects.link(o)
        o.parent = parent
        o.matrix_basis = Matrix.Translation(ax * (sgn * 0.5 * (r0 + r1))) @ rot
        o.visible_diffuse = False; o.visible_shadow = False
        out.append(o)
    return out


def _schedule6(cams, ring_pts_fn, s, e):
    """Shot 6 comets: beat k -> ring 'ABC'[k % 3]; launch angle chosen so the head is in frame from launch,
    runs on the near (front) half of its ring, stays out of the upper-left calm and in the lower 2/3."""
    ks, amp, _ = BEATS[6]
    comets = {n: [] for n in RINGS}
    for k in ks:
        b = _beat(k)
        if b < s or b > e - 3:
            continue
        n = "ABC"[k % 3]
        rd = RINGS[n]
        best = None
        for i in range(72):
            u0 = i / 72.0
            sc = 0.0
            for dt in (1, 4, 8, 12, 16, 20):
                f = min(e, int(round(b + dt)))
                u = u0 + rd["dir"] * rd["speed"] / 360.0 * (f - b)
                p, front = ring_pts_fn(n, f, u)
                xy = _project(cams[f]["cam"], cams[f]["M"], p)
                if xy is None:
                    sc -= 3; continue
                x, y = xy
                if not (0.03 < x < 0.97 and 0.04 < y < 0.96):
                    sc -= 3 if dt <= 4 else 1.5
                    continue
                sc += 1.0 + (0.6 if front else 0.0) - (0.8 if (x < 0.42 and y > 0.58) else 0.0) - (0.5 if y > 0.75 else 0.0)
            if best is None or sc > best[0]:
                best = (sc, u0)
        comets[n].append(dict(b=b, u0=best[1], amp=amp, k=k))
    return comets


def build_armillary6(ctx, coll):
    """Shot 6: the nested armillary, orbiting the can with the camera."""
    import lib
    sc = ctx.sc; cam = ctx.cam
    s, e, _ = lib.SHOT_TABLE[6]
    Mw = _cam_cache(sc, cam, range(s, e + 1))
    az = {}
    prev = None
    for f in range(s, e + 1):
        p = Mw[f].translation
        a = math.atan2(p.y, p.x)
        if prev is not None:
            while a - prev > math.pi: a -= 2 * math.pi
            while a - prev < -math.pi: a += 2 * math.pi
        az[f] = a; prev = a
    th = {f: ARM_KAPPA * (az[f] - az[ARM_AZ0_F]) for f in az}
    root = bpy.data.objects.new(P + "Armillary", None); coll.objects.link(root)
    root.location = HANG_C
    for f in range(s - 1, e + 2):
        ff = min(e, max(s, f))
        root.rotation_euler = (0.0, 0.0, th[ff]); root.keyframe_insert("rotation_euler", index=2, frame=f)
    lib.set_interp(root, "LINEAR")
    M0 = Matrix(ARM_M0)
    cvec = Vector(ARM_C)

    def ring_M(n, f):
        t = (f - s) / (e - s)
        if n == "A":
            return M0
        MB = _axis_rot(M0 @ Vector(G1[0]), G1[1] + (G1[2] - G1[1]) * t) @ M0
        if n == "B":
            return MB
        return _axis_rot(MB @ Vector(G2[0]), G2[1] + (G2[2] - G2[1]) * t) @ MB

    def world_M(n, f):
        return Matrix.Translation(HANG_C) @ Matrix.Rotation(th[f], 4, "Z") @ Matrix.Translation(cvec) @ ring_M(n, f).to_4x4()

    def ring_pt(n, f, u):
        R = RINGS[n]["R"]; t = 2 * math.pi * u
        W = world_M(n, f)
        p = W @ Vector((R * math.cos(t), R * math.sin(t), 0.0))
        ctr = W.translation
        camp = Mw[f].translation
        return p, (p - camp).length < (ctr - camp).length

    cams = {f: dict(cam=cam, M=Mw[f]) for f in Mw}
    comets = _schedule6(cams, ring_pt, s, e)
    pin_m = mat_pin("MAT_BG_Accel_Pin")
    objs = {}
    for n, rd in RINGS.items():
        mat = mat_accel(f"MAT_BG_Accel_{n}", 6, rd["R"], rd["speed"], rd["dir"])
        o = _ring_object(coll, f"{P}Ring_{n}", rd["R"], mat, root)
        o.location = cvec
        prevq = None
        for f in range(s - 1, e + 2):
            ff = min(e, max(s, f))
            q = ring_M(n, ff).to_quaternion()
            if prevq is not None:
                q.make_compatible(prevq)
            prevq = q
            o.rotation_quaternion = q; o.keyframe_insert("rotation_quaternion", frame=f)
        lib.set_interp(o, "LINEAR")
        _bake_comets(mat, rd["speed"], rd["dir"], comets[n], s, e, lambda f: f)
        objs[n] = o
        print(f"[bg_arched_rotunda] s06 ring {n}: R {rd['R']} comets "
              + ", ".join(f"k{c['k']}@{c['b']:.1f}/u{c['u0']:.2f}" for c in comets[n]))
    RA, RB, RC = (RINGS[n]["R"] for n in "ABC")
    _pin(coll, P + "Pin_AB", pin_m, objs["A"], G1[0], RB + SEC_B - 0.004, RA - SEC_B + 0.004)
    _pin(coll, P + "Pin_BC", pin_m, objs["B"], G2[0], RC + SEC_B - 0.004, RB - SEC_B + 0.004)
    return comets


def build_ring7(ctx, coll):
    """Shot 7: one armillary ring through P* (the hit point), a '(' arc behind the shard cluster."""
    import lib
    from shots import s07
    sc = ctx.sc; cam = ctx.cam
    s, e, _ = lib.SHOT_TABLE[7]
    tau = s07.make_tau(s, e)

    def clock(f):
        f0 = int(math.floor(f)); fr_ = f - f0
        f0 = max(min(tau), min(max(tau) - 1, f0))
        return tau[f0] + (tau[f0 + 1] - tau[f0]) * fr_
    Mw = _cam_cache(sc, cam, range(s, e + 1))
    M = Mw[S7_HIT]
    k = cam.data.lens / cam.data.sensor_width
    dl = Vector(((S7_P[0] - 0.5) / k, (S7_P[1] - 0.5) / (k * 16.0 / 9.0), -1.0)).normalized()
    R3 = M.to_3x3().normalized()
    dw = R3 @ dl
    Pst = M.translation + dw * S7_DEPTH
    right, up = R3.col[0], R3.col[1]
    view = -dw
    n = (_axis_rot(up, S7_OPEN) @ view).normalized()           # ring normal: turned from the view axis
    t = (up - n * up.dot(n)).normalized()                     # tangent at P* (screen-vertical)
    w = n.cross(t).normalized()
    if w.dot(right) < 0:
        w = -w
    C = Pst + w * S7_R                                        # P* is the leftmost point: a '(' arc
    xa = (Pst - C).normalized(); ya = n.cross(xa)
    Mr = Matrix((xa, ya, n)).transposed()                     # ring local: u = 0 at P*
    rd = dict(R=S7_R, speed=RINGS["A"]["speed"], dir=1.0)
    # the hit comet comes DOWN onto P*: pick the direction whose screen y decreases at P*
    pa = _project(cam, M, C + Mr @ Vector((S7_R * math.cos(0.02), S7_R * math.sin(0.02), 0.0)))
    pb = _project(cam, M, Pst)
    rd["dir"] = -1.0 if (pa[1] > pb[1]) == S7_DIR_DOWN else 1.0
    print(f"[bg_arched_rotunda] s07 P* {tuple(round(c, 3) for c in Pst)} centre {tuple(round(c, 3) for c in C)} "
          f"screen P* {pb} dir {rd['dir']}")
    sp = rd["speed"] / 360.0

    # comets on the slow-motion clock; the hit comet owns the ring around the impact
    ks, amp0, amp1 = BEATS[7]
    comets = []
    for kk in ks:
        b = _beat(kk)
        if b < s or b > e - 3 or (S7_HIT_LAUNCH - 6 <= b <= S7_HIT + 8):
            continue
        # launch from the top of the '(' (just out of frame) so the head enters within ~3 frames
        best = None
        for i in range(72):
            u0 = i / 72.0
            sc_ = 0.0
            for dt in (2, 6, 12, 20):
                f = min(e, int(round(b + dt)))
                u = u0 + rd["dir"] * sp * (clock(f) - clock(b))
                q = C + Mr @ Vector((S7_R * math.cos(2 * math.pi * u), S7_R * math.sin(2 * math.pi * u), 0.0))
                xy = _project(cam, Mw[f], q)
                ok = xy is not None and 0.0 < xy[0] < 1.0 and 0.0 < xy[1] < 1.0
                sc_ += (1.0 if ok else -2.0) * (2.0 if dt == 2 else 1.0)
            if best is None or sc_ > best[0]:
                best = (sc_, u0)
        comets.append(dict(b=b, u0=best[1], amp=amp1 if b > 740 else amp0, k=kk))
    u_hit = 0.0
    u0 = u_hit - rd["dir"] * sp * (clock(S7_HIT) - clock(S7_HIT_LAUNCH))
    comets.append(dict(b=S7_HIT_LAUNCH, u0=u0, amp=1.0, k="hit", decay_from=S7_HIT, decay_tau=2.0, life=40.0))
    mat = mat_accel("MAT_BG_Accel_S7", 7, S7_R, rd["speed"], rd["dir"],
                    crack_local=Vector((S7_R, 0.0, 0.0)))
    root = bpy.data.objects.new(P + "Ring7_Root", None); coll.objects.link(root)
    o = _ring_object(coll, P + "Ring_S7", S7_R, mat, root)
    o.location = C
    o.rotation_quaternion = Mr.to_quaternion()
    _bake_comets(mat, rd["speed"], rd["dir"], comets, s, e, clock)
    r0, r1, tr = RINGOUT
    b0 = BASE_GLOW[7]
    keys = [(s - 1, b0), (S7_HIT, b0), (S7_HIT + 2, b0 * r0)]
    for f in range(S7_HIT + 3, e + 2):
        keys.append((f, b0 * (r1 + (r0 - r1) * math.exp(-(f - S7_HIT - 2) / tr))))
    _key_value(mat, "Base", keys)
    f0, f1, rr = CRACK_GROW
    _key_value(mat, "CrackR", [(s - 1, 0.0), (f0, 0.0)] +
               [(f, rr * (1 - (1 - (f - f0) / (f1 - f0)) ** 2)) for f in range(f0 + 1, f1 + 1)])
    ck = [(s - 1, 0.0)]
    for f in range(S7_HIT - 1, 731):
        if f <= 693:
            v = 0.0
        elif f <= 697:
            v = (f - 693) / 4.0
        else:
            v = 0.35 + 0.65 * math.exp(-(f - 697) / 9.0)
        ck.append((f, v))
    ck.append((e + 1, 0.35))
    _key_value(mat, "CrackI", ck)
    lib.set_interp(mat.node_tree, "LINEAR")
    print("[bg_arched_rotunda] s07 comets " + ", ".join(f"k{c['k']}@{c['b']:.1f}" for c in comets))
    return comets


def build_accelerator(ctx, shot, coll):
    if shot == 6:
        return build_armillary6(ctx, coll)
    return build_ring7(ctx, coll)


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
