"""Drop-impact splash for macro shots (phase 3, shot 1 fix item 11): crown sheet + rim + cusps, satellites,
sessile end state, and the drop's caustic / shadow on the surface under it.

Physical picture (2.1 mm drop onto a lid wet with condensation, i.e. a thin film -> corona splash):
  t=0  contact: a thin ejecta lamella shoots out at the neck between drop and film
  t=1-4 the lamella lifts into a tulip-shaped crown wall (rises to ~1.2 R, flares outward); surface tension
       gathers the free edge into a thicker rim, the rim goes unstable (Rayleigh-Plateau) into ~14 cusps
  t=4-7 cusps grow into short jets with a bead on each tip; the beads pinch off (satellites) at t=6-7
  t=7-12 the crown wall drains and subsides into the spreading pancake; satellites fly ballistically, land
       outside the splash and sit as small sessile beads (contact angle ~70 deg on the lacquered lid).
Everything is one fixed-topology mesh with one shape key per frame (crossfaded linearly -> exact shape on
whole frames, deformation motion blur in between), so nothing pops.
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector


def _interp(t, ts, vs):
    return float(np.interp(t, ts, vs))


def crown_params(t, r):
    """Crown state at t frames after contact (r = drop radius, metres).
    Round 2 (critic: 'glass petri dish'): the wall thins from a thick foot to a thin sheet under a rim that
    is ~2x the foot thickness; the wall splays 20-35 deg out (more at the lip, tulip); after the peak it
    drains fast into a LOW, BROAD swell of the film (gentle slopes, no lens-like ring), gone by t=12."""
    Rb = r * _interp(t, [0, 1, 2, 4, 7, 12], [0.55, 1.30, 1.90, 2.45, 2.75, 3.00])
    H = r * _interp(t, [0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12],
                    [0.06, 0.45, 0.92, 1.28, 1.48, 1.52, 1.38, 1.02, 0.52, 0.20, 0.06, 0.015, 0.0])
    # splay from vertical at the foot / at the lip (deg): the early ejecta sheet is thrown out flat
    a_foot = _interp(t, [0, 1, 2, 4, 7, 12], [55.0, 34.0, 22.0, 18.0, 20.0, 25.0])
    a_lip = _interp(t, [0, 1, 2, 4, 7, 12], [65.0, 48.0, 38.0, 34.0, 36.0, 40.0])
    # foot thickness; the sheet thins to ~0.35x of it under the rim. Late: the foot spreads into a broad swell
    wall = r * _interp(t, [0, 3, 6, 8, 9, 10, 11, 12], [0.04, 0.075, 0.08, 0.12, 0.24, 0.42, 0.55, 0.62])
    rim = r * _interp(t, [0, 1, 3, 5, 7, 8, 9, 10, 12], [0.025, 0.045, 0.075, 0.085, 0.08, 0.06, 0.035, 0.012, 0.0])
    cusp = _interp(t, [0, 2, 3, 4, 5, 6, 7, 8, 10], [0.0, 0.1, 0.4, 0.75, 1.0, 1.0, 0.8, 0.4, 0.0])
    jet = r * _interp(t, [0, 3, 4, 5, 6, 7, 8, 12], [0.0, 0.0, 0.08, 0.22, 0.34, 0.36, 0.30, 0.0])
    bead = r * _interp(t, [0, 3, 4, 5, 6, 12], [0.0, 0.0, 0.09, 0.14, 0.17, 0.17])
    return Rb, H, (a_foot, a_lip), wall, rim, cusp, jet, bead


def _wall_line(Rb, H, splay, si):
    """Wall centre line at fraction si (0 foot .. 1 lip): returns (rho, z, d rho/ds, dz/ds)."""
    ta, tb = math.tan(math.radians(splay[0])), math.tan(math.radians(splay[1]))
    rho = Rb + H * (ta * si + 0.5 * (tb - ta) * si * si)
    return rho, H * si, H * (ta + (tb - ta) * si), H


def _top(Rb, H, splay):
    return _wall_line(Rb, H, splay, 1.0)


def _cusp_field(theta, cusps, sigma):
    d = (theta[:, None] - cusps[None, :] + math.pi) % (2 * math.pi) - math.pi
    w = np.exp(-(d / sigma) ** 2)
    j = np.argmax(w, axis=1)
    return w.max(axis=1), j


def crown_verts(t, r, cusps, cusp_h, detach, n=180, m=9, k=11, modes=None):
    """Vertex array (CAN-local offsets from the impact point) for the revolved crown at time t."""
    Rb, H, splay, wall, rim, cusp, jet, bead = crown_params(t, r)
    th = 2 * math.pi * np.arange(n) / n
    sig = 0.24 * (2 * math.pi / len(cusps))
    g, j = _cusp_field(th, cusps, sig)
    gj = g * cusp
    # uneven crown: low azimuthal modes (the drop never lands perfectly round) + scallops: crest higher and
    # the rim fatter where it feeds a cusp jet, a dip between cusps
    lowf = np.zeros(n) if modes is None else sum(a * np.sin(q * th + ph) for q, a, ph in modes)
    Ht = H * (1.0 + lowf + 0.12 * gj * cusp_h[j] - 0.06 * cusp * (1.0 - g))
    rr = rim * (1.0 + 0.40 * gj)
    prof_r, prof_z = [], []
    s = np.linspace(0.0, 1.0, m)

    def line(si):
        cr, cz, tr, tz = _wall_line(Rb, Ht, splay, si)
        ln = np.sqrt(tr * tr + tz * tz) + 1e-12
        return cr, cz, tz / ln, -tr / ln                       # centre, outward normal
    def thick(si):                                             # thick foot -> thin sheet under the rim
        return wall * (1.0 - 0.65 * si ** 0.8)
    for si in s:                                               # outer wall, foot -> lip
        cr, cz, nr, nz = line(si)
        w = thick(si)
        prof_r.append(cr + nr * w * 0.5); prof_z.append(cz + nz * w * 0.5)
    # rim bead: circle at the lip, from the outer side over the crest to the inner side
    cr, cz, tr, tz = _wall_line(Rb, Ht, splay, 1.0)
    ln = np.sqrt(tr * tr + tz * tz) + 1e-12
    ur, uz = tr / ln, tz / ln                                  # wall tangent at the lip (up/out)
    nr, nz = uz, -ur
    cr = cr + ur * rr * 0.55; cz = cz + uz * rr * 0.55
    for q in range(1, k):
        a = math.pi * q / k                                    # 0 = outer normal, pi = inner normal
        prof_r.append(cr + rr * (nr * math.cos(a) + ur * math.sin(a)))
        prof_z.append(cz + rr * (nz * math.cos(a) + uz * math.sin(a)))
    for si in s[::-1]:                                         # inner wall, lip -> foot
        cr2, cz2, nr2, nz2 = line(si)
        w = thick(si)
        prof_r.append(cr2 - nr2 * w * 0.5); prof_z.append(cz2 - nz2 * w * 0.5)
    P_r = np.stack([np.broadcast_to(np.asarray(v, dtype=float), (n,)) for v in prof_r], 0)   # (rows, n)
    P_z = np.stack([np.broadcast_to(np.asarray(v, dtype=float), (n,)) for v in prof_z], 0)
    P_z = np.maximum(P_z, -0.00006) - 0.00004                 # foot sinks into the film / lid
    X = P_r * np.cos(th)[None, :]; Y = P_r * np.sin(th)[None, :]
    return np.stack([X, Y, P_z], -1).reshape(-1, 3), P_r.shape[0], n


def crown_faces(rows, n):
    F = []
    for a in range(rows):                                      # closed profile loop x closed azimuth
        b = (a + 1) % rows
        for i in range(n):
            i2 = (i + 1) % n
            F.append((a * n + i, a * n + i2, b * n + i2, b * n + i))
    return F


def add_crown(ctx, name, center, r, mat, f0, f1, seed=3, n_cusps=14, parent=None):
    """Crown mesh with one shape key per frame f0..f1 (global frames). center = CAN-local impact point.
    Returns (object, cusp angles, detach frames, tip_state(f, q) -> (pos_local, bead_radius))."""
    rnd = random.Random(seed)
    base = 2 * math.pi * np.arange(n_cusps) / n_cusps
    # uneven spacing (+-35 % of the pitch) and jet heights (+-35 %)
    cusps = (base + np.array([rnd.uniform(-0.35, 0.35) for _ in range(n_cusps)]) * (2 * math.pi / n_cusps)) % (2 * math.pi)
    cusp_h = np.array([rnd.uniform(0.65, 1.35) for _ in range(n_cusps)])
    detach = np.array([rnd.choice([6.0, 6.0, 7.0, 7.0, 8.0]) for _ in range(n_cusps)])
    modes = [(2, 0.10, rnd.uniform(0, 6.283)), (3, 0.07, rnd.uniform(0, 6.283)), (5, 0.04, rnd.uniform(0, 6.283))]
    V0, rows, n = crown_verts(0.0, r, cusps, cusp_h, detach, modes=modes)
    V6, _, _ = crown_verts(5.0, r, cusps, cusp_h, detach, modes=modes)
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(v) for v in V6], [], crown_faces(rows, n))
    import bmesh
    bm = bmesh.new(); bm.from_mesh(me)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])       # outward winding, from a well-formed crown
    bm.to_mesh(me); bm.free()
    me.vertices.foreach_set("co", V0.astype(np.float32).ravel())
    me.update()
    me.shade_smooth()
    o = bpy.data.objects.new(name, me); ctx.sc.collection.objects.link(o)
    if parent is not None:
        o.parent = parent; o.matrix_parent_inverse.identity()
    o.location = center
    o.data.materials.append(mat)
    o.shape_key_add(name="Basis", from_mix=False)
    keys = []
    for f in range(f0, f1 + 1):
        kb = o.shape_key_add(name=f"F{f}", from_mix=False)
        V, _, _ = crown_verts(float(f - f0), r, cusps, cusp_h, detach, modes=modes)
        kb.data.foreach_set("co", V.astype(np.float32).ravel())
        keys.append((f, kb))
    for i, (f, kb) in enumerate(keys):
        for ff, val in ((f - 1, 0.0), (f, 1.0), (f + 1, 0.0)):
            kb.value = val; kb.keyframe_insert("value", frame=ff)
    sk = me.shape_keys
    if sk.animation_data and sk.animation_data.action:
        import lib
        for fc in lib._fcurves(sk.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
    o.visible_shadow = False

    def tip_state(t, q):
        """Cusp q at time t (frames after contact): (rim crest point CAN-local, jet length, bead radius,
        jet direction (unit, CAN-local))."""
        Rb, H, splay, wall, rim, cusp, jet, bead = crown_params(t, r)
        a = cusps[q]
        lowf = sum(am * math.sin(qq * a + ph) for qq, am, ph in modes)
        Ht = H * (1.0 + lowf + 0.12 * cusp * cusp_h[q])
        rr = rim * (1.0 + 0.40 * cusp)
        cr, cz, tr, tz = _wall_line(Rb, Ht, splay, 1.0)
        ln = math.hypot(tr, tz) + 1e-12
        ur, uz = tr / ln, tz / ln
        cr = cr + ur * rr * 1.55; cz = cz + uz * rr * 1.55          # crest of the rim bead
        crest = Vector((center[0] + cr * math.cos(a), center[1] + cr * math.sin(a), center[2] + cz - 0.00004))
        # jets lean outward a little more than the wall (they are thrown off the rim)
        d = Vector((math.cos(a) * (ur + 0.15), math.sin(a) * (ur + 0.15), uz)).normalized()
        return crest, jet * cusp * cusp_h[q], bead * (0.75 + 0.25 * cusp_h[q]), d
    return o, cusps, detach, tip_state


def add_satellites(ctx, name, mesh_data, mat, center, r, cusps, detach, tip_state, f0, f_end, lid_z, keep_ok,
                   parent=None, seed=5, grav=None, t_born=3.0):
    """Cusp jets (ligaments) with a bead on each tip; each bead pinches off at f0+detach[q] and flies on as a
    satellite droplet (ballistic), then lands as a small sessile bead. The bead is one object from birth
    to rest, so nothing pops at the pinch-off. keep_ok(x, y) -> False rejects a landing spot (tab, rim):
    the launch speed is reduced until the landing is allowed. Returns all new objects."""
    import lib
    rnd = random.Random(seed)
    grav = grav if grav is not None else 0.028 * r           # per frame^2 (slow motion)
    lig_me = bpy.data.meshes.new(name + "_LigMesh")
    import bmesh
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=False, segments=12, radius1=1.0, radius2=0.7, depth=1.0)
    bmesh.ops.translate(bm, verts=bm.verts[:], vec=(0, 0, 0.5))
    bm.to_mesh(lig_me); bm.free()
    lig_me.shade_smooth(); lig_me.materials.append(mat)
    objs = []
    for q in range(len(cusps)):
        td = float(detach[q])
        sat = bpy.data.objects.new(f"{name}{q:02d}", mesh_data); ctx.sc.collection.objects.link(sat)
        lig = bpy.data.objects.new(f"{name}Lig{q:02d}", lig_me); ctx.sc.collection.objects.link(lig)
        for o in (sat, lig):
            if parent is not None:
                o.parent = parent; o.matrix_parent_inverse.identity()
        lig.rotation_mode = "QUATERNION"
        fb = int(f0 + t_born)
        fs = int(f0 + td)
        # attached phase: bead rides the jet tip
        last_p = None; vel = Vector((0, 0, 0))
        for f in range(fb, fs + 1):
            t = f - f0
            crest, J, b, d = tip_state(float(t), q)
            p = crest + d * (J + b * 0.75)
            sat.location = p; sat.scale = (b * 0.97, b * 0.97, b * 1.06)
            sat.keyframe_insert("location", frame=f); sat.keyframe_insert("scale", frame=f)
            lig.location = crest
            lig.rotation_quaternion = d.to_track_quat("Z", "Y")
            lr = b * 0.42
            lig.scale = (lr, lr, max(J + b * 0.3, 1e-6))
            lig.keyframe_insert("location", frame=f); lig.keyframe_insert("rotation_quaternion", frame=f)
            lig.keyframe_insert("scale", frame=f)
            if last_p is not None:
                vel = p - last_p
            last_p = p
        # pinch-off: ligament snaps back into the rim over 2 frames
        for k in (1, 2):
            f = fs + k
            crest, J, b, d = tip_state(float(f - f0), q)
            lig.location = crest
            lig.rotation_quaternion = d.to_track_quat("Z", "Y")
            lig.scale = (b * 0.3 * (1 - k / 2.5), b * 0.3 * (1 - k / 2.5), max(1e-6, (J + b * 0.3) * (0.45 if k == 1 else 0.05)))
            lig.keyframe_insert("location", frame=f); lig.keyframe_insert("rotation_quaternion", frame=f)
            lig.keyframe_insert("scale", frame=f)
        lib.show_between(lig, fb, fs + 3)
        # free flight from the pinch-off point with the tip's velocity + the snap of the neck
        P0 = last_p; sr = sat.scale[0]
        dirr = Vector((vel.x, vel.y, 0.0))
        if dirr.length < 1e-9:
            dirr = Vector((math.cos(cusps[q]), math.sin(cusps[q]), 0.0))
        dirr.normalize()
        v_out = max(Vector((vel.x, vel.y, 0)).length, 0.0) + (0.10 + 0.10 * rnd.random()) * r
        v_up = max(vel.z, 0.0) + (0.06 + 0.08 * rnd.random()) * r
        for _ in range(24):
            z0 = P0.z - lid_z
            t_land = (v_up + math.sqrt(v_up * v_up + 2 * grav * max(z0 - sr * 0.4, 1e-6))) / grav
            land = P0 + dirr * v_out * t_land
            if keep_ok(land.x, land.y):
                break
            v_out *= 0.8
        for f in range(fs + 1, f_end + 1):
            t = float(f - fs)
            if t < t_land:
                p = P0 + dirr * v_out * t + Vector((0, 0, v_up * t - 0.5 * grav * t * t))
                st = 1.0 + 0.30 * max(0.0, 1 - t / 4.0) * math.cos(t * 1.9)   # neck just pinched: wobbles
                sat.location = p
                sat.scale = (sr / math.sqrt(st), sr / math.sqrt(st), sr * st)
            else:
                tl = t - t_land
                sq = min(1.0, tl / 2.0)                        # lands and spreads over ~2 frames
                sat.location = (land.x, land.y, lid_z + sr * (0.55 - 0.50 * sq))
                sat.scale = (sr * (1.0 + 0.40 * sq), sr * (1.0 + 0.40 * sq), sr * (1.0 - 0.42 * sq))
            sat.keyframe_insert("location", frame=f); sat.keyframe_insert("scale", frame=f)
        lib.set_interp(sat, "LINEAR"); lib.set_interp(lig, "LINEAR")
        lib.show_between(sat, fb, f_end + 2)
        sat.visible_shadow = False; lig.visible_shadow = False
        objs += [sat, lig]
    return objs


def mat_caustic_decal(name, shadow=0.35, caustic=6.0, color=(1.0, 0.97, 0.92)):
    """Light the drop redistributes on the surface under it (Cycles' path tracer can't find refractive
    caustics at 8 spp, and the drop is invisible to shadow rays). Disc in object space radius 1:
      soft shadow annulus (light pulled away) + focused bright core (light gathered by the lens).
    Animated Value nodes: 'Core' (core radius, object units), 'Gain' (caustic strength), 'Shade' (shadow)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(tc.outputs["Object"], ln.inputs[0])
    core = N.new("ShaderNodeValue"); core.name = core.label = "Core"; core.outputs[0].default_value = 0.3
    gain = N.new("ShaderNodeValue"); gain.name = gain.label = "Gain"; gain.outputs[0].default_value = 1.0
    shade = N.new("ShaderNodeValue"); shade.name = shade.label = "Shade"; shade.outputs[0].default_value = 1.0
    # caustic core: smooth falloff 1 -> 0 over [0.15 core, core]
    d = N.new("ShaderNodeMath"); d.operation = "DIVIDE"; L(ln.outputs["Value"], d.inputs[0]); L(core.outputs[0], d.inputs[1])
    cf = N.new("ShaderNodeMapRange"); cf.interpolation_type = "SMOOTHSTEP"
    cf.inputs["From Min"].default_value = 1.0; cf.inputs["From Max"].default_value = 0.15
    L(d.outputs[0], cf.inputs["Value"])
    # shadow ring: smoothstep in over [1, 0.55] minus the core
    sf = N.new("ShaderNodeMapRange"); sf.interpolation_type = "SMOOTHSTEP"
    sf.inputs["From Min"].default_value = 1.0; sf.inputs["From Max"].default_value = 0.55
    L(ln.outputs["Value"], sf.inputs["Value"])
    sm = N.new("ShaderNodeMath"); sm.operation = "SUBTRACT"; sm.use_clamp = True
    L(sf.outputs["Result"], sm.inputs[0]); L(cf.outputs["Result"], sm.inputs[1])
    sa = N.new("ShaderNodeMath"); sa.operation = "MULTIPLY"; sa.inputs[1].default_value = shadow
    L(sm.outputs[0], sa.inputs[0])
    sb = N.new("ShaderNodeMath"); sb.operation = "MULTIPLY"; L(sa.outputs[0], sb.inputs[0]); L(shade.outputs[0], sb.inputs[1])
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L(sb.outputs[0], inv.inputs[1])
    tr = N.new("ShaderNodeBsdfTransparent")
    cc = N.new("ShaderNodeCombineColor")
    for i in range(3):
        L(inv.outputs[0], cc.inputs[i])
    L(cc.outputs[0], tr.inputs["Color"])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    e1 = N.new("ShaderNodeMath"); e1.operation = "MULTIPLY"; e1.inputs[1].default_value = caustic
    L(cf.outputs["Result"], e1.inputs[0])
    e2 = N.new("ShaderNodeMath"); e2.operation = "MULTIPLY"; L(e1.outputs[0], e2.inputs[0]); L(gain.outputs[0], e2.inputs[1])
    L(e2.outputs[0], em.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); L(tr.outputs[0], ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    L(ad.outputs[0], N["Material Output"].inputs["Surface"])
    m.cycles.emission_sampling = "NONE"
    return m


# ---------------------------------------------------------------- round 2 (critic) material helpers
def mat_caustic_mul(name, max_gain=0.5):
    """Light the drop redistributes on the lid, as a pure MULTIPLIER of what the lid already shows
    (Transparent BSDF weight): soft shadow annulus (x (1 - Shade), Shade <= 0.5) with the focused core
    inside it (x (1 + Gain), Gain <= max_gain -> core never brighter than 1.5x the lid). No emission, so it
    can never read as a white paint spot or haze, and it scales with whatever the lid reflects.
    Disc radius 1 in object space. Animated Value nodes: 'Core' (core radius), 'Gain', 'Shade',
    'CoreX' / 'CoreY' (core centre offset, object units: the caustic falls on the side away from the key)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])

    def val(nm, v):
        n = N.new("ShaderNodeValue"); n.name = n.label = nm; n.outputs[0].default_value = v; return n.outputs[0]
    core, gain, shade = val("Core", 0.35), val("Gain", 0.0), val("Shade", 0.0)
    cx, cy = val("CoreX", 0.0), val("CoreY", 0.0)
    tc = N.new("ShaderNodeTexCoord")
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(tc.outputs["Object"], ln.inputs[0])
    off = N.new("ShaderNodeCombineXYZ"); L(cx, off.inputs["X"]); L(cy, off.inputs["Y"])
    sub = N.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
    L(tc.outputs["Object"], sub.inputs[0]); L(off.outputs[0], sub.inputs[1])
    lc = N.new("ShaderNodeVectorMath"); lc.operation = "LENGTH"; L(sub.outputs[0], lc.inputs[0])
    d = N.new("ShaderNodeMath"); d.operation = "DIVIDE"; L(lc.outputs["Value"], d.inputs[0]); L(core, d.inputs[1])
    cf = N.new("ShaderNodeMapRange"); cf.interpolation_type = "SMOOTHSTEP"
    cf.inputs["From Min"].default_value = 1.0; cf.inputs["From Max"].default_value = 0.0
    L(d.outputs[0], cf.inputs["Value"])
    sf = N.new("ShaderNodeMapRange"); sf.interpolation_type = "SMOOTHSTEP"
    sf.inputs["From Min"].default_value = 1.0; sf.inputs["From Max"].default_value = 0.45
    L(ln.outputs["Value"], sf.inputs["Value"])
    sm = N.new("ShaderNodeMath"); sm.operation = "SUBTRACT"; sm.use_clamp = True
    L(sf.outputs["Result"], sm.inputs[0]); L(cf.outputs["Result"], sm.inputs[1])
    sh = N.new("ShaderNodeMath"); sh.operation = "MULTIPLY"; L(sm.outputs[0], sh.inputs[0]); L(shade, sh.inputs[1])
    gc = N.new("ShaderNodeMath"); gc.operation = "MINIMUM"; gc.inputs[1].default_value = max_gain; L(gain, gc.inputs[0])
    br = N.new("ShaderNodeMath"); br.operation = "MULTIPLY"; L(cf.outputs["Result"], br.inputs[0]); L(gc.outputs[0], br.inputs[1])
    k = N.new("ShaderNodeMath"); k.operation = "SUBTRACT"; k.inputs[0].default_value = 1.0; L(sh.outputs[0], k.inputs[1])
    k2 = N.new("ShaderNodeMath"); k2.operation = "ADD"; L(k.outputs[0], k2.inputs[0]); L(br.outputs[0], k2.inputs[1])
    cc = N.new("ShaderNodeCombineColor")
    for i in range(3):
        L(k2.outputs[0], cc.inputs[i])
    tr = N.new("ShaderNodeBsdfTransparent"); L(cc.outputs[0], tr.inputs["Color"])
    L(tr.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def _nodes_of(mat, idname):
    return [n for n in mat.node_tree.nodes if n.bl_idname == idname]


def lens_tint(mat, core=0.72, edge=0.30, lo=0.30, hi=0.85):
    """Clear-lens transmission for a print_lens.mat_water_bead material seen from outside: the refracted
    image through the body of the drop carries ~core of the brightness (two Fresnel interfaces + the
    dark camera / rig a real macro setup puts above a drop on metal, which the taupe world lacks), and a
    darker refracted EDGE band toward the silhouette (grazing refraction / near-TIR there sees the dark
    surround). Only on front faces; the inner faces keep the plain lens."""
    N = mat.node_tree.nodes; L = mat.node_tree.links.new
    rf = _nodes_of(mat, "ShaderNodeBsdfRefraction")[0]
    src = rf.inputs["Color"].links[0].from_socket
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    ed = N.new("ShaderNodeMapRange"); ed.interpolation_type = "SMOOTHSTEP"
    ed.inputs["From Min"].default_value = lo; ed.inputs["From Max"].default_value = hi
    ed.inputs["To Min"].default_value = core; ed.inputs["To Max"].default_value = edge
    L(lw.outputs["Facing"], ed.inputs["Value"])
    geo = N.new("ShaderNodeNewGeometry")
    mx = N.new("ShaderNodeMix"); mx.data_type = "FLOAT"; mx.name = mx.label = "LensTint"
    L(geo.outputs["Backfacing"], mx.inputs["Factor"]); L(ed.outputs["Result"], mx.inputs["A"]); mx.inputs["B"].default_value = 1.0
    sc = N.new("ShaderNodeVectorMath"); sc.operation = "SCALE"
    L(src, sc.inputs[0]); L(mx.outputs["Result"], sc.inputs["Scale"])
    L(sc.outputs[0], rf.inputs["Color"])
    return ed


def window_front_only(mat):
    """The analytic window highlight only on the OUTER skin (camera / glossy side). Evaluated on the inner
    faces too it painted a second, offset rectangle inside the lens -> the notched 'P' highlight."""
    N = mat.node_tree.nodes; L = mat.node_tree.links.new
    w = N.get("WindowRadiance")
    if w is None:
        return
    em = w.outputs[0].links[0].to_socket
    geo = N.new("ShaderNodeNewGeometry")
    inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.0
    L(geo.outputs["Backfacing"], inv.inputs[1])
    mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"
    L(w.outputs[0], mm.inputs[0]); L(inv.outputs[0], mm.inputs[1]); L(mm.outputs[0], em)


def add_ripple(mat, k=2.6, distance=0.00035):
    """Capillary ripples + a shallow dish on the spreading lamella (drop object's own unit-sphere object
    coords): concentric waves travelling outward, a crater-like dip in the middle. Animated Value nodes
    'RipA' (wave amplitude), 'RipPh' (phase, radians), 'Dish' (depth). All 0 = the plain lens."""
    N = mat.node_tree.nodes; L = mat.node_tree.links.new

    def val(nm, v):
        n = N.new("ShaderNodeValue"); n.name = n.label = nm; n.outputs[0].default_value = v; return n.outputs[0]
    A, ph, dish = val("RipA", 0.0), val("RipPh", 0.0), val("Dish", 0.0)
    tc = N.new("ShaderNodeTexCoord")
    sp = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
    cb = N.new("ShaderNodeCombineXYZ"); L(sp.outputs["X"], cb.inputs["X"]); L(sp.outputs["Y"], cb.inputs["Y"])
    rl = N.new("ShaderNodeVectorMath"); rl.operation = "LENGTH"; L(cb.outputs[0], rl.inputs[0])
    rho0 = rl.outputs["Value"]
    # the waves are not a turned target: a low-frequency wobble of the wavefronts (uneven film thickness)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 1.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    wob = N.new("ShaderNodeMath"); wob.operation = "MULTIPLY_ADD"
    L(nz.outputs["Fac"], wob.inputs[0]); wob.inputs[1].default_value = 0.16; wob.inputs[2].default_value = -0.08
    rr_ = N.new("ShaderNodeMath"); rr_.operation = "ADD"; L(rho0, rr_.inputs[0]); L(wob.outputs[0], rr_.inputs[1])
    rho = rr_.outputs[0]

    def m_(op, a, b):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]
    arg = m_("SUBTRACT", m_("MULTIPLY", rho, k * 2 * math.pi), ph)
    wave = m_("MULTIPLY", m_("SINE", arg, 0.0), A)
    env = N.new("ShaderNodeMapRange"); env.interpolation_type = "SMOOTHSTEP"
    env.inputs["From Min"].default_value = 1.0; env.inputs["From Max"].default_value = 0.8
    L(rho0, env.inputs["Value"])
    env2 = N.new("ShaderNodeMapRange"); env2.interpolation_type = "SMOOTHSTEP"   # waves live in the outer film
    env2.inputs["From Min"].default_value = 0.2; env2.inputs["From Max"].default_value = 0.6
    L(rho0, env2.inputs["Value"])
    h = m_("MULTIPLY", m_("MULTIPLY", wave, env.outputs["Result"]), env2.outputs["Result"])
    h = m_("SUBTRACT", h, m_("MULTIPLY", dish, m_("SUBTRACT", 1.0, m_("MULTIPLY", rho, rho))))
    bp = N.new("ShaderNodeBump"); bp.inputs["Distance"].default_value = distance; bp.inputs["Strength"].default_value = 1.0
    L(h, bp.inputs["Height"])
    for n in N:
        if n.bl_idname in ("ShaderNodeBsdfRefraction", "ShaderNodeBsdfGlossy", "ShaderNodeFresnel"):
            L(bp.outputs["Normal"], n.inputs["Normal"])
    return A, ph, dish


def fade_copy(mat, name):
    """Copy of a lens material with a 'Fade' value (0 = lens, 1 = fully transparent): a draining film
    swell gets optically flat and vanishes; used instead of hiding the object (no pop, no crisp ring)."""
    m = mat.copy(); m.name = name
    N = m.node_tree.nodes; L = m.node_tree.links.new
    out = N["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    fv = N.new("ShaderNodeValue"); fv.name = fv.label = "Fade"; fv.outputs[0].default_value = 0.0
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader"); L(fv.outputs[0], mx.inputs[0]); L(src, mx.inputs[1]); L(tr.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs["Surface"])
    return m, fv.outputs[0]


def bead_flagged(mat, skin=0.55, rim_from=0.30, rim_amt=0.92, rim_glossy=0.12):
    """Small sessile beads in a bright macro set: a real set hangs black flags / the lens over the lid,
    which the bead skins mirror; the taupe world has none, so every 0.1-0.4 mm bead mirrored the bright
    glow and read as a white salt grain at 8 spp. Skin reflection x `skin`, a wider, darker contact rim
    (`rim_glossy` = glossy share of the rim). Shot-local look, applied after print_lens.mat_water_bead."""
    N = mat.node_tree.nodes; L = mat.node_tree.links.new
    fr = _nodes_of(mat, "ShaderNodeFresnel")[0]
    for lk in list(fr.outputs[0].links):
        to = lk.to_socket
        if to.node.bl_idname != "ShaderNodeMixShader":
            continue
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = skin
        L(fr.outputs[0], mm.inputs[0]); L(mm.outputs[0], to)
    for n in N:
        if n.bl_idname == "ShaderNodeMixShader" and not n.inputs[0].is_linked and abs(n.inputs[0].default_value - 0.4) < 1e-6:
            n.inputs[0].default_value = rim_glossy
        if (n.bl_idname == "ShaderNodeMapRange" and n.inputs["Value"].is_linked
                and n.inputs["Value"].links[0].from_node.bl_idname == "ShaderNodeLayerWeight"
                and abs(n.inputs["To Min"].default_value) < 1e-6):
            n.inputs["From Min"].default_value = rim_from; n.inputs["To Max"].default_value = rim_amt
