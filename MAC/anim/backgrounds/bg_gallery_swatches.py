"""MAC ATELIER, shot 8: beat-cut gallery. ROUND 3 (creative pass): THE BEAT BLADE + THREE ECHOES.

Round 2 gave every beat its own light-and-material swatch (A-G below, all kept: calibrated swatches, calm masks,
camera-relative placement). Round 3 makes the set PLAY the 128 BPM (beat k = 361 + 14.0625 k): the cuts land on even
beats and a single frosted light blade fills the odd beats, always inside a physical carrier, and on three beats the
set echoes the can's own action instead (fizz, shock ring, drip).

  ROUND 3b (critic fixes): every background peak sits under the can body; effects read by size, place and depth,
  not brightness.
  BLADE (soft column, gaussian sigma 0.06 frame widths, peach at the bottom of frame -> pearl at the top, keyed
  BladeX / BladeStr Value nodes per carrier material, half-frame keys, held outside its pass):
    A k33 f825  inside the reeded light box, right -> left, 7.5 frames (f821.5-829), sigma 0.085: the right sliver
                carries it into the beat (164 -> 192 sRGB mean at f825), it crosses behind the can at f826 and
                leaves through the left sliver (160 -> 180 at f827). Can body mean ~198.
    B k35 f853  through the lacquer block + a blade card 0.9 m beyond the can (never in frame), gain 2.5 and
                LIGHT-LINKED to the table top and the block only: the hero can / drink never reflect it.
    (k41 E pass deleted: at f937 the can covers screen x 0.45-0.99 and the rest is claim 2's calm half.)
    W k42 f950-955  the in-camera E -> F wipe: WipeX 0.64 -> 1.05 (LINEAR, window space) - the frosted screen shows
                left of it, the niche right of it, the blade leads the edge. E shows to f956, F from f948.
    F k43 f966  inside the frosted screen, left -> right.
  ECHOES:
    C FIZZ      carbonation bokeh: 3 single-site streams (screen x 0.49, 0.94, 0.985 at f881; the left one from f873)
                on a plane 0.15 m beyond the can: constant rise (0.14-0.17 m/s) and release interval, so each stream is
                a clean column of evenly spaced soft orbs (3-4 mm beads); + 25 burst beads on the slap (k37 f881.3).
    D SOUND-STONE  the floor under the can (78 % of this crisp 70 mm frame) is a polished travertine slab carved
                with concentric V-grooves (6 cm pitch, 4 mm) around a centre 1.7 m off-frame right (long gentle arcs),
                inlaid with a satin resin darker than the stone (soft, noise-varied width). On each ring burst (f895,
                f909) a soft peach light runs out through the grooves; it is masked +-0.12 window x around the can.
    F CONDENSATION  frosted screen 0.45 m from the lens, now only right of screen x 0.70 (the drip falls at x ~0.67)
                and dimmed -25 % in a soft disc that tracks the drip. Three 12 mm beads (screen x 0.75 / 0.865 / 0.98
                at f953) let go with the drip (lag 0 / 2 / 4) and run down with stick-pauses, each a lens: dark upper
                body, bright lower crescent, dark rim, and a cleared warm trail.

  Round-2 swatches (unchanged unless noted above):
  A  f810-838  PEARL REEDED GLASS  backlit reeded pearl panel 1.0 m out, two warm blades in the slivers beside the can.
  B  f839-866  PEACH + BLUSH PEARL blush-pearl satin lacquer table top (r 2.5 m) + champagne-peach lacquer block.
  C  f867-894  SAND                sandstone-sand plaster wall (1.7 m) + a 14 cm warm light band on the right half.
  D  f895-923  TRAVERTINE          fluted travertine columns + plaster back wall, raked from screen-left.
  E  f924-951  CITRUS CREAM        citrus-cream plaster wall 0.65 m out + a glowing niche behind the drop.
  F  f952-979  FROSTED GLASS       tall three-pane frosted glass screen (cool pearl-white backlight), right half.
  G  f980-989  BRUSHED METAL       spun champagne-metal floor disc under the can for the whip-down (no blade: the
                                   whip is the accent).
Every object renders only inside its window (lib.show_between). Emitters are seen, never sampled (no noise, no light
on the can's diffuse); spill is shader emission. Masked emitters (window_calm) fade to transparent.

Measured round 3b (640x360 16 spp, std of the zone vs the plain-world stills in old/, same method for r2):
claim-1 upper-left f840 / f845 / f868 / f880 = 1.38 / 1.28 / 0.93 / 0.42 (r2 1.38 / 1.28 / 0.92 / 0.42);
claim-2 left half f924 / f950 / f965 / f975 = 0.26 / 0.37 / 0.61 / 0.47 (= r2). Cost ~2.5-6.5 s/frame at
480x270 8 spp with other renders running.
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
F_SX0, F_SX1, F_PANES, F_MULL = 0.70, 1.10, 3, 0.012
F_DROP_DIM, F_DROP_DIM_R = 0.25, 0.06            # the screen dims -25 % around the falling drip (window radius)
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

# ------------------------------------------------------------------ round 3: the beat blade + three echoes
BPM_BEAT = 30 * 60 / 128.0                       # 14.0625 frames


def beat(k):
    return 361.0 + BPM_BEAT * k


BLADE_TOP, BLADE_BOT = (0.82, 0.78, 0.72), (1.0, 0.72, 0.56)   # pearl (top of frame) -> peach (bottom)
BLADE_SIG = 0.06                                 # gaussian sigma across the blade, in frame widths
# per carrier gain (linear emission added at the blade's peak)
A_BLADE, B_BLADE, F_BLADE = 0.50, 0.45, 0.40
A_SIG = 0.085                                    # A: wider blade (0.25 frame widths of column, critic r3)
B_REFL, B_BLADE_BEYOND = 2.5, 0.9               # B: emitter gain (seen only in the table's coat) and depth
# blade passes: (name, [(f, x)] screen-x track, [(f, strength)] envelope). Beat k = 361 + 14.0625 k.
# A k33 f825.06: right -> left, full width; the can covers screen x 0.17-0.83, so the pass is shaped to hit
#   the right sliver ON the beat, cross behind the can in a frame and exit through the left sliver.
# 7-frame pass (f821.5-828.5): the right sliver carries it into the beat, it crosses behind the can at f826
# and leaves through the left sliver (f827-828)
PASS_A = ([(821.5, 1.16), (825.06, 0.90), (826.2, 0.55), (827.0, 0.16), (828.6, 0.04), (829.2, -0.06)],
          [(821.5, 0.0), (822.8, 1.0), (828.2, 1.0), (829.2, 0.0)])
PASS_B = ([(beat(35) - 2.5, 0.50), (beat(35) + 2.5, 1.15)],                       # k35 f853.2, L -> R
          [(beat(35) - 2.5, 0.0), (beat(35), 1.0), (beat(35) + 2.5, 0.0)])
# (round-3 k41 E pass deleted: at f937 the can covers screen x 0.45-0.99 and the rest is claim 2's calm half,
#  so no carrier is visible on that beat)
WIPE = [(950.0, 0.64), (955.0, 1.05)]                                             # k42 f951.6: E -> F wipe
PASS_W = ([(f, x - 0.05) for f, x in WIPE],                                       # blade leads the wipe edge
          [(949.5, 0.0), (950.5, 1.0), (954.0, 1.0), (956.0, 0.0)])
PASS_F = ([(beat(43) - 2.5, 0.68), (beat(43) + 2.5, 1.15)],                       # k43 f965.7 in the screen
          [(beat(43) - 2.5, 0.0), (beat(43), 1.0), (beat(43) + 2.5, 0.0)])
E_SHOW_TO, F_SHOW_FROM = 956, 948
WIPE_SOFT = 0.04
# E: the niche is now a tall lit slot (crown z NICHE_CROWN on the wall) so it reads through all of E
NICHE_CROWN = 0.175
# C: FIZZ, carbonation streams rising out of the wave's far water, burst on the slap (k37 f881.3)
FIZZ_D = 0.15                                    # bubble plane: this far beyond the can (m)
FIZZ_SX = (0.49, 0.94, 0.985)                    # streams at these screen x (f881); the can covers 0.52-0.91
FIZZ_LEFT_FROM = 873.0                           # the left stream starts late: during the whip-in (f867-872) it
                                                 # would sweep through claim 1's upper-left
FIZZ_V = (0.0045, 0.0055, 0.0050)                # per-stream rise speed m/frame (0.14-0.17 m/s), constant
FIZZ_DT = (3.0, 2.6, 2.8)                        # per-stream release interval (frames): uniform ~14 mm spacing
FIZZ_R = (0.0030, 0.0040)
FIZZ_GLINT = 6.0                                # rim brightness: tiny bright glints -> visible bokeh discs
FIZZ_RIM, FIZZ_CORE = (0.95, 0.90, 0.85), (1.0, 0.72, 0.56)
# D: SOUND-STONE, a polished travertine floor slab carved with concentric grooves (centre off-frame right),
# resin-inlaid; each ring burst (f895, f909) sends a peach light out through the inlays from the can
SS_PITCH, SS_DEPTH = 0.06, 0.004
SS_CENTRE_RF = (1.30, 1.60)                      # groove centre: 1.3 m right, 1.6 m ahead of D's lens (off-frame
                                                 # right, ~1.7 m from the can): only long, gentle arcs show
SS_LIGHT, SS_GAIN, SS_SIG, SS_GLOW = (1.0, 0.72, 0.56), 1.25, 0.05, 0.09
SS_STONE, SS_RESIN = (0.40, 0.31, 0.25), (0.25, 0.195, 0.16)
SS_CAN_MASK = (0.12, 0.05)                       # no lit arcs within +-0.12 window x of the can (soft 0.05)   # polished warm travertine, smoked-pearl resin
# each burst lights the groove through the can, then two lit arcs run apart through the grooves (toward and away
# from O) with s08's shock-ring law d = grow (1 - exp(-t / tau)); f0, d0, grow, tau, life, amp
SS_WAVES = ((895.0, 0.0, 0.55, 9.0, 16.0, 1.0), (909.0, 0.0, 0.42, 8.0, 13.0, 0.8))
# F: CONDENSATION, three drops on the frosted screen let go with the drip (from f952)
F_LANES_SX = (0.75, 0.865, 0.98)
F_LANE_Z0 = (0.150, 0.112, 0.075)
F_LANE_LAG = (0.0, 2.0, 4.0)
F_TRAVEL, F_TRAIL_W, F_DROP_R = 0.15, 0.017, 0.012
F_D = 0.45                                       # free-standing frosted screen this far from the lens (wall 0.65)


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


def _track(keys, f):
    """Piecewise-linear value of [(frame, value)] at f (held outside)."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f <= f1:
            return v0 + (v1 - v0) * (f - f0) / (f1 - f0)
    return keys[-1][1]


def _env(keys, f):
    """Smoothstep envelope through [(frame, value)]."""
    if f <= keys[0][0]:
        return keys[0][1]
    for (f0, v0), (f1, v1) in zip(keys, keys[1:]):
        if f <= f1:
            t = (f - f0) / (f1 - f0)
            return v0 + (v1 - v0) * t * t * (3 - 2 * t)
    return keys[-1][1]


def _kval(nt, label, fn, f0, f1, step=0.5):
    """Value node keyed fn(f) every `step` frames on [f0, f1] (LINEAR, held outside)."""
    n = nt.nodes.new("ShaderNodeValue"); n.name = n.label = label
    sock = n.outputs[0]
    f = float(f0)
    while f <= f1 + 1e-6:
        sock.default_value = fn(f)
        sock.keyframe_insert("default_value", frame=f)
        f += step
    for fc in lib._fcurves(nt.animation_data.action):
        if f'"{label}"' in fc.data_path:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
            fc.extrapolation = "CONSTANT"
    return sock


def _pass_span(passes):
    return min(p[1][0][0] for p in passes) - 1.0, max(p[1][-1][0] for p in passes) + 1.0


def _blade_vals(nt, passes, tag):
    """(BladeX, BladeStr) sockets for a list of passes [(x_track, str_env)] in one carrier."""
    f0, f1 = _pass_span(passes)

    def xf(f):
        for xt, st in passes:
            if st[0][0] - 0.5 <= f <= st[-1][0] + 0.5:
                return _track(xt, f)
        return -1.0

    def sf(f):
        return sum(_env(st, f) for _, st in passes)

    return _kval(nt, f"BladeX_{tag}", xf, f0, f1), _kval(nt, f"BladeStr_{tag}", sf, f0, f1)


def blade_rgb(g, xs, ss, gain, sig=BLADE_SIG):
    """The light blade: a soft column at window x = BladeX (gaussian, sigma BLADE_SIG frame widths),
    peach at the bottom of frame -> pearl at the top, * BladeStr * gain (linear)."""
    tc = g.N.new("ShaderNodeTexCoord")
    wx, wy, _ = g.sep(tc.outputs["Window"])
    col = g.mixcol(wy, BLADE_BOT, BLADE_TOP)
    k = g.math("MULTIPLY", g.math("MULTIPLY", g.gauss1(wx, xs, sig), ss), gain)
    return g.scale(col, k)


def wipe_mask(g, nt, show_left, tag):
    """E -> F wipe (k42): 1 where window x < WipeX (show_left, the frosted screen) or > WipeX (the niche)."""
    wxv = _kval(nt, f"WipeX_{tag}", lambda f: _track(WIPE, f), WIPE[0][0] - 1, WIPE[-1][0] + 1)
    tc = g.N.new("ShaderNodeTexCoord")
    wx, _, _ = g.sep(tc.outputs["Window"])
    d = g.math("SUBTRACT", wx, wxv)
    if show_left:
        return g.maprange(d, WIPE_SOFT / 2, -WIPE_SOFT / 2, interp="SMOOTHSTEP")
    return g.maprange(d, -WIPE_SOFT / 2, WIPE_SOFT / 2, interp="SMOOTHSTEP")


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


def mat_lightbox(name, xl, xr, passes=None):
    """A: backlit pearl reeded glass, two soft warm blades at local x = xl, xr (Object coords, x across, z up).
    passes: the beat blade travelling inside the light box, behind the reeds (k33)."""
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
    if passes:
        xs, ss = _blade_vals(nt, passes, "A")
        bl = blade_rgb(g, xs, ss, A_BLADE, A_SIG)
        # seen through 3 cm reeds: the column breaks into reed-wide steps (mostly lost to the f/8 blur)
        bl = g.scale(bl, g.math("ADD", 0.85, g.math("MULTIPLY", g.math("COSINE",
                     g.math("MULTIPLY", x, 2 * math.pi / 0.03)), 0.15)))
        col = g.vmath("ADD", col, bl)
    _emission_out(nt, col)
    _no_light_sampling(m)
    return m


def mat_lacquer(name, h, passes=None):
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
    calm = window_calm(g, *CALM_B)
    k = g.math("MULTIPLY", k, calm)
    em = g.scale(col, k)
    if passes:                                   # k35: a light blade runs through the translucent lacquer
        xs, ss = _blade_vals(nt, passes, "B")
        em = g.vmath("ADD", em, g.scale(blade_rgb(g, xs, ss, B_BLADE), calm))
    g.L.new(em, b.inputs["Emission Color"])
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


def mat_halo(name, col, cx, cz, rx, rz, strength, calm, wipe=None):
    """Additive soft spill (transparent + emission): an elliptical gaussian on the wall around a light."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    x, _, z = g.sep(g.obj())
    a = g.math("DIVIDE", g.math("SUBTRACT", x, cx), rx)
    b = g.math("DIVIDE", g.math("SUBTRACT", z, cz), rz)
    s = g.math("EXPONENT", g.math("MULTIPLY", g.math("ADD", g.math("MULTIPLY", a, a), g.math("MULTIPLY", b, b)), -1.0))
    s = g.math("MULTIPLY", g.math("MULTIPLY", s, strength), window_calm(g, *calm))
    if wipe is not None:
        s = g.math("MULTIPLY", s, wipe_mask(g, nt, wipe == "left", "H"))
    _emission_out(nt, g.scale(col, s), additive=True)
    _no_light_sampling(m)
    return m


def mat_arch(name, centre_z, radius, passes=None):
    """E: arched niche glow, hottest at the centre (spherical gradient 1 -> 0.85 at the edge).
    passes: the k41 blade sweeping across the niche's back wall; the niche wipes out to the right on k42."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    rel = g.vmath("SUBTRACT", g.obj(), (0.0, 0.0, centre_z))
    gs = g.N.new("ShaderNodeTexGradient"); gs.gradient_type = "SPHERICAL"
    g.L.new(g.scale(rel, 1.0 / radius), gs.inputs["Vector"])
    soft = g.maprange(gs.outputs["Fac"], 0.0, 0.6, 0.85, 1.0)
    em = g.scale(ARCH_COL, g.math("MULTIPLY", soft, ARCH_S))
    fade = g.math("MULTIPLY", window_calm(g, *CALM_E), wipe_mask(g, nt, False, "E"))
    _emission_out(nt, em, fade=fade)
    _no_light_sampling(m)
    return m


def mat_frosted(name, x0, x1, z1, passes=None, lanes=None, drop_track=None):
    """F: backlit frosted-glass screen, F_PANES panes between x0..x1 with thin mullions; brighter towards the top,
    fine acid-etch stipple, slight per-pane tone shift (cool pearl).
    Round 3: it wipes in from the left behind the k42 blade (window x < WipeX), carries the k43 blade, and
    `lanes` [(x, z0, z(f))] are condensation drops that let go with the drip: each runs down its lane and
    leaves a clear trail (the warm lamp-box interior shows through the cleared glass)."""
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
    em = g.scale(F_COL, g.math("MULTIPLY", k, F_S))
    if lanes:
        trail_all = None
        head_all = None
        for i, (lx, z0, zf, f0, f1) in enumerate(lanes):
            zh = _kval(nt, f"FDrop_{i}", zf, f0, f1)
            ax = g.math("ABSOLUTE", g.math("SUBTRACT", x, lx))
            # the cleared trail: from the drop's start (z0) down to its head, slightly beaded width
            wob = g.math("MULTIPLY", g.math("SUBTRACT", g.noise(o, 60.0, 1.0), 0.5), 0.004)
            tw = g.maprange(g.math("ADD", ax, wob), F_TRAIL_W * 0.5, F_TRAIL_W * 0.5 + 0.0025, 1.0, 0.0)
            tz = g.math("MULTIPLY", g.maprange(z, zh, g.math("ADD", zh, 0.004), 0.0, 1.0),
                        g.maprange(z, z0 + 0.004, z0, 0.0, 1.0))
            tr = g.math("MULTIPLY", tw, tz)
            dz = g.math("DIVIDE", g.math("SUBTRACT", z, zh), 1.35)
            rr = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", ax, ax), g.math("MULTIPLY", dz, dz)))
            hd = g.maprange(rr, F_DROP_R * 0.80, F_DROP_R, 1.0, 0.0)
            # a bead on backlit frosted glass is a little lens: it flips the light, so its upper part is dark
            # (the dim lamp-box interior) and its lower part a bright crescent; total internal reflection
            # darkens its rim. Three tones, each >= 4 mm, so they survive the ~8 mm blur.
            low = g.math("MULTIPLY", hd, g.maprange(z, g.math("ADD", zh, F_DROP_R * 0.10),
                                                    g.math("SUBTRACT", zh, F_DROP_R * 0.45), 0.0, 1.0,
                                                    interp="SMOOTHSTEP"))
            ring = g.math("MULTIPLY", hd, g.maprange(rr, F_DROP_R * 0.55, F_DROP_R * 0.85, 0.0, 1.0))
            trail_all = tr if trail_all is None else g.math("MAXIMUM", trail_all, tr)
            head_all = hd if head_all is None else g.math("MAXIMUM", head_all, hd)
            low_all = low if i == 0 else g.math("MAXIMUM", low_all, low)
            ring_all = ring if i == 0 else g.math("MAXIMUM", ring_all, ring)
        # cleared glass shows the warm lamp-box interior (darker, warmer than the diffuser)
        em = g.mixcol(g.math("MULTIPLY", trail_all, 0.85), em, (0.50, 0.40, 0.33))
        em = g.mixcol(g.math("MULTIPLY", head_all, 0.95), em, (0.30, 0.24, 0.20))     # dark upper body
        em = g.mixcol(g.math("MULTIPLY", low_all, 0.95), em, (0.98, 0.93, 0.86))      # bright lower crescent
        em = g.mixcol(g.math("MULTIPLY", ring_all, 0.75), em, (0.16, 0.13, 0.11))     # dark TIR rim
    if passes:
        xs, ss = _blade_vals(nt, passes, "F")
        em = g.vmath("ADD", em, blade_rgb(g, xs, ss, F_BLADE))
    if drop_track is not None:                   # the falling drip stays the highest-contrast element:
        fA, fB, fx, fy = drop_track              # the screen dims -25 % in a soft disc around it
        dxs = _kval(nt, "F_DripSX", fx, fA, fB, step=1.0)
        dys = _kval(nt, "F_DripSY", fy, fA, fB, step=1.0)
        wx, wy, _ = g.sep(g.N.new("ShaderNodeTexCoord").outputs["Window"])
        ddx = g.math("SUBTRACT", wx, dxs)
        ddy = g.math("MULTIPLY", g.math("SUBTRACT", wy, dys), 9.0 / 16.0)
        dd = g.math("SQRT", g.math("ADD", g.math("MULTIPLY", ddx, ddx), g.math("MULTIPLY", ddy, ddy)))
        em = g.scale(em, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", F_DROP_DIM,
                                                       g.gauss1(dd, 0.0, F_DROP_DIM_R))))
    fade = g.math("MULTIPLY", window_calm(g, *CALM_E), wipe_mask(g, nt, True, "F"))
    _emission_out(nt, em, fade=fade)
    _no_light_sampling(m)
    return m


def mat_bubble(name):
    """C: a carbonation bubble seen as soft bokeh: bright fresnel rim, faint peach core, clear centre."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    lw = g.N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    f = lw.outputs["Facing"]
    rim = g.maprange(f, 0.55, 0.9, 0.0, 1.0, interp="SMOOTHSTEP")
    # a carbonation bubble is a tiny lens: a thin bright meniscus rim + a pin glint; defocused, its light
    # spreads into a soft bokeh disc (the energy, not the size, decides whether it reads)
    col = g.vmath("ADD", g.scale(FIZZ_RIM, g.math("MULTIPLY", rim, FIZZ_GLINT)), g.scale(FIZZ_CORE, 0.35))
    _emission_out(nt, col, fade=g.maprange(f, 0.0, 1.0, 0.55, 1.0))
    _no_light_sampling(m)
    return m


def mat_soundstone(name, O, wave_fns, f0, f1, canx_fn=None):
    """D: SOUND-STONE. Polished travertine slab carved with concentric V-grooves (pitch SS_PITCH, depth SS_DEPTH)
    around O (off-frame right, so only arcs show), each groove inlaid with pale resin. Light: every ring burst
    sends a peach light out from the can through the inlays (a circle of lit arc-segments riding with s08's
    shock ring). wave_fns: [(RingR(f), RingAmp(f))], keyed on [f0, f1]."""
    m = _newmat(name)
    nt = m.node_tree; g = _G(nt)
    waves = [(_kval(nt, f"RingR_{i}", rf, f0, f1), _kval(nt, f"RingAmp_{i}", af, f0, f1))
             for i, (rf, af) in enumerate(wave_fns)]
    b = nt.nodes["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.16
    b.inputs["Specular IOR Level"].default_value = 0.45
    b.inputs["Coat Weight"].default_value = 0.35
    b.inputs["Coat Roughness"].default_value = 0.06
    o = g.obj()
    rel = g.vmath("MULTIPLY", g.vmath("SUBTRACT", o, (O.x, O.y, 0.0)), (1.0, 1.0, 0.0))
    r = g.vmath("LENGTH", rel)
    q = g.math("FRACT", g.math("DIVIDE", r, SS_PITCH))
    aq = g.math("ABSOLUTE", g.math("SUBTRACT", q, 0.5))          # 0 at the groove centre, 0.5 mid-land
    gv = g.maprange(aq, 0.0, 0.11, 1.0, 0.0)                      # V profile, ~13 mm wide
    # hand-poured resin: soft edge, width wandering +-30 % along the groove, some lines nearly fade out
    wv = g.maprange(g.noise(g.scale(o, 1.0), 3.5, 2.0), 0.3, 0.7, 0.7, 1.3)
    inlay = g.maprange(g.math("MULTIPLY", aq, wv), 0.02, 0.06, 1.0, 0.0, interp="SMOOTHSTEP")
    inlay = g.math("MULTIPLY", inlay, g.maprange(g.noise(g.scale(o, 1.0), 1.2, 1.0), 0.3, 0.7, 0.55, 1.0))
    # stone: soft travertine mottling + bedding veins along the slab
    nz = g.noise(o, 3.0, 3.0)
    mpv = g.N.new("ShaderNodeMapping"); mpv.inputs["Scale"].default_value = (1.0, 12.0, 1.0)
    g.L.new(o, mpv.inputs["Vector"])
    vein = g.maprange(g.noise(mpv.outputs["Vector"], 2.5, 4.0), 0.35, 0.65, 0.95, 1.04)
    kst = g.math("MULTIPLY", g.maprange(nz, 0.3, 0.7, 0.95, 1.04), vein)
    stone = g.scale(SS_STONE, g.math("MULTIPLY", kst, g.math("SUBTRACT", 1.0, g.math("MULTIPLY", gv, 0.12))))
    base = g.mixcol(inlay, stone, SS_RESIN)
    g.L.new(base, b.inputs["Base Color"])
    # the resin is satin, not polished: the lines read darker than the stone, never as bright strokes
    g.L.new(g.maprange(inlay, 0.0, 1.0, 0.16, 0.50), b.inputs["Roughness"])
    g.L.new(g.maprange(inlay, 0.0, 1.0, 0.35, 0.0), b.inputs["Coat Weight"])
    bump = g.N.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.18
    bump.inputs["Distance"].default_value = SS_DEPTH
    g.L.new(g.math("SUBTRACT", 1.0, gv), bump.inputs["Height"])
    g.L.new(bump.outputs["Normal"], b.inputs["Normal"])
    g.L.new(bump.outputs["Normal"], b.inputs["Coat Normal"])
    # light wave(s): from the groove through the can (r = |O|), two lit arcs run apart through the inlays
    rc = g.math("ABSOLUTE", g.math("SUBTRACT", r, Vector((O.x, O.y)).length))
    lit = None
    for RR, AA in waves:
        w = g.math("MULTIPLY", g.gauss1(rc, RR, SS_SIG), AA)
        lit = w if lit is None else g.math("ADD", lit, w)
    if canx_fn is not None:                      # never a lit line behind the can / logo
        cx = _kval(nt, "SS_CanX", canx_fn, f0, f1, step=1.0)
        wx, _, _ = g.sep(g.N.new("ShaderNodeTexCoord").outputs["Window"])
        dx = g.math("ABSOLUTE", g.math("SUBTRACT", wx, cx))
        lit = g.math("MULTIPLY", lit, g.maprange(dx, SS_CAN_MASK[0], SS_CAN_MASK[0] + SS_CAN_MASK[1], 0.0, 1.0,
                                                 interp="SMOOTHSTEP"))
    em = g.vmath("ADD", g.scale(base, 0.0),
                 g.scale(SS_LIGHT, g.math("MULTIPLY", lit, g.math("ADD", g.math("MULTIPLY", inlay, SS_GAIN),
                                                                 g.math("MULTIPLY", gv, SS_GLOW)))))
    g.L.new(em, b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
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
    o = _card(coll, P + f"A_Lightbox{sfx}", 1.4, 0.6, c, fh, rh, mat_lightbox(f"MAT_BG_Swatch_PearlReeds{sfx}", *xs, passes=[PASS_A]))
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
    me.materials.append(mat_lacquer(f"MAT_BG_Swatch_PeachLacquer{sfx}", B_H, passes=[PASS_B]))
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
    bl = build_B_blade(ctx, coll, a, b, fs, sfx)
    # light linking: the blade card is seen (camera / glossy) only by the table coat and the lacquer block,
    # never in the hero can's metal or the drink (round-3 critic: it flooded the lid at f853)
    recv = bpy.data.collections.new(P + f"B_BladeReceivers{sfx}")
    for ob in (o, fl):
        recv.objects.link(ob)
    bl.light_linking.receiver_collection = recv
    return [o, fl, bl]


def build_B_blade(ctx, coll, a, b, fs, sfx):
    """B k35: the light blade stands behind the lacquer block, beyond the table's visible edge (the camera looks
    down 20-32 deg, so the blade itself is never in frame): it is seen as its long reflection sweeping across
    the blush lacquer table top, left to right through the right half (and inside the block itself)."""
    Pc, fh, rh = cam_basis(ctx, fs)
    sc = ctx.sc; keep = sc.frame_current; sc.frame_set(fs)
    canw = ctx.can.matrix_world.translation.copy()
    sc.frame_set(keep)
    dcan = (Vector((canw.x, canw.y, 0.0)) - Vector((Pc.x, Pc.y, 0.0))).dot(fh)
    c = Pc + fh * (dcan + B_BLADE_BEYOND)
    c.z = 0.0
    xm = _x_on_plane(ctx, fs, 0.80, 0.5, c, fh, rh)
    m = _newmat(f"MAT_BG_Swatch_BladeB{sfx}")
    nt = m.node_tree; g = _G(nt)
    xs, ss = _blade_vals(nt, [PASS_B], "BR")
    # additive (transparent + emission): with the blade off it is invisible, so the table's reflections of the
    # taupe world (claim 1's upper-left) are exactly as before
    _emission_out(nt, g.scale(blade_rgb(g, xs, ss, B_REFL), window_calm(g, *CALM_B)), additive=True)
    _no_light_sampling(m)
    o = _card(coll, P + f"B_Blade{sfx}", 2.4, 1.4, c + rh * xm, fh, rh, m)
    _emitter_vis(o)
    print(f"BG4 B blade: vertical light blade {dcan + B_BLADE_BEYOND:.2f} m from the lens (reflection only)")
    return o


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
    return [w, s] + build_fizz(ctx, coll, a, b, fs, sfx)


def build_fizz(ctx, coll, a, b, fs, sfx):
    """C FIZZ: carbonation streams rising out of the far water on a plane FIZZ_D beyond the can, in the free
    slivers beside the can (screen x FIZZ_SX at f881), plus a burst of 25 on the wave slap (k37 f881.3)."""
    import random
    Pc, fh, rh = cam_basis(ctx, fs)
    sc = ctx.sc; keep = sc.frame_current; sc.frame_set(fs)
    canw = ctx.can.matrix_world.translation.copy()
    sc.frame_set(keep)
    dcan = (Vector((canw.x, canw.y, 0.0)) - Vector((Pc.x, Pc.y, 0.0))).dot(fh)
    c = Pc + fh * (dcan + FIZZ_D)
    c.z = 0.0
    feet = []
    for sx in FIZZ_SX:
        o_, d_ = screen_ray(ctx, fs, sx, 0.7)
        h = hit_plane(o_, d_, c, fh)
        feet.append(Vector((h.x, h.y, 0.0)))
    rn = random.Random(867)
    t0s, t1s = a - 30.0, b
    drops = []
    for si, ft in enumerate(feet):
        # one nucleation site per stream: constant rise speed and release interval -> evenly spaced beads in a
        # clean vertical line (only a +-0.6 mm jitter so it is not mechanical)
        t = (FIZZ_LEFT_FROM if si == 0 else t0s) + rn.uniform(0, 1.0)
        v, dt = FIZZ_V[si % len(FIZZ_V)], FIZZ_DT[si % len(FIZZ_DT)]
        while t < t1s:
            p = ft + rh * rn.uniform(-0.0006, 0.0006) + Z * 0.004
            drops.append(dict(p=tuple(p), v=(0.0, 0.0, v), t0=t, life=60.0, r=rn.uniform(*FIZZ_R)))
            t += dt
    mat = mat_bubble(f"MAT_BG_Swatch_FizzBubble{sfx}")
    st = s08.ballistic_drops(P + f"C_Fizz{sfx}", drops, mat, gravity=0.00001, stretch=0.0, subdiv=2)
    burst = []
    fb = beat(37)
    for i in range(25):
        ft = feet[i % len(feet)]
        p = ft + rh * rn.uniform(-0.006, 0.006) + Z * 0.004
        sp = rn.uniform(0.6, 1.0) * 0.020
        lat = rn.uniform(-0.0006, 0.0006)
        burst.append(dict(p=tuple(p), v=(rh.x * lat, rh.y * lat, sp), t0=fb + rn.uniform(-0.3, 2.5), life=20.0,
                          r=rn.uniform(0.0015, 0.0030)))
    bu = s08.ballistic_drops(P + f"C_FizzBurst{sfx}", burst, mat, gravity=0.00025, stretch=0.0, subdiv=1)
    out = []
    for o in (st, bu):
        for cl in list(o.users_collection):
            cl.objects.unlink(o)
        coll.objects.link(o)
        _emitter_vis(o)
        out.append(o)
    bu["bg_show"] = (881, 895)
    print(f"BG4 C fizz: {len(drops)} stream bubbles in {len(feet)} streams + {len(burst)} burst on k37 f{fb:.1f}, "
          f"plane {dcan + FIZZ_D:.2f} m from the lens")
    return out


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
    out.append(build_soundstone(ctx, coll, a, b, fs, sfx))
    return out


def build_soundstone(ctx, coll, a, b, fs, sfx):
    """D SOUND-STONE floor slab (r 2.5 m) under the can; groove centre = the floor point seen at screen
    SS_CENTRE_SXY on the cut's first frame (off-frame right: only arcs)."""
    Pc, fh, rh = cam_basis(ctx, a + 1)
    O = Pc + rh * SS_CENTRE_RF[0] + fh * SS_CENTRE_RF[1]
    O.z = 0.0
    print(f"BG4 D sound-stone: centre at screen {to_screen(ctx, a + 1, O)}")
    print(f"BG4 D sound-stone: groove centre ({O.x:+.3f}, {O.y:+.3f}), {O.length:.2f} m from the can")
    me = _disc_mesh(P + f"D_SoundStone{sfx}", 2.5)
    o = _obj(coll, P + f"D_SoundStone{sfx}", me)
    o.location = (0.0, 0.0, 0.0003)
    fns = []
    for i, (f0, R0, grow, tau, life, amp) in enumerate(SS_WAVES):
        def rf(f, f0=f0, R0=R0, grow=grow, tau=tau):
            t = max(0.0, f - f0)
            return R0 + grow * (1 - math.exp(-t / tau))

        def af(f, f0=f0, life=life, amp=amp):
            t = f - f0
            if t < 0 or t > life:
                return 0.0
            return amp * (1.0 - (t / life) ** 1.5) * min(1.0, (t + 0.5) / 1.0)
        fns.append((rf, af))
    can = ctx.can
    cxs = {}
    for f in range(a - 1, b + 2):
        ctx.sc.frame_set(f)
        cxs[f] = to_screen(ctx, f, can.matrix_world @ Vector((0.0, 0.0, 0.08)))[0]
    print("BG4 D can screen x: " + " ".join(f"f{f}:{cxs[f]:.2f}" for f in (a, a + 4, a + 14, b - 1)))
    me.materials.append(mat_soundstone(f"MAT_BG_Swatch_SoundStone{sfx}", Vector((O.x, O.y, 0.0)), fns, a, b,
                                       canx_fn=lambda f: cxs.get(int(round(f)), 0.5)))
    o.visible_diffuse = False; o.visible_shadow = False
    return o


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
    crown = NICHE_CROWN                          # round 3: a tall lit slot, readable through all of E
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
    hm = _quad_mesh(P + f"E_Halo{sfx}", -4 * HW, 4 * HW, 0.0, crown + 3 * HW, y=-0.0015,
                    mat=mat_halo(f"MAT_BG_Swatch_ArchSpill{sfx}", (1.0, 0.76, 0.52), 0.0, crown * 0.6, 2.0 * HW,
                                 crown * 0.7, ARCH_SPILL, CALM_E, wipe="right"))
    hl = _obj(coll, P + f"E_Halo{sfx}", hm)
    hl.matrix_world = ar.matrix_world.copy()
    _emitter_vis(hl)
    ar["bg_show"] = hl["bg_show"] = (a, E_SHOW_TO)
    out = [ar, hl]
    if w is not None:
        out.append(w)
    return out


def build_F(ctx, coll, a, b, fs, sfx, sh):
    (c, fh, rh, fw_), w = _cream_wall(ctx, coll, fs, sfx, sh)
    # round 3: a free-standing frosted screen F_D from the lens (in front of the cream wall) so the
    # condensation drops on it read through the f/4.5 blur (8 % of frame instead of 15 %)
    cF = c - fh * (E_D - F_D)
    x0 = _x_on_plane(ctx, fs, F_SX0, 0.6, cF, fh, rh)
    x1 = _x_on_plane(ctx, fs, F_SX1, 0.6, cF, fh, rh)
    z1 = 0.32
    print(f"BG4 F: frosted screen x {x0:+.3f}..{x1:+.3f}, {F_D} m from the lens (from f{fs})")
    lanes = _condensation_lanes(ctx, cF, fh, rh, b)
    track = {}
    for f in range(F_SHOW_FROM - 1, b + 2):
        ctx.sc.frame_set(f)
        ob = bpy.data.objects.get("FX_S8_DripBead" if f < s08.DETACH_F else "FX_S8_DripFall")
        track[f] = to_screen(ctx, f, ob.matrix_world.translation.copy()) if ob is not None else (-1.0, -1.0)
    print("BG4 F drip screen: " + " ".join(f"f{f}:({track[f][0]:.2f},{track[f][1]:.2f})"
                                           for f in (950, 953, 960, 966, 975) if f in track))
    dtr = (F_SHOW_FROM - 1, b + 1, lambda f: track.get(int(round(f)), (-1, -1))[0],
           lambda f: track.get(int(round(f)), (-1, -1))[1])
    gm = _quad_mesh(P + f"F_Frosted{sfx}", x0, x1, 0.0, z1, y=0.0,
                    mat=mat_frosted(f"MAT_BG_Swatch_Frosted{sfx}", x0, x1, z1, passes=[PASS_W, PASS_F], lanes=lanes,
                                    drop_track=dtr))
    gl = _obj(coll, P + f"F_Frosted{sfx}", gm)
    gl.matrix_world = _frame(cF, fh, rh)
    _emitter_vis(gl)
    x0 = _x_on_plane(ctx, fs, F_SX0, 0.6, c, fh, rh)
    x1 = _x_on_plane(ctx, fs, F_SX1, 0.6, c, fh, rh)
    cx, hw = (x0 + x1) / 2, (x1 - x0) / 2
    hm = _quad_mesh(P + f"F_Halo{sfx}", x0 - 0.25, x1 + 0.1, 0.0, z1 + 0.15, y=-0.002,
                    mat=mat_halo(f"MAT_BG_Swatch_FrostedSpill{sfx}", (0.95, 0.92, 0.90), cx, z1 * 0.6, hw * 1.5, z1,
                                 F_SPILL, CALM_E, wipe="left"))
    hl = _obj(coll, P + f"F_Halo{sfx}", hm)
    hl.matrix_world = _frame(c, fh, rh)
    _emitter_vis(hl)
    gl["bg_show"] = hl["bg_show"] = (F_SHOW_FROM, b)
    out = [gl, hl]
    if w is not None:
        out.append(w)
    return out


def _drip_progress():
    """s08's falling drip as progress 0..1 (detach -> floor) per frame, read from its baked z curve."""
    fall = bpy.data.objects.get("FX_S8_DripFall")
    fz = None
    if fall is not None and fall.animation_data and fall.animation_data.action:
        for fc in lib._fcurves(fall.animation_data.action):
            if fc.data_path == "location" and fc.array_index == 2:
                fz = fc
    if fz is None:
        z0, g = 0.099, -0.00030
        return lambda f: min(1.0, max(0.0, -0.5 * g * max(0.0, f - s08.DETACH_F) ** 2 / z0))
    z0 = fz.evaluate(s08.DETACH_F)
    z1 = fz.evaluate(s08.DETACH_F + 40)
    return lambda f: min(1.0, max(0.0, (z0 - fz.evaluate(f)) / max(1e-4, z0 - z1)))


def _with_pauses(fn, t, pauses=((0.40, 2.5), (0.70, 2.0))):
    """Drop progress with stick-pauses: it sticks for `hold` frames when it reaches each fraction."""
    shift = 0.0
    for at, hold in pauses:
        # first time (in un-paused time) the progress reaches `at`
        tt = 0.0
        while tt < 60 and fn(tt) < at:
            tt += 0.25
        if t - shift <= tt:
            break
        if t - shift <= tt + hold:
            return at
        shift += hold
    return fn(t - shift)


def _condensation_lanes(ctx, c, fh, rh, end):
    """F CONDENSATION: three drops at screen x F_LANES_SX (f953) on the frosted screen. Each lets go with the
    drip (lag 0 / 2 / 4 frames) and runs down: 50 % s08's drip curve + 50 % steady slide (the camera tilts down
    with the drip, so the drops stay in frame), with stick-pauses at 40 % and 70 % of the run."""
    prog = _drip_progress()
    span = 26.0

    def base(t):
        return 0.5 * prog(s08.DETACH_F + t) + 0.5 * min(1.0, max(0.0, t / span))
    lanes = []
    for sx, z0, lag in zip(F_LANES_SX, F_LANE_Z0, F_LANE_LAG):
        lx = _x_on_plane(ctx, 953, sx, 0.6, c, fh, rh)

        def zf(f, z0=z0, lag=lag):
            t = f - s08.DETACH_F - lag
            if t <= 0:
                return z0
            return z0 - F_TRAVEL * _with_pauses(base, t)
        lanes.append((lx, z0, zf, s08.DETACH_F - 1, end + 1))
        print(f"BG4 F drop: lane x {lx:+.3f} z0 {z0:.3f}; z at f960/966/975 = "
              f"{zf(960):.3f}/{zf(966):.3f}/{zf(975):.3f}")
    return lanes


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
            elif "bg_show" in o.keys() and (tag not in "EF" or contiguous):
                lib.show_between(o, *o["bg_show"])        # overlapping E/F for the in-camera wipe, C burst
            else:
                lib.show_between(o, a, b)
        print(f"BG4 cut {tag}: f{a}-{b - 1} ({len(objs)} items, placed from f{fs})")
    sc.frame_set(keep)
