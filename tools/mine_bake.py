# continues mine_build.py: sky light and lamp light into the floor picture and the corners of everything else, then export
AX = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; R_ = MM.ROOM; GX, GZ = int(R_[1] - R_[0]) + 1, int(R_[3] - R_[2]) + 1; bm = bmesh.new()
for iz in range(GZ):
    for ix in range(GX):
        for n in AX: c = Vector(B((R_[0] + .2 + ix, 1.1, R_[2] + .2 + iz))); n_ = Vector(B(n)); u = n_.orthogonal().normalized() * .004; v = n_.cross(u); c = c + n_ * .012; bm.faces.new([bm.verts.new(c + q) for q in (-u - v, u - v, u + v, -u + v)])
me = bpy.data.meshes.new('probe'); bm.to_mesh(me); bm.free(); link('probe', me, 'probe')
W_ = bpy.data.worlds.new('w'); sc.world = W_; W_.use_nodes = True; bg = next(n for n in W_.node_tree.nodes if n.type == 'BACKGROUND'); bg.inputs[0].default_value = (1, 1, 1, 1)
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.max_bounces = 4; cy.diffuse_bounces = 3; cy.sample_clamp_indirect = 5; cy.use_adaptive_sampling = False; LL = []
for x, z, a in MM.MASTS:
    for i in (-1, 0, 1):
        l = bpy.data.lights.new('s', 'SPOT'); l.energy = 5200; l.spot_size = 2.1; l.spot_blend = .8; l.shadow_soft_size = .2; o = bpy.data.objects.new('s', l); sc.collection.objects.link(o); t = math.radians(a); fx, fz = -math.sin(t), -math.cos(t); o.location = B((x + fx * .5 + math.cos(t) * i * .62, 7.3, z + fz * .5 - math.sin(t) * i * .62)); d_ = Vector(B((fx * .85 + math.cos(t) * i * .55, -.5, fz * .85 - math.sin(t) * i * .55))); o.rotation_euler = d_.to_track_quat('-Z', 'Y').to_euler(); LL.append(o)
fl = ob['floor']; IW, IH = 1280, 720; im = bpy.data.images.new('lm', IW, IH, float_buffer=True); im.colorspace_settings.name = 'Non-Color'; T = M['floor'].node_tree; t = T.nodes.new('ShaderNodeTexImage'); t.image = im; T.nodes.active = t; fl.data.uv_layers.active = fl.data.uv_layers['Light']
SKIP = ('floor', 'veg', 'lamp', 'wheel', 'water'); vobs = {n: o for n, o in ob.items() if n not in SKIP}
for n, o in vobs.items(): a = o.data.color_attributes.new('Bake', 'FLOAT_COLOR', 'CORNER'); o.data.color_attributes.active_color = a
ob['veg'].hide_render = True; ob['load'].hide_render = False; raw = {}; vraw = {}
def select(L): bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in L]; bpy.context.view_layer.objects.active = L[0]
for p in ('day', 'lamp'):
    bg.inputs[1].default_value = 1. if p == 'day' else 0.; b = M['lamp'].node_tree.nodes['Principled BSDF']; b.inputs['Emission Color'].default_value = (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = 0 if p == 'day' else 26
    for o in LL: o.hide_render = p == 'day'
    for n in ('h_rock', 'h_sand', 'h_wash'): ob[n].hide_render = True   # heaps grow and shrink: they must not leave a baked shadow on the ground
    cy.samples = SPP * 2; select([fl]); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=4, use_clear=True); a = np.zeros(IW * IH * 4, np.float32); im.pixels.foreach_get(a); raw[p] = a.reshape(IH, IW, 4)[..., :3].mean(-1); log(p, 'floor', np.percentile(raw[p][raw[p] > 0], [5, 50, 95]).round(3)); cy.samples = SPP * 2
    for n, o in vobs.items():
        for q in ob.values(): q.hide_render = q in (ob['veg'], ob['probe'])   # probes never cast shadows
        o.hide_render = False; select([o]); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target='VERTEX_COLORS'); c = np.zeros(len(o.data.loops) * 4, np.float32); o.data.color_attributes['Bake'].data.foreach_get('color', c); vraw[p, n] = c.reshape(-1, 4)[:, :3].mean(1)
    log(p, 'vertices')
import cv2
from pyoidn.denoise import denoise
scale = {'day': 1.0, 'lamp': float(np.percentile(raw['lamp'], 97))}; log('scale', scale); enc = lambda x, p: np.sqrt(np.clip(x / scale[p], 0, 1)); ch = []
for p in ('day', 'lamp'): g_ = np.asarray(denoise(np.ascontiguousarray(np.repeat(np.minimum(raw[p], scale[p] * 1.4)[..., None], 3, -1), np.float32), filter_type='RTLightmap')).mean(-1); ch.append(enc(g_, p)[::-1])
# third channel: how light or dark the ground is: tyre tracks, damp near the washer, white dust at the heaps. 0.5 = plain
S_ = IW / (FX1 - FX0); mk = np.full((IH, IW), .5, np.float32); yy, xx = np.mgrid[0:IH, 0:IW]; X_, Z_ = xx / S_ + FX0, yy / S_ + FZ0; rs = np.random.RandomState(3)
blob = lambda x, z, rx, rz, v: v * np.exp(-(((X_ - x) / rx) ** 2 + ((Z_ - z) / rz) ** 2) ** 1.5); n1 = MM.fbm(np.c_[X_.ravel() * .35, Z_.ravel() * .35], 70).reshape(IH, IW) - .5; n2 = MM.fbm(np.c_[X_.ravel() * 1.7, Z_.ravel() * 1.7], 80).reshape(IH, IW) - .5
mk += n1 * .28 + n2 * .12; mk += blob(4.2, 5.6, 3.2, 2.6, .30) + blob(15.3, -2.9, 3.8, 3.2, .26) + blob(9, -6.9, 5, 2.4, .1) - blob(11.4, 5.6, 4.6, 1.7, .30) - blob(14.6, 4.4, 1.6, 2.4, .22) - blob(-14.6, 7, 1.6, .9, .16)
def track(P, w=.30, g=1.0, v=.13):
    lay = np.zeros((IH, IW), np.float32); P = np.array(P, float); q = []
    for i in range(len(P) - 1):
        p0, p1, p2, p3 = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]; q += [.5 * (2 * p1 + (p2 - p0) * s + (2 * p0 - 5 * p1 + 4 * p2 - p3) * s * s + (3 * p1 - p0 - 3 * p2 + p3) * s ** 3) for s in np.linspace(0, 1, 60)]
    q = np.array(q); d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1)[:, None] + 1e-9; nn = np.c_[-d[:, 1], d[:, 0]]
    for s in (-1, 1): e = ((q + nn * s * g - (FX0, FZ0)) * S_ * 8).astype(int); cv2.polylines(lay, [e.reshape(-1, 1, 2)], False, 1., max(1, int(w * S_)), cv2.LINE_AA, 3)
    return cv2.GaussianBlur(lay, (0, 0), 1.1) * v * (.6 + 1.2 * np.clip(n2 + .4, 0, 1))
for P in (([37, 5], [24, 5], [15, 1.2], [4, .2], [-5, .6], [-14, .8]), ([37, 5.6], [22, 6.2], [14, .2], [5, -1.4], [-6, .1], [-15, 1.1]), ([30, 4.4], [18, 2.0], [12, -.6], [13, -3.5]), ([24, 7], [19, 9.6], [12, 10.4], [4, 9.9]), ([20, 5], [8, 1.2], [2, 2.6], [1.2, 7], [2.8, 10.4])): mk -= track(P)
mk = np.clip(mk, 0, 1); ch.append(mk); Image.fromarray((np.stack(ch, -1) * 255 + .5).astype(np.uint8)).save(OUT + 'mlight.png'); log('floor light packed')
for n, o in vobs.items():
    me = o.data; L = len(me.loops); vi = np.zeros(L, int); me.loops.foreach_get('vertex_index', vi); nr = np.zeros(L * 3, np.float32); me.corner_normals.foreach_get('vector', nr); nr = (nr.reshape(-1, 3) * 6).round().astype(int); _, g_ = np.unique(np.c_[vi, nr], axis=0, return_inverse=True); g_ = g_.ravel(); c = np.ones((L, 4), np.float32); c[:, 2] = 0
    for i, p in enumerate(('day', 'lamp')): s_ = np.bincount(g_, enc(vraw[p, n], p)) / np.bincount(g_); c[:, i] = s_[g_]
    c[:, 0] = np.maximum(c[:, 0], .42)   # feet of posts stand inside the ground: never black
    if n == 'pit':
        c[:, 2] = Wt[vi]; far = np.hypot(V[vi][:, 0], V[vi][:, 2]) > 48; c[far, 0] = np.maximum(c[far, 0], .9)
    me.color_attributes['Bake'].data.foreach_set('color', c.ravel())
for n in ('wheel', 'water', 'lamp', 'veg'):
    me = ob[n].data; a = me.color_attributes.new('Bake', 'FLOAT_COLOR', 'CORNER'); me.color_attributes.active_color = a; c = np.ones((len(me.loops), 4), np.float32); c[:] = (.72, .4, 0, 1)
    if n == 'veg': vi = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', vi); c[:, 0] = np.where(vi % 4 < 2, .55, .95); c[:, 1] = .05
    a.data.foreach_set('color', c.ravel())
for m in bpy.data.materials: m.node_tree.nodes.clear() if m.node_tree else None
for o in LL: bpy.data.objects.remove(o)
for o in ob.values(): o.hide_render = False
ob['wheel'].location = (0, 0, 0); pr = ob.pop('probe'); probe = np.stack([enc(vraw[p, 'probe'].reshape(-1, 4).mean(1), p) for p in ('day', 'lamp')] + [np.zeros(GX * GZ * 6)], -1); P64 = base64.b64encode((probe * 255 + .5).astype(np.uint8).tobytes()).decode()
select(list(ob.values())); bpy.ops.export_scene.gltf(filepath=OUT + 'mine.glb', use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_normals=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='NONE')
log('exported', os.path.getsize(OUT + 'mine.glb'), {n: sum(len(p.vertices) - 2 for p in o.data.polygons) for n, o in ob.items()})
# where a camera must not go: 25 cm cells in 10 layers of 50 cm, 1 = something solid is there
VX, VZ, VQ, NY = -17, -13, .25, 12; NX, NZ = int((19.5 - VX) / VQ), int((15 - VZ) / VQ); dg = bpy.context.evaluated_depsgraph_get(); from mathutils.bvhtree import BVHTree as BT; vox = np.zeros(NX * NZ * NY, bool)
for n in ('V', 'truck', 'jeep', 'props', 'pit', 'exc_base', 'exc_house', 'exc_boom', 'exc_stick', 'h_sand', 'h_wash', 'h_rock'):
    o = ob[n]; mw = o.matrix_world; tr = BT.FromPolygons([mw @ v.co for v in o.data.vertices], [list(p.vertices) for p in o.data.polygons])
    for iy in range(NY):
        for iz in range(NZ):
            for ix in range(NX):
                q = (iy * NZ + iz) * NX + ix
                if not vox[q]: h = tr.find_nearest(Vector(B((VX + (ix + .5) * VQ, .25 + iy * .5, VZ + (iz + .5) * VQ))), .27); vox[q] = h[0] is not None
for iz in range(NZ):
    for ix in range(NX):
        g_ = ground(VX + (ix + .5) * VQ, VZ + (iz + .5) * VQ); vox[[(iy * NZ + iz) * NX + ix for iy in range(NY) if .25 + iy * .5 < g_]] = True
log('voxels', vox.mean()); VOX = base64.b64encode(np.packbits(vox).tobytes()).decode()
r3 = lambda v: [round(float(q), 3) for q in v]
json.dump({'colliders': [r3(c) for c in k.col], 'room': MM.ROOM, 'scale': scale, 'floor': [FX0, FX1, FZ0, FZ1], 'wall': wall, 'wheels': MM.WHEELS, 'trucks': MM.TRUCKS, 'jeep': MM.JEEP, 'exc': MM.EXC, 'spiral': MM.MOVE['spiral_rot'], 'cons': MM.CONS, 'vox': {'x0': VX, 'z0': VZ, 'q': VQ, 'nx': NX, 'nz': NZ, 'ny': NY, 'data': VOX}, 'probe': {'nx': GX, 'nz': GZ, 'x0': R_[0] + .2, 'z0': R_[2] + .2, 'step': 1, 'data': P64}}, open(OUT + 'mine.json', 'w'))
