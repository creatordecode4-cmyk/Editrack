"""blender (bpy module) : build the lab, import props, unwrap, bake light, export.  usage: python lab_build.py <src> <outdir> [spp] [res]"""
import sys, os, json, math, time; sys.path.insert(0, os.path.dirname(__file__))
import bpy, numpy as np
from mathutils import Matrix, Vector
from PIL import Image
import lab_model as LM, lab_gfx
SRC, OUT = sys.argv[1], sys.argv[2] + '/'; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 16; RES = int(sys.argv[4]) if len(sys.argv) > 4 else 1024; BAKE = SPP > 0
os.makedirs(OUT, exist_ok=True); t0 = time.time(); log = lambda *a: print(f'[{time.time()-t0:.0f}s]', *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; lab_gfx.make(OUT, LM.PAL, LM.GF); k = LM.build(); log('modelled')
def mat(n, img=None, orm=None, col=(1, 1, 1), emit=0, rough=.5, metal=0, nearest=False, hide=False, nor=None):
    m = bpy.data.materials.new(n); m.use_nodes = True; T = m.node_tree; b = T.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = rough; b.inputs['Metallic'].default_value = metal; b.inputs['Base Color'].default_value = (*col, 1)
    def tx(f, cs):
        t = T.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f, check_existing=True); t.image.colorspace_settings.name = cs; t.interpolation = 'Closest' if nearest else 'Linear'; return t
    if img: T.links.new(tx(img, 'sRGB').outputs[0], b.inputs['Base Color'])
    if emit: b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    return m
M = {'pal': mat('pal', OUT + 'pal.png', nearest=True), 'gfx': mat('gfx', OUT + 'gfx.png'), 'floor': mat('floor', OUT + 'floor.png'), 'ceil': mat('ceil', OUT + 'ceil.png'), 'wall': mat('wall', col=(.80, .81, .79)), 'panels': mat('panels'), 'hoodlamp': mat('hoodlamp'), 'glow': mat('glow'), 'screens': mat('screens'), 'glass': mat('glass'), 'doorglass': mat('doorglass')}
L2M = {'L': 'pal', 'V': 'pal', 'door': 'pal'}; ob = {}
# ---------- props (Poly Haven, CC0) into one texture atlas
PH = SRC + '/ph/'; CELL = 409; GRID = 5; atl = {q: Image.new('RGB', (CELL * GRID, CELL * GRID), c) for q, c in (('d', (128, 128, 128)), ('n', (128, 128, 255)), ('r', (255, 160, 0)))}; cell = {}; props = []; lib = {}
def imgof(sock):
    while sock.links:
        nd = sock.links[0].from_node
        if nd.type == 'TEX_IMAGE': return nd.image
        s_ = [i for i in nd.inputs if i.links]
        if not s_: return None
        sock = s_[0]
def load(n, tris, only=None):
    if (n, only) in lib: return lib[n, only]
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{PH}{n}/{n}.gltf'); new = [o for o in bpy.data.objects if o not in before]; ms = [o for o in new if o.type == 'MESH' and (not only or any(q in o.name for q in only))]; me_ = []
    for o in ms:
        d = o.data; d = d.copy(); d.transform(o.matrix_world); uv = d.uv_layers[0]
        ids = []; pu = np.zeros(len(d.polygons), int); d.polygons.foreach_get('material_index', pu); pu = set(pu)
        for i, sl in enumerate(o.material_slots):
            m = sl.material; b = next(x for x in m.node_tree.nodes if x.type == 'BSDF_PRINCIPLED'); di = imgof(b.inputs['Base Color']); kk = os.path.basename(di.filepath) if di else m.name; ids.append(kk)
            if kk not in cell and i in pu:
                cell[kk] = len(cell); cx, cy = (cell[kk] % GRID) * CELL, (cell[kk] // GRID) * CELL
                for q, s_ in (('d', 'Base Color'), ('n', 'Normal'), ('r', 'Roughness')):
                    im = imgof(b.inputs[s_])
                    if im: atl[q].paste(Image.open(bpy.path.abspath(im.filepath)).convert('RGB').resize((CELL, CELL), Image.LANCZOS), (cx, cy))
        me = d; cid = [cell.get(q_, 0) for q_ in ids]; a = np.zeros(len(uv.data) * 2, np.float32); uv.data.foreach_get('uv', a); a = a.reshape(-1, 2); pi = np.zeros(len(me.polygons), int); me.polygons.foreach_get('material_index', pi); lt = np.zeros(len(me.polygons), int); me.polygons.foreach_get('loop_total', lt); c = np.array(cid)[np.repeat(pi, lt)]
        a = a - np.floor(a.min(0) + 1e-3) if (a.min() < -.01 or a.max() > 1.01) else a; a = np.clip(a, .003, .997) if a.max() <= 1.01 else a % 1; a[:, 0] = (c % GRID + a[:, 0]) / GRID; a[:, 1] = 1 - (c // GRID + 1 - a[:, 1]) / GRID; uv.data.foreach_set('uv', a.ravel().astype(np.float32)); uv.name = 'UVMap'
        for x in list(me.uv_layers)[1:]: me.uv_layers.remove(x)
        me_.append(me)
    for o in new: bpy.data.objects.remove(o)
    os_ = [];
    for me in me_: o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); os_.append(o)
    bpy.ops.object.select_all(action='DESELECT'); [o.select_set(True) for o in os_]; bpy.context.view_layer.objects.active = os_[0]
    if len(os_) > 1: bpy.ops.object.join()
    o = bpy.context.view_layer.objects.active; nt = sum(len(p.vertices) - 2 for p in o.data.polygons)
    if nt > tris: md = o.modifiers.new('d', 'DECIMATE'); md.ratio = tris / nt; bpy.ops.object.modifier_apply(modifier='d')
    co = np.zeros(len(o.data.vertices) * 3, np.float32); o.data.vertices.foreach_get('co', co); co = co.reshape(-1, 3); print(n, nt, '->', len(o.data.polygons), 'size', (co.max(0) - co.min(0)).round(2), 'min', co.min(0).round(2)); lib[n, only] = (o.data, co.min(0)); bpy.data.objects.remove(o); return lib[n, only]
def prop(n, x, y, z, rot=0, s=1, tris=5000, only=None, stand=True, tilt=0):
    me, mn = load(n, tris, only); d = me.copy(); d.transform(Matrix.Translation(LM.B((x, y - (mn[2] * s if stand else 0), z))) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Rotation(math.radians(tilt), 4, 'X') @ Matrix.Scale(s, 4)); o = bpy.data.objects.new('prop', d); sc.collection.objects.link(o); props.append(o)
bl = lambda *a: k.block(*a)
h = .905
prop('industrial_microscope', -1.55, h, -4.10, 180, 1, 7000); prop('office_notepads', -.72, h, -4.02, 25, 1, 700, ('yellow_pad',)); prop('stationery_supplies', -.40, h, -4.2, 0, 1, 2600, ('pencilcup', 'pen_red', 'pencil_new', 'pen_fancy'))
prop('potted_plant_04', 3.62, h, -4.12, 40, 1, 5000); prop('binder_notebook', -.98, .935 if 0 else h, -4.16, 100, 1, 2500, ('closed',)); prop('clipboard', 3.42, h, .18, 200, 1, 2200); prop('retro_multimeter', 3.62, h, -.42, 160, 1, 3500)
prop('circuit_board', 1.55, h, -.42, 30, 1, 3000); prop('plastic_bottle_gallon', 3.35, h, -4.2, 0, .8, 2200)
prop('metal_stool_01', -2.45, 0, 1.0, 20, 1, 3200); bl(-2.65, -2.25, .8, 1.2); prop('metal_stool_01', 3.28, 0, .98, 70, 1, 3200); bl(3.06, 3.50, .76, 1.20); prop('metal_stool_01', -.62, 0, -3.36, 110, 1, 3200); bl(-.84, -.40, -3.58, -3.14)
prop('steel_frame_shelves_03', -3.45, 0, 4.18, 180, 1, 6500); bl(-4.6, -2.2, 3.78, 4.5); prop('korean_fire_extinguisher_01', 6.72, 0, 4.2, 200, 1, 4000); bl(6.5, 7, 3.9, 4.5)
prop('security_camera_01', -4.42, 2.72, 4.36, 135, 1, 2500); prop('fire_alarm', 6.95, 1.35, 1.98, 90 + 180, 1, 1600); prop('medical_box', -3.4, 1.32, 4.16, 170, 1, 2000)
prop('cardboard_box_01', -6.6, 1.93, -2.2, 80, .8, 1500); k.at(1.95, 4.2); k.cyl((0, 0, 0), (0, .62, 0), .19, 'steel', 28); k.cyl((0, .62, 0), (0, .66, 0), .195, 'dgrey', 28); k.box(0, .02, -.2, .10, .02, .05, 'black', .004); k.at(0, 0); bl(1.7, 2.2, 3.95, 4.5)
prop('potted_plant_02', -5.0, 0, 4.0, 0, 1, 9000); bl(-5.3, -4.7, 3.7, 4.3)
for n, bm in k.bm.items():
    me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); me.materials.append(M[L2M.get(n, n)]); ob[n] = o
    if n in ('V', 'L', 'door'): me.set_sharp_from_angle(angle=math.radians(38)) if hasattr(me, 'set_sharp_from_angle') else None
log({n: len(o.data.polygons) for n, o in ob.items()})
for q, im in atl.items(): im.save(OUT + f'props_{q}.png')
M['props'] = mat('props', OUT + 'props_d.png')
bpy.ops.object.select_all(action='DESELECT')
for o in props: o.data.materials.clear(); o.data.materials.append(M['props']); o.select_set(True)
bpy.context.view_layer.objects.active = props[0]; bpy.ops.object.join(); ob['props'] = bpy.context.view_layer.objects.active; ob['props'].name = 'props'; log('props', len(ob['props'].data.polygons), 'cells', list(cell)); assert len(cell) <= GRID * GRID, 'atlas full'
# ---------- lightmapped shell: one object, one second uv set
def join(names, to):
    bpy.ops.object.select_all(action='DESELECT'); [ob[n].select_set(True) for n in names]; bpy.context.view_layer.objects.active = ob[names[0]]; bpy.ops.object.join(); o = bpy.context.view_layer.objects.active; o.name = to
    for n in names: ob.pop(n)
    ob[to] = o; return o
big = join(['L', 'floor', 'wall', 'ceil'], 'big'); uv2 = big.data.uv_layers.new(name='Light'); big.data.uv_layers.active = uv2
bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=.0016, area_weight=0, correct_aspect=False, scale_to_bounds=False); bpy.ops.object.mode_set(mode='OBJECT')
uv2 = big.data.uv_layers['Light']; a = np.zeros(len(uv2.data) * 2); uv2.data.foreach_get('uv', a); a = a.reshape(-1, 2); ar = 0
for p in big.data.polygons: q = a[list(p.loop_indices)]; ar += abs(np.sum(q[:, 0] * np.roll(q[:, 1], -1) - q[:, 1] * np.roll(q[:, 0], -1))) / 2
log('unwrapped', len(big.data.polygons), 'uv fill', round(ar, 3), a.min(), a.max(), 'density texel/m', round(RES * math.sqrt(ar / sum(p.area for p in big.data.polygons)), 1))
json.dump({'colliders': k.col, 'room': [-7, 7, -4.5, 4.5]}, open(OUT + 'lab.json', 'w'))
exec(open(os.path.join(os.path.dirname(__file__), 'lab_bake.py')).read())
