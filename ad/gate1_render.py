"""Gate 1: close-up mesh (clay) renders of the assets. usage: python3 gate1_render.py controller|console [views...]"""
import bpy, sys, os, math
from mathutils import Vector
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
OUT = os.path.join(HERE, 'out', 'gate1'); os.makedirs(OUT, exist_ok=True)


def mat(name, col, rough, emit=None, metallic=0.0):
    m = bpy.data.materials.new(name); m.use_nodes = True
    b = m.node_tree.nodes['Principled BSDF']
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    b.inputs['Metallic'].default_value = metallic
    if emit:
        b.inputs['Emission Color'].default_value = (*emit[0], 1); b.inputs['Emission Strength'].default_value = emit[1]
    return m


def setup(res=(960, 540), samples=64):
    sc = bpy.context.scene
    sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True; sc.cycles.adaptive_threshold = 0.03
    sc.cycles.use_denoising = True; sc.cycles.denoiser = 'OPENIMAGEDENOISE'
    sc.cycles.max_bounces = 6
    sc.render.resolution_x, sc.render.resolution_y = res; sc.render.resolution_percentage = 100
    sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'
    sc.render.image_settings.file_format = 'PNG'
    w = bpy.data.worlds.new('W'); sc.world = w; w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0.02, 0.022, 0.028, 1)
    w.node_tree.nodes['Background'].inputs[1].default_value = 1.0
    return sc


def area(name, loc, target, size, power, col=(1, 1, 1)):
    l = bpy.data.lights.new(name, 'AREA'); l.shape = 'RECTANGLE'; l.size = size[0]; l.size_y = size[1]; l.energy = power; l.color = col
    o = bpy.data.objects.new(name, l); bpy.context.scene.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    return o


def cam(name, loc, target, lens=85, fstop=None):
    c = bpy.data.cameras.new(name); c.lens = lens; c.sensor_width = 36; c.clip_start = 0.005
    o = bpy.data.objects.new(name, c); bpy.context.scene.collection.objects.link(o); o.location = loc
    d = Vector(target) - Vector(loc); o.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()
    if fstop:
        c.dof.use_dof = True; c.dof.focus_distance = d.length; c.dof.aperture_fstop = fstop
    return o


def render(sc, camo, name):
    sc.camera = camo; sc.render.filepath = os.path.join(OUT, name + '.png')
    bpy.ops.render.render(write_still=True); print('WROTE', sc.render.filepath)


def controller(views):
    import build_controller as bc
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = setup()
    O = bc.build_controller('DS')
    clay = mat('clay', (0.55, 0.55, 0.56), 0.45); dark = mat('clay_dark', (0.12, 0.12, 0.13), 0.3)
    mid = mat('clay_mid', (0.3, 0.3, 0.32), 0.4); glow = mat('glow', (0.05, 0.2, 1), 0.3, ((0.1, 0.36, 1.0), 6.0))
    symm = mat('sym', (0.9, 0.9, 0.9), 0.5)
    for k, o in O.items():
        if o.type != 'MESH': continue
        m = clay
        if k in ('core', 'L1', 'R1', 'L2', 'R2', 'mute', 'ps_button') or k.startswith('stick'): m = dark
        if k in ('lightbar', 'leds'): m = glow
        if k.startswith('sym_'): m = symm
        if k in ('holes', 'usbc'): m = mat('hole', (0.005, 0.005, 0.005), 0.9)
        if k.startswith('btn_') or k.startswith('dpad_') or k in ('create', 'options', 'touchpad'): m = mid if k != 'touchpad' else clay
        o.data.materials.clear(); o.data.materials.append(m)
    # model frame (x right, y up, z to player) -> world (x, -z... ) : stand it up facing -Y
    O['root'].rotation_euler = (math.pi / 2, 0, 0)
    W = lambda x, y, z: (x, -z, y)            # model coords -> world coords
    area('key', W(0.25, 0.35, 0.5), (0, 0, 0), (0.5, 0.5), 22)
    area('fill', W(-0.4, -0.1, 0.3), (0, 0, 0), (0.4, 0.4), 6, (0.8, 0.88, 1))
    area('rim', W(0.0, 0.3, -0.35), (0, 0, 0), (0.6, 0.15), 14)
    V = {
        'front': cam('front', W(0, 0, 0.62), W(0, 0, 0), 100),
        'threeq': cam('threeq', W(0.24, 0.20, 0.42), W(0.0, -0.005, 0), 85),
        'top_back': cam('top_back', W(0.16, 0.36, -0.30), W(0.01, 0.02, -0.01), 85),
        'side': cam('side', W(0.6, 0.0, -0.01), W(0, 0, -0.012), 100),
        'low': cam('low', W(-0.20, -0.30, 0.34), W(0.0, 0.0, 0.0), 85),
        'macro_tp': cam('macro_tp', W(-0.075, -0.03, 0.14), W(-0.022, 0.028, 0.01), 100, 5.6),
        'macro_btn': cam('macro_btn', W(0.115, -0.02, 0.10), W(0.047, 0.02, 0.01), 100, 5.6),
    }
    for v in (views or V.keys()):
        render(sc, V[v], 'controller_clay_' + v)


def preview_mats(O, shell_col, btn_col, sym_col, M):
    import build_controller as bc
    for k, o in O.items():
        if o.type != 'MESH': continue
        m = M['shell_' + shell_col]
        if k in ('core', 'L1', 'R1', 'L2', 'R2', 'mute', 'ps_button'): m = M['gloss']
        if k.startswith('stick'): m = M['rubber']
        if k in ('lightbar', 'leds'): m = M['glow']
        if k.startswith('sym_'): m = M['sym_' + sym_col]
        if k in ('holes', 'usbc'): m = M['hole']
        if k.startswith('btn_') or k.startswith('dpad_') or k in ('create', 'options'): m = M['btn_' + btn_col]
        bc.set_mat(o, m)


def colour_id():
    """NOT look-dev: flat placeholder materials, just to check the colour split of the three colourways."""
    import build_controller as bc
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = setup()
    M = dict(gloss=mat('gloss', (0.012, 0.012, 0.014), 0.2), rubber=mat('rubber', (0.02, 0.02, 0.022), 0.6),
             glow=mat('glow', (0.05, 0.2, 1), 0.3, ((0.11, 0.36, 1.0), 8.0)), hole=mat('hole', (0.003, 0.003, 0.003), 0.9),
             shell_black=mat('s_black', (0.018, 0.018, 0.021), 0.5), shell_white=mat('s_white', (0.80, 0.81, 0.83), 0.5),
             shell_red=mat('s_red', (0.36, 0.008, 0.026), 0.5),
             btn_black=mat('b_black', (0.02, 0.02, 0.023), 0.25), btn_white=mat('b_white', (0.86, 0.87, 0.88), 0.25),
             btn_red=mat('b_red', (0.40, 0.012, 0.035), 0.25),
             sym_black=mat('y_black', (0.42, 0.42, 0.45), 0.4), sym_white=mat('y_white', (0.45, 0.45, 0.48), 0.4),
             sym_red=mat('y_red', (0.9, 0.55, 0.6), 0.4))
    for i, cw in enumerate(('black', 'white', 'red')):
        O = bc.build_controller('DS_' + cw)
        O['root'].rotation_euler = (math.radians(78), 0, math.radians((1 - i) * 14))
        O['root'].location = ((i - 1) * 0.178, 0, 0)
        preview_mats(O, cw, cw, cw, M)
    area('key', (0.3, -0.7, 0.6), (0, 0, 0), (0.9, 0.6), 34)
    area('fill', (-0.6, -0.5, 0.1), (0, 0, 0), (0.6, 0.6), 5, (0.75, 0.85, 1))
    area('rimL', (-0.6, 0.35, 0.25), (0, 0, 0), (0.15, 0.7), 26, (0.55, 0.7, 1))
    area('rimR', (0.6, 0.35, 0.25), (0, 0, 0), (0.15, 0.7), 26, (0.55, 0.7, 1))
    render(sc, cam('c', (0, -1.35, 0.34), (0, 0, -0.005), 85), 'controller_colour_id')


def overlay():
    """orthographic front render + the photo-derived outlines drawn on top, with silhouette IoU."""
    import build_controller as bc, numpy as np, cv2
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = setup(); sc.render.film_transparent = True
    O = bc.build_controller('DS'); O['root'].rotation_euler = (math.pi / 2, 0, 0)
    M = dict(a=mat('a', (0.5, 0.5, 0.52), 0.45), b=mat('b', (0.08, 0.08, 0.09), 0.3), g=mat('g', (0, 0, 1), 0.3, ((0.1, 0.3, 1), 5)))
    for k, o in O.items():
        if o.type == 'MESH':
            bc.set_mat(o, M['g'] if k in ('lightbar', 'leds') else (M['b'] if k in ('core', 'L1', 'R1', 'L2', 'R2') or k.startswith('stick') else M['a']))
    area('key', (0.2, -0.5, 0.35), (0, 0, 0), (0.5, 0.5), 22)
    c = cam('o', (0, -0.6, 0), (0, 0, 0)); c.data.type = 'ORTHO'; c.data.ortho_scale = 0.2
    render(sc, c, 'tmp_ortho')
    im = cv2.imread(os.path.join(OUT, 'tmp_ortho.png'), cv2.IMREAD_UNCHANGED)
    L = np.load(os.path.join(HERE, 'cache', 'layout.npz')); res = float(L['RES']); xm, ym = float(L['XMAX']), float(L['YMAX'])
    k = 960 / 200.0
    xs = (np.arange(960) + .5 - 480) / k; ys = -(np.arange(540) + .5 - 270) / k
    ii = np.clip(((xs + xm) / res).astype(int), 0, L['S'].shape[1] - 1); jj = np.clip(((ys + ym) / res).astype(int), 0, L['S'].shape[0] - 1)
    Sp = L['S'][jj][:, ii]; Cp = L['C'][jj][:, ii]
    A = im[..., 3] > 127
    iou = (A & Sp).sum() / (A | Sp).sum()
    rgb = (im[..., :3].astype(np.float32) * (im[..., 3:4] / 255.0) + 30 * (1 - im[..., 3:4] / 255.0)).astype(np.uint8)
    for msk, colr in ((Sp, (0, 255, 0)), (Cp, (0, 200, 255))):
        cs, _ = cv2.findContours(msk.astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
        cv2.drawContours(rgb, cs, -1, colr, 1)
    ph = cv2.imread(os.path.join(HERE, '..', 'refs', 'black.jpg'))
    s = k / (409 / 160.0); phr = cv2.resize(ph, None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)
    cx, cy = int(223.5 * s), int(222 * s); ph2 = np.full((540, 960, 3), 255, np.uint8)
    x0, y0 = 480 - cx, 270 - cy
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(960, x0 + phr.shape[1]), min(540, y0 + phr.shape[0])
    ph2[ya:yb, xa:xb] = phr[ya - y0:yb - y0, xa - x0:xb - x0]
    cv2.putText(rgb, 'model (ortho) + photo outlines: green=silhouette, yellow=shell split   IoU %.3f' % iou, (14, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (255, 255, 255), 1, cv2.LINE_AA)
    cv2.putText(ph2, 'refs/black.jpg (same scale)', (14, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 0), 1, cv2.LINE_AA)
    cv2.imwrite(os.path.join(OUT, 'controller_vs_photo.png'), np.hstack([ph2, rgb])); os.remove(os.path.join(OUT, 'tmp_ortho.png'))
    print('IOU %.4f' % iou)


def console(views):
    import build_console as bk
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = setup()
    O = bk.build_console('PS')
    clay = mat('clay', (0.55, 0.55, 0.56), 0.4); dark = mat('clay_dark', (0.10, 0.10, 0.11), 0.25)
    fin = mat('fin', (0.05, 0.05, 0.055), 0.6); glow = mat('glow', (0.05, 0.2, 1), 0.3, ((0.1, 0.36, 1.0), 12.0))
    for k, o in O.items():
        if o.type != 'MESH': continue
        m = clay if k.startswith('panel') else dark
        if k.startswith('vents'): m = fin
        if k.startswith('led'): m = glow
        if k == 'ports': m = mat('hole', (0.004, 0.004, 0.004), 0.8)
        o.data.materials.clear(); o.data.materials.append(m)
    c = (0, 0, 0.2)
    area('key', (0.9, -1.2, 1.1), c, (1.2, 1.2), 150)
    area('fill', (-1.2, -0.8, 0.4), c, (1.0, 1.0), 40, (0.8, 0.88, 1))
    area('rim', (0.2, 1.2, 0.9), c, (1.5, 0.4), 90)
    V = {
        'front34': cam('front34', (0.75, -1.25, 0.50), (0, 0, 0.195), 55),
        'front': cam('front', (0.0, -1.6, 0.2), (0, 0, 0.195), 55),
        'side': cam('side', (1.6, 0.0, 0.2), (0, 0, 0.195), 55),
        'top': cam('top', (0.30, -0.55, 0.85), (0.0, -0.02, 0.35), 55),
        'vent_macro': cam('vent_macro', (0.17, -0.32, 0.50), (0.035, -0.105, 0.36), 85, 8),
    }
    for v in (views or V.keys()):
        render(sc, V[v], 'console_clay_' + v)


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[0] == 'controller': controller(args[1:])
    if args[0] == 'console': console(args[1:])
    if args[0] == 'colour_id': colour_id()
    if args[0] == 'overlay': overlay()
