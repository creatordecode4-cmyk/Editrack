"""Shared helpers for the Misfits Grape ad. Blender 4.2 - 5.3 (headless bpy)."""
import bpy, bmesh, math, os, json, random
from mathutils import Vector, Matrix, Euler
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
P = lambda *p: os.path.join(ROOT, *p)
V = bpy.app.version
FPS, TOTAL = 24, 912
SHOTS = {1: (1, 72), 2: (73, 168), 3: (169, 264), 4: (265, 384),
         5: (385, 528), 6: (529, 648), 7: (649, 744), 8: (745, 912)}

# palette (sRGB hex)
PAL = dict(bg='#120A1F', glow='#B79AD6', can='#5A2CA0', teal='#2FC4B2', yellow='#F2C230', white='#FFFFFF')


def srgb2lin(c):
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def hexc(h, a=1.0, mul=1.0):
    h = h.lstrip('#')
    return tuple(srgb2lin(int(h[i:i + 2], 16) / 255.0) * mul for i in (0, 2, 4)) + (a,)


# ---------------------------------------------------------------- scene / data
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    return bpy.context.scene


def coll(name, parent=None):
    c = bpy.data.collections.get(name)
    if c is None:
        c = bpy.data.collections.new(name)
        (parent or bpy.context.scene.collection).children.link(c)
    return c


def link(obj, c=None):
    (c or bpy.context.scene.collection).objects.link(obj)
    return obj


def empty(name, loc=(0, 0, 0), parent=None, c=None, size=0.01):
    e = bpy.data.objects.new(name, None)
    e.empty_display_size = size
    e.location = loc
    if parent is not None:
        e.parent = parent
    return link(e, c)


def obj_from_bm(name, bm, c=None, smooth=True, parent=None):
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    if smooth:
        me.polygons.foreach_set('use_smooth', [True] * len(me.polygons))
    me.update()
    o = bpy.data.objects.new(name, me)
    if parent is not None:
        o.parent = parent
    return link(o, c)


def set_parent(o, p):
    o.parent = p
    return o


def hide(o, state=True, recursive=True):
    o.hide_render = state; o.hide_viewport = state
    if recursive:
        for ch in o.children:
            hide(ch, state, True)


def hide_coll(c, state=True):
    c.hide_render = state; c.hide_viewport = state


# ---------------------------------------------------------------- materials
def new_mat(name):
    """Fresh node material. returns (mat, nodes, links, principled, output)."""
    m = bpy.data.materials.new(name)
    if m.node_tree is None:              # Blender < 5.x
        m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    out = nt.nodes.new('ShaderNodeOutputMaterial'); out.location = (400, 0)
    b = nt.nodes.new('ShaderNodeBsdfPrincipled'); b.location = (0, 0)
    nt.links.new(b.outputs[0], out.inputs['Surface'])
    return m, nt.nodes, nt.links, b, out


_printed = False


def sset(node, **kw):
    """Set inputs by (exact) socket name, with spaces written as underscores."""
    global _printed
    for k, v in kw.items():
        name = k.replace('_', ' ')
        if name not in node.inputs:
            if not _printed:
                print('[sset] sockets of', node.bl_idname, [i.name for i in node.inputs]); _printed = True
            raise KeyError(name)
        node.inputs[name].default_value = v


def N(nodes, idname, loc=(0, 0), **props):
    n = nodes.new(idname); n.location = loc
    for k, v in props.items():
        setattr(n, k, v)
    return n


def math_node(nodes, links, op, a, b=None, c=None, clamp=False):
    n = nodes.new('ShaderNodeMath'); n.operation = op; n.use_clamp = clamp
    for i, x in enumerate((a, b, c)):
        if x is None:
            continue
        if isinstance(x, (int, float)):
            n.inputs[i].default_value = x
        else:
            links.new(x, n.inputs[i])
    return n.outputs[0]


def vmath(nodes, links, op, a, b=None, scale=None):
    n = nodes.new('ShaderNodeVectorMath'); n.operation = op
    for i, x in enumerate((a, b)):
        if x is None:
            continue
        if isinstance(x, (tuple, list, Vector)):
            n.inputs[i].default_value = x
        else:
            links.new(x, n.inputs[i])
    if scale is not None:
        if isinstance(scale, (int, float)):
            n.inputs['Scale'].default_value = scale
        else:
            links.new(scale, n.inputs['Scale'])
    return n


def ramp(nodes, links, fac, stops, interp='LINEAR'):
    """stops: [(pos, (r,g,b,a)), ...]"""
    r = nodes.new('ShaderNodeValToRGB')
    r.color_ramp.interpolation = interp
    els = r.color_ramp.elements
    while len(els) < len(stops):
        els.new(0.5)
    for e, (p, c) in zip(els, stops):
        e.position = p; e.color = c if len(c) == 4 else (*c, 1)
    if fac is not None:
        links.new(fac, r.inputs[0])
    return r


def frame_driver(id_data, path, expr='frame/24.0'):
    """Drive a property from the frame number (sub-frame exact, so motion blur works)."""
    fc = id_data.driver_add(path)
    fc.driver.type = 'SCRIPTED'
    fc.driver.expression = expr
    return fc


# ---------------------------------------------------------------- animation
def _fc(idb, path, index):
    if idb.animation_data is None:
        idb.animation_data_create()
    ad = idb.animation_data
    if ad.action is None:
        ad.action = bpy.data.actions.new(idb.name + 'Action')
    act = ad.action
    if hasattr(act, 'fcurve_ensure_for_datablock'):          # 4.4+ slotted actions
        try:
            return act.fcurve_ensure_for_datablock(idb, path, index=index)
        except TypeError:
            return act.fcurve_ensure_for_datablock(idb, data_path=path, index=index)
    fc = act.fcurves.find(path, index=index)                 # legacy
    return fc or act.fcurves.new(path, index=index)


def fcurves_of(idb):
    ad = idb.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    if hasattr(act, 'fcurves'):
        return list(act.fcurves)
    from bpy_extras import anim_utils
    cb = anim_utils.action_get_channelbag_for_slot(act, ad.action_slot)
    return list(cb.fcurves) if cb else []


def bake_curve(idb, path, index, frames, values, interp='LINEAR'):
    fc = _fc(idb, path, index)
    n0 = len(fc.keyframe_points)
    fc.keyframe_points.add(len(frames))
    for i, (f, v) in enumerate(zip(frames, values)):
        kp = fc.keyframe_points[n0 + i]
        kp.co = (f, v); kp.interpolation = interp
    fc.update()
    return fc


def bake(obj, f0, f1, fn, pad=1):
    """fn(frame) -> dict with any of loc, rot (euler xyz), scale. One key per frame, linear."""
    frames = list(range(f0 - pad, f1 + pad + 1))
    acc = {}
    for f in frames:
        d = fn(f)
        for k, v in d.items():
            if isinstance(v, (int, float)):
                v = (v, v, v) if k == 'scale' else (v,)
            for i, x in enumerate(v):
                acc.setdefault((k, i), []).append(float(x))
    names = dict(loc='location', rot='rotation_euler', scale='scale')
    for (k, i), vals in acc.items():
        bake_curve(obj, names.get(k, k), i, frames, vals)


def key_prop(idb, path, pairs, index=0, interp='LINEAR'):
    """pairs: [(frame, value), ...] for a scalar property (e.g. hide_render, energy)."""
    bake_curve(idb, path, index, [p[0] for p in pairs], [float(p[1]) for p in pairs], interp)


def key_visibility(obj, on_from, on_to):
    """Render-visible only for on_from <= frame <= on_to."""
    key_prop(obj, 'hide_render', [(on_from - 1, 1), (on_from, 0), (on_to, 0), (on_to + 1, 1)], interp='CONSTANT')
    key_prop(obj, 'hide_viewport', [(on_from - 1, 1), (on_from, 0), (on_to, 0), (on_to + 1, 1)], interp='CONSTANT')


# easing ---------------------------------------------------------------------
def clamp01(t):
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def lerp(a, b, t):
    return a + (b - a) * t


def smooth(t):
    t = clamp01(t); return t * t * (3 - 2 * t)


def smoother(t):
    t = clamp01(t); return t * t * t * (t * (t * 6 - 15) + 10)


def ease_out(t, p=3):
    t = clamp01(t); return 1 - (1 - t) ** p


def ease_in(t, p=3):
    t = clamp01(t); return t ** p


def seg(f, f0, f1):
    """normalised 0..1 position of frame f inside [f0, f1]"""
    return clamp01((f - f0) / float(f1 - f0)) if f1 != f0 else float(f >= f1)


def back_out(t, s=1.70158):
    t = clamp01(t) - 1
    return t * t * ((s + 1) * t + s) + 1


# ---------------------------------------------------------------- geometry nodes
def gn_set(mod, name, value):
    """Set a Geometry Nodes modifier input by socket *name* on any Blender version."""
    ident = None
    for it in mod.node_group.interface.items_tree:
        if getattr(it, 'in_out', None) == 'INPUT' and it.name == name:
            ident = it.identifier
    if ident is None:
        raise KeyError(name)
    try:                                        # 5.2+
        getattr(mod.properties.inputs, ident).value = value
        return
    except AttributeError:
        pass
    mod[ident] = value                          # <= 5.1


def gn_group(name):
    g = bpy.data.node_groups.new(name, 'GeometryNodeTree')
    g.interface.new_socket('Geometry', in_out='INPUT', socket_type='NodeSocketGeometry')
    g.interface.new_socket('Geometry', in_out='OUTPUT', socket_type='NodeSocketGeometry')
    gi = g.nodes.new('NodeGroupInput'); gi.location = (-900, 0)
    go = g.nodes.new('NodeGroupOutput'); go.location = (900, 0)
    return g, gi, go


def gn_input(g, name, typ, default=None, mn=None, mx=None):
    s = g.interface.new_socket(name, in_out='INPUT', socket_type=typ)
    if default is not None:
        try:
            s.default_value = default
        except Exception:
            pass
    return s


def add_attr(me, name, typ, domain, values):
    a = me.attributes.new(name, typ, domain)
    key = 'vector' if typ == 'FLOAT_VECTOR' else 'value'
    a.data.foreach_set(key, np.asarray(values, dtype=np.float32 if typ != 'INT' else np.int32).ravel())
    return a


# ---------------------------------------------------------------- mesh helpers
def lathe_strip(bm, pts, segs=128, uvf=None, mat=0, flip=False, rot=-math.pi / 2, tag=None):
    """Lathe (r, z) points around Z with its own vertices (so strip borders stay sharp).
    uvf(phi, r, z) -> (u, v). `rot` turns the seam/front (phi = 0 faces -Y by default).
    Returns list of created faces."""
    uv = bm.loops.layers.uv.verify()
    tl = bm.faces.layers.int.get('tag') or bm.faces.layers.int.new('tag')
    rings = []
    for r, z in pts:
        if r < 1e-7:
            rings.append([bm.verts.new((0, 0, z))])
        else:
            ring = []
            for i in range(segs):
                phi = -math.pi + 2 * math.pi * i / segs
                a = phi + rot
                ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z)))
            rings.append(ring)
    faces = []
    for k in range(len(pts) - 1):
        A, B = rings[k], rings[k + 1]
        for i in range(segs):
            j = (i + 1) % segs
            if len(A) == 1 and len(B) == 1:
                continue
            if len(A) == 1:
                vs = [A[0], B[i], B[j]]; ph = [None, i, i + 1]; kk = [k, k + 1, k + 1]
            elif len(B) == 1:
                vs = [A[i], A[j], B[0]]; ph = [i, i + 1, None]; kk = [k, k, k + 1]
            else:
                vs = [A[i], A[j], B[j], B[i]]; ph = [i, i + 1, i + 1, i]; kk = [k, k, k + 1, k + 1]
            if flip:
                vs, ph, kk = vs[::-1], ph[::-1], kk[::-1]
            f = bm.faces.new(vs); f.material_index = mat; f.smooth = True
            if tag is not None:
                f[tl] = tag
            if uvf:
                for lp, pi, ki in zip(f.loops, ph, kk):
                    phi = -math.pi + 2 * math.pi * ((i + 0.5) if pi is None else pi) / segs
                    lp[uv].uv = uvf(phi, pts[ki][0], pts[ki][1])
            faces.append(f)
    return faces


def arc_pts(c, r, a0, a1, n):
    """points on a circle arc in the (r, z) plane, angles in degrees"""
    return [(c[0] + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
             c[1] + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]


def noise_displace(o, strength, scale, seed=0):
    """cheap vertex noise along normals"""
    from mathutils import noise
    me = o.data
    off = Vector((seed * 13.1, seed * 7.7, seed * 3.3))
    for v in me.vertices:
        n = noise.noise(v.co * scale + off)
        v.co += v.normal * n * strength
    me.update()


def add_mod(o, typ, name=None, **kw):
    m = o.modifiers.new(name or typ, typ)
    for k, v in kw.items():
        setattr(m, k, v)
    return m


def look_at(obj, target):
    d = Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
