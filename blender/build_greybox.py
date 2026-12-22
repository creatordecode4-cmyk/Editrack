"""Stage 1: build the grey-box in headless Blender and export GLB + layout data.
Run: .venv/bin/python blender/build_greybox.py"""
import json
import sys
from pathlib import Path

import bpy

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / 'blender'))
from yard import LAYOUT, k  # noqa: E402

COLORS = {
    'asphalt': '6b6e72', 'concrete': 'a3a19b', 'dirt': '8a7f6f', 'grass': '6f7f5c', 'water': '55707a',
    'perimeter': 'b9b6ae', 'warehouseA': '8d9a80', 'warehouseB': 'a7a69c', 'ROOF': '9aa0a3', 'floor': '96948f',
    'interior': 'c4bda9', 'office': 'cfc6ae', 'bridge': '9c958c', 'metal': '5b6670', 'fence': '9fb0ba',
    'cover': 'e0803a', 'prop': 'b8935a', 'marking': 'e6c229',
    'container': '66805a', 'container2': 'c9b183', 'container3': '4d6484', 'container4': '9b5340',
}


def linear(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in c] + [1.0]


bpy.ops.wm.read_factory_settings(use_empty=True)


def add(name, verts, faces, color=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata(verts, [], faces)
    if me.validate():
        print('warning: blender repaired mesh', name)
    ob = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(ob)
    if color:
        m = bpy.data.materials.new('MAT_' + name)
        m.diffuse_color = linear(color)
        m.use_nodes = True
        b = next(n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED')
        b.inputs['Base Color'].default_value = linear(color)
        b.inputs['Roughness'].default_value = 0.9
        m.use_backface_culling = True
        me.materials.append(m)
    return sum(len(p.vertices) - 2 for p in me.polygons)


tris = {c: add('VIS_' + c, *g, COLORS[c]) for c, g in k.vis.items()}
col = add('COL_world', *k.col)
out = ROOT / 'src/assets/greybox.glb'
bpy.ops.export_scene.gltf(filepath=str(out), export_format='GLB', export_yup=True, export_apply=True,
                          export_texcoords=False, export_animations=False)
(ROOT / 'src/layout.json').write_text(json.dumps(LAYOUT, indent=1))
print(f'visible triangles {sum(tris.values())} in {len(tris)} meshes, collision {col}, file {out.stat().st_size/1024:.0f} KB')
