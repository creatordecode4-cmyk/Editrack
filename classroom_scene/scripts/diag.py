import bpy, sys
from mathutils import Vector
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'; s.render.resolution_x, s.render.resolution_y = 520, 620
sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True
s.view_settings.view_transform = 'Standard'
keep = ('CHR_Boy', 'RIG_Boy', 'DSK_Hero', 'CHR_Hero', 'SET_Floor')
for o in bpy.data.objects:
    if o.type in ('MESH', 'CURVE') and o.name not in keep: o.hide_render = True
s.frame_set(int(a[2]))
c = Vector((-3.12, -3.6, 0.8))
cd = bpy.data.cameras.new('d'); cd.lens = 35; cam = bpy.data.objects.new('d', cd); s.collection.objects.link(cam); s.camera = cam
for n, off in [('front', (0, 2.6, 0.3)), ('left', (-2.6, 0, 0.3)), ('right', (2.6, 0, 0.3)), ('back', (0.4, -2.6, 0.5))]:
    cam.location = c + Vector(off); cam.rotation_euler = (c - cam.location).to_track_quat('-Z', 'Y').to_euler()
    s.render.filepath = f'{a[1]}_{n}.png'; bpy.ops.render.render(write_still=True)
