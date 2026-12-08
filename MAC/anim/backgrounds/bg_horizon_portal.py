"""MAC ATELIER, shot 9: travertine gateways on the orange sea, with a low sun glowing through the arch.

"Break the Barrier", staged literally but calmly. Far out on the calm back sea stand three colossal
honed-travertine gateways, sunk 0.6 m in the liquid, in the right third of frame, as a staggered row:
Gate1 (9.4 m) carries the low peach sun in its opening; Gate2 (11.6 m) steps out to its left, half
behind Gate1's left pier; Gate3 (15 m, farthest, smallest) peeks out on the right at the frame edge.
Each step back is hazier (~0.43 / 0.62 / 0.82). While the can surfs, the wave face hides all of it;
when the can bursts through the lip (s09.LAUNCH_F) and the camera rises, the gates and the sun in the
arch are revealed (first visible ~f1060 at the right edge, fully by f1100).

  - SET_BG_horizon_portal_Gate1..3 : one 2D-curve gateway mesh (2.2 w x 3.4 h x 0.45 m, round-headed
                                     opening 1.2 m, spring 2.1, crown 2.7, 5.5 cm bevel), linked duplicates,
                                     scale 1 / 0.85 / 0.72, each turned 14-26 deg off its sight line.
  - MAT_BG_HP_Stone                : smooth warm travertine (0.66,0.50,0.38), soft strata only, roughness
                                     0.70-0.80, darker glossy wet band at the waterline, aerial haze (ray
                                     length; camera/glossy/transmission) like s09.mat_wave, shader fill +
                                     peach sea bounce, never sampled (no noise).
  - LGT_BG5_Sun                    : sun lamp swung 45 deg right of S, receiver-linked to BG5 only: a thin
                                     warm rim on each arch's left reveal and right pier flank.
  - World hook (no geometry)       : horizon haze band + low sun glow on the camera/glossy Background,
                                     added to (wrapping) the s01.world_glow / s08.warm_edge ramp colour,
                                     a glossy-only wider sun (soft light path on the sea), and a
                                     screen-space window_calm over the BREAK THROUGH claim box.
Measured at 640x360 16 spp (f1150): Gate1 face sRGB (126,98,77), rim +12-24 %, sun in the arch <= 210,
can luminance change <= 0.21 %, BREAK THROUGH zone std-dev ratio <= 1.012 (f1040-1196).
The studio rig, the S9 wave lights, the sea and the hidden floor are untouched.
"""
import math

import bpy
from mathutils import Vector

from shots import s09

SHOTS = [9]
P = "SET_BG_horizon_portal_"
SHIMMER = False                                  # caustic shimmer band (Cold Matter graft): off by default

# gateway (metres, curve space: x across, y up): tall monolithic portal, taller than wide
GW, GH, GD = 2.2, 3.4, 0.45                      # width, height, depth
OW, SPRING = 1.2, 2.1                            # opening width, spring line (crown = SPRING + OW/2 = 2.7)
SINK = 0.60                                      # base below the sea (z 0): the gates stand IN the liquid
CAM_XY = (0.44, -0.99)                           # late S9 camera (f1100-1199 barely moves in xy)
# Staggered row, placed by bearing / distance from the late camera. Gate1 carries the sun in its
# opening; Gate2 steps out to the LEFT of it (nearer the horizon centre, half hidden behind Gate1's
# left pier), Gate3 to the RIGHT (farthest, smallest, its left half behind Gate1's right pier), so all
# three silhouettes read and every step back is hazier. Yaw = -bearing - TURN: each gate is turned
# TURN deg off its sight line so its left reveal and right pier flank catch the sun lamp (rim).
GATES = [  # name, bearing deg, distance m, scale, turn deg
    ("Gate1", -24.9, 9.4, 1.00, 20.0),
    ("Gate2", -34.0, 11.6, 0.85, 14.0),
    ("Gate3", -17.5, 15.0, 0.72, 26.0),
]
BEVEL = 0.055
STONE = (0.66, 0.50, 0.38)                       # warm honed travertine
STRATA = (0.35, 0.97, 1.02)                      # period m, MapRange to
ROUGH = (0.70, 0.80)                             # soft roughness variation
WET = (0.12, 0.80, 0.40)                         # band height above the waterline, albedo mult, roughness
HAZE_COL = (0.31, 0.19, 0.135)                   # s09 sea haze (0.30,0.19,0.145), a touch more peach
HAZE_RANGE = (3.0, 16.0, 0.85)                   # ray length from -> to, max haze
LIFT = 0.065                                     # sky/sea fill the backlit faces would get (Base * LIFT)
BOUNCE = (0.05, 0.031, 0.021)                    # peach sea glow on the lower stone (fades over 0.6 m)

# world hook
S_DIR = Vector((-0.42, 0.906, 0.05)).normalized()      # bearing -24.9 deg, elevation 2.9 deg
HAZE_W = (0.09, 0.05, 0.03)                      # horizon band colour (linear)
HAZE_ELEV = (0.02, 0.06)                         # centre, width (in D.z)
SUN_W = (0.31, 0.176, 0.105)
SUN_DOT = (0.985, 1.0)                           # cos range of the soft glow (~10 deg radius)
SUN_PATH = (0.10, 0.055, 0.03)                   # extra glossy-only sun: the light path on the sea
# Sun lamp: the low sun is exactly behind Gate1 from the camera, so a lamp on S lights no face the
# camera sees. It is swung LAMP_AZ deg to the right of S (and LAMP_EL up), so it rakes the left reveal
# of each opening and the right pier flank: a thin warm rim, the fronts stay backlit.
SUN_LAMP = (2.6, 2.0, (1.0, 0.84, 0.68))         # strength, angle deg, colour
LAMP_AZ, LAMP_EL = 45.0, 6.0
CALM_BOX = (0.0, 0.55, 0.50, 1.0, 0.15)          # x0, x1, y0, y1, soft (window coords)
CALM_ON = (1000, 1126)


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


def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _set_interp(id_data, interp):
    import lib
    ad = id_data.animation_data
    if ad and ad.action:
        for fc in lib._fcurves(ad.action):
            for kp in fc.keyframe_points:
                kp.interpolation = interp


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


# ------------------------------------------------------------------ material
def mat_stone(name="MAT_BG_HP_Stone"):
    """Smooth monolithic travertine: soft strata only, roughness drift, wet band, aerial haze."""
    m = bpy.data.materials.new(name)
    if m.node_tree is None:
        m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; g = _G(nt); L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Specular IOR Level"].default_value = 0.30
    tc = N.new("ShaderNodeTexCoord")
    xyz = g.sep(tc.outputs["Object"])                     # object X across, Y up, Z through the depth
    wz = g.sep(N.new("ShaderNodeNewGeometry").outputs["Position"])["Z"]   # world height (sea at 0)
    # travertine strata: soft horizontal bands warped by low noise
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.2; nz.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    warp = g.math("MULTIPLY", g.math("SUBTRACT", nz.outputs["Fac"], 0.5), 0.30)
    band = g.math("SINE", g.math("MULTIPLY", g.math("ADD", xyz["Y"], warp), 2 * math.pi / STRATA[0]))
    strata = g.maprange(band, -1.0, 1.0, STRATA[1], STRATA[2])
    # wet band: darker, glossier stone just above the waterline
    wet = g.maprange(wz, WET[0], 0.0, 0.0, 1.0, "SMOOTHSTEP")
    alb = g.math("ADD", strata, g.math("MULTIPLY", wet, WET[1] - 1.0))
    base = g.scale(STONE, alb)
    L(base, b.inputs["Base Color"])
    nr = N.new("ShaderNodeTexNoise"); nr.inputs["Scale"].default_value = 1.3; nr.inputs["Detail"].default_value = 2.0
    L(tc.outputs["Object"], nr.inputs["Vector"])
    rough = g.maprange(nr.outputs["Fac"], 0.35, 0.65, ROUGH[0], ROUGH[1])
    rough = g.math("ADD", rough, g.math("MULTIPLY", wet, WET[2] - ROUGH[0]))
    L(rough, b.inputs["Roughness"])
    # fill + peach sea bounce near the waterline (world z)
    bounce = g.math("MINIMUM", g.math("EXPONENT", g.math("MULTIPLY", wz, -1.0 / 0.6)), 1.0)
    L(g.vmath("ADD", g.scale(base, LIFT), g.scale(BOUNCE, bounce)), b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.0
    # aerial haze (camera, glossy and transmission rays), like s09.mat_wave
    lp = N.new("ShaderNodeLightPath")
    hz = g.maprange(lp.outputs["Ray Length"], HAZE_RANGE[0], HAZE_RANGE[1], 0.0, HAZE_RANGE[2], "SMOOTHSTEP")
    cg = g.math("MAXIMUM", lp.outputs["Is Camera Ray"], lp.outputs["Is Glossy Ray"])
    cg = g.math("MAXIMUM", cg, lp.outputs["Is Transmission Ray"])   # seen through the wave: hazed too
    fac = g.math("MULTIPLY", hz, cg)
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*HAZE_COL, 1)
    em.inputs["Strength"].default_value = 1.0
    mx = N.new("ShaderNodeMixShader")
    L(fac, mx.inputs[0]); L(b.outputs[0], mx.inputs[1]); L(em.outputs[0], mx.inputs[2])
    L(mx.outputs[0], N["Material Output"].inputs["Surface"])
    if hasattr(m, "emission_sampling"):
        m.emission_sampling = "NONE"              # haze is seen, never sampled as a light
    else:
        m.cycles.emission_sampling = "NONE"
    return m


# ------------------------------------------------------------------ geometry
def gate_mesh():
    """Single concave outline (piers + round-headed opening reaching the base), extruded +/-GD/2."""
    cu = bpy.data.curves.new(P + "GateCurve", "CURVE")
    cu.dimensions = "2D"; cu.fill_mode = "BOTH"; cu.extrude = GD / 2 - BEVEL; cu.resolution_u = 12
    cu.bevel_depth = BEVEL; cu.bevel_resolution = 2           # softened arrises catch the rim light
    r = OW / 2
    pts = [(-GW / 2, 0.0), (-r, 0.0), (-r, SPRING)]
    for i in range(1, 28):
        a = math.pi - math.pi * i / 28            # left spring -> crown -> right spring
        pts.append((r * math.cos(a), SPRING + r * math.sin(a)))
    pts += [(r, SPRING), (r, 0.0), (GW / 2, 0.0), (GW / 2, GH), (-GW / 2, GH)]
    sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
    for p, (x, y) in zip(sp.points, pts):
        p.co = (x, y, 0.0, 1.0)
    sp.use_cyclic_u = True
    tmp = bpy.data.objects.new(P + "GateTmp", cu)
    bpy.context.scene.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    me.name = P + "GateMesh"
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    return me


def gate_xy(bearing, dist):
    b = math.radians(bearing)
    return CAM_XY[0] + dist * math.sin(b), CAM_XY[1] + dist * math.cos(b)


def build_gates(coll, mat):
    me = gate_mesh()
    me.materials.append(mat)
    for p in me.polygons:
        p.use_smooth = False
    out = []
    for name, bearing, dist, s, turn in GATES:
        o = bpy.data.objects.new(P + name, me)      # linked duplicates share the mesh
        coll.objects.link(o)
        x, y = gate_xy(bearing, dist)
        o.location = (x, y, -SINK)
        o.rotation_euler = (math.pi / 2, 0.0, math.radians(-bearing - turn))
        o.scale = (s, s, s)
        out.append(o)
    return out


def lamp_dir():
    """Direction the sun lamp light comes FROM: S swung LAMP_AZ to the right, raised LAMP_EL."""
    az = math.atan2(S_DIR.x, S_DIR.y) + math.radians(LAMP_AZ)
    el = math.radians(LAMP_EL)
    return Vector((math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)))


def sun_lamp(coll):
    st, ang, col = SUN_LAMP
    ld = bpy.data.lights.new("LGT_BG5_Sun", "SUN")
    ld.energy = st; ld.angle = math.radians(ang); ld.color = col
    o = bpy.data.objects.new("LGT_BG5_Sun", ld); coll.objects.link(o)
    o.rotation_euler = (-lamp_dir()).to_track_quat("-Z", "Y").to_euler()   # light travels from the sun side
    o.visible_camera = False; o.visible_glossy = False
    o.light_linking.receiver_collection = coll
    return o


# ------------------------------------------------------------------ world hook
def world_hook(sc):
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
    elev = g.sep(D)["Z"]
    t = g.math("DIVIDE", g.math("SUBTRACT", elev, HAZE_ELEV[0]), HAZE_ELEV[1])
    band = g.math("EXPONENT", g.math("MULTIPLY", g.math("MULTIPLY", t, t), -1.0))
    sun = g.math("POWER", g.maprange(g.vmath("DOT_PRODUCT", D, tuple(S_DIR)), SUN_DOT[0], SUN_DOT[1],
                                     interp="SMOOTHSTEP"), 2.0)
    add = g.vmath("ADD", g.scale(HAZE_W, band), g.scale(SUN_W, sun))
    # glossy-only extra: the sea mirrors a slightly stronger, wider sun -> a soft light path to the can
    lp = nt.nodes.new("ShaderNodeLightPath")
    wide = g.maprange(g.vmath("DOT_PRODUCT", D, tuple(S_DIR)), 0.96, 1.0, interp="SMOOTHSTEP")
    add = g.vmath("ADD", add, g.scale(SUN_PATH, g.math("MULTIPLY", wide, lp.outputs["Is Glossy Ray"])))
    if SHIMMER:
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60.0
        nt.links.new(D, nz.inputs["Vector"])
        add = g.vmath("ADD", add, g.scale((0.03, 0.018, 0.01), g.math("MULTIPLY", band, nz.outputs["Fac"])))
    # calm box over the BREAK THROUGH claim, active only CALM_ON[0]..CALM_ON[1]
    calm = window_calm(g, *CALM_BOX, 0.0)
    on = nt.nodes.new("ShaderNodeValue"); on.name = "BG5_CalmOn"
    for f, v in ((CALM_ON[0] - 1, 0.0), (CALM_ON[0], 1.0), (CALM_ON[1], 0.0)):
        on.outputs[0].default_value = v
        on.outputs[0].keyframe_insert("default_value", frame=f)
    _set_interp(nt, "CONSTANT")
    k = g.math("ADD", 1.0, g.math("MULTIPLY", on.outputs[0], g.math("SUBTRACT", calm, 1.0)))   # mix(1, calm, on)
    new = g.vmath("ADD", src, g.scale(add, k))
    nt.links.new(new, bg.inputs["Color"])
    return bg


# ------------------------------------------------------------------ entry
def apply(ctx, shot):
    sc = ctx.sc
    keep_f = sc.frame_current
    coll = _coll("BG5")
    build_gates(coll, mat_stone())
    sun_lamp(coll)
    world_hook(sc)
    _ = s09.LAUNCH_F                                # reveal timing reference (gates hidden by the face before)
    sc.frame_set(keep_f)
