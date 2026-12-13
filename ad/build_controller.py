"""Assemble the DualSense from ad/cache/controller_parts.npz into Blender objects (headless bpy).

build_controller(name) -> root Empty with children (all separate, animatable):
  shell, core, touchpad, lightbar, L1, R1, L2, R2 (origin on hinge), stickL/stickR (origin on ball),
  btn_triangle/circle/cross/square (+symbol), dpad_up/right/down/left (+arrow), create, options,
  ps_button, mute, speaker, mic, leds, usbc.
Model frame (metres): x right, y up (towards triggers), z towards the player. Front surface at z ~ +0.011.
"""
import bpy, bmesh, os, json, math, numpy as np
from mathutils import Vector, Matrix

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, 'cache')
MM = 0.001
_P = None


def parts():
    global _P
    if _P is None:
        _P = dict(np.load(os.path.join(CACHE, 'controller_parts.npz')))
        _P['LAYOUT'] = json.load(open(os.path.join(CACHE, 'controller_layout.json')))
    return _P


def zf_at(x, y, key='zf'):
    P = parts(); res = float(P['RES'])
    i = (x + float(P['XMAX'])) / res - .5; j = (y + float(P['YMAX'])) / res - .5
    i0, j0 = int(i), int(j); a, b = i - i0, j - j0
    Z = P[key]
    return float(Z[j0, i0] * (1 - a) * (1 - b) + Z[j0, i0 + 1] * a * (1 - b) + Z[j0 + 1, i0] * (1 - a) * b + Z[j0 + 1, i0 + 1] * a * b)


_MESH = {}


def np_mesh(name, v, f, n=None):
    """mesh datablock (cached by name so the three colourways share geometry)."""
    if name in _MESH:
        return _MESH[name]
    me = bpy.data.meshes.new(name)
    me.vertices.add(len(v)); me.vertices.foreach_set('co', (np.asarray(v, np.float32) * MM).ravel())
    f = np.asarray(f, np.int32)
    if f.shape[1] == 3:
        me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
        me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 3, dtype=np.int32))
    else:
        me.loops.add(f.size); me.loops.foreach_set('vertex_index', f.ravel())
        me.polygons.add(len(f)); me.polygons.foreach_set('loop_start', np.arange(0, f.size, 4, dtype=np.int32))
    me.update(calc_edges=True)
    me.polygons.foreach_set('use_smooth', np.ones(len(me.polygons), bool))
    if n is not None:
        # make sure marching-cubes normals point out
        me.normals_split_custom_set_from_vertices(np.asarray(n, np.float32))
    me.update()
    _MESH[name] = me
    return me


def lathe(name, prof, seg=96, cap_top=True):
    """revolve a (r, z) profile (mm) around z. Returns mesh datablock (quads, smooth)."""
    if name in _MESH:
        return _MESH[name]
    prof = np.asarray(prof, np.float32); n = len(prof)
    ang = np.linspace(0, 2 * np.pi, seg, endpoint=False)
    v = np.stack([np.outer(prof[:, 0], np.cos(ang)), np.outer(prof[:, 0], np.sin(ang)), np.repeat(prof[:, 1:2], seg, 1)], -1).reshape(-1, 3)
    a = np.arange(n - 1)[:, None] * seg + np.arange(seg)[None, :]
    b = np.arange(n - 1)[:, None] * seg + (np.arange(seg)[None, :] + 1) % seg
    f = np.stack([a, b, b + seg, a + seg], -1).reshape(-1, 4)
    me = bpy.data.meshes.new(name); me.from_pydata((v * MM).tolist(), [], f.tolist())
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-7)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(me); bm.free()
    for p in me.polygons: p.use_smooth = True
    _MESH[name] = me
    return me


def arc(c, r, a0, a1, n=8):
    """profile helper: arc points (r,z) around centre c."""
    t = np.radians(np.linspace(a0, a1, n))
    return [(c[0] + r * np.cos(x), c[1] + r * np.sin(x)) for x in t]


def flat_mesh(name, polys, zfun, lift=0.045):
    """thin printed-symbol mesh: list of 2D polygons (mm), z from zfun(x,y)+lift."""
    if name in _MESH:
        return _MESH[name]
    vs, fs = [], []
    for poly in polys:
        o = len(vs)
        vs += [(x * MM, y * MM, (zfun(x, y) + lift) * MM) for x, y in poly]
        fs.append(list(range(o, o + len(poly))))
    me = bpy.data.meshes.new(name); me.from_pydata(vs, [], fs); me.update()
    _MESH[name] = me
    return me


def densify(pts, step=0.35, closed=True):
    pts = np.asarray(pts, float); out = []
    n = len(pts)
    for i in range(n if closed else n - 1):
        a, b = pts[i], pts[(i + 1) % n]
        k = max(1, int(np.linalg.norm(b - a) / step))
        out += [a + (b - a) * t / k for t in range(k)]
    if not closed: out.append(pts[-1])
    return np.array(out)


def bar_polys(a, b, w, step=0.35):
    a, b = np.asarray(a, float), np.asarray(b, float); d = (b - a) / np.linalg.norm(b - a); nn = np.array([-d[1], d[0]]) * w / 2
    p = densify([a, b], step, closed=False)
    return [[tuple(p[i] - nn), tuple(p[i + 1] - nn), tuple(p[i + 1] + nn), tuple(p[i] + nn)] for i in range(len(p) - 1)]


def _mitre(pts, w):
    return ring_polys(pts, w, _ret=True)


def ring_polys(pts, w, _ret=False):
    """closed polyline -> quad strip polygons of stroke width w (mitred corners, densified edges)."""
    pts = np.asarray(pts, float); n = len(pts); out = []
    if n <= 8 and not _ret:
        # sharp-cornered shape: mitre the corners first, then subdivide each side
        inner, outer = _mitre(pts, w)
        for i in range(n):
            j = (i + 1) % n
            pi = densify([inner[i], inner[j]], closed=False); po = densify([outer[i], outer[j]], closed=False)
            k = min(len(pi), len(po)); pi = np.array([inner[i] + (inner[j] - inner[i]) * t / (k - 1) for t in range(k)]); po = np.array([outer[i] + (outer[j] - outer[i]) * t / (k - 1) for t in range(k)])
            out += [[tuple(pi[t]), tuple(pi[t + 1]), tuple(po[t + 1]), tuple(po[t])] for t in range(k - 1)]
        return out
    nrm = []
    for i in range(n):
        a, b, c = pts[i - 1], pts[i], pts[(i + 1) % n]
        d1 = (b - a) / np.linalg.norm(b - a); d2 = (c - b) / np.linalg.norm(c - b)
        n1 = np.array([-d1[1], d1[0]]); n2 = np.array([-d2[1], d2[0]])
        m = n1 + n2; m /= np.linalg.norm(m); m /= max(0.35, float(m @ n1))
        nrm.append(m)
    nrm = np.array(nrm)
    inner = pts - nrm * w / 2; outer = pts + nrm * w / 2
    if _ret: return inner, outer
    for i in range(n):
        j = (i + 1) % n
        out.append([tuple(inner[i]), tuple(inner[j]), tuple(outer[j]), tuple(outer[i])])
    return out


def new_obj(name, me, parent, loc=(0, 0, 0), rot=(0, 0, 0), col=None):
    ob = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(ob)
    ob.parent = parent; ob.location = Vector(loc) * MM; ob.rotation_euler = rot
    return ob


def build_controller(name='DS', collection=None):
    P = parts(); LY = P['LAYOUT']
    col = collection or bpy.context.scene.collection
    root = bpy.data.objects.new(name, None); col.objects.link(root)
    root.empty_display_size = 0.02
    O = {'root': root}

    def add(key, me, loc=(0, 0, 0), rot=(0, 0, 0), parent=None):
        ob = new_obj(f'{name}_{key}', me, parent or root, loc, rot, col); ob['part'] = key; O[key] = ob; return ob

    for k in ('core', 'shell', 'touchpad', 'lightbar', 'L1', 'R1'):
        add(k, np_mesh('DSM_' + k, P[k + '_v'], P[k + '_f'], P[k + '_n']))

    # ---- face buttons (lathe) + printed symbols
    r = LY['face_r']; top = 1.75; sag = 0.16
    prof = [(0.0, top)] + [(rr, top - sag * (rr / r) ** 2) for rr in np.linspace(0.6, r - 0.55, 8)] + arc((r - 0.55, top - sag - 0.55), 0.55, 80, 0, 7) + [(r, -4.0)]
    bme = lathe('DSM_facebtn', prof)
    dome = lambda x, y: top - sag * (x * x + y * y) / (r * r)
    cx, cy = LY['face_c']; o = LY['face_off']; sw = 0.42
    t = np.radians(np.linspace(0, 360, 48, endpoint=False))
    sym = {
        'triangle': ring_polys([(2.9 * math.cos(a), 2.9 * math.sin(a) - 0.25) for a in np.radians([90, 210, 330])], sw),
        'circle': ring_polys(np.stack([2.55 * np.cos(t), 2.55 * np.sin(t)], 1), sw),
        'cross': bar_polys((-2.35, -2.35), (2.35, 2.35), sw) + bar_polys((-2.35, 2.35), (2.35, -2.35), sw),
        'square': ring_polys([(-2.2, -2.2), (2.2, -2.2), (2.2, 2.2), (-2.2, 2.2)], sw),
    }
    for key, (dx, dy) in (('triangle', (0, o)), ('circle', (o, 0)), ('cross', (0, -o)), ('square', (-o, 0))):
        x, y = cx + dx, cy + dy
        b = add('btn_' + key, bme, (x, y, zf_at(x, y)))
        s = add('sym_' + key, flat_mesh('DSM_sym_' + key, sym[key], dome), parent=b)

    # ---- d-pad
    dx0, dy0 = LY['dpad_c']; zd = zf_at(dx0, dy0)
    dme = np_mesh('DSM_dpad', P['dpad_seg_v'], P['dpad_seg_f'], P['dpad_seg_n'])
    dtop = lambda x, y: 1.55 - 0.0042 * (y - 8.5) ** 2
    ame = flat_mesh('DSM_dpad_arrow', [[(0, 10.9), (-0.85, 9.7), (0.85, 9.7)]], dtop)
    for k, key in enumerate(('up', 'right', 'down', 'left')):
        d = add('dpad_' + key, dme, (dx0, dy0, zd), (0, 0, -math.pi / 2 * k))
        add('sym_dpad_' + key, ame, parent=d)

    # ---- create / options pills
    pw, ph = LY['pill_size']
    pprof = [(0.0, 0.75)] + arc((pw / 2 - 0.5, 0.25), 0.5, 85, 0, 6) + [(pw / 2, -3.0)]
    pme = lathe('DSM_pillcap', pprof, seg=48)
    for key, (px, py, ang) in zip(('create', 'options'), LY['pill']):
        # stretch a lathe into a capsule: split the mesh at y=0 and pull the halves apart
        mname = 'DSM_pill'
        if mname not in _MESH:
            me = pme.copy(); me.name = mname
            off = (ph - pw) / 2 * MM
            for v in me.vertices:
                v.co.y += off if v.co.y >= 0 else -off
            _MESH[mname] = me
        add(key, _MESH[mname], (px, py, zf_at(px, py)), (0, 0, math.radians(ang)))

    # ---- sticks: cap + stem (lathe), parented to a pivot at the ball centre
    cr = LY['stick_cap_r']
    sprof = ([(0.0, 8.55)] + [(rr, 8.55 + 0.75 * (rr / 6.3) ** 2) for rr in np.linspace(0.8, 6.3, 9)]          # concave dish
             + arc((7.1, 9.25), 0.85, 150, 20, 7) + arc((cr - 1.0, 8.6), 1.0, 60, -60, 9)                     # raised rim, outer edge
             + [(cr - 1.4, 7.0), (7.0, 6.2), (5.4, 5.3), (4.7, 4.2), (4.5, 2.0), (4.5, -4.0)])
    sme = lathe('DSM_stick', sprof)
    ball = lathe('DSM_stickball', arc((0, -7.0), 9.6, 90, -20, 24), seg=64)
    for key, (sx, sy) in zip(('stickL', 'stickR'), LY['stick']):
        z0 = zf_at(sx, sy) - 1.2
        piv = bpy.data.objects.new(f'{name}_{key}', None); col.objects.link(piv); piv.parent = root
        piv.location = Vector((sx, sy, z0 - 7.0)) * MM; piv.empty_display_size = 0.005; piv['part'] = key; O[key] = piv
        add(key + '_cap', sme, (0, 0, 7.0 + 1.0), parent=piv)
        add(key + '_ball', ball, (0, 0, 7.0), parent=piv)

    # ---- centre details on the gloss core
    px, py = LY['ps']; add('ps_button', np_mesh('DSM_ps', P['ps_button_v'], P['ps_button_f'], P['ps_button_n']), (px, py, zf_at(px, py) - 1.2 + 0.25))
    mx, my = LY['mute']
    mprof = [(0.0, 0.45)] + arc((0.45, 0.1), 0.35, 85, 0, 5) + [(0.8, -1.0)]
    mme = lathe('DSM_mutecap', mprof, seg=32).copy(); mme.name = 'DSM_mute'
    for v in mme.vertices:
        v.co.x += (2.7 if v.co.x >= 0 else -2.7) * MM
    add('mute', mme, (mx, my, zf_at(mx, my) - 1.2))
    dots = []
    for row, yy in enumerate(LY['speaker_y']):
        n = 7 - row
        for i in range(n):
            dots.append(((i - (n - 1) / 2) * LY['speaker_dx'], yy, LY['speaker_r']))
    dots.append((LY['mic'][0], LY['mic'][1], 0.42))
    t8 = np.radians(np.linspace(0, 360, 20, endpoint=False))
    zc = lambda x, y: zf_at(x, y) - 1.2
    add('holes', flat_mesh('DSM_holes', [[(x + rr * math.cos(a), y + rr * math.sin(a)) for a in t8] for x, y, rr in dots], zc, lift=0.02))
    add('leds', flat_mesh('DSM_leds', [[(x + 0.38 * math.cos(a), LY['led_y'] + 0.38 * math.sin(a)) for a in t8] for x in (-3.6, -1.8, 0, 1.8, 3.6)], zc, lift=0.02))

    # ---- triggers (origin on the hinge axis so rotation_euler.x presses them)
    tme = np_mesh('DSM_trigger', P['trigger_v'], P['trigger_f'], P['trigger_n'])
    for key, sx in (('L2', -1), ('R2', 1)):
        x = sx * LY['trig_x']; y = 45.5
        add(key, tme, (x, y, zf_at(x, 40.0, 'zmid') - 4.0))

    # ---- USB-C on the top face
    ume = lathe('DSM_usbcap', [(0.0, 0.05), (1.3, 0.05), (1.55, 0.0), (1.6, -0.6)], seg=32).copy(); ume.name = 'DSM_usb'
    for v in ume.vertices:
        v.co.x += (2.9 if v.co.x >= 0 else -2.9) * MM
    res = float(P['RES']); ymax = float(P['YMAX'])
    colc = P['zf'].shape[1] // 2
    jj = np.where(P['zf'][:, colc] > P['zmid'][:, colc] + 0.02)[0].max()
    ytop = -ymax + (jj + 1) * res
    add('usbc', ume, (0, ytop - 0.75, -4.0), (-math.pi / 2, 0, 0))
    return O


def set_mat(ob, m):
    """object-level material link, so the three colourways can share one mesh datablock."""
    if not ob.data.materials:
        ob.data.materials.append(None)
    ob.material_slots[0].link = 'OBJECT'; ob.material_slots[0].material = m


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    O = build_controller('DS')
    print({k: (len(v.data.vertices) if v.type == 'MESH' else 'empty') for k, v in O.items()})
    out = os.path.join(HERE, 'assets', 'dualsense_parts.blend')
    bpy.ops.wm.save_as_mainfile(filepath=out)
    print('saved', out)
