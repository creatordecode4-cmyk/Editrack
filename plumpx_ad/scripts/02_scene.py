"""Stage 2: set, ingredient props, lighting, cameras, render settings.

Run: python3 /home/user/Editrack/plumpx_ad/scripts/02_scene.py
In:  blend/01_model.blend      Out: blend/02_scene.blend
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import bpy
import bmesh
from mathutils import Matrix, Vector

from common import *  # noqa: F401,F403

PODIUM_R, PODIUM_H = 35.0, 17.0          # real mm
SLAB_X0, SLAB_X1, SLAB_Y, SLAB_T, SLAB_H = 0.10, 0.80, 0.66, 0.12, 3.2   # Blender units
WALL_Y = 2.3
USE_HAZE = False


# ------------------------------------------------------------ node helper
class NodeKit:
    def __init__(self, nt):
        self.nt, self.N, self.L = nt, nt.nodes, nt.links

    def _plug(self, sock, v):
        if hasattr(v, "is_linked") or hasattr(v, "links"):
            self.L.new(v, sock)
        else:
            sock.default_value = v

    def math(self, op, a, b=None, c=None, clamp=False):
        n = self.N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        self._plug(n.inputs[0], a)
        if b is not None:
            self._plug(n.inputs[1], b)
        if c is not None:
            self._plug(n.inputs[2], c)
        return n.outputs[0]

    def smooth(self, v, e0, e1):
        n = self.N.new("ShaderNodeMapRange"); n.interpolation_type = "SMOOTHSTEP"
        self._plug(n.inputs["Value"], v)
        n.inputs["From Min"].default_value = e0; n.inputs["From Max"].default_value = e1
        n.inputs["To Min"].default_value = 0.0; n.inputs["To Max"].default_value = 1.0
        return n.outputs["Result"]

    def noise(self, vec, scale, detail=2.0, rough=0.5):
        n = self.N.new("ShaderNodeTexNoise")
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        if vec is not None:
            self.L.new(vec, n.inputs["Vector"])
        return n

    def bump(self, height, strength, distance=0.01, normal=None):
        n = self.N.new("ShaderNodeBump")
        n.inputs["Strength"].default_value = strength; n.inputs["Distance"].default_value = distance
        self.L.new(height, n.inputs["Height"])
        if normal is not None:
            self.L.new(normal, n.inputs["Normal"])
        return n.outputs["Normal"]

    def ramp(self, fac, stops):
        n = self.N.new("ShaderNodeValToRGB")
        el = n.color_ramp.elements
        while len(el) < len(stops):
            el.new(0.5)
        for e, (pos, col) in zip(el, stops):
            e.position = pos; e.color = col
        self.L.new(fac, n.inputs["Fac"])
        return n.outputs["Color"]


# -------------------------------------------------------------- materials
def mat_floor():
    """Pink floor under a thin water film: the film is the clear coat."""
    m, nt, b, out = new_mat("MAT_FloorWet")
    k = NodeKit(nt)
    setp(b, Base_Color=hex_rgba("#D69B99"), Roughness=0.45, Coat_Weight=1.0, Coat_Roughness=0.015, Coat_IOR=1.33)
    tc = k.N.new("ShaderNodeTexCoord")
    mp = k.N.new("ShaderNodeMapping"); mp.name = "FLOOR_WAVE_MAP"
    k.L.new(tc.outputs["Object"], mp.inputs["Vector"])
    w = k.noise(mp.outputs["Vector"], 1.6, 1.5, 0.45)
    w2 = k.noise(mp.outputs["Vector"], 5.5, 1.0, 0.4)
    h = k.math("ADD", w.outputs["Fac"], k.math("MULTIPLY", w2.outputs["Fac"], 0.35))
    hsum = k.N.new("ShaderNodeMath"); hsum.operation = "ADD"; hsum.name = "FLOOR_HEIGHT_SUM"
    k.L.new(h, hsum.inputs[0]); hsum.inputs[1].default_value = 0.0      # ripple rings plug in here
    k.L.new(k.bump(hsum.outputs[0], 0.10, 0.02), b.inputs["Coat Normal"])
    return m


def mat_wall():
    m, nt, b, out = new_mat("MAT_Wall")
    setp(b, Base_Color=hex_rgba("#DFA5A3"), Roughness=0.75)
    return m


def mat_podium():
    m, nt, b, out = new_mat("MAT_Podium")
    k = NodeKit(nt)
    setp(b, Base_Color=hex_rgba("#CB8584"), Roughness=0.16, Coat_Weight=0.7, Coat_Roughness=0.03,
         Subsurface_Weight=0.06, Subsurface_Scale=0.02)
    b.inputs["Subsurface Radius"].default_value = (1.0, 0.5, 0.4)
    tc = k.N.new("ShaderNodeTexCoord")
    nz = k.noise(tc.outputs["Object"], 7.0, 3.0)
    rr = k.N.new("ShaderNodeMapRange"); rr.inputs["To Min"].default_value = 0.11; rr.inputs["To Max"].default_value = 0.22
    k.L.new(nz.outputs["Fac"], rr.inputs["Value"]); k.L.new(rr.outputs["Result"], b.inputs["Roughness"])
    return m


def mat_rice():
    """Purple (black) rice: near-black bran with a violet cast, fine lengthwise ridges, pale germ end."""
    m, nt, b, out = new_mat("MAT_PurpleRice")
    k = NodeKit(nt)
    tc = k.N.new("ShaderNodeTexCoord")
    nz = k.noise(tc.outputs["Object"], 70, 4, 0.6)
    col = k.ramp(nz.outputs["Fac"], [(0.28, hex_rgba("#0B050C")), (0.55, hex_rgba("#180B1C")), (0.78, hex_rgba("#2A1330")),
                                     (0.95, hex_rgba("#3B1A2A"))])
    sep = k.N.new("ShaderNodeSeparateXYZ"); k.L.new(tc.outputs["Object"], sep.inputs[0])
    # germ: the notch end (object -Z, +X side) shows the paler kernel
    germ = k.math("MULTIPLY", k.smooth(sep.outputs["Z"], -0.022, -0.031), k.smooth(sep.outputs["X"], 0.001, 0.007))
    mixc = k.N.new("ShaderNodeMix"); mixc.data_type = "RGBA"
    k.L.new(germ, mixc.inputs["Factor"]); k.L.new(col, mixc.inputs["A"]); mixc.inputs["B"].default_value = hex_rgba("#7A6468")
    k.L.new(mixc.outputs["Result"], b.inputs["Base Color"])
    setp(b, Roughness=0.40, Coat_Weight=0.0)
    b.inputs["Specular IOR Level"].default_value = 0.30
    # ridges run along the grain: stripes around the circumference plus streaky noise
    ang = k.math("ARCTAN2", sep.outputs["Y"], sep.outputs["X"])
    ridge = k.math("SINE", k.math("MULTIPLY", ang, 11.0))
    mp = k.N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (1.0, 1.0, 0.07)
    k.L.new(tc.outputs["Object"], mp.inputs["Vector"])
    streak = k.noise(mp.outputs["Vector"], 520, 3, 0.6)
    h = k.math("ADD", k.math("MULTIPLY", ridge, 0.35), k.math("ADD", streak.outputs["Fac"], k.math("MULTIPLY", nz.outputs["Fac"], 0.5)))
    k.L.new(k.bump(h, 0.55, 0.002), b.inputs["Normal"])
    return m


def mat_licorice():
    """Cut dried licorice root: yellow fibrous wood with radial rays, dark cambium line, wrinkled brown bark.

    The slice mesh has radius 1 in object space (the object scale sets the real size)."""
    m, nt, b, out = new_mat("MAT_Licorice")
    k = NodeKit(nt)
    tc = k.N.new("ShaderNodeTexCoord")
    sep = k.N.new("ShaderNodeSeparateXYZ"); k.L.new(tc.outputs["Object"], sep.inputs[0])
    rad = k.math("SQRT", k.math("ADD", k.math("POWER", sep.outputs["X"], 2.0), k.math("POWER", sep.outputs["Y"], 2.0)))
    ang = k.math("ARCTAN2", sep.outputs["Y"], sep.outputs["X"])
    wob = k.noise(tc.outputs["Object"], 2.2, 2.0, 0.5)                    # the rings are never perfect circles
    r01 = k.math("ADD", rad, k.math("MULTIPLY", k.math("SUBTRACT", wob.outputs["Fac"], 0.5), 0.10))
    rays = k.math("SINE", k.math("ADD", k.math("MULTIPLY", ang, 46.0), k.math("MULTIPLY", wob.outputs["Fac"], 9.0)))
    rays = k.math("MULTIPLY", k.math("ADD", k.math("MULTIPLY", rays, 0.5), 0.5), k.smooth(r01, 0.10, 0.30))   # none in the pith
    pores = k.noise(tc.outputs["Object"], 55, 3.0, 0.7)
    fibre = k.math("ADD", k.math("MULTIPLY", rays, 0.55), k.math("MULTIPLY", pores.outputs["Fac"], 0.6))
    wood = k.ramp(fibre, [(0.25, hex_rgba("#C98F4C")), (0.5, hex_rgba("#DDAB68")), (0.72, hex_rgba("#EBC68C")),
                          (0.95, hex_rgba("#F5DEB2"))])    # warm tan: a greener yellow turns olive in the shade
    ring = k.ramp(r01, [(0.0, (0.80, 0.66, 0.42, 1)), (0.10, (0.86, 0.74, 0.50, 1)), (0.16, (1, 1, 1, 1)), (0.70, (1, 1, 1, 1)),
                        (0.775, (0.50, 0.34, 0.17, 1)), (0.80, (0.30, 0.17, 0.08, 1)), (0.86, (0.19, 0.10, 0.05, 1)),
                        (1.0, (0.15, 0.08, 0.04, 1))])
    barkn = k.noise(tc.outputs["Object"], 16, 4.0, 0.65)
    bark = k.ramp(barkn.outputs["Fac"], [(0.3, (0.75, 0.75, 0.75, 1)), (0.7, (1.5, 1.35, 1.2, 1))])
    isbark = k.smooth(r01, 0.80, 0.86)
    barkmix = k.N.new("ShaderNodeMix"); barkmix.data_type = "RGBA"
    k.L.new(isbark, barkmix.inputs["Factor"]); barkmix.inputs["A"].default_value = (1, 1, 1, 1); k.L.new(bark, barkmix.inputs["B"])
    mul = k.N.new("ShaderNodeMix"); mul.data_type = "RGBA"; mul.blend_type = "MULTIPLY"; mul.inputs["Factor"].default_value = 1.0
    k.L.new(wood, mul.inputs["A"]); k.L.new(ring, mul.inputs["B"])
    mul2 = k.N.new("ShaderNodeMix"); mul2.data_type = "RGBA"; mul2.blend_type = "MULTIPLY"; mul2.inputs["Factor"].default_value = 1.0
    k.L.new(mul.outputs["Result"], mul2.inputs["A"]); k.L.new(barkmix.outputs["Result"], mul2.inputs["B"])
    k.L.new(mul2.outputs["Result"], b.inputs["Base Color"])
    setp(b, Roughness=0.78, Subsurface_Weight=0.10, Subsurface_Scale=0.02)
    b.inputs["Specular IOR Level"].default_value = 0.25
    h = k.math("ADD", k.math("MULTIPLY", fibre, 1.0),
               k.math("MULTIPLY", k.math("MULTIPLY", barkn.outputs["Fac"], isbark), 2.5))
    k.L.new(k.bump(h, 0.9, 0.006), b.inputs["Normal"])
    return m


# ----------------------------------------------------------------- set
def build_set(col):
    # seamless floor + cove + wall as one extruded strip
    r = 0.45
    prof = [(-14.0, 0.0), (WALL_Y - r, 0.0)]
    prof += [(WALL_Y - r + r * math.sin(math.radians(a)), r - r * math.cos(math.radians(a))) for a in range(5, 91, 5)]
    prof += [(WALL_Y, 8.0)]
    verts, faces = [], []
    for (y, z) in prof:
        verts += [(-12.0, y, z), (12.0, y, z)]
    for i in range(len(prof) - 1):
        faces.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    cyc = new_object("Set_Cyc", verts, faces, col)
    # floor and wall take different materials: faces below the cove are floor
    cyc.data.materials.append(mat_floor()); cyc.data.materials.append(mat_wall())
    for p in cyc.data.polygons:
        p.material_index = 0 if p.center.z < 0.02 else 1

    pod = lathe("Podium", densify(rounded([(0, 0), (PODIUM_R, 0, 0.6), (PODIUM_R, PODIUM_H, 3.0), (0, PODIUM_H)], n=12), 2.0),
                seg=160, collection=col)
    pod.data.materials.append(mat_podium())

    # glass slab with softened edges
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(SLAB_X1 - SLAB_X0, SLAB_T, SLAB_H), verts=bm.verts)
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=0.012, segments=4, profile=0.5, affect="EDGES")
    me = bpy.data.meshes.new("Glass_Slab"); bm.to_mesh(me); bm.free()
    me.polygons.foreach_set("use_smooth", [False] * len(me.polygons))
    slab = bpy.data.objects.new("Glass_Slab", me); col.objects.link(slab)
    slab.location = ((SLAB_X0 + SLAB_X1) / 2, SLAB_Y, SLAB_H / 2 - 0.002)
    slab.data.materials.append(mat_glass("MAT_SlabGlass", 1.50, tint=(0.985, 1.0, 0.995, 1), shadow=0.96, ring=False))
    return cyc, pod, slab


def build_gel(col):
    """Thick serum sliding down the slab: metaballs -> mesh, cut flat on the glass."""
    mb = bpy.data.metaballs.new("tmp_gel")
    mb.resolution = 0.0075; mb.render_resolution = 0.0075; mb.threshold = 0.6
    tmp = bpy.data.objects.new("tmp_gel", mb); col.objects.link(tmp)

    def ball(x, z, vis_r):
        e = mb.elements.new(type="BALL")
        e.co = (x, 0.0, z); e.radius = vis_r / 0.62; e.stiffness = 2.0

    rnd = random.Random(7)
    # curtain coming from above the frame; its lower edge swoops between the fingers
    fingers = [(0.235, 1.50, 0.92, 0.058, 0.092), (0.470, 1.50, 0.44, 0.062, 0.112), (0.690, 1.50, 0.74, 0.054, 0.094)]

    def edge_at(x):
        e = 1.52
        for (fx, zt, ztip, neck, bulb) in fingers:
            e -= 0.22 * math.exp(-((x - fx) / 0.075) ** 2)
        return e
    x = SLAB_X0 + 0.03
    while x < SLAB_X1 - 0.02:
        z = edge_at(x) + 0.14
        while z < SLAB_H - 0.2:
            ball(x, z, 0.15)
            z += 0.05
        x += 0.045
    for (fx, zt, ztip, neck, bulb) in fingers:
        L = zt - ztip
        n = int(L / 0.014)
        for i in range(n + 1):
            s = i / n
            wob = 0.014 * math.sin(s * 4.0 + fx * 20)
            root = (1 - min(1.0, s / 0.30)) ** 2
            tip = max(0.0, 1 - abs(s - 0.88) / 0.20) if s < 0.88 else max(0.0, 1 - (s - 0.88) / 0.12) ** 0.5
            w = neck + (0.11 - neck) * root + (bulb - neck) * (tip * tip * (3 - 2 * tip))
            ball(fx + wob * (1 - s), zt - L * s, w * 0.60)
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    me.name = "Slab_Gel"
    bpy.data.objects.remove(tmp); bpy.data.metaballs.remove(mb)

    bm = bmesh.new(); bm.from_mesh(me)
    for _ in range(24):                 # iron out metaball lumps so the serum reads clear, not frosted
        bmesh.ops.smooth_vert(bm, verts=bm.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.scale(bm, vec=(1.0, 0.62, 1.0), verts=bm.verts)
    geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
    res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0.0, 0), plane_no=(0, 1, 0), clear_outer=True)
    cut_edges = [e for e in res["geom_cut"] if isinstance(e, bmesh.types.BMEdge)]
    fill = bmesh.ops.holes_fill(bm, edges=cut_edges, sides=0)
    for f in bm.faces:
        f.smooth = True
    for f in fill["faces"]:
        f.smooth = False
        for e in f.edges:
            e.smooth = False
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    gel = bpy.data.objects.new("Slab_Gel", me); col.objects.link(gel)
    gel.location = (0.0, SLAB_Y - SLAB_T / 2 + 0.004, 0.0)
    gel.data.materials.append(mat_glass("MAT_SerumSlab", 1.36, tint=(1.0, 0.985, 0.975, 1), shadow=0.93, ring=False))
    gel["fingers"] = [list(f) for f in fingers]

    # tiny air bubbles suspended in the serum
    bmb = bmesh.new()
    for (fx, zt, ztip, neck, bulb) in fingers:
        for _ in range(14):
            s = rnd.uniform(0.0, 1.0) ** 0.6
            rr = rnd.choice([0.004, 0.005, 0.006, 0.008, 0.011])
            wloc = (bulb if s > 0.85 else neck) * 0.5
            p = Vector((fx + rnd.uniform(-wloc, wloc), -rnd.uniform(0.006, 0.014) - rr, zt - (zt - ztip) * s + rnd.uniform(-0.02, 0.02)))
            bmesh.ops.create_uvsphere(bmb, u_segments=12, v_segments=8, radius=rr, matrix=Matrix.Translation(p))
    for _ in range(40):
        rr = rnd.choice([0.004, 0.006, 0.008, 0.012])
        p = Vector((rnd.uniform(SLAB_X0 + 0.05, SLAB_X1 - 0.05), -rnd.uniform(0.008, 0.03) - rr, rnd.uniform(1.40, 2.2)))
        bmesh.ops.create_uvsphere(bmb, u_segments=12, v_segments=8, radius=rr, matrix=Matrix.Translation(p))
    for f in bmb.faces:
        f.smooth = True
    meb = bpy.data.meshes.new("Slab_Gel_Bubbles"); bmb.to_mesh(meb); bmb.free()
    bub = bpy.data.objects.new("Slab_Gel_Bubbles", meb); col.objects.link(bub)
    bub.data.materials.append(bpy.data.materials["MAT_AirInSerum"])
    set_parent(bub, gel)
    return gel


def make_sphere_prop(name, radius, kind, col, seed):
    """Gel sphere (solid, micro bubbles) or bubble (thick clear skin around air)."""
    rnd = random.Random(seed)
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=64, v_segments=32, radius=radius)
    outer = len(bm.faces)
    if kind == "bubble":
        bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=radius * 0.86,
                                  matrix=Matrix.Translation((0, 0, radius * 0.03)))
    count = rnd.randint(5, 9) if kind == "gel" else rnd.randint(2, 4)
    for _ in range(count):
        rr = radius * rnd.uniform(0.035, 0.10)
        lim = radius * (0.80 if kind == "gel" else 0.0)
        if kind == "gel":
            v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * rnd.uniform(0.15, 1.0) * (lim - rr)
        else:  # small beads riding in the skin
            v = Vector((rnd.gauss(0, 1), rnd.gauss(0, 1), rnd.gauss(0, 1))).normalized() * radius * 0.93
            rr = radius * rnd.uniform(0.02, 0.045)
        bmesh.ops.create_uvsphere(bm, u_segments=16, v_segments=10, radius=rr, matrix=Matrix.Translation(v))
    bm.faces.ensure_lookup_table()
    for i, f in enumerate(bm.faces):
        f.smooth = True
        f.material_index = 0 if i < outer else 1
    me = bpy.data.meshes.new(name); bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new(name, me); col.objects.link(ob)
    ob.data.materials.append(bpy.data.materials["MAT_Gel"])
    ob.data.materials.append(bpy.data.materials["MAT_AirInGel"])
    ob["kind"] = kind; ob["radius"] = radius
    return ob


def build_spheres(col):
    # (x, y, z, radius, kind) in Blender units, bottle axis at x=0, front is -y
    layout = [
        (-0.42, 0.05, 1.02, 0.085, "bubble"), (-0.60, -0.10, 0.60, 0.092, "gel"),
        (-0.40, -0.22, 0.33, 0.062, "bubble"), (0.50, -0.25, 0.345, 0.098, "gel"),
        (0.36, 0.10, 0.80, 0.040, "bubble"), (-0.44, 0.15, 0.80, 0.027, "bubble"),
        (-0.37, -0.05, 0.50, 0.027, "gel"), (0.62, -0.05, 0.42, 0.024, "bubble"),
        (-0.95, 0.35, 0.95, 0.075, "gel"), (-1.25, -0.15, 0.42, 0.11, "bubble"),
        (-0.82, -0.45, 0.16, 0.050, "gel"), (1.05, 0.25, 0.62, 0.055, "bubble"),
        (1.30, -0.30, 0.30, 0.085, "gel"), (0.98, -0.55, 0.95, 0.035, "bubble"),
        (-1.55, 0.50, 1.25, 0.045, "bubble"), (1.55, 0.45, 1.15, 0.065, "gel"),
        (-0.70, 0.30, 1.30, 0.022, "bubble"), (0.30, -0.35, 0.21, 0.018, "bubble"),
        (-0.30, 0.20, 1.22, 0.016, "gel"), (0.72, 0.30, 1.28, 0.020, "bubble"),
    ]
    obs = []
    for i, (x, y, z, r, kind) in enumerate(layout):
        ob = make_sphere_prop(f"GelSphere_{i:02d}", r, kind, col, 100 + i)
        ob.location = (x, y, z)
        ob.rotation_euler = (i * 0.7, i * 1.3, i * 0.4)
        obs.append(ob)
    return obs


def rice_grain(name, col, rnd):
    """One grain, long axis on Z (real size about 6.5 x 2.1 x 1.6 mm): fatter at one end, flattened,
    slightly bent, with the germ notch at the thin end. No two are alike."""
    L, R = rnd.uniform(2.9, 3.5) * MM, rnd.uniform(0.95, 1.12) * MM
    flat, bend, fat = rnd.uniform(0.70, 0.80), rnd.uniform(-0.18, 0.30) * MM, rnd.uniform(0.06, 0.16)
    nu, nth = 44, 28
    verts, faces = [], []
    for i in range(nu + 1):
        u = -1 + 2 * i / nu
        prof = max(0.03, (1 - abs(u) ** 2.5)) ** 0.55 * (1 + fat * u)
        notch = max(0.0, 1 - abs(u + 0.80) / 0.20)                     # germ end
        for j in range(nth):
            th = 2 * math.pi * j / nth
            c, sn = math.cos(th), math.sin(th)
            x = R * prof * c * (1.0 if c > 0 else 0.86)                # the back is flatter than the belly
            y = R * prof * sn * flat
            x -= 0.42 * R * notch * max(0.0, c) ** 2
            x += bend * (1 - u * u)
            verts.append((x, y, L * u))
    for i in range(nu):
        for j in range(nth):
            a, b = i * nth + j, i * nth + (j + 1) % nth
            faces.append((a, b, b + nth, a + nth))
    faces.append(tuple(range(nth - 1, -1, -1)))
    faces.append(tuple(nu * nth + j for j in range(nth)))
    return new_object(name, verts, faces, col)


def licorice_slice(name, col, rnd):
    """One slice of dried root, radius 1 in object space (the material reads the rings from that):
    uneven outline, bark rim a little proud of the cut face, the face dished and warped by drying."""
    R = rnd.uniform(4.0, 5.8) * MM                                     # real radius
    hh = rnd.uniform(0.55, 0.85) * MM / R                                # half thickness in object space
    ph = rnd.uniform(0, 6.28)
    seg, nr = 120, 18
    warp, dish = rnd.uniform(0.04, 0.09), rnd.uniform(0.015, 0.035)

    def outline(th):
        return 1 + 0.07 * math.sin(2 * th + ph) + 0.045 * math.sin(3 * th + 2 * ph) + 0.03 * math.sin(7 * th + ph) \
            + 0.007 * math.sin(17 * th) + 0.003 * math.sin(41 * th + ph)
    prof = [(0.0, hh)] + [(r, hh) for r in [i / nr for i in range(1, nr)]]
    prof += [(1 - 0.10 * (1 - math.cos(math.radians(a))), hh * math.cos(math.radians(a)) * 1.0) for a in range(0, 181, 15)][1:-1]
    prof += [(r, -hh) for r in [i / nr for i in range(nr - 1, 0, -1)]] + [(0.0, -hh)]
    verts, faces, rows = [], [], []
    for (r, z) in prof:
        if r == 0.0:
            rows.append([len(verts)]); verts.append((0, 0, z - math.copysign(dish, z)))
            continue
        row = []
        for j in range(seg):
            th = 2 * math.pi * j / seg
            rr = r * (1 + (outline(th) - 1) * r)
            face_z = z - math.copysign(dish * (1 - r * r), z) if abs(z) > hh * 0.98 else z   # dished cut faces
            if 0.80 < r and abs(z) > hh * 0.98:
                face_z += math.copysign(0.02 * (r - 0.80) / 0.20, z)                         # bark stands a little proud
            row.append(len(verts))
            verts.append((rr * math.cos(th), rr * math.sin(th), face_z + warp * r * r * math.sin(2 * th + ph)))
        rows.append(row)
    for a, b in zip(rows[:-1], rows[1:]):
        if len(a) == 1:
            faces += [(a[0], b[j], b[(j + 1) % seg]) for j in range(seg)]
        elif len(b) == 1:
            faces += [(a[j], b[0], a[(j + 1) % seg]) for j in range(seg)]
        else:
            faces += [(a[j], b[j], b[(j + 1) % seg], a[(j + 1) % seg]) for j in range(seg)]
    ob = new_object(name, verts, faces, col)
    ob.scale = (R * rnd.uniform(1.0, 1.22), R * rnd.uniform(0.86, 1.0), R)      # cut slightly on the slant
    ob["half_thickness"] = hh * R
    return ob


def build_ingredients(col):
    rnd = random.Random(21)
    m_rice, m_lic = mat_rice(), mat_licorice()
    grains = []
    for i in range(12):
        g = rice_grain(f"Rice_{i:02d}", col, rnd)
        g.data.materials.append(m_rice)
        grains.append(g)
    slices = []
    for i in range(6):
        sl = licorice_slice(f"Licorice_{i:02d}", col, rnd)
        sl.data.materials.append(m_lic)
        slices.append(sl)
    # parked in a loose cluster on the wet floor (front left); shot 4 animates them
    spots = [(-1.05, -0.75), (-0.92, -0.62), (-1.18, -0.60), (-0.84, -0.86), (-1.26, -0.82), (-0.98, -0.95),
             (-1.10, -0.46), (-0.76, -0.70), (-1.34, -0.68), (-1.00, -0.55), (-0.88, -0.74), (-1.16, -0.88)]
    tight = lambda x, y: (-1.05 + (x + 1.05) * 0.55, -0.70 + (y + 0.70) * 0.55)
    for g, (x, y) in zip(grains, spots):
        x, y = tight(x, y)
        g.location = (x, y, 0.0085)
        g.rotation_euler = (math.radians(90), rnd.uniform(-0.4, 0.4), rnd.uniform(0, 6.28))
    lspots = [(-1.42, -0.40, 0), (-0.66, -0.50, 0), (-1.52, -0.92, 0), (-0.60, -0.98, 0), (-1.38, -0.42, 1), (-0.52, -0.42, 0)]
    for sl, (x, y, lvl) in zip(slices, lspots):
        x, y = tight(x, y)
        sl.location = (x + (0.035 if lvl else 0), y + (0.02 if lvl else 0), sl["half_thickness"] + 0.003 + lvl * 0.022)
        sl.rotation_euler = (math.radians(13) if lvl else 0, 0, rnd.uniform(0, 6.28))
    return grains, slices


_DOME = {}


def dome_template(segs):
    """Unit dome (flattened later): rings from the rim (z=0, slightly tucked under) to the pole."""
    if segs in _DOME:
        return _DOME[segs]
    rings = max(5, segs // 2)
    verts, faces = [], []
    for j in range(rings):
        a = math.radians(-8 + (90 + 8) * j / rings)
        for i in range(segs):
            t = 2 * math.pi * i / segs
            verts.append((math.cos(a) * math.cos(t), math.cos(a) * math.sin(t), math.sin(a)))
    pole = len(verts); verts.append((0, 0, 1))
    base = len(verts); verts.append((0, 0, math.sin(math.radians(-8))))
    for j in range(rings - 1):
        for i in range(segs):
            a, b = j * segs + i, j * segs + (i + 1) % segs
            faces.append((a, b, b + segs, a + segs))
    for i in range(segs):
        a, b = (rings - 1) * segs + i, (rings - 1) * segs + (i + 1) % segs
        faces.append((a, b, pole))
        faces.append((base, (i + 1) % segs, i))
    _DOME[segs] = (verts, faces)
    return _DOME[segs]


class DropletBuilder:
    def __init__(self):
        self.verts, self.faces = [], []

    def add(self, pos, normal, up, r, flat, stretch):
        """One sessile drop (flattened dome) sitting on a surface point."""
        n = normal.normalized()
        t = (up - n * up.dot(n)).normalized()
        b = n.cross(t)
        mat = Matrix.Translation(pos) @ Matrix((b, t, n)).transposed().to_4x4() @ Matrix.Diagonal((r, r * stretch, r * flat, 1.0))
        tv, tf = dome_template(18 if r > 0.004 else 10)
        o = len(self.verts)
        self.verts += [tuple(mat @ Vector(v)) for v in tv]
        self.faces += [tuple(i + o for i in f) for f in tf]

    def finish(self, name, col, mat_name):
        me = bpy.data.meshes.new(name)
        me.from_pydata(self.verts, [], self.faces)
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
        me.update()
        ob = bpy.data.objects.new(name, me); col.objects.link(ob)
        ob.data.materials.append(bpy.data.materials[mat_name])
        return ob


def build_bottle_droplets(col, bottle):
    """Fine condensation on the body and shoulder (used by the macro shot)."""
    rnd = random.Random(3)
    db = DropletBuilder()
    up = Vector((0, 0, 1))
    placed = []

    def size():
        u = rnd.random()
        return (0.11 + 0.30 * u ** 2.2 + (0.5 * rnd.random() if u > 0.93 else 0.0)) * MM

    def try_add(p, n, r):
        for q, rq in placed:
            if (p - q).length < (r + rq) * 1.25:
                return
        placed.append((p, r))
        db.add(p, n, up, r, rnd.uniform(0.42, 0.6), 1.0 + (0.35 if r > 0.4 * MM else 0.0) * rnd.random())

    for _ in range(950):
        th = math.radians(rnd.uniform(-125, 125))
        z = rnd.uniform(5.0, 53.0)
        n = Vector((math.sin(th), -math.cos(th), 0.0))
        try_add(n * BODY_R * MM + Vector((0, 0, z * MM)), n, size())
    for _ in range(420):
        th = math.radians(rnd.uniform(-125, 125))
        t = math.radians(rnd.uniform(0, 78))
        rr, z = 9.2 + 7.3 * math.cos(t), 53.0 + 12.4 * math.sin(t)
        nr, nz = math.cos(t) / 7.3, math.sin(t) / 12.4
        n = Vector((math.sin(th) * nr, -math.cos(th) * nr, nz)).normalized()
        try_add(Vector((math.sin(th) * rr * MM, -math.cos(th) * rr * MM, z * MM)), n, size())
    ob = db.finish("Bottle_Droplets", col, "MAT_Water")
    set_parent(ob, bottle)
    ob.hide_render = True; ob.hide_viewport = True
    print("bottle droplets:", len(placed))
    return ob


def build_podium_droplets(col):
    rnd = random.Random(11)
    db = DropletBuilder()
    placed = []
    for _ in range(110):
        a = rnd.uniform(0, 6.283)
        rad = math.sqrt(rnd.uniform((23.0 / 32.0) ** 2, 1.0)) * 32.0
        r = (0.35 + 1.6 * rnd.random() ** 2.5) * MM
        p = Vector((rad * math.cos(a) * MM, rad * math.sin(a) * MM, PODIUM_H * MM))
        if any((p - q).length < (r + rq) * 1.2 for q, rq in placed):
            continue
        placed.append((p, r))
        db.add(p, Vector((0, 0, 1)), Vector((0, 1, 0)), r, rnd.uniform(0.22, 0.34), rnd.uniform(0.85, 1.25))
    return db.finish("Podium_Droplets", col, "MAT_Water")


# -------------------------------------------------------------- lighting
def area(name, col, loc, target, size, power, colour=(1, 1, 1), size_y=None, spread=None, cam_visible=False):
    L = bpy.data.lights.new(name, "AREA")
    L.shape = "RECTANGLE" if size_y else "SQUARE"
    L.size = size
    if size_y:
        L.size_y = size_y
    L.energy = power; L.color = colour
    if spread is not None:
        L.spread = spread
    ob = bpy.data.objects.new(name, L); col.objects.link(ob)
    ob.location = loc; look_at(ob, target)
    ob.visible_camera = cam_visible
    return ob


def build_gobo(col):
    """Spot light projecting a soft window pattern on the back wall."""
    L = bpy.data.lights.new("LGT_Gobo_Window", "SPOT")
    L.energy = 22000; L.spot_size = math.radians(50); L.spot_blend = 0.35
    L.shadow_soft_size = 0.25; L.color = (1.0, 0.95, 0.92)
    L.use_nodes = True
    nt = L.node_tree
    k = NodeKit(nt)
    em = next(n for n in nt.nodes if n.type == "EMISSION")
    tc = k.N.new("ShaderNodeTexCoord")
    sep = k.N.new("ShaderNodeSeparateXYZ"); k.L.new(tc.outputs["Normal"], sep.inputs[0])
    zz = k.math("ABSOLUTE", sep.outputs["Z"])
    u = k.math("DIVIDE", sep.outputs["X"], zz)
    v = k.math("DIVIDE", sep.outputs["Y"], zz)
    ca, sa = math.cos(math.radians(14)), math.sin(math.radians(14))
    ur = k.math("ADD", k.math("MULTIPLY", u, ca), k.math("MULTIPLY", v, sa))
    vr = k.math("SUBTRACT", k.math("MULTIPLY", v, ca), k.math("MULTIPLY", u, sa))
    ur = k.math("ADD", ur, k.math("MULTIPLY", vr, 0.18))                       # raking skew

    def panes(coord, count, half, bar, soft):
        f = k.math("FRACT", k.math("ADD", k.math("MULTIPLY", coord, count / (2 * half)), 0.5 if count % 2 else 0.0))
        d = k.math("SUBTRACT", 0.5, k.math("ABSOLUTE", k.math("SUBTRACT", f, 0.5)))
        grid = k.smooth(d, bar, bar + soft)
        box = k.smooth(k.math("SUBTRACT", half, k.math("ABSOLUTE", coord)), 0.0, soft * 2 * half / count * 2)
        return k.math("MULTIPLY", grid, box)
    mask = k.math("MULTIPLY", panes(ur, 2, 0.12, 0.07, 0.16), panes(vr, 3, 0.17, 0.06, 0.14))
    k.L.new(k.math("ADD", k.math("MULTIPLY", mask, 1.0), 0.015), em.inputs["Strength"])
    ob = bpy.data.objects.new("LGT_Gobo_Window", L); col.objects.link(ob)
    ob.location = (-5.2, -4.2, 4.6); look_at(ob, (-1.0, WALL_Y, 1.0))
    ob.visible_camera = False
    return ob


def build_lights(col):
    tgt = (0, 0, 0.72)
    area("LGT_Key_Softbox", col, (-3.4, -3.6, 4.3), tgt, 3.2, 265, (1.0, 0.975, 0.96), spread=math.radians(80))
    area("LGT_Front_Fill", col, (1.6, -5.5, 1.4), (0, 0, 0.6), 4.0, 15, (1.0, 0.95, 0.94))
    area("LGT_Rim_Left", col, (-2.7, 0.75, 1.15), (0, 0, 0.75), 0.34, 520, (1.0, 0.98, 0.97), size_y=3.4)
    area("LGT_Rim_Right", col, (2.7, 0.75, 1.15), (0, 0, 0.75), 0.34, 520, (1.0, 0.98, 0.97), size_y=3.4)
    area("LGT_Top_Hair", col, (0.0, 0.9, 3.4), (0, 0, 1.0), 1.2, 140, (1.0, 0.97, 0.96), size_y=0.5)
    area("LGT_Pink_Bounce", col, (0.0, -1.6, 0.04), (0, 0.2, 0.9), 2.2, 35, (1.0, 0.72, 0.72))
    area("LGT_Slab_Back", col, (1.0, WALL_Y - 0.35, 2.3), ((SLAB_X0 + SLAB_X1) / 2, SLAB_Y, 1.0), 1.3, 380, (1.0, 0.96, 0.95))
    area("LGT_Wall_Wash", col, (2.5, -1.0, 5.0), (0.8, WALL_Y, 1.6), 3.0, 120, (1.0, 0.93, 0.92))
    # dark flags just outside frame: they give clear gel and glass their dark edge lines
    m_flag, nt, b, out = new_mat("MAT_Flag")
    setp(b, Base_Color=hex_rgba("#5A2F33"), Roughness=0.9)
    for sx in (-1, 1):
        fl = new_object(f"Flag_{'L' if sx < 0 else 'R'}", [(-1.2, 0, -2.2), (1.2, 0, -2.2), (1.2, 0, 2.2), (-1.2, 0, 2.2)],
                        [(0, 1, 2, 3)], col, smooth=False)
        fl.location = (sx * 3.6, -1.2, 1.6); fl.rotation_euler = (0, 0, math.radians(sx * -65))
        fl.data.materials.append(m_flag)
        fl.visible_camera = False; fl.visible_diffuse = False; fl.visible_shadow = False
    build_gobo(col)

    # liquid-only lights (light linking): they draw highlights on gel, glass and spheres, never on the bottle
    liquids = get_collection("COL_LiquidLit", col)
    for nm in ("Slab_Gel", "Glass_Slab", "Slab_Gel_Bubbles"):
        liquids.objects.link(bpy.data.objects[nm])
    for o in bpy.data.objects:
        if o.name.startswith("GelSphere_"):
            liquids.objects.link(o)
    for nm, loc, tg, sz, szy, pw in (("LGT_Liquid_Strip_R", (2.6, -2.4, 1.5), (0.45, SLAB_Y, 1.0), 0.30, 3.6, 1700),
                                     ("LGT_Liquid_Strip_L", (-1.7, -2.8, 1.9), (0.45, SLAB_Y, 1.0), 0.22, 3.0, 800),
                                     ("LGT_Liquid_Top", (0.5, -0.9, 3.6), (0.45, SLAB_Y, 0.9), 1.6, 0.5, 900)):
        lg = area(nm, col, loc, tg, sz, pw, (1.0, 0.985, 0.975), size_y=szy)
        lg.light_linking.receiver_collection = liquids

    w = bpy.data.worlds.new("WORLD_Studio"); w.use_nodes = True
    bpy.context.scene.world = w
    k = NodeKit(w.node_tree)
    bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND")
    tc = k.N.new("ShaderNodeTexCoord")
    sep = k.N.new("ShaderNodeSeparateXYZ"); k.L.new(tc.outputs["Generated"], sep.inputs[0])
    col_ramp = k.ramp(k.math("MULTIPLY_ADD", sep.outputs["Z"], 0.5, 0.5),
                      [(0.35, hex_rgba("#D9A9A6")), (0.62, hex_rgba("#F6E4E1")), (1.0, (1, 1, 1, 1))])
    k.L.new(col_ramp, bg.inputs["Color"]); bg.inputs["Strength"].default_value = 0.10

    if USE_HAZE:
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1.0)
        me = bpy.data.meshes.new("Haze_Volume"); bm.to_mesh(me); bm.free()
        hz = bpy.data.objects.new("Haze_Volume", me); col.objects.link(hz)
        hz.scale = (14.0, 13.0, 7.0); hz.location = (0, WALL_Y - 6.55, 3.52)
        m = bpy.data.materials.new("MAT_Haze"); m.use_nodes = True
        nt = m.node_tree
        for n in list(nt.nodes):
            if n.type != "OUTPUT_MATERIAL":
                nt.nodes.remove(n)
        out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
        vol = nt.nodes.new("ShaderNodeVolumeScatter")
        vol.inputs["Density"].default_value = 0.010; vol.inputs["Anisotropy"].default_value = 0.45
        vol.inputs["Color"].default_value = (1.0, 0.95, 0.94, 1)
        nt.links.new(vol.outputs[0], out.inputs["Volume"])
        hz.data.materials.append(m)
        hz.display_type = "WIRE"


# --------------------------------------------------------------- cameras
def camera(name, col, loc, target, lens, fstop_real, focus_point):
    c = bpy.data.cameras.new(name)
    c.lens = lens; c.sensor_width = 36.0
    c.clip_start = 0.02; c.clip_end = 100.0
    c.dof.use_dof = True
    c.dof.aperture_fstop = fstop_real / 10.0        # the world is 10x, so the aperture is too
    c.dof.aperture_blades = 0
    ob = bpy.data.objects.new(name, c); col.objects.link(ob)
    ob.location = loc; look_at(ob, target)
    foc = bpy.data.objects.new(name + "_Focus", None); foc.empty_display_size = 0.05
    col.objects.link(foc); foc.location = focus_point
    c.dof.focus_object = foc
    return ob


def build_cameras(col):
    base = PODIUM_H * MM
    front = (0, -BODY_R * MM, base + 0.34)
    camera("CAM_Hero", col, (0.0, -7.2, 1.47), (0.0, 0, 0.66), 90, 8.0, front)
    camera("CAM_Macro", col, (-0.32, -1.40, base + 0.46), (0.0, -0.165, base + 0.337), 100, 16.0,
           (-0.03, -BODY_R * MM + 0.003, base + 0.335))
    camera("CAM_Props", col, (-1.55, -2.15, 0.36), (-1.04, -0.68, 0.03), 100, 11.0, (-1.04, -0.74, 0.02))
    camera("CAM_End", col, (0.50, -7.4, 1.47), (0.50, 0, 0.66), 90, 8.0, front)
    camera("CAM_Ref", col, (0.0, -3.83, 1.415), (0.0, 0, 0.675), 90, 32.0, front)


def setup_render(scene):
    scene.render.engine = "CYCLES"
    c = scene.cycles
    c.device = "CPU"
    c.samples = 128; c.use_adaptive_sampling = True; c.adaptive_threshold = 0.015
    c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"
    c.denoising_input_passes = "RGB_ALBEDO_NORMAL"
    c.max_bounces = 10; c.diffuse_bounces = 3; c.glossy_bounces = 6
    c.transmission_bounces = 10; c.volume_bounces = 0; c.transparent_max_bounces = 10
    c.caustics_reflective = False; c.caustics_refractive = False
    c.sample_clamp_indirect = 6.0; c.sample_clamp_direct = 0.0
    scene.render.use_persistent_data = True
    scene.render.resolution_x, scene.render.resolution_y = 1920, 1080
    scene.render.resolution_percentage = 100
    scene.render.film_transparent = False
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.compression = 30
    scene.render.threads_mode = "AUTO"
    scene.view_settings.view_transform = "AgX"
    looks = [x.identifier for x in type(scene.view_settings).bl_rna.properties["look"].enum_items]
    for want in ("AgX - Medium High Contrast", "Medium High Contrast"):
        try:
            scene.view_settings.look = want
            break
        except TypeError:
            continue
    print("view:", scene.view_settings.view_transform, "| look:", scene.view_settings.look, "| listed:", looks)
    scene.view_settings.exposure = 0.0; scene.view_settings.gamma = 1.0
    scene.frame_start, scene.frame_end = 1, TOTAL_FRAMES


def main():
    open_blend("01_model.blend")
    scene = bpy.context.scene
    col_set = get_collection("COL_Set"); col_props = get_collection("COL_Props")
    col_lgt = get_collection("COL_Lights"); col_cam = get_collection("COL_Cameras")

    mat_glass("MAT_Gel", 1.34, tint=(1.0, 0.975, 0.97, 1), shadow=0.85)
    mat_glass("MAT_Water", 1.33, shadow=0.9)
    mat_air("MAT_AirInGel", 1.34)
    mat_air("MAT_AirInSerum", 1.36)

    bottle = bpy.data.objects["BOTTLE"]
    bottle.location = (0, 0, PODIUM_H * MM + 0.0005)

    build_set(col_set)
    build_gel(col_set)
    build_spheres(col_props)
    col_ing = get_collection("COL_Ingredients", col_props)
    build_ingredients(col_ing)
    col_ing.hide_render = True          # shot 4 and the props still switch these on
    build_bottle_droplets(col_props, bottle)
    build_lights(col_lgt)
    build_cameras(col_cam)
    setup_render(scene)
    scene.camera = bpy.data.objects["CAM_Hero"]
    save_blend("02_scene.blend")


if __name__ == "__main__":
    main()
