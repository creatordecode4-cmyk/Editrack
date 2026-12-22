"""Build the yard in headless Blender: visible model, collision mesh and placement data.
Run: .venv/bin/python blender/build_map.py && node tools/compress.mjs"""
import json
import logging
import math
import sys
from collections import defaultdict
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'blender'))
from assets import ASSETS  # noqa: E402
from yard import INSTANCES, LAYOUT, TALL, k, rgb  # noqa: E402

logging.disable(logging.INFO)
COLORS = {
    'asphalt': '66696c', 'concrete': 'a8a49b', 'kerb': 'bdb9af', 'dirt': '857a69', 'grass': '66744f', 'water': '4c625f',
    'perimeter': 'aeaaa0', 'warehouseA': '7f8d72', 'warehouseB': '9b9a8f', 'ROOF': '9b9d9a', 'floor': '8d8b86',
    'interior': 'bcb5a2', 'office': 'c4bba4', 'trim': 'd2d0c8', 'bridge': '98928a', 'metal': '4e565c', 'steel': '868d92',
    'dark': '2c2f31', 'rubber': '232425', 'rust': '6d4a3a', 'red': '9a2f25', 'pipe': 'b08a3a', 'wood': '86694a',
    'genset': 'b58a35', 'fence': '9fa9ad', 'glass': 'a9c0c6', 'skylight': 'dfe6e2', 'lampglow': 'fff3d6', 'marking': 'd6b32c',
}
WHOLE = {'asphalt', 'dirt', 'grass', 'water', 'marking', 'glass', 'skylight', 'lampglow', 'fence', 'kerb', 'rust', 'ROOF', 'floor'}

bpy.ops.wm.read_factory_settings(use_empty=True)
mats = {}


def material(cat):
    if cat not in mats:
        m = bpy.data.materials.new('MAT_' + cat)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = rgb(COLORS[cat]) + [1] if cat != 'ASSET' else [1, 1, 1, 1]
        m.use_backface_culling = True
        mats[cat] = m
    return mats[cat]


def add(name, prims, mat=None, colors=None):
    verts, faces, smooth, cols = [], [], [], []
    for i, (v, f, s) in enumerate(prims):
        o = len(verts)
        verts += v
        faces += [tuple(o + j for j in q) for q in f]
        smooth += [s] * len(f)
        if colors:
            cols += [rgb(colors[i]) + [1]] * len(v)
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    me.polygons.foreach_set('use_smooth', smooth)
    if colors:
        a = me.color_attributes.new('Color', 'FLOAT_COLOR', 'POINT')
        a.data.foreach_set('color', [c for q in cols for c in q])
        me.color_attributes.render_color_index = me.color_attributes.active_color_index = 0
    if mat:
        me.materials.append(material(mat))
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    return sum(len(f) - 2 for f in faces)


def export(name):
    out = ROOT / 'build' / name
    out.parent.mkdir(exist_ok=True)
    bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', export_yup=True, export_texcoords=False,
                              export_animations=False, export_vertex_color='ACTIVE', export_all_vertex_colors=False)
    for ob in list(bpy.data.objects):
        bpy.data.objects.remove(ob)
    return out


# static parts, split into tiles so parts behind the player are skipped
static = 0
for cat, prims in k.vis.items():
    fine = cat.startswith('FINE_')
    base = cat.removeprefix('FINE_')
    size = 40 if fine else 1000 if base in WHOLE else 100
    tiles = defaultdict(list)
    for p in prims:
        cx = sum(v[0] for v in p[0]) / len(p[0])
        cy = sum(v[1] for v in p[0]) / len(p[0])
        tiles[(math.floor((cx - 8) / size), math.floor((cy - 5) / size)) if size < 1000 else (0, 0)].append(p)
    for (i, j), ps in tiles.items():
        static += add(f"{'FINE' if fine else 'VIS'}_{base}_{i}_{j}".replace('-', 'm'), ps, base)
asset_tris = {}
for name, (builders, _) in ASSETS.items():
    for lod, build in enumerate(builders):
        kit = build()
        prims = [(p, c) for c, ps in kit.vis.items() for p in ps]
        asset_tris.setdefault(name, []).append(add(f'ASSET_{name}_{lod}', [p for p, _ in prims], 'ASSET', [c for _, c in prims]))
a = export('map.glb')
col = add('COL_world', [(*k.col, False)])
b = export('collision.glb')

LAYOUT['assets'] = {n: d for n, (_, d) in ASSETS.items()}
LAYOUT['instances'] = INSTANCES
LAYOUT['tall'] = TALL
(ROOT / 'src/layout.json').write_text(json.dumps(LAYOUT, separators=(',', ':')))
near = sum(asset_tris[i[0]][0] for i in INSTANCES)
far = sum(asset_tris[i[0]][-1] for i in INSTANCES)
print(f'static {static} triangles, {len(INSTANCES)} instances (all near {near}, all far {far}), collision {col}')
print(f'map {a.stat().st_size/1e6:.1f} MB, collision {b.stat().st_size/1e3:.0f} KB before compression')
