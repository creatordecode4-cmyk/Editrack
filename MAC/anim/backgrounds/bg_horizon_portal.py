"""MAC ATELIER, shot 9 (round 3, creative): THE RING ON THE SEA AND THE CITRUS SUN.

The poster frame of the film. One colossal honed pearl-travertine ring stands sunk in the calm orange
back sea, in the right third of frame; the calm far sea mirrors it into a tall land-art "eye". While
the can surfs, the wave face hides the set. When the can bursts through the lip (s09.LAUNCH_F, beat
49, f1050) the low sun ignites and rises into the centre of the ring (and the ring, by parallax as the
camera climbs, settles onto it): they lock at f1150. Seen closely the sun disc is a backlit citrus
slice (10 pale membranes, a pith ring, a pale core, faint vesicle mottling). The shader contrast is
higher than it reads: the 24 mm f/4 lens (focus ~0.46 m) blurs the far set, so on screen the
spoke-to-segment contrast measures ~2 % (1080p crop, 32 spp) / ~2 % (640x360): visible, never a sticker.
The ignition ramp (glow 0.70 -> 1.0, ring rim 0.6 -> 1.0) runs f1050 -> GLOW_END 1110 because the sun
first clears the wave crest / frame bottom at ~f1085: the brightening and the rise are both seen.
No per-beat pulses: the cut into s10 lands on a calm frame.

  - SET_BG_horizon_portal_Ring    : rounded-rectangle profile (0.70 m radial x 0.85 m deep, r 0.15, 24
                                    verts) revolved 192 x around a horizontal axis, outer R 3.40 / inner
                                    2.70 (4.6 k faces). Placed from the FINAL camera (REF_F): ray
                                    through screen RING_SCR gives the bearing, centre RING_DIST m out at
                                    z RING_Z (sea at 0), axis toward that camera, yawed RING_YAW deg (sign
                                    solved so one inner reveal shows: the screen-left limb). No booleans:
                                    the far sea hides the sunk part. Not visible to transmission rays.
  - SET_BG_horizon_portal_FarSea  : the shot's wave body is only 14.7 m wide (the ring bearing leaves it
                                    at ~15 m) and its camera haze is opaque by 11 m, so nothing far could
                                    ever be mirrored. This camera-ray-only plane (2 mm above the wave's
                                    flat back sea, holed over its active part) carries the calm sea to
                                    the horizon: juice body + Fresnel mirror (ring + sun reflect), the
                                    wave's own haze ramp capped at 0.55, a transparent blend over the
                                    wave at the seam, and from 17-60 m a dissolve into a replica of the
                                    camera-ray sky just above (soft hazy horizon, no line).
  - MAT_BG_HP_Stone               : honed warm travertine (0.78,0.63,0.49), strata 0.70 m (0.80-1.12) + thin
                                    bedding veins 0.23 m, broad tonal patches, roughness 0.55-0.65, darker
                                    glossy wet band at the waterline, aerial haze by ray length (max 0.40),
                                    shader fill + peach sea bounce.
  - LGT_BG5_Sun / LGT_BG5_Fill    : ring-only (receiver-linked) sun lamps. Sun: from behind-left in the
                                    ring frame, a warm rim on the visible inner reveal and the near
                                    outer flank, face backlit, 0.6 -> 1.0 over f1050-GLOW_END. Fill: soft sky
                                    fill from behind the camera so the honed face reads as pale stone.
  - World hook (no geometry)      : horizon haze band (+10 % peach lift on the ring bearing), the keyed
                                    citrus sun (BG5_Rise 0->1 f1050-1150 BEZIER, from SUN_DROP deg below
                                    to the ring-centre direction; BG5_Glow GLOW f1049 -> GLOW_END), the
                                    glossy sun path on the sea (BG5_Flare 1.0/1.4/1.0 at f1049/1050/1056),
                                    the screen-space calm box over the BREAK THROUGH claim (f1000-1126).
Measured at 640x360 16 spp (f1150): ring outer face luma ~122-136, lit inner reveal (screen-left limb)
~165-171 (peak 184), shadowed left outer flank darker than the right; sun core sRGB ~(182,140,114),
luma ~147 (can body median ~206); sun centre = ring centre on screen (f1150 0.000, f1196 0.003).
Claim-zone std ratio vs the plain world: 1.023 (f1040, r2 1.011, mean abs change 0.22 levels) / 1.001 (f1100).
~2.0 s/frame at 480x270 8 spp. The studio rig, the S9 wave lights and the wave/sea mesh are untouched.
"""
import math

import bmesh
import bpy
from mathutils import Matrix, Vector

from shots import s09

SHOTS = [9]
P = "SET_BG_horizon_portal_"

# ring (metres)
R_OUT, R_IN, DEPTH, CORNER = 3.40, 2.70, 0.85, 0.15
SEGS, CORNER_V = 192, 6                          # revolve segments, verts per rounded corner (24 profile)
REF_F = 1150                                     # the frame the set is composed for
RING_SCR = (0.73, 0.50)                          # screen point (x right, y up) of the ring centre at REF_F
RING_DIST, RING_Z = 18.0, 2.4                    # horizontal distance from the REF_F camera, centre height
RING_YAW = 18.0                                  # deg off the sight line (sign solved so the right reveal shows)

STONE = (0.78, 0.63, 0.49)                       # honed pearl travertine
STRATA = (0.70, 0.80, 1.12)                      # period m, MapRange to
VEINS = (0.23, 24.0, 0.95)                       # thin bedding veins: period m, sharpness, albedo in the vein
ROUGH = (0.55, 0.65)
WET = (0.14, 0.80, 0.35)                         # band height above the waterline, albedo mult, roughness
HAZE_COL = (0.31, 0.19, 0.135)                   # s09 sea haze (0.30,0.19,0.145), a touch more peach
HAZE_RANGE = (3.0, 34.0, 0.40)                   # ray length from -> to, max haze (~0.30 at 18 m)
LIFT = 0.030                                     # sky/sea fill the backlit faces would get (Base * LIFT)
BOUNCE = (0.05, 0.031, 0.021)                    # peach sea glow on the lower stone (fades over 0.6 m)

# far sea plane
SEA_Z = 0.002
SEA_HOLE = (6.8, 3.7)                            # |x| < 6.8 and y < 3.7: the wave's own sea shows
SEA_FADE = (17.0, 60.0, 1.0)                     # camera rays: sea -> the sky colour above it over 17-60 m
SEA_BODY = (0.36, 0.135, 0.040)                  # juice body colour seen from above (linear, emission)
SEA_SPEC = 1.25                                  # Fresnel gain: calm, mirror-like far sea
SEA_HAZE = (3.0, 11.0, 0.55, 19.0, 70.0, 1.0)    # wave's ramp 3->11 m capped at 0.55 (x1.0 far out)
SEA_HAZE_RING, SEA_SECTOR = 0.40, (22.0, 12.0)   # lower cap within ~12-22 deg of the ring bearing (its mirror)

# world hook
HAZE_W = (0.09, 0.05, 0.03)                      # horizon band colour (linear)
HAZE_ELEV = (0.02, 0.06)                         # centre, width (in D.z)
PEACH_LIFT = (0.10, 35.0)                        # +10 % on the band within 35 deg of the ring bearing
SUN_W = (0.31, 0.176, 0.105)                     # halo colour (added to the world glow)
CORE_K = 0.32                                    # disc level vs SUN_W (core peak <= ~210 sRGB)
SUN_CORE = (3.2, 2.9)                            # disc edge, deg (smoothstep from -> to)
SUN_HALO = (8.0, 3.2, 0.30)                     # halo from -> to deg, weight
GLOW = (0.70, 1.0)                               # sun glow before the burst (f1049) -> ignited (GLOW_END)
GLOW_END = 1110                                  # the sun first clears the wave/frame ~f1085: the ignition is SEEN
SUN_DROP = 3.0                                   # deg below the ring-centre direction at the ignition
SEGMENTS = 10                                    # citrus segments (pith spokes)
VES_SCALE = 95.0                                 # vesicle cells ~0.15 disc radii
CITRUS = (0.42, 0.24, 0.07)                      # spoke, pith, vesicle darkening (shader; measured ~2 % on screen)
SPOKE_W = 0.120                                  # membrane half-width, disc radii
SEG_TINT = (1.0, 0.93, 0.82)                     # juice segments (x SUN_W): a touch more saturated
PITH_TINT = (1.0, 1.08, 1.22)                    # membranes / pith: paler cream
SUN_PATH = (0.10, 0.055, 0.03)                   # extra glossy-only sun: the light path on the sea
SUN_LAMP = (1.7, 2.0, (1.0, 0.84, 0.68))         # strength, angle deg, colour
LAMP_A, LAMP_EL = 60.0, 12.0                      # lamp travel: deg off the ring axis (ring frame), elevation
FILL = (1.4, 40.0, (1.0, 0.90, 0.80), 35.0, 30.0)   # strength, angle, colour, az off camera dir, elevation
CALM_BOX = (0.0, 0.55, 0.50, 1.0, 0.15)          # x0, x1, y0, y1, soft (window coords)
CALM_ON = (1000, 1126)
LAUNCH = s09.LAUNCH_F                            # 1050


# ------------------------------------------------------------------ helpers (module-local)
class _G:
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
        return n.outputs

    def value(self, name, keys, interp):
        """Value node keyed on global frames; interpolation set on its own F-curve only."""
        n = self.N.new("ShaderNodeValue"); n.name = name
        for f, v in keys:
            n.outputs[0].default_value = v
            n.outputs[0].keyframe_insert("default_value", frame=f)
        _set_interp(self.nt, interp, name)
        return n.outputs[0]


def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _set_interp(id_data, interp, node_name=None):
    import lib
    ad = id_data.animation_data
    if ad and ad.action:
        for fc in lib._fcurves(ad.action):
            if node_name is None or f'"{node_name}"' in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = interp


def _no_emission_sampling(m):
    if hasattr(m, "emission_sampling"):
        m.emission_sampling = "NONE"
    else:
        m.cycles.emission_sampling = "NONE"


def window_calm(g, x0, x1, y0, y1, soft, floor):
    """Screen-space calm mask: 1 outside the box, `floor` inside (soft edges). Camera rays exact."""
    tc = g.N.new("ShaderNodeTexCoord")
    w = g.sep(tc.outputs["Window"])
    ix = g.math("MULTIPLY", g.maprange(w["X"], x0 - soft, x0 + soft, interp="SMOOTHSTEP"),
                g.maprange(w["X"], x1 + soft, x1 - soft, interp="SMOOTHSTEP"))
    iy = g.math("MULTIPLY", g.maprange(w["Y"], y0 - soft, y0 + soft, interp="SMOOTHSTEP"),
                g.maprange(w["Y"], y1 + soft, y1 - soft, interp="SMOOTHSTEP"))
    inside = g.math("MULTIPLY", ix, iy)
    return g.math("ADD", 1.0, g.math("MULTIPLY", inside, floor - 1.0))     # mix(1, floor, inside)


# ------------------------------------------------------------------ placement (solved from the camera)
def solve_layout(sc, cam):
    """Ring centre / orientation from the camera at REF_F (never hard-coded)."""
    keep = sc.frame_current
    sc.frame_set(REF_F)
    mw = cam.matrix_world.copy()
    d = cam.data
    hw = 0.5 * d.sensor_width / d.lens                             # sensor fit horizontal
    hh = hw * sc.render.resolution_y / sc.render.resolution_x
    v_cam = Vector(((RING_SCR[0] - 0.5) * 2 * hw, (RING_SCR[1] - 0.5) * 2 * hh, -1.0))
    ray = (mw.to_3x3() @ v_cam).normalized()
    cam_p = mw.translation.copy()
    h = Vector((ray.x, ray.y, 0.0)).normalized()
    centre = Vector((cam_p.x + h.x * RING_DIST, cam_p.y + h.y * RING_DIST, RING_Z))
    base = math.atan2(-h.x, h.y)                                   # local +Y (ring axis) -> away from camera
    best = None
    for sgn in (1.0, -1.0):
        rz = base + sgn * math.radians(RING_YAW)
        R = Matrix.Rotation(rz, 3, "Z")
        # the inner wall on the local +X side (inward normal -X): visible from the camera?
        p = centre + R @ Vector((R_IN, 0, 0)); n = R @ Vector((-1, 0, 0))
        vis_px = n.dot(cam_p - p) > 0
        # screen side of the local +X side
        sx = (mw.inverted() @ p).x
        sx0 = (mw.inverted() @ centre).x
        right_is_px = sx > sx0
        ok = (vis_px != right_is_px)                               # the visible reveal is the screen-LEFT one
        if ok or best is None:
            best = (rz, 1.0 if vis_px else -1.0)
        if ok:
            break
    sc.frame_set(keep)
    rz, side = best
    print("BG5 ring centre", tuple(round(v, 2) for v in centre), "bearing %.1f" % math.degrees(math.atan2(h.x, h.y)),
          "yaw %.1f" % math.degrees(rz), "visible reveal side", side)
    return centre, rz, side, cam_p


# ------------------------------------------------------------------ material
def mat_stone(name="MAT_BG_HP_Stone"):
    """Honed pearl travertine: soft strata, roughness drift, wet band, aerial haze."""
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; g = _G(nt); L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = 0.35
    tc = N.new("ShaderNodeTexCoord")
    xyz = g.sep(tc.outputs["Object"])                     # object Z is world up (ring only yawed)
    wz = g.sep(N.new("ShaderNodeNewGeometry").outputs["Position"])["Z"]   # world height (sea at 0)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 0.9; nz.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    warp = g.math("MULTIPLY", g.math("SUBTRACT", nz.outputs["Fac"], 0.5), 0.85)
    band = g.math("SINE", g.math("MULTIPLY", g.math("ADD", xyz["Z"], warp), 2 * math.pi / STRATA[0]))
    strata = g.maprange(band, -1.0, 1.0, STRATA[1], STRATA[2])
    # natural bedding: the band strength wanders along the ring (no regular corrugation)
    na = N.new("ShaderNodeTexNoise"); na.inputs["Scale"].default_value = 0.55; na.inputs["Detail"].default_value = 2.0
    L(tc.outputs["Object"], na.inputs["Vector"])
    amt = g.maprange(na.outputs["Fac"], 0.32, 0.68, 0.25, 1.0, "SMOOTHSTEP")
    strata = g.math("ADD", 1.0, g.math("MULTIPLY", g.math("SUBTRACT", strata, 1.0), amt))
    nv = N.new("ShaderNodeTexNoise"); nv.inputs["Scale"].default_value = 2.6; nv.inputs["Detail"].default_value = 3.0
    L(tc.outputs["Object"], nv.inputs["Vector"])
    vz = g.math("ADD", xyz["Z"], g.math("MULTIPLY", g.math("SUBTRACT", nv.outputs["Fac"], 0.5), 0.18))
    vs = g.math("ABSOLUTE", g.math("SINE", g.math("MULTIPLY", vz, math.pi / VEINS[0])))
    vein = g.math("POWER", g.math("SUBTRACT", 1.0, vs), VEINS[1])          # 1 on a thin line, 0 between
    strata = g.math("MULTIPLY", strata, g.math("ADD", 1.0, g.math("MULTIPLY", vein, VEINS[2] - 1.0)))
    # broad tonal patches of a real slab-built ring (two quarries' worth of cream / peach)
    nb = N.new("ShaderNodeTexNoise"); nb.inputs["Scale"].default_value = 0.35; nb.inputs["Detail"].default_value = 2.0
    L(tc.outputs["Object"], nb.inputs["Vector"])
    patch = g.maprange(nb.outputs["Fac"], 0.35, 0.65, 0.95, 1.04)
    alb = g.math("MULTIPLY", strata, patch)
    wet = g.maprange(wz, WET[0], 0.0, 0.0, 1.0, "SMOOTHSTEP")
    alb = g.math("ADD", alb, g.math("MULTIPLY", wet, WET[1] - 1.0))
    base = g.scale(STONE, alb)
    L(base, b.inputs["Base Color"])
    nr = N.new("ShaderNodeTexNoise"); nr.inputs["Scale"].default_value = 1.3; nr.inputs["Detail"].default_value = 2.0
    L(tc.outputs["Object"], nr.inputs["Vector"])
    rough = g.maprange(nr.outputs["Fac"], 0.35, 0.65, ROUGH[0], ROUGH[1])
    rough = g.math("ADD", rough, g.math("MULTIPLY", wet, WET[2] - ROUGH[0]))
    L(rough, b.inputs["Roughness"])
    bounce = g.math("MINIMUM", g.math("EXPONENT", g.math("MULTIPLY", wz, -1.0 / 0.6)), 1.0)
    L(g.vmath("ADD", g.scale(base, LIFT), g.scale(BOUNCE, bounce)), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    lp = N.new("ShaderNodeLightPath")
    hz = g.maprange(lp.outputs["Ray Length"], HAZE_RANGE[0], HAZE_RANGE[1], 0.0, HAZE_RANGE[2], "SMOOTHSTEP")
    cg = g.math("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
    cg = g.math("MAXIMUM", cg, lp.outputs["Is Transmission Ray"])
    fac = g.math("MULTIPLY", hz, cg)
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*HAZE_COL, 1)
    mx = N.new("ShaderNodeMixShader")
    L(fac, mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2])
    L(mx.outputs[0], N["Material Output"].inputs["Surface"])
    _no_emission_sampling(m)
    return m


def _sky_replica(g, sc, D, h):
    """The camera-ray sky colour for view direction D, rebuilt from the world's own screen-space glow
    (Window -> Mapping -> spherical Gradient -> ColorRamp) + this module's horizon band and peach lift.
    Used where the far sea dissolves into the horizon (Transparent would lose the camera-ray sky)."""
    wn = sc.world.node_tree.nodes
    mp0 = [n for n in wn if n.bl_idname == "ShaderNodeMapping"][0]
    rp0 = [n for n in wn if n.bl_idname == "ShaderNodeValToRGB"][0]
    N = g.N
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping")
    for k in ("Location", "Rotation", "Scale"):
        mp.inputs[k].default_value = mp0.inputs[k].default_value
    gr = N.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    rp = N.new("ShaderNodeValToRGB")
    rp.color_ramp.interpolation = rp0.color_ramp.interpolation
    e0 = rp0.color_ramp.elements
    rp.color_ramp.elements[0].position = e0[0].position; rp.color_ramp.elements[0].color = e0[0].color
    rp.color_ramp.elements[1].position = e0[-1].position; rp.color_ramp.elements[1].color = e0[-1].color
    for el in list(e0)[1:-1]:
        ne = rp.color_ramp.elements.new(el.position); ne.color = el.color
    g.L.new(tc.outputs["Window"], mp.inputs["Vector"]); g.L.new(mp.outputs["Vector"], gr.inputs["Vector"])
    g.L.new(gr.outputs["Color"], rp.inputs["Fac"])
    return g.vmath("ADD", rp.outputs["Color"], _haze_band(g, D, h))


def _haze_band(g, D, h):
    """HAZE_W x gaussian band around HAZE_ELEV, +PEACH_LIFT on the ring bearing h (horizontal unit)."""
    elev = g.sep(D)["Z"]
    t = g.math("DIVIDE", g.math("SUBTRACT", elev, HAZE_ELEV[0]), HAZE_ELEV[1])
    band = g.math("EXPONENT", g.math("MULTIPLY", g.math("MULTIPLY", t, t), -1.0))
    dh = g.vmath("NORMALIZE", g.vmath("MULTIPLY", D, (1.0, 1.0, 0.0)))
    lift = g.maprange(g.vmath("DOT_PRODUCT", dh, tuple(h)), math.cos(math.radians(PEACH_LIFT[1])), 1.0,
                      1.0, 1.0 + PEACH_LIFT[0], "SMOOTHSTEP")
    return g.scale(g.scale(HAZE_W, band), lift)


def mat_far_sea(sc, h, name="MAT_BG_HP_FarSea"):
    """Calm far sea: juice body + Fresnel mirror, wave-matched camera haze (capped), seam blend, and
    far out a dissolve into the camera-ray sky (soft horizon)."""
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; g = _G(nt); L = nt.links.new
    N.remove(N["Principled BSDF"])
    body = N.new("ShaderNodeEmission"); body.inputs["Color"].default_value = (*SEA_BODY, 1)
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = 0.02
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.34
    ff = g.math("MULTIPLY", fr.outputs[0], SEA_SPEC, clamp=True)
    sea = N.new("ShaderNodeMixShader")
    L(ff, sea.inputs[0]); L(body.outputs[0], sea.inputs[1]); L(gl.outputs[0], sea.inputs[2])
    lp = N.new("ShaderNodeLightPath")
    rl = lp.outputs["Ray Length"]
    cam_r = lp.outputs["Is Camera Ray"]
    # the wave's own haze ramp (3 -> 11 m), capped at SEA_HAZE[2] so the ring and the sun still mirror
    # cap: SEA_HAZE[2], lowered to SEA_HAZE_RING in the ring's bearing sector so its mirror image reads
    inc = g.vmath("NORMALIZE", g.vmath("MULTIPLY", g.scale(N.new("ShaderNodeNewGeometry").outputs["Incoming"], -1.0),
                                       (1.0, 1.0, 0.0)))
    sect = g.maprange(g.vmath("DOT_PRODUCT", inc, tuple(h)), math.cos(math.radians(SEA_SECTOR[0])),
                      math.cos(math.radians(SEA_SECTOR[1])), interp="SMOOTHSTEP")
    cap = g.math("ADD", SEA_HAZE[2], g.math("MULTIPLY", sect, SEA_HAZE_RING - SEA_HAZE[2]))
    h1 = g.math("MINIMUM", g.maprange(rl, SEA_HAZE[0], SEA_HAZE[1], interp="SMOOTHSTEP"), cap)
    h1 = g.math("MULTIPLY", h1, g.maprange(rl, SEA_HAZE[3], SEA_HAZE[4], 1.0, SEA_HAZE[5], "SMOOTHSTEP"))
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (0.30, 0.19, 0.145, 1)   # = the wave's
    mh = N.new("ShaderNodeMixShader")
    L(g.math("MULTIPLY", h1, cam_r), mh.inputs[0]); L(sea.outputs[0], mh.inputs[1]); L(em.outputs[0], mh.inputs[2])
    # seam: transparent over the wave's own flat sea near its edges (keeps the wave's look/haze)
    pos = g.sep(N.new("ShaderNodeNewGeometry").outputs["Position"])
    wy = g.maprange(pos["Y"], SEA_HOLE[1], SEA_HOLE[1] + 1.8, interp="SMOOTHSTEP")
    wx = g.maprange(g.math("ABSOLUTE", pos["X"]), SEA_HOLE[0], 7.25, interp="SMOOTHSTEP")
    w = g.math("MAXIMUM", wy, wx)
    # far out (camera rays) the sea dissolves into the sky colour just above it: the horizon is haze, not a line
    far = g.math("MULTIPLY", g.maprange(rl, SEA_FADE[0], SEA_FADE[1], 0.0, SEA_FADE[2], "SMOOTHSTEP"), cam_r)
    D = g.vmath("NORMALIZE", g.scale(N.new("ShaderNodeNewGeometry").outputs["Incoming"], -1.0))
    D = g.vmath("MULTIPLY", D, (1.0, 1.0, -1.0))                   # the sky just above: mirrored elevation
    sky = N.new("ShaderNodeEmission"); L(_sky_replica(g, sc, D, h), sky.inputs["Color"])
    mf = N.new("ShaderNodeMixShader")
    L(far, mf.inputs[0]); L(mh.outputs[0], mf.inputs[1]); L(sky.outputs[0], mf.inputs[2])
    tr = N.new("ShaderNodeBsdfTransparent")
    mo = N.new("ShaderNodeMixShader")
    L(w, mo.inputs[0]); L(tr.outputs[0], mo.inputs[1]); L(mf.outputs[0], mo.inputs[2])
    L(mo.outputs[0], N["Material Output"].inputs["Surface"])
    _no_emission_sampling(m)
    return m


# ------------------------------------------------------------------ geometry
def ring_mesh():
    """Rounded-rectangle profile revolved around local Y (ring plane = local XZ, Z up)."""
    prof = []
    cs = [((R_OUT - CORNER, DEPTH / 2 - CORNER), 0.0), ((R_IN + CORNER, DEPTH / 2 - CORNER), 90.0),
          ((R_IN + CORNER, -DEPTH / 2 + CORNER), 180.0), ((R_OUT - CORNER, -DEPTH / 2 + CORNER), 270.0)]
    for (cr, cy), a0 in cs:
        for i in range(CORNER_V):
            a = math.radians(a0 + 90.0 * i / (CORNER_V - 1))
            prof.append((cr + CORNER * math.cos(a), cy + CORNER * math.sin(a)))
    bm = bmesh.new()
    rows = []
    for s in range(SEGS):
        ph = 2 * math.pi * s / SEGS
        rows.append([bm.verts.new((r * math.cos(ph), y, r * math.sin(ph))) for r, y in prof])
    npf = len(prof)
    for s in range(SEGS):
        a, b = rows[s], rows[(s + 1) % SEGS]
        for j in range(npf):
            j2 = (j + 1) % npf
            bm.faces.new((a[j], a[j2], b[j2], b[j]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    me = bpy.data.meshes.new(P + "RingMesh")
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = True
    return me


def build_ring(coll, mat, centre, rz):
    me = ring_mesh(); me.materials.append(mat)
    o = bpy.data.objects.new(P + "Ring", me); coll.objects.link(o)
    o.location = centre
    o.rotation_euler = (0.0, 0.0, rz)
    # not seen THROUGH the liquid: before the burst the wave face would refract the bright ring into
    # shimmering patches across the BREAK THROUGH claim zone (the set is revealed by the leap instead)
    o.visible_transmission = False
    return o


def build_far_sea(coll, mat):
    """Big plane around a hole over the wave's active sea (4 quads), 2 mm above its flat back sea."""
    X, Y0, Y1 = 450.0, -40.0, 450.0
    hx, hy = SEA_HOLE[0], SEA_HOLE[1]
    V = [(-X, Y0), (-hx, Y0), (hx, Y0), (X, Y0), (-X, hy), (-hx, hy), (hx, hy), (X, hy), (-X, Y1), (X, Y1)]
    verts = [(x, y, SEA_Z) for x, y in V]
    faces = [(0, 1, 5, 4), (2, 3, 7, 6), (4, 7, 9, 8)]
    # split the top quad so the hole edge has matching vertices
    verts += [(-hx, Y1, SEA_Z), (hx, Y1, SEA_Z)]
    faces = [(0, 1, 5, 4), (2, 3, 7, 6), (4, 5, 10, 8), (5, 6, 11, 10), (6, 7, 9, 11)]
    me = bpy.data.meshes.new(P + "FarSeaMesh")
    me.from_pydata(verts, [], faces); me.update()
    for p in me.polygons:
        if p.normal.z < 0:
            p.flip()
    me.update()
    me.materials.append(mat)
    o = bpy.data.objects.new(P + "FarSea", me); coll.objects.link(o)
    # camera rays only: the wave, the spray and the can keep refracting / mirroring the world exactly as
    # approved (the plane would otherwise show up inside the wave face and the can's reflections)
    o.visible_shadow = False; o.visible_diffuse = False; o.visible_glossy = False
    o.visible_transmission = False; o.visible_volume_scatter = False
    return o


def fill_lamp(coll, centre, cam_p):
    """Soft sky fill from behind the camera (upper left), ring only: the honed face reads as stone."""
    st, ang, col, az, el = FILL
    ld = bpy.data.lights.new("LGT_BG5_Fill", "SUN")
    ld.energy = st; ld.angle = math.radians(ang); ld.color = col
    o = bpy.data.objects.new("LGT_BG5_Fill", ld); coll.objects.link(o)
    d = Vector((centre.x - cam_p.x, centre.y - cam_p.y, 0)).normalized()   # travel ~ along the sight line
    t = Matrix.Rotation(math.radians(az), 3, "Z") @ d
    t = Vector((t.x * math.cos(math.radians(el)), t.y * math.cos(math.radians(el)), -math.sin(math.radians(el))))
    o.rotation_euler = t.to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False; o.visible_glossy = False
    o.light_linking.receiver_collection = coll
    return o


def sun_lamp(coll, rz, side):
    st, ang, col = SUN_LAMP
    ld = bpy.data.lights.new("LGT_BG5_Sun", "SUN")
    ld.energy = st; ld.angle = math.radians(ang); ld.color = col
    o = bpy.data.objects.new("LGT_BG5_Sun", ld); coll.objects.link(o)
    a = math.radians(LAMP_A)
    t_loc = Vector((side * math.sin(a), -math.cos(a), -math.tan(math.radians(LAMP_EL)))).normalized()
    t = Matrix.Rotation(rz, 3, "Z") @ t_loc                        # light TRAVEL direction (world)
    o.rotation_euler = t.to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False; o.visible_glossy = False
    o.light_linking.receiver_collection = coll
    for f, v in ((LAUNCH, 0.6 * st), (GLOW_END, st)):
        ld.energy = v; ld.keyframe_insert("energy", frame=f)
    return o


# ------------------------------------------------------------------ world hook
def world_hook(sc, centre, cam_p):
    nt = sc.world.node_tree; g = _G(nt)
    bg = None
    for n in nt.nodes:
        if n.bl_idname == "ShaderNodeBackground" and n.inputs["Color"].is_linked \
                and n.inputs["Color"].links[0].from_node.bl_idname == "ShaderNodeValToRGB":
            bg = n
    if bg is None:
        print("BG5: camera/glossy Background not found, world hook skipped")
        return None
    src = bg.inputs["Color"].links[0].from_socket
    tc = nt.nodes.new("ShaderNodeTexCoord")
    D = g.vmath("NORMALIZE", tc.outputs["Generated"])
    # sun directions: D1 = ring centre seen from the REF_F camera, D0 = D1 dropped SUN_DROP deg
    D1 = (centre - cam_p).normalized()
    e1 = D1.cross(Vector((0, 0, 1))).normalized()                 # horizontal, across the sight line
    e2 = e1.cross(D1).normalized()                                 # "up" in the sun disc
    D0 = (Matrix.Rotation(math.radians(-SUN_DROP), 3, e1) @ D1).normalized()
    if D0.z > D1.z:                                                # rotation sign check: must go DOWN
        D0 = (Matrix.Rotation(math.radians(SUN_DROP), 3, e1) @ D1).normalized()
    print("BG5 sun D1 elev %.2f deg, D0 elev %.2f deg" % (math.degrees(math.asin(D1.z)), math.degrees(math.asin(D0.z))))
    rise = g.value("BG5_Rise", ((LAUNCH, 0.0), (REF_F, 1.0)), "BEZIER")
    glow = g.value("BG5_Glow", ((LAUNCH - 1, GLOW[0]), (GLOW_END, GLOW[1])), "BEZIER")
    flare = g.value("BG5_Flare", ((LAUNCH - 1, 1.0), (LAUNCH, 1.4), (LAUNCH + 6, 1.0)), "LINEAR")
    S = g.vmath("NORMALIZE", g.vmath("ADD", tuple(D0), g.scale(tuple(D1 - D0), rise)))
    c = g.math("MINIMUM", g.math("MAXIMUM", g.vmath("DOT_PRODUCT", D, S), -1.0), 1.0)
    tdeg = g.math("MULTIPLY", g.math("ARCCOSINE", c), 180.0 / math.pi)
    u = g.math("DIVIDE", tdeg, SUN_CORE[0])                       # 0 centre .. 1 disc edge
    core = g.maprange(tdeg, SUN_CORE[0], SUN_CORE[1], interp="SMOOTHSTEP")
    halo = g.maprange(tdeg, SUN_HALO[0], SUN_HALO[1], interp="SMOOTHSTEP")
    halo = g.math("MULTIPLY", g.math("MULTIPLY", halo, halo), SUN_HALO[2])
    # polar angle around the sun (basis around D1; S stays within 3 deg of it)
    v = g.vmath("SUBTRACT", D, g.scale(S, c))
    phi = g.math("ARCTAN2", g.vmath("DOT_PRODUCT", v, tuple(e1)), g.vmath("DOT_PRODUCT", v, tuple(e2)))
    sa = g.math("FRACT", g.math("ADD", g.math("MULTIPLY", phi, SEGMENTS / (2 * math.pi)), 0.5))
    da = g.math("MINIMUM", sa, g.math("SUBTRACT", 1.0, sa))        # 0 on a spoke .. 0.5 mid-segment
    arc = g.math("MULTIPLY", g.math("MULTIPLY", da, 2 * math.pi / SEGMENTS), u)   # arc distance, disc radii
    # sized to survive the 24 mm f/4 lens blur on the far set (~0.8 % of frame width): broad pale membranes
    spoke = g.maprange(arc, SPOKE_W, 0.0, interp="SMOOTHSTEP")
    spoke = g.math("MULTIPLY", spoke, g.math("MULTIPLY", g.maprange(u, 0.08, 0.20, interp="SMOOTHSTEP"),
                                             g.maprange(u, 0.86, 0.78, interp="SMOOTHSTEP")))
    pith = g.math("MULTIPLY", g.maprange(u, 0.78, 0.84, interp="SMOOTHSTEP"),
                  g.maprange(u, 0.97, 0.91, interp="SMOOTHSTEP"))
    centre_pith = g.maprange(u, 0.14, 0.04, interp="SMOOTHSTEP")  # the pale core where membranes meet
    pith = g.math("MAXIMUM", pith, g.math("MULTIPLY", centre_pith, 0.7))
    struct = g.math("MAXIMUM", spoke, pith)
    # vesicles: juice sacs elongated along the radius (polar coords), inside the segments only
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "3D"; vo.feature = "F1"
    vo.inputs["Scale"].default_value = VES_SCALE                  # isotropic cells on the sky direction (no seam)
    nt.links.new(D, vo.inputs["Vector"])
    ves = g.math("SUBTRACT", g.math("MINIMUM", vo.outputs["Distance"], 1.0), 0.45)
    lum = g.math("ADD", 1.0, g.math("MULTIPLY", spoke, -CITRUS[0]))
    lum = g.math("ADD", lum, g.math("MULTIPLY", pith, -CITRUS[1]))
    lum = g.math("ADD", lum, g.math("MULTIPLY", g.math("MULTIPLY", ves, g.math("SUBTRACT", 1.0, struct)),
                                    -2.0 * CITRUS[2]))
    limb = g.maprange(u, 0.0, 1.0, 1.0, 0.78, "SMOOTHSTEP")     # limb darkening: a glowing orb, not a flat disc
    disc = g.math("MULTIPLY", g.math("MULTIPLY", g.math("MULTIPLY", core, lum), limb), CORE_K)
    # chroma: membranes / pith a paler cream, the juice segments a touch more saturated (backlit slice)
    tint = g.vmath("ADD", SEG_TINT, g.scale(tuple(Vector(PITH_TINT) - Vector(SEG_TINT)), struct))
    sun_col = g.vmath("ADD", g.scale(tint, disc), g.scale((1.0, 1.0, 1.0), halo))
    sun_col = g.scale(g.vmath("MULTIPLY", sun_col, SUN_W), glow)
    # horizon haze band, peach-lifted on the ring bearing
    h = Vector((D1.x, D1.y, 0)).normalized()
    add = g.vmath("ADD", _haze_band(g, D, h), sun_col)
    # glossy-only extra: the sea mirrors a slightly stronger, wider sun -> a soft light path; flares on the burst
    lp = nt.nodes.new("ShaderNodeLightPath")
    wide = g.maprange(g.vmath("DOT_PRODUCT", D, S), 0.96, 1.0, interp="SMOOTHSTEP")
    pathk = g.math("MULTIPLY", g.math("MULTIPLY", wide, lp.outputs["Is Glossy Ray"]), g.math("MULTIPLY", flare, glow))
    add = g.vmath("ADD", add, g.scale(SUN_PATH, pathk))
    # calm box over the BREAK THROUGH claim, active only CALM_ON[0]..CALM_ON[1]
    calm = window_calm(g, *CALM_BOX, 0.0)
    on = g.value("BG5_CalmOn", ((CALM_ON[0] - 1, 0.0), (CALM_ON[0], 1.0), (CALM_ON[1], 0.0)), "CONSTANT")
    k = g.math("ADD", 1.0, g.math("MULTIPLY", on, g.math("SUBTRACT", calm, 1.0)))   # mix(1, calm, on)
    new = g.vmath("ADD", src, g.scale(add, k))
    nt.links.new(new, bg.inputs["Color"])
    return bg


# ------------------------------------------------------------------ entry
def apply(ctx, shot):
    sc = ctx.sc
    keep_f = sc.frame_current
    centre, rz, side, cam_p = solve_layout(sc, ctx.cam)
    coll = _coll("BG5")
    build_ring(coll, mat_stone(), centre, rz)
    sea_coll = _coll("BG5_Sea")
    build_far_sea(sea_coll, mat_far_sea(sc, Vector((centre.x - cam_p.x, centre.y - cam_p.y, 0)).normalized()))
    sun_lamp(coll, rz, side)
    fill_lamp(coll, centre, cam_p)
    world_hook(sc, centre, cam_p)
    sc.frame_set(keep_f)
