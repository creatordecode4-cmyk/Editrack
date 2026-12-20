import os
"""The 8 shots. Each builder creates a fresh scene for its frame range (global frame numbers).
All motion is baked from python functions of the frame (one key per frame, linear), so eases,
speed ramps and bounces are explicit and sub-frame motion blur stays correct."""
import bpy, bmesh, math, random, json
import numpy as np
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree
from .common import *
from . import can as CAN, props as PR, diorama as DIO, fx as FX, lighting as LGT

R_G = PR.R_GRAPE
rad = math.radians
# first frame of the second / third camera set-ups inside a shot (hard cuts)
INNER_CUTS = {4: [306, 347], 6: [589]}


class Ctx:
    pass


# ------------------------------------------------------------------ shared setup
def begin(shot, dio=True, fog=0.30, world=0.20, glow=1.0, mist=0.35, beads=1.0, gobo=0.0):
    scene = reset()
    x = Ctx(); x.scene = scene; x.shot = shot; x.f0, x.f1 = SHOTS[shot]
    scene.frame_start, scene.frame_end = x.f0, x.f1
    x.events = []                      # (frame, cue, note) -> sound_cues
    x.ripples = []
    x.c_fx, x.c_cam, x.c_lgt = coll('COL_FX'), coll('COL_Cam'), coll('COL_Light')
    x.world = LGT.dusk_world(scene, strength=world, glow=glow, gobo=gobo)
    x.can = CAN.build_can()
    mist = float(os.environ.get('MISFITS_MIST', mist))      # test override
    CAN.set_condensation(x.can, beads, mist)
    x.props = PR.Props()
    x.dio = DIO.build_diorama(fog=fog) if dio else None
    x.ground = make_ground(x.dio['slab']) if dio else None
    x.clock = None
    return x


def finish(x):
    if x.dio is not None:
        x.dio['water'].data.materials[0] = DIO.mat_water_surface(x.ripples[:14])
    x.events.sort()
    return x


def make_ground(slab):
    me = slab.data
    bvh = BVHTree.FromPolygons([v.co.copy() for v in me.vertices], [tuple(p.vertices) for p in me.polygons])
    def ground(px, py):
        hit = bvh.ray_cast(Vector((px, py, 1.0)), Vector((0, 0, -1)))
        if hit[0] is None or hit[0].z < DIO.WATER_Z + 0.001:
            return None
        return hit[0].z
    return ground


def cam_anim(x, lens, fn, fstop=4.0, name='CAM'):
    cam, tgt, foc = LGT.camera(name, lens, x.c_cam, fstop=fstop)
    def cf(f):
        d = fn(f); return dict(loc=d['pos'])
    bake(cam, x.f0, x.f1, cf)
    bake(tgt, x.f0, x.f1, lambda f: dict(loc=fn(f)['tgt']))
    bake(foc, x.f0, x.f1, lambda f: dict(loc=fn(f).get('focus', fn(f)['tgt'])))
    # hard cuts inside a shot: hold the last frame before the cut so motion blur
    # (shutter opens at the frame, see render.py) never smears across the cut
    for cut in INNER_CUTS.get(x.shot, []):
        for o in (cam, tgt, foc):
            for fc in fcurves_of(o):
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - (cut - 1)) < 0.01:
                        kp.interpolation = 'CONSTANT'
    x.scene.camera = cam
    x.cam = cam
    return cam


def can_anim(x, fn):
    """fn(f) -> dict(base=(x,y,z), tilt=(rx,ry,rz) rad, yaw=rad)"""
    c = x.can
    bake(c['root'], x.f0, x.f1, lambda f: dict(loc=fn(f)['base'], rot=(0, 0, fn(f).get('yaw', 0.0))))
    bake(c['pivot'], x.f0, x.f1, lambda f: dict(rot=fn(f).get('tilt', (0, 0, 0))))


def set_lights(x, center, key=8.0, strip=4.5, rim=11.0, fill=1.0, front=-90.0, strip_side=1, set_back=40.0, kick=8.0):
    x.rig = LGT.can_rig(x.c_lgt, target=center, key=key, strip=strip, rim=rim, fill=fill, front=front,
                        strip_side=strip_side)
    if x.dio is not None and set_back > 0:
        LGT.area('LGT_SetBack', (0.6, 2.6, 1.3), (0, 0.3, 0), 2.0, set_back, hexc(PAL['glow'])[:3], size_y=1.0, c=x.c_lgt)
        LGT.area('LGT_SetKick', (-1.3, 0.5, 0.45), (0, 0.2, 0), 0.8, kick, hexc(PAL['teal'])[:3], c=x.c_lgt)
    return x.rig


def bob(f, amp=0.004, period=70.0, phase=0.0):
    return amp * math.sin(2 * math.pi * f / period + phase)


# ------------------------------------------------------------------ grape bounce sim
def sim_grape(x, obj, p0, v0, f_start, f_end, rest=0.42, lid=None, g=9.81, tscale=0.5, spin=(3.0, 2.0, 1.0),
              kick=(0, 0), radius=None, name='grape', record=True):
    """Hand-rolled rigid bounce (parabolas + restitution), baked to keys. tscale = slow motion
    factor of the shot (0.5 = filmed at 48 fps). Records impact events / water ripples."""
    R = radius or R_G * obj.scale[0]
    dt_f = tscale / FPS; sub = 12; dt = dt_f / sub
    p = Vector(p0); v = Vector(v0); rot = Vector(obj.rotation_euler[:]); w = Vector(spin)
    state = 'air'; t_w = 0.0; z_rest = 0.0
    out = {}
    for f in range(x.f0 - 2, x.f1 + 3):
        if f < f_start:
            out[f] = (Vector(p0), rot.copy()); continue
        out[f] = (p.copy(), rot.copy())
        if f > f_end:
            continue
        for s in range(sub):
            if state == 'water':
                t_w += dt
                p.z = z_rest - 0.010 * math.exp(-5.0 * t_w) * math.cos(13.0 * t_w)
                p.x += v.x * dt; p.y += v.y * dt
                v *= (1 - 3.0 * dt); w *= (1 - 3.0 * dt)
                rot += w * dt
                continue
            v.z -= g * dt
            p += v * dt
            rot += w * dt
            zs = x.ground(p.x, p.y) if x.ground else 0.0
            if lid is not None and v.z < 0:
                dx, dy = p.x - lid[0], p.y - lid[1]
                if math.hypot(dx, dy) < lid[3] and lid[2] - 0.012 < p.z - R < lid[2]:
                    p.z = lid[2] + R
                    v.z = -v.z * 0.55
                    v.x += kick[0]; v.y += kick[1]
                    w = Vector((v.y, -v.x, 0)) / R * 0.7 + Vector((2, 1, 3))
                    if record:
                        x.events.append((f, 'grape_hit_lid', 'metallic tink'))
                    continue
            if zs is not None and p.z - R < zs and v.z < 0:
                p.z = zs + R
                if abs(v.z) > 0.22:
                    if record:
                        x.events.append((f, 'grape_hit_stone', 'soft thud %.2f' % abs(v.z)))
                    v.z = -v.z * rest
                    v.x *= 0.78; v.y *= 0.78
                    w = Vector((v.y, -v.x, 0)) / R * 0.8
                else:
                    v.z = 0.0
                    v.x *= (1 - 5.0 * dt); v.y *= (1 - 5.0 * dt)
                    w = Vector((v.y, -v.x, 0)) / R
            elif zs is None and p.z - R * 0.3 < DIO.WATER_Z and v.z < 0:
                state = 'water'; t_w = 0.0; z_rest = DIO.WATER_Z + 0.25 * R
                if record:
                    x.events.append((f, 'water_plip', 'grape into water'))
                    x.ripples.append((p.x, p.y, f, min(1.6, 0.6 + abs(v.z))))
                v.z = 0; v.x *= 0.3; v.y *= 0.3
    bake(obj, x.f0, x.f1, lambda f: dict(loc=out[f][0], rot=out[f][1]), pad=1)
    return out


def fall_height(frames, tscale=0.5, g=9.81):
    t = frames * tscale / FPS
    return 0.5 * g * t * t


# ====================================================================== SHOT 1
def shot1(clay=False):
    """Hook. Can on the wet stone, mirrored in the water; one grape drops on the lid and bounces off."""
    x = begin(1, gobo=0.5)
    can_anim(x, lambda f: dict(base=(0, 0, 0)))
    g1 = x.props.grape((0, 0, 1), 1.05, rot=(0.3, 0.2, 0))
    hit_f = 30
    h = fall_height(hit_f - 8)
    sim_grape(x, g1, (0.004, -0.007, CAN.H_CAN + R_G * 1.05 + h), (0, 0, 0), 8, 72,
              lid=(0, 0, CAN.H_CAN - 0.0005, 0.0262), kick=(-0.16, -0.30), rest=0.40)
    def cam(f):
        t = smoother(seg(f, x.f0 - 10, x.f1 + 10))
        return dict(pos=(0.015 - 0.015 * t, -0.66 + 0.12 * t, 0.046 + 0.006 * t), tgt=(0, 0, 0.060),
                    focus=(0, -CAN.R_BODY, 0.08))
    cam_anim(x, 50, cam, fstop=4.0)
    set_lights(x, (0, 0, 0.067))
    return finish(x)


# ====================================================================== SHOT 2
def shot2(clay=False):
    """Grape rain. A dozen grapes drop and bounce on stone and water; on the 3rd beat the can lifts 6 cm, tilts 15 deg."""
    x = begin(2)
    rnd = random.Random(21)
    beat = 108
    def canf(f):
        t = back_out(seg(f, beat, beat + 30), 1.2)
        tt = smoother(seg(f, beat + 2, beat + 40))
        z = 0.06 * t + bob(f, 0.003, 60) * tt
        return dict(base=(0, 0, z), tilt=(rad(-3) * tt, rad(15) * tt, 0), yaw=rad(-6) * tt)
    can_anim(x, canf)
    x.events.append((beat, 'lift_whoosh', 'can lifts 6 cm and tilts'))
    # (land frame, x, y) : three beat hits on the stone in front, the rest around / into the water
    drops = [(84, -0.085, -0.050), (96, 0.080, -0.060), (108, 0.010, -0.098),
             (90, -0.22, -0.16), (101, 0.24, -0.10), (113, -0.11, -0.25), (120, 0.115, 0.015), (126, -0.115, 0.035),
             (133, 0.17, -0.24), (140, -0.30, -0.02), (147, 0.055, -0.20), (104, 0.33, 0.06), (118, -0.05, 0.10)]
    for i, (lf, px, py) in enumerate(drops):
        s = rnd.uniform(0.88, 1.12)
        g = x.props.grape((px, py, 1), s, rnd=rnd)
        nfall = 16
        zs = x.ground(px, py)
        z0 = (zs if zs is not None else DIO.WATER_Z) + R_G * s + fall_height(nfall)
        out_dir = Vector((px, py, 0)).normalized()
        v0 = (out_dir.x * 0.10 + rnd.uniform(-0.04, 0.04), out_dir.y * 0.10 + rnd.uniform(-0.04, 0.04), 0)
        sim_grape(x, g, (px - v0[0] * nfall * 0.5 / FPS, py - v0[1] * nfall * 0.5 / FPS, z0), v0, lf - nfall, 168,
                  rest=rnd.uniform(0.38, 0.5), spin=(rnd.uniform(-4, 4), rnd.uniform(-4, 4), rnd.uniform(-2, 2)))
    def cam(f):
        t = smoother(seg(f, x.f0 - 8, x.f1 + 8))
        az = rad(-90 - 11 + 22 * t)
        lift = smoother(seg(f, beat, beat + 36))
        return dict(pos=(0.62 * math.cos(az), 0.62 * math.sin(az), 0.105 + 0.02 * lift), tgt=(0, 0, 0.070 + 0.040 * lift),
                    focus=(0, -CAN.R_BODY, 0.07 + 0.05 * lift))
    cam_anim(x, 35, cam, fstop=5.6)
    set_lights(x, (0, 0, 0.09))
    return finish(x)


# ====================================================================== SHOT 3
SNAP = 237


def shot3(clay=False):
    """Ring spin. Three rings counter-rotate (2 full turns so the logo lands on camera), snap shut with a fizz puff."""
    x = begin(3)
    zc = 0.09
    def canf(f):
        t = smoother(seg(f, x.f0 - 1, x.f0 + 12))
        k = 1 - t
        # squash pulse at the snap
        return dict(base=(0, 0, 0.06 + (zc - 0.06) * t + bob(f, 0.0025, 64)), tilt=(rad(-3) * k, rad(15) * k, 0), yaw=rad(-6) * k)
    can_anim(x, canf)
    rings = x.can['rings']
    def gap(f):
        o = back_out(seg(f, 177, 189), 2.0)
        c = ease_in(seg(f, SNAP - 5, SNAP), 3)
        return 0.015 * o * (1 - c)
    def spin(f):
        return 2 * math.pi * 2.0 * (seg(f, 183, SNAP) ** 2.3)       # accelerates into the snap
    def pulse(f):
        t = seg(f, SNAP, SNAP + 7)
        return 1.0 if t <= 0 or t >= 1 else 1 + 0.03 * math.sin(t * math.pi * 2) * (1 - t)
    bake(rings['top'], x.f0, x.f1, lambda f: dict(loc=(0, 0, gap(f)), rot=(0, 0, spin(f))))
    bake(rings['mid'], x.f0, x.f1, lambda f: dict(loc=(0, 0, 0), rot=(0, 0, -spin(f))))
    bake(rings['bot'], x.f0, x.f1, lambda f: dict(loc=(0, 0, -gap(f)), rot=(0, 0, spin(f))))
    bake(x.can['geo'], x.f0, x.f1, lambda f: dict(scale=(2 - pulse(f), 2 - pulse(f), pulse(f))))
    x.events += [(177, 'ring_split', 'three rings separate'), (184, 'ring_whirr', 'spin whirr rising to frame %d' % SNAP),
                 (SNAP, 'snap_hit', 'rings snap shut on the logo'), (SNAP, 'fizz_puff', 'short fizz'),
                 (SNAP + 2, 'droplets_fling', 'droplet ticks')]
    # fizz puff + flung droplets at the snap
    x.clock = FX.make_clock(x.c_fx)
    rs = np.random.RandomState(3)
    ts = SNAP / FPS
    cz = zc + 0.004
    p, v, t0, life, size = FX.radial_burst(rs, 420, (0, 0, cz), CAN.R_BODY + 0.0005, (0.0, CAN.H_CAN),
                                           speed=(0.5, 2.0), up=0.15, t0=(ts, ts + 0.03), life=(0.35, 0.8),
                                           size=(0.0003, 0.0015))
    FX.particles('FX_SnapDrops', x.c_fx, x.clock, x.can['water'], p, v, t0, life, size, tau=0.35)
    mist = FX.mat_mist(0.22)
    for zcut in (CAN.Z_CUT1, CAN.Z_CUT2):
        p, v, t0, life, size = FX.radial_burst(rs, 800, (0, 0, cz + zcut), CAN.R_BODY, (-0.003, 0.003),
                                               speed=(0.6, 2.4), up=0.0, t0=(ts, ts + 0.04), life=(0.25, 0.6),
                                               size=(0.0002, 0.0009))
        FX.particles('FX_SnapMist_%d' % int(zcut * 1000), x.c_fx, x.clock, mist, p, v, t0, life, size,
                     gravity=(0, 0, 0.6), tau=0.045, subdiv=1)
    cy = zc + CAN.H_CAN / 2
    cam_anim(x, 85, lambda f: dict(pos=(0, -1.02, cy + 0.004), tgt=(0, 0, cy + 0.002), focus=(0, -CAN.R_BODY, cy)), fstop=5.6)
    set_lights(x, (0, 0, cy))
    return finish(x)


# ====================================================================== SHOT 4
def shot4(clay=False):
    """Macro label: three tight passes (logo letters, goggles, tagline). Cuts at 12.7 s and 14.4 s."""
    x = begin(4, dio=False, mist=1.0, beads=1.0, world=0.22)
    zb = 0.09
    can_anim(x, lambda f: dict(base=(0, 0, zb), yaw=rad(1.5) * math.sin(f / 40.0)))
    streaks, drop = CAN.build_drips(x.can['geo'], x.can['coll'], x.can['water'])
    # one drop runs down over the logo (stick - slip)
    def dropf(f):
        t = seg(f, 271, 301)
        s = 0.5 * smooth(seg(t, 0.0, 0.25)) + 0.2 * smooth(seg(t, 0.38, 0.55)) + 0.3 * ease_in(seg(t, 0.62, 1.0), 2)
        return dict(loc=(0, 0, 0.1125 - 0.030 * s), rot=(0, 0, rad(-7.0 + 1.2 * math.sin(s * 9))))
    bake(drop, x.f0, x.f1, dropf)
    x.events += [(272, 'droplet_tick', 'drop starts to run'), (296, 'droplet_tick', 'drop runs off')]
    R = CAN.R_BODY
    def cam(f):
        if f <= 305:                                    # A: MISFITS letters
            t = seg(f, 265, 305); e = lerp(-0.5, 0.5, smooth(0.15 + 0.7 * t))
            px = 0.034 * e
            return dict(pos=(px * 1.5, -R - 0.165, zb + 0.0995), tgt=(px, -R, zb + 0.0985), focus=(px, -R, zb + 0.0985))
        if f <= 346:                                    # B: goggles
            t = seg(f, 306, 346); e = smooth(0.15 + 0.7 * t)
            px = lerp(0.009, -0.006, e); pz = zb + lerp(0.089, 0.080, e)
            return dict(pos=(px * 1.3 + 0.012, -R - 0.135, pz + 0.006), tgt=(px, -R, pz), focus=(px, -R, pz))
        t = seg(f, 347, 384); e = lerp(-0.5, 0.5, smooth(0.15 + 0.7 * t))  # C: tagline
        px = 0.030 * e
        return dict(pos=(px * 1.4, -R - 0.150, zb + 0.1175), tgt=(px, -R, zb + 0.1165), focus=(px, -R, zb + 0.1165))
    cam_anim(x, 100, cam, fstop=6.3)
    set_lights(x, (0, 0, zb + 0.067), key=7.0, strip=3.0, rim=10.0, fill=1.2)
    return finish(x)


# ====================================================================== SHOT 5
def shot5(clay=False):
    """Ingredient orbit: can floats upright, slow turn; chicory flowers + root, lemon wedges, grape halves in 3 depth layers."""
    x = begin(5)
    zb = 0.09; C = Vector((0, 0, zb + 0.067))
    can_anim(x, lambda f: dict(base=(0, 0, zb + bob(f, 0.004, 90)), yaw=rad(lerp(14, -12, smooth(seg(f, x.f0 - 6, x.f1 + 6)))),
                               tilt=(rad(2) * math.sin(f / 50.0), rad(3) * math.sin(f / 37.0), 0)))
    P = x.props; rnd = random.Random(5)
    items = []
    def add(o, pos, rotspeed=(0.2, 0.3, 0.1), amp=0.006, drift=(0, 0, 0)):
        pos = Vector(pos)
        if pos.y < 0.2:                       # mid + foreground layers: pull in for the tighter 0.6 m camera
            pos.x *= 0.80; pos.z *= 0.80
        if pos.y < -0.2:
            pos.y *= 0.68
        items.append((o, pos, Vector(o.rotation_euler[:]), Vector(rotspeed), amp, rnd.uniform(0, 6.28), Vector(drift)))
    # --- mid layer (around the can) : offsets from can centre (x right, y away from camera, z up)
    add(P.flower(rot=(rad(72), 0, rad(-20)), scale=1.25, seed=1, stem=False), (-0.165, 0.02, 0.085))
    add(P.flower(rot=(rad(58), rad(10), rad(30)), scale=1.1, seed=2), (0.125, -0.03, -0.092))
    add(P.flower(rot=(rad(80), 0, rad(15)), scale=0.95, seed=3, stem=False), (-0.085, 0.07, -0.105))
    add(P.root(rot=(rad(15), rad(28), rad(10)), scale=0.62), (0.135, 0.04, 0.045), rotspeed=(0.05, 0.08, 0.1))
    add(P.wedge(rot=(rad(95), rad(20), rad(200)), scale=0.95), (-0.125, -0.02, -0.035))
    add(P.wedge(rot=(rad(60), rad(-30), rad(150)), scale=0.85), (0.215, 0.09, -0.125))
    add(P.wedge(rot=(rad(110), rad(40), rad(170)), scale=0.8), (-0.265, 0.10, 0.03))
    add(P.grape_half(rot=(0, rad(10), rad(100)), scale=1.25), (-0.078, -0.05, 0.040))
    add(P.grape_half(rot=(rad(20), rad(-15), rad(70)), scale=1.15), (0.092, -0.06, 0.125))
    add(P.grape_half(rot=(rad(-10), rad(5), rad(120)), scale=1.1), (-0.205, 0.0, -0.115))
    for pos in ((0.06, -0.04, -0.065), (-0.115, 0.04, 0.130), (0.17, 0.02, 0.165), (-0.30, 0.06, 0.135), (0.30, 0.10, -0.02)):
        add(P.grape(scale=rnd.uniform(0.9, 1.15), rnd=rnd), pos, rotspeed=(0.5, 0.4, 0.3))
    # --- back layer (soft)
    add(P.flower(rot=(rad(75), 0, rad(40)), scale=1.5, seed=4), (0.36, 0.42, 0.17))
    add(P.flower(rot=(rad(70), 0, rad(-30)), scale=1.4, seed=5), (-0.40, 0.50, -0.10))
    add(P.wedge(rot=(rad(80), 0, rad(160)), scale=1.3), (-0.10, 0.55, 0.20))
    add(P.root(rot=(rad(-20), rad(60), 0), scale=0.8), (0.50, 0.48, -0.10), rotspeed=(0.05, 0.05, 0.05))
    for pos in ((0.22, 0.38, -0.16), (-0.26, 0.34, 0.20), (0.52, 0.5, 0.08), (-0.55, 0.6, 0.12), (0.05, 0.6, -0.14)):
        add(P.grape(scale=rnd.uniform(1.0, 1.4), rnd=rnd), pos, rotspeed=(0.4, 0.3, 0.3))
    # --- foreground, out of focus: a grape crosses the frame, a wedge sits in the corner
    add(P.grape(scale=1.2, rnd=rnd), (-0.26, -0.47, -0.035), rotspeed=(0.9, 0.5, 0.2), drift=(0.34, 0, 0.05))
    add(P.wedge(rot=(rad(70), rad(10), rad(190)), scale=0.9), (0.27, -0.42, -0.085), drift=(-0.03, 0, 0.015))
    add(P.grape_half(rot=(0, 0, rad(95)), scale=1.1), (-0.23, -0.40, 0.085), drift=(0.04, 0, -0.02))
    for o, pos, rot0, rs, amp, ph, drift in items:
        def fn(f, pos=pos, rot0=rot0, rs=rs, amp=amp, ph=ph, drift=drift):
            t = (f - x.f0) / FPS; u = seg(f, x.f0, x.f1)
            p = C + pos + drift * (u - 0.5) + Vector((amp * 0.5 * math.sin(t * 0.9 + ph), 0, amp * math.sin(t * 1.3 + ph)))
            return dict(loc=p, rot=rot0 + rs * t)
        bake(o if o.parent is None else o, x.f0, x.f1, fn)
    def cam(f):
        t = smoother(seg(f, x.f0 - 10, x.f1 + 10))
        az = rad(-90 - 14 + 30 * t)
        pos = Vector((0.60 * math.cos(az), 0.60 * math.sin(az), C.z + 0.028))
        right = Vector((-math.sin(az), math.cos(az), 0))
        tgt = C + right * 0.060 + Vector((0, 0, 0.0))
        return dict(pos=pos, tgt=tgt, focus=C + Vector((0, -CAN.R_BODY, 0)))
    cam_anim(x, 50, cam, fstop=2.8)
    set_lights(x, tuple(C), key=9.0, strip=4.5, rim=13.0, fill=1.5)
    x.events.append((x.f0, 'float_bed', 'soft airy pad under the orbit'))
    return finish(x)


# ====================================================================== SHOT 6
CRACK = 548


def clock6(f):
    """seconds. Real time up to the crack, then a fast ramp into ~28x slow motion for the crown."""
    def speed(ff):
        if ff < CRACK:
            return 1.0
        if ff < CRACK + 2:
            return lerp(1.0, 0.10, seg(ff, CRACK, CRACK + 2))
        return lerp(0.10, 0.027, smooth(seg(ff, CRACK + 2, CRACK + 10)))
    t = 0.0; n = 4
    steps = int(round((f - 520) * n))
    for i in range(steps):
        t += speed(520 + i / n) / (FPS * n)
    return 520 / FPS + t


def shot6(clay=False):
    """Crack: tab lifts, mouth opens, fizz jets up, purple crown wraps the can (speed ramp to slow motion)."""
    x = begin(6)
    zb = 0.09
    can_anim(x, lambda f: dict(base=(0, 0, zb + bob(f, 0.002, 90)), yaw=rad(-8)))
    can = x.can
    # tab + mouth
    def tabf(f):
        up = ease_out(seg(f, 537, CRACK), 2); back = smooth(seg(f, CRACK + 2, CRACK + 12))
        return dict(rot=(rad(-2 + 30 * up - 22 * back), 0, 0))
    bake(can['tab_pivot'], x.f0, x.f1, tabf)
    hide(can['mouth'], False)
    bake(can['mouth'], x.f0, x.f1, lambda f: dict(scale=(1, max(0.0001, ease_out(seg(f, CRACK - 1, CRACK + 2), 2)), 1)))
    x.events += [(537, 'tab_lift', 'tab creak'), (CRACK, 'tab_crack', 'sharp crack + psst'), (CRACK, 'fizz', 'fizz jet, long tail'),
                 (CRACK + 3, 'splash', 'liquid crown, pitched down for slow motion'), (589, 'cut_wide', 'slow-mo whoosh')]
    x.clock = FX.make_clock(x.c_fx, clock6, 520, 660)
    tcr = clock6(CRACK)
    liquid = FX.mat_liquid()
    lid_c = Vector((0, 0, zb + CAN.Z_PANEL + 0.0012))
    par = can['root']
    crown = FX.build_crown(x.c_fx, x.clock, liquid, tcr + 0.006, origin=(0, 0, CAN.Z_PANEL + 0.0012), r0=0.013, vr=0.36,
                           vz=0.80, lobes=8, max_age=0.5, seed=2, name='FX_Crown')
    jet = FX.build_crown(x.c_fx, x.clock, liquid, tcr, origin=(0, CAN.MOUTH_C[1] * 0.6, CAN.Z_PANEL + 0.001), r0=0.0035,
                         vr=0.045, vz=1.35, lobes=5, max_age=0.5, seed=7, name='FX_Jet', thickness=0.0016)
    for o in (crown, jet):
        o.parent = par
    rs = np.random.RandomState(6)
    # crown rim droplets (same launch as the sheet, a bit faster)
    n = 320
    a = rs.uniform(0, 2 * np.pi, n); k = rs.uniform(1.0, 1.45, n)
    p0 = np.stack([0.013 * np.cos(a), 0.013 * np.sin(a), np.full(n, CAN.Z_PANEL + 0.0012)], 1)
    v0 = np.stack([0.36 * k * np.cos(a), 0.36 * k * np.sin(a), 0.80 * k * rs.uniform(0.9, 1.15, n)], 1)
    FX.particles('FX_CrownDrops', x.c_fx, x.clock, liquid, p0, v0, tcr + 0.006 + rs.uniform(0, 0.02, n),
                 np.full(n, 3.0), 0.0006 + 0.0022 * rs.uniform(0, 1, n) ** 2.4, parent=par)
    # fizz: fine droplets jetting from the mouth, heavy drag so they hang in slow motion
    mo = (0, CAN.MOUTH_C[1], CAN.Z_PANEL + 0.001)
    p, v, t0, life, size = FX.burst(rs, 900, mo, (0, -0.12, 1), speed=(0.8, 3.6), spread=0.33, t0=(tcr, tcr + 0.10),
                                    life=(0.5, 3.0), size=(0.00025, 0.0011), ring=0.004)
    FX.particles('FX_FizzDrops', x.c_fx, x.clock, can['water'], p, v, t0, life, size, tau=0.035, parent=par, subdiv=1)
    p, v, t0, life, size = FX.burst(rs, 1500, mo, (0, -0.1, 1), speed=(0.5, 2.6), spread=0.5, t0=(tcr, tcr + 0.14),
                                    life=(0.4, 3.0), size=(0.00025, 0.0011), ring=0.005)
    FX.particles('FX_FizzMist', x.c_fx, x.clock, FX.mat_mist(0.28), p, v, t0, life, size, gravity=(0, 0, 1.2), tau=0.03,
                 parent=par, subdiv=1)
    CUT = 589
    def cam(f):
        if f < CUT:
            t = smoother(seg(f, x.f0 - 6, CUT + 4))
            pos = Vector((0.125, -0.335, zb + 0.34)) + (lid_c - Vector((0.125, -0.335, zb + 0.34))) * 0.10 * t
            tg = lid_c + Vector((0, -0.004, 0.004 + 0.012 * seg(f, CRACK, CUT)))
            return dict(pos=pos, tgt=tg, focus=lid_c + Vector((0, -0.012, 0)))
        t = smoother(seg(f, CUT - 6, x.f1 + 6))
        return dict(pos=(0.10 - 0.02 * t, -1.08 + 0.05 * t, zb + 0.150), tgt=(0.095, 0, zb + 0.083),
                    focus=(0, -CAN.R_BODY, zb + 0.08))
    cam_anim(x, 85, cam, fstop=4.0)
    rig = set_lights(x, (0, 0, zb + 0.09), key=8.0, strip=4.0, rim=24.0, fill=1.2)
    # the high three-quarter close-up looks straight down onto the bare lid: the back lights that
    # make the crown glow in the wide would clip it to white, so they run lower until the cut
    kr = float(os.environ.get('MISFITS_S6_RIM', 0.25)); kk = float(os.environ.get('MISFITS_S6_KEY', 0.55))
    for nm, k in (('rim', kr), ('rim2', kr), ('key', kk)):
        L = rig[nm].data; full = L.energy
        for f, e in ((x.f0 - 2, full * k), (CUT - 1, full * k), (CUT, full), (x.f1 + 2, full)):
            L.energy = e; L.keyframe_insert('energy', frame=f)
    return finish(x)


# ====================================================================== SHOT 7
def shot7(clay=False):
    """Bubble world: back-lit purple liquid full of rising bubbles; the can drifts through, turning to its front."""
    x = begin(7, dio=False, mist=0.0, beads=0.0, world=0.10, glow=0.6)
    for o in x.can['meshes'].values():
        o.modifiers['Condensation'].show_render = False; o.modifiers['Condensation'].show_viewport = False
    # back-lit liquid: a large emissive gradient behind the action
    bm = bmesh.new(); uv = bm.loops.layers.uv.verify()
    vs = [bm.verts.new(p) for p in ((-1.25, 0, -0.75), (1.25, 0, -0.75), (1.25, 0, 0.75), (-1.25, 0, 0.75))]
    fc = bm.faces.new(vs)
    for lp, t in zip(fc.loops, ((0, 0), (1, 0), (1, 1), (0, 1))):
        lp[uv].uv = t
    back = obj_from_bm('FX_LiquidBack', bm, x.c_fx, smooth=False); back.location = (0, 1.6, 0)
    m, n, l, b, out = new_mat('MAT_LiquidBack'); n.remove(b)
    tc = N(n, 'ShaderNodeTexCoord', (-900, 0))
    d = vmath(n, l, 'DISTANCE', tc.outputs['UV'], (0.5, 0.56, 0)).outputs['Value']
    r = ramp(n, l, d, [(0.0, hexc('#D9BCFF')), (0.10, hexc('#8A4FE0')), (0.26, hexc('#3F1888')), (0.46, hexc('#12062A'))], 'EASE')
    nz = N(n, 'ShaderNodeTexNoise', (-700, -300)); nz.noise_dimensions = '4D'; nz.name = 'Caust'; sset(nz, Scale=7.0, Detail=3.0)
    l.new(tc.outputs['UV'], nz.inputs['Vector'])
    frame_driver(m.node_tree, 'nodes["Caust"].inputs["W"].default_value', 'frame/60.0')
    st = math_node(n, l, 'MULTIPLY_ADD', nz.outputs[0], 1.0, 0.35)
    em = N(n, 'ShaderNodeEmission', (0, 0)); l.new(r.outputs[0], em.inputs['Color']); l.new(st, em.inputs['Strength'])
    l.new(em.outputs[0], out.inputs['Surface'])
    back.data.materials.append(m)
    x.clock = FX.make_clock(x.c_fx)
    rs = np.random.RandomState(7)
    n_b = 2400
    size = 0.0009 + 0.0075 * rs.uniform(0, 1, n_b) ** 3.2
    p0 = np.stack([rs.uniform(-0.75, 0.75, n_b), rs.uniform(-0.62, 1.1, n_b), rs.uniform(-1.5, 0.45, n_b)], 1)
    # keep a clear channel around the can's path
    near = (np.abs(p0[:, 0] + 0.03) < 0.075) & (np.abs(p0[:, 1]) < 0.09)
    p0[near, 1] += 0.2
    vz = 0.10 + 22.0 * size * rs.uniform(0.7, 1.3, n_b)
    v0 = np.stack([rs.normal(0, 0.006, n_b), rs.normal(0, 0.006, n_b), vz], 1)
    FX.particles('FX_Bubbles', x.c_fx, x.clock, FX.mat_bubble(), p0, v0, np.full(n_b, x.f0 / FPS - 2.0), np.full(n_b, 60.0), size,
                 gravity=(0, 0, 0), wobble=0.004)
    # fine bubbles streaming off the can
    def canpos(f):
        t = smoother(seg(f, x.f0 - 4, x.f1 + 10))
        return Vector((lerp(-0.105, 0.0, t), lerp(0.06, 0.0, t), lerp(-0.125, -0.067, t) + bob(f, 0.003, 80)))
    nn = 500
    fr = rs.uniform(x.f0 - 20, x.f1, nn)
    pc = np.array([canpos(ff)[:] for ff in fr])
    a = rs.uniform(0, 2 * np.pi, nn)
    ps = pc + np.stack([0.027 * np.cos(a), 0.027 * np.sin(a), rs.uniform(0.0, 0.134, nn)], 1)
    FX.particles('FX_CanBubbles', x.c_fx, x.clock, FX.mat_bubble(), ps, np.stack([np.zeros(nn), np.zeros(nn), rs.uniform(0.12, 0.3, nn)], 1),
                 fr / FPS, np.full(nn, 6.0), rs.uniform(0.0005, 0.0018, nn), gravity=(0, 0, 0), wobble=0.002, subdiv=1)
    def canf(f):
        t = smoother(seg(f, x.f0 - 4, x.f1 + 10))
        return dict(base=canpos(f), yaw=rad(lerp(-48, 0, t)), tilt=(rad(lerp(10, 2, t)), rad(lerp(20, 3, t)), 0))
    can_anim(x, canf)
    def cam(f):
        t = smoother(seg(f, x.f0 - 10, x.f1 + 10))
        c = canpos(f) + Vector((0, 0, 0.067))
        return dict(pos=(0.0, -0.78 + 0.08 * t, 0.0), tgt=(c.x * 0.35, 0, c.z * 0.5), focus=c + Vector((0, -CAN.R_BODY, 0)))
    cam_anim(x, 50, cam, fstop=2.8)
    set_lights(x, (0, 0, 0.0), key=6.0, strip=4.0, rim=9.0, fill=0.8)
    x.events += [(x.f0, 'underwater_bed', 'muffled bubble bed for the whole shot'), (x.f0, 'match_cut', 'low whoomp')]
    return finish(x)


# ====================================================================== SHOT 8
LAND = 766


def shot8(clay=False):
    """Lockup: can lands on the stone (ripple), grapes / chicory / lemon settle around it. Hold. (fade is done in post)"""
    x = begin(8, gobo=0.5)
    def canf(f):
        t = seg(f, x.f0 - 4, LAND)
        z = 0.235 * (1 - t) ** 1.0 * (1 - ease_in(t, 2) * 0.0)
        z = 0.235 * (1 - ease_in(t, 2.2))
        k = 1 - smooth(seg(f, x.f0 - 4, LAND - 4))
        return dict(base=(0, 0, max(0.0, z)), tilt=(rad(2) * k, rad(4) * k, 0), yaw=rad(-10) * k)
    can_anim(x, canf)
    x.events += [(LAND, 'landing_thud', 'can lands on the stone'), (LAND, 'water_ripple', 'ring ripple from the slab'),
                 (814, 'final_shimmer', 'end line appears'), (901, 'fade_out', 'picture fades, tail rings out')]
    for k in range(5):
        a = k * 1.26 + 0.3
        x.ripples.append((0.20 * math.cos(a), 0.15 * math.sin(a), LAND - 6, 0.9))
    x.ripples.append((0.0, -0.16, LAND - 4, 1.2))
    P = x.props; rnd = random.Random(8)
    # the bunch drops in on the left
    bunch = P.bunch((0, 0, 0), n=24, seed=5, rot=(0, 0, rad(-65)))
    bx, by = -0.092, -0.028
    def bunchf(f):
        t0, t1 = 771, 786
        t = seg(f, t0, t1)
        z = 0.30 * (1 - ease_in(t, 2.0))
        b2 = seg(f, t1, t1 + 9)
        z += 0.010 * math.sin(b2 * math.pi) * (1 if 0 < b2 < 1 else 0)
        return dict(loc=(bx, by, z + 0.001), rot=(rad(4) * (1 - smooth(seg(f, t0, t1 + 9))), 0, rad(-65)))
    bake(bunch, x.f0, x.f1, bunchf)
    x.events.append((786, 'grape_bunch_land', 'soft cluster thud'))
    # loose grapes bounce in
    for i, (lf, px, py) in enumerate([(778, 0.072, -0.066), (784, 0.104, -0.018), (790, -0.020, -0.094),
                                      (795, 0.040, -0.100), (801, 0.125, 0.030), (788, 0.21, -0.17)]):
        s = rnd.uniform(0.9, 1.1)
        g = P.grape((px, py, 1), s, rnd=rnd)
        nfall = 16
        zs = x.ground(px, py)
        z0 = (zs if zs is not None else DIO.WATER_Z) + R_G * s + fall_height(nfall)
        sim_grape(x, g, (px, py, z0), (rnd.uniform(-0.03, 0.03), rnd.uniform(-0.03, 0.0), 0), lf - nfall, 860,
                  rest=0.33, spin=(rnd.uniform(-3, 3), rnd.uniform(-3, 3), 0))
    # chicory flowers flutter down
    for i, (lf, px, py, pz, rot) in enumerate([(806, 0.062, -0.052, 0.010, (rad(25), rad(-8), rad(40))),
                                               (812, -0.040, -0.082, 0.012, (rad(-18), rad(12), rad(200))),
                                               (818, 0.165, -0.175, DIO.WATER_Z + 0.004, (rad(4), 0, rad(120)))]):
        fl = P.flower(rot=rot, scale=1.15, seed=30 + i, stem=False)
        def ff(f, lf=lf, px=px, py=py, pz=pz, rot=rot, i=i):
            t = seg(f, lf - 34, lf); e = ease_out(t, 2.2)
            sway = (1 - e) * 0.03
            return dict(loc=(px + sway * math.sin(f / 4.0 + i), py + sway * 0.5 * math.cos(f / 5.0 + i), pz + 0.36 * (1 - e)),
                        rot=(rot[0] + (1 - e) * 1.2 * math.sin(f / 6.0), rot[1] + (1 - e) * 0.9 * math.cos(f / 7.0), rot[2] + (1 - e) * 2.0))
        bake(fl, x.f0, x.f1, ff)
        if pz < 0:
            x.ripples.append((px, py, lf, 0.5)); x.events.append((lf, 'water_plip', 'flower touches the water'))
    # lemon wedge drops on the right
    wd = P.wedge(scale=0.95)
    def wf(f):
        t = seg(f, 783, 798); z = 0.30 * (1 - ease_in(t, 2.0))
        b2 = seg(f, 798, 808); z += 0.012 * math.sin(b2 * math.pi) * (1 if 0 < b2 < 1 else 0)
        k = 1 - smooth(seg(f, 783, 808))
        return dict(loc=(0.092, -0.078, z + 0.0185), rot=(rad(90) + k * 1.5, rad(58) + k * 0.8, rad(205) + k))
    bake(wd, x.f0, x.f1, wf)
    x.events.append((798, 'lemon_land', 'wet tap'))
    def cam(f):
        t = smoother(seg(f, x.f0 - 10, x.f1 + 20))
        return dict(pos=(0.0, -0.78 + 0.07 * t, 0.062), tgt=(0, 0, 0.108), focus=(0, -CAN.R_BODY, 0.07))
    cam_anim(x, 50, cam, fstop=4.0)
    set_lights(x, (0, 0, 0.067))
    return finish(x)


BUILDERS = {1: shot1, 2: shot2, 3: shot3, 4: shot4, 5: shot5, 6: shot6, 7: shot7, 8: shot8}
