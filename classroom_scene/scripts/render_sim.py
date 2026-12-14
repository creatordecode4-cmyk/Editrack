"""Clay preview of the cloth curtains through CAM_Main, cloth replaced by MESH_CACHE(pc2) + subsurf + solidify.
Usage: python render_sim.py -- sim.blend pc2_dir scene_full.blend out_prefix f1,f2,..."""
import bpy, sys, os
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
sc = bpy.context.scene
with bpy.data.libraries.load(a[2]) as (src, dst):
    dst.objects = [n for n in ('CAM_Main', 'CAM_Target', 'CAM_Focus') if n in src.objects]
for o in dst.objects:
    if o: sc.collection.objects.link(o)
sc.camera = bpy.data.objects['CAM_Main']
for o in list(bpy.data.objects):
    if o.name.startswith(('FX_', 'SIM_', 'OUT_Ground', 'OUT_Hills')): o.hide_render = True
for n in ('SET_Curtain_A1', 'SET_Curtain_A2', 'SET_Curtain_B1', 'SET_Curtain_B2'):
    o = bpy.data.objects[n]
    o.modifiers.remove(o.modifiers['Cloth'])
    mc = o.modifiers.new('ClothCache', 'MESH_CACHE'); mc.cache_format = 'PC2'
    mc.filepath = os.path.join(a[1], n + '.pc2'); mc.frame_start = 1; mc.play_mode = 'SCENE'; mc.time_mode = 'FRAME'
    o.modifiers.new('Smooth', 'SUBSURF').levels = 1
    o.modifiers.new('Solid', 'SOLIDIFY').thickness = 0.002
    for p in o.data.polygons: p.use_smooth = True
sc.render.engine = 'BLENDER_WORKBENCH'; sc.render.resolution_x, sc.render.resolution_y = 1280, 720
sc.render.resolution_percentage = 100
sh = sc.display.shading; sh.light = 'STUDIO'; sh.color_type = 'OBJECT'
sh.show_cavity = True; sh.show_shadows = True; sh.shadow_intensity = 0.35
for o in bpy.data.objects:
    o.color = (0.62, 0.62, 0.62, 1)
    if o.name.startswith('SET_Curtain'): o.color = (0.85, 0.72, 0.45, 1)
    if o.name.startswith(('SET_Sill', 'PRP_Sill', 'WIN')): o.color = (0.45, 0.55, 0.70, 1)
for f in [int(x) for x in a[4].split(',')]:
    sc.frame_set(f); sc.render.filepath = f'{a[3]}_{f:03d}.png'; bpy.ops.render.render(write_still=True)
