import bpy, sys, time
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene; s.render.engine = 'BLENDER_EEVEE'; s.eevee.taa_render_samples = 48
s.render.resolution_percentage = 60
s.render.use_border = True; s.render.use_crop_to_border = True
s.render.border_min_x, s.render.border_max_x, s.render.border_min_y, s.render.border_max_y = 0.0, 0.58, 0.0, 1.0
s.frame_set(int(a[2])); s.render.filepath = a[1]
t = time.time(); bpy.ops.render.render(write_still=True); print('RT', round(time.time() - t))
