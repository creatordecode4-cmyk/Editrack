import bpy, sys
a = sys.argv[sys.argv.index('--')+1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'; s.render.resolution_percentage = int(a[1])
sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True; sh.show_shadows = False
s.view_settings.view_transform = 'Standard'
for o in bpy.data.objects:
    if o.name.startswith(('FX_', 'OUT_')): o.hide_render = True
for f in map(int, a[3].split(',')):
    s.frame_set(f); s.render.filepath = f"{a[2]}_{f:03d}.png"; bpy.ops.render.render(write_still=True)
