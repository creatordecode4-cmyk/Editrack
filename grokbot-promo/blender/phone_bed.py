"""D3 phone on a bed (S6, S7, S11).

Renders three lighting states as stills (light is additive, so crossfading the stills in code
is the same as keyframing the light colour, and it is smooth at any speed):
  day     warm window light
  night   deep-blue moonlight + the screen glow spilling on the duvet
  morning golden low sun with one strip highlight across the bed
Also writes screen.json: the 4 screen corners in pixels, so Remotion maps the code-built
PhoneScreen onto the 3D screen with a matrix3d homography (the camera never moves in Blender).

python3 blender/phone_bed.py --still day       # one lighting state
python3 blender/phone_bed.py --all              # day, night, morning
python3 blender/phone_bed.py --scale 0.5 ...    # half-res test
"""
import math
import os
import sys

import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(__file__))
from common import (PUBLIC_3D, arg, area_light, assign, camera, look_at, mat, render_to, reset,
                    setup_cycles, smooth_by_angle, world, write_json)

W, H = 2752, 1152          # wide plate: phone sits right-of-centre in S6 and left-of-centre in S7
PHONE = (0.0, 0.0)         # phone centre on the bed (metres)
PW, PH, PD = 0.075, 0.158, 0.008


def build():
    # duvet: subdivided plane with soft folds
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 0.1, 0))
    duvet = bpy.context.object
    duvet.scale = (2.6, 2.0, 1)
    bpy.ops.object.transform_apply(scale=True)
    sub = duvet.modifiers.new('Sub', 'SUBSURF')
    sub.subdivision_type = 'SIMPLE'
    sub.levels = sub.render_levels = 6
    tex = bpy.data.textures.new('Folds', 'CLOUDS')
    tex.noise_scale = 0.42
    tex.noise_depth = 2
    disp = duvet.modifiers.new('Disp', 'DISPLACE')
    disp.texture = tex
    disp.strength = 0.13
    disp.mid_level = 0.5
    tex2 = bpy.data.textures.new('Wrinkle', 'STUCCI')
    tex2.noise_scale = 0.06
    d2 = duvet.modifiers.new('Disp2', 'DISPLACE')
    d2.texture = tex2
    d2.strength = 0.006
    bpy.ops.object.shade_smooth()
    assign(duvet, mat('Duvet', color=(0.13, 0.13, 0.135), rough=0.9, sheen=0.4))

    # pillow at the back (out of focus)
    bpy.ops.mesh.primitive_cube_add(size=1, location=(0.32, 0.42, 0.08))
    pil = bpy.context.object
    pil.scale = (0.75, 0.32, 0.12)
    bpy.ops.object.transform_apply(scale=True)
    s = pil.modifiers.new('Sub', 'SUBSURF')
    s.levels = s.render_levels = 3
    bpy.ops.object.shade_smooth()
    assign(pil, mat('Pillow', color=(0.2, 0.2, 0.205), rough=0.9, sheen=0.35))

    # find the duvet height under the phone (ray cast from above at the 4 corners)
    dg = bpy.context.evaluated_depsgraph_get()
    zs = []
    for i in range(5):
        for j in range(9):
            dx = (i / 4 - 0.5) * (PW + 0.02)
            dy = (j / 8 - 0.5) * (PH + 0.02)
            hit, loc, *_ = bpy.context.scene.ray_cast(dg, Vector((PHONE[0] + dx, PHONE[1] + dy, 2)), Vector((0, 0, -1)))
            zs.append(loc.z if hit else 0)
    z0 = max(zs) - 0.003   # rests on the highest fold, sinks a little into the soft duvet

    # phone body
    bpy.ops.mesh.primitive_cube_add(size=1, location=(PHONE[0], PHONE[1], z0 + PD / 2))
    body = bpy.context.object
    body.scale = (PW, PH, PD)
    bpy.ops.object.transform_apply(scale=True)
    b = body.modifiers.new('Bevel', 'BEVEL')
    b.width = 0.0035
    b.segments = 6
    smooth_by_angle(body, 35)
    assign(body, mat('PhoneBody', color=(0.05, 0.05, 0.055), rough=0.25, metal=0.9, coat=0.5))

    # screen: rounded plane on top (black glass; UI is composited in code)
    sw, sh = PW - 0.006, PH - 0.006
    bpy.ops.mesh.primitive_plane_add(size=1, location=(PHONE[0], PHONE[1], z0 + PD + 0.0004))
    scr = bpy.context.object
    scr.scale = (sw, sh, 1)
    bpy.ops.object.transform_apply(scale=True)
    scr_m = mat('Screen', color=(0.005, 0.005, 0.006), rough=0.05, coat=1.0, emission=(0.75, 0.85, 1.0), em_strength=0.0)
    assign(scr, scr_m)
    rot = math.radians(-18)
    for ob in (body, scr):
        ob.rotation_euler.z = rot
    bpy.context.view_layer.update()
    # corners from the real vertices (TL, TR, BR, BL in the screen's own frame, before the z-rotation)
    vs = [scr.matrix_world @ v.co for v in scr.data.vertices]
    loc = [v.co for v in scr.data.vertices]
    cx = sum(v.x for v in loc) / 4
    cy = sum(v.y for v in loc) / 4
    pick = lambda sx, sy: next(w for v, w in zip(loc, vs) if (v.x - cx) * sx > 0 and (v.y - cy) * sy > 0)
    world_corners = [pick(-1, 1), pick(1, 1), pick(1, -1), pick(-1, -1)]
    return scr, scr_m, world_corners


def project(cam, pts):
    from bpy_extras.object_utils import world_to_camera_view
    s = bpy.context.scene
    bpy.context.view_layer.update()
    out = []
    for p in pts:
        v = world_to_camera_view(s, cam, p)
        out.append([round(v.x * W, 2), round((1 - v.y) * H, 2)])
    return out


LIGHTS = {
    'day': [  # warm window band from the left + soft fill
        dict(name='Window', loc=(-2.2, -0.2, 0.7), size=2.4, size_y=0.3, energy=120, color=(1.0, 0.68, 0.4)),
        dict(name='Fill', loc=(1.6, -1.6, 1.8), size=2.5, energy=8, color=(1.0, 0.9, 0.8)),
        dict(name='Rim', loc=(1.0, 1.3, 0.7), size=0.8, energy=25, color=(1.0, 0.85, 0.7)),
    ],
    'night': [  # deep-blue moonlight band + rim; the screen lights the duvet
        dict(name='Moon', loc=(-2.2, 0.5, 0.55), size=2.4, size_y=0.25, energy=55, color=(0.2, 0.32, 1.0)),
        dict(name='Sky', loc=(0.4, -1.2, 2.4), size=3.0, energy=6, color=(0.25, 0.35, 0.9)),
        dict(name='Rim', loc=(1.0, 1.3, 0.6), size=0.8, energy=18, color=(0.3, 0.45, 1.0)),
    ],
    'morning': [  # golden low sun: one strip highlight across the bed
        dict(name='Sun', loc=(-2.6, -0.1, 0.7), size=2.4, size_y=0.06, energy=420, color=(1.0, 0.58, 0.26)),
        dict(name='Sky', loc=(0.5, -1.4, 2.2), size=3.0, energy=5, color=(1.0, 0.85, 0.7)),
        dict(name='Rim', loc=(1.2, 1.2, 0.8), size=0.8, energy=25, color=(1.0, 0.8, 0.6)),
    ],
}
SCREEN_GLOW = {'day': 0.0, 'night': 1.2, 'morning': 0.4}



def setup(scale=1.0):
    reset()
    s = setup_cycles(int(W * scale), int(H * scale), samples=24, transparent=False)
    world((0.006, 0.006, 0.008), 1.0)
    scr, scr_m, wc = build()
    cam = camera((0.05, -0.55, 0.64), (0.0, 0.03, 0.0), lens=50, dof_target=None)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_object = scr
    cam.data.dof.aperture_fstop = 2.2
    return s, cam, scr_m, wc


def render_state(state, s, scr_m, out):
    for ob in [o for o in s.objects if o.type == 'LIGHT']:
        bpy.data.objects.remove(ob)
    for L in LIGHTS[state]:
        ob = area_light(L['name'], L['loc'], (0, 0, 0), L['size'], L['energy'], L['color'], size_y=L.get('size_y'))
        look_at(ob, (0, 0.05, 0))
    p = scr_m.node_tree.nodes['Principled BSDF']
    p.inputs['Emission Strength'].default_value = SCREEN_GLOW[state]
    render_to(os.path.join(out, f'{state}.png'))
    print(f'[render] phone_bed {state} done', flush=True)


if __name__ == '__main__':
    scale = float(arg('scale', 1.0))
    s, cam, scr_m, wc = setup(scale)
    out = os.path.join(PUBLIC_3D, 'phone_bed')
    write_json(os.path.join(out, 'screen.json'), {
        'width': W, 'height': H, 'corners': project(cam, wc),
        'cornerOrder': 'top-left, top-right, bottom-right, bottom-left (screen space of the phone UI)',
        'states': list(LIGHTS.keys()),
    })
    if arg('all'):
        states = list(LIGHTS.keys())
    else:
        states = [arg('still', 'night')]
    for st in states:
        render_state(st, s, scr_m, out)
