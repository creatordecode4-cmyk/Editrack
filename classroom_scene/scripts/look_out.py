import bpy, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.render.resolution_percentage = 50; s.eevee.taa_render_samples = 24
cd = bpy.data.cameras.new('t'); cd.lens = 35; c = bpy.data.objects.new('t', cd); s.collection.objects.link(c)
c.location = (-3.7, -2.2, 1.6); c.rotation_euler = (Vector((-11.0, -3.5, 2.0)) - c.location).to_track_quat('-Z', 'Y').to_euler()
s.camera = c; s.frame_set(120); s.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
