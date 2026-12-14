"""Viewport-style clay + wireframe pass of the SAME camera frames (for the 9-10 s wipe).
Usage: python clay_wire.py -- scene.blend pct out_prefix f1,f2,...
Writes out_prefix_clay_NNN.png and out_prefix_wire_NNN.png (wire is RGBA on transparent).
"""
import bpy, sys
a = sys.argv[sys.argv.index('--') + 1:]
bpy.ops.wm.open_mainfile(filepath=a[0])
s = bpy.context.scene
s.render.engine = 'BLENDER_WORKBENCH'; s.render.resolution_percentage = int(a[1])
s.view_settings.view_transform = 'Standard'; s.view_settings.look = 'None'
sh = s.display.shading
frames = [int(x) for x in a[3].split(',')]
hide = [o for o in bpy.data.objects if o.name.startswith(('FX_', 'OUT_Ground', 'OUT_Hills'))]

def clay():
    sh.light = 'STUDIO'; sh.color_type = 'SINGLE'; sh.single_color = (0.62, 0.62, 0.62)
    sh.show_cavity = True; sh.cavity_type = 'BOTH'; sh.show_shadows = True; sh.shadow_intensity = 0.35
    sh.background_type = 'VIEWPORT'; sh.background_color = (0.23, 0.23, 0.23)
    s.render.film_transparent = False
    for o in hide: o.hide_render = True
    for f in frames:
        s.frame_set(f); s.render.filepath = f'{a[2]}_clay_{f:03d}.png'; bpy.ops.render.render(write_still=True)

def wire():
    sh.light = 'FLAT'; sh.color_type = 'SINGLE'; sh.single_color = (0.05, 0.05, 0.05)
    sh.show_cavity = False; sh.show_shadows = False
    s.render.film_transparent = True
    for o in bpy.data.objects:
        if o.type == 'MESH' and not o.hide_render:
            w = o.modifiers.new('VP_Wire', 'WIREFRAME'); w.thickness = 0.0035; w.use_replace = True
            w.use_even_offset = False
    for f in frames:
        s.frame_set(f); s.render.filepath = f'{a[2]}_wire_{f:03d}.png'; bpy.ops.render.render(write_still=True)

import os
mode = os.environ.get("CW_MODE", "both")
if mode in ("both", "clay"): clay()
if mode in ("both", "wire"): wire()
