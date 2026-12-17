"""Shot 8 (f810-990, 0:27-0:33) "Beat cuts".

Five beat-synced mini-shots in one range (128 BPM, drop at f361 -> beat k at 361 + k*14.0625;
cuts every 2 beats on the nearest frame: 811, 839, 867, 895, 924; the drip gets the long tail):

  A  810-839  LOGO MACRO     100 mm f/16, whip-in from camera-right, slow rise over the "MAC" letters
  B  839-867  RIM / LID      100 mm f/8, high 3/4 view across the open lid + tab, can on the right
                             (clean upper-left taupe for MG [CLAIM 1] at 0:28 = f840)
  C  867-895  LIQUID WAVE    100 mm f/16, 72-deg shutter, lens at liquid level: an orange wave rolls
                             past the can's base, slaps it on beat 881 (splash + droplets), ripple rings
  D  895-924  SHOCKWAVE RING 70 mm f/8: the can jolts, refractive rings + floor ring burst out on 895 and 909
  E  924-990  DRIP           100 mm f/11 -> f/8, can hovering 3 cm above the floor: a bead slides down the
                             label, hangs on the bottom chime, lets go on beat 952, falls in slow-mo
                             (~13x) and splats on the floor at ~f981 (one frame after the beat-980 floor
                             swatch switch); whip on beat 980 -> cut to shot 9 (which whips in from above).
                             (clean left side for MG [CLAIM 2] at 0:31 = f930)

Phase 3 (fix item 17, "near-blank frames / too much blur"): every mini-shot keeps a clear subject.
  - lenses stopped down (FSTOP: A f/16, B f/8, C f/16, D f/8, E f/11 -> f/8 when pulled back): the
    macro DOF was ~1-2 mm deep, so most of the label was out of focus;
  - whips shortened to 3 frames with ~1/3-frame aim travel (WHIP_*): the can stays in frame, smeared;
  - E no longer chases the falling drop onto an empty floor: the can hovers lower (E_HOVER) and on
    the detach beat a motion-control pull-back (0.26 -> 0.82 m, 100 mm) + crane-up (22 deg) frames
    the lower can with the whole "MAC", the falling drop (~14 px at 480 wide) and its floor contact
    at ~3/4 frame height together; the whip on 980 is a small crane-up orbit + tilt-down, so the can
    stays in frame up to the cut. The falling drop uses the bead shader (no material pop at detach).
  Round 2 (critic): C gets a 72-deg shutter (the 180-deg shutter blended the half-frame wave flipbook
  into an orange smear); the bead/drop rim is softer and uneven (uneven_bead_rim); the splat's
  satellite droplets use the bead shader (the IOR transmission ones vanished at 8 spp; at 480 wide
  they are still only specks -- the impact reads as the drop flattening into a splat).

Cuts: every animated channel is baked with keys on every frame AND half frame, LINEAR inside a
mini-shot and CONSTANT on the last key before a cut, and the render uses motion_blur_position
= START (shutter samples [f, f+0.5]) -> each cut is instant, whips get real motion blur and no
frame ever blurs across a cut.

Helpers re-used by shot 9 live here: bake(), ballistic_drops(), animated_mesh(), mat_juice().
"""
import math
import random

import bmesh
import bpy
import numpy as np
from mathutils import Euler, Matrix, Vector

import lib
from shots import s01, s04

SHOT = dict(id=8)

BEAT = 30 * 60 / 128.0                                  # 14.0625 frames
CUT_A, CUT_B, CUT_C, CUT_D, CUT_E = 810, 839, 867, 895, 924
SLAP_F = 881                                            # beat 37: wave slaps the can
RING2_F = 909                                           # beat 39: second ring
DETACH_F = 952                                          # beat 42: drip lets go
WHIP_F = 980                                            # beat 44: whip-out
CAN_ROT_Z = -0.14
# phase 3 (fix item 17: every mini-shot readable): stopped-down lenses (was f/8, 4, 6.3, 5.6, 4.5)
# and short whips that never empty the frame (was 0.11 / 0.20 / 0.21 / 0.50 / 0.40 m of aim travel)
FSTOP = (16.0, 8.0, 16.0, 8.0, 11.0, 8.0)                # A, B, C, D, E (macro), E (pulled back)
# phase 4 (items 24 / 25): real-lens stops f/8-f/11 on every set-up (subject sharp: the soft look was mostly the
# cold-can frost haze, now hidden as in shots 6/7), D on a real 100 mm (was 70 mm, distance scaled -> same
# framing), and the f980 beat becomes a real CUT to set-up G (high-angle 100 mm look-down over the brushed-metal
# floor disc + the splat, then the whip-tilt into shot 9): the floor swatch switch now lands on a cut.
# A stays f/16: at 0.24 m on 100 mm, f/11 holds ~3.6 mm of depth and the curving label left of the logo goes soft
FSTOP = (16.0, 11.0, 11.0, 11.0, 16.0, 8.0, 11.0)        # A, B, C, D, E (macro), E (pulled back), G
# phase 4 refix: E macro f/11 -> f/16 (0.26 m on 100 mm: ~6.5 mm total depth, bead + label under it both sharp)
E_LOCK = 940                                             # E macro: the camera tracks the sliding bead until here,
E_ZL = 0.010                                             # then holds still (aim E_ZL) through the hang until the
                                                         # pull-back: no camera move under the 180-deg shutter at
                                                         # f940-950 (the old eased 22 mm descent smeared the label)
D_LENS = 100.0                                           # D: was 70 mm (orbit distance x D_LENS / 70)
G_EL, G_DIST0, G_DIST1, G_AZ_OFF = 50.0, 0.74, 0.70, 6.0  # G: elevation (deg), push-in (m), azimuth offset vs E
WHIP_G = 0.050                                           # G: accelerating tilt-down over its last frames (m)
WHIP_A, WHIP_B, WHIP_C, WHIP_D, WHIP_E = 0.030, 0.035, 0.06, 0.09, 0.040
E_PULL0, E_PULL1 = DETACH_F - 2, 971                    # E pull-back window (settles ~10 f before the hit,
                                                         # so the last part of the fall reads in a still frame)
E_DIST0, E_DIST1 = 0.26, 0.82                            # camera distance macro -> wide
E_LENS1 = 100.0                                          # lens at the wide end (100 mm throughout: no zoom)
E_HOVER = 0.030                                          # can hover height in E (was 0.105, then 0.062): low
                                                         # enough that one 100 mm frame holds "MAC" AND the
                                                         # floor hit at ~3/4 frame height (~14 px drop @480)
E_WHIP_EL = 4.0                                          # extra elevation on the whip-out (deg)
C_FOCUS_FWD = 0.025                                      # C: focus offset toward the lens (m)
E_Z0, E_Z1 = 0.028, 0.006                                # E macro aim height above the can base: slide -> hang
                                                         # (phase 4 refix: the hang aim is E_ZL, E_Z1 kept for reference)
E_FALL_FR = 29.0                                         # detach -> floor hit (frames): lands at ~f981, one
                                                         # frame AFTER the bg's floor-swatch switch on beat 980
E_WIDE_Z, E_EL1 = 0.044, 22.0                            # wide framing: aim height, elevation (deg)
C_SHUTTER = 0.2                                          # C: shutter (frames) for the wave mini-shot only
BEAD_EDGE = dict(edge_amt=0.5, edge_col=(0.24, 0.20, 0.18), gloss=0.25)   # bead / drop shader (softer rim)
LOGO_AZ = -6.0                                          # world azimuth that looks straight at the logo


# =================================================================== generic helpers
def smooth(a, b, x):
    t = min(1.0, max(0.0, (x - a) / (b - a)))
    return t * t * (3 - 2 * t)


def seg_of(f, cuts):
    """Index of the mini-shot containing (sub)frame f."""
    k = 0
    for i, c in enumerate(cuts):
        if f >= c:
            k = i
    return k


def bake(owner, path, fn, s, e, cuts=(), step=0.5):
    """Key owner.<path> = fn(f) on every `step` from s to e (inclusive). LINEAR everywhere,
    CONSTANT on the last key before each cut frame (instant cut, motion blur stays inside a shot)."""
    f = float(s)
    while f <= e + 1e-6:
        v = fn(f)
        if "." in path:
            sub, attr = path.rsplit(".", 1)
            setattr(owner.path_resolve(sub), attr, v)
        else:
            setattr(owner, path, v)
        owner.keyframe_insert(path, frame=f)
        f += step
    ad = owner.animation_data
    hold = {round(c - step, 3) for c in cuts}
    for fc in lib._fcurves(ad.action):
        if fc.data_path != path:
            continue
        for kp in fc.keyframe_points:
            kp.interpolation = "CONSTANT" if round(kp.co.x, 3) in hold else "LINEAR"


def orbit(target, az_deg, el_deg, dist):
    a, el = math.radians(az_deg), math.radians(el_deg)
    return Vector(target) + dist * Vector((math.cos(el) * math.sin(a), -math.cos(el) * math.cos(a), math.sin(el)))


def right_of(az_deg):
    a = math.radians(az_deg)
    return Vector((math.cos(a), math.sin(a), 0.0))


def new_obj(name, me):
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    return o


def visible_in(obj, start, end):
    """Render only in [start, end) (works with child objects too)."""
    lib.show_between(obj, start, end)


# =================================================================== materials
def warm_edge(edge=(0.15, 0.105, 0.085)):
    """Shot-local: lift the dark outer colour of the screen-space taupe world gradient to a warm
    mid taupe. Floor/liquid reflections look up directions outside the frame (window coords > 1)
    and fell to the near-grey-black edge colour; client: 'remove the dark colour'."""
    nt = bpy.context.scene.world.node_tree
    for n in nt.nodes:
        if n.bl_idname == "ShaderNodeValToRGB":
            n.color_ramp.elements[0].color = (*edge, 1)


def mat_juice(name="MAT_S8_Juice", density=9.0, emit=0.25, color=(1.0, 0.50, 0.14), tint=(1.0, 0.66, 0.36),
              emit_col=(1.0, 0.36, 0.06)):
    """Bright citrus drink for big surfaces (light look): orange-tinted clear transmission,
    light amber absorption (never cola-brown), faint backlit-scatter glow."""
    m, b = lib._principled(name)
    nt = m.node_tree
    b.inputs["Base Color"].default_value = (*tint, 1)
    b.inputs["Roughness"].default_value = 0.025
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.34
    b.inputs["Emission Color"].default_value = (*emit_col, 1)
    b.inputs["Emission Strength"].default_value = emit
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (*color, 1); va.inputs["Density"].default_value = density
    nt.links.new(va.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    return m


def mat_ring(name, fade_keys, ior=1.10, edge=0.9, tint=(1.0, 0.86, 0.74)):
    """Shockwave ring: clear refraction + a soft warm fresnel edge; overall fade by keys."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.0; b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = ior
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.3
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*tint, 1)
    em.inputs["Strength"].default_value = edge
    tr0 = N.new("ShaderNodeBsdfTransparent")
    me = N.new("ShaderNodeMixShader"); L(lw.outputs["Facing"], me.inputs[0])
    L(tr0.outputs[0], me.inputs[1]); L(em.outputs[0], me.inputs[2])
    add = N.new("ShaderNodeAddShader"); L(b.outputs[0], add.inputs[0]); L(me.outputs[0], add.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader")
    for f, v in fade_keys:
        s01.key_socket(mx.inputs[0], f, v)
    L(tr.outputs[0], mx.inputs[1]); L(add.outputs[0], mx.inputs[2])
    L(mx.outputs[0], N["Material Output"].inputs["Surface"])
    return m


# =================================================================== animated mesh (shape-key flipbook)
def animated_mesh(name, faces, frames, fn, mat=None, smooth_shade=True):
    """Mesh whose vertices follow fn(frame) -> (N,3) array. One relative shape key per sample
    frame, triangle-weighted -> linear interpolation between samples (sub-frame safe for motion blur)."""
    V0 = fn(frames[0])
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V0], [], faces)
    if smooth_shade:
        me.shade_smooth()
    o = new_obj(name, me)
    if mat:
        lib.link(o, mat)
    o.shape_key_add(name="Basis", from_mix=False)
    keys = []
    for i, f in enumerate(frames):
        kb = o.shape_key_add(name=f"F{f:07.1f}", from_mix=False)
        V = np.asarray(fn(f), dtype=np.float32)
        kb.data.foreach_set("co", V.ravel())
        kb.slider_min = 0.0; kb.slider_max = 1.0
        keys.append(kb)
    for i, kb in enumerate(keys):
        pts = []
        if i > 0:
            pts.append((frames[i - 1], 0.0))
        pts.append((frames[i], 1.0))
        if i < len(keys) - 1:
            pts.append((frames[i + 1], 0.0))
        for f, v in pts:
            kb.value = v; kb.keyframe_insert("value", frame=f)
    ad = me.shape_keys.animation_data
    for fc in lib._fcurves(ad.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.extrapolation = "CONSTANT"
    return o


def grid_faces(nu, nv):
    F = []
    for j in range(nv - 1):
        for i in range(nu - 1):
            a = j * nu + i
            F.append((a, a + 1, a + nu + 1, a + nu))
    return F


# =================================================================== ballistic droplets (geometry nodes)
def _attr(me, name, dtype, data):
    a = me.attributes.new(name, dtype, "POINT")
    key = "vector" if dtype == "FLOAT_VECTOR" else "value"
    a.data.foreach_set(key, np.asarray(data, dtype=np.float32).ravel())


def ballistic_drops(name, drops, mat, gravity=-0.00022, stretch=1.6, subdiv=2, drag=0.0):
    """drops: list of dict(p=(x,y,z), v=(vx,vy,vz) [m/frame], t0=frame, life=frames, r=radius).
    Positions are evaluated analytically in geometry nodes from the scene frame:
        p(t) = p0 + v*dt + 0.5*g*dt^2   (dt = frame - t0, alive for 0 <= dt <= life)
    Drops are stretched along their velocity; dead drops have scale 0 (constant topology ->
    Cycles deformation motion blur works)."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(d["p"]) for d in drops], [], [])
    _attr(me, "vel", "FLOAT_VECTOR", [d["v"] for d in drops])
    _attr(me, "t0", "FLOAT", [d["t0"] for d in drops])
    _attr(me, "life", "FLOAT", [d.get("life", 999.0) for d in drops])
    _attr(me, "rad", "FLOAT", [d["r"] for d in drops])
    o = new_obj(name, me)
    ng = bpy.data.node_groups.new(name + "_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links.new
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")

    def attr(nm, typ):
        n = N.new("GeometryNodeInputNamedAttribute"); n.data_type = typ; n.inputs["Name"].default_value = nm
        return n.outputs["Attribute"]

    def m(op, a, b=None, c=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b, c)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def vm(op, a, b=None, scale=None):
        n = N.new("ShaderNodeVectorMath"); n.operation = op
        if a is not None:
            if isinstance(a, tuple):
                n.inputs[0].default_value = a
            else:
                L(a, n.inputs[0])
        if b is not None:
            if isinstance(b, tuple):
                n.inputs[1].default_value = b
            else:
                L(b, n.inputs[1])
        if scale is not None:
            if isinstance(scale, (int, float)):
                n.inputs["Scale"].default_value = scale
            else:
                L(scale, n.inputs["Scale"])
        return n.outputs["Vector"] if op != "LENGTH" else n.outputs["Value"]

    tm = N.new("GeometryNodeInputSceneTime")
    dt = m("SUBTRACT", tm.outputs["Frame"], attr("t0", "FLOAT"))
    alive_a = m("GREATER_THAN", dt, -0.001)
    alive_b = m("LESS_THAN", dt, attr("life", "FLOAT"))
    alive = m("MULTIPLY", alive_a, alive_b)
    dtc = m("MAXIMUM", dt, 0.0)
    vel = attr("vel", "FLOAT_VECTOR")
    if drag > 0.0:
        # exponential drag on horizontal + vertical: x = v*(1-exp(-k dt))/k
        k = drag
        fac = m("DIVIDE", m("SUBTRACT", 1.0, m("EXPONENT", m("MULTIPLY", dtc, -k))), k)
        disp_v = vm("SCALE", vel, scale=fac)
    else:
        disp_v = vm("SCALE", vel, scale=dtc)
    g2 = m("MULTIPLY", m("MULTIPLY", dtc, dtc), 0.5 * gravity)
    gvec = N.new("ShaderNodeCombineXYZ"); L(g2, gvec.inputs["Z"])
    disp = vm("ADD", disp_v, gvec.outputs[0])
    sp = N.new("GeometryNodeSetPosition")
    L(gi.outputs[0], sp.inputs["Geometry"]); L(disp, sp.inputs["Offset"])
    # current velocity -> orientation + stretch
    gz = N.new("ShaderNodeCombineXYZ"); L(m("MULTIPLY", dtc, gravity), gz.inputs["Z"])
    if drag > 0.0:
        vnow = vm("ADD", vm("SCALE", vel, scale=m("EXPONENT", m("MULTIPLY", dtc, -drag))), gz.outputs[0])
    else:
        vnow = vm("ADD", vel, gz.outputs[0])
    spd = vm("LENGTH", vnow)
    rad = attr("rad", "FLOAT")
    st = m("MINIMUM", m("ADD", 1.0, m("DIVIDE", m("MULTIPLY", spd, stretch), m("MAXIMUM", rad, 1e-5))), 3.5)
    rs = m("MULTIPLY", rad, alive)
    sx = m("DIVIDE", rs, m("POWER", st, 0.5))
    scl = N.new("ShaderNodeCombineXYZ")
    L(sx, scl.inputs["X"]); L(sx, scl.inputs["Y"]); L(m("MULTIPLY", rs, st), scl.inputs["Z"])
    al = N.new("FunctionNodeAlignRotationToVector"); al.axis = "Z"
    L(vnow, al.inputs["Vector"])
    ico = N.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 1.0
    ico.inputs["Subdivisions"].default_value = subdiv
    iop = N.new("GeometryNodeInstanceOnPoints")
    L(sp.outputs[0], iop.inputs["Points"]); L(ico.outputs["Mesh"], iop.inputs["Instance"])
    L(al.outputs["Rotation"], iop.inputs["Rotation"]); L(scl.outputs[0], iop.inputs["Scale"])
    ri = N.new("GeometryNodeRealizeInstances"); L(iop.outputs[0], ri.inputs[0])
    ss = N.new("GeometryNodeSetShadeSmooth"); L(ri.outputs[0], ss.inputs["Geometry"])
    sm = N.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = mat
    L(ss.outputs[0], sm.inputs["Geometry"]); L(sm.outputs[0], go.inputs[0])
    md = o.modifiers.new("Drops", "NODES"); md.node_group = ng
    o.visible_shadow = False
    return o


def uneven_bead_rim(mat, lo=0.45, edge_lo=0.30):
    """Round 2 (s08 only; patches this shot's own copy of s01.mat_bead_fast): an even dark rim all
    round a drop reads as a drawn outline. Most of that ring came from the Fresnel mirror on the
    sphere's BACK faces (seen through the transparent front, they reflect the dim camera side of the
    set back at the lens). Back faces become plain transparent; the remaining rim is scaled by a
    world-normal Z gradient (a real drop refracts the darker floor into its upper half and the bright
    set into its lower half: darker at the top, thin and light at the bottom) and made thinner."""
    nt = mat.node_tree; N = nt.nodes; L = nt.links
    fa = next(n for n in N if n.type == "MATH" and n.operation == "ADD")     # Fresnel + gloss -> core mix
    geo0 = N.new("ShaderNodeNewGeometry")
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L.new(geo0.outputs["Backfacing"], inv.inputs[1])
    fm = N.new("ShaderNodeMath"); fm.operation = "MULTIPLY"
    L.new(fa.outputs[0], fm.inputs[0]); L.new(inv.outputs[0], fm.inputs[1])
    for lk in list(fa.outputs[0].links):
        if lk.to_node != fm:
            to = lk.to_socket; L.remove(lk); L.new(fm.outputs[0], to)
    ed = next(n for n in N if n.type == "MAP_RANGE")
    ed.inputs["From Min"].default_value = edge_lo
    geo = N.new("ShaderNodeNewGeometry")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(geo.outputs["Normal"], sep.inputs[0])
    gr = N.new("ShaderNodeMapRange"); gr.interpolation_type = "SMOOTHSTEP"
    gr.inputs["From Min"].default_value = -0.4; gr.inputs["From Max"].default_value = 0.7
    gr.inputs["To Min"].default_value = lo; gr.inputs["To Max"].default_value = 1.0
    L.new(sep.outputs["Z"], gr.inputs["Value"])
    mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"
    L.new(ed.outputs["Result"], mu.inputs[0]); L.new(gr.outputs["Result"], mu.inputs[1])
    for lk in list(ed.outputs["Result"].links):
        if lk.to_node != mu:
            to = lk.to_socket; L.remove(lk); L.new(mu.outputs[0], to)
    return mat


# =================================================================== set pieces
def liquid_pool(name, f0, f1, cam_az):
    """C: orange liquid around the can's base with a wave crest rolling across the frame
    (camera-right -> left), climbing the can on SLAP_F, ripple rings afterwards."""
    nu = nv = 181
    u = np.linspace(-1, 1, nu)
    warp = 0.16 * u + 1.04 * u ** 5                     # dense (~1.8 mm) at the can, 1.2 m out
    X, Y = np.meshgrid(warp, warp)
    X = X.ravel(); Y = Y.ravel()
    R = np.sqrt(X ** 2 + Y ** 2)
    d = right_of(cam_az)                                # travel direction: screen left -> right (into the can)
    dx, dy = d.x, d.y
    S = X * dx + Y * dy                                  # coordinate along travel
    Tt = -X * dy + Y * dx
    base = 0.014
    rnd = np.random.default_rng(3)
    ph = rnd.uniform(0, 6.28, 4)

    def fn(f):
        t = f - f0
        c = -0.17 + 0.0118 * t                           # crest position (passes the can at ~SLAP_F)
        sx = S - c
        front = np.exp(-(np.maximum(sx, 0) / 0.012) ** 2)    # steep front (leading)
        back = np.exp(-(np.minimum(sx, 0) / 0.050) ** 2)     # long back
        prof = np.where(sx > 0, front, back)
        amp = 0.026 * (0.75 + 0.25 * np.cos(Tt * 7 + ph[0])) * np.exp(-(Tt / 0.35) ** 2)
        amp = amp * np.exp(-(np.minimum(Tt + 0.035, 0.0) / 0.030) ** 2)   # Tt < 0 = toward the lens: calm
        z = base + amp * prof
        z += 0.0018 * np.sin(S * 70 - t * 0.55 + ph[1]) * np.exp(-np.abs(sx) / 0.15)   # chop
        z += 0.0008 * np.sin(Tt * 55 + S * 30 + t * 0.4 + ph[2])
        # climb up the can when the crest arrives + ripple rings after
        ts = f - SLAP_F
        climb = 0.012 * smooth(-4, 1, ts) * math.exp(-max(0.0, ts) / 5.0)
        z += climb * np.exp(-np.maximum(R - lib.CAN_R, 0) / 0.010)
        if ts > 0:
            rr = R - lib.CAN_R - 0.012 * ts
            z += 0.0035 * np.sin(rr * 260) * np.exp(-(rr / 0.018) ** 2) * math.exp(-ts / 18)
        z += 0.0007 * np.sin(R * 400 - t * 1.4) * np.exp(-(R - lib.CAN_R) / 0.01)
        return np.stack([X, Y, z], axis=1)

    frames = [f0 + 0.5 * i for i in range(int((f1 - f0) * 2) + 1)]
    o = animated_mesh(name, grid_faces(nu, nu), frames, fn, mat_juice("MAT_S8_Pool", density=14.0, emit=0.18, tint=(1.0, 0.60, 0.18), color=(1.0, 0.58, 0.15),
                                                                   emit_col=(1.0, 0.52, 0.08)))
    sol = o.modifiers.new("Depth", "SOLIDIFY"); sol.thickness = 0.03; sol.offset = -1.0
    o.visible_shadow = False
    return o


def ring_obj(name, minor, segs=160):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=minor, major_segments=segs, minor_segments=12)
    o = bpy.context.active_object; o.name = name; o.data.shade_smooth()
    return o


# =================================================================== build
def build(ctx):
    s, e, _ = lib.SHOT_TABLE[8]               # 810, 990
    sc = ctx.sc
    sc.render.motion_blur_position = "START"  # shutter [f, f+0.5]: never straddles a cut
    # phase 3 round 2: the C wave crest moves ~12 mm/frame and is a half-frame shape-key flipbook; a
    # 180-deg shutter blends two crest positions into a soft orange smear. C alone gets a 72-deg
    # shutter (CONSTANT keys on the cuts; lib.setup_render's static 0.5 is overridden by the fcurve).
    for f, v in ((s, 0.5), (CUT_C, C_SHUTTER), (CUT_D, 0.5)):
        sc.render.motion_blur_shutter = v
        sc.render.keyframe_insert("motion_blur_shutter", frame=f)
    lib.set_interp(sc, "CONSTANT", "render.motion_blur_shutter")
    cuts = [CUT_B, CUT_C, CUT_D, CUT_E]
    starts = [CUT_A, CUT_B, CUT_C, CUT_D, CUT_E]

    # continuity: the same opened, sweating can (cold, beaded)
    s04.cold_can(ctx, density=P4_S8["beads"])          # phase 4 refix: 0.6 -> 0.35 + clear water skin (without
    from shots import s06 as _s06                       # the frost haze the glass beads read as dark grime)
    _s06.p4_clear_beads(P4_S8["beads_clear"])
    s04.open_can(ctx)
    fr = bpy.data.objects.get("FX_FrostShell")         # phase 4 item 25: the frost haze was the main blur on
    if fr:                                              # the label (shots 6/7 already hide it); beads stay
        fr.hide_render = True
    # light look: widen + lift the screen-space taupe glow so no mini-shot falls to the dark edge
    # (same treatment as shots 2 and 10-13)
    s01.world_glow(center=(0.5, 0.60), spread=1.5)
    warm_edge()
    can = ctx.can
    cam, aim = lib.camera_rig(ctx, lens=100.0, fstop=2.8)
    cam.data.clip_start = 0.005
    rnd = random.Random(808)
    jit = [(rnd.uniform(-1, 1), rnd.uniform(-1, 1), rnd.uniform(-1, 1)) for _ in range(800)]

    def jitter(f, amp):
        i = int(f * 2) % 800
        return Vector(jit[i]) * amp

    CAN_MID = Vector((0, 0, lib.CAN_H / 2))
    HOVER = Vector((0, 0, E_HOVER))           # E: can hangs above the floor

    # ---------------------------------------------------------- can pose per mini-shot
    def can_loc(f):
        k = seg_of(f, starts)
        if k == 3:                                        # D: jolt on each ring
            v = Vector((0, 0, 0))
            for fb, a in ((CUT_D, 0.004), (RING2_F, 0.0025)):
                t = f - fb
                if t >= 0:
                    v.z += a * math.sin(min(t, 6) / 6 * math.pi) * math.exp(-t / 6)
                    v += jitter(f, 0.0006 * math.exp(-t / 3))
            return v
        if k == 4:
            t = f - CUT_E
            return HOVER + Vector((0, 0, 0.0015 * math.sin(t / 20)))
        return Vector((0, 0, 0))

    def can_rot(f):
        k = seg_of(f, starts)
        rz = CAN_ROT_Z
        if k == 1:
            rz += math.radians(-25)                       # B: tab / opening toward camera
        if k == 4:
            rz += math.radians(4 * math.sin((f - CUT_E) / 30))
            return (math.radians(1.5), math.radians(-2.0), rz)
        if k == 3:
            t = max(0.0, f - CUT_D)
            w = math.radians(1.2) * math.exp(-t / 5) * math.sin(t * 2.1)
            return (w, -w * 0.6, rz)
        return (0.0, 0.0, rz)

    bake(can, "location", can_loc, s, e, cuts)
    bake(can, "rotation_euler", can_rot, s, e, cuts)

    # ---------------------------------------------------------- the drip (E)
    drip_az = LOGO_AZ + 24.0                               # on the front, a little right of the logo
    # sliding bead in CAN_Root space (follows the can); ray-cast the body profile for the surface
    body = ctx.body
    dl = s01.ldir(drip_az - math.degrees(CAN_ROT_Z))       # local direction (root is rotated by CAN_ROT_Z)

    def surf(z):
        ok, loc, nrm, _ = body.ray_cast(Vector((0, 0, z)) + dl * 0.06, -dl)
        if not ok:
            return Vector((dl.x * lib.CAN_R, dl.y * lib.CAN_R, z)), dl.copy()
        return loc, nrm.normalized()

    def bottom_surface():
        """Lowest point of the bottom chime along dl (ray down/inward)."""
        best = None
        for i in range(60):
            rr = lib.CAN_R - 0.0004 * i
            ok, loc, nrm, _ = body.ray_cast(Vector((dl.x * rr, dl.y * rr, -0.02)), Vector((0, 0, 1)))
            if ok and (best is None or loc.z < best[0].z):
                best = (loc, nrm.normalized())
        return best

    blo, bln = bottom_surface()
    drop_r = 0.0038
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0)
    bead = bpy.context.active_object; bead.name = "FX_S8_DripBead"; bead.data.shade_smooth()
    s01.parent_to_can(ctx, bead)
    wmat = s01.mat_water_drop("MAT_S8_Water")
    # round 2: softer warm-grey rim (was edge_amt 0.9, near-black 0.11: read as a drawn outline)
    bmat = s01.mat_bead_fast("MAT_S8_BeadSlide", **BEAD_EDGE)
    uneven_bead_rim(bmat)
    lib.link(bead, bmat)
    bead.visible_shadow = False

    z_start, z_low = 0.050, 0.016

    def bead_state(f):
        """(loc, scale, rot) of the bead in CAN_Root space."""
        t = f - CUT_E
        if f < 944:
            u = smooth(0, 1, t / (944 - CUT_E)) * 0.85 + 0.15 * (t / (944 - CUT_E))
            z = z_start + (z_low - z_start) * u
            loc, n = surf(z)
            p = loc + n * drop_r * 0.25
            sc_ = (drop_r * 0.95, drop_r * 0.75, drop_r * 1.25)
            return p, sc_, n
        # hang under the chime, swelling + necking until DETACH_F
        h = smooth(944, DETACH_F, f)
        p = blo + Vector((0, 0, -drop_r * (0.3 + 1.6 * h)))
        p = p.lerp(surf(z_low)[0], 1 - smooth(944, 947, f))
        st = 1.0 + 0.55 * h
        sc_ = (drop_r * (1.0 + 0.1 * h) / math.sqrt(st), drop_r * (1.0 + 0.1 * h) / math.sqrt(st),
               drop_r * st * 1.05)
        return p, sc_, Vector((0, 0, -1))

    def bead_world(f):
        """Approximate world position of the sliding bead (hover + base rotation; wobble ignored)."""
        p = bead_state(min(f, DETACH_F - 0.01))[0]
        M = Matrix.Translation(can_loc(f)) @ Euler(can_rot(f)).to_matrix().to_4x4()
        return M @ p

    def bead_loc(f):
        return bead_state(min(f, DETACH_F - 0.01))[0]

    def bead_scale(f):
        return bead_state(min(f, DETACH_F - 0.01))[1]

    def bead_rot(f):
        n = bead_state(min(f, DETACH_F - 0.01))[2]
        if f < 944:
            # flatten against the surface: local Y along the normal
            q = n.to_track_quat("Y", "Z")
            return q.to_euler()
        return (0.0, 0.0, 0.0)

    bake(bead, "location", bead_loc, CUT_E, DETACH_F, ())
    bake(bead, "scale", bead_scale, CUT_E, DETACH_F, ())
    bake(bead, "rotation_euler", bead_rot, CUT_E, DETACH_F, ())
    visible_in(bead, CUT_E, DETACH_F)

    # wet trail left by the bead (thin flattened streak on the label)
    trail_pts = []
    for i in range(24):
        z = z_start + (z_low - z_start) * i / 23
        loc, n = surf(z)
        trail_pts.append((loc + n * 0.00005, n))
    cu = bpy.data.curves.new("FX_S8_Trail", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 0.0009; cu.bevel_resolution = 3
    sp = cu.splines.new("POLY"); sp.points.add(len(trail_pts) - 1)
    for i, (p, n) in enumerate(trail_pts):
        sp.points[i].co = (p.x, p.y, p.z, 1.0); sp.points[i].radius = 0.55 + 0.25 * math.sin(i * 1.7)
    trail = bpy.data.objects.new("FX_S8_Trail", cu); sc.collection.objects.link(trail)
    s01.parent_to_can(ctx, trail); lib.link(trail, bmat); trail.visible_shadow = False
    trail.scale = (1, 1, 1)
    # reveal the trail behind the bead: bevel_factor_start animates from the top down
    cu.bevel_factor_mapping_start = "SPLINE"; cu.bevel_factor_mapping_end = "SPLINE"
    for f, v in ((CUT_E, 0.02), (944, 1.0)):
        cu.bevel_factor_end = v; cu.keyframe_insert("bevel_factor_end", frame=f)
    visible_in(trail, CUT_E, e + 1)

    # falling drop (world space) after detach; analytic slow-mo fall to the floor
    sc.frame_set(DETACH_F - 1)
    Mw = can.matrix_world.copy()
    p_det = Mw @ (blo + Vector((0, 0, -drop_r * 1.9)))
    # slow-mo gravity (m / frame^2): solved from the hover height so the drop hits the floor E_FALL_FR
    # frames after the detach (round 2: ~f981, ~13x slow-mo)
    g_s = -2.0 * (p_det.z - drop_r) / (E_FALL_FR ** 2)
    t_hit = math.sqrt(2 * (p_det.z - drop_r) / -g_s)
    HIT_F = DETACH_F + t_hit
    print("S8 drip: detach z %.4f  floor hit at f%.1f" % (p_det.z, HIT_F))
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.0)
    fall = bpy.context.active_object; fall.name = "FX_S8_DripFall"; fall.data.shade_smooth()
    # phase 3: same edge-darkened bead shader as the sliding/hanging bead -> no material pop on the
    # detach beat, and the drop keeps a readable dark rim against the floor in the wide pull-back
    lib.link(fall, bmat); fall.visible_shadow = False

    def fall_z(f):
        t = max(0.0, f - DETACH_F)
        return max(drop_r * 0.3, p_det.z + 0.5 * g_s * t * t)

    def fall_loc(f):
        return Vector((p_det.x, p_det.y, fall_z(f)))

    def fall_scale(f):
        t = f - DETACH_F
        wob = 0.12 * math.exp(-t / 7) * math.cos(t * 0.9)          # surface-tension wobble after release
        r = drop_r * 1.12
        if f >= HIT_F:                                             # splat: flatten into a bead on the floor
            k = smooth(HIT_F, HIT_F + 3, f)
            return (r * (1 + 1.6 * k), r * (1 + 1.6 * k), r * (1 - 0.72 * k))
        return (r * (1 - wob * 0.5), r * (1 - wob * 0.5), r * (1 + wob))

    bake(fall, "location", fall_loc, DETACH_F, e, ())
    bake(fall, "scale", fall_scale, DETACH_F, e, ())
    visible_in(fall, DETACH_F, e + 1)
    # satellite droplets on impact (object name kept for continuity). Round 2: fewer, bigger droplets
    # (r 0.8-1.5 mm) with the bead shader: the IOR-1.33 wmat ones (0.4-0.8 mm) vanished into the
    # denoiser at 8 spp. In the wide frame they are still only 1-3 px specks at 480 wide: the impact
    # reads as the drop flattening into a splat on the floor (a drop on a dry floor makes no crown).
    # Phase 6 physics: the satellites fall with the drip's own slow-motion gravity g_s (they used 0.00016 m/f^2,
    # 2.3x the drip's, so the splash ran faster than the drop that made it). Velocities scale with sqrt(g) so
    # every droplet keeps its designed height and reach; it just flies on the same high-speed-camera clock.
    rn = random.Random(5)
    crown = []
    NCR = 9
    kc = math.sqrt(-g_s / 0.00016)
    for i in range(NCR):
        a = 2 * math.pi * i / NCR + rn.uniform(-0.25, 0.25)
        sp_ = rn.uniform(0.0008, 0.0016) * kc
        crown.append(dict(p=(p_det.x + 0.003 * math.cos(a), p_det.y + 0.003 * math.sin(a), 0.0010),
                          v=(sp_ * math.cos(a), sp_ * math.sin(a), rn.uniform(0.0007, 0.0013) * kc),
                          t0=HIT_F + 0.5, life=40 / kc, r=rn.uniform(0.0008, 0.0015)))
    co = ballistic_drops("FX_S8_DripCrown", crown, bmat, gravity=g_s, stretch=0.8)
    visible_in(co, int(HIT_F), e + 1)

    # ---------------------------------------------------------- C: liquid pool + splash
    C_AZ = -32.0
    pool = liquid_pool("FX_S8_Pool", CUT_C, CUT_D, C_AZ)
    visible_in(pool, CUT_C, CUT_D)
    jm = mat_juice("MAT_S8_JuiceDrops", density=22.0, emit=0.18, tint=(1.0, 0.74, 0.40), color=(1.0, 0.60, 0.20),
                   emit_col=(1.0, 0.55, 0.10))
    sp_drops = []
    rr = random.Random(37)
    sd = right_of(C_AZ)
    for i in range(90):
        a = rr.uniform(-1.4, 1.4) + math.atan2(-sd.y, -sd.x)         # thrown back toward the incoming side + up
        z = rr.uniform(0.012, 0.03)
        p = (lib.CAN_R * 1.05 * math.cos(a), lib.CAN_R * 1.05 * math.sin(a), z)
        spd = rr.uniform(0.0012, 0.0045)
        v = (spd * 0.55 * math.cos(a) + sd.x * 0.0006, spd * 0.55 * math.sin(a) + sd.y * 0.0006,
             rr.uniform(0.0025, 0.0065))
        sp_drops.append(dict(p=p, v=v, t0=SLAP_F - 1 + rr.uniform(0, 4), life=60, r=rr.uniform(0.0004, 0.0016)))
    splash = ballistic_drops("FX_S8_Splash", sp_drops, jm, gravity=-0.00045, stretch=0.25)
    visible_in(splash, CUT_C, CUT_D)
    # long soft strip light behind the can, low: a specular streak along the wave crest (C only)
    ld = bpy.data.lights.new("LGT_S8_PoolStrip", "AREA"); ld.shape = "RECTANGLE"
    ld.size = 0.9; ld.size_y = 0.05; ld.color = (1.0, 0.86, 0.72)
    lo = bpy.data.objects.new("LGT_S8_PoolStrip", ld); sc.collection.objects.link(lo)
    back = -orbit((0, 0, 0), C_AZ, 0.0, 1.0)              # behind the can, seen from the camera
    lo.location = back * 0.55 + Vector((0, 0, 0.16))
    lo.rotation_euler = (Vector((0, 0, 0.0)) - lo.location).to_track_quat("-Z", "Y").to_euler()
    lo.visible_camera = False
    for f, v in ((s, 0.0), (CUT_C, 0.5), (CUT_D, 0.0)):
        ld.energy = v; ld.keyframe_insert("energy", frame=f)
    lib.set_interp(ld, "CONSTANT")

    # ---------------------------------------------------------- D: shockwave rings + floor ring + droplets
    rings = []
    for i, (f0, z, R0, grow, life, minor, ior) in enumerate([
            (CUT_D, 0.067, 0.03, 0.42, 22, 0.016, 1.15), (CUT_D + 2, 0.030, 0.03, 0.30, 22, 0.022, 1.12),
            (RING2_F, 0.090, 0.03, 0.34, 16, 0.014, 1.15)]):
        o = ring_obj(f"FX_S8_Ring{i}", minor)
        lib.link(o, mat_ring(f"MAT_S8_Ring{i}", [(f0, 1.0), (f0 + life * 0.45, 0.85), (f0 + life, 0.0)], ior=ior, edge=0.35))
        o.visible_shadow = False

        def rloc(f, z=z):
            return Vector((0, 0, z))

        def rscl(f, f0=f0, R0=R0, grow=grow):
            t = max(0.0, f - f0)
            R = R0 + grow * (1 - math.exp(-t / 7.0))
            th = 1.0 + 0.6 * smooth(0, 15, t)
            return (R, R, R * 0.8 * th)

        bake(o, "location", rloc, f0, CUT_E, ())
        bake(o, "scale", rscl, f0, CUT_E, ())
        visible_in(o, f0, CUT_E)
        rings.append(o)
    # floor ring: flat, hugging the floor
    fr = ring_obj("FX_S8_FloorRing", 0.025)
    lib.link(fr, mat_ring("MAT_S8_FloorRing", [(CUT_D, 1.0), (CUT_D + 12, 0.8), (CUT_D + 26, 0.0)], ior=1.2, edge=0.5))
    fr.visible_shadow = False

    def fr_scl(f):
        t = max(0.0, f - CUT_D)
        R = 0.035 + 0.55 * (1 - math.exp(-t / 9.0))
        return (R, R, R * 0.12)

    bake(fr, "location", lambda f: Vector((0, 0, 0.001)), CUT_D, CUT_E, ())
    bake(fr, "scale", fr_scl, CUT_D, CUT_E, ())
    visible_in(fr, CUT_D, CUT_E)
    # droplets blasted off the can's skin
    rd = random.Random(95)
    blast = []
    for i in range(140):
        a = rd.uniform(0, 2 * math.pi); z = rd.uniform(0.01, 0.125)
        out = Vector((math.cos(a), math.sin(a), 0))
        spd = rd.uniform(0.004, 0.012)
        f0 = CUT_D if i < 100 else RING2_F
        blast.append(dict(p=tuple(out * (lib.CAN_R + 0.0015) + Vector((0, 0, z))),
                          v=tuple(out * spd + Vector((0, 0, rd.uniform(-0.0005, 0.002)))),
                          t0=f0 + rd.uniform(-0.5, 1.5), life=40, r=rd.uniform(0.0003, 0.0012)))
    bl = ballistic_drops("FX_S8_Blast", blast, wmat, gravity=-0.0002, stretch=1.0)
    visible_in(bl, CUT_D, CUT_E)

    # E camera height while the bead slides: phase 3 replaces the old step + lag (a fast 33 mm tilt
    # around f938-945 that smeared the whole label vertically with 180-deg-shutter motion blur) by one
    # slow eased 22 mm descent over the whole slide (peak ~0.9 mm/frame -> a few px of blur).
    E_PATH = {}
    f2 = CUT_E * 2
    while f2 <= e * 2 + 2:
        E_PATH[f2] = HOVER.z + E_Z0 + (E_ZL - E_Z0) * smooth(CUT_E + 1, E_LOCK, f2 / 2)
        f2 += 1

    # ---------------------------------------------------------- camera: five set-ups (per-frame bake)
    def shot_cam(f):
        """-> (cam_loc, aim_loc, lens, fstop, rig_az_deg)."""
        k = seg_of(f, starts)
        if k == 0:                                           # A: logo macro, whip-in from the right
            t = f - CUT_A
            u = t / (CUT_B - CUT_A)
            az = LOGO_AZ + 5.0 - 4.0 * u                    # phase 3: half the drift (was 7 deg, 36 mm rise:
            zt = 0.060 + 0.018 * u                          # 180-deg-shutter blur softened the logo)
            tgt = Vector((0, 0, zt))
            c = orbit(tgt, az, 4.0, 0.235 - 0.02 * u)
            # phase 3: shorter whip-in (was 0.11 m -> the first frame was an empty smear)
            whip = right_of(az) * WHIP_A * math.exp(-t / 0.8)
            return c, tgt + whip, 100.0, FSTOP[0], az
        if k == 1:                                           # B: lid / rim, can lower-right
            t = f - CUT_B
            u = t / (CUT_C - CUT_B)
            az = LOGO_AZ + 34.0 - 16.0 * u
            tgt = Vector((0, 0, 0.122))
            c = orbit(tgt, az, 30.0 - 4.0 * u, 0.30 - 0.03 * u)
            # aim left/up of the lid -> the rim sits lower-right, clean space upper-left
            a = tgt - right_of(az) * 0.024 + Vector((0, 0, 0.010))
            # whip-out to the left in the last frames (into C's whip-in)
            w = smooth(CUT_C - 3, CUT_C, f)
            a += -right_of(az) * WHIP_B * w * w
            return c, a, 100.0, FSTOP[1], az
        if k == 2:                                           # C: lens at liquid level
            t = f - CUT_C
            u = t / (CUT_D - CUT_C)
            az = C_AZ + 6.0 * u
            tgt = Vector((0, 0, 0.022))
            c = orbit(tgt, az, 0.0, 0.40 - 0.05 * u)
            c.z = 0.046
            a = tgt + Vector((0, 0, 0.010)) - right_of(az) * 0.030 + right_of(az) * WHIP_C * math.exp(-(t + 0.5) / 1.5)
            if f >= SLAP_F:
                c = c + jitter(f, 0.0012 * math.exp(-(f - SLAP_F) / 3))
            return c, a, 100.0, FSTOP[2], az
        if k == 3:                                           # D: ring burst
            t = f - CUT_D
            u = t / (CUT_E - CUT_D)
            az = -18.0 + 8.0 * u
            tgt = Vector((0, 0, 0.060))
            c = orbit(tgt, az, 11.0, (0.50 - 0.07 * u) * D_LENS / 70.0)
            for fb, amp in ((CUT_D, 0.004), (RING2_F, 0.0025)):
                tt = f - fb
                if 0 <= tt < 4:                                     # 3-frame impact shake
                    c = c + jitter(f, amp * (1 - tt / 4))
            # whip-out right
            w = smooth(CUT_E - 3, CUT_E, f)
            a = tgt + right_of(az) * WHIP_D * (D_LENS / 70.0) * w * w
            return c, a, D_LENS, FSTOP[3], az
        # E: drip macro on the hovering can's lower half (bead slides + hangs), then -- phase 3 --
        # a motion-control PULL-BACK on the detach beat instead of chasing the drop: the camera
        # dollies out E_DIST0 -> E_DIST1 (0.26 -> 0.82 m, 100 mm throughout) and cranes up to E_EL1
        # (22 deg) so the hovering can (whole "MAC", bottom chime), the falling drop, its floor
        # contact (~3/4 frame height) and the can's reflection in the glossy floor share the frame
        # (the old fall framed only a lone drop on an empty floor = near-blank). The pull-back
        # settles at E_PULL1 (971), so the end of the fall plays in a still frame. 22 deg also keeps
        # every corner of the frame on the bg's 0.55 m floor disc from f980 (no dark band beyond it).
        # The can stays right of centre (left half calm for the claim-2 text, f924-978).
        # On WHIP_F a short accelerating crane-up + tilt-down hands over to shot 9 (can stays in frame).
        if f >= WHIP_F:
            return g_cam(f)
        # phase 4 refix: azimuth held still through the macro (the old -4 deg drift ran from CUT_E); it now
        # starts with the pull-back
        az = LOGO_AZ + 34.0 - 4.0 * (max(0.0, f - E_PULL0) / (e - CUT_E))
        p = smooth(E_PULL0, E_PULL1, f)                        # pull-back progress 0..1
        bw = bead_world(min(f, E_LOCK, DETACH_F - 0.01))   # x/y held from E_LOCK (bead moves under the chime)
        zs = E_PATH[round(f * 2)] * (1 - p) + E_WIDE_Z * p
        tgt = Vector((bw.x * 0.5, bw.y * 0.5, zs))
        dist = E_DIST0 + (E_DIST1 - E_DIST0) * p
        el = -1.5 + (E_EL1 + 1.5) * p
        c = orbit(tgt, az, el, dist)
        lens = 100.0 + (E_LENS1 - 100.0) * p
        a = tgt - right_of(az) * (0.080 * dist * 100.0 / lens)  # can sits right of centre at any distance
        fst = FSTOP[4] + (FSTOP[5] - FSTOP[4]) * p             # ~constant on-screen DOF while pulling out
        return c, a, lens, fst, az

    def g_cam(f):
        """G (phase 4): f980-989, a real cut on the whip beat. High-angle 100 mm look-down across the can onto the
        brushed-metal disc and the splat (lands ~f981 = just after the cut); last 4 frames: accelerating tilt-down
        (aim drops WHIP_G) -> shot 9 whips in from above."""
        t = f - WHIP_F
        az = LOGO_AZ + 34.0 - 4.0 * ((WHIP_F - CUT_E) / (e - CUT_E)) + G_AZ_OFF
        sp = fall_loc(HIT_F)
        tgt = Vector((sp.x * 0.45, sp.y * 0.45, E_HOVER + 0.030))
        u = t / (e - WHIP_F)
        c = orbit(tgt, az, G_EL + 2.0 * u, G_DIST0 + (G_DIST1 - G_DIST0) * u)
        w = smooth(e - 4, e + 1, f)
        a = tgt + Vector((0, 0, -WHIP_G * w * w))
        return c, a, 100.0, FSTOP[6], az

    cam_cuts = cuts + [WHIP_F]                     # camera-only cut on the whip beat (can / drip run through)
    bake(cam, "location", lambda f: shot_cam(f)[0], s, e, cam_cuts)
    bake(aim, "location", lambda f: shot_cam(f)[1], s, e, cam_cuts)
    bake(cam.data, "lens", lambda f: shot_cam(f)[2], s, e, cam_cuts)
    bake(cam.data, "dof.aperture_fstop", lambda f: shot_cam(f)[3], s, e, cam_cuts)

    # DOF: focus on the subject, not the whip offset
    foc = bpy.data.objects.new("CAM_S8_Focus", None); sc.collection.objects.link(foc)

    def focus_loc(f):
        k = seg_of(f, starts)
        c, a, *_ = shot_cam(f)
        if k == 0:
            return Vector((0, 0, a.z)) + (c - Vector((0, 0, a.z))).normalized() * lib.CAN_R
        if k == 1:
            h = Vector((c.x, c.y, 0)).normalized()
            return Vector((0, 0, 0.131)) + h * 0.012
        if k == 2:
            # phase 3: focus a little in front of the can so the crest (between lens and can) holds
            return Vector((0, 0, 0.022)) + (c - Vector((0, 0, 0.022))).normalized() * (lib.CAN_R + C_FOCUS_FWD)
        if k == 3:
            return Vector((0, 0, 0.06))
        if f < 944:                                             # phase 4 refix: the label surface under the
            p_, _, n_ = bead_state(f)                           # sliding bead (was the bead centre, ~1 mm proud)
            M = Matrix.Translation(can_loc(f)) @ Euler(can_rot(f)).to_matrix().to_4x4()
            return M @ (p_ - n_ * drop_r * 0.25)
        if f < DETACH_F:
            return bead_world(f)
        if f >= WHIP_F:                                         # G: between the can's foot and the splat
            sp = fall_loc(HIT_F)
            return Vector((sp.x * 0.55, sp.y * 0.55, E_HOVER * 0.5))
        return fall_loc(min(f, HIT_F))

    bake(foc, "location", focus_loc, s, e, cam_cuts)
    cam.data.dof.focus_object = foc

    # ---------------------------------------------------------- lights turn with each set-up
    lib.lights_follow(ctx)
    bake(ctx.rig, "rotation_euler", lambda f: (0.0, 0.0, math.radians(shot_cam(f)[4])), s, e, cam_cuts)
    p4_lighting_s8(ctx, pool)
    gl = s01.add_glint_light(ctx, "LGT_S8_Glint", (0.22, -0.30, 0.28), (0, 0, 0.06), energy=1.6, size=0.04)
    gl.parent = ctx.rig; gl.matrix_parent_inverse.identity()
    # E: small key just above/right of the lens -> crisp catch-light in the sliding bead
    g2 = s01.add_glint_light(ctx, "LGT_S8_BeadGlint", (0.10, -0.22, 0.10), (0, 0, 0.03), energy=0.0, size=0.03)
    g2.parent = ctx.rig; g2.matrix_parent_inverse.identity()
    for f, v in ((s, 0.0), (CUT_E, 0.8), (e, 0.8)):
        g2.data.energy = v; g2.data.keyframe_insert("energy", frame=f)
    lib.set_interp(g2.data, "CONSTANT")
    lid = p4c_neutral_lid(ctx)                           # phase 4c: lid / tab continuity with shots 1 and 3
    p4d_real_opening(ctx, lid)                           # phase 4d: a real opening (recess, rim, drink) in close-up B


# =================================================================== phase 4 (items 23 / 24)
P4_S8 = dict(key=2.0, rim=1.0, strip=1.0, beads=0.35, beads_clear=0.65,
             # amber panel low behind the wave (rig space, camera along +Y): seen THROUGH the crest only
             back=dict(loc=(0.0, 0.60, 0.03), size=(0.70, 0.10), energy=2.0))


def p4_lighting_s8(ctx, pool):
    """Same item-23 rig as shots 6/7 (s06.p4_rig: big softbox key upper-left, peach rims behind, one long strip
    camera-right), plus, for C, an amber back panel the wave crest is seen against (backlit drink)."""
    from shots import s06
    s06.p4_rig(ctx, key_gain=P4_S8["key"], rim_gain=P4_S8["rim"], strip_gain=P4_S8["strip"])
    bl = s06.p4_back_light(ctx, receivers=[pool], name="LGT_P4_BackAmber_S8", **P4_S8["back"])
    for f, v in ((lib.SHOT_TABLE[8][0], 0.0), (CUT_C, P4_S8["back"]["energy"]), (CUT_D, 0.0)):
        bl.data.energy = v; bl.data.keyframe_insert("energy", frame=f)
    lib.set_interp(bl.data, "CONSTANT")
    # C caustics: NOT kept. Round 1: MNEE and a shadow-ray caustic net on the pool -> nothing readable through
    # the 3 cm deep, density-14 drink (2.5x cost). Round 2, light-node caustic gobo (moving Voronoi net):
    # linked to the floor -> invisible (the pool covers the floor in every C frame); linked to the can, glossy ->
    # one broad amber sheen streak on the metal; diffuse only -> soft stain-like blotches on the label (the thin
    # focus lines do not survive OIDN at 8-24 spp). None read as caustics, so C keeps its phase 3 light.


# =================================================================== phase 4c (lid / tab continuity)
# Shots 1 and 3 show a neutral brushed-aluminium lid with the copper tab; here the lid read peach-pink (B, f850).
# Render test f850 (480 px, 8 spp): the whole tint is the two peach rims (light-linked can-only, LL_Can_Only)
# mirrored by the flat lid from B's high 3/4 view -- with them off the lid is the neutral grey of shot 1. Shots 1/3
# switch the rims off (or to a weak edge) for the whole can; here they still have to edge the can wall in every
# mini-shot, and the lid is part of CAN_Body (material slot MAT_Alu_Lid), so the lid faces are split off into their
# own object (normals baked from the evaluated WeightedNormal mesh first, so shading is unchanged) and the rims get
# a receiver set without the lid, tab, tab hem and rivet. Every other light keeps exactly the receivers it had.
P4C_LID_RIMS = ("LGT_Rim_Orange_L", "LGT_Rim_Orange_R")
P4C_LID_SKIP = ("CAN_Lid_S8", "CAN_Tab", "CAN_Tab_Hem", "CAN_Rivet")


def p4c_neutral_lid(ctx):
    body = ctx.body
    dg = bpy.context.evaluated_depsgraph_get()
    full = bpy.data.meshes.new_from_object(body.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    lid_i = body.material_slots.find("MAT_Alu_Lid")
    if lid_i < 0:
        return None

    def part(keep_lid, name):
        me = full.copy(); me.name = name
        bm = bmesh.new(); bm.from_mesh(me)
        bmesh.ops.delete(bm, geom=[f for f in bm.faces if (f.material_index == lid_i) != keep_lid], context="FACES")
        bm.to_mesh(me); bm.free()
        return me

    lid = body.copy(); lid.name = "CAN_Lid_S8"; lid.data = part(True, "CAN_Lid_S8")
    for o in (lid, body):                         # normals are baked into the meshes (WeightedNormal applied)
        for m in list(o.modifiers):
            o.modifiers.remove(m)
    body.data = part(False, "CAN_Body_S8")
    for col in bpy.data.collections:              # same collections / light-linking states as the body
        if col.objects.get(body.name) is not None and col.objects.get(lid.name) is None:
            col.objects.link(lid)
            objs = list(col.objects)
            col.collection_objects[objs.index(lid)].light_linking.link_state = \
                col.collection_objects[objs.index(body)].light_linking.link_state
    if not lid.users_collection:
        ctx.sc.collection.objects.link(lid)
    for nm in P4C_LID_RIMS:
        o = bpy.data.objects.get(nm)
        rc = o.light_linking.receiver_collection if o is not None else None
        if rc is None:
            continue
        nc = bpy.data.collections.get("S8_RimNoLid")
        if nc is None:
            nc = bpy.data.collections.new("S8_RimNoLid")
            for ob in rc.objects:
                if ob.name not in P4C_LID_SKIP:
                    nc.objects.link(ob)
        o.light_linking.receiver_collection = nc
    return lid



# ---------------------------------------------------------------- phase 4d: a real opening in mini-shot B
# Reviewer (phase 4c final score): in the B close-up (f839-866) the opened drinking hole was FX_Opening, a flat dark
# n-gon laid on the lid, so it read as paint / a sticker. Shot-local fix: cut the tear-drop out of the split lid
# (CAN_Lid_S8, an open skin over the hollow body shell), add a rim tube on the cut edge, a lacquered inner wall, the
# scored panel hanging down inside the can (end pose of shot 3's flap, 1.45 rad), and a glossy dark-amber drink
# surface ~13 mm under the lid that catches the key. Other shots keep s04.open_can's FX_Opening unchanged.
P4D_OPEN = dict(scale=0.985, cut=0.985, rim_r=0.00036, drink_dz=0.011, flap_a=1.45,
                inner_w=0.03, inner_r=0.003)   # inner light: W, radius (lights the drink, flap and inner wall only)


def _in_poly(x, y, poly):
    c = False; n = len(poly)
    for i in range(n):
        x1, y1 = poly[i]; x2, y2 = poly[(i + 1) % n]
        if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
            c = not c
    return c


def p4d_real_opening(ctx, lid):
    import numpy as np
    from shots import s01, s03
    if lid is None:
        return
    P = P4D_OPEN
    raw = s03._teardrop(n=96)
    td = [(x * P["scale"], y) for x, y in raw]
    tcut = [(x * P["cut"], y) for x, y in raw]
    lz = s01.LID_Z
    alu = bpy.data.materials["MAT_Alu_Lid"]

    # 1) cut the opening out of the lid skin with an exact boolean (clean edge, no jagged face teeth)
    nn = len(tcut)
    CV = [(x, y, lz - 0.006) for x, y in tcut] + [(x, y, lz + 0.004) for x, y in tcut]
    CF = [tuple(range(nn - 1, -1, -1)), tuple(range(nn, 2 * nn))]
    CF += [(i, (i + 1) % nn, nn + (i + 1) % nn, nn + i) for i in range(nn)]
    cme = bpy.data.meshes.new("FX_S8_Cutter"); cme.from_pydata(CV, [], CF); cme.update()
    bm = bmesh.new(); bm.from_mesh(cme); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)   # outward normals
    bm.to_mesh(cme); bm.free()
    cutter = bpy.data.objects.new("FX_S8_Cutter", cme); ctx.sc.collection.objects.link(cutter)
    cutter.parent = lid.parent; cutter.matrix_parent_inverse.identity(); cutter.location = (0, 0, 0)
    bpy.context.view_layer.update()
    bo = lid.modifiers.new("open", "BOOLEAN"); bo.operation = "DIFFERENCE"; bo.solver = "EXACT"
    bo.object = cutter; bo.use_self = False; bo.use_hole_tolerant = True
    dg = bpy.context.evaluated_depsgraph_get()
    newme = bpy.data.meshes.new_from_object(lid.evaluated_get(dg), preserve_all_data_layers=True, depsgraph=dg)
    lid.modifiers.remove(bo); lid.data = newme
    bpy.data.objects.remove(cutter, do_unlink=True)
    old = bpy.data.objects.get("FX_Opening")
    if old is not None:
        bpy.data.objects.remove(old, do_unlink=True)

    def mk(name, me):
        o = s01.new_obj(ctx, name, me); s01.parent_to_can(ctx, o)
        for col in lid.users_collection:              # same light-linking receiver sets as the lid
            if col.objects.get(o.name) is None:
                col.objects.link(o)
        return o

    # 2) rim: a rolled tube on the cut edge (a separate skirt strip was tried and read as bright 'teeth' -> dropped)
    n = len(td)
    cu = bpy.data.curves.new("FX_S8_OpenRim", "CURVE"); cu.dimensions = "3D"
    sp = cu.splines.new("POLY"); sp.points.add(n - 1)
    for i, (x, y) in enumerate(td):
        sp.points[i].co = (x, y, lz - 0.00012, 1)
    sp.use_cyclic_u = True
    cu.bevel_depth = P["rim_r"]; cu.bevel_resolution = 4; cu.use_fill_caps = False
    rim = mk("FX_S8_OpenRim", cu); rim.location = (0, 0, 0)
    rim.data.materials.append(alu)

    # 3) the scored panel, pushed down into the can on its hinge (shot 3 end pose)
    fme, floc = s03._flat_poly("FX_S8_Flap", s03._teardrop(), lz - 0.0004, pivot_y=-0.0026)
    flap = mk("FX_S8_Flap", fme); flap.location = floc
    flap.rotation_euler = (P["flap_a"], 0, 0)
    md = flap.modifiers.new("thick", "SOLIDIFY"); md.thickness = 0.00028
    lib.link(flap, alu)

    # 4) drink surface inside the can: dark amber, glossy, faint fizz ripple so the key breaks into a soft streak
    m, b = lib._principled("MAT_S8_DrinkTop")
    b.inputs["Base Color"].default_value = (0.035, 0.009, 0.0012, 1)
    b.inputs["Roughness"].default_value = 0.07
    b.inputs["Specular IOR Level"].default_value = 0.55
    b.inputs["Subsurface Weight"].default_value = 0.0
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexNoise"); tex.inputs["Scale"].default_value = 900.0
    tex.inputs["Detail"].default_value = 2.0
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.06
    bump.inputs["Distance"].default_value = 0.0002
    nt.links.new(tex.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    bpy.ops.mesh.primitive_circle_add(vertices=96, radius=lib.CAN_R - 0.0012, fill_type="NGON",
                                      location=(0, 0, 0))
    dk = bpy.context.active_object; dk.name = "FX_S8_DrinkTop"
    for c in list(dk.users_collection):
        c.objects.unlink(dk)
    for c in lid.users_collection:
        c.objects.link(dk)
    dk.parent = lid.parent; dk.location = (0, 0, lz - P["drink_dz"])
    lib.link(dk, m)

    # 4b) inner liner: lacquered inside wall (a tapered tube just under the lid) so the hole shows a clean inner wall
    #     instead of the body shell's back faces (the neck/chime folds read as bright 'teeth' through the opening)
    lm, lb = lib._principled("MAT_S8_InnerWall")
    lb.inputs["Base Color"].default_value = (0.30, 0.29, 0.28, 1); lb.inputs["Metallic"].default_value = 1.0
    lb.inputs["Roughness"].default_value = 0.5
    seg = 96; LV = []; LF = []
    for i in range(seg):
        a = 2 * math.pi * i / seg
        LV.append((0.0200 * math.cos(a), 0.0200 * math.sin(a), lz - 0.0005))
        LV.append((0.0216 * math.cos(a), 0.0216 * math.sin(a), lz - P["drink_dz"] - 0.002))
    for i in range(seg):
        a, b = 2 * i, 2 * ((i + 1) % seg)
        LF.append((a, a + 1, b + 1, b))
    lnr = mk("FX_S8_InnerWall", s01.mesh_from_arrays("FX_S8_InnerWall", np.array(LV), np.array(LF)))
    lnr.location = (0, 0, 0); lib.link(lnr, lm)
    for poly in lnr.data.polygons:
        poly.use_smooth = True
    dk.scale = (0.0212 / (lib.CAN_R - 0.0012),) * 2 + (1.0,)

    # 5) a small warm light inside the can (under the lid, above the drink), linked to the inside parts only:
    #    the drink shows one soft amber-white glint, the hanging panel and the inner wall read as metal -> depth
    inside = bpy.data.collections.new("S8_OpenInside")
    for o in (dk, flap, lnr):
        inside.objects.link(o)
    ld = bpy.data.lights.new("LGT_S8_Inside", "POINT"); ld.energy = P["inner_w"]
    ld.shadow_soft_size = P["inner_r"]; ld.color = (1.0, 0.86, 0.70)
    li = bpy.data.objects.new("LGT_S8_Inside", ld); ctx.sc.collection.objects.link(li)
    li.parent = ctx.can; li.location = (0.004, -0.016, lz - 0.0045)
    li.visible_camera = False
    li.light_linking.receiver_collection = inside
    return rim
