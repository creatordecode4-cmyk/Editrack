"""Shared paths, constants and helpers for the PlumpX Serum ad pipeline.

Scale: everything is built at 10x real size. 1 real millimetre = MM Blender units.
"""
import math
import os

import bpy
import bmesh
import numpy as np
from mathutils import Vector

ROOT = "/home/user/Editrack/plumpx_ad"
REF = os.path.join(ROOT, "ref")
FONTS = os.path.join(ROOT, "fonts")
TEX = os.path.join(ROOT, "tex")
BLEND = os.path.join(ROOT, "blend")
STILLS = os.path.join(ROOT, "stills")
FRAMES = os.path.join(ROOT, "frames")
OUT = os.path.join(ROOT, "out")
for _d in (TEX, BLEND, STILLS, FRAMES, OUT):
    os.makedirs(_d, exist_ok=True)

MM = 0.01            # 1 real mm in Blender units (10x scale)
FPS = 24
TOTAL_FRAMES = 864

# shot -> (first frame, last frame), 24 fps, 864 frames = 36 s
SHOTS = {1: (1, 96), 2: (97, 168), 3: (169, 264), 4: (265, 360), 5: (361, 456),
         6: (457, 552), 7: (553, 672), 8: (673, 816), 9: (817, 864)}

BLACK_FROM = 840      # shot 9 is fully black from here on (only the 2D wordmark shows): nothing to render

F_CORMORANT = os.path.join(FONTS, "CormorantGaramond-VF.ttf")
F_PLAYFAIR = os.path.join(FONTS, "PlayfairDisplay-VF.ttf")
F_SANS = "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf"
F_SANS_FALLBACK = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

# palette
PINK_LIGHT = "#F3D9D6"
PINK_DEEP = "#E8C4C2"
BLACK = "#0C0C0D"
TEAL = "#2FB6C3"
CHARCOAL = "#1A1A1A"

# bottle label mapping (real mm): the texture wraps LABEL_SPAN_DEG of the body,
# and is square, so its height equals the arc length it covers.
BODY_R = 16.5
LABEL_SPAN_DEG = 200.0
LABEL_Z0 = 4.0
LABEL_SIZE_MM = BODY_R * math.radians(LABEL_SPAN_DEG)   # 57.6 mm
LABEL_PX = 4096


def srgb_to_lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hex_rgba(h, a=1.0):
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))
    return (srgb_to_lin(r), srgb_to_lin(g), srgb_to_lin(b), a)


# ---------------------------------------------------------------- profiles
def rounded(pts, n=8):
    """Polyline (r, z[, fillet]) -> polyline with circular fillets at corners."""
    out = []
    for i, p in enumerate(pts):
        f = p[2] if len(p) > 2 else 0.0
        if f <= 0 or i == 0 or i == len(pts) - 1:
            out.append((p[0], p[1]))
            continue
        p0 = np.array(pts[i - 1][:2], float)
        p1 = np.array(p[:2], float)
        p2 = np.array(pts[i + 1][:2], float)
        d0, d2 = p0 - p1, p2 - p1
        l0, l2 = np.linalg.norm(d0), np.linalg.norm(d2)
        d0, d2 = d0 / l0, d2 / l2
        ang = math.acos(max(-1.0, min(1.0, float(np.dot(d0, d2)))))
        if ang > math.pi - 1e-3:
            out.append((p[0], p[1]))
            continue
        t = min(f / math.tan(ang / 2), l0 * 0.49, l2 * 0.49)
        fe = t * math.tan(ang / 2)
        a, b = p1 + d0 * t, p1 + d2 * t
        bis = d0 + d2
        bis /= np.linalg.norm(bis)
        c = p1 + bis * (fe / math.sin(ang / 2))
        a0 = math.atan2(a[1] - c[1], a[0] - c[0])
        a1 = math.atan2(b[1] - c[1], b[0] - c[0])
        da = (a1 - a0 + math.pi) % (2 * math.pi) - math.pi
        for k in range(n + 1):
            aa = a0 + da * k / n
            out.append((c[0] + fe * math.cos(aa), c[1] + fe * math.sin(aa)))
    return out


def arc(cx, cz, rx, rz, a0, a1, n=16):
    return [(cx + rx * math.cos(math.radians(a0 + (a1 - a0) * k / n)),
             cz + rz * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]


def densify(profile, max_len=0.8):
    out = [profile[0]]
    for a, b in zip(profile[:-1], profile[1:]):
        d = math.hypot(b[0] - a[0], b[1] - a[1])
        k = max(1, int(math.ceil(d / max_len)))
        for j in range(1, k + 1):
            out.append((a[0] + (b[0] - a[0]) * j / k, a[1] + (b[1] - a[1]) * j / k))
    return out


# ------------------------------------------------------------------ meshes
def new_object(name, verts, faces, collection=None, smooth=True):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.validate()
    bm = bmesh.new()
    bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me)
    bm.free()
    if smooth:
        me.polygons.foreach_set("use_smooth", [True] * len(me.polygons))
    me.update()
    ob = bpy.data.objects.new(name, me)
    (collection or bpy.context.scene.collection).objects.link(ob)
    return ob


def lathe(name, profile, seg=128, mod=None, closed_loop=False, collection=None):
    """Revolve a (r, z) profile in real mm around Z. r == 0 at an end makes a pole.

    mod(theta, z, r) -> delta r lets a profile carry ribs or dents.
    closed_loop joins the last ring back to the first (hollow shells).
    """
    verts, rings = [], []
    for (r, z) in profile:
        if r < 1e-6:
            rings.append([len(verts)])
            verts.append((0.0, 0.0, z * MM))
        else:
            ring = []
            for i in range(seg):
                th = 2 * math.pi * i / seg
                rr = r + (mod(th, z, r) if mod else 0.0)
                ring.append(len(verts))
                verts.append((rr * math.cos(th) * MM, rr * math.sin(th) * MM, z * MM))
            rings.append(ring)
    faces = []
    pairs = list(zip(rings[:-1], rings[1:]))
    if closed_loop:
        pairs.append((rings[-1], rings[0]))
    for a, b in pairs:
        if len(a) == 1 and len(b) == 1:
            continue
        for i in range(seg):
            j = (i + 1) % seg
            if len(a) == 1:
                faces.append((a[0], b[i], b[j]))
            elif len(b) == 1:
                faces.append((a[i], a[j], b[0]))
            else:
                faces.append((a[i], a[j], b[j], b[i]))
    return new_object(name, verts, faces, collection)


def tube_along(name, points, radius, seg=12, caps=True, collection=None):
    """Sweep a circle along a 3D polyline (Blender units). radius may be a list."""
    pts = [Vector(p) for p in points]
    n = len(pts)
    radii = radius if isinstance(radius, (list, tuple)) else [radius] * n
    verts, faces = [], []
    normal = None
    for i, p in enumerate(pts):
        t = (pts[min(i + 1, n - 1)] - pts[max(i - 1, 0)]).normalized()
        if normal is None:
            ref = Vector((0, 0, 1)) if abs(t.z) < 0.9 else Vector((1, 0, 0))
            normal = (ref - t * ref.dot(t)).normalized()
        else:
            normal = (normal - t * normal.dot(t)).normalized()
        binormal = t.cross(normal)
        for k in range(seg):
            a = 2 * math.pi * k / seg
            verts.append(tuple(p + (normal * math.cos(a) + binormal * math.sin(a)) * radii[i]))
    for i in range(n - 1):
        for k in range(seg):
            a, b = i * seg + k, i * seg + (k + 1) % seg
            faces.append((a, b, b + seg, a + seg))
    if caps:
        c0 = len(verts)
        verts.append(tuple(pts[0]))
        c1 = len(verts)
        verts.append(tuple(pts[-1]))
        for k in range(seg):
            faces.append((c0, (k + 1) % seg, k))
            base = (n - 1) * seg
            faces.append((c1, base + k, base + (k + 1) % seg))
    return new_object(name, verts, faces, collection)


# --------------------------------------------------------------- materials
def new_mat(name):
    m = bpy.data.materials.get(name)
    if m:
        bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    nt = m.node_tree
    bsdf = next(n for n in nt.nodes if n.type == "BSDF_PRINCIPLED")
    out = next(n for n in nt.nodes if n.type == "OUTPUT_MATERIAL")
    return m, nt, bsdf, out


def setp(bsdf, **kw):
    """Set Principled inputs by name, with underscores for spaces."""
    for k, v in kw.items():
        name = k.replace("_", " ")
        if name not in bsdf.inputs:
            raise KeyError(f"Principled BSDF has no input '{name}'")
        bsdf.inputs[name].default_value = v


def add_shadow_trick(nt, bsdf, out, strength=0.8, ring=True):
    """Clear materials cast light, ring-shaped shadows instead of solid black ones.

    Shadow rays see the surface as mostly transparent at the centre and opaque at
    grazing angles, which reads as a soft caustic under spheres and drops.
    """
    N, L = nt.nodes, nt.links
    lp = N.new("ShaderNodeLightPath")
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L.new(lw.outputs["Facing"], inv.inputs[1])
    fac = N.new("ShaderNodeMath"); fac.operation = "MULTIPLY"
    L.new(lp.outputs["Is Shadow Ray"], fac.inputs[0])
    if ring:
        L.new(inv.outputs[0], fac.inputs[1])
    else:                       # flat sheets: an even, faint shadow
        fac.inputs[1].default_value = 1.0
    amt = N.new("ShaderNodeMath"); amt.operation = "MULTIPLY"; amt.inputs[1].default_value = strength
    L.new(fac.outputs[0], amt.inputs[0])
    tr = N.new("ShaderNodeBsdfTransparent")
    tr.inputs["Color"].default_value = (1.0, 0.97, 0.96, 1)
    mix = N.new("ShaderNodeMixShader")
    L.new(amt.outputs[0], mix.inputs[0]); L.new(bsdf.outputs[0], mix.inputs[1]); L.new(tr.outputs[0], mix.inputs[2])
    L.new(mix.outputs[0], out.inputs["Surface"])
    return mix


def mat_glass(name, ior, rough=0.0, tint=(1, 1, 1, 1), shadow=0.8, ring=True):
    m, nt, b, out = new_mat(name)
    setp(b, Base_Color=tint, Roughness=rough, IOR=ior, Transmission_Weight=1.0)
    if shadow:
        add_shadow_trick(nt, b, out, shadow, ring)
    return m


def mat_air(name, outer_ior):
    """Air pocket inside a liquid: a glass shader with the inverse IOR."""
    m, nt, b, out = new_mat(name)
    N, L = nt.nodes, nt.links
    g = N.new("ShaderNodeBsdfGlass")
    g.inputs["IOR"].default_value = 1.0 / outer_ior
    g.inputs["Roughness"].default_value = 0.0
    N.remove(b)
    add_shadow_trick(nt, g, out, 0.95)
    return m


def get_collection(name, parent=None):
    col = bpy.data.collections.get(name)
    if col is None:
        col = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(col)
    return col


def set_parent(child, parent):
    child.parent = parent
    child.matrix_parent_inverse.identity()


def look_at(obj, target, roll=0.0):
    d = Vector(target) - obj.location
    q = d.to_track_quat("-Z", "Y")
    obj.rotation_euler = q.to_euler()
    if roll:
        obj.rotation_euler.rotate_axis("Z", roll)


def save_blend(name):
    path = os.path.join(BLEND, name)
    bpy.ops.wm.save_as_mainfile(filepath=path, compress=True)
    print("SAVED", path)
    return path


def open_blend(name):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BLEND, name))


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.fps = FPS
    s.unit_settings.system = "METRIC"
    return s
