# continues lab_build.py : three independent light channels (sky / ceiling lamps / equipment glow), then export
pal_objs = ['V', 'door', 'props', 'gfx']; vobs = [ob[n] for n in pal_objs]
for n in ('glass', 'doorglass'): ob[n].hide_render = True
# ambient-cube probes for the moving character : 0.5 m grid, 6 tiny quads each, 1.1 m above the floor
import bmesh
AX = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; GX, GZ = 28, 18; pb = bmesh.new()
for iz in range(GZ):
    for ix_ in range(GX):
        for n in AX:
            c = Vector(LM.B((-6.75 + ix_ * .5, 1.1, -4.25 + iz * .5))); n_ = Vector(LM.B(n)); u = n_.orthogonal().normalized() * .004; v = n_.cross(u); c = c + n_ * .012; pb.faces.new([pb.verts.new(c + q_) for q_ in (-u - v, u - v, u + v, -u + v)])
me = bpy.data.meshes.new('probe'); pb.to_mesh(me); pb.free(); ob['probe'] = bpy.data.objects.new('probe', me); sc.collection.objects.link(ob['probe']); me.materials.append(M['panels'].copy()); assert (Vector(me.polygons[2].normal) - Vector(LM.B((0, 1, 0)))).length < .01
pal_objs.append('probe'); vobs.append(ob['probe'])
W_ = bpy.data.worlds.new('w'); sc.world = W_; W_.use_nodes = True; wt = W_.node_tree; bg = next(n for n in wt.nodes if n.type == 'BACKGROUND'); tcn = wt.nodes.new('ShaderNodeTexCoord'); sx = wt.nodes.new('ShaderNodeSeparateXYZ'); mr = wt.nodes.new('ShaderNodeMapRange'); mr.inputs[1].default_value = -.05; mr.inputs[2].default_value = .1; mr.inputs[3].default_value = .22; mr.inputs[4].default_value = 1
wt.links.new(tcn.outputs['Generated'], sx.inputs[0]); wt.links.new(sx.outputs[2], mr.inputs[0]); wt.links.new(mr.outputs[0], bg.inputs[0])
sc.render.engine = 'CYCLES'; cy = sc.cycles; cy.device = 'CPU'; cy.max_bounces = 6; cy.diffuse_bounces = 5; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False; cy.use_adaptive_sampling = False
portals = []
for wx, ww in [(-5.9, 1.5), (-2.9, 2.3), (-.1, 2.3), (2.7, 2.3), (5.5, 1.5)]:
    l = bpy.data.lights.new('p', 'AREA'); l.shape = 'RECTANGLE'; l.size = ww; l.size_y = 1.57; l.cycles.is_portal = True; o = bpy.data.objects.new('p', l); sc.collection.objects.link(o); o.location = LM.B((wx, 1.835, -4.64)); d = Vector(LM.B((0, 0, 1))) - Vector(LM.B((0, 0, 0))); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler(); portals.append(o)
EM = {'day': {}, 'lamp': {'panels': 1.}, 'glow': {'hoodlamp': 1., 'glow': .9, 'screens': .35}}
def emit(p):
    bg.inputs[1].default_value = 1. if p == 'day' else 0.
    for n in ('panels', 'hoodlamp', 'glow', 'screens'):
        b = M[n].node_tree.nodes['Principled BSDF']; e = EM[p].get(n, 0); b.inputs['Emission Color'].default_value = (1, .62, .3, 1) if n == 'glow' else (1, 1, 1, 1); b.inputs['Emission Strength'].default_value = e * 8
    for o in portals: o.hide_render = p != 'day'
def select(os_):
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in os_]; bpy.context.view_layer.objects.active = os_[0]
big.data.uv_layers.active = big.data.uv_layers['Light']
img = bpy.data.images.new('lm', RES, RES, float_buffer=True, alpha=True); img.colorspace_settings.name = 'Non-Color'
for m in big.data.materials: t = m.node_tree.nodes.new('ShaderNodeTexImage'); t.image = img; m.node_tree.nodes.active = t
for o in vobs:
    a = o.data.color_attributes.new('Bake', 'FLOAT_COLOR', 'CORNER'); o.data.color_attributes.active_color = a
if BAKE:
    raw = {}; vraw = {}
    for p in ('day', 'lamp', 'glow'):
        emit(p); cy.samples = SPP; select([big]); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=0, use_clear=True); a = np.zeros(RES * RES * 4, np.float32); img.pixels.foreach_get(a); raw[p] = a.reshape(RES, RES, 4).copy(); log(p, 'lightmap', np.percentile(raw[p][raw[p][..., 3] > .5][:, :3], [5, 50, 95, 99.9]).round(3))
        cy.samples = SPP * 3
        for o, n in zip(vobs, pal_objs):
            select([o]); bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, target='VERTEX_COLORS'); c = np.zeros(len(o.data.loops) * 4, np.float32); o.data.color_attributes['Bake'].data.foreach_get('color', c); vraw[f'{p}_{n}'] = c.reshape(-1, 4)[:, :3].mean(1)
        log(p, 'vertices')
    np.savez(OUT + 'bake_raw.npz', **raw, **{'v_' + k_: v for k_, v in vraw.items()})
else:
    z = np.load(OUT + 'bake_raw.npz'); raw = {p: z[p] for p in ('day', 'lamp', 'glow')}; vraw = {k_[2:]: z[k_] for k_ in z.files if k_[:2] == 'v_'}
# ---------- normalise, denoise per island colour, fill gutters, pack
import cv2
scale = {p: float(np.percentile(raw[p][raw[p][..., 3] > .5][:, 1], 99.7)) for p in raw}; log('scale', scale); enc = lambda x, p: np.sqrt(np.clip(x / scale[p], 0, 1)); ch = []
mask = raw['day'][..., 3] > .5; cnt, isl = cv2.connectedComponents(mask.astype(np.uint8), connectivity=4); log('islands', cnt)
from scipy import ndimage
idx = ndimage.distance_transform_edt(~mask, return_distances=False, return_indices=True)
def guided(x, r=3, it=2):   # blur that never crosses island borders and keeps contact shadows
    x = x.astype(np.float32); m = mask.astype(np.float32)
    for _ in range(it):
        num = np.zeros_like(x); den = np.zeros_like(x)
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                q = np.roll(x, (dy, dx), (0, 1)); s = (np.roll(isl, (dy, dx), (0, 1)) == isl) * m; w = s * np.exp(-(dx * dx + dy * dy) / (r * 1.2)) * np.exp(-((q - x) / .045) ** 2); num += q * w; den += w
        x = np.where(den > 0, num / np.maximum(den, 1e-6), x)
    return x
from pyoidn.denoise import denoise
def oidn(a):   # a: H x W x 3 float32 -> denoised (lightmap filter)
    return np.asarray(denoise(np.ascontiguousarray(a, np.float32), filter_type='RTLightmap'))
for p in ('day', 'lamp', 'glow'):
    g_ = raw[p][..., :3].mean(-1); g_ = g_[idx[0], idx[1]]; raw[p][..., :3] = oidn(np.repeat(np.minimum(g_, scale[p] * 1.5)[..., None], 3, -1))
    x = enc(raw[p][..., :3].mean(-1), p); x = guided(x, 2, 1); ch.append(x[idx[0], idx[1]])
lm = np.stack(ch, -1)[::-1]; Image.fromarray((lm * 255 + .5).astype(np.uint8)).save(OUT + 'light.png'); log('lightmap packed')
for o, n in zip(vobs, pal_objs):
    me = o.data; L = len(me.loops); vi = np.zeros(L, int); me.loops.foreach_get('vertex_index', vi); nr = np.zeros(L * 3, np.float32); me.corner_normals.foreach_get('vector', nr); nr = (nr.reshape(-1, 3) * 6).round().astype(int); _, g_ = np.unique(np.c_[vi, nr], axis=0, return_inverse=True); g_ = g_.ravel(); c = np.ones((L, 4), np.float32)
    for i, p in enumerate(('day', 'lamp', 'glow')): s_ = np.bincount(g_, enc(vraw[f'{p}_{n}'], p)) / np.bincount(g_); c[:, i] = s_[g_]
    me.color_attributes['Bake'].data.foreach_set('color', c.ravel())
# ---------- export geometry only; the web page builds its own materials by mesh name
big.data.uv_layers.active = big.data.uv_layers[0]
for m in bpy.data.materials: m.node_tree.nodes.clear() if m.node_tree else None
for o in portals: bpy.data.objects.remove(o)
for o in ob.values(): o.hide_render = False
ob.pop('probe'); probe = np.stack([enc(vraw[f'{p}_probe'].reshape(-1, 4).mean(1), p) for p in ('day', 'lamp', 'glow')], -1); import base64; probe64 = base64.b64encode((probe * 255 + .5).astype(np.uint8).tobytes()).decode()
select(list(ob.values())); bpy.ops.export_scene.gltf(filepath=OUT + 'lab.glb', use_selection=True, export_yup=True, export_apply=False, export_animations=False, export_normals=True, export_tangents=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_image_format='NONE')
log('exported', os.path.getsize(OUT + 'lab.glb'), {n: (len(o.data.vertices), sum(len(p.vertices) - 2 for p in o.data.polygons)) for n, o in ob.items()})
json.dump({'colliders': k.col, 'room': [-7, 7, -4.5, 4.5], 'scale': scale, 'probe': {'nx': GX, 'nz': GZ, 'x0': -6.75, 'z0': -4.25, 'step': .5, 'data': probe64}}, open(OUT + 'lab.json', 'w'))
