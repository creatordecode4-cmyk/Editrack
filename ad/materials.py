"""Phase 1 materials (Cycles, Principled). All procedural; object coordinates are in metres.

apply_controller(O, colourway)  colourway in {'black','white','red'}
apply_console(O)
floor_material(), fog_material()
The light-bar / LED / console-LED emission strength is a Value node named 'PULSE' (animate.py keys it).
"""
import bpy, warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)
import build_controller as bc

BLUE = (0.012, 0.11, 1.0)          # #1B5CFF (linear)
_M = {}


def _new(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes['Principled BSDF']
    return m, nt, b


def _n(nt, typ, loc=(0, 0), **kw):
    n = nt.nodes.new(typ); n.location = loc
    for k, v in kw.items(): setattr(n, k, v)
    return n


def _micro(nt, b, scale, dist, rough, rvar, detail=2.0, strength=1.0):
    """micro bump + roughness variation from object-space noise."""
    tc = _n(nt, 'ShaderNodeTexCoord', (-900, 0))
    nz = _n(nt, 'ShaderNodeTexNoise', (-700, 0)); nz.inputs['Scale'].default_value = scale; nz.inputs['Detail'].default_value = detail
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    bp = _n(nt, 'ShaderNodeBump', (-300, -200)); bp.inputs['Distance'].default_value = dist; bp.inputs['Strength'].default_value = strength
    nt.links.new(nz.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    # large-scale smudge / dust variation on roughness
    nz2 = _n(nt, 'ShaderNodeTexNoise', (-700, 300)); nz2.inputs['Scale'].default_value = 55.0; nz2.inputs['Detail'].default_value = 5.0; nz2.inputs['Roughness'].default_value = 0.65
    nt.links.new(tc.outputs['Object'], nz2.inputs['Vector'])
    mr = _n(nt, 'ShaderNodeMapRange', (-450, 300)); mr.inputs['From Min'].default_value = 0.3; mr.inputs['From Max'].default_value = 0.75
    mr.inputs['To Min'].default_value = rough - rvar; mr.inputs['To Max'].default_value = rough + rvar
    nt.links.new(nz2.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    return tc, bp


def plastic(name, col, rough, rvar=0.05, bump_scale=2600.0, bump=0.000012, coat=0.0, spec=0.5, sheen=0.0):
    if name in _M: return _M[name]
    m, nt, b = _new(name)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Specular IOR Level'].default_value = spec
    b.inputs['Coat Weight'].default_value = coat; b.inputs['Coat Roughness'].default_value = 0.08
    if sheen:
        b.inputs['Sheen Weight'].default_value = sheen; b.inputs['Sheen Roughness'].default_value = 0.4
    _micro(nt, b, bump_scale, bump, rough, rvar)
    _M[name] = m; return m


def touchpad(name, col):
    """smooth pad (~0.12) with faint fingerprint smears in the roughness."""
    if name in _M: return _M[name]
    m, nt, b = _new(name)
    b.inputs['Base Color'].default_value = (*col, 1)
    tc = _n(nt, 'ShaderNodeTexCoord', (-1100, 0))
    mp = _n(nt, 'ShaderNodeMapping', (-900, 0)); mp.inputs['Scale'].default_value = (1.0, 0.35, 1.0); mp.inputs['Rotation'].default_value = (0, 0, 0.6)
    nt.links.new(tc.outputs['Object'], mp.inputs['Vector'])
    wv = _n(nt, 'ShaderNodeTexWave', (-700, 150)); wv.inputs['Scale'].default_value = 1500.0; wv.inputs['Distortion'].default_value = 6.0; wv.inputs['Detail'].default_value = 3.0; wv.inputs['Detail Scale'].default_value = 2.0
    nz = _n(nt, 'ShaderNodeTexNoise', (-700, -150)); nz.inputs['Scale'].default_value = 70.0; nz.inputs['Detail'].default_value = 3.0
    nt.links.new(mp.outputs['Vector'], wv.inputs['Vector']); nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    blob = _n(nt, 'ShaderNodeMapRange', (-500, -150)); blob.inputs['From Min'].default_value = 0.52; blob.inputs['From Max'].default_value = 0.68
    nt.links.new(nz.outputs['Fac'], blob.inputs['Value'])
    mul = _n(nt, 'ShaderNodeMath', (-320, 0), operation='MULTIPLY'); nt.links.new(wv.outputs['Fac'], mul.inputs[0]); nt.links.new(blob.outputs['Result'], mul.inputs[1])
    mr = _n(nt, 'ShaderNodeMapRange', (-150, 0)); mr.inputs['To Min'].default_value = 0.12; mr.inputs['To Max'].default_value = 0.21
    nt.links.new(mul.outputs[0], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    # very fine texture so the pad is not sterile
    n2 = _n(nt, 'ShaderNodeTexNoise', (-700, -450)); n2.inputs['Scale'].default_value = 5200.0
    nt.links.new(tc.outputs['Object'], n2.inputs['Vector'])
    bp = _n(nt, 'ShaderNodeBump', (-320, -350)); bp.inputs['Distance'].default_value = 0.000006
    nt.links.new(n2.outputs['Fac'], bp.inputs['Height']); nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    _M[name] = m; return m


def rubber_stick(name='MAT_stick'):
    """rubber ~0.6, knurled ring on the outer band of the cap (object origin = stick axis)."""
    if name in _M: return _M[name]
    m, nt, b = _new(name)
    b.inputs['Base Color'].default_value = (0.012, 0.012, 0.014, 1); b.inputs['Roughness'].default_value = 0.6
    tc = _n(nt, 'ShaderNodeTexCoord', (-1300, 0)); sep = _n(nt, 'ShaderNodeSeparateXYZ', (-1100, 0)); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    ang = _n(nt, 'ShaderNodeMath', (-900, 100), operation='ARCTAN2'); nt.links.new(sep.outputs['Y'], ang.inputs[0]); nt.links.new(sep.outputs['X'], ang.inputs[1])
    saw = _n(nt, 'ShaderNodeMath', (-700, 100), operation='MULTIPLY'); saw.inputs[1].default_value = 60.0; nt.links.new(ang.outputs[0], saw.inputs[0])
    sn = _n(nt, 'ShaderNodeMath', (-520, 100), operation='SINE'); nt.links.new(saw.outputs[0], sn.inputs[0])
    xx = _n(nt, 'ShaderNodeMath', (-900, -150), operation='MULTIPLY'); nt.links.new(sep.outputs['X'], xx.inputs[0]); nt.links.new(sep.outputs['X'], xx.inputs[1])
    yy = _n(nt, 'ShaderNodeMath', (-900, -300), operation='MULTIPLY'); nt.links.new(sep.outputs['Y'], yy.inputs[0]); nt.links.new(sep.outputs['Y'], yy.inputs[1])
    rr = _n(nt, 'ShaderNodeMath', (-720, -200), operation='ADD'); nt.links.new(xx.outputs[0], rr.inputs[0]); nt.links.new(yy.outputs[0], rr.inputs[1])
    rad = _n(nt, 'ShaderNodeMath', (-560, -200), operation='SQRT'); nt.links.new(rr.outputs[0], rad.inputs[0])
    band = _n(nt, 'ShaderNodeMapRange', (-380, -200)); band.inputs['From Min'].default_value = 0.0079; band.inputs['From Max'].default_value = 0.0084
    nt.links.new(rad.outputs[0], band.inputs['Value'])
    h = _n(nt, 'ShaderNodeMath', (-200, 0), operation='MULTIPLY'); nt.links.new(sn.outputs[0], h.inputs[0]); nt.links.new(band.outputs['Result'], h.inputs[1])
    nz = _n(nt, 'ShaderNodeTexNoise', (-520, 350)); nz.inputs['Scale'].default_value = 3500.0; nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    b1 = _n(nt, 'ShaderNodeBump', (-200, 300)); b1.inputs['Distance'].default_value = 0.00002; nt.links.new(nz.outputs['Fac'], b1.inputs['Height'])
    b2 = _n(nt, 'ShaderNodeBump', (0, 150)); b2.inputs['Distance'].default_value = 0.00018
    nt.links.new(h.outputs[0], b2.inputs['Height']); nt.links.new(b1.outputs['Normal'], b2.inputs['Normal']); nt.links.new(b2.outputs['Normal'], b.inputs['Normal'])
    _M[name] = m; return m


def emissive(name, col=BLUE, strength=2.4):
    """emission with a 'PULSE' Value node multiplying the strength (keyframed by animate.py)."""
    if name in _M: return _M[name]
    m, nt, b = _new(name)
    b.inputs['Base Color'].default_value = (0.02, 0.03, 0.08, 1); b.inputs['Roughness'].default_value = 0.3
    b.inputs['Emission Color'].default_value = (*col, 1)
    v = _n(nt, 'ShaderNodeValue', (-500, -300)); v.name = 'PULSE'; v.label = 'PULSE'; v.outputs[0].default_value = 1.0
    mul = _n(nt, 'ShaderNodeMath', (-300, -300), operation='MULTIPLY'); mul.inputs[1].default_value = strength
    nt.links.new(v.outputs[0], mul.inputs[0]); nt.links.new(mul.outputs[0], b.inputs['Emission Strength'])
    _M[name] = m; return m


def flat(name, col, rough, emit=0.0):
    if name in _M: return _M[name]
    m, nt, b = _new(name)
    b.inputs['Base Color'].default_value = (*col, 1); b.inputs['Roughness'].default_value = rough
    if emit:
        b.inputs['Emission Color'].default_value = (*col, 1); b.inputs['Emission Strength'].default_value = emit
    _M[name] = m; return m


CW = {
    #          shell colour              buttons                   symbols                  touchpad
    'black': dict(shell=(0.014, 0.014, 0.017), btn=(0.010, 0.010, 0.012), sym=(0.30, 0.31, 0.34), pad=(0.012, 0.012, 0.015)),
    'white': dict(shell=(0.74, 0.75, 0.77), btn=(0.78, 0.79, 0.80), sym=(0.22, 0.23, 0.26), pad=(0.74, 0.75, 0.77)),
    'red': dict(shell=(0.33, 0.006, 0.022), btn=(0.36, 0.008, 0.026), sym=(0.75, 0.30, 0.36), pad=(0.33, 0.006, 0.022)),
}


def apply_controller(O, cw):
    c = CW[cw]
    shell = plastic('MAT_shell_' + cw, c['shell'], 0.5, 0.05, sheen=0.06 if cw != 'white' else 0.0)
    core = plastic('MAT_gloss_black', (0.008, 0.008, 0.010), 0.18, 0.05, bump_scale=900.0, bump=0.000002, coat=0.3)
    bump_blk = plastic('MAT_trigger_black', (0.010, 0.010, 0.012), 0.26, 0.05, bump_scale=1800.0, bump=0.000004)
    btn = plastic('MAT_btn_' + cw, c['btn'], 0.25, 0.04, bump_scale=1500.0, bump=0.000002, coat=0.4)
    pad = touchpad('MAT_pad_' + cw, c['pad'])
    sym = flat('MAT_sym_' + cw, c['sym'], 0.4)
    for k, o in O.items():
        if o.type != 'MESH': continue
        if k == 'shell': m = shell
        elif k == 'core': m = core
        elif k in ('L1', 'R1', 'L2', 'R2', 'mute', 'ps_button'): m = bump_blk
        elif k == 'touchpad': m = pad
        elif k in ('lightbar',): m = emissive('MAT_lightbar_' + cw)
        elif k == 'leds': m = emissive('MAT_leds_' + cw, (0.6, 0.75, 1.0), 2.5)
        elif k.startswith('sym_'): m = sym
        elif k in ('holes', 'usbc'): m = flat('MAT_hole', (0.002, 0.002, 0.002), 0.95)
        elif k.endswith('_cap') or k.endswith('_ball'): m = rubber_stick()
        else: m = btn                      # face buttons, d-pad, create/options
        bc.set_mat(o, m)


def apply_console(O):
    panel = plastic('MAT_ps_panel', (0.76, 0.77, 0.79), 0.2, 0.04, bump_scale=1400.0, bump=0.000008)
    core = plastic('MAT_ps_core', (0.007, 0.007, 0.009), 0.5, 0.06, bump_scale=1200.0, bump=0.000006, coat=0.15)
    fin = flat('MAT_ps_fin', (0.006, 0.006, 0.007), 0.55)
    for k, o in O.items():
        if o.type != 'MESH': continue
        if k.startswith('panel'): m = panel
        elif k.startswith('vents'): m = fin
        elif k.startswith('led'): m = emissive('MAT_ps_led', BLUE, 40.0)
        elif k == 'ports': m = flat('MAT_hole', (0.002, 0.002, 0.002), 0.95)
        elif k == 'stand': m = plastic('MAT_gloss_black', (0.008, 0.008, 0.010), 0.18, 0.05, bump_scale=900.0, bump=0.000002, coat=0.3)
        else: m = core
        bc.set_mat(o, m)


def floor_material(n_rings=3):
    """glossy black floor (roughness 0.08). Liquid-mercury ripples = radial bump rings.
    Each ring slot i has Value nodes 'RING{i}_AGE' (seconds since its pulse, <0 = off) and 'RING{i}_AMP';
    ring centre is the world origin offset by 'RING_CX','RING_CY'."""
    if 'MAT_floor' in _M: return _M['MAT_floor']
    m, nt, b = _new('MAT_floor')
    b.inputs['Base Color'].default_value = (0.004, 0.005, 0.008, 1); b.inputs['Specular IOR Level'].default_value = 0.8
    b.inputs['Coat Weight'].default_value = 0.5; b.inputs['Coat Roughness'].default_value = 0.03
    tc = _n(nt, 'ShaderNodeTexCoord', (-1900, 0)); sep = _n(nt, 'ShaderNodeSeparateXYZ', (-1700, 0)); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    cx = _n(nt, 'ShaderNodeValue', (-1700, -200)); cx.name = cx.label = 'RING_CX'
    cy = _n(nt, 'ShaderNodeValue', (-1700, -300)); cy.name = cy.label = 'RING_CY'
    def math(op, a, bb, loc):
        n = _n(nt, 'ShaderNodeMath', loc, operation=op)
        for i, s in enumerate((a, bb)):
            if s is None: continue
            if isinstance(s, (int, float)): n.inputs[i].default_value = s
            else: nt.links.new(s, n.inputs[i])
        return n.outputs[0]
    dx = math('SUBTRACT', sep.outputs['X'], cx.outputs[0], (-1500, 0)); dy = math('SUBTRACT', sep.outputs['Y'], cy.outputs[0], (-1500, -150))
    r = math('SQRT', math('ADD', math('MULTIPLY', dx, dx, (-1300, 0)), math('MULTIPLY', dy, dy, (-1300, -150)), (-1100, 0)), None, (-950, 0))
    total = None
    SPEED, WIDTH, WAVEK = 0.55, 0.07, 95.0          # m/s, m, rad/m
    for i in range(n_rings):
        age = _n(nt, 'ShaderNodeValue', (-950, -300 - 260 * i)); age.name = age.label = f'RING{i}_AGE'; age.outputs[0].default_value = -1.0
        amp = _n(nt, 'ShaderNodeValue', (-950, -400 - 260 * i)); amp.name = amp.label = f'RING{i}_AMP'; amp.outputs[0].default_value = 0.0
        front = math('MULTIPLY', age.outputs[0], SPEED, (-750, -300 - 260 * i))
        d = math('SUBTRACT', r, front, (-600, -300 - 260 * i))                      # distance from the wave front
        env = math('POWER', 2.718, math('MULTIPLY', math('MULTIPLY', d, d, (-450, -380 - 260 * i)), -1.0 / (WIDTH * WIDTH), (-300, -380 - 260 * i)), (-150, -380 - 260 * i))
        wave = math('SINE', math('MULTIPLY', d, WAVEK, (-450, -260 - 260 * i)), None, (-300, -260 - 260 * i))
        h = math('MULTIPLY', math('MULTIPLY', wave, env, (0, -300 - 260 * i)), amp.outputs[0], (150, -300 - 260 * i))
        total = h if total is None else math('ADD', total, h, (300, -300 - 260 * i))
    bp = _n(nt, 'ShaderNodeBump', (500, -200)); bp.inputs['Distance'].default_value = 0.012; bp.inputs['Strength'].default_value = 1.0
    nt.links.new(total, bp.inputs['Height'])
    # faint dust / smear variation so the mirror is not sterile
    nz = _n(nt, 'ShaderNodeTexNoise', (-400, 400)); nz.inputs['Scale'].default_value = 9.0; nz.inputs['Detail'].default_value = 6.0; nz.inputs['Roughness'].default_value = 0.7
    nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
    mr = _n(nt, 'ShaderNodeMapRange', (-200, 400)); mr.inputs['From Min'].default_value = 0.35; mr.inputs['From Max'].default_value = 0.8
    mr.inputs['To Min'].default_value = 0.065; mr.inputs['To Max'].default_value = 0.13
    nt.links.new(nz.outputs['Fac'], mr.inputs['Value']); nt.links.new(mr.outputs['Result'], b.inputs['Roughness'])
    nt.links.new(bp.outputs['Normal'], b.inputs['Normal'])
    _M['MAT_floor'] = m; return m


def fog_material(density=0.22, aniso=0.6):
    if 'MAT_fog' in _M: return _M['MAT_fog']
    m = bpy.data.materials.new('MAT_fog'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    out = _n(nt, 'ShaderNodeOutputMaterial', (300, 0))
    vs = _n(nt, 'ShaderNodeVolumeScatter', (0, 0)); vs.inputs['Color'].default_value = (0.78, 0.86, 1.0, 1)
    vs.inputs['Anisotropy'].default_value = aniso
    dv = _n(nt, 'ShaderNodeValue', (-300, 0)); dv.name = dv.label = 'FOG_DENSITY'; dv.outputs[0].default_value = density
    nt.links.new(dv.outputs[0], vs.inputs['Density']); nt.links.new(vs.outputs[0], out.inputs['Volume'])
    _M['MAT_fog'] = m; return m


def make_xf(O, cw_a, cw_b, origin):
    """in-scene colour wave: the shell / buttons / pad / symbols of this controller blend from colourway a to b
    behind a front that spreads from `origin` (controller frame, metres). Value nodes: 'XF_FRONT' (m), 'XF_GLOW'."""
    a, b = CW[cw_a], CW[cw_b]
    target = {'MAT_shell_' + cw_a: b['shell'], 'MAT_btn_' + cw_a: b['btn'], 'MAT_pad_' + cw_a: b['pad'], 'MAT_sym_' + cw_a: b['sym']}
    made = {}
    for k, o in O.items():
        if not isinstance(o, bpy.types.Object) or o.type != 'MESH' or not o.material_slots: continue
        m = o.material_slots[0].material
        if m is None or m.name not in target: continue
        if m.name not in made:
            x = m.copy(); x.name = m.name + '_xf'; nt = x.node_tree
            bsdf = next(n for n in nt.nodes if n.type == 'BSDF_PRINCIPLED')
            tc = _n(nt, 'ShaderNodeTexCoord', (-1600, 900)); tc.object = O['root']
            dist = _n(nt, 'ShaderNodeVectorMath', (-1400, 900), operation='DISTANCE'); dist.inputs[1].default_value = tuple(origin)
            nt.links.new(tc.outputs['Object'], dist.inputs[0])
            nz = _n(nt, 'ShaderNodeTexNoise', (-1400, 700)); nz.inputs['Scale'].default_value = 55.0; nz.inputs['Detail'].default_value = 2.0
            nt.links.new(tc.outputs['Object'], nz.inputs['Vector'])
            def M(op, p, q, clamp=False):
                n = _n(nt, 'ShaderNodeMath', (-1000, 800), operation=op); n.use_clamp = clamp
                for i, s in enumerate((p, q)):
                    if isinstance(s, (int, float)): n.inputs[i].default_value = s
                    else: nt.links.new(s, n.inputs[i])
                return n.outputs[0]
            d = M('ADD', dist.outputs['Value'], M('MULTIPLY', M('SUBTRACT', nz.outputs['Fac'], 0.5), 0.018))      # liquid, uneven front
            fr = _n(nt, 'ShaderNodeValue', (-1400, 500)); fr.name = fr.label = 'XF_FRONT'; fr.outputs[0].default_value = -1.0
            gl = _n(nt, 'ShaderNodeValue', (-1400, 400)); gl.name = gl.label = 'XF_GLOW'; gl.outputs[0].default_value = 0.0
            s = M('SUBTRACT', fr.outputs[0], d)
            mask = M('ADD', M('DIVIDE', s, 0.004), 0.5, clamp=True)
            mix = _n(nt, 'ShaderNodeMix', (-600, 800)); mix.data_type = 'RGBA'
            mix.inputs[6].default_value = tuple(bsdf.inputs['Base Color'].default_value); mix.inputs[7].default_value = (*target[m.name], 1)
            nt.links.new(mask, mix.inputs[0]); nt.links.new(mix.outputs[2], bsdf.inputs['Base Color'])
            e = M('DIVIDE', s, 0.0045); edge = M('POWER', 2.718, M('MULTIPLY', M('MULTIPLY', e, e), -1.0))
            bsdf.inputs['Emission Color'].default_value = (0.22, 0.48, 1.0, 1)
            nt.links.new(M('MULTIPLY', edge, gl.outputs[0]), bsdf.inputs['Emission Strength'])
            made[m.name] = x
        bc.set_mat(o, made[m.name])
    return list(made.values())
