"""Fast Workbench (textured) preview of a frame range through the shot camera, to judge motion."""
import bpy, sys, numpy as np
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene; s.render.engine = 'BLENDER_WORKBENCH'; s.render.resolution_percentage = int(a[2])
sh = s.display.shading; sh.light = 'STUDIO'; sh.color_type = 'TEXTURE'; sh.show_cavity = True
s.view_settings.view_transform = 'Standard'
for o in bpy.data.objects:
    if o.name.startswith(('FX_', 'OUT_')): o.hide_render = True
f0, f1, step = map(int, a[3].split(','))
cur = bpy.data.objects['SET_Curtain_A1']; minx = 9
for f in range(f0, f1 + 1, step):
    s.frame_set(f)
    me = cur.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    c = np.zeros(len(me.vertices) * 3); me.vertices.foreach_get('co', c); c = c.reshape(-1, 3) @ np.array(cur.matrix_world)[:3, :3].T + np.array(cur.matrix_world)[:3, 3]
    low = c[c[:, 2] < 1.3]; minx = min(minx, low[:, 0].max())
    s.render.filepath = f"{a[1]}_{f:04d}.png"; bpy.ops.render.render(write_still=True)
print('CURTAIN_A1 max reach into room x =', round(minx, 3))
