import bpy, sys, math
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
ob = [o for o in bpy.data.objects if o.type == 'MESH'][0]
s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'
s.render.resolution_x, s.render.resolution_y = 500, 700
sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True
s.view_settings.view_transform = 'Standard'
cd = bpy.data.cameras.new('c'); cam = bpy.data.objects.new('c', cd); s.collection.objects.link(cam); s.camera = cam
views = [('front', (0, -3.2, 0.55), (0, 0, 0.5), 30), ('side', (3.2, 0, 0.55), (0, 0, 0.5), 30),
         ('back', (0, 3.2, 0.55), (0, 0, 0.5), 30), ('q34', (2.2, -2.3, 0.6), (0, 0, 0.5), 30),
         ('face', (0.0, -0.75, 0.92), (0, 0, 0.9), 50), ('face34', (0.45, -0.6, 0.92), (0, 0, 0.9), 50)]
for n, loc, tgt, lens in views:
    cd.lens = lens; cam.location = loc
    cam.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = f'{a[1]}_{n}.png'; bpy.ops.render.render(write_still=True)
