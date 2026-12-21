"""Three-role light rig: soft key (upper left), strip (one clean highlight down the can),
lilac rim/back light. Plus the gradient dusk sky."""
import os, bpy, math
from mathutils import Vector
from .common import *


def area(name, loc, target, size, energy, color=(1, 1, 1), size_y=None, c=None, parent=None, spread=None,
         cam_visible=False):
    L = bpy.data.lights.new(name, 'AREA')
    L.energy = energy; L.color = color[:3]
    if size_y:
        L.shape = 'RECTANGLE'; L.size = size; L.size_y = size_y
    else:
        L.shape = 'DISK'; L.size = size
    if spread is not None:
        L.spread = spread
    o = bpy.data.objects.new(name, L)
    o.location = loc
    link(o, c)
    look_at(o, target)
    if parent is not None:
        o.parent = parent
    o.visible_camera = cam_visible
    return o


def can_rig(c, name='RIG', target=(0, 0, 0.067), key=45.0, strip=26.0, rim=70.0, fill=4.0, front=-90.0,
            strip_side=1):
    """Lights are parented to an empty at the can centre; `front` = azimuth (deg) of the camera side."""
    rig = empty(name, target, c=c)
    a = math.radians(front)
    fwd = Vector((math.cos(a), math.sin(a), 0))          # toward camera
    right = Vector((-fwd.y, fwd.x, 0)) * -1               # camera right (camera looks along -fwd)
    T = Vector((0, 0, 0))
    lilac = hexc(PAL['glow'])[:3]
    out = {}
    out['key'] = area('LGT_Key', fwd * 0.42 - right * 0.48 + Vector((0, 0, 0.42)), T, 0.55, key,
                      (1.0, 0.95, 0.92), c=c, parent=None)
    out['strip'] = area('LGT_Strip', fwd * 0.40 + right * 0.26 * strip_side + Vector((0, 0, 0.02)), T, 0.035, strip,
                        (1, 1, 1), size_y=0.75, c=c)
    out['rim'] = area('LGT_Rim', -fwd * 0.50 + right * 0.30 + Vector((0, 0, 0.22)), T, 0.30, rim, lilac,
                      size_y=0.6, c=c)
    out['rim2'] = area('LGT_Rim2', -fwd * 0.48 - right * 0.36 + Vector((0, 0, 0.10)), T, 0.16, rim * 0.55, lilac,
                       size_y=0.5, c=c)
    out['fill'] = area('LGT_Fill', fwd * 0.6 + right * 0.5 + Vector((0, 0, -0.05)), T, 0.8, fill,
                       (0.75, 0.7, 1.0), c=c)
    for o in out.values():
        # objects were aimed at the origin; move the whole rig with its parent empty
        o.parent = rig
    out['rig'] = rig
    return out


def dusk_world(scene, strength=1.0, glow=1.0, gobo=0.0):
    """Gradient sky: near-black purple overhead -> lilac glow at the horizon (and a dark floor)."""
    w = bpy.data.worlds.new('WORLD_Dusk')
    if w.node_tree is None:
        w.use_nodes = True
    scene.world = w
    n, l = w.node_tree.nodes, w.node_tree.links
    n.clear()
    out = N(n, 'ShaderNodeOutputWorld', (600, 0))
    bg = N(n, 'ShaderNodeBackground', (400, 0)); bg.name = 'BG'
    tc = N(n, 'ShaderNodeTexCoord', (-800, 0))
    sep = N(n, 'ShaderNodeSeparateXYZ', (-600, 0)); l.new(tc.outputs['Generated'], sep.inputs[0])
    top, hor = hexc(PAL['bg']), hexc(PAL['glow'])
    mid = hexc('#3A2060')
    r = ramp(n, l, None, [(0.0, hexc('#07040C')), (0.47, hexc('#1B1030')), (0.497, tuple(x * glow for x in hor[:3]) + (1,)),
                           (0.535, mid), (0.66, hexc('#1E1236')), (1.0, top)], 'EASE')
    m = math_node(n, l, 'MULTIPLY_ADD', sep.outputs['Z'], 0.5, 0.5)
    l.new(m, r.inputs[0])
    cur = r.outputs[0]
    if gobo > 0:
        # soft leaf-shadow gobo: only on the low sky behind the set, drifting slowly
        nz = N(n, 'ShaderNodeTexNoise', (-600, -400)); nz.noise_dimensions = '4D'; nz.name = 'Gobo'
        sset(nz, Scale=7.0, Detail=2.5, Roughness=0.55, Distortion=0.6)
        mp = N(n, 'ShaderNodeMapping', (-780, -400)); mp.inputs['Scale'].default_value = (1.0, 1.0, 2.4)
        l.new(tc.outputs['Generated'], mp.inputs['Vector']); l.new(mp.outputs[0], nz.inputs['Vector'])
        frame_driver(w.node_tree, 'nodes["Gobo"].inputs["W"].default_value', 'frame/300.0')
        leaf = N(n, 'ShaderNodeMapRange', (-400, -400)); leaf.interpolation_type = 'SMOOTHSTEP'
        leaf.inputs['From Min'].default_value = 0.44; leaf.inputs['From Max'].default_value = 0.60
        leaf.inputs['To Min'].default_value = 1.0; leaf.inputs['To Max'].default_value = 1.0 - gobo
        l.new(nz.outputs[0], leaf.inputs['Value'])
        band = N(n, 'ShaderNodeMapRange', (-400, -650)); band.interpolation_type = 'SMOOTHSTEP'
        band.inputs['From Min'].default_value = 0.30; band.inputs['From Max'].default_value = 0.55
        band.inputs['To Min'].default_value = 0.0; band.inputs['To Max'].default_value = 1.0
        l.new(sep.outputs['Z'], band.inputs['Value'])
        fac = N(n, 'ShaderNodeMix', (-200, -500)); fac.data_type = 'FLOAT'
        l.new(band.outputs[0], fac.inputs[0]); l.new(leaf.outputs[0], fac.inputs[2]); fac.inputs[3].default_value = 1.0
        mul = N(n, 'ShaderNodeVectorMath', (0, -300)); mul.operation = 'SCALE'
        l.new(cur, mul.inputs[0]); l.new(fac.outputs[0], mul.inputs['Scale'])
        cur = mul.outputs[0]
    l.new(cur, bg.inputs['Color']); bg.inputs['Strength'].default_value = strength
    l.new(bg.outputs[0], out.inputs['Surface'])
    return w


def camera(name, lens, c=None, fstop=4.0, sensor=36.0):
    cam = bpy.data.cameras.new(name)
    cam.lens = lens; cam.sensor_width = sensor
    cam.clip_start = 0.01; cam.clip_end = 200
    # render_config.json 'fstop_mul' stops every lens down by the same factor (deeper focus, crisper props)
    cam.dof.use_dof = True; cam.dof.aperture_fstop = fstop * float(os.environ.get('MISFITS_FSTOP_MUL', 1.0)); cam.dof.aperture_blades = 7
    o = bpy.data.objects.new(name, cam)
    link(o, c)
    tgt = empty(name + '_target', c=c)
    foc = empty(name + '_focus', c=c)
    con = o.constraints.new('TRACK_TO'); con.target = tgt; con.track_axis = 'TRACK_NEGATIVE_Z'; con.up_axis = 'UP_Y'
    cam.dof.focus_object = foc
    return o, tgt, foc
