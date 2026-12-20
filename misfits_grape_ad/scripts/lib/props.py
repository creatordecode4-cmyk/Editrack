"""Flavour-imagery props: grapes (whole, halves, bunch), chicory flower + root, lemon wedge.
Everything is procedural (no downloads). Sizes in metres."""
import bpy, bmesh, math, random
from mathutils import Vector, Matrix, noise
from .common import *

R_GRAPE = 0.0105


# ----------------------------------------------------------------- materials
def mat_grape_skin():
    m, n, l, b, out = new_mat('MAT_GrapeSkin')
    tc = N(n, 'ShaderNodeTexCoord', (-1200, 0))
    oi = N(n, 'ShaderNodeObjectInfo', (-1200, -300))
    # deep purple skin, hue varies a little per grape
    col = ramp(n, l, oi.outputs['Random'], [(0.0, (0.085, 0.010, 0.130, 1)), (0.5, (0.050, 0.008, 0.105, 1)),
                                            (1.0, (0.120, 0.012, 0.085, 1))])
    # waxy bloom: pale, rough patches driven by noise
    nz = N(n, 'ShaderNodeTexNoise', (-1000, 200)); sset(nz, Scale=420.0, Detail=5.0, Roughness=0.65)
    ofs = vmath(n, l, 'SCALE', oi.outputs['Random'], None)
    ofs.inputs[0].default_value = (1, 1, 1); l.new(oi.outputs['Random'], ofs.inputs['Scale'])
    pv = vmath(n, l, 'ADD', tc.outputs['Object'], ofs.outputs[0]).outputs[0]
    l.new(pv, nz.inputs['Vector'])
    bl = N(n, 'ShaderNodeMapRange', (-800, 200))
    bl.inputs['From Min'].default_value = 0.42; bl.inputs['From Max'].default_value = 0.72
    bl.inputs['To Min'].default_value = 0.02; bl.inputs['To Max'].default_value = 0.34
    l.new(nz.outputs[0], bl.inputs['Value'])
    mx = N(n, 'ShaderNodeMix', (-500, 100)); mx.data_type = 'RGBA'
    l.new(bl.outputs[0], mx.inputs[0]); l.new(col.outputs[0], mx.inputs[6])
    mx.inputs[7].default_value = (0.20, 0.17, 0.34, 1)
    # stem scar on +Z
    sep = N(n, 'ShaderNodeSeparateXYZ', (-1000, -100)); l.new(tc.outputs['Object'], sep.inputs[0])
    sc = N(n, 'ShaderNodeMapRange', (-800, -100))
    sc.inputs['From Min'].default_value = R_GRAPE * 1.08; sc.inputs['From Max'].default_value = R_GRAPE * 1.15
    l.new(sep.outputs['Z'], sc.inputs['Value'])
    mx2 = N(n, 'ShaderNodeMix', (-300, 100)); mx2.data_type = 'RGBA'
    l.new(sc.outputs[0], mx2.inputs[0]); l.new(mx.outputs[2], mx2.inputs[6]); mx2.inputs[7].default_value = (0.10, 0.06, 0.03, 1)
    l.new(mx2.outputs[2], b.inputs['Base Color'])
    ro = math_node(n, l, 'MULTIPLY_ADD', bl.outputs[0], 0.65, 0.20)
    l.new(ro, b.inputs['Roughness'])
    sset(b, Subsurface_Weight=0.35, Subsurface_Radius=(1.0, 0.2, 0.45), Subsurface_Scale=0.004,
         Coat_Weight=0.08, Coat_Roughness=0.25)
    nz2 = N(n, 'ShaderNodeTexNoise', (-1000, -500)); sset(nz2, Scale=1800.0, Detail=2.0)
    l.new(tc.outputs['Object'], nz2.inputs['Vector'])
    bp = N(n, 'ShaderNodeBump', (-300, -400)); sset(bp, Strength=0.12, Distance=0.0002)
    l.new(nz2.outputs[0], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    return m


def mat_grape_flesh():
    m, n, l, b, out = new_mat('MAT_GrapeFlesh')
    tc = N(n, 'ShaderNodeTexCoord', (-1000, 0))
    ln = vmath(n, l, 'LENGTH', tc.outputs['Object'])
    r = math_node(n, l, 'DIVIDE', ln.outputs['Value'], R_GRAPE)
    col = ramp(n, l, r, [(0.0, (0.55, 0.62, 0.25, 1)), (0.55, (0.62, 0.66, 0.30, 1)), (0.86, (0.60, 0.42, 0.45, 1)),
                         (0.97, (0.25, 0.03, 0.22, 1)), (1.0, (0.05, 0.008, 0.08, 1))])
    l.new(col.outputs[0], b.inputs['Base Color'])
    sset(b, Roughness=0.10, Subsurface_Weight=0.9, Subsurface_Radius=(0.6, 0.8, 0.3), Subsurface_Scale=0.006,
         Coat_Weight=1.0, Coat_Roughness=0.04, Transmission_Weight=0.15)
    vo = N(n, 'ShaderNodeTexVoronoi', (-800, -300)); sset(vo, Scale=420.0)
    l.new(tc.outputs['Object'], vo.inputs['Vector'])
    nz = N(n, 'ShaderNodeTexNoise', (-800, -550)); sset(nz, Scale=120.0, Detail=3.0)
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    h = math_node(n, l, 'ADD', vo.outputs[0], nz.outputs[0])
    bp = N(n, 'ShaderNodeBump', (-300, -400)); sset(bp, Strength=0.25, Distance=0.0003)
    l.new(h, bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    return m


def mat_stem():
    m, n, l, b, out = new_mat('MAT_Stem')
    sset(b, Base_Color=(0.12, 0.10, 0.03, 1), Roughness=0.7)
    return m


def mat_petal():
    m, n, l, b, out = new_mat('MAT_ChicoryPetal')
    tc = N(n, 'ShaderNodeTexCoord', (-900, 0))
    ln = vmath(n, l, 'LENGTH', tc.outputs['Object'])
    r = math_node(n, l, 'DIVIDE', ln.outputs['Value'], 0.019)
    col = ramp(n, l, r, [(0.0, (0.55, 0.62, 0.95, 1)), (0.35, (0.22, 0.34, 0.90, 1)), (1.0, (0.16, 0.28, 0.85, 1))])
    wv = N(n, 'ShaderNodeTexWave', (-900, -300)); sset(wv, Scale=900.0, Distortion=1.5)
    l.new(tc.outputs['UV'], wv.inputs['Vector'])
    l.new(col.outputs[0], b.inputs['Base Color'])
    sset(b, Roughness=0.45, Subsurface_Weight=0.4, Subsurface_Radius=(0.3, 0.4, 1.0), Subsurface_Scale=0.002,
         Sheen_Weight=0.3)
    bp = N(n, 'ShaderNodeBump', (-300, -400)); sset(bp, Strength=0.2, Distance=0.0002)
    l.new(wv.outputs[0], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    m.use_backface_culling = False
    return m


def mat_simple(name, col, rough=0.5, sss=0.0, coat=0.0):
    m, n, l, b, out = new_mat(name)
    sset(b, Base_Color=(*col, 1), Roughness=rough)
    if sss:
        sset(b, Subsurface_Weight=sss, Subsurface_Radius=(0.5, 0.5, 0.3), Subsurface_Scale=0.003)
    if coat:
        sset(b, Coat_Weight=coat, Coat_Roughness=0.05)
    return m


def mat_root():
    m, n, l, b, out = new_mat('MAT_ChicoryRoot')
    tc = N(n, 'ShaderNodeTexCoord', (-900, 0))
    wv = N(n, 'ShaderNodeTexWave', (-700, -200)); wv.bands_direction = 'Z'
    sset(wv, Scale=260.0, Distortion=6.0, Detail=3.0, Detail_Scale=2.0)
    l.new(tc.outputs['Object'], wv.inputs['Vector'])
    nz = N(n, 'ShaderNodeTexNoise', (-700, 100)); sset(nz, Scale=160.0, Detail=5.0)
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    col = ramp(n, l, nz.outputs[0], [(0.25, (0.22, 0.15, 0.08, 1)), (0.6, (0.46, 0.36, 0.22, 1)), (0.9, (0.58, 0.50, 0.36, 1))])
    l.new(col.outputs[0], b.inputs['Base Color'])
    sset(b, Roughness=0.68, Subsurface_Weight=0.15, Subsurface_Scale=0.003)
    h = math_node(n, l, 'MULTIPLY_ADD', wv.outputs[0], 0.6, nz.outputs[0])
    bp = N(n, 'ShaderNodeBump', (-300, -400)); sset(bp, Strength=0.6, Distance=0.0006)
    l.new(h, bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    return m


R_LEMON = 0.027


def mat_lemon():
    """Wedge cut lengthwise: juicy translucent pulp with radial vesicles, white core line, pith band, pored rind."""
    m, n, l, b, out = new_mat('MAT_Lemon')
    tc = N(n, 'ShaderNodeTexCoord', (-1400, 0))
    mp = N(n, 'ShaderNodeMapping', (-1200, 0)); mp.inputs['Scale'].default_value = (1, 1, 1 / 1.18)
    l.new(tc.outputs['Object'], mp.inputs['Vector'])
    ln = vmath(n, l, 'LENGTH', mp.outputs[0])
    r = math_node(n, l, 'DIVIDE', ln.outputs['Value'], R_LEMON)
    sp = N(n, 'ShaderNodeSeparateXYZ', (-1200, -250)); l.new(tc.outputs['Object'], sp.inputs[0])
    ax = math_node(n, l, 'DIVIDE', math_node(n, l, 'SQRT', math_node(n, l, 'ADD', math_node(n, l, 'MULTIPLY', sp.outputs['X'], sp.outputs['X']),
                   math_node(n, l, 'MULTIPLY', sp.outputs['Y'], sp.outputs['Y']))), R_LEMON)
    # vesicles: streaks running from the core outward (bands along Z)
    wv = N(n, 'ShaderNodeTexWave', (-1000, -500)); wv.bands_direction = 'Z'
    sset(wv, Scale=330.0, Distortion=7.0, Detail=3.0, Detail_Scale=3.0)
    l.new(tc.outputs['Object'], wv.inputs['Vector'])
    vo = N(n, 'ShaderNodeTexVoronoi', (-1000, -800)); sset(vo, Scale=520.0)
    mp2 = N(n, 'ShaderNodeMapping', (-1200, -800)); mp2.inputs['Scale'].default_value = (0.3, 0.3, 1.0)
    l.new(tc.outputs['Object'], mp2.inputs['Vector']); l.new(mp2.outputs[0], vo.inputs['Vector'])
    streak = math_node(n, l, 'MULTIPLY_ADD', wv.outputs[0], 0.6, math_node(n, l, 'MULTIPLY', vo.outputs[0], 0.5))
    pulpc = ramp(n, l, streak, [(0.2, (0.72, 0.40, 0.01, 1)), (0.6, (0.92, 0.66, 0.04, 1)), (0.95, (1.0, 0.86, 0.26, 1))])
    col = ramp(n, l, r, [(0.0, (1, 1, 1, 1)), (0.845, (1, 1, 1, 1)), (0.865, (0.95, 0.92, 0.70, 1)),
                         (0.945, (0.94, 0.90, 0.66, 1)), (0.972, (0.90, 0.58, 0.02, 1)), (1.0, (0.86, 0.52, 0.01, 1))])
    pulp = ramp(n, l, r, [(0.83, (1, 1, 1, 1)), (0.865, (0, 0, 0, 1))])
    core = ramp(n, l, ax, [(0.035, (1, 1, 1, 1)), (0.075, (0, 0, 0, 1))])
    mxa = N(n, 'ShaderNodeMix', (-500, 100)); mxa.data_type = 'RGBA'
    l.new(pulp.outputs[0], mxa.inputs[0]); l.new(col.outputs[0], mxa.inputs[6]); l.new(pulpc.outputs[0], mxa.inputs[7])
    mxb = N(n, 'ShaderNodeMix', (-300, 100)); mxb.data_type = 'RGBA'
    l.new(core.outputs[0], mxb.inputs[0]); l.new(mxa.outputs[2], mxb.inputs[6]); mxb.inputs[7].default_value = (0.95, 0.92, 0.75, 1)
    l.new(mxb.outputs[2], b.inputs['Base Color'])
    nz = N(n, 'ShaderNodeTexNoise', (-1000, -1100)); sset(nz, Scale=900.0, Detail=2.0)
    l.new(tc.outputs['Object'], nz.inputs['Vector'])
    h = N(n, 'ShaderNodeMix', (-500, -500)); h.data_type = 'FLOAT'
    l.new(pulp.outputs[0], h.inputs[0]); l.new(nz.outputs[0], h.inputs[2]); l.new(streak, h.inputs[3])
    bp = N(n, 'ShaderNodeBump', (-300, -500)); sset(bp, Strength=0.6, Distance=0.0007)
    l.new(h.outputs[0], bp.inputs['Height']); l.new(bp.outputs[0], b.inputs['Normal'])
    l.new(math_node(n, l, 'MULTIPLY_ADD', pulp.outputs[0], -0.28, 0.36), b.inputs['Roughness'])
    l.new(math_node(n, l, 'MULTIPLY_ADD', pulp.outputs[0], 0.40, 0.15), b.inputs['Subsurface Weight'])
    l.new(pulp.outputs[0], b.inputs['Coat Weight'])
    sset(b, Subsurface_Radius=(1.0, 0.7, 0.15), Subsurface_Scale=0.008, Coat_Roughness=0.04)
    return m


# ----------------------------------------------------------------- meshes
def grape_mesh(name='grape', half=False, seed=1):
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=32, v_segments=20, radius=R_GRAPE)
    off = Vector((seed * 3.1, seed * 1.7, 0))
    for v in bm.verts:
        v.co.z *= 1.16
        v.co *= 1 + 0.035 * noise.noise(v.co * 120 + off)
    if half:
        geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
        res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=(1, 0, 0), clear_outer=True)
        edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
        fill = bmesh.ops.edgeloop_fill(bm, edges=edges, mat_nr=1)
        # inset once so the flesh face shades cleanly
        bmesh.ops.inset_region(bm, faces=fill['faces'], thickness=0.0008, depth=0.0)
        for f in bm.faces:
            if abs(f.normal.x) > 0.95 and abs(f.calc_center_median().x) < 1e-5:
                f.material_index = 1; f.smooth = False
    bm.normal_update()
    me = bpy.data.meshes.new(name)
    bm.to_mesh(me); bm.free()
    for p in me.polygons:
        p.use_smooth = p.material_index == 0
    return me


class Props:
    def __init__(self, c=None):
        self.c = c or coll('COL_Props')
        self.skin = mat_grape_skin(); self.flesh = mat_grape_flesh(); self.stem = mat_stem()
        self.petal = mat_petal(); self.root_m = mat_root(); self.lemon_m = mat_lemon()
        self.green = mat_simple('MAT_Calyx', (0.05, 0.14, 0.03), 0.5, sss=0.2)
        self.stamen = mat_simple('MAT_Stamen', (0.05, 0.08, 0.45), 0.5)
        self.me_grape = [grape_mesh('grape_%d' % i, seed=i) for i in range(3)]
        for me in self.me_grape:
            me.materials.append(self.skin)
        self.me_half = grape_mesh('grape_half', half=True, seed=7)
        self.me_half.materials.append(self.skin); self.me_half.materials.append(self.flesh)
        self._flower = None; self._wedge = None; self._root = None
        self.count = 0

    def _obj(self, name, me, parent=None):
        self.count += 1
        o = bpy.data.objects.new('%s_%03d' % (name, self.count), me)
        if parent is not None:
            o.parent = parent
        return link(o, self.c)

    # grapes -----------------------------------------------------------------
    def grape(self, loc=(0, 0, 0), scale=1.0, rot=None, rnd=None, parent=None):
        rnd = rnd or random
        o = self._obj('GRAPE', self.me_grape[self.count % 3], parent)
        o.location = loc; o.scale = (scale,) * 3
        o.rotation_euler = rot or (rnd.uniform(0, 6.28), rnd.uniform(0, 6.28), rnd.uniform(0, 6.28))
        return o

    def grape_half(self, loc=(0, 0, 0), scale=1.0, rot=(0, 0, 0), parent=None):
        o = self._obj('GRAPEHALF', self.me_half, parent)
        o.location = loc; o.scale = (scale,) * 3; o.rotation_euler = rot
        return o

    def bunch(self, loc=(0, 0, 0), n=26, seed=5, rot=(0, 0, 0)):
        rnd = random.Random(seed)
        root = empty('BUNCH_%d' % seed, loc, c=self.c); root.rotation_euler = rot
        placed = []
        k = 0
        while len(placed) < n and k < 4000:
            k += 1
            t = rnd.random()                       # 0 top .. 1 tip (bunch lies along -Y)
            rad = 0.030 * (1 - t) ** 0.7 + 0.004
            a = rnd.uniform(0, 6.283)
            p = Vector((rad * math.cos(a) * rnd.uniform(0.5, 1), -t * 0.085, rad * abs(math.sin(a)) * rnd.uniform(0.3, 1)))
            s = rnd.uniform(0.82, 1.08)
            if all((p - q).length > (s + sq) * R_GRAPE * 0.96 for q, sq in placed):
                placed.append((p, s))
        for p, s in placed:
            p.z += R_GRAPE * s * 1.0
            self.grape(p, s, rnd=rnd, parent=root)
        # main stalk
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=10, radius1=0.0022, radius2=0.0014, depth=0.05)
        st = obj_from_bm('BUNCH_stalk_%d' % seed, bm, self.c, parent=root)
        st.rotation_euler = (math.radians(70), 0, 0.3); st.location = (0, 0.016, 0.030)
        st.data.materials.append(self.stem)
        return root

    # chicory ----------------------------------------------------------------
    def _flower_meshes(self):
        if self._flower:
            return self._flower
        bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
        ln, nseg = 0.0175, 6
        rows = []
        for i in range(nseg + 1):
            t = i / nseg
            w = 0.0009 + 0.0017 * smooth(t * 1.6)
            y = 0.0015 + ln * t
            z = 0.0035 * t * t
            rows.append([bm.verts.new((-w, y, z + 0.0003)), bm.verts.new((0, y, z)), bm.verts.new((w, y, z + 0.0003))])
        for i in range(nseg):
            for j in range(2):
                f = bm.faces.new((rows[i][j], rows[i][j + 1], rows[i + 1][j + 1], rows[i + 1][j]))
                for lp in f.loops:
                    lp[uv].uv = (lp.vert.co.x / 0.004 + 0.5, lp.vert.co.y / ln)
        # squared tip with five small teeth
        w = 0.0026; y0 = 0.0015 + ln; z0 = 0.0035
        tip = [bm.verts.new((-w + 2 * w * k / 10, y0 + (0.0011 if k % 2 else 0.0), z0 + 0.0003)) for k in range(11)]
        base = rows[-1]
        bm.faces.new([base[0], base[1], base[2]] + tip[::-1][0:1] + tip[::-1][1:])
        bm.normal_update()
        petal = bpy.data.meshes.new('chicory_petal'); bm.to_mesh(petal); bm.free()
        petal.materials.append(self.petal)
        for p in petal.polygons:
            p.use_smooth = True
        self._flower = petal
        return petal

    def flower(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, seed=1, stem=True, parent=None):
        rnd = random.Random(seed)
        root = empty('CHICORY_%d' % seed, loc, parent, self.c); root.rotation_euler = rot; root.scale = (scale,) * 3
        pm = self._flower_meshes()
        npet = 16
        for i in range(npet):
            o = self._obj('PETAL', pm, root)
            o.rotation_euler = (math.radians(rnd.uniform(-6, 14) + (8 if i % 2 else 0)), 0,
                                2 * math.pi * i / npet + rnd.uniform(-0.06, 0.06))
            s = rnd.uniform(0.9, 1.08) * (0.93 if i % 2 else 1.0)
            o.scale = (1, s, 1)
        # centre: stamens + calyx
        bm = bmesh.new()
        for i in range(11):
            a = 2 * math.pi * i / 11; rr = 0.0012 + 0.0006 * (i % 2)
            m = Matrix.Translation((rr * math.cos(a), rr * math.sin(a), 0.0035)) @ Matrix.Rotation(0.25, 4, (math.sin(a), -math.cos(a), 0))
            bmesh.ops.create_cone(bm, cap_ends=True, segments=6, radius1=0.00035, radius2=0.00022, depth=0.006, matrix=m)
        st = obj_from_bm('CHICORY_stamen_%d' % seed, bm, self.c, parent=root); st.data.materials.append(self.stamen)
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, segments=12, radius1=0.0016, radius2=0.0034, depth=0.007,
                              matrix=Matrix.Translation((0, 0, -0.0030)))
        if stem:
            bmesh.ops.create_cone(bm, cap_ends=True, segments=8, radius1=0.0009, radius2=0.0012, depth=0.035,
                                  matrix=Matrix.Translation((0, 0, -0.0235)))
        cx = obj_from_bm('CHICORY_calyx_%d' % seed, bm, self.c, parent=root); cx.data.materials.append(self.green)
        return root

    def root(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None):
        if self._root is None:
            bm = bmesh.new()
            L = 0.115
            pts = [(0.0, 0.004)]
            for i in range(0, 25):
                t = i / 24
                r = 0.0125 * (1 - t) ** 0.8 * (0.55 + 0.45 * smooth(t * 8)) + 0.0012
                pts.append((r, -L * t))
            pts.append((0.0, -L - 0.004))
            lathe_strip(bm, pts[::-1], 24)
            for v in bm.verts:
                t = -v.co.z / L
                v.co.x += 0.018 * t * t + 0.002 * math.sin(t * 9)
                v.co.y += 0.004 * math.sin(t * 5)
                v.co += Vector((v.co.x, v.co.y, 0)).normalized() * 0.0009 * noise.noise(v.co * 90)
            bm.normal_update()
            me = bpy.data.meshes.new('chicory_root'); bm.to_mesh(me); bm.free()
            for p in me.polygons:
                p.use_smooth = True
            me.materials.append(self.root_m)
            self._root = me
        o = self._obj('ROOT', self._root, parent)
        o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3
        return o

    # lemon ------------------------------------------------------------------
    def wedge(self, loc=(0, 0, 0), rot=(0, 0, 0), scale=1.0, parent=None):
        if self._wedge is None:
            bm = bmesh.new()
            bmesh.ops.create_uvsphere(bm, u_segments=48, v_segments=24, radius=R_LEMON)
            for v in bm.verts:
                v.co.z *= 1.18
            al = math.radians(32)
            norms = [Vector((math.cos(al), -math.sin(al), 0)), Vector((-math.cos(al), -math.sin(al), 0))]
            for no in norms:
                geom = bm.verts[:] + bm.edges[:] + bm.faces[:]
                res = bmesh.ops.bisect_plane(bm, geom=geom, plane_co=(0, 0, 0), plane_no=no, clear_outer=True)
                edges = [e for e in res['geom_cut'] if isinstance(e, bmesh.types.BMEdge)]
                bmesh.ops.edgeloop_fill(bm, edges=edges)
            bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4])
            bm.normal_update()
            me = bpy.data.meshes.new('lemon_wedge'); bm.to_mesh(me); bm.free()
            for p in me.polygons:
                p.use_smooth = all(abs(p.normal.dot(no)) < 0.99 for no in norms)
            me.materials.append(self.lemon_m)
            self._wedge = me
        o = self._obj('LEMON', self._wedge, parent)
        o.location = loc; o.rotation_euler = rot; o.scale = (scale,) * 3
        return o
