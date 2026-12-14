"""PULSE timeline: one master pulse(frame) drives light-bar emission, floor ripples, trigger depth, camera push, fog and VFX.

Two render layers (each its own Blender scene, built by build(layer)):
  black  frames   0-479   Midnight Black hero; at 240 a colour wave from the light bar turns it White in-scene (no matte, no cut),
                          and the same controller carries the white shots up to the whip-spin seam
  red    frames 480-899   Cosmic Red hero, fly-through, console + line-up, glow-morph plate
SHOTS is the transition plan: retime a move by editing its a / b.
"""
import bpy, os, sys, math, warnings
warnings.filterwarnings('ignore', category=DeprecationWarning)
from mathutils import Vector, Matrix, Euler, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import build_scene as bs, build_console as bk, build_controller as bc, materials as mt, camera_moves as cm, vfx
from camera_moves import s5, lerp, clamp01

FPS, NF = 30, 900
LAYERS = {'black': (0, 480), 'red': (480, 900)}                                 # [a, b)
HERO = {'black': 'black', 'red': 'red'}
H = Vector((0, 0, 0.095))                       # hero float position
CONSOLE = Vector((0, 2.70, 0))
C7 = Vector((0, 2.22, 0.19))                    # line-up centre (camera target in shot 7)
SLOT = {'white': (Vector((0, 1.92, 0.125)), 0.0), 'black': (Vector((-0.235, 2.04, 0.14)), 16.0), 'red': (Vector((0.235, 2.04, 0.14)), -16.0)}
HERO_YAW = {'black': -14.0, 'white': 12.0, 'red': -10.0}

# ---------------------------------------------------------------------------------------------- master pulse
BEATS = [0, 30, 60, 90, 135, 180] + list(range(240, 900, 30))                 # 60 bpm; the heart races in shot 2, holds its breath before the colour wave
BEAT_AMP = {720: 2.4, 240: 1.5, 480: 1.4, 870: 1.2}                            # big shockwave at 0:24
NO_RING = {0, 30, 60, 90, 570, 600, 870}                              # macro / fly-through / end card: no floor ring


def _env(t, tau):
    return (t / tau) * math.exp(1 - t / tau) if t > 0 else 0.0


def pulse(f):
    """heartbeat 'lub-dub', ~1 at each beat. The one signal everything listens to."""
    p = 0.0
    for b in BEATS:
        t = (f - b) / FPS
        if 0 <= t < 1.6:
            p += BEAT_AMP.get(b, 1.0) ** 0.5 * (_env(t, 0.055) + 0.55 * _env(t - 0.30, 0.07))
    return min(p, 1.8)


def soft_pulse(f):
    """same beats, slower envelope: used for camera push and fog so they breathe instead of twitching."""
    p = 0.0
    for b in BEATS:
        t = (f - b) / FPS
        if 0 <= t < 2.5:
            p += BEAT_AMP.get(b, 1.0) ** 0.5 * _env(t, 0.16)
    return min(p, 1.8)


def rings(f):
    """3 ring slots: (age seconds, amplitude) for the three most recent ripple beats; centre of the rings."""
    rb = [b for b in BEATS if b not in NO_RING and b <= f][-3:]
    out = []
    for b in rb:
        age = (f - b) / FPS
        out.append((age, BEAT_AMP.get(b, 1.0) * math.exp(-age / 1.7)))
    while len(out) < 3: out.append((-1.0, 0.0))
    centre = (0.0, 0.0) if f < 630 else (0.0, 1.98)
    if f >= 630: out = [(a, m) if (f - a * FPS) >= 629.5 else (-1.0, 0.0) for a, m in out]   # old hero rings do not jump to the line-up
    return out, centre


def press(f, f0, attack=5, hold=9, release=11):
    """0..1 button / trigger depth with ease-out-back on the way in."""
    t = f - f0
    if t < 0: return 0.0
    if t < attack: return cm.ease_out_back(t / attack)
    if t < attack + hold: return 1.0
    return 1.0 - s5((t - attack - hold) / release)


# ---------------------------------------------------------------------------------------------- controllers
def ctrl(cw, f):
    """pose of a controller root: (loc, tilt, roll, yaw) in degrees. Levitation: 7 mm sine bob + tiny rotation drift."""
    ph = {'black': 0.0, 'white': 2.1, 'red': 4.2}[cw]
    bob = Vector((0, 0, 0.007 * math.sin(2 * math.pi * f / 80.0 + ph)))
    dy, dr = 1.8 * math.sin(2 * math.pi * f / 170.0 + ph), 1.2 * math.sin(2 * math.pi * f / 130.0 + ph)
    slot, syaw = SLOT[cw]
    if cw == 'red':
        run = s5((f - 548) / 56.0)                      # hero -> runway (face up) for the fly-through
        back = s5((f - 630) / 76.0)                     # runway -> line-up
        tilt = lerp(lerp(64.0, 40.0, run), 62.0, back)
        yaw = lerp(lerp(HERO_YAW[cw], 0.0, run), syaw, back)
        t = s5((f - 612) / 92.0)
        loc = H.lerp(slot, t) + Vector((0, 0, 0.10 * math.sin(math.pi * t))) + bob * (1 - 0.6 * run * (1 - back))
        return loc, tilt, 3.0 * (1 - run) + dr, yaw + dy
    if cw == 'black' and f < LAYERS['black'][1] + 2:   # hero phase: tips forward to show its top edge and R2, straightens while the wave turns it white
        tip = 28.0 * s5((f - 146) / 50.0) * (1 - s5((f - 240) / 70.0))
        return H + bob, 64.0 + tip, 3.0 + dr, lerp(HERO_YAW['black'], HERO_YAW['white'], s5((f - 240) / 100.0)) + dy
    a0, start = (634, Vector((-1.15, 1.55, 0.40))) if cw == 'black' else (646, Vector((0.25, 0.75, 1.05)))
    u = s5((f - a0) / 66.0)                            # /cam-tilt-orbit stagger: arrive tilted (rotX -22, rotY 18), settle flat
    return start.lerp(slot, u) + bob * u, 62.0 - 22.0 * (1 - u), dr, syaw + (18.0 if cw == 'black' else -18.0) * (1 - u) + dy * u


def ctrl_matrix(cw, f):
    loc, tilt, roll, yaw = ctrl(cw, f)
    return Matrix.Translation(loc) @ Euler((math.radians(tilt), math.radians(roll), math.radians(yaw)), 'XYZ').to_matrix().to_4x4()


LOCAL = {}                                              # anchor points in the controller frame, filled by build()


def P(cw, key, f):
    return ctrl_matrix(cw, f) @ LOCAL[key]


def parts(cw, f):
    """per-part animation: trigger angle (deg), face-button depth (0..1), stick tilt (deg)."""
    d = dict(R2=0.0, L2=0.0, cross=0.0, circle=0.0, triangle=0.0, square=0.0, stickL=(0.0, 0.0), stickR=(0.0, 0.0))
    if cw == 'black':
        d['R2'] = press(f, 184); d['L2'] = 0.45 * press(f, 188)
        d['cross'] = press(f, 330, 3, 5, 8) + press(f, 390, 3, 6, 8); d['circle'] = press(f, 360, 3, 5, 8) + press(f, 420, 3, 6, 8)
        k = s5((f - 392) / 14.0) * (1 - s5((f - 432) / 16.0)); a = 2 * math.pi * (f - 392) / 44.0
        d['stickR'] = (11.0 * k * math.cos(a), 11.0 * k * math.sin(a))
    if cw == 'red':
        d['R2'] = press(f, 540); d['L2'] = press(f, 540)
    if f >= 700:
        d['R2'] = max(d['R2'], press(f, 720, 5, 12, 14)); d['L2'] = d['R2']
    return d


# ---------------------------------------------------------------------------------------------- transition plan
def _hero_end_white(f=449):
    return cm.cam_cutaway(f, 390, 450, detail=P('black', 'face', f), centre=P('black', 'centre', f), az0=-20, az1=-4, el0=24, el1=9, d=0.86, zoom=2.0, lens=70)


def _red_hero(f):
    return cm.cam_arc_dolly(f, 510, 570, tgt=P('red', 'centre', f), az0=-42, az1=-8, el=-3.5, el1=3.0, d=0.52, d1=0.46, lens=40, pullback=0.05, bob=0.003, fstop=2.8)


def _orbit(f):
    return cm.cam_tilt_orbit(f, 630, 780, centre=C7, az0=18, el0=28, az1=0, el1=7, d0=1.32, d1=1.0, lens=35, fstop=8.0, focus=SLOT['white'][0])


SHOTS = [
    # layer, a, b, command, cut-in?, blend-in frames, fn
    dict(layer='black', a=0, b=90, cmd='/cam-pullback-open', cut=True, fn=lambda f: cm.cam_pullback_open(
        f, 0, 90, bar=P('black', 'bars', f), centre=P('black', 'centre', f), az=-6, el=7, d0=0.25, d1=0.64, lens0=100, lens1=50, tilt0=14, fstop=5.6)),
    dict(layer='black', a=90, b=135, cmd='/cam-multi-angle A (macro touchpad), pulse-kick in', cut=False, kick=6.0, fn=lambda f: cm.cam_angle(
        f, 90, 135, tgt=P('black', 'pad', f), az=-22, el=30, d=0.30, lens=100, push=0.07, fstop=8.0,
        focus0=P('black', 'padL', f), focus1=P('black', 'padR', f))),
    dict(layer='black', a=135, b=180, cmd='/cam-multi-angle B (front 1.6x), pulse-kick in', cut=False, kick=-6.0, fn=lambda f: cm.cam_angle(
        f, 135, 180, tgt=P('black', 'centre', f), az=0, el=9, d=0.40, lens=50, push=0.06, fstop=4.0)),
    dict(layer='black', a=180, b=240, cmd='/cam-multi-angle C (wide, other side), pulse-kick in', cut=False, kick=8.0, fn=lambda f: cm.cam_angle(
        f, 180, 240, tgt=P('black', 'centre', f), tgt1=P('black', 'centre', f).lerp(P('black', 'barR', f), 0.5), az=34, el=44, d=0.47, lens=50, push=0.10, daz=-8, fstop=4.0)),
    dict(layer='black', a=240, b=390, cmd='/cam-arc-dolly over the colour wave (black -> white, in-scene)', cut=False, blend=14, fn=lambda f: cm.cam_arc_dolly(
        f, 240, 390, tgt=P('black', 'centre', f), az0=26, az1=64, el=44, el1=9, d=0.42, d1=0.60, lens=50, pullback=0.09, bob=0.004, fstop=4.0)),
    dict(layer='black', a=390, b=450, cmd='/cam-cutaway, pulse-kick in', cut=False, kick=-8.0, win=(6, 30),     # an 84 degree swing: the longest window
          fn=lambda f: _hero_end_white(f)),
    dict(layer='black', a=450, b=480, cmd='/cam-whip-spin (out)', cut=False, fn=lambda f: cm.cam_whip_spin(
        f, 450, 510, out=_hero_end_white(f), inn=_red_hero(510), side='out')),
    dict(layer='red', a=480, b=510, cmd='/cam-whip-spin (in)', cut=False, fn=lambda f: cm.cam_whip_spin(
        f, 450, 510, out=_hero_end_white(449), inn=_red_hero(f), side='in')),
    dict(layer='red', a=510, b=570, cmd='/cam-arc-dolly (low-angle hero)', cut=False, fn=_red_hero),
    dict(layer='red', a=570, b=630, cmd='/cam-fly-through', cut=False, blend=10, fn=lambda f: cm.cam_fly_through(
        f, 570, 630, p0=_red_hero(570), gate=P('red', 'gate', 600), p1=_orbit(630), g=0.42, k=2.4,
        v1=_orbit(631)['pos'] - _orbit(630)['pos'])),       # lands at the orbit's own speed: no blend, no brake-and-restart
    dict(layer='red', a=630, b=780, cmd='/cam-tilt-orbit', cut=False, fn=_orbit),
    dict(layer='red', a=780, b=900, cmd='/cam-push-in (final hold)', cut=False, blend=12, fn=lambda f: cm.cam_glow_morph(f, 780, 900, base=_orbit(780), push=0.09)),
]
PLAN = [   # the transition report: (start, end, command)
    (0, 90, '/cam-pullback-open'),
    (90, 135, '/cam-multi-angle A: macro touchpad  (pulse-kick in)'),
    (135, 180, '/cam-multi-angle B: front 1.6x  (pulse-kick in)'),
    (180, 240, '/cam-multi-angle C: wide, other side, R2 press  (pulse-kick in)'),
    (240, 390, '/cam-arc-dolly + in-scene colour wave from the light bar  black -> white (244-302)'),
    (390, 450, '/cam-cutaway  (pulse-kick in)'),
    (450, 510, '/cam-whip-spin  white -> cosmic red, 180 deg roll through the pillar streaks'),
    (510, 570, '/cam-arc-dolly  low-angle hero'),
    (570, 630, '/cam-fly-through  over the red controller into the pulse arch'),
    (630, 780, '/cam-tilt-orbit'),
    (780, 900, '/cam-push-in  final hold on the line-up, the set goes dark, last heartbeat'),
]
CUTS = []                                               # no hard cuts left: every angle change is a camera move
VFX = False                                             # in-scene VFX (shock rings, ribbons, sparks, warp streaks): off, on request
LENS_K = float(os.environ.get('PULSE_LENS_K', 1.0))     # < 1 widens every shot: used for the native 9:16 render of the line-up
PLATE = False                                           # glow-morph plate + end card: off, the film ends on the line-up
KICKS = [90, 135, 180, 390]                             # pulse-kicks: the beat throws the camera to the next angle (real move, real motion blur)
KICK = (5, 26)                                          # frames before / after the beat: quick launch, long ease-out into the new shot
SHAKE = {}                                              # camera rattle (degrees per beat frame): off with the VFX
WAVE = (244, 302); WHIP = (450, 510); MORPH = (780, 900); END_DIM = (842, 884)


def _win(sh):
    return sh.get('win', KICK) if sh.get('kick') else (sh.get('blend', 0), sh.get('blend', 0))


def _join(prev, cur, f):
    """the join between two shots. blend: cross-blend over +-w frames with smootherstep.
    kick: the camera swings from one angle to the next along an arc round the product, launched just before
    the beat, fastest on it, eased out after it, with a roll that leans into the swing and comes back."""
    pre, post = _win(cur); u = (f - (cur['a'] - pre)) / float(pre + post)
    if cur.get('kick'):
        p, v = cm.kick_ease(f - (cur['a'] - pre), pre, post)             # quick launch, fastest on the beat, long ease-out
        st = cm.mix_orbit(prev['fn'](f), cur['fn'](f), p)
        st['roll'] += cur['kick'] * v                                    # the roll leans into the swing with its speed
        return st
    return cm.mix(prev['fn'](f), cur['fn'](f), s5(u))


def cam_state(f, layer, force=None):
    sh = [s for s in SHOTS if s['layer'] == layer]
    i = max(0, max([k for k, s in enumerate(sh) if s['a'] <= f] or [0])) if force is None else force
    if i > 0 and sum(_win(sh[i])) and f < sh[i]['a'] + _win(sh[i])[1]:
        st = _join(sh[i - 1], sh[i], f)
    elif i + 1 < len(sh) and sum(_win(sh[i + 1])) and f >= sh[i + 1]['a'] - _win(sh[i + 1])[0]:
        st = _join(sh[i], sh[i + 1], f)
    else:
        st = sh[i]['fn'](f)
    # every pulse pushes the camera in a touch
    st['pos'] = st['tgt'] + (st['pos'] - st['tgt']) * (1 - 0.014 * soft_pulse(f))
    return st


def shake(f):
    """decaying camera rattle after a thud / shockwave (degrees about the camera's x and y)."""
    x = y = 0.0
    for b, amp in SHAKE.items():
        t = (f - b) / float(FPS)
        if 0 < t < 1.0:
            env = amp * min(1.0, t / 0.04) * math.exp(-t / 0.16)
            x += env * math.sin(2 * math.pi * 8.0 * t); y += 0.8 * env * math.sin(2 * math.pi * 6.5 * t + 1.1)
    return x, y


def cam_quat(st, f):
    q = (st['tgt'] - st['pos']).to_track_quat('-Z', 'Y')
    sx, sy = shake(f)
    hx, hy = math.radians(1.0 * math.sin(f / 23.0) + sx), math.radians(1.3 * math.cos(f / 29.0) + sy)      # handheld drift, 1-1.5 deg
    return q @ Euler((hx, hy, math.radians(st['roll'] + 0.3 * math.sin(f / 37.0))), 'XYZ').to_quaternion()


# ---------------------------------------------------------------------------------------------- lights / look per frame
BG_BLUE, BG_RED = (0.02, 0.13, 1.0), (1.0, 0.03, 0.14)
BG_GAIN = 1.9
BLEED = (454, 479)                                      # white set: lights and pillars turn red before the whip seam


def cut_dip(f):
    """pulse-kick lighting: the set lights sink as the camera launches and the heartbeat relights the new angle,
    so the swing reads as one beat. Milder than a blackout: the product stays readable through the move."""
    d = 1.0
    for c in KICKS:
        if c - 5 <= f < c: d = min(d, 1 - 0.28 * s5((f - (c - 5)) / 4.0))
        elif c <= f < c + 6: d = min(d, 0.72 + 0.28 * s5((f - c + 1) / 6.0))
    return d


def bg_look(f, layer):
    """the background set: idle level, the bright front that runs round the pillar ring on every beat, colour sweep."""
    past = [b for b in BEATS if b <= f]; b = past[-1] if past else 0; age = (f - b) / float(FPS)
    amp = 2.4 * BEAT_AMP.get(b, 1.0) ** 0.5 * math.exp(-age / 0.45)
    base = 1.0; mixv = 0.0; ca, cb = BG_BLUE, BG_BLUE
    if layer == 'black':
        base = s5((f - 20) / 70.0); amp *= s5((f - 20) / 50.0)
        cb = BG_RED; mixv = s5((f - BLEED[0]) / float(BLEED[1] - BLEED[0]))
    if layer == 'red': ca, cb = BG_RED, BG_BLUE; mixv = s5((f - 590) / 70.0)
    fade = 1 - 0.94 * s5((f - END_DIM[0]) / float(END_DIM[1] - END_DIM[0]))
    return dict(BASE=BG_GAIN * base * cut_dip(f) * fade, AMP=BG_GAIN * amp * fade, WAVE=-0.08 + 1.9 * age, MIX=mixv, COLA=ca, COLB=cb)


def look(f, layer):
    """everything that is not a transform: light energies and colours, emission, fog, rings."""
    p, sp = pulse(f), soft_pulse(f)
    cw = HERO[layer]; t = dict(bs.TUNE[cw]); hero = 1.0; cons = 0.0; lineup = 0.0
    if layer == 'black':                                 # the rig retunes from black to white as the wave passes
        wl = s5((f - WAVE[0] + 4) / 30.0); t = {k: lerp(bs.TUNE['black'][k], bs.TUNE['white'][k], wl) for k in ('key', 'rim', 'top', 'fill')}
    back_col = Vector((0.75, 0.05, 0.16)) if cw == 'red' else Vector((0.10, 0.30, 1.0)); back = t.get('back', 9)
    bar_base, top_x = 0.6, 0.0
    if layer == 'black':
        hero = s5((f - 8) / 70.0); back *= s5((f - 16) / 70.0); bar_base = lerp(0.2, 0.6, s5(f / 90.0))
        if 90 <= f < 135: top_x = lerp(-0.42, 0.42, s5((f - 90) / 45.0))        # the light sweep the focus follows
    if layer == 'red':
        hero = 1 - s5((f - 592) / 50.0); cons = s5((f - 540) / 80.0); lineup = s5((f - 626) / 60.0)
        k = s5((f - 596) / 64.0); back_col = back_col.lerp(Vector((0.10, 0.30, 1.0)), k); back = lerp(back, 3.4, k)
    fade = 1 - 0.96 * s5((f - END_DIM[0]) / float(END_DIM[1] - END_DIM[0]))   # the set goes dark at the end: only the light bars keep beating
    dip = cut_dip(f); hero *= dip; back *= dip
    L = {}
    for n in ('key', 'fill', 'top'): L['H_' + n] = (t[n] * hero, None)
    rim = t['rim'] * hero * (1 + 0.35 * p)
    rcl, rcr = ((1.0, 0.16, 0.12), bs.MAGENTA) if cw == 'red' else (bs.BLUE_L, bs.BLUE_L)
    if layer == 'black':                                 # the red set bleeds in before the whip: rims and backdrop turn first
        bl = s5((f - BLEED[0]) / float(BLEED[1] - BLEED[0]))
        rcl = tuple(Vector(rcl).lerp(Vector((1.0, 0.16, 0.12)), bl)); rcr = tuple(Vector(rcr).lerp(Vector(bs.MAGENTA), bl))
        back_col = back_col.lerp(Vector((0.75, 0.05, 0.16)), bl); back = lerp(back, bs.TUNE['red']['back'], bl)
    L['H_rimL'] = (rim, rcl); L['H_rimR'] = (rim, rcr)
    tw = 0.13 * hero * (1 + 0.6 * p); L['H_rimL_floor'] = (tw, L['H_rimL'][1]); L['H_rimR_floor'] = (tw, L['H_rimR'][1])
    tc = bs.TUNE['console']
    for n in ('key', 'fill', 'top', 'rimL', 'rimR'):
        L['C_' + n] = (tc['rim' if n.startswith('rim') else n] * 1.9 * 1.9 * cons * fade * (1 + (0.35 * p if n.startswith('rim') else 0)), None)
    L['C_rimL_floor'] = L['C_rimR_floor'] = (0.5 * cons * fade * (1 + 0.6 * p), None)
    L['lineup'] = (26.0 * lineup * fade, None); L['lineup_black'] = (7.0 * lineup * fade, None)
    L['backdrop'] = (back * (0.85 + 0.5 * p) * fade, tuple(back_col))
    fog = 0.022 * (1 + 0.22 * sp) * lerp(1.0, 0.42, s5((f - 700) / 80.0))    # fog lifts in shot 7
    return dict(lights=L, top_x=top_x, bar=bar_base + 1.25 * p, lamp=0.05 * (0.4 + 1.1 * p) * (hero if layer != 'red' else 1), fog=fog,
                rings=rings(f), pulse=p, bg=bg_look(f, layer))


# ---------------------------------------------------------------------------------------------- build
def _plate_material():
    """camera-facing plate: rounded-box SDF in the shader (centre, half-size, radius are Value nodes 'PL_*')."""
    m = bpy.data.materials.new('MAT_plate'); m.use_nodes = True; nt = m.node_tree
    for n in list(nt.nodes): nt.nodes.remove(n)
    N = lambda typ, **kw: mt._n(nt, typ, (0, 0), **kw)
    V = {}
    for k, v in dict(CX=0, CY=0, W=0.1, H=0.02, R=0.01, AA=0.001, RW=0.004, HW=0.03, CORE=8.0, RIM=6.0, HALO=1.5, FILLA=1.0, SWX=-9.0).items():
        n = N('ShaderNodeValue'); n.name = n.label = 'PL_' + k; n.outputs[0].default_value = v; V[k] = n.outputs[0]

    def M(op, a, b=None, c=None):
        n = N('ShaderNodeMath', operation=op)
        for i, s in enumerate((a, b, c)):
            if s is None: continue
            if isinstance(s, (int, float)): n.inputs[i].default_value = s
            else: nt.links.new(s, n.inputs[i])
        return n.outputs[0]
    tc = N('ShaderNodeTexCoord'); sep = N('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Object'], sep.inputs[0])
    px = M('SUBTRACT', sep.outputs['X'], V['CX']); py = M('SUBTRACT', sep.outputs['Y'], V['CY'])
    qx = M('SUBTRACT', M('ABSOLUTE', px), M('SUBTRACT', V['W'], V['R'])); qy = M('SUBTRACT', M('ABSOLUTE', py), M('SUBTRACT', V['H'], V['R']))
    mx, my = M('MAXIMUM', qx, 0.0), M('MAXIMUM', qy, 0.0)
    d = M('SUBTRACT', M('ADD', M('SQRT', M('ADD', M('MULTIPLY', mx, mx), M('MULTIPLY', my, my))), M('MINIMUM', M('MAXIMUM', qx, qy), 0.0)), V['R'])
    fill = M('SUBTRACT', 0.5, M('DIVIDE', d, V['AA'])); fill = M('MINIMUM', M('MAXIMUM', fill, 0.0), 1.0)
    dr = M('DIVIDE', d, V['RW']); rim = M('POWER', 2.718, M('MULTIPLY', M('MULTIPLY', dr, dr), -1.0))
    halo = M('MULTIPLY', M('POWER', 2.718, M('MULTIPLY', M('DIVIDE', M('MAXIMUM', d, 0.0), V['HW']), -1.0)), M('SUBTRACT', 1.0, fill))
    sw = M('DIVIDE', M('SUBTRACT', sep.outputs['X'], V['SWX']), M('MULTIPLY', V['W'], 0.22))         # one light sweep along the bar
    sweep = M('MULTIPLY', M('POWER', 2.718, M('MULTIPLY', M('MULTIPLY', sw, sw), -1.0)), fill)
    e1 = N('ShaderNodeEmission'); e1.inputs['Color'].default_value = (0.045, 0.16, 1.0, 1)
    nt.links.new(M('MULTIPLY', fill, V['CORE']), e1.inputs['Strength'])
    e2 = N('ShaderNodeEmission'); e2.inputs['Color'].default_value = (0.16, 0.42, 1.0, 1)
    nt.links.new(M('ADD', M('MULTIPLY', rim, V['RIM']), M('ADD', M('MULTIPLY', halo, V['HALO']), M('MULTIPLY', sweep, 14.0))), e2.inputs['Strength'])
    add = N('ShaderNodeAddShader'); nt.links.new(e1.outputs[0], add.inputs[0]); nt.links.new(e2.outputs[0], add.inputs[1])
    alpha = M('MINIMUM', M('ADD', M('MULTIPLY', fill, V['FILLA']), M('ADD', rim, M('MULTIPLY', halo, 0.55))), 1.0)
    tr = N('ShaderNodeBsdfTransparent'); mixn = N('ShaderNodeMixShader'); out = N('ShaderNodeOutputMaterial')
    nt.links.new(alpha, mixn.inputs[0]); nt.links.new(tr.outputs[0], mixn.inputs[1]); nt.links.new(add.outputs[0], mixn.inputs[2])
    nt.links.new(mixn.outputs[0], out.inputs['Surface'])
    return m


def _dust(n=420, seed=7):
    import random
    rnd = random.Random(seed); vs, fs = [], []
    for _ in range(n):
        c = Vector((rnd.uniform(-0.55, 0.55), rnd.uniform(-0.45, 0.6), rnd.uniform(0.02, 0.5))); r = rnd.uniform(0.00025, 0.0007)
        o = len(vs); vs += [c + Vector(p) * r for p in ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))]
        fs += [(o + a, o + b, o + cc) for a, b, cc in ((0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4), (2, 0, 5), (1, 2, 5), (3, 1, 5), (0, 3, 5))]
    me = bpy.data.meshes.new('dust'); me.from_pydata(vs, [], fs); me.update()
    ob = bpy.data.objects.new('DUST', me); bpy.context.scene.collection.objects.link(ob)
    me.materials.append(mt.flat('MAT_dust', (0.9, 0.85, 0.85), 0.6, emit=0.02)); ob.visible_shadow = False
    return ob


def build(layer, res=(640, 360), samples=24):
    sc = bs.new_scene(res, samples)
    sc.frame_start, sc.frame_end = 0, NF - 1
    sc.render.use_motion_blur = True; sc.render.motion_blur_shutter = 0.5          # 180 degree shutter
    S = dict(scene=sc, layer=layer, ctrl={}, L={})
    bs.build_floor(); S['fog'] = bs.build_fog(); S['bg'] = bs.build_background()
    for cw in (('black', 'white', 'red') if layer == 'red' else (layer,)):
        O = bs.place_controller(cw, loc=H); S['ctrl'][cw] = O
        for k in ('btn_cross', 'btn_circle', 'btn_triangle', 'btn_square'): O[k]['z0'] = O[k].location.z
    # anchor points in the controller frame (from the real meshes)
    if not LOCAL:
        O = next(iter(S['ctrl'].values()))
        co = [v.co.copy() for v in O['lightbar'].data.vertices]
        R = [c for c in co if c.x > 0]; Lf = [c for c in co if c.x < 0]
        mean = lambda pts: sum(pts, Vector()) / len(pts)
        LOCAL.update(barR=mean(R), barL=mean(Lf), bars=mean(co))
        pad = [v.co for v in O['touchpad'].data.vertices]; pc = mean(pad)
        LOCAL.update(pad=pc, padL=pc + Vector((-0.022, 0.002, 0)), padR=pc + Vector((0.024, -0.002, 0)), gate=pc + Vector((0, -0.004, 0.032)),
                     centre=Vector((0, 0.004, 0.006)), top=Vector((0.012, 0.022, 0.0)),
                     face=O['btn_cross'].location.lerp(O['stickR'].location, 0.45) + Vector((0, 0, 0.006)))
    # hero rig (one rig; look() retunes it per colourway) + backdrop
    def rig(prefix, c, k, sd=1):
        c = Vector(c)
        S['L'][prefix + 'key'] = bs.area('LGT_' + prefix + 'Key', c + Vector((-0.55 * sd, -0.75, 0.75)) * k, c, (0.9 * k, 0.7 * k), 0, (1.0, 0.98, 0.96) if prefix == 'C_' else bs.COOL)
        S['L'][prefix + 'fill'] = bs.area('LGT_' + prefix + 'Fill', c + Vector((0.8 * sd, -0.6, 0.05)) * k, c, (0.6 * k, 0.6 * k), 0, (0.55, 0.7, 1.0))
        for n, sx in (('rimL', -1), ('rimR', 1)):
            S['L'][prefix + n] = bs.area('LGT_' + prefix + n, c + Vector((0.72 * sx, 0.50, 0.25)) * k, c, (0.07 * k, 0.9 * k), 0, bs.BLUE_L, spread=math.radians(120))
        S['L'][prefix + 'top'] = bs.area('LGT_' + prefix + 'Top', c + Vector((0.0, 0.10, 0.62)) * k, c, (1.1 * k, 0.10 * k), 0, bs.COOL)
    rig('H_', (0, 0, 0.088), 1.0)
    floor = bpy.data.objects['FLOOR']                    # the hero strips must not blow out in the mirror floor:
    no_floor = bpy.data.collections.new('LL_no_floor'); no_floor.objects.link(floor); no_floor.collection_objects[0].light_linking.link_state = 'EXCLUDE'
    only_floor = bpy.data.collections.new('LL_only_floor'); only_floor.objects.link(floor)
    S['no_floor'], S['only_floor'] = no_floor, only_floor
    def twin(n, size):                                    # strip keeps lighting the product; a dim floor-only twin gives the ripples something to mirror
        src = S['L'][n]; src.light_linking.receiver_collection = no_floor
        tw = bs.area('LGT_' + n + '_floor', src.location, (0, 0, 0.088), size, 0, bs.BLUE_L, spread=math.radians(120))
        tw.rotation_euler = src.rotation_euler; tw.light_linking.receiver_collection = only_floor; S['L'][n + '_floor'] = tw
    S['twin'] = twin
    S['L']['H_top'].light_linking.receiver_collection = no_floor
    twin('H_rimL', (0.07, 0.9)); twin('H_rimR', (0.07, 0.9))
    S['top_x0'] = S['L']['H_top'].location.x
    S['L']['backdrop'] = bs.area('LGT_Backdrop', (0, 5.5, 0.95), (0, 0, 0.3), (9.0, 1.2), 0, (0.10, 0.30, 1.0))
    if layer == 'red':
        Oc = bk.build_console('PS'); mt.apply_console(Oc); Oc['root'].location = CONSOLE; Oc['root'].rotation_euler = (0, 0, math.radians(-28)); S['console'] = Oc
        rig('C_', CONSOLE + Vector((0, 0, 0.22)), 1.9, sd=-1)
        S['L']['C_top'].light_linking.receiver_collection = S['no_floor']
        S['twin']('C_rimL', (0.133, 1.71)); S['twin']('C_rimR', (0.133, 1.71))
        S['L']['lineup'] = bs.area('LGT_Lineup', (-0.45, 1.25, 0.95), (0, 2.0, 0.12), (0.9, 0.5), 0, bs.COOL)
        S['L']['lineup_black'] = bs.area('LGT_LineupBlack', (-0.75, 1.75, 0.55), SLOT['black'][0], (0.35, 0.35), 0, bs.COOL)
        bpy.ops.mesh.primitive_plane_add(size=6.0); pl = bpy.context.active_object; pl.name = 'PLATE'
        pl.data.materials.append(_plate_material())
        pl.visible_shadow = pl.visible_diffuse = pl.visible_glossy = pl.visible_volume_scatter = False
        S['plate'] = pl
    S['dust'] = _dust()
    if layer == 'black': S['xf'] = mt.make_xf(S['ctrl']['black'], 'black', 'white', LOCAL['bars'])
    cam = bs.camera('CAM', (0, -0.6, 0.15), H, 50, 4.0); cam.rotation_mode = 'QUATERNION'; sc.camera = cam; S['cam'] = cam
    if layer == 'red': S['plate'].parent = cam
    S['vfx'] = vfx.build(layer, [cam_state(f, 'red')['pos'].copy() for f in range(576, 634)] if layer == 'red' else None) if VFX else {}
    return S


# ---------------------------------------------------------------------------------------------- apply
def bake(S, a, b):
    """keyframe every transform for frames a-1 .. b+1 so Cycles gets real motion blur between frames."""
    cam = S['cam']; prev = None
    bpy.context.preferences.edit.keyframe_new_interpolation_type = 'LINEAR'
    sh = [s for s in SHOTS if s['layer'] == S['layer']]
    def camkey(f, force=None):
        nonlocal prev
        st = cam_state(f, S['layer'], force); q = cam_quat(st, f)
        if prev is not None and q.dot(prev) < 0: q.negate()
        prev = q.copy(); cam.location = st['pos']; cam.rotation_quaternion = q
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
    for f in range(a - 1, b + 2):
        ci = [k for k, s in enumerate(sh) if s['a'] == f and s['cut'] and k > 0]
        if ci:                                            # hard cut: each side keeps its own motion, no blur across the cut
            camkey(f - 0.5, ci[0] - 1); prev = None; camkey(f - 0.47, ci[0])
        st = cam_state(f, S['layer']); q = cam_quat(st, f)
        if prev is not None and q.dot(prev) < 0: q.negate()
        prev = q.copy(); cam.location = st['pos']; cam.rotation_quaternion = q
        cam.keyframe_insert('location', frame=f); cam.keyframe_insert('rotation_quaternion', frame=f)
        for cw, O in S['ctrl'].items():
            loc, tilt, roll, yaw = ctrl(cw, f); r = O['root']
            r.location = loc; r.rotation_euler = (math.radians(tilt), math.radians(roll), math.radians(yaw))
            r.keyframe_insert('location', frame=f); r.keyframe_insert('rotation_euler', frame=f)
            d = parts(cw, f)
            for k in ('R2', 'L2'):
                O[k].rotation_euler.x = math.radians(-15.0) * d[k]; O[k].keyframe_insert('rotation_euler', frame=f)
            for k in ('cross', 'circle', 'triangle', 'square'):
                o = O['btn_' + k]; o.location.z = o['z0'] - 0.0013 * min(d[k], 1.0); o.keyframe_insert('location', frame=f)
            for k in ('stickL', 'stickR'):
                O[k].rotation_euler = (math.radians(d[k][0]), math.radians(d[k][1]), 0); O[k].keyframe_insert('rotation_euler', frame=f)
        if S['vfx']: vfx.bake(S['vfx'], f)
        if 'dust' in S:
            S['dust'].location = (0.02 * math.sin(f / 60.0), 0, 0.0005 * (f - 480)); S['dust'].keyframe_insert('location', frame=f)


def linearise():
    for act in bpy.data.actions:
        for layer in act.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    for fc in cb.fcurves:
                        for k in fc.keyframe_points: k.interpolation = 'LINEAR'


def apply(S, f):
    """set the frame: transforms come from the baked keys, everything else is set here from look(f)."""
    sc = S['scene']; layer = S['layer']; sc.frame_set(f)
    st = cam_state(f, layer); cam = S['cam']; cd = cam.data
    cd.lens = st['lens'] * LENS_K; cd.dof.aperture_fstop = st['fstop']
    view = (st['tgt'] - st['pos']).normalized(); sd = max(0.02, (st['focus'] - st['pos']).dot(view))
    if st['coc'] > 1e-5:                                  # deliberate defocus: shift the focal plane (thin lens)
        fmm = st['lens']; inv = 1.0 / (sd * 1000.0) - st['coc'] * st['fstop'] / (fmm * fmm); sd = 1.0 / max(inv, 1e-5) / 1000.0
    cd.dof.focus_distance = sd
    lk = look(f, layer)
    for n, (e, col) in lk['lights'].items():
        if n in S['L']:
            S['L'][n].data.energy = max(e, 0.0); S['L'][n].hide_render = e <= 1e-4
            if col is not None: S['L'][n].data.color = col
    S['L']['H_top'].location.x = S['top_x0'] + lk['top_x']
    for cw, O in S['ctrl'].items():
        for m in ('MAT_lightbar_' + cw, 'MAT_leds_' + cw):
            bpy.data.materials[m].node_tree.nodes['PULSE'].outputs[0].default_value = lk['bar']
        for lo in O['lamps']: lo.data.energy = lk['lamp']
        hide = layer == 'red' and cw != 'red' and f < 630
        for o in O.values():
            if isinstance(o, bpy.types.Object): o.hide_render = hide
        for lo in O['lamps']: lo.hide_render = hide
    if 'console' in S:
        bpy.data.materials['MAT_ps_led'].node_tree.nodes['PULSE'].outputs[0].default_value = 0.5 + 0.9 * lk['pulse']
    bpy.data.materials['MAT_fog'].node_tree.nodes['FOG_DENSITY'].outputs[0].default_value = lk['fog']
    S['dust'].hide_render = layer == 'red' and f > 640
    bgn = bpy.data.materials['MAT_bg'].node_tree.nodes
    for k in ('BASE', 'AMP', 'WAVE', 'MIX'): bgn['BG_' + k].outputs[0].default_value = lk['bg'][k]
    for k in ('COLA', 'COLB'): bgn['BG_' + k].outputs[0].default_value = (*lk['bg'][k], 1)
    for m in S.get('xf', []):                              # the colour wave: front spreads from the light bar, glowing edge
        u = (f - WAVE[0]) / float(WAVE[1] - WAVE[0])
        m.node_tree.nodes['XF_FRONT'].outputs[0].default_value = lerp(-0.02, 0.16, 0.5 * (clamp01(u) + s5(u)))
        m.node_tree.nodes['XF_GLOW'].outputs[0].default_value = 14.0 * math.sin(math.pi * clamp01(u)) ** 0.6
    (r, centre) = lk['rings']
    for i, (age, amp) in enumerate(r): bs.set_ring(i, age, amp, *centre)
    if S['vfx']: vfx.apply(S['vfx'], f)
    meta = dict(frame=f, pulse=lk['pulse'])
    from bpy_extras.object_utils import world_to_camera_view
    bpy.context.view_layer.update()
    hero = HERO[layer] if f < 630 else 'white'
    for key in ('barR', 'bars', 'centre'):
        v = world_to_camera_view(sc, cam, P(hero, key, f)); meta[key] = (v.x, 1.0 - v.y, v.z)
    if 'plate' in S:
        pl = S['plate']; pl.hide_render = f < MORPH[0] or not PLATE
        if PLATE and f >= MORPH[0]:
            g = cm.glow_morph_plate(f, *MORPH); nodes = bpy.data.materials['MAT_plate'].node_tree.nodes
            pc = cam.matrix_world.inverted() @ P('white', 'barR', f)                     # the strip in camera space
            dist = lerp(0.42, -pc.z, g['dist']); pl.location = (0, 0, -dist); pl.rotation_euler = (0, 0, 0)
            sx, sy = pc.x / -pc.z, pc.y / -pc.z
            cx, cy = lerp(sx, 0.0, g['centre']) * dist, lerp(sy, -0.012, g['centre']) * dist
            k = g['k']; beat = lk['pulse']
            vals = dict(CX=cx, CY=cy, W=g['w'] * dist, H=g['h'] * dist, R=g['r'] * dist, AA=0.0009 * dist, RW=lerp(0.004, 0.0028, k) * dist, HW=lerp(0.03, 0.012, k) * dist,
                        CORE=lerp(9.0, 0.035, k), RIM=lerp(6.0, 2.2 + 2.6 * beat, k), HALO=lerp(1.6, 0.25 + 0.5 * beat, k), FILLA=lerp(1.0, 0.93, k),
                        SWX=cx + lerp(-1.4, 1.4, clamp01(g['sweep'])) * g['w'] * dist if 0 < g['sweep'] < 1 else -99.0)
            for kk, v in vals.items(): nodes['PL_' + kk].outputs[0].default_value = v
            cd.dof.focus_distance = lerp(cd.dof.focus_distance, dist, s5((f - MORPH[0]) / 26.0))   # focus rides the plate
            meta['plate'] = dict(w=g['w'] / 0.5143, h=g['h'] / 0.5143 * 16 / 9, cy=0.012 / 0.2893 * g['centre'], k=k)
    return meta
