"""Shot 4 (f300-360, 0:10-0:12) "Charge".

The opened, sweating can starts to buzz on the glossy warm floor. A hot light streak charges
along the printed Mach-cone lines (emissive mask label_cone.png on the label): two sweeps travel
up the cone branches from the back of the can and converge on the apex above the logo, then the
whole cone lights up and the can rattles hardest -> hard cut to the boom (shot 5).
Camera: 70 mm, low, a fast push-in that ends tight on the upper can / glowing apex.

Helpers that shot 5 re-uses live here (charge_label, buzz_keys).
"""
import math
import random

import bpy
from mathutils import Vector

import lib
from shots import s01

SHOT = dict(id=4)

CAN_ROT_Z = -0.14             # base blend rotation of CAN_Root (logo to camera)


# ---------------------------------------------------------------- label charge network
def _m(N, L, op, a, b=None, c=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L(v, n.inputs[i])
    return n.outputs[0]


def charge_label(sweeps, base_keys, gain=1.0, color=(1.0, 0.36, 0.11)):
    """Turn the label's cone-line emission mask into an animated charge streak.

    sweeps: list of dict(keys=[(frame, pos)], amp=[(frame, a)], w=head half-width, tw=trail length)
            pos is the label v coordinate (0 = bottom of the print, 1 = top / cone apex).
    base_keys: [(frame, glow)] steady glow of the whole cone.
    Returns the material."""
    m = bpy.data.materials["MAT_Label_Print"]
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    cone = [n for n in N if n.bl_idname == "ShaderNodeTexImage" and n.image
            and "label_cone" in n.image.filepath][0]
    old = N["ConeGlow"]
    for l in list(old.outputs[0].links):
        nt.links.remove(l)
    tc = [n for n in N if n.bl_idname == "ShaderNodeTexCoord"][0]
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["UV"], sep.inputs[0])
    v = sep.outputs["Y"]
    base = N.new("ShaderNodeValue"); base.name = base.label = "S4_Base"
    for f, val in base_keys:
        s01.key_socket(base.outputs[0], f, val)
    total = base.outputs[0]
    for i, sw in enumerate(sweeps):
        pos = N.new("ShaderNodeValue"); pos.name = pos.label = f"S4_Pos{i}"
        for f, val in sw["keys"]:
            s01.key_socket(pos.outputs[0], f, val)
        amp = N.new("ShaderNodeValue"); amp.name = amp.label = f"S4_Amp{i}"
        for f, val in sw["amp"]:
            s01.key_socket(amp.outputs[0], f, val)
        d = _m(N, L, "SUBTRACT", v, pos.outputs[0])
        q = _m(N, L, "DIVIDE", d, sw["w"])
        q2 = _m(N, L, "MULTIPLY", q, q)
        head = _m(N, L, "MAXIMUM", _m(N, L, "SUBTRACT", 1.0, q2), 0.0)
        head = _m(N, L, "POWER", head, 2.0)
        tr = _m(N, L, "EXPONENT", _m(N, L, "DIVIDE", d, sw["tw"]))
        tr = _m(N, L, "MULTIPLY", tr, _m(N, L, "LESS_THAN", d, 0.0))
        band = _m(N, L, "MULTIPLY_ADD", tr, 0.3, head)                # head + 0.3 * trail
        if sw.get("fill", 0.0):                                       # line behind the head stays charged
            behind = _m(N, L, "LESS_THAN", d, 0.0)
            band = _m(N, L, "MULTIPLY_ADD", behind, sw["fill"], band)
        band = _m(N, L, "MULTIPLY", band, amp.outputs[0])
        total = _m(N, L, "ADD", total, band)
    strength = _m(N, L, "MULTIPLY", cone.outputs["Color"], total)
    strength = _m(N, L, "MULTIPLY", strength, gain)
    L(strength, b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = (*color, 1.0)
    return m


def add_bloom(sc, threshold=1.6, strength=0.9, size=0.55, saturation=1.0, keys=None, source=None):
    """Compositor bloom so emissive streaks / flashes read as glow (scene-linear, before the view
    transform). keys: [(frame, strength)] to animate. Blender 5.x compositor node-group API.
    source="emission" (phase 4b): the bloom is computed from the Emission pass only (the charged print) and only
    its glow is added to the image, so specular highlights (rim, seam) never bloom into a halo round the can."""
    ng = bpy.data.node_groups.new("COMP_Bloom", "CompositorNodeTree")
    ng.interface.new_socket("Image", in_out="OUTPUT", socket_type="NodeSocketColor")
    rl = ng.nodes.new("CompositorNodeRLayers")
    gl = ng.nodes.new("CompositorNodeGlare")
    out = ng.nodes.new("NodeGroupOutput")
    if source == "emission":
        bpy.context.view_layer.use_pass_emit = True
    try:
        gl.inputs["Type"].default_value = "Bloom"
    except Exception:
        pass
    gl.inputs["Threshold"].default_value = threshold
    gl.inputs["Strength"].default_value = strength
    gl.inputs["Size"].default_value = size
    gl.inputs["Saturation"].default_value = saturation
    if keys:
        for f, v in keys:
            gl.inputs["Strength"].default_value = v
            gl.inputs["Strength"].keyframe_insert("default_value", frame=f)
    if source == "emission":
        ng.links.new(rl.outputs["Emission"], gl.inputs["Image"])
        mx = ng.nodes.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "ADD"
        ins = {i.identifier: i for i in mx.inputs}
        res = {o.identifier: o for o in mx.outputs}["Result_Color"]
        ins["Factor_Float"].default_value = 1.0
        ng.links.new(rl.outputs["Image"], ins["A_Color"])
        ng.links.new(gl.outputs["Glare"], ins["B_Color"])
        ng.links.new(res, out.inputs[0])
    else:
        ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
        ng.links.new(gl.outputs["Image"], out.inputs[0])
    sc.compositing_node_group = ng
    sc.render.use_compositing = True
    sc.render.compositor_device = "CPU"          # no GPU/EGL here: the GPU compositor crashes
    return gl


def buzz_keys(ctx, f0, f1, amp_fn, seed=4, lift=0.0):
    """Rattle the can on the floor: per-frame tilt jitter about the base, compensated so the base
    rim never sinks into the floor. amp_fn(f) -> tilt amplitude in degrees."""
    rnd = random.Random(seed)
    can = ctx.can
    R = lib.CAN_R
    for f in range(f0, f1):
        a = amp_fn(f)
        rx = math.radians(rnd.uniform(-a, a)); ry = math.radians(rnd.uniform(-a, a))
        rz = CAN_ROT_Z + math.radians(rnd.uniform(-a, a) * 0.6)
        tilt = math.sqrt(rx * rx + ry * ry)
        hop = abs(rnd.gauss(0, 1)) * a * 0.00012
        can.location = (rnd.uniform(-1, 1) * a * 0.00008, rnd.uniform(-1, 1) * a * 0.00008,
                        R * math.sin(tilt) + hop + lift)
        can.rotation_euler = (rx, ry, rz)
        can.keyframe_insert("location", frame=f); can.keyframe_insert("rotation_euler", frame=f)
    lib.set_interp(can, "LINEAR")


def floor_beads(ctx, n=26, seed=9, rmin=0.0035, rmax=0.016, name="FX_S4_FloorBead"):
    """Small water beads on the floor around the can base (condensation run-off)."""
    rnd = random.Random(seed)
    mat = s01.mat_water_drop(name + "_MAT")
    me = bpy.data.meshes.new(name)
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=20, v_segments=10, radius=1.0)
    bm.to_mesh(me); bm.free(); me.shade_smooth()
    beads = []
    for k in range(n):
        a = rnd.uniform(0, 2 * math.pi)
        rr = lib.CAN_R + rnd.uniform(rmin, rmax)
        r = rnd.uniform(0.0006, 0.0018)
        o = bpy.data.objects.new(f"{name}{k:02d}", me); ctx.sc.collection.objects.link(o)
        lib.link(o, mat)
        o.location = (rr * math.cos(a), rr * math.sin(a), r * 0.30)
        o.scale = (r * 1.4, r * 1.25, r * 0.55)
        beads.append(o)
    return beads


TAB_OPEN = 1.15             # = shots.s03.TAB_OPEN (end pose of shot 3)
P4_S4 = dict(key=dict(dist=0.62, side=0.85, front=0.55, up=0.40, size=(0.55, 0.70), gain=2.5),
             rims=dict(dist=0.42, spread=0.55, up=0.10, gain=1.0),     # 4b: spread 0.75 -> 0.55, up 0.35 -> 0.10
             strip=dict(dist=0.34, side=0.9, front=0.35, gain=3.0))
# phase 4b (peach rim): the two 10 x 50 cm rim strips outlined the whole silhouette evenly and their diffuse share
# lit the frost / ink edges into a soft peach glow that the bloom then spread into a halo (f355). One small hard
# specular rim behind camera-right instead (s01.p4b_rim), and the bloom only catches the charged cone lines.
# r2: 2.5 x 14 cm at 16x (was 3.5 x 26 cm at 12x: still an even full-height band at f335): a short hot source whose
# mirror image is brightest near the shoulder and breaks up down the curve
P4B_S4 = dict(rim=dict(keep="LGT_Rim_Orange_R", off="LGT_Rim_Orange_L", shape="RECTANGLE", size=(0.025, 0.14),
                       radiance=16.0),
              bloom=dict(threshold=18.0, strength=0.8, size=0.5, source="emission"))   # was 1.0 / 0.6 on the whole image


def lid_exclude(x, y):
    """Keep condensation off the tab/rivet and the opening (same footprint as shot 3)."""
    if abs(x) < 0.0095 and -0.0075 < y < 0.0195:
        return True
    return abs(x) < 0.0085 and -0.0205 < y < -0.001


def cold_can(ctx, density, trails=10):
    """The same cold, sweating can as shots 1-3 (frost melted back to the edges in shot 2).
    trails: wet run-off trails above big drops (phase 4b: shot 7 passes 0, the 100 mm close-up read them as
    dark vertical grime streaks over the logo)."""
    s01.world_transmission_taupe()
    s01.add_condensation(ctx, seed=11, density=density, trails=trails, lid_exclude=lid_exclude)
    s01.add_frost_shell(ctx, clear_keys=[(0, 1.35)], haze=0.08)


def open_can(ctx):
    """Opened can (end state of shot 3): tab lifted, dark tear-drop opening in the lid."""
    ctx.tab.animation_data_clear()
    ctx.tab.rotation_euler.x = TAB_OPEN
    try:                                            # reuse shot 3's exact opening outline
        from shots import s03
        me, loc = s03._flat_poly("FX_Opening", [(x * 0.97, y) for x, y in s03._teardrop()], s01.LID_Z + 0.00006)
    except Exception:                               # fallback: simple tear-drop
        import numpy as np
        pts = []
        for i in range(48):
            t = 2 * math.pi * i / 48; u = (1 - math.cos(t)) / 2
            pts.append((0.0062 * math.sin(t) * (0.35 + 0.65 * u ** 0.6), -0.0026 - 0.016 * u))
        V = [(0.0, -0.0106, 0.0)] + [(x, y, 0.0) for x, y in pts]
        F = [(0, 1 + i, 1 + (i + 1) % 48) for i in range(48)]
        me, loc = s01.mesh_from_arrays("FX_Opening", np.array(V), np.array(F)), (0.0, 0.0, s01.LID_Z + 0.00006)
    o = s01.new_obj(ctx, "FX_Opening", me); s01.parent_to_can(ctx, o); o.location = loc
    lib.link(o, lib.mat_simple("MAT_Opening", (0.05, 0.018, 0.006), rough=0.12))   # dark amber drink inside
    return o


# ---------------------------------------------------------------- shot 4
def build(ctx):
    s, e, _ = lib.SHOT_TABLE[4]           # 300, 360
    sc = ctx.sc

    cold_can(ctx, density=0.85)
    beads = floor_beads(ctx)
    open_can(ctx)

    # ---- charge streak along the Mach-cone lines (label v: 0 bottom .. 1 apex)
    charge_label(
        sweeps=[
            # the front half of the can shows label v 0.5..1: spend the sweep time there
            dict(keys=[(306, 0.30), (312, 0.50), (332, 1.10)], amp=[(305, 0.0), (308, 16.0), (328, 20.0), (334, 0.0)],
                 w=0.05, tw=0.10, fill=0.10),
            dict(keys=[(334, 0.40), (338, 0.55), (351, 1.10)], amp=[(333, 0.0), (335, 24.0), (347, 32.0), (352, 0.0)],
                 w=0.045, tw=0.16, fill=0.10),
        ],
        base_keys=[(s, 0.0), (314, 0.0), (334, 0.5), (348, 1.0), (352, 3.0), (e - 1, 12.0)],
        gain=12.0,
    )
    add_bloom(sc, **P4B_S4["bloom"])                 # 4b: only the charged cone lines bloom (no halo on the edges)
    # keep the charge ramp linear-ish between sweeps
    m = bpy.data.materials["MAT_Label_Print"]
    if m.node_tree.animation_data and m.node_tree.animation_data.action:
        for fc in lib._fcurves(m.node_tree.animation_data.action):
            if "S4_Pos" in fc.data_path:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"

    # charge energy leaking out behind the can: warm rim on the silhouette + glow pool on the floor
    ld = bpy.data.lights.new("LGT_S4_Charge", "POINT"); ld.color = (1.0, 0.40, 0.14); ld.shadow_soft_size = 0.02
    lo = bpy.data.objects.new("LGT_S4_Charge", ld); sc.collection.objects.link(lo)
    lo.location = (0.0, 0.07, 0.035)
    for f, w in [(s, 0.0), (320, 0.1), (340, 0.4), (352, 1.0), (e - 1, 3.0)]:
        ld.energy = w; ld.keyframe_insert("energy", frame=f)

    # ---- the can buzzes: barely at first, rattling hard by the end
    def amp(f):
        t = (f - s) / (e - 1 - s)
        return 0.05 + 1.25 * t ** 2.2
    buzz_keys(ctx, s, e, amp, seed=4)

    # floor beads dance with the rattle (second half)
    rnd = random.Random(21)
    for o in beads:
        z0 = o.location.z; sz = tuple(o.scale)
        for f in range(s, e):
            t = (f - s) / (e - 1 - s)
            h = 0.0 if t < 0.45 else abs(rnd.gauss(0, 1)) * 0.0012 * (t - 0.45) / 0.55
            o.location.z = z0 + h
            sq = 1.0 + (0.25 if h > 0.0004 else 0.0)
            o.scale = (sz[0] / math.sqrt(sq), sz[1] / math.sqrt(sq), sz[2] * sq)
            o.keyframe_insert("location", frame=f); o.keyframe_insert("scale", frame=f)
        lib.set_interp(o, "LINEAR")

    # ---- camera: 85 mm (phase 4, was 70 mm), low, fast push-in (accelerating), tight on the apex at the cut.
    # Same framing as the 70 mm move: every camera-to-aim offset (distance, height above/below the aim,
    # rumble jitter) is scaled by 85/70, so the can fills the frame by the same amount and is seen from the
    # same angle; the longer lens only flattens the perspective a little and narrows the background.
    LENS = 85.0
    K = LENS / 70.0
    cam, aim = lib.camera_rig(ctx, lens=LENS, fstop=8.0)
    cam.data.clip_start = 0.01
    # focus on the printed FRONT of the can (the aim sits on the axis, 26.5 mm behind the label: at the
    # end of the push-in that put the logo outside the depth of field). f/8: ~7 mm DOF at the 0.32 m close
    # end, so the logo / cone apex stay sharp while the set 2.3 m behind still falls far out of focus.
    foc = bpy.data.objects.new("CAM_S4_Focus", None); sc.collection.objects.link(foc)
    cam.data.dof.focus_object = foc
    rnd = random.Random(8)
    az = math.radians(-6.0)                       # straight onto the logo
    d0, d1 = 0.78 * K, 0.262 * K
    face = Vector((math.sin(az), -math.cos(az), 0.0))
    for f in range(s, e):
        t = (f - s) / (e - 1 - s)
        u = t ** 2.4 * 0.92 + 0.08 * t           # ease-in: slow creep, then rush in
        if f >= e - 3:                           # tiny settle in the last frames
            u = 1.0 - 0.004 * (e - 1 - f)
        dist = d0 + (d1 - d0) * u
        zc = 0.045 + 0.052 * u                   # low angle rising toward the apex height (70 mm values)
        za = 0.068 + 0.046 * u                   # aim moves from can centre up to the cone apex
        zc = za + (zc - za) * K                  # same view angle from the 85 mm distance
        jit = 0.00025 * t ** 3 * K               # the rumble reaches the camera (same angular size)
        cam.location = face * dist + Vector((0.0, 0.0, zc)) + Vector(
            (rnd.uniform(-jit, jit), 0, rnd.uniform(-jit, jit)))
        aim.location = (0.0, 0.0, za)
        foc.location = face * (lib.CAN_R + 0.0005) + Vector((0.0, 0.0, za))
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)
        foc.keyframe_insert("location", frame=f)
    lib.set_interp(cam, "LINEAR"); lib.set_interp(aim, "LINEAR"); lib.set_interp(foc, "LINEAR")

    # ---- phase 4 lighting (item 23), shot-local: big key softbox upper-left of the lens, the two peach rims
    # behind the can (edge separation against the set), ONE long vertical strip camera-right
    c_ref = face * d1 + Vector((0.0, 0.0, 0.10)); t_ref = Vector((0.0, 0.0, 0.08))
    s01.p4_key(c_ref, t_ref, **P4_S4["key"])
    s01.p4_rims(c_ref, t_ref, **P4_S4["rims"])
    s01.p4b_rim(**P4B_S4["rim"])                   # phase 4b: one small hard specular rim (camera-right)
    s01.p4_strip(c_ref, t_ref, off=("LGT_Strip_L",), **P4_S4["strip"])
