"""Render a border crop of the shot camera. Usage: -- scene.blend out.png frame x0 x1 y0 y1 [samples]"""
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0]); s = bpy.context.scene
s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = int(a[7]) if len(a) > 7 else 24
s.render.resolution_percentage = 100; s.render.use_border = True; s.render.use_crop_to_border = True
s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = map(float, a[3:7])
s.frame_set(int(a[2])); s.render.filepath = a[1]; bpy.ops.render.render(write_still=True)
