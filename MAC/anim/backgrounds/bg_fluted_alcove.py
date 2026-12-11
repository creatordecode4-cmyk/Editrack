"""MAC ATELIER, shots 1-3, round 3 (creative pass): CONDENSATION GLASS THAT BREATHES.

The can's own cold sweat becomes the room. The plaster reed alcove of round 2 is rebuilt as back-lit
reeded, frosted cast glass beaded with condensation, and the room answers the product's first two sounds
(the tink at f56, the pop at f243) and the 128 BPM grid (beat k = 361 + 14.0625 k).
Shared helpers / node groups (beat, emitter_vis, G, NG_BeadGlass, NG_PrelitIce, NG_CitrusSlice) live in
anim/backgrounds/_ng_common.py.

Layout is unchanged from round 2 (placed for the locked lenses; see the probe notes below):
  - SET_BG_fluted_alcove_Reeds : the two outer reed arcs (R 0.85, 60 mm pitch): back-lit reeded glass, each
                                 convex reed lenses the light box into a soft vertical line, NG_BeadGlass beads.
  - SET_BG_fluted_alcove_Pier  : pier behind the can (+ jambs + sill): matte mid-taupe limewash, unbeaded, so
                                 the can silhouette, lid rim and the can's own beads keep contrast.
  - SET_BG_fluted_alcove_Window: the panes either side of the pier: reeded condensation glass (26 mm flutes),
                                 two bead octaves (a few big 8-16 mm lensing drops on a dense 5-9 mm field,
                                 density varying in soft patches), bead lift tinted peach (the lamp through the
                                 bead lens). Shot 2: drops L1/R1 slip on beat k=-13 (f178.2), L2 on k=-12
                                 (f192.25), stick-slip on a fixed meandering path. A running drop wipes the
                                 frost: its trail shows the bare peach lamp (a peach slash through pearl frost),
                                 held 8 frames then refrosting over 40. Beat k=-11 (f206.3): +6 % glint flick.
                                 The flute sparkle follows a key azimuth turning 200 -> 220 deg over f90-300.
  - shot 1  SET_BG_fluted_alcove_S1Glow : frosted light-box card. At the tink (f56) a warm ripple runs out
            from the impact's projection on the card (0.010 m/frame, with a glowing wake), echoes on k=-21
            (f65.7) and k=-20 (f79.75); it brightens AND swings the hue toward the peach lamp at constant
            luminance, under a hue-preserving soft cap (corners <= ~205 sRGB). The floor (only, via light
            linking) sees the card in reflection, so the left strip pulses too.
  - shot 3  SET_BG_fluted_alcove_S3Reeds: near reed arc (R 0.40) in reed glass at plaster level, with an
            'exhale' wave rolling outward from behind the tab (+8 %, +4 % cap at camera x > 0.40).
            SET_BG_fluted_alcove_S3Lane0-2 : three frosted lamp lanes at camera x 0.27 / 0.14 / 0.02 (32 mm,
            merging into one luminous zone under the ~7 cm blur). On the pop a broad soft clearing front
            (0.05 m band, ease-out, 10 frames) runs top-down, nearest the can first (+1 frame each); cleared
            glass shows the lamp at 1.10x, settling to 1.03x.
Emitters are seen, never sampled (no new noise, no new sampled lights). All animation is keyframed on
material Value nodes in GLOBAL frames.

Probe (bpy, thin lens, 36 mm sensor) of the locked cameras:
  s01 f0-89 : cam fixed, 100 mm f/7.1; the top ~15 % of frame is the card (bottom 2 cm of it), the rest of the
              background is the glossy floor at 0.35-0.47 m; blur 0.79-0.85 frame width.
  s02 f168  : window 1.06 m, blur 0.43; f180: 1.23 m, blur 0.098; f195: 1.43 m, blur 0.044; f206: 1.49 m,
              blur 0.037 (24 px at 640). f206: outer reeds x<0.074 / x>0.926, panes 0.074-0.227 / 0.773-0.926,
              pier 0.227-0.773, can 0.382-0.618; ~1.2 px/mm on the window.
  s03 f240-264: arc 0.53-0.56 m, blur ~0.3 frame (~7 cm); only arc z 0.03-0.11 m is in frame (upper half).
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from ._ng_common import G, beat, bead_glass, emitter_vis, no_light_sampling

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

# ---- pier plaster (round-2 values, unchanged: mid taupe behind both can edges)
PLASTER = (0.36, 0.29, 0.24)
LIFT = 0.06
CREST = 0.30
RAKE_W = 7.0
COVE = (0.035, 0.40)                 # cove ribbon (height m, emission strength)
SPILL = (0.12, 0.10)
SPILL_COL = (1.0, 0.62, 0.42)
COVE_COL = (1.0, 0.66, 0.47)
EXCLUDE = {3: ["LGT_S3_FloorWash"]}

# ---- outer reed glass (back-lit): glow ramp peach foot -> pearl top, lensed crest line, beads
REED_PEACH = (0.50, 0.36, 0.28)
REED_PEARL = (0.40, 0.375, 0.35)
REED_LO, REED_HI = 0.48, 0.32       # seam level, crest (lens line) gain
REED_ALBEDO = (0.10, 0.085, 0.075)

# ---- window panes (shot 2 anchor)
WIN_PEACH = (0.62, 0.45, 0.36)
WIN_PEARL = (0.52, 0.47, 0.425)
WIN_KNEE, WIN_MAX = 0.62, 0.74      # soft per-channel shoulder (round 2 hard-clamped at 0.65)
WIN_BASE = 0.80                     # frosted level: leaves headroom so beads / wet trails read as brighter glass
PIER_X = WIN_D * math.tan(math.radians(PIER_HW))          # pier edge in window object x
PANE_X = (PIER_X + WIN_D * math.tan(math.radians((GAP[1] - GAP[0]) / 2))) / 2   # pane centre
FLUTE_P = 0.026                     # flute pitch (m): 31 px at f206, > the 24 px blur disc (12 mm would vanish)
BEAD_SCALE, BEAD_RMIN, BEAD_RMAX = 22.0, 0.008, 0.016
BEAD_CRESC, BEAD_CORE, BEAD_RIM = 0.70, 0.28, 0.30
FINE_SCALE, FINE_RMIN, FINE_RMAX, FINE_AMP = 46.0, 0.0050, 0.0090, 0.40   # dense fine condensation octave
BEAD_WARM = (0.56, 0.41, 0.33)      # bead lift colour (~WIN_PEACH, lamp seen through the bead lens)
LAMP = tuple(c * 0.84 for c in (0.95, 0.66, 0.50))   # bare lamp seen through a wiped trail (under WIN_MAX)
TRAIL_MIX = 0.92
HEAD_BASE, HEAD_CRESC, HEAD_RIM = 0.80, 0.40, 0.45
BEAD_MARGIN = 0.015                 # bead-free margin beside each pier edge
GRAIN = 0.04
HEAD_R = 0.016
TRAIL_SIG = 0.0125
TRAIL_AMT = 0.85                    # a running drop wets the frost clear: the lamp behind reads brighter
TRAIL_FADE = 40.0
TRAIL_HOLD = 8.0                    # the wet track stays clear a moment, then refrosts over 40 frames
Z_START = 0.24
_K13, _K12, _K11 = beat(-13), beat(-12), beat(-11)
DROPS = [  # (name, lane x in window object space, [(frame, world z)], path phase)
    ("L1", -PANE_X, [(178, 0.24), (186, 0.20), (190, 0.20), (199, 0.13), (202, 0.13), (209, 0.08)], 0.3),
    ("R1", +PANE_X, [(180, 0.24), (188, 0.20), (192, 0.20), (201, 0.13), (204, 0.13), (211, 0.08)], 2.1),
    ("L2", -PANE_X + 0.022, [(192, 0.24), (200, 0.19), (204, 0.19), (209, 0.15)], 4.4),
]

# ---- shot 1 glow card + tink ripple
S1_DIST = 0.30
S1_W, S1_Z1 = 0.46, 0.17
S1_PEARL = (0.80, 0.76, 0.70)
S1_PEACH = (0.84, 0.60, 0.46)
S1_HOT = (1.0, 0.66, 0.47)          # hue the pulse swings toward (peach lamp, normalised to max 1)
S1_GRAD = 0.075
S1_LEVEL = 0.85                     # resting level: room for the pulse under the cap
S1_KNEE, S1_TOP = 0.54, 0.64        # hue-preserving soft cap: corners stay <= ~205 sRGB, below the lid metal
S1_RING_W = 0.035
S1_V = 0.010                        # ring speed (m / frame): reaches the framed card band ~5-9 f after a hit
S1_WAKE = 0.35
S1_A = (0.80, 0.42, 0.24)           # ring amplitudes (tink, k=-21, k=-20)
S1_HUE, S1_HUE_MAX = 0.8, 0.45
S1_TAU = 14.0
S1_STARTS = (56.0, beat(-21), beat(-20))
S1_GLOSSY, S1_GLOSSY_PULSE = 1.05, 1.6                   # card brightness as seen in the floor reflection (left strip)
S1_FLOOR = "SET_Floor"

# ---- shot 3 near reed arc + clearing lanes
S3_R, S3_H, S3_PITCH, S3_DEPTH = 0.40, 0.25, 0.14, 0.030
S3_ARC = (35.0, 100.0)
S3_PLASTER = (0.19, 0.155, 0.13)
S3_LIFT, S3_CREST = 0.03, 0.10
S3_SPILL = (0.05, 0.05)
S3_RAKE = 0.4
S3_REF_F = 248
POP = 243
S3_LANES = [(0.03, 2.0, 1.0), (0.13, 1.0, 0.55), (0.24, 0.0, 1.0)]   # (frame x, clear delay: nearest the can first, level)
S3_LANE_W = 0.020                   # two lit lanes ~0.05 m apart (round-2 spacing) + a dim middle lane
S3_LANE_K = 0.62                    # lane lamp level
S3_SLOT_PEARL = (0.92, 0.86, 0.78)
S3_SLOT_PEACH = (0.98, 0.70, 0.54)
S3_FROST, S3_CLEAR = 0.70, 1.0
S3_GAIN, S3_GAIN_END = 1.25, 1.05
S3_FRONT0, S3_FRONT1, S3_TRAVEL, S3_EASE, S3_BAND = 0.15, -0.06, 8.0, 1.3, 0.025
EXHALE_SIG, EXHALE_V = 0.06, 0.04
EXHALE_AMP, EXHALE_CAP = 0.08, 0.04


# ------------------------------------------------------------------ small helpers (module-local)
def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _obj(coll, name, me):
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


def _exclude_from(light_obj, coll):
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


# ------------------------------------------------------------------ shared shader pieces
def _newmat(name):
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    return m


def _emission_out(nt, col, strength=1.0):
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Strength"].default_value = strength
    if isinstance(col, bpy.types.NodeSocket):
        nt.links.new(col, e.inputs["Color"])
    else:
        e.inputs["Color"].default_value = (*col, 1)
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return e


def _flute(g, x, key_az, pitch):
    """Reeded flute term for a flat back-lit pane: soft crest (lens line) + a narrow sparkle where the
    flute normal faces the key half-vector. key_az (deg, compass: 0 = +Y, 90 = +X) turns over the glide."""
    ph = g.mul(x, 2 * math.pi / pitch)
    crest = g.add(0.5, g.mul(0.5, g.math("COSINE", ph)))
    fl = g.add(0.84, g.mul(0.16, g.mul(crest, crest)))
    nx = g.mul(g.math("SINE", ph), -0.6)
    a = g.math("RADIANS", key_az)
    kx_w, ky_w = g.math("SINE", a), g.math("COSINE", a)
    # world key dir -> window object space (x = WIN_RIGHT, z = WIN_N)
    kx = g.add(g.mul(kx_w, WIN_RIGHT.x), g.mul(ky_w, WIN_RIGHT.y))
    kz = g.add(g.mul(kx_w, WIN_N.x), g.mul(ky_w, WIN_N.y))
    h = g.vmath("NORMALIZE", g.comb(kx, 0.0, g.add(kz, 1.0)))
    n = g.vmath("NORMALIZE", g.comb(nx, 0.0, 1.0))
    s = g.math("POWER", g.math("MAXIMUM", g.vmath("DOT_PRODUCT", n, h), 0.0), 30.0)
    return g.add(fl, g.mul(s, 0.15))


# ------------------------------------------------------------------ materials
def mat_plaster(name="MAT_BG_Alcove_Plaster", albedo=PLASTER, lift=LIFT, crest=CREST, spill=SPILL,
                spill_col=SPILL_COL):
    """Limewash plaster (the pier): emission = base*lift + base*crest*facing^4 + cove bounce at the foot."""
    m = _newmat(name)
    nt = m.node_tree; g = G(nt)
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
    _, _, pz = g.sep(geo.outputs["Position"])
    radial = g.vmath("NORMALIZE", g.vmath("MULTIPLY", geo.outputs["Position"], (-1.0, -1.0, 0.0)))
    facing = g.math("MAXIMUM", g.vmath("DOT_PRODUCT", geo.outputs["Normal"], radial), 0.0)
    f2 = g.mul(facing, facing)
    glow = g.add(lift, g.mul(g.mul(f2, f2), crest))
    amp, width = spill
    zz = g.math("DIVIDE", pz, width)
    sp = g.math("EXPONENT", g.mul(g.mul(zz, zz), -1.0))
    em = g.vmath("ADD", g.scale(base, glow), g.scale(tuple(c * amp for c in spill_col), sp))
    nt.links.new(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    no_light_sampling(m)
    return m


def mat_reed_glass(name, r_seam, peach=REED_PEACH, pearl=REED_PEARL, lo=REED_LO, hi=REED_HI,
                   albedo=REED_ALBEDO, beads=True, z_top=0.24, exhale=None):
    """Back-lit reeded cast glass on real reed geometry. Each convex reed is a cylindrical lens that images
    the light box behind it as a soft vertical line on its crest (facing^3); the seams stay darker.
    A low-albedo glossy surface keeps real reflections of the rake light. Beads in (arc length, z).
    exhale: optional (s0, ExR socket builder) for shot 3's outward wave."""
    m = _newmat(name)
    nt = m.node_tree; g = G(nt)
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*albedo, 1)
    b.inputs["Roughness"].default_value = 0.28
    b.inputs["Specular IOR Level"].default_value = 0.5
    geo = nt.nodes.new("ShaderNodeNewGeometry")
    px, py, pz = g.sep(geo.outputs["Position"])
    radial = g.vmath("NORMALIZE", g.vmath("MULTIPLY", geo.outputs["Position"], (-1.0, -1.0, 0.0)))
    facing = g.math("MAXIMUM", g.vmath("DOT_PRODUCT", geo.outputs["Normal"], radial), 0.0)
    lens = g.add(lo, g.mul(g.math("POWER", facing, 3.0), hi))
    t = g.maprange(pz, 0.02, z_top, interp="SMOOTHSTEP")
    col = g.scale(g.mix(peach, pearl, t), lens)
    s_arc = g.mul(g.math("ARCTAN2", px, py), r_seam)          # arc length (m), world-fixed
    fac = None
    if beads:
        keep = g.maprange(g.noise(geo.outputs["Position"], 5.0, 1.0), 0.35, 0.65, 0.60, 0.10)
        bg = bead_glass(g, g.comb(s_arc, pz), BeadScale=BEAD_SCALE, Rmin=BEAD_RMIN, Rmax=BEAD_RMAX, Keep=keep,
                        Cresc=BEAD_CRESC, CoreAmt=BEAD_CORE, Rim=BEAD_RIM, Grain=GRAIN)
        fac = bg.outputs["Factor"]
    if exhale is not None:
        ex = exhale(g, s_arc)
        fac = ex if fac is None else g.mul(fac, ex)
    if fac is not None:
        col = g.scale(col, fac)
    nt.links.new(col, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    no_light_sampling(m)
    return m


def _f_pass(g, z, keys):
    """Frame at which a drop head (piecewise-linear z keys, monotone down) passed height z."""
    acc = keys[0][0]
    out = None
    for (fa, za), (fb, zb) in zip(keys[:-1], keys[1:]):
        if abs(za - zb) < 1e-6:                    # hold: the head sat at za for fb-fa frames
            term = g.mul(g.math("LESS_THAN", z, za - 1e-4), fb - fa)
        else:
            term = g.maprange(z, za, zb, 0.0, fb - fa)
        out = term if out is None else g.add(out, term)
    return g.add(out, acc)


def mat_window():
    """Reeded condensation glass light box (emission only). Object coords: x across +/-WIN_W/2 (window
    right), y up (world z - WIN_C.z). Shot 2 sees world z ~0..0.225 of it."""
    m = _newmat("MAT_BG_Alcove_CondGlass")
    nt = m.node_tree; N = nt.nodes; g = G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    x, y, _ = g.sep(tc.outputs["Object"])
    z = g.add(y, WIN_C.z)                                     # world height
    frame = g.value("Frame", [(0, 0.0), (1000, 1000.0)])
    key_az = g.value("KeyAz", [(90, 200.0), (300, 220.0)])
    glint = g.value("Glint", [(0, 0.0), (_K11, 0.0), (_K11 + 0.3, 0.06), (_K11 + 5.3, 0.0)])
    # back-light: peach at the sill -> pearl at the frame top, a soft lamp core in each pane
    hh = WIN_H / 2
    ytop = 0.22 - WIN_C.z
    t = g.maprange(y, -hh, ytop, interp="SMOOTHSTEP")
    base = g.mix(WIN_PEACH, WIN_PEARL, t)
    hot = g.vmath("ADD", g.scale((0.07, 0.065, 0.06), g.gauss(x, -PANE_X, 0.035, y, ytop - 0.05, 0.10)),
                  g.scale((0.09, 0.055, 0.03), g.gauss(x, PANE_X, 0.035, y, ytop - 0.08, 0.10)))
    base = g.scale(g.vmath("ADD", base, hot), WIN_BASE)
    base = g.scale(base, _flute(g, x, key_az, FLUTE_P))
    # ---- running drops: head + trail per lane, on a fixed meandering path (a real drop follows the
    # same wet track: stick-slip in time, wander in space)
    trail = None; head_m = None; head_d = None; sweep = None
    for i, (nm, lx, keys, phs) in enumerate(DROPS):
        dz = g.value("DropZ_" + nm, keys)
        xp = g.add(lx, g.add(g.mul(0.0020, g.math("SINE", g.add(g.mul(z, 2 * math.pi / 0.07), phs))),
                             g.mul(0.0010, g.math("SINE", g.add(g.mul(z, 2 * math.pi / 0.023), phs * 1.7)))))
        dx = g.sub(x, xp)
        lane = g.gauss1(dx, 0.0, TRAIL_SIG)
        above = g.mul(g.maprange(g.sub(z, dz), 0.0, 0.006), g.maprange(z, Z_START, Z_START - 0.01))
        age = g.sub(frame, _f_pass(g, z, keys))
        fade = g.maprange(age, TRAIL_HOLD, TRAIL_HOLD + TRAIL_FADE, 1.0, 0.0, "SMOOTHSTEP")
        tm = g.mul(g.mul(lane, above), fade)
        # swept band (wider than the trail): beads already collected by the drop
        sw = g.mul(g.maprange(g.math("ABSOLUTE", dx), 0.014, 0.022, 1.0, 0.0), above)
        # head: a fat running drop, taller than wide, heavier low
        ex = g.math("DIVIDE", dx, HEAD_R)
        ez = g.math("DIVIDE", g.sub(z, dz), HEAD_R * 1.25)
        dd = g.math("SQRT", g.add(g.mul(ex, ex), g.mul(ez, ez)))
        core = g.maprange(dd, 0.6, 1.0, 1.0, 0.0, "SMOOTHSTEP")
        rim = g.mul(g.maprange(dd, 0.7, 1.0), g.maprange(dd, 1.0, 1.15, 1.0, 0.0))
        cres = g.mul(core, g.maprange(g.sub(dz, z), 0.0, HEAD_R))
        hd = g.add(g.add(g.mul(cres, HEAD_CRESC), g.mul(core, 0.08)), g.mul(rim, -HEAD_RIM))
        hm = g.maprange(dd, 1.0, 1.15, 1.0, 0.0)
        trail = tm if trail is None else g.math("MAXIMUM", trail, tm)
        sweep = sw if sweep is None else g.math("MAXIMUM", sweep, sw)
        head_m = hm if head_m is None else g.math("MAXIMUM", head_m, hm)
        head_d = g.mul(hd, hm) if head_d is None else g.add(head_d, g.mul(hd, hm))
    # ---- condensation (object space), only on the panes, not inside the swept trails. Two octaves: a few
    # big lensing drops on a dense field of fine beads; bead density varies in soft patches (never a grid).
    co = tc.outputs["Object"]
    keep_big = g.maprange(g.noise(co, 6.0, 1.0), 0.35, 0.65, 0.62, 0.12)
    keep_fine = g.maprange(g.noise(g.vmath("ADD", co, (3.1, 1.7, 0.0)), 4.0, 1.0), 0.35, 0.65, 0.45, 0.02)
    big = bead_glass(g, g.comb(x, y), BeadScale=BEAD_SCALE, Rmin=BEAD_RMIN, Rmax=BEAD_RMAX, Keep=keep_big,
                     Cresc=BEAD_CRESC, CoreAmt=BEAD_CORE, Rim=BEAD_RIM, Grain=0.0)
    fine = bead_glass(g, g.comb(g.add(x, 0.371), g.add(y, 0.113)), BeadScale=FINE_SCALE, Rmin=FINE_RMIN,
                      Rmax=FINE_RMAX, Keep=keep_fine, Cresc=BEAD_CRESC * FINE_AMP, CoreAmt=BEAD_CORE * FINE_AMP,
                      Rim=BEAD_RIM * FINE_AMP, Grain=0.0)
    bigc = big.outputs["Core"]
    delta = g.add(big.outputs["Delta"], g.mul(fine.outputs["Delta"], g.sub(1.0, g.math("MINIMUM", g.mul(bigc, 2.0), 1.0))))
    pane = g.maprange(g.math("ABSOLUTE", x), PIER_X + BEAD_MARGIN - 0.004, PIER_X + BEAD_MARGIN)
    bm = g.mul(pane, g.sub(1.0, sweep))
    delta = g.mul(delta, bm)
    grain = g.mul(g.mul(g.sub(g.noise(co, 60.0, 6.0), 0.5), 2 * GRAIN), g.sub(1.0, trail))
    # a bead lenses the warm lamp behind the frost: its lift is peach, its meniscus rim darkens in hue
    col = g.vmath("ADD", g.scale(base, g.add(g.add(1.0, grain), g.math("MINIMUM", delta, 0.0))),
                  g.scale(BEAD_WARM, g.math("MAXIMUM", delta, 0.0)))
    # a running drop wipes the frost: the trail shows the bare lamp (a peach slash through pearl frost)
    col = g.mix(col, LAMP, g.mul(trail, TRAIL_MIX))
    headcol = g.scale(LAMP, g.add(HEAD_BASE, head_d))
    col = g.mix(col, headcol, head_m)
    gl = g.math("MAXIMUM", g.mul(g.add(bigc, g.mul(fine.outputs["Core"], 0.5)), bm), head_m)
    col = g.scale(col, g.add(1.0, g.mul(glint, gl)))
    col = g.soft_clip_hue(col, WIN_KNEE, WIN_MAX)
    _emission_out(nt, col)
    return m


def mat_s1_glow(c, name="MAT_BG_Alcove_S1Glow"):
    """Shot 1 frosted light-box card: pearl (left) -> peach (right), brighter toward the top. At the tink a
    warm ripple pulse runs out from c (the impact's projection on the card plane, card-local x, z), with two
    beat echoes; the pulse both brightens and swings the hue toward the peach lamp. Pre-tink the room sits
    at 0.92 and breathes up to 1.0 as the drop lands (anticipation). Glossy rays (the floor only, via light
    linking) see the card at S1_GLOSSY so the floor reflection carries the same pulse into the left strip."""
    m = _newmat(name)
    nt = m.node_tree; N = nt.nodes; g = G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    x, y, _ = g.sep(tc.outputs["Object"])
    t = g.maprange(x, -S1_GRAD, S1_GRAD, interp="SMOOTHSTEP")
    col = g.mix(S1_PEARL, S1_PEACH, t)
    col = g.scale(col, g.maprange(y, 0.0, S1_Z1, 0.80 * S1_LEVEL, 1.05 * S1_LEVEL))
    pre = g.value("Pre", [(0, 0.92), (50, 0.92), (56, 1.0)], interp="BEZIER")
    rr = g.math("SQRT", g.add(g.mul(g.sub(x, c[0]), g.sub(x, c[0])), g.mul(g.sub(y, c[1]), g.sub(y, c[1]))))
    pulse = None
    for i, (a0, f0) in enumerate(zip(S1_A, S1_STARTS)):
        rk = [(0, 0.02), (f0, 0.02), (f0 + 40, 0.02 + S1_V * 40)]
        ak = [(0, 0.0), (math.floor(f0), 0.0)]
        for k in range(0, 56):
            ak.append((f0 + k, a0 * math.exp(-k / S1_TAU)))
        ak.append((f0 + 56, 0.0))
        ri = g.value(f"R{i}", rk); ai = g.value(f"A{i}", ak)
        ring = g.gauss1(rr, ri, S1_RING_W)
        # the ring leaves a soft wake inside it (the light box keeps glowing where the wave has passed)
        wake = g.mul(g.maprange(g.sub(ri, rr), 0.0, S1_RING_W * 2.0), S1_WAKE)
        p = g.mul(ai, g.math("MAXIMUM", ring, wake))
        pulse = p if pulse is None else g.add(pulse, p)
    lit = g.scale(g.scale(col, pre), g.add(1.0, pulse))
    # hue swing: the pulse pushes the colour toward the peach lamp at the same brightness
    lum = g.vmath("DOT_PRODUCT", lit, (0.2126, 0.7152, 0.0722))
    hot = g.scale(S1_HOT, g.math("DIVIDE", lum, sum(w * c for w, c in zip((0.2126, 0.7152, 0.0722), S1_HOT))))
    col = g.mix(lit, hot, g.math("MINIMUM", g.mul(pulse, S1_HUE), S1_HUE_MAX))      # same luminance, warmer
    col = g.soft_clip_hue(col, S1_KNEE, S1_TOP)
    # floor reflection (glossy rays, floor only via light linking): the far glossy floor blurs the card a
    # lot, so its share of the pulse is boosted to stay readable in the left strip
    lp = N.new("ShaderNodeLightPath")
    gl = g.mul(S1_GLOSSY, g.add(1.0, g.mul(pulse, S1_GLOSSY_PULSE)))
    col = g.scale(col, g.lerp(1.0, gl, lp.outputs["Is Glossy Ray"]))
    _emission_out(nt, col)
    return m


def mat_s3_lane(name, f0, level=1.0):
    """Shot 3 frosted light lane: pearl top -> peach foot. Holds frosted (S3_FROST) until the pop, then a
    broad soft clearing front runs top-down from f0 (S3_TRAVEL frames, ease-out, 0.08 m soft band): above
    the front the lane is clear glass showing the lamp at S3_CLEAR * Gain (1.10 at f249 -> 1.03)."""
    m = _newmat(name)
    nt = m.node_tree; N = nt.nodes; g = G(nt)
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    x, y, _ = g.sep(tc.outputs["Object"])
    t = g.maprange(y, 0.02, 0.16, interp="SMOOTHSTEP")
    col = g.scale(g.mix(S3_SLOT_PEACH, S3_SLOT_PEARL, t), S3_LANE_K * level)
    n = int(math.ceil(S3_TRAVEL))
    fk = [(0, S3_FRONT0), (f0, S3_FRONT0)]
    for k in range(1, n + 1):
        u = min(1.0, k / S3_TRAVEL)
        fk.append((f0 + k, S3_FRONT0 - (S3_FRONT0 - S3_FRONT1) * (1 - (1 - u) ** S3_EASE)))
    front = g.value("Front", fk)
    gain = g.value("Gain", [(0, 1.0), (POP - 1, 1.0), (POP + 4, S3_GAIN), (POP + 23, S3_GAIN_END)],
                   interp="BEZIER")
    clear = g.maprange(y, g.sub(front, S3_BAND), front, interp="SMOOTHSTEP")
    lvl = g.lerp(S3_FROST, g.mul(S3_CLEAR, gain), clear)
    # soft lane edges (cast-glass lane in a frosted frame), so overlapping lanes merge without a seam
    edge = g.maprange(g.math("ABSOLUTE", x), S3_LANE_W * 0.30, S3_LANE_W * 0.5, 1.0, 0.80, "SMOOTHSTEP")
    _emission_out(nt, g.scale(col, g.mul(lvl, edge)))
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


def _finish(coll, name, bm, mat):
    _orient_inward(bm)
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    me.shade_smooth()
    o = _obj(coll, name, me); o.data.materials.append(mat)
    es = o.modifiers.new("EdgeSplit", "EDGE_SPLIT"); es.split_angle = math.radians(60)
    return o


def build_reeds(coll, glass, plaster):
    bm = bmesh.new()
    for a0, a1 in (ARCS[0], ARCS[2]):
        _reed_arc(bm, R, a0, a1, PITCH, DEPTH, H)
    reeds = _finish(coll, P + "Reeds", bm, glass)
    bm = bmesh.new()
    _reed_arc(bm, R, *ARCS[1], PITCH, DEPTH, H)
    for phi in (GAP[0], ARCS[1][0], ARCS[1][1], GAP[1]):          # window reveal jambs
        rr = WIN_D / math.cos(math.radians(phi - VIEW2)) + 0.004
        v = [bm.verts.new(_pt(R, phi, 0)), bm.verts.new(_pt(rr, phi, 0)),
             bm.verts.new(_pt(rr, phi, H)), bm.verts.new(_pt(R, phi, H))]
        bm.faces.new(v)
    c = WIN_C - WIN_N * 0.001                                     # sill strip under the window
    q = [c + WIN_RIGHT * sx * (WIN_W / 2 + 0.01) + Vector((0, 0, z - WIN_C.z)) for sx, z in
         ((-1, 0.0), (1, 0.0), (1, WIN_Z0 + 0.004), (-1, WIN_Z0 + 0.004))]
    bm.faces.new([bm.verts.new(p) for p in q])
    pier = _finish(coll, P + "Pier", bm, plaster)
    return reeds, pier


def _plane(coll, name, mat, w, h, M, y0=None):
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


def build_window(coll):
    o = _plane(coll, P + "Window", mat_window(), WIN_W, WIN_H, _facing_matrix(WIN_C, WIN_RIGHT, WIN_N))
    assert WIN_N.dot(-Vector((WIN_C.x, WIN_C.y, 0))) > 0
    emitter_vis(o)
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
    emitter_vis(o)
    return o


def mat_emit(name, color, strength):
    m = _newmat(name)
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    _emission_out(nt, color, strength)
    return m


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


def _shot_start(shot):
    import lib
    return lib.SHOT_TABLE[shot][0]


def build_s1_glow(ctx, coll):
    """Shot 1: card standing S1_DIST beyond the impact point along the view bearing, facing the camera.
    The tink ripple is centred where the camera->impact ray meets the card plane."""
    from shots import s01
    sc = ctx.sc
    M, _ = _cam_at(sc, _shot_start(1))
    fwd = -(M.to_3x3() @ Vector((0, 0, 1)))
    hdir = Vector((fwd.x, fwd.y, 0)).normalized()
    cam = M.translation
    t = (cam.z - 0.13) / max(1e-4, -fwd.z)
    hit = cam + fwd * t
    c = Vector((hit.x, hit.y, 0.0)) + hdir * S1_DIST
    right = Vector((hdir.y, -hdir.x, 0.0))
    Mc = _facing_matrix(c, right, -hdir)
    keep = sc.frame_current
    sc.frame_set(s01.IMPACT_F)
    imp = ctx.can.matrix_world @ Vector((*s01.IMPACT_LOCAL, s01.LID_Z))
    sc.frame_set(keep)
    d = (imp - cam).normalized()
    n = -hdir
    tt = (c - cam).dot(n) / d.dot(n)
    loc = Mc.inverted() @ (cam + d * tt)
    o = _plane(coll, P + "S1Glow", mat_s1_glow((loc.x, loc.y)), S1_W, S1_Z1 + 0.002, Mc, y0=-0.002)
    emitter_vis(o, glossy=True, transmission=False)
    fl = bpy.data.objects.get(S1_FLOOR)
    if fl is not None:                          # only the floor sees the card in reflection, not the lid
        rc = bpy.data.collections.new("BG1_S1Recv")
        rc.objects.link(fl)
        o.light_linking.receiver_collection = rc
    else:
        o.visible_glossy = False
    print(f"[bg_fluted_alcove] s01 ripple centre card-local ({loc.x:.3f}, {loc.y:.3f})")
    return o


def _ray_circle(o, d, r):
    dx, dy = d.x, d.y
    n = math.hypot(dx, dy); dx /= n; dy /= n
    b = o.x * dx + o.y * dy
    c = o.x * o.x + o.y * o.y - r * r
    t = -b + math.sqrt(max(0.0, b * b - c))
    return Vector((o.x + dx * t, o.y + dy * t, 0.0))


def build_s3(ctx, coll):
    """Shot 3: near reed-glass arc filling the upper half of the 85 mm frame + three clearing lanes."""
    sc = ctx.sc
    M, frame = _cam_at(sc, S3_REF_F)
    # exhale source: the arc point straight behind the tab at the pop
    keep = sc.frame_current
    sc.frame_set(POP)
    Mp = sc.camera.matrix_world.copy()
    tab = ctx.tab.matrix_world.translation.copy()
    sc.frame_set(keep)
    src = _ray_circle(Mp.translation, (tab - Mp.translation).normalized(), S3_R)
    s0 = math.atan2(src.x, src.y) * S3_R

    def exhale(g, s_arc):
        exr = g.value("ExR", [(0, 0.0), (POP, 0.0), (POP + 15, EXHALE_V * 15)])
        env = g.value("ExEnv", [(0, 0.0), (POP, 0.0), (POP + 1, 1.0), (POP + 8, 1.0), (POP + 15, 0.0)])
        dist = g.math("ABSOLUTE", g.sub(s_arc, s0))
        wave = g.gauss1(dist, exr, EXHALE_SIG)
        tcw = g.N.new("ShaderNodeTexCoord")
        wx, _, _ = g.sep(tcw.outputs["Window"])
        amp = g.lerp(EXHALE_AMP, EXHALE_CAP, g.maprange(wx, 0.36, 0.40))
        return g.add(1.0, g.mul(g.mul(wave, env), amp))

    bm = bmesh.new()
    _reed_arc(bm, S3_R, S3_ARC[0], S3_ARC[1], S3_PITCH, S3_DEPTH, S3_H)
    glass = mat_reed_glass("MAT_BG_Alcove_S3ReedGlass", S3_R - S3_DEPTH / 2,
                           peach=(0.30, 0.22, 0.175), pearl=(0.27, 0.245, 0.225), lo=0.26, hi=0.30,
                           albedo=S3_PLASTER, beads=False, z_top=0.16, exhale=exhale)
    o = _finish(coll, P + "S3Reeds", bm, glass)
    o.visible_shadow = False
    for li, (xf, delay, lvl_k) in enumerate(S3_LANES):
        org, d = _frame_ray(M, frame, xf, 0.2)
        p = _ray_circle(org, d, S3_R - S3_DEPTH - 0.004)
        inward = (-p).normalized()
        right = Vector((inward.y, -inward.x, 0.0))
        lm = mat_s3_lane(f"MAT_BG_Alcove_S3Lane{li}", POP + delay, lvl_k)
        s = _plane(coll, f"{P}S3Lane{li}", lm, S3_LANE_W, S3_H - 0.02, _facing_matrix(p, right, inward), y0=0.01)
        emitter_vis(s)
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
    build_reeds(coll, mat_reed_glass("MAT_BG_Alcove_ReedGlass", R - DEPTH / 2), mat_plaster())
    build_window(coll)
    zh, strength = COVE
    build_cove(coll, mat_emit("MAT_BG_Alcove_Cove", COVE_COL, strength), zh)
    _area(coll, "LGT_BG1_Rake", (-0.62, 0.12, 0.34), (0.30, 0.78, 0.15), 0.30, 0.30, RAKE_W,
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
