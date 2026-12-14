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


def build_floor(size=22.0):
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



# ---------------------------------------------------------------------------------------------- background set
BG_CENTRE = (0.0, 1.2)              # the pillar ring is centred between the hero and the console
ARCH = dict(loc=(0.0, 3.75, 0.0), r=0.86)


def bg_material():
    """emissive set pieces. Each object carries custom properties read by Attribute nodes:
      bg_a 0..1 = where it sits in the chase (0 = centre back, 1 = behind the camera), bg_k = its own gain, bg_w = white accent.
    Value nodes: BG_BASE (idle level), BG_AMP + BG_WAVE (a bright front that runs through bg_a on every beat),
    BG_MIX (0..1 colour sweep from BG_COLA to BG_COLB, the back of the set changes first)."""
    if 'MAT_bg' in mt._M: return mt._M['MAT_bg']
    m = bpy.data.materials.new('MAT_bg'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    N = lambda typ, **kw: mt._n(nt, typ, (0, 0), **kw)
    V = {}
    for k, v in dict(BASE=1.0, AMP=0.0, WAVE=-1.0, MIX=0.0).items():
        n = N('ShaderNodeValue'); n.name = n.label = 'BG_' + k; n.outputs[0].default_value = v; V[k] = n.outputs[0]
    C = {}
    for k, v in dict(COLA=(0.02, 0.13, 1.0), COLB=(1.0, 0.03, 0.14)).items():
        n = N('ShaderNodeRGB'); n.name = n.label = 'BG_' + k; n.outputs[0].default_value = (*v, 1); C[k] = n.outputs[0]

    def A(name):
        n = N('ShaderNodeAttribute'); n.attribute_type = 'OBJECT'; n.attribute_name = name; return n.outputs['Fac']

    def M(op, a, b=None):
        n = N('ShaderNodeMath', operation=op)
        for i, x in enumerate((a, b)):
            if x is None: continue
            if isinstance(x, (int, float)): n.inputs[i].default_value = x
            else: nt.links.new(x, n.inputs[i])
        return n.outputs[0]
    a, k, w = A('bg_a'), A('bg_k'), A('bg_w')
    d = M('DIVIDE', M('SUBTRACT', a, V['WAVE']), 0.15)
    front = M('POWER', 2.718, M('MULTIPLY', M('MULTIPLY', d, d), -1.0))
    strength = M('MULTIPLY', k, M('ADD', V['BASE'], M('MULTIPLY', V['AMP'], front)))
    mixf = N('ShaderNodeClamp'); nt.links.new(M('SUBTRACT', M('MULTIPLY', V['MIX'], 1.7), M('MULTIPLY', a, 0.7)), mixf.inputs['Value'])
    col = N('ShaderNodeMix', data_type='RGBA'); nt.links.new(mixf.outputs[0], col.inputs[0]); nt.links.new(C['COLA'], col.inputs[6]); nt.links.new(C['COLB'], col.inputs[7])
    acc = N('ShaderNodeMix', data_type='RGBA'); nt.links.new(w, acc.inputs[0]); nt.links.new(col.outputs[2], acc.inputs[6]); acc.inputs[7].default_value = (0.72, 0.84, 1.0, 1)
    em = N('ShaderNodeEmission'); nt.links.new(acc.outputs[2], em.inputs['Color']); nt.links.new(strength, em.inputs['Strength'])
    out = N('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0], out.inputs['Surface'])
    mt._M['MAT_bg'] = m; return m


def build_background(n=44, seed=11):
    """ring of thin light pillars around the whole set + a half ring ("pulse arch") standing on the floor behind
    the hero and the console; the mirror floor completes it to a full ring that ripples with every beat.
    Camera and glossy rays only: the set dresses the frame and the reflections, it does not relight the product."""
    import random
    rnd = random.Random(seed); mat = bg_material(); objs = []

    def finish(o, a, k, w):
        o['bg_a'] = float(a); o['bg_k'] = float(k); o['bg_w'] = float(w)
        o.data.materials.append(mat)
        o.visible_diffuse = False; o.visible_volume_scatter = False; o.visible_shadow = False; o.visible_transmission = False
        objs.append(o)
    for i in range(n):
        th = 2 * math.pi * (i + rnd.uniform(-0.32, 0.32)) / n
        r = rnd.uniform(4.7, 6.4); h = rnd.uniform(1.3, 3.8); wdt = rnd.uniform(0.016, 0.036)
        off = (th - math.pi / 2 + math.pi) % (2 * math.pi) - math.pi
        if abs(off) < 0.25: th = math.pi / 2 + math.copysign(0.25 + abs(off) * 0.6, off if off else 1)   # keep the arch clear: nothing right behind it
        x, y = BG_CENTRE[0] + r * math.cos(th), BG_CENTRE[1] + r * math.sin(th)
        z0 = rnd.choice((0.0, 0.0, 0.0, rnd.uniform(0.3, 1.2)))                       # most stand on the floor, some hang
        bpy.ops.mesh.primitive_cube_add(size=1.0); o = bpy.context.active_object; o.name = 'BG_pillar_%02d' % i
        o.scale = (wdt, wdt, h); o.location = (x, y, z0 + h / 2); o.rotation_euler = (0, 0, th)
        da = abs((math.degrees(th) - 90.0 + 180.0) % 360.0 - 180.0) / 180.0       # 0 = centre back (+Y), 1 = behind the camera
        finish(o, da, rnd.uniform(0.4, 1.1), 0.6 if i % 9 == 4 else 0.0)
    for j, (dr, minor, k) in enumerate(((0.0, 0.0075, 1.7), (0.13, 0.003, 0.8))):       # the arch: a bold ring and a hairline outside it
        bpy.ops.mesh.primitive_torus_add(major_radius=ARCH['r'] + dr, minor_radius=minor, major_segments=160, minor_segments=8)
        o = bpy.context.active_object; o.name = 'BG_arch_%d' % j; o.location = ARCH['loc']; o.rotation_euler = (math.radians(90), 0, 0)
        finish(o, 0.0, k, 0.35)
    return objs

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
