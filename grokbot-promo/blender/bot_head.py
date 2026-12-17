"""D4 glass bot head (S8). One render, recoloured in code: beauty (eyes dark) + accent mask
(eyes + rim). Lit state = beauty + ACCENT mask; unlit state = beauty only.

python3 blender/bot_head.py
"""
import math
import os
import sys

import bpy

sys.path.insert(0, os.path.dirname(__file__))
from common import (PUBLIC_3D, area_light, assign, camera, look_at, mat, render_frames, reset,
                    setup_cycles, smooth_by_angle, world, write_json)


def rounded_box(name, size, bevel, loc=(0, 0, 0)):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc)
    ob = bpy.context.object
    ob.name = name
    ob.scale = size
    bpy.ops.object.transform_apply(scale=True)
    b = ob.modifiers.new('Bevel', 'BEVEL')
    b.width = bevel
    b.segments = 10
    smooth_by_angle(ob, 40)
    return ob


def build():
    shell = mat('Shell', color=(0.9, 0.93, 0.97), rough=0.12, transmission=0.55, ior=1.45, coat=1.0)
    visor = mat('Visor', color=(0.01, 0.01, 0.012), rough=0.06, coat=1.0)
    eye = mat('Eye', color=(0.04, 0.045, 0.05), rough=0.3, emission=(1, 1, 1), em_strength=8.0, accent=True)
    metal = mat('Metal', color=(0.6, 0.62, 0.66), rough=0.3, metal=1.0)

    head = rounded_box('Head', (1.3, 1.0, 1.05), 0.36)
    assign(head, shell)
    v = rounded_box('Visor', (1.06, 0.2, 0.62), 0.24, loc=(0, -0.42, -0.02))
    assign(v, visor)
    for x in (-0.24, 0.24):
        e = rounded_box('Eye', (0.14, 0.06, 0.26), 0.065, loc=(x, -0.535, 0.0))
        assign(e, eye)
    # ear pucks + antenna
    for x in (-0.68, 0.68):
        bpy.ops.mesh.primitive_cylinder_add(radius=0.16, depth=0.12, location=(x, 0, 0), rotation=(0, math.radians(90), 0))
        bpy.ops.object.shade_smooth()
        assign(bpy.context.object, metal)
    bpy.ops.mesh.primitive_cylinder_add(radius=0.025, depth=0.3, location=(0, 0, 0.66))
    assign(bpy.context.object, metal)
    bpy.ops.mesh.primitive_uv_sphere_add(radius=0.07, location=(0, 0, 0.84))
    bpy.ops.object.shade_smooth()
    assign(bpy.context.object, eye)


def main():
    reset()
    setup_cycles(512, 512, samples=24, transparent=True)
    world((0.012, 0.013, 0.018), 1.0)
    build()
    k = area_light('Key', (-2.5, -3.0, 3.0), (0, 0, 0), 3.0, 500)
    look_at(k, (0, 0, 0))
    st = area_light('Strip', (0.6, -1.6, 2.6), (0, 0, 0), 3.0, 260, size_y=0.12)
    look_at(st, (0, 0, 0))
    r = area_light('Rim', (2.4, 2.4, 1.2), (0, 0, 0), 2.0, 900, accent=True)
    look_at(r, (0, 0, 0))
    # front, slightly from above (the grid is tilted in code)
    camera((0, -6.0, 1.6), (0, 0, 0.02), ortho_scale=2.3)
    out = os.path.join(PUBLIC_3D, 'bot')
    write_json(os.path.join(out, 'meta.json'), {'size': 512, 'note': 'beauty = unlit, + accent mask = lit'})
    render_frames(out, [0])


if __name__ == '__main__':
    main()
