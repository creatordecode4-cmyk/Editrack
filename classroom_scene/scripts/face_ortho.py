import bpy, sys, math
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.read_factory_settings(use_empty=True)
bpy.ops.import_scene.gltf(filepath=a[0])
s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'; s.render.resolution_x = s.render.resolution_y = 600
sh = s.display.shading; sh.light = 'FLAT'; sh.color_type = 'TEXTURE'; s.view_settings.view_transform = 'Standard'
cd = bpy.data.cameras.new('c'); cd.type = 'ORTHO'; cd.ortho_scale = 0.2
cam = bpy.data.objects.new('c', cd); s.collection.objects.link(cam); s.camera = cam
cam.location = (0, -1, 0.92); cam.rotation_euler = (math.radians(90), 0, 0)
s.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
