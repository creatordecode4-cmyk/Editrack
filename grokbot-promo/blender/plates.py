"""D5 background plates (all scenes).

  A  backdrop: dark cyclorama, soft key + one strip highlight (no alpha). The accent glow blob,
     vignette (40%) and grain (<3%) are added in code so they follow ACCENT and stay animated.
  B  floor grid: perspective emission grid on alpha, fades into the distance. 60-frame seamless
     loop (moves exactly one cell), played/blended in code at any speed.
  C  bokeh: out-of-focus light specks on alpha, foreground depth layer (drifts in code).

python3 blender/plates.py --plate A|B|C [--still]
"""
import math
import os
import random
import sys

import bpy

sys.path.insert(0, os.path.dirname(__file__))
from common import (PUBLIC_3D, arg, area_light, assign, camera, look_at, mat, render_to, reset,
                    setup_cycles, world, write_json)

OUT = os.path.join(PUBLIC_3D, 'plates')


def plate_a():
    reset()
    setup_cycles(1920, 1080, samples=32, transparent=False)
    world((0.003, 0.0035, 0.005), 1.0)
    # cyclorama profile in YZ: floor -> quarter circle -> wall; swept across X as a mesh
    prof = [(y, 0.0) for y in [-10 + i * 0.5 for i in range(24)]]          # floor up to y=1.5
    R = 2.5
    for i in range(1, 25):
        a = math.radians(90 * i / 24)
        prof.append((1.5 + R * math.sin(a), R - R * math.cos(a)))           # curve up to (4.0, 2.5)
    prof += [(4.0, 2.5 + i * 0.5) for i in range(1, 14)]                     # wall up to z=9
    verts, faces = [], []
    for x in (-16.0, 16.0):
        verts += [(x, y, z) for y, z in prof]
    n = len(prof)
    for i in range(n - 1):
        faces.append((i, i + 1, n + i + 1, n + i))
    me = bpy.data.meshes.new('Cyc')
    me.from_pydata(verts, [], faces)
    me.update()
    m = bpy.data.objects.new('Cyc', me)
    bpy.context.scene.collection.objects.link(m)
    for poly in me.polygons:
        poly.use_smooth = True
    assign(m, mat('Cyc', color=(0.035, 0.037, 0.046), rough=0.5))

    key = area_light('Key', (0, -0.5, 6.0), (0, 0, 0), 5.0, 70, color=(0.9, 0.93, 1.0))
    look_at(key, (0, 2.8, 0.6))
    strip = area_light('Strip', (0, 1.6, 4.4), (0, 0, 0), 12.0, 45, size_y=0.15, color=(0.92, 0.95, 1.0))
    look_at(strip, (0, 4.0, 2.6))
    camera((0, -6.5, 1.5), (0, 3.0, 1.6), lens=35)
    render_to(os.path.join(OUT, 'A_backdrop.png'))


def grid_material():
    m = bpy.data.materials.new('Grid')
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new('ShaderNodeOutputMaterial')
    tc = nt.nodes.new('ShaderNodeTexCoord')
    brick = nt.nodes.new('ShaderNodeTexBrick')
    brick.offset = 0.0
    brick.squash = 1.0
    brick.inputs['Scale'].default_value = 1.0
    brick.inputs['Mortar Size'].default_value = 0.012
    brick.inputs['Mortar Smooth'].default_value = 0.4
    brick.inputs['Brick Width'].default_value = 1.0
    brick.inputs['Row Height'].default_value = 1.0
    brick.inputs['Color1'].default_value = (0, 0, 0, 1)
    brick.inputs['Color2'].default_value = (0, 0, 0, 1)
    brick.inputs['Mortar'].default_value = (1, 1, 1, 1)
    # distance fade: object-space Y (far = faded), radial falloff on X
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    fade_y = nt.nodes.new('ShaderNodeMapRange')
    fade_y.inputs['From Min'].default_value = 14
    fade_y.inputs['From Max'].default_value = -2
    fade_x = nt.nodes.new('ShaderNodeMapRange')
    absx = nt.nodes.new('ShaderNodeMath')
    absx.operation = 'ABSOLUTE'
    fade_x.inputs['From Min'].default_value = 12
    fade_x.inputs['From Max'].default_value = 2
    mul = nt.nodes.new('ShaderNodeMath')
    mul.operation = 'MULTIPLY'
    mul2 = nt.nodes.new('ShaderNodeMath')
    mul2.operation = 'MULTIPLY'
    em = nt.nodes.new('ShaderNodeEmission')
    em.inputs['Strength'].default_value = 3.0
    tr = nt.nodes.new('ShaderNodeBsdfTransparent')
    mix = nt.nodes.new('ShaderNodeMixShader')
    L = nt.links.new
    L(tc.outputs['Object'], brick.inputs['Vector'])
    L(tc.outputs['Object'], sep.inputs['Vector'])
    L(sep.outputs['Y'], fade_y.inputs['Value'])
    L(sep.outputs['X'], absx.inputs[0])
    L(absx.outputs[0], fade_x.inputs['Value'])
    L(brick.outputs['Fac'], mul.inputs[0])
    L(fade_y.outputs['Result'], mul.inputs[1])
    L(mul.outputs[0], mul2.inputs[0])
    L(fade_x.outputs['Result'], mul2.inputs[1])
    L(mul2.outputs[0], mix.inputs['Fac'])
    L(tr.outputs[0], mix.inputs[1])
    L(em.outputs[0], mix.inputs[2])
    L(mix.outputs[0], out.inputs['Surface'])
    return m


def plate_b(still):
    reset()
    setup_cycles(1920, 1080, samples=16, transparent=True, view='Standard')
    world((0, 0, 0), 0.0)
    bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 4, 0))
    p = bpy.context.object
    p.scale = (40, 40, 1)
    bpy.ops.object.transform_apply(scale=True)
    assign(p, grid_material())
    # cell = 1 unit in object space. Move the plane 1 unit toward camera over 60 frames.
    # Object-space coordinates move with the plane, so the fade must stay put: keep the plane
    # fixed and slide the texture instead via the Mapping of object coords is simpler:
    nt = p.active_material.node_tree
    mp = nt.nodes.new('ShaderNodeMapping')
    tc = [n for n in nt.nodes if n.type == 'TEX_COORD'][0]
    brick = [n for n in nt.nodes if n.type == 'TEX_BRICK'][0]
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    nt.links.new(mp.outputs['Vector'], brick.inputs['Vector'])
    for f, y in ((0, 0.0), (60, -1.0)):
        mp.inputs['Location'].default_value[1] = y
        mp.inputs['Location'].keyframe_insert('default_value', index=1, frame=f)
    for fc in _fcurves(p.active_material.node_tree):
        for kp in fc.keyframe_points:
            kp.interpolation = 'LINEAR'   # constant speed so the 60-frame loop is seamless
    camera((0, -4.0, 1.25), (0, 6.0, 0.0), lens=28)
    frames = [0] if still else range(60)
    for f in frames:
        bpy.context.scene.frame_set(f)
        render_to(os.path.join(OUT, 'B_grid', f'{f:04d}.png'))
        print(f'[render] grid {f}', flush=True)


def _fcurves(idblock):
    ad = idblock.animation_data
    if not ad or not ad.action:
        return []
    act = ad.action
    try:
        return list(act.fcurves)
    except AttributeError:   # Blender 5 slotted actions
        out = []
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out


def plate_c():
    reset()
    setup_cycles(1920, 1080, samples=48, transparent=True, view='Standard')
    world((0, 0, 0), 0.0)
    random.seed(7)
    spec = mat('Speck', color=(0, 0, 0), emission=(1, 1, 1), em_strength=30.0)
    for i in range(70):
        x = random.uniform(-3.2, 3.2)
        z = random.uniform(-1.8, 1.8)
        y = random.uniform(0.25, 1.4)
        # keep the centre box mostly clear: push specks toward the edges
        if abs(x) < 1.1 and abs(z) < 0.7:
            x *= 2.6
        bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(0.004, 0.012), location=(x * y / 1.4, y, z * y / 1.4))
        assign(bpy.context.object, spec)
    cam = camera((0, -1.0, 0), (0, 5, 0), lens=35)
    cam.data.dof.use_dof = True
    cam.data.dof.focus_distance = 8.0
    cam.data.dof.aperture_fstop = 0.6
    render_to(os.path.join(OUT, 'C_bokeh.png'))


if __name__ == '__main__':
    which = arg('plate', 'A')
    still = bool(arg('still', False))
    {'A': plate_a, 'B': lambda: plate_b(still), 'C': plate_c}[which]()
    write_json(os.path.join(OUT, 'meta.json'), {'A': 'A_backdrop.png', 'B': 'B_grid/0000-0059 (60f loop, 1 cell)', 'C': 'C_bokeh.png'})
