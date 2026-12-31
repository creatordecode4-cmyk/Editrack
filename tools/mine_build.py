"""blender (bpy module): build the mine, bake sky light and lamp light, export.  usage: python mine_build.py <folder with poly haven models in ph/ and cards.png> <outdir> [spp]"""
import sys, os, json, math, time, random, base64; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bpy, bmesh, numpy as np
from mathutils import Matrix, Vector
from PIL import Image, ImageDraw, ImageFont, ImageFilter
import lab_model as LM, mine_model as MM
from lab_model import B
SRC, OUT = sys.argv[1] + '/', sys.argv[2] + '/'; SPP = int(sys.argv[3]) if len(sys.argv) > 3 else 32; os.makedirs(OUT, exist_ok=True); t0 = time.time(); log = lambda *a: print(f'[{time.time()-t0:.0f}s]', *a, flush=True)
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; random.seed(5)
# ---------- palette and signs
assert len(LM.PAL) <= 64; p = Image.new('RGB', (32, 32), (128, 128, 128)); o = Image.new('RGB', (32, 32), (255, 128, 0))
for i, (c, r, m) in enumerate(LM.PAL.values()): x, y = i % 8 * 4, i // 8 * 4; p.paste(c, (x, y, x + 4, y + 4)); o.paste((255, int(r * 255), int(m * 255)), (x, y, x + 4, y + 4))
p.save(OUT + 'mpal.png'); o.save(OUT + 'mpal_orm.png'); F = '/usr/share/fonts/opentype/inter/'; fnt = lambda s, w='Bold': ImageFont.truetype(f'{F}Inter-{w}.otf', s)
W, H = 1024, 1024; g = Image.new('RGB', (W, H), (240, 240, 236)); d = ImageDraw.Draw(g)
def rect(n, x, y, w, h, bg): d.rectangle((x, y, x + w - 1, y + h - 1), fill=bg); LM.GF[n] = ((x + 1.5) / W, 1 - (y + h - 1.5) / H, (x + w - 1.5) / W, 1 - (y + 1.5) / H)
rect('site', 0, 0, 1024, 430, (24, 74, 62)); d.text((512, 88), 'SHANKARGARH SILICA KHAAN', font=fnt(62), fill='white', anchor='mm'); d.text((512, 166), 'Uttar Pradesh. Asli jagah, kalpanik layout', font=fnt(34, 'Medium'), fill=(190, 226, 212), anchor='mm'); d.rectangle((40, 220, 984, 224), fill=(120, 180, 160))
for i, (a, c) in enumerate((('Helmet zaroori', (246, 196, 60)), ('Speed 15 km/h', (255, 255, 255)), ('Khudai zone mein mat jao', (255, 170, 140)))): d.text((512, 268 + i * 52), a, font=fnt(38, 'SemiBold'), fill=c, anchor='mm')
rect('dig', 0, 440, 320, 80, (226, 158, 30)); d.text((160, 480), 'ICL 210', font=fnt(60), fill=(24, 24, 24), anchor='mm')
def panel(n, x, y, t, rows):
    rect(n, x, y, 330, 200, (12, 26, 30)); d.text((x + 16, y + 12), t, font=fnt(28), fill=(150, 230, 205))
    for i, (a, v) in enumerate(rows): Y = y + 62 + i * 44; d.text((x + 16, Y), a, font=fnt(22, 'Medium'), fill=(190, 205, 205)); d.rectangle((x + 150, Y + 4, x + 312, Y + 22), fill=(34, 54, 58)); d.rectangle((x + 150, Y + 4, x + 150 + int(162 * v), Y + 22), fill=(96, 200, 160) if v < .8 else (240, 180, 70))
panel('s_dig', 0, 530, 'EXCAVATOR', (('Diesel', .7), ('Hydraulic', .55), ('Load', .85))); panel('s_cr', 340, 530, 'CRUSHER', (('Motor', .62), ('Belt', .5), ('Feed', .4))); panel('s_wa', 680, 530, 'DHULAI', (('Paani', .8), ('Spiral', .45), ('Mitti', .3)))
rect('s_an', 720, 740, 220, 130, (12, 26, 30)); d.text((830, 772), 'SiO2', font=fnt(34), fill=(150, 230, 205), anchor='mm'); d.text((830, 826), '99.0 %', font=fnt(50), fill=(240, 244, 240), anchor='mm')
rect('lap', 0, 740, 480, 284, (236, 240, 240)); d.rectangle((0, 740, 480, 784), fill=(30, 84, 72)); d.text((14, 748), 'Maal bhejna: khaan se lab', font=fnt(25), fill='white')
for i, (a, c) in enumerate((('Khoda hua patthar', 200), ('Pisa hua', 150), ('Dhula hua silica', 96))): d.text((14, 804 + i * 62), a, font=fnt(22, 'Medium'), fill=(40, 50, 54)); d.rectangle((236, 806 + i * 62, 236 + c, 830 + i * 62), fill=(70, 150, 124))
rect('bal', 500, 740, 200, 50, (150, 176, 150)); d.text((690, 765), '99.1 %', font=fnt(38), fill=(20, 32, 24), anchor='rm'); g.save(OUT + 'mgfx.png')
k = MM.build(); log('modelled')
def mat(n):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes['Principled BSDF']; b.inputs['Roughness'].default_value = .9; return m, b, m.node_tree
def tint(n, c): m, b, _ = mat(n); b.inputs['Base Color'].default_value = (*c, 1); return m
def img(n, f, near=False):
    m, b, T = mat(n); t = T.nodes.new('ShaderNodeTexImage'); t.image = bpy.data.images.load(f, check_existing=True); t.interpolation = 'Closest' if near else 'Linear'; T.links.new(t.outputs[0], b.inputs['Base Color']); return m
M = {'pal': img('pal', OUT + 'mpal.png', True), 'gfx': img('gfx', OUT + 'mgfx.png'), 'rock': tint('rock', (.58, .46, .33)), 'floor': tint('floor', (.46, .37, .27)), 'sand': tint('sand', (.66, .56, .42)), 'belt': tint('belt', (.5, .42, .32)), 'water': tint('water', (.2, .22, .2)), 'lamp': tint('lamp', (1, 1, 1)), 'veg': tint('veg', (.12, .16, .06)), 'probe': tint('probe', (1, 1, 1))}
L2M = {'gfx': 'gfx', 'exc_gfx': 'gfx', 'boom_gfx': 'gfx', 'belt': 'belt', 'water': 'water', 'lamp': 'lamp', 'load': 'sand', 'h_rock': 'rock', 'h_sand': 'sand', 'h_wash': 'sand'}; ob = {}; EXTRA = {'exc_gfx': 'exc_house', 'boom_gfx': 'exc_boom', 'load': 'truck'}
def link(n, me, m): o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); me.materials.clear(); me.materials.append(M[m]); ob[n] = o; return o
for n, bm in k.bm.items():
    me = bpy.data.meshes.new(n); bm.to_mesh(me); bm.free(); link(n, me, L2M.get(n, 'pal'))
    if L2M.get(n, 'pal') == 'pal': me.set_sharp_from_angle(angle=math.radians(36))
# parents and places. Rest pose = pose of the bake
for n, v in MM.MOVE.items():
    if n == 'spiral_rot': continue
    par, q = v; ob[n].location = B(q)
    if par: ob[n].parent = ob[par]
for n, par in EXTRA.items(): ob[n].parent = ob[par]
def at(n, x, z, a): ob[n].location = B((x, 0, z)); ob[n].rotation_euler = (0, 0, math.radians(a))
at('exc_base', MM.EXC[0], MM.EXC[1], 0); ob['exc_house'].rotation_euler = (0, 0, math.radians(MM.EXC[2])); at('truck', *MM.TRUCKS[0]); at('jeep', *MM.JEEP); ob['spiral'].rotation_euler = (0, MM.MOVE['spiral_rot'], 0); ob['wheel'].location = (0, 0, -40)
# ---------- terrain
V, Fc, UV, Wt, nC, uTot = MM.pit(); me = bpy.data.meshes.new('pit'); me.from_pydata([tuple(B(v)) for v in V], [], Fc); me.update(); link('pit', me, 'rock'); l = me.uv_layers.new(name='UVMap'); uTot = round(uTot)
a = np.zeros(len(me.loops), int); me.loops.foreach_get('vertex_index', a); uv = UV[a].copy(); uv[:, 0] *= uTot / (UV[:, 0].max() * nC / (nC - 1)); i = a % nC; f = np.repeat(np.arange(len(me.loops) // 4), 4); wrapf = np.zeros(len(me.loops) // 4, bool); mx = i.reshape(-1, 4).max(1); mn = i.reshape(-1, 4).min(1); wrapf = (mx == nC - 1) & (mn == 0); uv[:, 0] += np.where(wrapf[f] & (i == 0), uTot, 0); l.data.foreach_set('uv', uv.ravel())
nrm = me.polygons[nC * 8].normal
if nrm.z < 0 and False: me.flip_normals()
bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); up = sum(f.normal.z * f.calc_area() for f in bm.faces); [f.normal_flip() for f in bm.faces] if up < 0 else 0; [setattr(f, 'smooth', True) for f in bm.faces]; bm.to_mesh(me); bm.free(); me.set_sharp_from_angle(angle=math.radians(48)); log('pit', len(V), 'v')
C = MM.contour()[:, :2]
def inside(x, z):
    n = len(C); x0, z0 = C[:, 0], C[:, 1]; x1, z1 = np.roll(x0, -1), np.roll(z0, -1); c = (z0 > z) != (z1 > z); return bool((c & (x < (x1 - x0) * (z - z0) / np.where(z1 == z0, 1e-9, z1 - z0) + x0)).sum() % 2)
FX0, FX1, FZ0, FZ1 = -26, 38, -18, 18; bm = bmesh.new(); vs = {}; ul = bm.loops.layers.uv.new('Light')
for i in range(FX0, FX1):
    for j in range(FZ0, FZ1):
        q = [(i + .5 + e, j + .5 + f_) for e in (-1.4, 0, 1.4) for f_ in (-1.4, 0, 1.4)]
        if not any(inside(*w) for w in q): continue
        P = [(i, j + 1), (i + 1, j + 1), (i + 1, j), (i, j)]; f = bm.faces.new([vs.setdefault(w, bm.verts.new(B((w[0], 0, w[1])))) if w in vs else vs.setdefault(w, bm.verts.new(B((w[0], 0, w[1])))) for w in P])
        for lo, w in zip(f.loops, P): lo[ul].uv = ((w[0] - FX0) / (FX1 - FX0), 1 - (w[1] - FZ0) / (FZ1 - FZ0))
me = bpy.data.meshes.new('floor'); bm.to_mesh(me); bm.free(); link('floor', me, 'floor')
dep = lambda x, z: bpy.context.evaluated_depsgraph_get()
from mathutils.bvhtree import BVHTree
tree = BVHTree.FromPolygons([tuple(B(v)) for v in V], Fc); ground = lambda x, z: (lambda h: h[0].z if h[0] else 0)(tree.ray_cast(Vector((x, -z, 200)), Vector((0, 0, -1))))
wall = {x: round(-(tree.ray_cast(Vector((x, 9, 1.2)), Vector((0, 1, 0)))[0] or Vector((0, 0, 0))).y, 2) for x in (-5, -3, -1, 0, 1, 1.5, 2, 3)}; log('wall z at 1.2 m', wall)
# ---------- poly haven props in one atlas
GRID, CELL = 4, 512; atl = {q: Image.new('RGB', (CELL * GRID, CELL * GRID), c) for q, c in (('d', (128, 128, 128)), ('n', (128, 128, 255)), ('r', (200, 200, 200)))}; cell = {}; lib = {}; props = []; ROCKS = ('namaqualand_boulder_02', 'namaqualand_boulder_04', 'rock_07')
def imgof(s):
    while s.links:
        nd = s.links[0].from_node
        if nd.type == 'TEX_IMAGE': return nd.image
        s = next((i for i in nd.inputs if i.links), None)
        if s is None: return None
def load(n, tris, only=None):
    if (n, tris) in lib: return lib[n, tris]
    before = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=f'{SRC}ph/{n}/{n}.gltf'); new = [o for o in bpy.data.objects if o not in before]; ms = [o for o in new if o.type == 'MESH' and (not only or any(q in o.name for q in only))]
    if n not in cell:
        c = cell[n] = len(cell); cx, cy = c % GRID * CELL, c // GRID * CELL; b = next(x for x in ms[0].material_slots[0].material.node_tree.nodes if x.type == 'BSDF_PRINCIPLED')
        for q, s in (('d', 'Base Color'), ('n', 'Normal'), ('r', 'Roughness')):
            im = imgof(b.inputs[s]); im = Image.open(bpy.path.abspath(im.filepath)).convert('RGB').resize((CELL, CELL), Image.LANCZOS)
            if q == 'd' and n in ROCKS: a = np.asarray(im, float) / 255; l_ = a @ [.3, .59, .11]; l_ = l_ / l_.mean(); im = Image.fromarray((np.clip(np.array([.72, .60, .45]) * (.35 + .65 * l_[..., None]) * (.7 + .3 * a / a.mean((0, 1))), 0, 1) * 255).astype(np.uint8))
            if q == 'r': im = im.split()[1]; im = Image.merge('RGB', (im, im, im))
            atl[q].paste(im, (cx, cy))
    c = cell[n]; out = bmesh.new()
    for o in ms: q = o.data.copy(); q.transform(o.matrix_world); out.from_mesh(q)
    me = bpy.data.meshes.new(n); out.to_mesh(me); out.free(); o = bpy.data.objects.new(n, me); sc.collection.objects.link(o); nt = sum(len(p.vertices) - 2 for p in me.polygons)
    if nt > tris: bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = o; o.select_set(True); md = o.modifiers.new('d', 'DECIMATE'); md.ratio = tris / nt; bpy.ops.object.modifier_apply(modifier='d')
    me = o.data; uv = me.uv_layers[0]; a = np.zeros(len(uv.data) * 2, np.float32); uv.data.foreach_get('uv', a); a = np.clip(a.reshape(-1, 2) % 1 if a.max() > 1.02 else a.reshape(-1, 2), .004, .996); a[:, 0] = (c % GRID + a[:, 0]) / GRID; a[:, 1] = 1 - (c // GRID + 1 - a[:, 1]) / GRID; uv.data.foreach_set('uv', a.ravel()); uv.name = 'UVMap'
    for x in list(me.uv_layers)[1:]: me.uv_layers.remove(x)
    for x in list(me.color_attributes): me.color_attributes.remove(x)
    bpy.data.objects.remove(o)
    for x in new: bpy.data.objects.remove(x)
    co = np.zeros(len(me.vertices) * 3, np.float32); me.vertices.foreach_get('co', co); co = co.reshape(-1, 3); lib[n, tris] = (me, co.min(0), co.max(0)); return lib[n, tris]
def prop(n, x, y, z, rot=0, s=1, tris=3000, tilt=(0, 0), sink=0, only=None):
    me, mn, mxx = load(n, tris, only); q = me.copy(); c = (mn + mxx) / 2; q.transform(Matrix.Translation(B((x, y, z))) @ Matrix.Rotation(math.radians(rot), 4, 'Z') @ Matrix.Rotation(math.radians(tilt[0]), 4, 'X') @ Matrix.Rotation(math.radians(tilt[1]), 4, 'Y') @ Matrix.Scale(s, 4) @ Matrix.Translation((-c[0], -c[1], -mn[2] - sink))); o = bpy.data.objects.new(n, q); sc.collection.objects.link(o); props.append(o)
prop('Barrel_01', 3.15, 0, 3.55, 20, 1, 1400); prop('Barrel_01', -13.0, 0, 7.4, 70, 1, 1400); prop('Barrel_01', -12.35, 0, 7.25, 200, 1, 1400); prop('sledgehammer_01', 3.5, 0, -11.75, 15, 1, 1200, (78, 0)); prop('sledgehammer_01', 1.55, .015, 9.2, 100, 1, 1200, (12, 0)); prop('wooden_crate_02', 1.1, .015, 9.1, 8, .9, 2400); prop('wooden_crate_02', 6.6, 0, 11.3, 96, 1, 2400); prop('old_tyre', 12.0, 0, 11.75, 0, 1.7, 1400, (90, 0)); prop('old_tyre', 12.15, .27, 11.7, 40, 1.7, 1400, (90, 0)); prop('metal_toolbox', -4.8, .015, 8.9, 25, 1, 2600); prop('hand_truck', 2.35, 0, 8.7, 100, 1, 2600, (-8, 0))
nx = MM.contour(); COL = k.col; free = lambda x, z, r: all(math.hypot(max(c[0] - x, 0, x - c[1]), max(c[2] - z, 0, z - c[3])) > r for c in COL)
for _ in range(90):   # boulders at the foot of the walls and on the berms
    i = random.randrange(len(nx)); x, z, h = nx[i]
    if h < .1 or (-7 < x < 9 and z < -10 and random.random() < .85): continue
    j = random.choice((0, 0, 8.0, 3.2, 10.4)) * h; cx, cz = np.mean(nx[:, 0]), np.mean(nx[:, 1]); dx, dz = x - cx, z - cz; L = math.hypot(dx, dz); q = (.1 if j == 0 else 1) ; X, Z = x + dx / L * (j if j else random.uniform(-.7, .1)), z + dz / L * (j if j else random.uniform(-.7, .1)); s = random.choice((.18, .25, .3, .42, .6)) * (1 if j == 0 else 1.3)
    if MM.ROOM[0] < X < MM.ROOM[1] and MM.ROOM[2] - .1 < Z < MM.ROOM[3] and free(X, Z, 0): s *= .35
    prop(random.choice(ROCKS[:2]), X, max(0, ground(X, Z)) if j else 0, Z, random.uniform(0, 360), s, 900 if s > .35 else 420, (random.uniform(-12, 12), random.uniform(-12, 12)), .1)
for _ in range(230):   # loose stones, never tall where people walk
    i = random.randrange(len(nx)); x, z, h = nx[i]; m = random.random()
    if m < .6: a = random.uniform(0, 6.28); X, Z = x + math.cos(a) * random.uniform(0, 1.1), z + math.sin(a) * random.uniform(0, 1.1)
    elif m < .8: X, Z = random.uniform(-19, -7), random.uniform(-11, -8)
    else: X, Z = random.uniform(4, 16), random.choice((random.uniform(-4.9, -4.5), random.uniform(-9.3, -8.6), random.uniform(6.6, 7.4)))
    if not inside(X, Z): continue
    prop('rock_07', X, 0, Z, random.uniform(0, 360), random.uniform(.25, 1.0) if not free(X, Z, .1) or m < .6 else .3, 60, (random.uniform(-30, 30), random.uniform(-30, 30)), .02)
for q, im in atl.items(): im.save(OUT + f'mprops_{q}.png')
M['props'] = img('props', OUT + 'mprops_d.png'); bpy.ops.object.select_all(action='DESELECT')
for o in props: o.data.materials.clear(); o.data.materials.append(M['props']); o.select_set(True)
bpy.context.view_layer.objects.active = props[0]; bpy.ops.object.join(); ob['props'] = bpy.context.view_layer.objects.active; ob['props'].name = 'props'; log('props', len(ob['props'].data.polygons), cell)
# ---------- plants: crossed cards on the rim and on the plain
CARD = json.load(open(SRC + 'cards.json')); bm = bmesh.new(); ul = bm.loops.layers.uv.new('UVMap'); nV = 0
def card(x, y, z, h, c):
    global nV; u0, v0, u1, v1, asp = c; w = h * asp / 2; a = random.uniform(0, math.pi); nV += 1
    for t in (a, a + math.pi / 2):
        dx, dz = math.cos(t) * w, math.sin(t) * w; f = bm.faces.new([bm.verts.new(B(q)) for q in ((x - dx, y, z - dz), (x + dx, y, z + dz), (x + dx, y + h, z + dz), (x - dx, y + h, z - dz))])
        for lo, q in zip(f.loops, ((u0, v0), (u1, v0), (u1, v1), (u0, v1))): lo[ul].uv = q
for _ in range(900):
    a, r = random.uniform(0, 6.283), random.choice((random.uniform(24, 48), random.uniform(30, 120))); x, z = 3 + math.cos(a) * r * 1.1, 1 + math.sin(a) * r
    if inside(x, z) or nV > 430 or (x > 16 and abs(z - 5) < 4 + max(0, x - 30) * .02): continue
    y = ground(x, z); e = abs(ground(x + .5, z) - y) + abs(ground(x, z + .5) - y)
    if e > .5: continue
    c = random.choice(CARD if r > 32 else CARD[2:]); card(x, y - .08, z, c['h'] * random.uniform(.7, 1.25) * (1 if r < 70 else 1.3), (*c['uv'], c['asp']))
for i in range(0, len(V), 7):   # dry bushes on the berms
    x, y, z = V[i]
    if random.random() < .035 and Wt[i] < .2 and 4 < y < 17 and math.hypot(x, z) < 40: c = CARD[random.choice((2, 3))]; card(x, y - .05, z, c['h'] * random.uniform(.5, .9), (*c['uv'], c['asp']))
me = bpy.data.meshes.new('veg'); bm.to_mesh(me); bm.free(); link('veg', me, 'veg'); log('plants', nV)
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'mine_bake.py')).read())
