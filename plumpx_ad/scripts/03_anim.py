"""Stage 3: animation for all nine shots on one 864-frame timeline.

Run: python3 /home/user/Editrack/plumpx_ad/scripts/03_anim.py
In:  blend/02_scene.blend      Out: blend/03_anim.blend

Every move is a function of the frame number, eased, then baked to one key per frame.
Cameras switch through timeline markers. Liquids are procedural (no Mantaflow); the
bouncing spheres of shot 4 use Blender rigid bodies baked to keyframes.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import bmesh
from mathutils import Euler, Matrix, Vector

from common import *  # noqa: F401,F403

LOOK_EXPOSURE = -0.9        # the look-dev stills were a stop too bright next to the reference photo
Z0 = 0.1705                 # bottle base when it stands on the podium
LIFT = 0.30                 # how far it floats up
TILT = math.radians(12)
SLAB_BOX = (0.10, 0.80, 0.60, 0.72)


# ------------------------------------------------------------------ easing
def clamp01(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def ease(f, f0, f1):
    """Smootherstep 0..1 between two frames: zero speed and acceleration at both ends."""
    x = clamp01((f - f0) / float(f1 - f0))
    return x * x * x * (x * (x * 6 - 15) + 10)


def lerp(a, b, t):
    return a + (b - a) * t


def vlerp(a, b, t):
    return Vector(a).lerp(Vector(b), t)


def path(wps, f):
    """Catmull-Rom through (frame, vector) waypoints, at rest at the first and last one."""
    if f <= wps[0][0]:
        return Vector(wps[0][1])
    if f >= wps[-1][0]:
        return Vector(wps[-1][1])
    for i in range(len(wps) - 1):
        f0, f1 = wps[i][0], wps[i + 1][0]
        if f0 <= f <= f1:
            p0, p1 = Vector(wps[i][1]), Vector(wps[i + 1][1])
            m0 = Vector((0, 0, 0)) if i == 0 else (p1 - Vector(wps[i - 1][1])) / (f1 - wps[i - 1][0])
            m1 = Vector((0, 0, 0)) if i == len(wps) - 2 else (Vector(wps[i + 2][1]) - p0) / (wps[i + 2][0] - f0)
            h = f1 - f0
            t = (f - f0) / h
            return ((2 * t ** 3 - 3 * t ** 2 + 1) * p0 + (t ** 3 - 2 * t ** 2 + t) * h * m0 +
                    (-2 * t ** 3 + 3 * t ** 2) * p1 + (t ** 3 - t ** 2) * h * m1)


def drift(f, seed, amp):
    """Slow handheld wander, well under 0.3 degrees once divided by the subject distance."""
    return Vector((math.sin(f * 0.061 + seed) + 0.5 * math.sin(f * 0.149 + 2.1 * seed),
                   0.0,
                   math.sin(f * 0.053 + 1.7 * seed) + 0.5 * math.sin(f * 0.127 + 0.6 * seed))) * amp * 0.5


def key(ob, prop, value, f):
    setattr(ob, prop, value)
    ob.keyframe_insert(prop, frame=f)


def show_only(ob, ranges):
    """Render-visible only inside the given (first, last) frame ranges."""
    key(ob, "hide_render", True, 0)
    for a, b in ranges:
        key(ob, "hide_render", True, a - 1)
        key(ob, "hide_render", False, a)
        key(ob, "hide_render", False, b)
        key(ob, "hide_render", True, b + 1)
    ob.hide_viewport = False


def hide_in(ob, ranges):
    key(ob, "hide_render", False, 0)
    for a, b in ranges:
        key(ob, "hide_render", False, a - 1)
        key(ob, "hide_render", True, a)
        key(ob, "hide_render", True, b)
        if b < TOTAL_FRAMES:
            key(ob, "hide_render", False, b + 1)


# ------------------------------------------------------------ bottle + top
def bottle_state(f):
    """(location, tilt about Y, spin about own axis)."""
    lift = LIFT * ease(f, 100, 152) * (1 - ease(f, 676, 716))
    floating = ease(f, 110, 160) * (1 - ease(f, 676, 712))
    bob = 0.012 * math.sin(2 * math.pi * f / 96.0) * floating
    tilt = TILT * ease(f, 104, 162) if f <= 552 else 0.0
    if f <= 552:
        spin = 4 * math.pi * ease(f, 462, 552)
    else:
        spin = lerp(-0.44, 0.44, ease(f, 553, 672)) * (1 - ease(f, 673, 706))
    return Vector((0, 0, Z0 + lift + bob)), tilt, spin


def top_state(f):
    """Dropper in bottle space: (location, screw angle, lean). Shot 5 out, shot 6 back."""
    out_screw, out_lift, out_slide = ease(f, 361, 378), ease(f, 374, 394), ease(f, 388, 404)
    in_slide, in_lift, in_screw = ease(f, 458, 480), ease(f, 476, 500), ease(f, 496, 522)
    screw = out_screw - in_screw
    lift = out_lift - in_lift
    slide = out_slide - in_slide
    # it swings out to the left, over clean backdrop: in front of the glass slab the clear drop vanishes
    loc = Vector((-0.78 * slide, -0.25 * slide, 0.04 * screw + 0.66 * lift))
    return loc, -3 * math.pi * screw, math.radians(-7) * slide


# ---------------------------------------------------------------- builders
def make_drop(col, mat):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=0.05)
    for v in bm.verts:                      # teardrop: pinch the top
        if v.co.z > 0:
            k = 1 - 0.55 * (v.co.z / 0.05) ** 1.5
            v.co.x *= k; v.co.y *= k; v.co.z *= 1.45
    for fc in bm.faces:
        fc.smooth = True
    me = bpy.data.meshes.new("Serum_Drop"); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("Serum_Drop", me); col.objects.link(ob)
    ob.data.materials.append(mat)
    return ob


CROWN_PEAKS = 10
BEAD_R = 0.02


def make_bead(name, col, mat):
    """Plain solid drop (the gel-sphere props carry inner air bubbles, wrong for a tiny bead)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=16, radius=BEAD_R)
    for fc in bm.faces:
        fc.smooth = True
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    me.materials.append(mat)
    ob["radius"] = BEAD_R
    return ob


def crown_peaks():
    rnd = random.Random(11)
    return [(2 * math.pi * (i + rnd.uniform(-0.22, 0.22)) / CROWN_PEAKS, rnd.uniform(0.62, 1.18)) for i in range(CROWN_PEAKS)]


def crown_tip(th, h):
    """Unit-space position of a peak tip (matches make_crown)."""
    return Vector((1.0 * math.cos(th), 1.0 * math.sin(th), 0.60 + 0.72 * h))


def make_crown(col, mat, seg=180, rings=18):
    """Crown splash, unit size: a bowl-shaped wall, thick at the foot, thin toward a beaded rim that
    rises into uneven fingers."""
    peaks = crown_peaks()
    verts, faces = [], []
    prof_n = rings * 2
    for i in range(seg):
        th = 2 * math.pi * i / seg
        pk = 0.0
        for (pt, ph) in peaks:
            d = (th - pt + math.pi) % (2 * math.pi) - math.pi
            pk += ph * math.exp(-(d / 0.15) ** 2)
        ring = []
        for side in (1, -1):
            order = range(rings) if side == 1 else range(rings - 1, -1, -1)
            for k in order:
                s = k / (rings - 1)
                R = 0.58 + 0.42 * s ** 0.75                                   # flares outward like a bowl
                H = -0.03 + 0.63 * s + 0.72 * pk * s ** 3                     # fingers grow out of the rim
                t = 0.13 * (1 - 0.72 * s) + 0.085 * math.exp(-((1 - s) / 0.09) ** 2) * (0.55 + 0.6 * min(pk, 1.2))
                r = R + side * t / 2
                ring.append((r * math.cos(th), r * math.sin(th), H + (0.035 if s == 1 and side == 1 else 0)))
        verts += ring
    for i in range(seg):
        j = (i + 1) % seg
        for k in range(prof_n):
            k2 = (k + 1) % prof_n
            faces.append((i * prof_n + k, j * prof_n + k, j * prof_n + k2, i * prof_n + k2))
    ob = new_object("Splash_Crown", verts, faces, col)
    ob.data.materials.append(mat)
    return ob


def make_jet(col, mat):
    """The column that rebounds from the middle of the crater (unit height)."""
    prof = [(0.0, 1.0)] + [(0.16 * math.sin(math.radians(a)), 0.84 + 0.16 * math.cos(math.radians(a))) for a in range(15, 151, 15)]
    prof += [(0.075, 0.66), (0.085, 0.45), (0.11, 0.25), (0.18, 0.10), (0.36, 0.02), (0.60, 0.0), (0.0, 0.0)]
    verts, faces, seg = [], [], 40
    rows = []
    for (r, z) in prof:
        if r == 0.0:
            rows.append([len(verts)]); verts.append((0, 0, z)); continue
        rows.append(list(range(len(verts), len(verts) + seg)))
        verts += [(r * math.cos(2 * math.pi * j / seg), r * math.sin(2 * math.pi * j / seg), z) for j in range(seg)]
    for a, b in zip(rows[:-1], rows[1:]):
        if len(a) == 1:
            faces += [(a[0], b[j], b[(j + 1) % seg]) for j in range(seg)]
        elif len(b) == 1:
            faces += [(a[j], b[0], a[(j + 1) % seg]) for j in range(seg)]
        else:
            faces += [(a[j], b[j], b[(j + 1) % seg], a[(j + 1) % seg]) for j in range(seg)]
    ob = new_object("Splash_Jet", verts, faces, col)
    ob.data.materials.append(mat)
    return ob


RIBBON_R = 0.034


def ribbon_point(t):
    a = -0.6 + t * 2 * math.pi * 3.1
    r = 0.305 + 0.022 * math.sin(t * 13.0) - 0.07 * t
    return Vector((r * math.cos(a), r * math.sin(a), -0.06 + 1.14 * t + 0.02 * math.sin(t * 29.0)))


def ribbon_width(t):
    """Thick-and-thin like a pulled thread of serum, never a constant tube."""
    w = 0.80 + 0.26 * math.sin(t * 31.0 + 0.7) + 0.16 * math.sin(t * 73.0) + 0.10 * math.sin(t * 151.0 + 2.0)
    return max(0.34, w) * (0.35 + 0.65 * min(1.0, t / 0.04, (1 - t) / 0.04))


def make_ribbon(col, mat, n=420):
    cu = bpy.data.curves.new("Serum_Ribbon", "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = RIBBON_R; cu.bevel_resolution = 8; cu.use_fill_caps = True
    cu.bevel_factor_mapping_start = cu.bevel_factor_mapping_end = "SPLINE"
    sp = cu.splines.new("POLY")
    sp.points.add(n - 1)
    pts = [ribbon_point(i / (n - 1)) for i in range(n)]
    for i, p in enumerate(pts):
        sp.points[i].co = (p.x, p.y, p.z, 1.0)
        sp.points[i].radius = ribbon_width(i / (n - 1))
    ob = bpy.data.objects.new("Serum_Ribbon", cu); col.objects.link(ob)
    cu.materials.append(mat)
    cum = [0.0]
    for p0, p1 in zip(pts[:-1], pts[1:]):
        cum.append(cum[-1] + (p1 - p0).length)

    def at(frac):
        """Point and tangent at a fraction of the ribbon's length."""
        d = c01f(frac) * cum[-1]
        i = min(n - 2, max(0, next((k for k, c in enumerate(cum) if c >= d), n - 1) - 1))
        u = (d - cum[i]) / max(1e-9, cum[i + 1] - cum[i])
        return pts[i].lerp(pts[i + 1], u), (pts[i + 1] - pts[i]).normalized(), ribbon_width((i + u) / (n - 1))
    return ob, at


def c01f(x):
    return 0.0 if x < 0 else 1.0 if x > 1 else x


def add_ripple_nodes():
    """Ring ripple on the water film, driven by four keyed values."""
    nt = bpy.data.materials["MAT_FloorWet"].node_tree
    N, L = nt.nodes, nt.links

    def val(name, v=0.0):
        n = N.new("ShaderNodeValue"); n.name = n.label = name; n.outputs[0].default_value = v
        return n

    def m(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for sock, v in ((n.inputs[0], a), (n.inputs[1], b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                sock.default_value = v
            else:
                L.new(v, sock)
        return n.outputs[0]
    cx, cy, rad, amp = val("RIPPLE_CX"), val("RIPPLE_CY"), val("RIPPLE_R"), val("RIPPLE_A")
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L.new(tc.outputs["Object"], sep.inputs[0])
    dx, dy = m("SUBTRACT", sep.outputs["X"], cx.outputs[0]), m("SUBTRACT", sep.outputs["Y"], cy.outputs[0])
    r = m("SQRT", m("ADD", m("MULTIPLY", dx, dx), m("MULTIPLY", dy, dy)))
    ph = m("SUBTRACT", r, rad.outputs[0])
    wave = m("SINE", m("MULTIPLY", ph, 2 * math.pi / 0.11))
    q = m("DIVIDE", ph, 0.16)
    env = m("POWER", 2.718281828, m("MULTIPLY", m("MULTIPLY", q, q), -1.0))
    h = m("MULTIPLY", m("MULTIPLY", wave, env), amp.outputs[0])
    L.new(h, N["FLOOR_HEIGHT_SUM"].inputs[1])
    return cx, cy, rad, amp


RIPPLES = [  # (first frame, last frame, centre, start radius, end radius, peak amplitude)
    (100, 172, (0.0, 0.0), 0.36, 2.4, 3.0),
    (428, 500, None, 0.05, 1.9, 3.4),        # centre filled in with the drop impact point
    (708, 790, (0.0, 0.0), 0.36, 2.6, 3.0),
]


def ripple_state(f):
    for (a, b, c, r0, r1, peak) in RIPPLES:
        if a <= f <= b:
            u = (f - a) / float(b - a)
            return c[0], c[1], lerp(r0, r1, 1 - (1 - u) ** 2), peak * min(1.0, u * 8) * (1 - u) ** 1.5
    return 0.0, 0.0, 0.0, 0.0


def add_gel_drip(gel):
    """Shape key that stretches each serum finger downward: the slow drip."""
    gel.shape_key_add(name="Basis")
    sk = gel.shape_key_add(name="Drip")
    fingers = [list(x) for x in gel["fingers"]]
    amounts = [0.13, 0.17, 0.11, 0.10]
    for i, v in enumerate(gel.data.vertices):
        co = v.co
        for (fx, zt, ztip, neck, bulb), d in zip(fingers, amounts):
            top = zt - 0.22
            if abs(co.x - fx) < 0.115 and co.z < top:
                sk.data[i].co.z = co.z - d * clamp01((top - co.z) / (top - ztip))
                break
    key(sk, "value", 0.0, 1)
    key(sk, "value", 1.0, TOTAL_FRAMES)


# ---------------------------------------------------------------- cameras
def new_camera(name, col, lens, fstop_real, parent=None):
    c = bpy.data.cameras.new(name)
    c.lens = lens; c.sensor_width = 36.0; c.clip_start = 0.02; c.clip_end = 100.0
    c.dof.use_dof = True; c.dof.aperture_fstop = fstop_real / 10.0
    cam = bpy.data.objects.new(name, c); col.objects.link(cam)
    tgt = bpy.data.objects.new(name + "_Target", None); col.objects.link(tgt)
    foc = bpy.data.objects.new(name + "_Focus", None); col.objects.link(foc)
    for e in (tgt, foc):
        e.empty_display_size = 0.05
    con = cam.constraints.new("TRACK_TO")
    con.target = tgt; con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"
    c.dof.focus_object = foc
    if parent:
        for o in (cam, tgt, foc):
            set_parent(o, parent)
    return cam, tgt, foc


def bottle_front(f, h=0.36):
    """World point on the label at height h above the base, following lift, tilt and spin."""
    loc, tilt, spin = bottle_state(f)
    return loc + Euler((0, tilt, 0)).to_matrix() @ Vector((0, -BODY_R * MM, h))


def cam_rig(f):
    """shot -> (camera location, target, focus point) for frame f (world space; shot 3 is bottle space)."""
    b_loc, b_tilt, _ = bottle_state(f)
    mid = b_loc + Vector((0, 0, 0.50))
    out = {}
    # 1: slow push-in on the podium
    t = ease(f, 1, 100)
    out[1] = (vlerp((0, -9.6, 1.66), (0, -7.3, 1.47), t), Vector((0, 0, 0.66)), bottle_front(f))
    # 2: low three-quarter view that rises with the bottle
    t = ease(f, 92, 172)
    out[2] = (vlerp((1.25, -6.9, 1.05), (0.85, -6.5, 1.32), t), Vector((0, 0, 0.60)) + Vector((0, 0, b_loc.z - Z0)) * 0.85,
              bottle_front(f))
    # 3: macro glide in bottle space: shoulder -> BE CLINICAL -> PlumpX Serum
    cam3 = path([(165, (-0.78, -0.92, 0.84)), (214, (-0.50, -1.20, 0.62)), (252, (-0.27, -1.40, 0.46)), (268, (-0.26, -1.41, 0.455))], f)
    tgt3 = path([(165, (0.03, -0.13, 0.615)), (214, (0.115, -0.165, 0.50)), (252, (0.085, -0.165, 0.337)), (268, (0.085, -0.165, 0.335))], f)
    out[3] = (cam3, tgt3, Vector((0.0, -BODY_R * MM + 0.004, tgt3.z)))
    # 4: floor level, looking past the swelling sphere to the bouncing ones
    t = ease(f, 262, 364)
    out[4] = (vlerp(S4_CAM0, S4_CAM1, t), Vector(S4_TGT),
              vlerp((-0.6, -1.4, 0.25), Vector(PLUMP_POS) + Vector((0, 0, 0.12)), ease(f, 292, 322)))   # rack focus
    # 5: dropper lifts, then the frame sinks with the falling drop
    t = ease(f, 390, 450)
    out[5] = (vlerp((-0.55, -6.4, 1.50), (-0.70, -5.0, 0.75), t), vlerp((-0.45, 0, 1.24), (-0.80, 0, 0.45), t),
              vlerp(mid + Vector((0, -0.17, 0.3)), Vector((-0.75, -0.25, 0.30)), ease(f, 392, 410)))
    # 6: slow orbit around the spinning bottle
    a = lerp(-0.34, 0.30, ease(f, 452, 556))
    out[6] = (Vector((6.4 * math.sin(a), -6.4 * math.cos(a), 1.30)), mid + Vector((0, 0, 0.02 + 0.22 * (1 - ease(f, 470, 508)))),
              mid + Vector((0, -0.17, 0)))
    # 7: clean backdrop, bottle on the right third
    t = ease(f, 548, 676)
    out[7] = (vlerp((-0.60, -6.7, 1.12), (-0.52, -6.5, 1.12), t), Vector((-0.50, 0, 0.99)), mid + Vector((0, -0.17, 0)))
    # 8 + 9: end card framing, tiny push-in
    t = ease(f, 668, 830)
    out[8] = (vlerp((0.50, -7.7, 1.49), (0.50, -7.35, 1.47), t), Vector((0.50, 0, 0.66 + 0.5 * (b_loc.z - Z0))), bottle_front(f))
    return out


CAM_SPECS = {1: (90, 8.0), 2: (85, 5.6), 3: (100, 14.0), 4: (40, 8.0), 5: (65, 5.6), 6: (65, 5.6), 7: (85, 5.6), 8: (90, 8.0)}
PLUMP_POS = (-1.22, -2.0, 0.0)
# shot 4 looks down a little: at floor level the wet floor only mirrors the lights and reads white
S4_CAM0, S4_CAM1, S4_TGT = (-1.32, -5.15, 0.93), (-1.18, -4.95, 0.98), (-0.75, -0.8, 0.52)


# -------------------------------------------------------------- rigid bodies
def bake_drop_spheres(scene, col, liquids):
    """Shot 4: spheres fall and bounce with Blender's rigid body solver, baked to keys."""
    a, b = SHOTS[4]
    srcs = ["GelSphere_01", "GelSphere_03", "GelSphere_00", "GelSphere_02", "GelSphere_04", "GelSphere_11", "GelSphere_10"]
    starts = [(-1.90, -1.50, 1.9), (-0.45, -1.90, 2.7), (-0.20, -1.20, 2.2), (-1.50, -0.90, 3.3),
              (-0.75, -1.40, 3.9), (0.20, -1.50, 2.9), (-1.85, -2.30, 4.4)]
    drops = []
    for i, (src, st) in enumerate(zip(srcs, starts)):
        o = bpy.data.objects[src].copy()
        o.animation_data_clear()
        o.name = f"DropSphere_{i:02d}"
        col.objects.link(o); liquids.objects.link(o)
        o.location = st; o.rotation_euler = (i, i * 0.5, 0); o.scale = (1.4, 1.4, 1.4)
        o.hide_render = False
        drops.append(o)
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
    me = bpy.data.meshes.new("RB_Floor"); bm.to_mesh(me); bm.free()
    floor = bpy.data.objects.new("RB_Floor", me); col.objects.link(floor)
    floor.scale = (24, 24, 1.0); floor.location = (0, 0, -0.5); floor.hide_render = True
    podium = bpy.data.objects["Podium"]

    scene.frame_set(a)
    bpy.ops.rigidbody.world_add()
    rbw = scene.rigidbody_world
    rbw.point_cache.frame_start = a; rbw.point_cache.frame_end = b + 14
    rbw.substeps_per_frame = 20; rbw.solver_iterations = 20
    vl = bpy.context.view_layer

    def add(ob, kind, shape):
        for o in vl.objects:
            o.select_set(False)
        ob.select_set(True); vl.objects.active = ob
        bpy.ops.rigidbody.object_add(type=kind)
        rb = ob.rigid_body
        rb.collision_shape = shape; rb.restitution = 0.66; rb.friction = 0.35
        rb.use_margin = True; rb.collision_margin = 0.0
        return rb
    add(floor, "PASSIVE", "BOX")
    add(podium, "PASSIVE", "CONVEX_HULL")
    for o in drops:
        rb = add(o, "ACTIVE", "SPHERE")
        rb.mass = (o["radius"] / 0.05) ** 3; rb.linear_damping = 0.03; rb.angular_damping = 0.25
    # Step the solver frame by frame and copy each pose to keys ourselves
    # (the bake_to_keyframes operator needs a UI context, which headless bpy lacks).
    poses = {o.name: [] for o in drops}
    for f in range(a, b + 13):
        scene.frame_set(f)
        dg = bpy.context.evaluated_depsgraph_get()
        for o in drops:
            mw = o.evaluated_get(dg).matrix_world
            poses[o.name].append((f, mw.translation.copy(), mw.to_euler()))
    for o in vl.objects:
        o.select_set(False)
    for o in drops + [floor, podium]:
        o.select_set(True); vl.objects.active = o
        bpy.ops.rigidbody.object_remove()
        o.select_set(False)
    bpy.ops.rigidbody.world_remove()
    bpy.data.objects.remove(floor)
    for o in drops:
        prev = None
        for f, loc, rot in poses[o.name]:
            if prev is not None:
                rot.make_compatible(prev)
            prev = rot
            key(o, "location", loc, f)
            key(o, "rotation_euler", rot, f)
        zs = [p[1].z for p in poses[o.name]]
        print(f"  {o.name}: r={o['radius']:.3f} start z={zs[0]:.2f} min z={min(zs):.3f} end z={zs[-1]:.3f}")
    for o in drops:
        show_only(o, [(a, b)])
    return drops


# --------------------------------------------------------------------- main
def main():
    open_blend("02_scene.blend")
    scene = bpy.context.scene
    D = bpy.data.objects
    col = get_collection("COL_Anim")
    liquids = bpy.data.collections["COL_LiquidLit"]
    serum = bpy.data.materials["MAT_Serum"]
    bottle, top = D["BOTTLE"], D["TOP"]
    bottle.rotation_mode = "ZYX"          # spin about its own axis first, then the tilt

    # ---- static builds
    drop = make_drop(col, serum)
    crown = make_crown(col, serum)
    ribbon, ribbon_at = make_ribbon(col, serum)
    ribbon_rig = bpy.data.objects.new("Ribbon_Rig", None); col.objects.link(ribbon_rig)
    ribbon_rig.rotation_mode = "ZYX"
    set_parent(ribbon, ribbon_rig)
    jet = make_jet(col, serum)
    liquids.objects.link(jet)
    rib_beads = []                       # head, tail, then drips thrown off the ribbon
    for i in range(18):
        bd = make_bead(f"Ribbon_Bead_{i:02d}", col, serum); liquids.objects.link(bd)
        set_parent(bd, ribbon_rig)
        rib_beads.append(bd)
    plump = D["GelSphere_03"].copy(); plump.name = "PlumpSphere"; col.objects.link(plump)
    beads = []
    for i in range(CROWN_PEAKS):
        beads.append(make_bead(f"Splash_Bead_{i:02d}", col, serum))
    jet_drop = make_bead("Splash_JetDrop", col, serum); liquids.objects.link(jet_drop)
    for o in [drop, crown, ribbon, plump] + beads:
        liquids.objects.link(o)
    cxn, cyn, radn, ampn = add_ripple_nodes()
    add_gel_drip(D["Slab_Gel"])
    drops = bake_drop_spheres(scene, col, liquids)

    # ---- cameras and markers
    col_cam = bpy.data.collections["COL_Cameras"]
    cams = {}
    for s, (lens, fstop) in CAM_SPECS.items():
        cams[s] = new_camera(f"CAM_S{s}", col_cam, lens, fstop, parent=bottle if s == 3 else None)
    for s, (a, b) in SHOTS.items():
        mk = scene.timeline_markers.new(f"S{s}", frame=a)
        mk.camera = cams[min(s, 8)][0]

    # ---- sphere arcs: each one swings around the bottle axis on a path that clears the slab
    spheres = [D[f"GelSphere_{i:02d}"] for i in range(20)]
    arcs = []
    for i, o in enumerate(spheres):
        p = o.location.copy(); r = o["radius"]
        best = 0.0
        for amp in (1.15, -1.15, 0.8, -0.8, 0.5, -0.5, 0.3, -0.3):
            ok = True
            for k in range(41):
                q = Matrix.Rotation(amp * k / 40.0, 3, "Z") @ p
                if SLAB_BOX[0] - r - 0.06 < q.x < SLAB_BOX[1] + r + 0.06 and SLAB_BOX[2] - r - 0.06 < q.y < SLAB_BOX[3] + r + 0.3:
                    ok = False
                    break
            if ok:
                best = amp
                break
        arcs.append((p, best, random.Random(i).uniform(0, 6.28), 110 + 13 * (i % 5), tuple(o.rotation_euler)))

    # ---- bake everything, one key per frame
    impact = None
    drop_tip = {}
    for f in range(0, TOTAL_FRAMES + 2):
        loc, tilt, spin = bottle_state(f)
        key(bottle, "location", loc, f)
        key(bottle, "rotation_euler", (0.0, tilt, spin), f)
        tl, screw, lean = top_state(f)
        key(top, "location", tl, f)
        key(top, "rotation_euler", (0.0, lean, screw), f)
        if 396 <= f <= 412:                    # where the pipette tip is while the drop forms
            m = (Matrix.Translation(loc) @ Euler((0, tilt, spin), "ZYX").to_matrix().to_4x4()
                 @ Matrix.Translation(tl) @ Euler((0, lean, screw)).to_matrix().to_4x4())
            drop_tip[f] = m @ Vector((0, 0, 0.19))
        key(ribbon_rig, "location", loc, f)
        key(ribbon_rig, "rotation_euler", (0.0, tilt, -1.6 * math.pi * ease(f, 462, 552)), f)

        swing = math.sin(math.pi * ease(f, 108, 650))
        for o, (p, amp, ph, per, rot0) in zip(spheres, arcs):
            q = Matrix.Rotation(amp * swing, 3, "Z") @ p
            q.z += 0.035 * math.sin(2 * math.pi * f / per + ph)
            q.x += 0.012 * math.sin(2 * math.pi * f / (per * 1.7) + 2 * ph)
            key(o, "location", q, f)
            key(o, "rotation_euler", (rot0[0] + f * 0.004, rot0[1], rot0[2] + f * 0.006), f)

        rig = cam_rig(f)
        for s, (cam, tgt, foc) in cams.items():
            a, b = SHOTS[s][0], SHOTS[9][1] if s == 8 else SHOTS[s][1]
            if a - 2 <= f <= b + 2:
                c_loc, c_tgt, c_foc = rig[s]
                dist = (c_tgt - c_loc).length
                key(cam, "location", c_loc, f)
                key(tgt, "location", c_tgt + drift(f, s * 1.3, dist * 0.0022), f)
                key(foc, "location", c_foc, f)

    # ---- shot 5: drop forms on the pipette, falls in slow motion, crown splash
    tip_end = drop_tip[410]
    impact = Vector((tip_end.x, tip_end.y, 0.0))
    RIPPLES[1] = (428, 500, (impact.x, impact.y), 0.05, 1.9, 3.4)
    for f in range(396, 430):
        if f <= 410:
            g = ease(f, 398, 410)
            key(drop, "location", drop_tip[f] - Vector((0, 0, 0.04 * g)), f)
            key(drop, "scale", (0.25 + 0.75 * g,) * 3, f)
        else:
            u = (f - 410) / 18.0                 # 18 frames for a 13 cm fall: about 4x slow motion
            key(drop, "location", Vector((tip_end.x, tip_end.y, lerp(tip_end.z - 0.04, 0.04, u * u))), f)
            key(drop, "scale", (1 - 0.12 * u, 1 - 0.12 * u, 1 + 0.30 * u), f)
    show_only(drop, [(399, 427)])
    peaks = crown_peaks()
    bead_r = beads[0]["radius"]

    def crown_scale(f):
        u = clamp01((f - 428) / 30.0)
        grow = 1 - (1 - min(1.0, u * 1.5)) ** 2.2
        rise = math.sin(math.pi * min(1.0, u * 1.12)) ** 0.75 if u < 0.89 else 0.0
        return 0.07 + 0.25 * grow, max(0.004, 0.25 * rise)
    DETACH = 439
    for f in range(426, 476):
        sx, sz = crown_scale(f)
        key(crown, "location", impact, f)
        key(crown, "scale", (sx, sx, sz), f)
        dsx, dsz = crown_scale(DETACH)
        vx, vz = crown_scale(DETACH)[0] - crown_scale(DETACH - 1)[0], crown_scale(DETACH)[1] - crown_scale(DETACH - 1)[1]
        for bd, (pt, ph) in zip(beads, peaks):
            tip = crown_tip(pt, ph)
            sc = (0.019 + 0.012 * ph) / bead_r
            if f <= DETACH:                      # the bead rides the tip of its finger
                pos = impact + Vector((tip.x * sx, tip.y * sx, tip.z * sz))
            else:                                # then pinches off and flies on
                t = f - DETACH
                p0 = Vector((tip.x * dsx, tip.y * dsx, tip.z * dsz))
                vel = Vector((tip.x * (vx + 0.006), tip.y * (vx + 0.006), tip.z * vz + 0.010 + 0.006 * ph))
                pos = impact + p0 + vel * t + Vector((0, 0, -0.0026 * t * t))
            key(bd, "location", Vector((pos.x, pos.y, max(-0.2, pos.z))), f)
            key(bd, "scale", (sc,) * 3, f)
        # rebound jet from the middle of the crater, with one drop pinching off the top
        ju = clamp01((f - 446) / 26.0)
        jh = 0.36 * math.sin(math.pi * ju) ** 0.9
        key(jet, "location", impact, f)
        key(jet, "scale", (0.30 * (0.55 + 0.45 * math.sin(math.pi * ju)), 0.30 * (0.55 + 0.45 * math.sin(math.pi * ju)), max(0.003, jh)), f)
        jt = f - 457
        jz = 0.33 + 0.022 * jt - 0.0024 * jt * jt if jt >= 0 else jh * 0.9
        key(jet_drop, "location", impact + Vector((0, 0, max(-0.2, jz))), f)
        key(jet_drop, "scale", (0.036 / bead_r,) * 3, f)
    show_only(crown, [(428, 458)])
    show_only(jet, [(447, 471)])
    show_only(jet_drop, [(455, 474)])
    for bd in beads:
        show_only(bd, [(432, 462)])

    # ---- ripples (after the impact point is known)
    for f in range(0, TOTAL_FRAMES + 2):
        x, y, r, a = ripple_state(f)
        for node, v in ((cxn, x), (cyn, y), (radn, r), (ampn, a)):
            node.outputs[0].default_value = v
            node.outputs[0].keyframe_insert("default_value", frame=f)

    # ---- shot 6 ribbon: runs up the spiral, then lets go from the bottom; beads at both ends, drips thrown off
    cu = ribbon.data
    rb = rib_beads[0]["radius"]
    rnd = random.Random(8)
    drips = [(rnd.uniform(0.08, 0.92), rnd.uniform(0.35, 0.8), rnd.uniform(-1, 1)) for _ in rib_beads[2:]]
    head_at = lambda fr: ease(fr, 464, 504)
    tail_at = lambda fr: ease(fr, 508, 548)
    release = []
    for (frac, size, side) in drips:           # a drip leaves when the head passes its place on the ribbon
        release.append(next(fr for fr in range(464, 506) if head_at(fr) >= frac))
    for f in range(462, 552):
        e, st = head_at(f), tail_at(f)
        cu.bevel_factor_end = e; cu.bevel_factor_start = st
        cu.keyframe_insert("bevel_factor_end", frame=f); cu.keyframe_insert("bevel_factor_start", frame=f)
        for bd, frac, k in ((rib_beads[0], e, 1.75), (rib_beads[1], st, 1.25)):
            pnt, tan, w = ribbon_at(frac)
            key(bd, "location", pnt, f)
            key(bd, "scale", (RIBBON_R * w * k / rb,) * 3, f)
        for bd, (frac, size, side), f0 in zip(rib_beads[2:], drips, release):
            pnt, tan, w = ribbon_at(frac)
            t = max(0, f - f0)
            out = Vector((pnt.x, pnt.y, 0)).normalized()
            pos = pnt + tan * 0.010 * t + out * (0.006 + 0.004 * side) * t + Vector((0, 0, 0.004 * t - 0.0011 * t * t))
            sc = RIBBON_R * size / rb * (1.0 if t < 26 else max(0.0, 1 - (t - 26) / 8.0))
            key(bd, "location", pos, f)
            key(bd, "scale", (max(1e-4, sc),) * 3, f)
    show_only(ribbon, [(466, 546)])
    show_only(rib_beads[0], [(466, 506)])
    show_only(rib_beads[1], [(509, 546)])
    for bd, f0 in zip(rib_beads[2:], release):
        show_only(bd, [(f0 + 1, min(551, f0 + 34))])

    # ---- shot 4: the sphere that swells (plump), rice and licorice tumbling past the lens
    a4, b4 = SHOTS[4]
    r0 = plump["radius"]
    for f in range(a4 - 1, b4 + 2):
        sc = lerp(0.95, 1.75, ease(f, 286, 352))
        key(plump, "location", (PLUMP_POS[0], PLUMP_POS[1], r0 * sc), f)
        key(plump, "scale", (sc,) * 3, f)
        key(plump, "rotation_euler", (0.3, 0.0, f * 0.01), f)
    show_only(plump, [(a4, b4)])
    bpy.data.collections["COL_Ingredients"].hide_render = False
    c0 = (Vector(S4_CAM0) + Vector(S4_CAM1)) / 2
    fwd = (Vector(S4_TGT) - c0).normalized()
    right = fwd.cross(Vector((0, 0, 1))).normalized()
    up = right.cross(fwd)
    ing = sorted([o for o in D if o.name.startswith(("Rice_", "Licorice_"))], key=lambda o: o.name)
    # Paths are laid out on screen (0..1 across, 0..1 up) and then placed at the prop's depth, so that nothing
    # crosses the copy (top left, on from frame 284) or the bottle. Three kinds of path:
    #   "early"  falls down the left and is below the copy before it appears
    #   "column" falls between the copy and the bottle, or to the right of the bottle
    #   "side"   comes in from the left edge under the copy and drops away to the lower right
    TXT_R, TXT_BOTTOM = 0.365, 0.745          # right edge and lower edge of the copy block (screen fractions)
    BOT_L, BOT_R = 0.615, 0.725               # the bottle's sides in this shot
    fall = lambda u: 0.55 * u + 0.45 * u * abs(u)                  # speeds up as it falls
    for i, o in enumerate(ing):
        rr = random.Random(140 + i)
        kind = ("column", "side", "early", "side", "column", "side")[i % 6]
        near_focus = i % 3 == 0                         # a third fall near the focal plane and read clearly
        d = rr.uniform(1.75, 2.3) if near_focus else rr.uniform(0.85, 1.35)
        half_w, half_h = d * 0.45, d * 0.26             # half the frame at that depth (40 mm lens)
        m = (0.058 if o.name.startswith("Licorice") else 0.040) / (2 * half_w) + 0.022     # its size on screen + blur
        mv = m * 16 / 9
        if kind == "column":
            lo, hi = (TXT_R + m, BOT_L - m) if (rr.random() < 0.5 and BOT_L - TXT_R > 2 * m + 0.02) else (BOT_R + m, 0.97)
            sx0 = rr.uniform(lo, hi); dx = max(lo, min(hi, sx0 + rr.uniform(-0.03, 0.03))) - sx0
            t0 = a4 - 22 + rr.uniform(0, 86); dur = rr.uniform(52, 78) * (1.15 if near_focus else 1.0)
            scr = lambda u: (sx0 + dx * u, 1.175 - 1.35 * fall(u))
        elif kind == "early":
            sx0 = rr.uniform(0.04, 0.42); dx = rr.uniform(-0.03, 0.05); dur = rr.uniform(50, 70)
            u_clear = next(u / 200 for u in range(400) if 1.175 - 1.35 * fall(u / 200) < TXT_BOTTOM - mv)
            t0 = 281 - u_clear * dur - rr.uniform(0, 10)
            scr = lambda u: (sx0 + dx * u, 1.175 - 1.35 * fall(u))
        else:
            sy0 = rr.uniform(0.28, max(0.30, TXT_BOTTOM - mv - 0.04)); vx = min(rr.uniform(0.34, 0.62), BOT_L - m + 0.12)
            t0 = a4 - 8 + rr.uniform(0, 76); dur = rr.uniform(40, 60) * (1.15 if near_focus else 1.0)
            scr = lambda u: (-0.12 + vx * u, sy0 + 0.10 * u - (sy0 + 0.30) * u * u)
        axis = Vector((rr.uniform(-1, 1), rr.uniform(-1, 1), rr.uniform(-1, 1))).normalized(); sp = rr.uniform(0.07, 0.16)
        for f in range(a4 - 1, b4 + 2):
            sx, sy = scr((f - t0) / dur)
            pos = c0 + fwd * d + right * ((sx - 0.5) * 2 * half_w) + up * ((sy - 0.5) * 2 * half_h)
            key(o, "location", Vector((pos.x, pos.y, max(pos.z, 0.02))), f)
            key(o, "rotation_euler", tuple(axis * sp * f), f)
        show_only(o, [(a4, b4)])

    # ---- what each shot shows
    show_only(D["Bottle_Droplets"], [SHOTS[3]])
    for i, o in enumerate(spheres):
        if i in (12, 15):
            hide_in(o, [SHOTS[3], (SHOTS[7][0], TOTAL_FRAMES)])     # they would sit under the end-card copy
        else:
            hide_in(o, [SHOTS[3], SHOTS[7]])
    # the window gobo also throws a hard bright pane on the foreground floor; only shot 4 sees that area
    hide_in(D["LGT_Gobo_Window"], [SHOTS[4]])
    for n in ("Flag_L", "Flag_R", "LGT_Rim_Left"):   # they mirror in the wet floor as hard edges at this low angle
        fl = D[n]
        for fr, v in ((0, True), (SHOTS[4][0] - 1, True), (SHOTS[4][0], False), (SHOTS[4][1], False), (SHOTS[4][1] + 1, True)):
            fl.visible_glossy = v
            fl.keyframe_insert("visible_glossy", frame=fr)
    # ambient spheres that would hang right over the splash are taken out for shots 5 and 6
    for i, (o, (p0, amp, ph, per, rot0)) in enumerate(zip(spheres, arcs)):
        q = Matrix.Rotation(amp * math.sin(math.pi * ease(440, 108, 650)), 3, "Z") @ p0
        if abs(q.x - impact.x) < 0.45 and q.z < 0.9 and q.y < 1.0:      # in front of or behind it, as the camera sees it
            print("  hidden over the splash:", o.name)
            for a, b in ((SHOTS[5][0], SHOTS[6][1]),):
                key(o, "hide_render", True, a); key(o, "hide_render", True, b)
                if i not in (12, 15):
                    key(o, "hide_render", True, SHOTS[7][0] - 1)
    for n in ("Podium", "Glass_Slab", "Slab_Gel", "Slab_Gel_Bubbles"):
        hide_in(D[n], [SHOTS[7]])

    scene.frame_start, scene.frame_end = 1, TOTAL_FRAMES
    scene.render.use_motion_blur = True
    scene.render.motion_blur_shutter = 0.5
    scene.view_settings.exposure = LOOK_EXPOSURE
    scene.camera = cams[1][0]
    scene.frame_set(1)
    print("impact point:", tuple(round(v, 3) for v in impact))
    save_blend("03_anim.blend")


if __name__ == "__main__":
    main()
