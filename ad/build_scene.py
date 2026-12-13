"""Phase 1: the PULSE world. Everything is 3D: floor, fog, lights, controllers, console.
World: metres, Z up. The camera looks roughly along +Y; hero objects float above the origin.

build(colourways=('black',), console=False) -> dict with objects/lights so animate.py / render.py can drive them.
"""
import bpy, os, sys, math, warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build_controller as bc, build_console as bk, materials as mt

BG = (0.0021, 0.0027, 0.0048)       # #07090F linear
COOL = (0.80, 0.90, 1.0)
BLUE_L = (0.10, 0.33, 1.0)          # brighter #1B5CFF for lamps
MAGENTA = (1.0, 0.07, 0.30)


def setup_render(res=(960, 540), samples=64, fog=True):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'
    sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.02
    sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 2; sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 2; sc.cycles.volume_bounces = 0; sc.cycles.transparent_max_bounces = 4
    sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    sc.cycles.sample_clamp_indirect = 6.0
    try:
        sc.cycles.volume_step_rate = 4.0
    except Exception:
        pass
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.render.fps = 30
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.view_settings.exposure = 0.0
    sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.color_mode = 'RGB'
    sc.render.use_persistent_data = True
    w = bpy.data.worlds.new('World'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (*BG, 1); w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    return sc


def area(name, loc, target, size, power, col=COOL, cam_vis=False, spread=None):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size, l.size_y = size; l.energy = power; l.color = col
    if spread is not None: l.spread = spread
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    o.visible_camera = cam_vis
    return o


def build_floor(size=14.0):
    me = bpy.data.meshes.new('floor')
    s = size / 2; me.from_pydata([(-s, -s, 0), (s, -s, 0), (s, s, 0), (-s, s, 0)], [], [(0, 1, 2, 3)]); me.update()
    o = bpy.data.objects.new('FLOOR', me); bpy.context.scene.collection.objects.link(o)
    me.materials.append(mt.floor_material())
    return o


def build_fog(size=(7.0, 9.0, 2.6), density=0.022):
    bpy.ops.mesh.primitive_cube_add(size=1.0)
    o = bpy.context.active_object; o.name = 'FOG'
    o.scale = size; o.location = (0, 1.0, size[2] / 2 + 0.002)
    o.data.materials.append(mt.fog_material(density)); o.display_type = 'WIRE'
    o.visible_shadow = False
    return o


def place_controller(cw, loc=(0, 0, 0.19), tilt=68.0, yaw=0.0, roll=0.0):
    O = bc.build_controller('DS_' + cw)
    mt.apply_controller(O, cw)
    r = O['root']; r.location = loc; r.rotation_euler = (math.radians(tilt), math.radians(roll), math.radians(yaw))
    # the light bar as a real light source: two small blue lamps just in front of the strips
    lamps = []
    for sx in (-1, 1):
        l = bpy.data.lights.new(f'DS_{cw}_barlamp', 'POINT'); l.energy = 0.05; l.color = BLUE_L; l.shadow_soft_size = 0.012
        lo = bpy.data.objects.new(f'DS_{cw}_barlamp{"LR"[sx > 0]}', l); bpy.context.scene.collection.objects.link(lo); lo.visible_glossy = False
        lo.parent = r; lo.location = (sx * 0.0305, 0.034, 0.030)
        lamps.append(lo)
    O['lamps'] = lamps
    return O


# per-colourway light tuning: (key W, rim W, top W, fill W). Black needs much more, white much less.
TUNE = {'black': dict(key=16, rim=13, top=9, fill=1.5), 'white': dict(key=4.6, rim=5, top=1.4, fill=0.3),
        'red': dict(key=8, rim=8, top=3.5, fill=0.6, back=6), 'console': dict(key=6.5, rim=4.5, top=2.2, fill=0.4, back=1.6, side=-1)}


def build_lights(cw='black', centre=(0, 0, 0.19), scale=1.0):
    t = TUNE[cw]; c = Vector(centre); k = scale; sd = t.get('side', 1)
    L = {}
    L['key'] = area('LGT_Key', c + Vector((-0.55 * sd, -0.75, 0.75)) * k, c, (0.9 * k, 0.7 * k), t['key'] * k * k, (1.0, 0.98, 0.96) if cw == 'console' else COOL)
    L['fill'] = area('LGT_Fill', c + Vector((0.8 * sd, -0.6, 0.05)) * k, c, (0.6 * k, 0.6 * k), t['fill'] * k * k, (0.55, 0.7, 1.0))
    rimR_col = MAGENTA if cw == 'red' else BLUE_L
    L['rimL'] = area('LGT_Rim_L', c + Vector((-0.72, 0.50, 0.25)) * k, c, (0.07 * k, 0.9 * k), t['rim'] * k * k, BLUE_L if cw != 'red' else (1.0, 0.16, 0.12), spread=math.radians(120))
    L['rimR'] = area('LGT_Rim_R', c + Vector((0.72, 0.50, 0.25)) * k, c, (0.07 * k, 0.9 * k), t['rim'] * k * k, rimR_col, spread=math.radians(120))
    bd_col = (0.75, 0.05, 0.16) if cw == 'red' else (0.10, 0.30, 1.0)
    L['backdrop'] = area('LGT_Backdrop', (0, 5.5, 0.85 * k), (0, 0, 0.3), (9.0, 1.1 * k), t.get('back', 9) * k, bd_col)
    L['top'] = area('LGT_Top_Strip', c + Vector((0.0, 0.10, 0.62)) * k, c, (1.1 * k, 0.10 * k), t['top'] * k * k, COOL)
    return L


def camera(name, loc, target, lens=50, fstop=4.0, focus=None):
    cd = bpy.data.cameras.new(name); cd.lens = lens; cd.sensor_width = 36; cd.clip_start = 0.01; cd.clip_end = 60
    o = bpy.data.objects.new(name, cd); bpy.context.scene.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if fstop:
        cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop; cd.dof.focus_distance = (Vector(focus) - Vector(loc)).length if focus else d.length
    return o


def set_ring(i, age, amp, cx=0.0, cy=0.0):
    nt = mt.floor_material().node_tree
    nt.nodes[f'RING{i}_AGE'].outputs[0].default_value = age; nt.nodes[f'RING{i}_AMP'].outputs[0].default_value = amp
    nt.nodes['RING_CX'].outputs[0].default_value = cx; nt.nodes['RING_CY'].outputs[0].default_value = cy


def new_scene(res=(960, 540), samples=64):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bc._MESH.clear(); mt._M.clear()
    return setup_render(res, samples)
