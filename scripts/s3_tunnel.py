"""
s3_tunnel.py  -  Scene 3 (frames 216-335, pre-roll from 208 for the dissolve out of scene 2)
                 The honey resolves into hexagon cells and the camera flies down a honeycomb tunnel
                 toward a glowing meadow.

Usage:  python3 scripts/s3_tunnel.py -- --frames 216,276,335 --scale 50 --samples 20 [--save]

The tunnel is a Geometry Nodes instancer: one vertex per cell (position + 'rot' + 'variant' attributes,
computed here on a curved tube) -> Instance on Points with a handful of cell variants. ~4000 instances,
a few hundred faces each, so the fly-through stays light.
"""
import sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh
from mathutils import Vector, Euler, Matrix
from common import *
from assets import *

PRE, START, END = 208, 216, 335
TUBE_R, N_AROUND, LENGTH = 0.62, 30, 17.0
CELL_R = (2 * math.pi * TUBE_R / N_AROUND) / math.sqrt(3) * 1.02     # hex circumradius
ROW = 1.5 * CELL_R


def axis(u):
    """Tunnel centre line: a lazy S-curve so the exit drifts in frame."""
    return Vector((0.55 * math.sin(u * 0.33), u, 0.32 * math.sin(u * 0.21 + 1.0)))


def frame_at(u):
    p = axis(u)
    t = (axis(u + 0.01) - axis(u - 0.01)).normalized()
    up = Vector((0, 0, 1))
    side = t.cross(up).normalized()
    up2 = side.cross(t).normalized()
    return p, t, side, up2


def cell_variant(name, col, wax, honey, level, seed, cap=False):
    """One hex cell (wax = slot 0, honey = slot 1) as a single mesh, mouth along +Z."""
    rng = random.Random(seed)
    bm = bmesh.new()
    add_cell(bm, (0, 0, 0), CELL_R, 0.013, 0.17, rng, jitter=0.06)
    nw = len(bm.faces)
    if level is not None:
        add_cell_honey(bm, (0, 0, 0), CELL_R - 0.012, 0.17, level, rng, bulge=(0.006 if cap else -0.007))
    bm.faces.ensure_lookup_table()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    for i, f in enumerate(bm.faces):
        f.material_index = 0 if i < nw else 1
        f.smooth = i >= nw              # crisp wax facets, smooth honey
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(wax)
    me.materials.append(honey)
    ob = bpy.data.objects.new(name, me)
    col.objects.link(ob)
    return ob


def gn_instancer(points_ob, cells_col):
    """Geometry Nodes: points -> Instance on Points (pick a cell variant per point, rotate from attribute)."""
    ng = bpy.data.node_groups.new("GN_HoneycombTunnel", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    n = ng.nodes
    gi, go = n.new("NodeGroupInput"), n.new("NodeGroupOutput")
    ci = n.new("GeometryNodeCollectionInfo")
    ci.inputs["Collection"].default_value = cells_col
    ci.inputs["Separate Children"].default_value = True
    ci.inputs["Reset Children"].default_value = True
    iop = n.new("GeometryNodeInstanceOnPoints")
    iop.inputs["Pick Instance"].default_value = True
    a_rot = n.new("GeometryNodeInputNamedAttribute"); a_rot.data_type = "FLOAT_VECTOR"; a_rot.inputs["Name"].default_value = "rot"
    a_var = n.new("GeometryNodeInputNamedAttribute"); a_var.data_type = "INT"; a_var.inputs["Name"].default_value = "variant"
    a_scl = n.new("GeometryNodeInputNamedAttribute"); a_scl.data_type = "FLOAT_VECTOR"; a_scl.inputs["Name"].default_value = "scl"
    e2r = n.new("FunctionNodeEulerToRotation")
    L = ng.links.new
    L(gi.outputs[0], iop.inputs["Points"])
    L(ci.outputs[0], iop.inputs["Instance"])
    L(a_var.outputs[0], iop.inputs["Instance Index"])
    L(a_rot.outputs[0], e2r.inputs[0])
    L(e2r.outputs[0], iop.inputs["Rotation"])
    L(a_scl.outputs[0], iop.inputs["Scale"])
    L(iop.outputs[0], go.inputs[0])
    md = points_ob.modifiers.new("HoneycombTunnel", "NODES")
    md.node_group = ng
    return md


def build():
    sc = reset_scene()
    sc.frame_start, sc.frame_end = PRE, END
    set_world(sc, (0.10, 0.045, 0.012), 0.6)
    col = collection("COL_Tunnel")
    S = {"sc": sc}
    # ---- cell variants (hidden source collection) -----------------------------------------
    cells = bpy.data.collections.new("COL_CellVariants")
    sc.collection.children.link(cells)
    wax = mat_wax("MAT_WaxTunnel", glow=0.9, glow_range=(-0.17, -0.02), cols=("#6E3C06", "#A8640F", "#D08E26"), sss=0.0)
    honey = mat_honey("MAT_HoneyTunnel", color=(1.0, 0.5, 0.06), glow=0.10, rough=0.04, volume=False, surface_tint=(1.0, 0.55, 0.08))
    levels = [-0.012, -0.03, -0.05, -0.075, -0.11, None, -0.02, -0.004]
    for i, lv in enumerate(levels):
        cell_variant("CELL_%02d" % i, cells, wax, honey, lv, seed=i, cap=(i == 7))
    cells.hide_render = True
    # ---- one point per cell on the curved tube ---------------------------------------------
    rng = random.Random(8)
    pts, rots, variants, scls = [], [], [], []
    rows = int(LENGTH / ROW)
    drip_spots = []
    for j in range(rows):
        u = j * ROW
        p, t, side, up2 = frame_at(u)
        for i in range(N_AROUND):
            a = 2 * math.pi * (i + 0.5 * (j % 2)) / N_AROUND
            radial = side * math.cos(a) + up2 * math.sin(a)
            rr = TUBE_R * (1 + 0.035 * math.sin(3 * a + u * 0.9) + rng.uniform(-0.012, 0.012))
            pos = p + radial * rr
            z_ax = -radial                               # cell mouth faces the tunnel axis
            y_ax = t
            x_ax = y_ax.cross(z_ax).normalized()
            m = Matrix((x_ax, y_ax, z_ax)).transposed()
            m = m @ Matrix.Rotation(rng.uniform(-0.05, 0.05), 3, "Z")
            pts.append(pos)
            rots.append(m.to_euler("XYZ"))
            v = rng.choices(range(8), weights=[5, 5, 4, 3, 2, 1.2, 4, 2])[0]
            variants.append(v)
            s = rng.uniform(0.96, 1.05)
            scls.append((s, s, rng.uniform(0.9, 1.15)))
            if radial.z > 0.55 and v in (0, 1, 6) and rng.random() < 0.06:
                drip_spots.append((pos - radial * 0.02, rng))
    me = bpy.data.meshes.new("TUNNEL_Points")
    me.from_pydata(pts, [], [])
    for nm, typ, data in (("rot", "FLOAT_VECTOR", rots), ("scl", "FLOAT_VECTOR", scls)):
        at = me.attributes.new(nm, typ, "POINT")
        at.data.foreach_set("vector", [c for v in data for c in v])
    at = me.attributes.new("variant", "INT", "POINT")
    at.data.foreach_set("value", variants)
    tun = bpy.data.objects.new("TUNNEL", me)
    col.objects.link(tun)
    gn_instancer(tun, cells)
    S["tunnel"] = tun
    # ---- honey drips hanging from the ceiling cells -------------------------------------------
    drip_mat = mat_honey("MAT_HoneyDrip", color=(1.0, 0.6, 0.1), glow=0.18, volume=False, surface_tint=(1.0, 0.62, 0.12))
    for k, (pos, _) in enumerate(drip_spots[:60]):
        Lh = rng.uniform(0.10, 0.5)
        prof = strand_profile(0.0, -Lh, r_top=0.035, r_thread=rng.uniform(0.004, 0.008), bulb=rng.uniform(0.014, 0.03), flare=0.06, n=36)
        d = lathe("DRIP_%02d" % k, prof, segs=14, col=col, mat=drip_mat)
        d.location = pos
    # ---- exit: glowing meadow plate + warm sun pouring in ---------------------------------------
    pe, te, se, ue = frame_at(LENGTH + 1.2)
    m = NT("MAT_Meadow")
    img = bpy.data.images.load(os.path.join(TEX, "meadow.png"), check_existing=True)
    tx = m.node("ShaderNodeTexImage", image=img)
    m.surface(m.emission(tx.outputs["Color"], 4.0))
    mead = plane("EXIT_Meadow", 5.2, 5.2, loc=pe, mat=m.mat, col=col)
    uv = mead.data.uv_layers.new(name="UVMap")
    for loop in mead.data.loops:
        co = mead.data.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = (co.x / 5.2 + 0.5, co.y / 5.2 + 0.5)
    mead.rotation_euler = (math.radians(90), 0, 0)
    lc = collection("COL_Lights")
    S["sun"] = area_light("LGT_Exit_Sun", pe - te * 0.6, pe - te * 6.0, (1.6, 1.6), 380, (1.0, 0.84, 0.58), lc, spread=math.radians(70))
    # small warm light that travels with the camera: gives wet highlights on nearby rims
    ld = bpy.data.lights.new("LGT_Cam_Kicker", "POINT")
    ld.energy, ld.color, ld.shadow_soft_size = 3.5, (1.0, 0.8, 0.5), 0.25
    S["kick"] = bpy.data.objects.new("LGT_Cam_Kicker", ld)
    lc.objects.link(S["kick"])
    S["cam"] = make_camera(sc, "CAM_Tunnel", 22, 1.0)
    return S


U_KEYS = [(PRE, 0.55), (START, 0.75), (236, 1.35), (262, 3.4), (300, 8.6), (326, 13.2), (END + 2, 15.4)]
FOCUS_KEYS = [(PRE, 0.045), (START, 0.07), (226, 0.35), (238, 1.7), (END, 2.4)]
FSTOP_KEYS = [(PRE, 0.35), (START, 0.4), (240, 1.1), (END, 1.4)]


def animate(S):
    cam = S["cam"]
    for f in range(PRE - 1, END + 3):
        u = spline(U_KEYS, f)
        p, t, side, up2 = frame_at(u)
        p2, _, _, _ = frame_at(u + 2.2)
        drift = side * (0.13 * math.sin(f * 0.045)) + up2 * (0.09 * math.sin(f * 0.031 + 1.3))
        roll = math.radians(7) * math.sin(f * 0.028 + 0.5) + math.radians(10) * smooth((f - 250) / 80.0)
        set_cam(cam, f, p + drift, p2 + drift * 0.3, focus=spline(FOCUS_KEYS, f), lens=22,
                fstop=spline(FSTOP_KEYS, f), roll=roll, shake_amp=0.006, seed=3)
        key_tf(S["kick"], f, loc=tuple(p + drift + t * 0.3 + up2 * 0.1))


if __name__ == "__main__":
    a = parse_args()
    S = build()
    sc = setup_render(S["sc"], a.scale, a.samples)
    sc.cycles.max_bounces, sc.cycles.transmission_bounces, sc.cycles.diffuse_bounces = 6, 5, 2
    animate(S)
    frames = a.frame_list or [START, 276, END]
    if a.save:
        os.makedirs(os.path.join(ROOT, "blend"), exist_ok=True)
        sc.frame_set(frames[0])
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blend", "s3_tunnel.blend"))
    render_frames(sc, frames, a.out or os.path.join(ROOT, "output", "frames"), None)
