"""Swap the displace-driven curtains in scene_full for the physics cloth (PC2 mesh cache) from cloth_sim.py.
Usage: python apply_cloth.py -- scene_full.blend sim.blend pc2_dir out.blend
pc2 files are copied next to out.blend in //cloth/ and referenced relatively."""
import bpy, sys, os, shutil
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
out_dir = os.path.dirname(os.path.abspath(a[3])); cdir = os.path.join(out_dir, 'cloth'); os.makedirs(cdir, exist_ok=True)
NAMES = ('SET_Curtain_A1', 'SET_Curtain_A2', 'SET_Curtain_B1', 'SET_Curtain_B2')
mat = bpy.data.materials['MAT_Curtain_Sheer']
old_cols = {}
for n in NAMES:
    o = bpy.data.objects[n]; old_cols[n] = [c for c in o.users_collection]
    me = o.data; bpy.data.objects.remove(o, do_unlink=True); bpy.data.meshes.remove(me)
with bpy.data.libraries.load(a[1]) as (src, dst):
    dst.objects = list(NAMES)
for o in dst.objects:
    for c in old_cols[o.name]: c.objects.link(o)
    for m in list(o.modifiers): o.modifiers.remove(m)
    shutil.copy(os.path.join(a[2], o.name + '.pc2'), os.path.join(cdir, o.name + '.pc2'))
    mc = o.modifiers.new('ClothCache', 'MESH_CACHE'); mc.cache_format = 'PC2'
    mc.filepath = '//cloth/' + o.name + '.pc2'; mc.frame_start = 1; mc.play_mode = 'SCENE'; mc.time_mode = 'FRAME'
    o.modifiers.new('Smooth', 'SUBSURF').levels = 1; o.modifiers['Smooth'].render_levels = 2
    o.modifiers.new('Solid', 'SOLIDIFY').thickness = 0.002
    o.data.materials.clear(); o.data.materials.append(mat)
    for p in o.data.polygons: p.use_smooth = True
# same prop nudges as the sim
for i in range(5):
    b = bpy.data.objects.get(f'PRP_SillBook{i}')
    if b: b.location.y -= 0.42
for o in bpy.data.objects:
    if o.name.startswith('PRP_Plant2'): o.location.y += 0.08
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a[3]), relative_remap=True)
print('APPLIED', a[3])
