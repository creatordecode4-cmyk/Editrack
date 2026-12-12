"""Step 1 report for the character GLB: scale, rig, shape keys, materials, normals.
Usage: python inspect_glb.py -- character.glb report.txt
"""
import bpy, bmesh, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
L = []
def p(*x): L.append(' '.join(str(i) for i in x))

meshes = [o for o in bpy.data.objects if o.type == 'MESH']
arms = [o for o in bpy.data.objects if o.type == 'ARMATURE']
pts = [o.matrix_world @ Vector(c) for o in meshes for c in o.bound_box]
mn = Vector((min(v.x for v in pts), min(v.y for v in pts), min(v.z for v in pts)))
mx = Vector((max(v.x for v in pts), max(v.y for v in pts), max(v.z for v in pts)))
dim = mx - mn
p('== SCALE ==')
p(f'bbox min {tuple(round(v,3) for v in mn)} max {tuple(round(v,3) for v in mx)}')
p(f'dimensions (m) X {dim.x:.3f}  Y {dim.y:.3f}  Z {dim.z:.3f}')
p(f'target height 1.778 m (5\'10") -> scale factor {1.778 / max(dim.z, 1e-6):.4f} (if Z is up and model is standing)')
p(f'up-axis guess: {"Z" if dim.z >= max(dim.x, dim.y) else "NOT Z (check orientation / T-pose arm span)"}')
p('\n== OBJECTS ==')
for o in bpy.data.objects:
    p(f'{o.type:9s} {o.name}  loc {tuple(round(v,3) for v in o.location)} rot {tuple(round(math.degrees(v),1) for v in o.rotation_euler)} scale {tuple(round(v,4) for v in o.scale)} parent {o.parent.name if o.parent else "-"}')
p('\n== MESHES ==')
tot = 0
for o in meshes:
    me = o.data; tot += len(me.polygons)
    bm = bmesh.new(); bm.from_mesh(me)
    nonman = sum(1 for e in bm.edges if not e.is_manifold)
    loose = sum(1 for v in bm.verts if not v.link_edges)
    zero = sum(1 for f in bm.faces if f.calc_area() < 1e-10)
    bm.free()
    sk = [k.name for k in me.shape_keys.key_blocks] if me.shape_keys else []
    p(f'{o.name}: verts {len(me.vertices)} faces {len(me.polygons)} uv {len(me.uv_layers)} mats {[m.name if m else None for m in me.materials]}')
    p(f'   non-manifold edges {nonman}, loose verts {loose}, zero-area faces {zero}, vertex groups {len(o.vertex_groups)}, skin-mod {any(m.type=="ARMATURE" for m in o.modifiers)}')
    p(f'   shape keys ({len(sk)}): {sk[:60]}')
p(f'TOTAL faces {tot}')
p('\n== ARMATURE ==')
if not arms: p('NO ARMATURE -> needs auto-rig (Rigify/manual) before sit/breathe/blink')
for ar in arms:
    bones = ar.data.bones
    p(f'{ar.name}: {len(bones)} bones')
    p('   ' + ', '.join(b.name for b in bones))
    keys = ['head', 'neck', 'spine', 'chest', 'hips', 'pelvis', 'upperarm', 'forearm', 'hand', 'thigh', 'upleg', 'leg', 'calf', 'eye', 'lid', 'jaw']
    for k in keys:
        hits = [b.name for b in bones if k in b.name.lower().replace('_', '').replace('.', '')]
        p(f'   {k:9s}: {hits[:6]}')
p('\n== MATERIALS / TEXTURES ==')
for m in bpy.data.materials:
    if not m.node_tree: continue
    bs = [n for n in m.node_tree.nodes if n.type == 'BSDF_PRINCIPLED']
    tex = [(n.image.name, n.image.size[:], n.image.colorspace_settings.name) for n in m.node_tree.nodes if n.type == 'TEX_IMAGE' and n.image]
    info = ''
    if bs:
        b = bs[0]
        info = f"metal {b.inputs['Metallic'].default_value:.2f} rough {b.inputs['Roughness'].default_value:.2f} alpha {b.inputs['Alpha'].default_value:.2f} linked: " + \
               ','.join(i.name for i in b.inputs if i.is_linked)
    p(f'{m.name}: {info} render_method {m.surface_render_method}')
    for t in tex: p(f'   tex {t}')
p('\n== ANIMATIONS ==')
for ac in bpy.data.actions: p(f'{ac.name} frames {tuple(ac.frame_range)}')
open(a[1], 'w').write('\n'.join(L)); print('\n'.join(L))
