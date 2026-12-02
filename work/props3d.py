"""Soft-clay 3D props for the edit, rendered headless with bpy as PNGs with alpha.

Usage: python3 props3d.py <out_dir> [prop ...] [--samples N] [--size N]
Palette matches the edit: white clay, lavender, one violet accent, navy details.
"""
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

PAL = {
    'white': (0.80, 0.78, 0.93),
    'lav': (0.62, 0.52, 1.0),
    'violet': (0.19, 0.06, 0.86),
    'navy': (0.012, 0.014, 0.075),
    'mist': (0.80, 0.76, 1.0),
    'screen': (0.72, 0.62, 1.0),
}


def reset(size, samples):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.max_bounces = 6
    sc.render.resolution_x = size
    sc.render.resolution_y = size
    sc.render.film_transparent = True
    sc.render.image_settings.file_format = 'PNG'
    sc.render.image_settings.color_mode = 'RGBA'
    try:
        sc.view_settings.view_transform = 'Khronos PBR Neutral'
    except TypeError:
        sc.view_settings.view_transform = 'Standard'
    sc.view_settings.look = 'None'
    sc.render.threads_mode = 'AUTO'
    world = bpy.data.worlds.new('W')
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (0.93, 0.90, 1.0, 1)
    bg.inputs[1].default_value = 0.42
    return sc


def mat(name, color, rough=0.42, metallic=0.0, emit=None, coat=0.25, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*color, 1)
    b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = coat
        b.inputs['Coat Roughness'].default_value = 0.2
    if sss and 'Subsurface Weight' in b.inputs:
        b.inputs['Subsurface Weight'].default_value = sss
        b.inputs['Subsurface Radius'].default_value = (0.6, 0.4, 0.9)
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1)
        b.inputs['Emission Strength'].default_value = emit[1]
    return m


def screen_mat():
    """Glossy display: vertical violet → lavender → pink gradient with a soft glow."""
    m = bpy.data.materials.new('MAT_Screen')
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes['Principled BSDF']
    tc = nt.nodes.new('ShaderNodeTexCoord')
    sep = nt.nodes.new('ShaderNodeSeparateXYZ')
    ramp = nt.nodes.new('ShaderNodeValToRGB')
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[0].color = (0.30, 0.14, 0.92, 1)
    ramp.color_ramp.elements[1].position = 1.0
    ramp.color_ramp.elements[1].color = (0.86, 0.66, 1.0, 1)
    mid = ramp.color_ramp.elements.new(0.55)
    mid.color = (0.52, 0.36, 1.0, 1)
    nt.links.new(tc.outputs['Generated'], sep.inputs[0])
    nt.links.new(sep.outputs['Z'], ramp.inputs[0])
    nt.links.new(ramp.outputs[0], b.inputs['Base Color'])
    nt.links.new(ramp.outputs[0], b.inputs['Emission Color'])
    b.inputs['Emission Strength'].default_value = 0.35
    b.inputs['Roughness'].default_value = 0.18
    if 'Coat Weight' in b.inputs:
        b.inputs['Coat Weight'].default_value = 1.0
    return m


def mats():
    return {
        'white': mat('MAT_White', PAL['white'], 0.45),
        'lav': mat('MAT_Lav', PAL['lav'], 0.4),
        'violet': mat('MAT_Violet', PAL['violet'], 0.32, coat=0.5),
        'navy': mat('MAT_Navy', PAL['navy'], 0.35, coat=0.5),
        'mist': mat('MAT_Mist', PAL['mist'], 0.5),
        'screen': screen_mat(),
        'matte': mat('MAT_Matte', (0.80, 0.78, 0.90), 0.85, coat=0.0),
    }


def smooth(o, level=2, bevel=None):
    bpy.context.view_layer.objects.active = o
    if bevel:
        bv = o.modifiers.new('Bevel', 'BEVEL')
        bv.width = bevel
        bv.segments = 6
        bv.limit_method = 'ANGLE'
    if level:
        ss = o.modifiers.new('Sub', 'SUBSURF')
        ss.levels = level
        ss.render_levels = level
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def box(name, size, loc, m, bevel=0.1, rot=(0, 0, 0), level=0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = size
    bpy.ops.object.transform_apply(scale=True)
    o.data.materials.append(m)
    return smooth(o, level, bevel)


def sphere(name, r, loc, m, scale=(1, 1, 1), rot=(0, 0, 0)):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=loc, segments=48, ring_count=24, rotation=rot)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.data.materials.append(m)
    for p in o.data.polygons:
        p.use_smooth = True
    return o


def cyl(name, r, h, loc, m, rot=(0, 0, 0), bevel=0.02):
    bpy.ops.mesh.primitive_cylinder_add(radius=r, depth=h, location=loc, rotation=rot, vertices=64)
    o = bpy.context.object
    o.name = name
    o.data.materials.append(m)
    return smooth(o, 0, bevel)


def capsule(name, r, a, b, m):
    """Rounded limb between two points."""
    a, b = Vector(a), Vector(b)
    d = b - a
    mid = (a + b) / 2
    rot = d.to_track_quat('Z', 'Y').to_euler()
    o = cyl(name, r, d.length, mid, m, rot=rot, bevel=0)
    for i, p in enumerate((a, b)):
        s = sphere(f'{name}_cap{i}', r, p, m)
        s.parent = o
        s.matrix_parent_inverse = o.matrix_world.inverted()
    return o


def camera_and_lights(sc, target=(0, 0, 0), dist=7.2, elev=18, azim=-28, lens=70):
    e, a = math.radians(elev), math.radians(azim)
    loc = Vector(target) + Vector((dist * math.cos(e) * math.sin(a), -dist * math.cos(e) * math.cos(a), dist * math.sin(e)))
    cam_d = bpy.data.cameras.new('CAM')
    cam_d.lens = lens
    cam = bpy.data.objects.new('CAM_Main', cam_d)
    sc.collection.objects.link(cam)
    cam.location = loc
    cam.rotation_euler = (Vector(target) - loc).to_track_quat('-Z', 'Y').to_euler()
    sc.camera = cam

    def area(name, loc, size, power, color=(1, 1, 1)):
        d = bpy.data.lights.new(name, 'AREA')
        d.size = size
        d.energy = power
        d.color = color
        o = bpy.data.objects.new(name, d)
        sc.collection.objects.link(o)
        o.location = loc
        o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()

    area('LGT_Key', (-3.5, -4.5, 5.5), 6, 520, (1, 0.97, 1))
    area('LGT_Fill', (4.5, -3.5, 2.0), 7, 150, (0.86, 0.84, 1))
    area('LGT_Rim', (1.5, 4.5, 4.0), 5, 420, (0.80, 0.70, 1))


# ---------------------------------------------------------------- props

def prop_phone(M):
    box('Body', (1.5, 0.16, 3.1), (0, 0, 0), M['white'], bevel=0.2)
    box('Screen', (1.36, 0.02, 2.94), (0, -0.085, 0), M['screen'], bevel=0.16)
    box('Island', (0.42, 0.03, 0.11), (0, -0.1, 1.28), M['navy'], bevel=0.05)
    box('BtnR', (0.03, 0.08, 0.42), (0.76, 0, 0.55), M['lav'], bevel=0.012)
    box('BtnL', (0.03, 0.08, 0.26), (-0.76, 0, 0.75), M['lav'], bevel=0.012)
    # floating UI cards on the screen
    box('Card1', (1.0, 0.03, 0.5), (0, -0.14, 0.55), M['white'], bevel=0.09)
    box('Card2', (0.72, 0.03, 0.32), (-0.14, -0.14, -0.05), M['violet'], bevel=0.08)
    box('Card3', (1.0, 0.03, 0.28), (0, -0.14, -0.55), M['white'], bevel=0.08)
    return dict(target=(0, 0, 0), dist=8.4, elev=10, azim=-24)


def prop_controller(M):
    body = box('Body', (2.5, 0.72, 1.15), (0, 0, 0.12), M['white'], bevel=0.34)
    for sx in (-1, 1):
        g = sphere(f'Grip{sx}', 0.62, (sx * 1.18, 0.0, -0.42), M['white'], scale=(0.86, 0.72, 1.3), rot=(0, sx * -0.36, 0))
        g.parent = body
    # d-pad
    box('PadH', (0.52, 0.12, 0.17), (-0.82, -0.36, 0.26), M['navy'], bevel=0.04)
    box('PadV', (0.17, 0.12, 0.52), (-0.82, -0.36, 0.26), M['navy'], bevel=0.04)
    # buttons
    for i, (dx, dz) in enumerate(((0.2, 0), (-0.2, 0), (0, 0.2), (0, -0.2))):
        cyl(f'Btn{i}', 0.1, 0.1, (0.82 + dx, -0.37, 0.26 + dz), M['violet'] if i != 1 else M['lav'], rot=(math.pi / 2, 0, 0), bevel=0.02)
    # sticks
    for sx in (-1, 1):
        cyl(f'StickBase{sx}', 0.2, 0.06, (sx * 0.36, -0.37, -0.12), M['mist'], rot=(math.pi / 2, 0, 0), bevel=0.02)
        sphere(f'Stick{sx}', 0.16, (sx * 0.36, -0.46, -0.12), M['navy'], scale=(1, 0.6, 1))
    box('Bar', (0.5, 0.05, 0.07), (0, -0.365, 0.42), M['lav'], bevel=0.03)
    return dict(target=(0, 0, -0.1), dist=8.2, elev=16, azim=-22)


def prop_monitor(M):
    box('Frame', (3.1, 0.16, 1.95), (0, 0, 0.55), M['white'], bevel=0.14)
    box('Screen', (2.9, 0.02, 1.74), (0, -0.085, 0.57), M['screen'], bevel=0.1)
    box('Win', (1.5, 0.03, 0.9), (-0.45, -0.12, 0.68), M['white'], bevel=0.08)
    box('WinBar', (0.8, 0.03, 0.2), (0.85, -0.12, 0.2), M['violet'], bevel=0.07)
    cyl('Neck', 0.11, 0.7, (0, 0.05, -0.72), M['mist'])
    cyl('Foot', 0.7, 0.09, (0, 0.05, -1.08), M['white'], bevel=0.04)
    return dict(target=(0, 0, 0.05), dist=8.6, elev=10, azim=-24)


def prop_console(M):
    """A generic rounded console slab — deliberately not any real product shape."""
    box('Slab', (1.9, 1.5, 0.52), (0, 0, 0), M['white'], bevel=0.2)
    box('Stripe', (1.92, 0.07, 0.08), (0, -0.74, 0.05), M['violet'], bevel=0.03)
    cyl('Light', 0.07, 0.03, (0.72, -0.76, -0.1), M['screen'], rot=(math.pi / 2, 0, 0), bevel=0.01)
    box('Slot', (0.6, 0.03, 0.04), (-0.45, -0.76, -0.1), M['navy'], bevel=0.015)
    return dict(target=(0, 0, 0), dist=7.2, elev=24, azim=-32)


def _figure(M, body, limb, joint, thick=0.13, head=0.42, offset=(0, 0, 0)):
    ox, oy, oz = offset
    P = lambda x, y, z: (x + ox, y + oy, z + oz)
    sphere('Head', head, P(0, 0, 1.62), body)
    capsule('Torso', thick * 1.25, P(0, 0, 1.05), P(0, 0, 0.25), body)
    capsule('ArmL', thick, P(-0.18, 0, 0.98), P(-0.78, -0.05, 0.42), limb)
    capsule('ArmR', thick, P(0.18, 0, 0.98), P(0.82, -0.1, 1.28), limb)
    capsule('LegL', thick, P(-0.1, 0, 0.22), P(-0.42, 0, -0.9), limb)
    capsule('LegR', thick, P(0.1, 0, 0.22), P(0.42, 0, -0.9), limb)
    for i, p in enumerate((P(-0.78, -0.05, 0.42), P(0.82, -0.1, 1.28), P(-0.42, 0, -0.9), P(0.42, 0, -0.9))):
        sphere(f'Joint{i}', thick * 1.35, p, joint)


def prop_stickman(M):
    _figure(M, M['white'], M['white'], M['violet'])
    cyl('Base', 0.95, 0.1, (0, 0, -1.1), M['mist'], bevel=0.04)
    return dict(target=(0, 0, 0.35), dist=8.6, elev=10, azim=-22)


def prop_blockout(M):
    """Stickman next to plain boxes: the 'kathputli + boxes' blockout stage."""
    _figure(M, M['white'], M['white'], M['violet'], offset=(-1.25, -0.5, 0))
    box('B1', (1.0, 1.0, 2.3), (0.35, 0.3, 0.05), M['matte'], bevel=0.015)
    box('B2', (1.1, 1.0, 1.3), (1.45, 0.1, -0.45), M['matte'], bevel=0.015)
    box('B3', (0.8, 0.8, 3.0), (1.2, 1.3, 0.4), M['matte'], bevel=0.015)
    box('Ground', (4.3, 3.3, 0.14), (0.1, 0.3, -1.17), M['mist'], bevel=0.3)
    return dict(target=(0.1, 0.3, 0.2), dist=11.2, elev=20, azim=-30)


def prop_city(M):
    """Same layout, finished: rounded buildings with windows — the 'curve everything' stage."""
    _figure(M, M['lav'], M['white'], M['violet'], thick=0.17, head=0.46, offset=(-1.25, -0.5, 0))

    def tower(name, size, loc, m):
        box(name, size, loc, m, bevel=0.16)
        w, d, h = size
        rows = max(2, int(h / 0.52))
        for r in range(rows):
            for c in (-1, 1):
                z = loc[2] - h / 2 + 0.38 + r * ((h - 0.6) / max(rows - 1, 1))
                box(f'{name}_w{r}{c}', (w * 0.26, 0.04, 0.2), (loc[0] + c * w * 0.22, loc[1] - d / 2 - 0.005, z), M['violet'], bevel=0.035)

    tower('T1', (1.0, 1.0, 2.3), (0.35, 0.3, 0.05), M['white'])
    tower('T2', (1.1, 1.0, 1.3), (1.45, 0.1, -0.45), M['lav'])
    tower('T3', (0.8, 0.8, 3.0), (1.2, 1.3, 0.4), M['white'])
    sphere('Tree', 0.36, (1.85, -0.95, -0.5), M['violet'], scale=(1, 1, 1.15))
    cyl('Trunk', 0.06, 0.5, (1.85, -0.95, -0.9), M['navy'])
    box('Ground', (4.3, 3.3, 0.14), (0.1, 0.3, -1.17), M['mist'], bevel=0.3)
    return dict(target=(0.1, 0.3, 0.2), dist=11.2, elev=20, azim=-30)


def prop_clay(M):
    """Chunky clay character: the 'clay version' the creator made before the 3D model."""
    clay = mat('MAT_Clay', (0.80, 0.74, 0.96), 0.7, coat=0.05, sss=0.15)
    sphere('Head', 0.62, (0, 0, 1.45), clay, scale=(1, 0.95, 0.98))
    sphere('Hair', 0.64, (0, 0.06, 1.62), M['navy'], scale=(1.02, 0.98, 0.72))
    sphere('Body', 0.62, (0, 0, 0.4), M['violet'], scale=(0.92, 0.72, 1.12))
    for sx in (-1, 1):
        capsule(f'Arm{sx}', 0.17, (sx * 0.5, 0, 0.75), (sx * 0.86, -0.05, 0.1), M['violet'])
        sphere(f'Hand{sx}', 0.2, (sx * 0.88, -0.06, 0.02), clay)
        capsule(f'Leg{sx}', 0.2, (sx * 0.26, 0, -0.15), (sx * 0.3, 0, -0.82), M['navy'])
        sphere(f'Shoe{sx}', 0.26, (sx * 0.3, -0.1, -0.95), M['white'], scale=(1, 1.35, 0.7))
        sphere(f'Eye{sx}', 0.07, (sx * 0.2, -0.56, 1.48), M['navy'])
    cyl('Base', 1.0, 0.1, (0, 0, -1.16), M['mist'], bevel=0.04)
    return dict(target=(0, 0, 0.35), dist=8.6, elev=10, azim=-22)


def prop_bug(M):
    sphere('Shell', 0.95, (0, 0, 0), M['violet'], scale=(1, 1.22, 0.62))
    sphere('Head', 0.44, (0, -1.08, -0.08), M['navy'], scale=(1, 0.9, 0.8))
    sphere('Seam', 0.96, (0, 0, 0), M['navy'], scale=(0.022, 1.225, 0.625))
    for sx, y, z in ((-1, -0.3, 0.42), (1, -0.3, 0.42), (-1, 0.45, 0.36), (1, 0.45, 0.36)):
        sphere(f'Dot{sx}{y}', 0.15, (sx * 0.42, y, z), M['white'], scale=(1, 1, 0.5))
    for sx in (-1, 1):
        for i, y in enumerate((-0.55, 0.05, 0.65)):
            capsule(f'Leg{sx}{i}', 0.055, (sx * 0.7, y, -0.25), (sx * 1.3, y + (i - 1) * 0.22, -0.58), M['navy'])
        capsule(f'Ant{sx}', 0.04, (sx * 0.16, -1.36, 0.1), (sx * 0.42, -1.78, 0.42), M['navy'])
        sphere(f'AntTip{sx}', 0.08, (sx * 0.42, -1.78, 0.42), M['lav'])
        sphere(f'Eye{sx}', 0.09, (sx * 0.2, -1.4, 0.05), M['white'])
    return dict(target=(0, -0.2, 0), dist=8.0, elev=44, azim=-28)


def prop_shield(M):
    import bmesh
    pts = [(0, 1.5), (0.5, 1.36), (1.2, 1.12), (1.22, 0.35), (1.05, -0.45), (0.62, -1.1), (0, -1.55)]
    outline = pts + [(-x, y) for x, y in reversed(pts[1:-1])]

    def shield(name, scale, y, depth, m):
        me = bpy.data.meshes.new(name)
        bm = bmesh.new()
        vs = [bm.verts.new((x * scale, 0, z * scale)) for x, z in outline]
        bm.faces.new(vs)
        r = bmesh.ops.extrude_face_region(bm, geom=bm.faces[:])
        bmesh.ops.translate(bm, vec=(0, depth, 0), verts=[e for e in r['geom'] if isinstance(e, bmesh.types.BMVert)])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
        o = bpy.data.objects.new(name, me)
        bpy.context.scene.collection.objects.link(o)
        o.location = (0, y, 0)
        o.data.materials.append(m)
        smooth(o, 2, 0.12)
        return o

    shield('Outer', 1.0, -0.2, 0.4, M['white'])
    shield('Inner', 0.8, -0.3, 0.12, M['violet'])
    # lock
    box('LockBody', (0.72, 0.16, 0.58), (0, -0.4, -0.22), M['white'], bevel=0.11)
    bpy.ops.mesh.primitive_torus_add(major_radius=0.24, minor_radius=0.065, location=(0, -0.4, 0.14), rotation=(math.pi / 2, 0, 0), major_segments=48, minor_segments=16)
    t = bpy.context.object
    t.data.materials.append(M['white'])
    for p in t.data.polygons:
        p.use_smooth = True
    cyl('Key', 0.075, 0.05, (0, -0.49, -0.18), M['navy'], rot=(math.pi / 2, 0, 0), bevel=0.01)
    box('KeySlot', (0.05, 0.05, 0.2), (0, -0.49, -0.3), M['navy'], bevel=0.015)
    return dict(target=(0, 0, 0), dist=8.4, elev=8, azim=-20)


PROPS = {
    'phone': prop_phone,
    'controller': prop_controller,
    'monitor': prop_monitor,
    'console': prop_console,
    'stickman': prop_stickman,
    'blockout': prop_blockout,
    'city': prop_city,
    'clay': prop_clay,
    'bug': prop_bug,
    'shield': prop_shield,
}


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    opts = dict(a[2:].split('=') for a in sys.argv[1:] if a.startswith('--'))
    out = Path(args[0])
    out.mkdir(parents=True, exist_ok=True)
    names = args[1:] or list(PROPS)
    samples = int(opts.get('samples', 96))
    size = int(opts.get('size', 1100))
    for n in names:
        sc = reset(size, samples)
        cam = PROPS[n](mats())
        camera_and_lights(sc, **cam)
        sc.render.filepath = str(out / f'{n}.png')
        bpy.ops.render.render(write_still=True)
        print('rendered', n, flush=True)


if __name__ == '__main__':
    main()
