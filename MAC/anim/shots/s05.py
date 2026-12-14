"""Shot 5 (f360-480, 0:12-0:16) "SONIC BOOM launch".

f360   one frame of held breath: the charged cone lines are white-hot, the can sits on the floor.
f361   BOOM: flash (a camera-invisible light only), the can blasts upward.
VAPOUR CONE (Prandtl-Glauert): an analytic VOLUME around the can, not a card. A bell-shaped sleeve
       (rc = RB + K*zp^0.55: round shoulder off the lid, hugging the wall, flaring gently) soft where it
       condenses behind the nose, densest toward its rear, cut off by a ragged lip where the air
       recompresses; two octaves of billow (~4.5 / ~2 cm lobes) so the flanks are never straight,
       domain warp and evolving breakup, self-shadowed, lit by a light-linked FX key. It visibly
       CONDENSES over ~4 frames (density 250 -> 500 -> 760, sheet growing back from the shoulder), is
       thinned where it crosses the label as seen from the lens (hero readable), thins through the hang,
       is left behind at f454 and spreads / evaporates by ~f467.
SHOCKWAVES: the bow and tail shocks of the N-wave are expanding spherical fronts centred on the can's
       path, each a gradient-index sphere whose IOR (1.025 / 1.020) departs from 1 only in a narrow band
       at the limb (entry side only): from any camera height they read as two thin concentric RINGS that
       slightly bend the travertine blades, with a broken Wilson-cloud bloom along them. A refractive
       ground ring follows the bow front's footprint over the floor (3 rings). Strong f362-380, gone ~f425.
DROPLETS: condensation torn off the can wall as ligaments that pinch off into a primary + 1-3
       satellites that separate visibly along its path; 2/3 thrown obliquely toward the lens side;
       mixed sizes 0.3-6.5 mm incl. ~26 big hero drops; size-dependent drag (drops > 1 mm keep their
       momentum, fine spray stalls into mist), plus a floor run-off crown. Keyed per frame (LINEAR) so
       Cycles' 180-deg shutter gives real motion blur in f361-367; a small drop-only catch light
       (light-linked) gives every drop a glint. Drops land as flattened beads.
f361-363  3-frame impact camera shake: translation + roll (1.3 / -0.9 / 0.35 deg) + a lens punch
       (33.6 -> 35 mm), decaying; settled at f364.
Speed ramp (one shared clock `tau` drives every element, UNCHANGED from Phase 2, the background module
bg_ribbed_light_slots reads it through make_tau): real time f361-367 -> eases into ~0.1x slow motion
(f378-450), can hanging in its vapour cone, droplets drifting -> ramps to 1.6x (f450-472) and the
can rockets up while the camera lets it go -> cut to shot 6.
Camera: 35 mm, low and wide, cranes up and tilts to follow the can, then lets it go.
"""
import math
import random

import bmesh
import bpy
from mathutils import Euler, Vector

import lib
from shots import s01, s04

SHOT = dict(id=5)

BOOM = 361
CAN_ROT_Z = -0.14


# ---------------------------------------------------------------- the shared speed-ramp clock
def speed(f):
    """Playback speed (sim frames per real frame) at global frame f."""
    def ramp(a, b, x0, x1, x):
        t = min(1.0, max(0.0, (x - x0) / (x1 - x0)))
        t = t * t * (3 - 2 * t)
        return a + (b - a) * t
    if f < BOOM:
        return 0.0
    if f < 367:
        return 1.0
    if f < 378:
        return ramp(1.0, 0.10, 367, 378, f)
    if f < 450:
        return 0.10
    if f < 472:
        return ramp(0.10, 1.6, 450, 472, f)
    return 1.6


def make_tau(s, e):
    tau = {}
    acc = 0.0
    for f in range(s, e + 2):
        tau[f] = acc
        acc += 0.5 * (speed(f) + speed(f + 1))
    return tau


def can_height(t):
    """Launch: violent initial kick, then steady thrust (metres, t = sim frames after the boom)."""
    if t <= 0:
        return 0.0
    return 0.022 * t / (1.0 + 0.09 * t) + 0.0045 * t + 0.00022 * t * t


# ---------------------------------------------------------------- fast keying (hundreds of droplets)
_INTERP = {"CONSTANT": 0, "LINEAR": 1, "BEZIER": 2}


def _bake(o, path, frames, vals, interp="LINEAR"):
    """Key o.<path> (vector) at every frame in one go: vals[i] = tuple for frames[i]."""
    n = len(vals[0])
    setattr(o, path, vals[0])
    o.keyframe_insert(path, frame=frames[0])
    fcs = {fc.array_index: fc for fc in lib._fcurves(o.animation_data.action) if fc.data_path == path}
    for i in range(n):
        fc = fcs[i]
        kp = fc.keyframe_points
        kp.clear()
        kp.add(len(frames))
        co = []
        for f, v in zip(frames, vals):
            co += [float(f), float(v[i])]
        kp.foreach_set("co", co)
        kp.foreach_set("interpolation", [_INTERP[interp]] * len(frames))
        fc.update()


# ---------------------------------------------------------------- node helpers
def _math(N, L, op, a, b=None, c=None):
    n = N.new("ShaderNodeMath"); n.operation = op
    for i, v in enumerate((a, b, c)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L(v, n.inputs[i])
    return n.outputs[0]


def _smooth(N, L, x, a, b):
    """smoothstep of x from a -> b (a > b inverts)."""
    mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"
    mr.inputs["From Min"].default_value = a; mr.inputs["From Max"].default_value = b
    L(x, mr.inputs["Value"])
    return mr.outputs["Result"]


def _noise(N, L, vec, scale, detail, rough=0.55, w_keys=None, w_mul=1.0, distortion=0.0):
    nz = N.new("ShaderNodeTexNoise")
    nz.noise_dimensions = "4D" if w_keys else "3D"
    nz.inputs["Scale"].default_value = scale; nz.inputs["Detail"].default_value = detail
    nz.inputs["Roughness"].default_value = rough; nz.inputs["Distortion"].default_value = distortion
    L(vec, nz.inputs["Vector"])
    if w_keys:
        for f, v in w_keys:
            s01.key_socket(nz.inputs["W"], f, v * w_mul)
    return nz


# ---------------------------------------------------------------- materials
CONE_TH0, CONE_TH1 = 0.003, 0.05          # sheet half-thickness: th = TH0 + TH1 * zp
CONE_BIL0, CONE_BIL1 = 0.004, 0.62          # billow amplitude (full range) = BIL0 + BIL1 * zp
CONE_WARP = 0.012                           # domain-warp amplitude (m)
CONE_LEN = 0.095                            # cone length behind the apex at Open = 1 (m)
CONE_ANG = 22.0                             # mean flare half-angle over the cone length (deg)
CONE_RB = 0.022                             # sheet radius at the apex (just inside the can wall, r 0.033)
CONE_P = 0.55                               # bell profile: rc = RB + K * zp^P (round shoulder, hugs the can)
CONE_JIT = 0.048                            # rear-lip jitter (full range, m)
FRONT_THIN = 0.55                           # density cut where the sheet crosses the label (camera side)


def cone_k(half_angle_deg=CONE_ANG):
    """Bell profile gain K so that the mean flare over CONE_LEN matches half_angle_deg."""
    return math.tan(math.radians(half_angle_deg)) * CONE_LEN / CONE_LEN ** CONE_P


def cone_rc(zp, half_angle_deg=CONE_ANG):
    return CONE_RB + cone_k(half_angle_deg) * max(zp, 0.0) ** CONE_P


def mat_pg_cone(name, apex_z, half_angle_deg, keys_density, keys_w, keys_open, keys_cam=()):
    """Prandtl-Glauert vapour cone as an analytic VOLUME in the object's space (origin = can base,
    +Z = flight direction). A thick condensation sheet hanging from `apex_z`: a crisp but soft leading
    edge with a dense collar just behind the shock, a billowed (non-straight) radius, domain-warped
    cloud breakup and soft fraying toward the trailing edge.
    keys_*: [(frame, value)] for density, noise evolution (w) and opening (sheet length scale);
    keys_cam: [(frame, (cx, cy))] horizontal unit direction can -> camera (world): the sheet is thinned
    where it lies across the label as seen from the lens (FRONT_THIN), so the hero stays readable."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    # domain warp (low frequency, evolving): kills straight CG edges
    wn = _noise(N, L, tc.outputs["Object"], 14.0, 1.0, 0.5, keys_w, 0.8)
    wv = N.new("ShaderNodeVectorMath"); wv.operation = "SUBTRACT"; wv.inputs[1].default_value = (0.5, 0.5, 0.5)
    L(wn.outputs["Color"], wv.inputs[0])
    ws = N.new("ShaderNodeVectorMath"); ws.operation = "SCALE"; ws.inputs["Scale"].default_value = 2.0 * CONE_WARP
    L(wv.outputs[0], ws.inputs[0])
    P = N.new("ShaderNodeVectorMath"); P.operation = "ADD"
    L(tc.outputs["Object"], P.inputs[0]); L(ws.outputs[0], P.inputs[1])
    sep = N.new("ShaderNodeSeparateXYZ"); L(P.outputs[0], sep.inputs[0])
    r = _math(N, L, "SQRT", _math(N, L, "MULTIPLY_ADD", sep.outputs["X"], sep.outputs["X"],
                                   _math(N, L, "MULTIPLY", sep.outputs["Y"], sep.outputs["Y"])))
    zp_raw = _math(N, L, "SUBTRACT", apex_z, sep.outputs["Z"])             # distance behind the apex
    zp = _math(N, L, "MAXIMUM", zp_raw, 0.0)
    opn = N.new("ShaderNodeValue"); opn.name = "Open"
    for f, v in keys_open:
        s01.key_socket(opn.outputs[0], f, v)
    # bell radius: round shoulder off the lid, hugging the can wall, flaring gently toward the rear
    rc0 = _math(N, L, "MULTIPLY_ADD", _math(N, L, "POWER", _math(N, L, "MAXIMUM", zp, 1e-5), CONE_P),
                cone_k(half_angle_deg), CONE_RB)
    # billowed radius: two octaves of lobes (~4.5 cm and ~2 cm) so the flanks are never straight,
    # growing toward the trailing edge
    bn = _noise(N, L, P.outputs[0], 22.0, 3.0, 0.5, keys_w, 0.6)
    bn2 = _noise(N, L, P.outputs[0], 45.0, 2.0, 0.5, keys_w, 0.9)
    bsum = _math(N, L, "MULTIPLY_ADD", _math(N, L, "SUBTRACT", bn2.outputs["Fac"], 0.5), 0.35,
                 _math(N, L, "SUBTRACT", bn.outputs["Fac"], 0.5))
    bil = _math(N, L, "MULTIPLY", bsum, _math(N, L, "MULTIPLY_ADD", zp, CONE_BIL1, CONE_BIL0))
    rc = _math(N, L, "ADD", rc0, bil)
    th = _math(N, L, "MULTIPLY_ADD", zp, CONE_TH1, CONE_TH0)
    q = _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", r, rc), th)
    shell = _math(N, L, "EXPONENT", _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", q, q), -1.0))
    # Along the axis the condensation is SOFT at the front and CRISP at the rear: it condenses in the
    # expansion behind the nose and re-evaporates abruptly at the recompression shock (the cone's
    # sharp rear lip). Lc = cone length (keyed through Open); the lip is ragged via its own noise.
    Lc = _math(N, L, "MULTIPLY", opn.outputs[0], CONE_LEN)
    ramp = _math(N, L, "POWER", _math(N, L, "MINIMUM", _math(N, L, "DIVIDE", zp, Lc), 1.0), 2.2)
    rn = _noise(N, L, P.outputs[0], 9.0, 3.0, 0.6, keys_w, 1.3)
    zpr = _math(N, L, "MULTIPLY_ADD", _math(N, L, "SUBTRACT", rn.outputs["Fac"], 0.5), CONE_JIT * 2.5, zp)
    lip = N.new("ShaderNodeMapRange"); lip.interpolation_type = "SMOOTHSTEP"
    L(zpr, lip.inputs["Value"])
    L(_math(N, L, "SUBTRACT", Lc, 0.003), lip.inputs["From Min"])
    L(_math(N, L, "ADD", Lc, 0.004), lip.inputs["From Max"])
    lip.inputs["To Min"].default_value = 1.0; lip.inputs["To Max"].default_value = 0.0
    # thin evaporating wisps behind the lip
    wisp = _math(N, L, "MULTIPLY", _math(N, L, "EXPONENT", _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", Lc, zp), 0.018)),
                 0.10)
    wisp = _math(N, L, "MINIMUM", wisp, 0.10)
    prof_z = _math(N, L, "ADD", _math(N, L, "MULTIPLY", ramp, lip.outputs["Result"]), wisp)
    lead = _smooth(N, L, zp_raw, -0.001, 0.010)
    prof_z = _math(N, L, "MULTIPLY", prof_z, lead)
    # cloud breakup (domain-warped fBm, evolving): soft holes and tufts, not a uniform card
    brk_n = _noise(N, L, P.outputs[0], 20.0, 2.0, 0.5, keys_w, 1.0)
    brk = _smooth(N, L, brk_n.outputs["Fac"], 0.38, 0.64)
    # faint flow streaks (stretched along the flight axis), only a modulation
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (150.0, 150.0, 10.0)
    L(P.outputs[0], mp.inputs["Vector"])
    stn = _noise(N, L, mp.outputs["Vector"], 1.0, 1.0, 0.5)
    st = _math(N, L, "MULTIPLY_ADD", stn.outputs["Fac"], 0.7, 0.65)
    dens = _math(N, L, "MULTIPLY", shell, prof_z)
    dens = _math(N, L, "MULTIPLY", dens, brk)
    dens = _math(N, L, "MULTIPLY", dens, st)
    dv = N.new("ShaderNodeValue"); dv.name = "Density"
    for f, v in keys_density:
        s01.key_socket(dv.outputs[0], f, v)
    dens = _math(N, L, "MULTIPLY", dens, dv.outputs[0])
    if keys_cam:
        # world-space horizontal direction of the sample from the cone axis, dotted with can -> camera
        geo = N.new("ShaderNodeNewGeometry"); oi = N.new("ShaderNodeObjectInfo")
        rel = N.new("ShaderNodeVectorMath"); rel.operation = "SUBTRACT"
        L(geo.outputs["Position"], rel.inputs[0]); L(oi.outputs["Location"], rel.inputs[1])
        sp = N.new("ShaderNodeSeparateXYZ"); L(rel.outputs[0], sp.inputs[0])
        cx = N.new("ShaderNodeValue"); cx.name = "CamX"; cy = N.new("ShaderNodeValue"); cy.name = "CamY"
        for f, (vx, vy) in keys_cam:
            s01.key_socket(cx.outputs[0], f, vx); s01.key_socket(cy.outputs[0], f, vy)
        rw = _math(N, L, "SQRT", _math(N, L, "MULTIPLY_ADD", sp.outputs["X"], sp.outputs["X"],
                                        _math(N, L, "MULTIPLY_ADD", sp.outputs["Y"], sp.outputs["Y"], 1e-8)))
        dot = _math(N, L, "DIVIDE", _math(N, L, "MULTIPLY_ADD", sp.outputs["X"], cx.outputs[0],
                                          _math(N, L, "MULTIPLY", sp.outputs["Y"], cy.outputs[0])), rw)
        thin = _math(N, L, "MULTIPLY_ADD", _smooth(N, L, dot, 0.55, 0.88), -FRONT_THIN, 1.0)
        dens = _math(N, L, "MULTIPLY", dens, thin)
    pv = N.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (0.97, 0.955, 0.94, 1); pv.inputs["Anisotropy"].default_value = 0.35
    L(dens, pv.inputs["Density"])
    L(pv.outputs[0], N["Material Output"].inputs["Volume"])
    return m


def mat_shock(name, fade_keys, ior=1.06, haze=0.0, haze_scale=60.0):
    """Refractive shockwave tube: clear glass with a lens profile (bends what is behind it), a thin
    Wilson-cloud condensation haze inside (soft, broken up), all fading out via keys.
    A transmission-depth guard swaps the glass for plain transparency after 3 refractive hits so
    overlapping rings never run out of bounces (no black pixels)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.0; b.inputs["Transmission Weight"].default_value = 1.0
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    prof = _smooth(N, L, lw.outputs["Facing"], 0.85, 0.35)          # 1 facing the ray, 0 at the grazing edge
    L(_math(N, L, "MULTIPLY_ADD", prof, ior - 1.0, 1.0), b.inputs["IOR"])
    lp = N.new("ShaderNodeLightPath")
    deep = _math(N, L, "GREATER_THAN", lp.outputs["Transmission Depth"], 1.5)
    guard = N.new("ShaderNodeMixShader")
    tr0 = N.new("ShaderNodeBsdfTransparent")
    L(deep, guard.inputs[0]); L(b.outputs[0], guard.inputs[1]); L(tr0.outputs[0], guard.inputs[2])
    tr = N.new("ShaderNodeBsdfTransparent")
    mx = N.new("ShaderNodeMixShader"); mx.name = "Fade"
    fv = N.new("ShaderNodeValue"); fv.name = "FadeV"
    for f, v in fade_keys:
        s01.key_socket(fv.outputs[0], f, v)
    L(fv.outputs[0], mx.inputs[0])
    L(tr.outputs[0], mx.inputs[1]); L(guard.outputs[0], mx.inputs[2])
    L(mx.outputs[0], N["Material Output"].inputs["Surface"])
    if haze > 0:
        tc = N.new("ShaderNodeTexCoord")
        nz = _noise(N, L, tc.outputs["Object"], haze_scale, 4.0, 0.6)
        hz = _smooth(N, L, nz.outputs["Fac"], 0.42, 0.72)
        d = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", hz, fv.outputs[0]), haze)
        pv = N.new("ShaderNodeVolumePrincipled")
        pv.inputs["Color"].default_value = (0.97, 0.955, 0.94, 1); pv.inputs["Anisotropy"].default_value = 0.3
        L(d, pv.inputs["Density"])
        L(pv.outputs[0], N["Material Output"].inputs["Volume"])
    return m


def SHOCK_R(R0, g, tt):
    """Shock-front radius (m) tt sim frames after emission: fast at first, creeping in the hang."""
    return R0 + g * max(tt, 0.0) ** 0.75


def mat_shock_front(name, fade_keys, ior=1.05, haze=0.12):
    """Spherical shock front as a gradient-index sphere: the IOR only departs from 1 in a thin band
    near the limb (where a real thin front is seen edge-on), so the inside of the sphere is clear and
    the limb reads as a refracting ring with soft edges. A faint translucent Wilson-cloud bloom rides
    the same band. Transmission-depth guard as mat_shock."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.0; b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0                 # a density step does not mirror
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    band = _math(N, L, "MULTIPLY", _smooth(N, L, lw.outputs["Facing"], 0.78, 0.90),
                 _smooth(N, L, lw.outputs["Facing"], 0.99, 0.97))
    fv = N.new("ShaderNodeValue"); fv.name = "FadeV"
    for f, v in fade_keys:
        s01.key_socket(fv.outputs[0], f, v)
    bf = _math(N, L, "MULTIPLY", band, fv.outputs[0])
    L(_math(N, L, "MULTIPLY_ADD", bf, ior - 1.0, 1.0), b.inputs["IOR"])
    # condensation bloom (lit by the scene + FX key), broken up along the front
    tc = N.new("ShaderNodeTexCoord")
    nz = _noise(N, L, tc.outputs["Object"], 7.0, 3.0, 0.6)
    hz = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", bf, _smooth(N, L, nz.outputs["Fac"], 0.40, 0.70)), haze)
    tl = N.new("ShaderNodeBsdfTranslucent"); tl.inputs["Color"].default_value = (0.97, 0.955, 0.94, 1)
    df = N.new("ShaderNodeBsdfDiffuse"); df.inputs["Color"].default_value = (0.97, 0.955, 0.94, 1)
    cl = N.new("ShaderNodeMixShader"); cl.inputs[0].default_value = 0.5
    L(df.outputs[0], cl.inputs[1]); L(tl.outputs[0], cl.inputs[2])                  # thin cloud: scatters both ways
    hm = N.new("ShaderNodeMixShader"); L(hz, hm.inputs[0]); L(b.outputs[0], hm.inputs[1]); L(cl.outputs[0], hm.inputs[2])
    # refract on the entry side only: a real front is thin, it never traps light (no TIR on the way out)
    lp = N.new("ShaderNodeLightPath")
    geo = N.new("ShaderNodeNewGeometry")
    deep = _math(N, L, "MAXIMUM", _math(N, L, "GREATER_THAN", lp.outputs["Transmission Depth"], 1.5),
                 geo.outputs["Backfacing"])
    deep = _math(N, L, "MAXIMUM", deep, _math(N, L, "LESS_THAN", bf, 0.004))     # outside the band: plain air
    tr0 = N.new("ShaderNodeBsdfTransparent")
    guard = N.new("ShaderNodeMixShader")
    L(deep, guard.inputs[0]); L(hm.outputs[0], guard.inputs[1]); L(tr0.outputs[0], guard.inputs[2])
    L(guard.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def mat_mist(name, scale=4.0, aniso=0.3, contrast=2.2, drift=(), dens_keys=(), color=(0.95, 0.94, 0.93),
             torus_minor=None):
    """Soft rolling mist volume: object-space noise, contrast-shaped, drifting via keyed mapping offset,
    density keyed over time."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); L(tc.outputs["Object"], mp.inputs["Vector"])
    for f, v in drift:
        mp.inputs["Location"].default_value = v
        mp.inputs["Location"].keyframe_insert("default_value", frame=f)
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = scale
    nz.inputs["Detail"].default_value = 4.0; nz.inputs["Roughness"].default_value = 0.55
    L(mp.outputs["Vector"], nz.inputs["Vector"])
    sh = _math(N, L, "POWER", _math(N, L, "MAXIMUM", _math(N, L, "MULTIPLY_ADD", nz.outputs["Fac"], 2.0, -0.55), 0.0),
               contrast)
    dv = N.new("ShaderNodeValue"); dv.name = "Density"
    for f, v in dens_keys:
        s01.key_socket(dv.outputs[0], f, v)
    pv = N.new("ShaderNodeVolumePrincipled")
    pv.inputs["Color"].default_value = (*color, 1); pv.inputs["Anisotropy"].default_value = aniso
    dens = _math(N, L, "MULTIPLY", sh, dv.outputs[0])
    if torus_minor:                              # soft edge: fade toward the torus tube surface (no hard shell)
        sp = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sp.inputs[0])
        rr = _math(N, L, "SQRT", _math(N, L, "MULTIPLY_ADD", sp.outputs["X"], sp.outputs["X"],
                                        _math(N, L, "MULTIPLY", sp.outputs["Y"], sp.outputs["Y"])))
        dr = _math(N, L, "SUBTRACT", rr, 1.0)
        dt = _math(N, L, "SQRT", _math(N, L, "MULTIPLY_ADD", dr, dr, _math(N, L, "MULTIPLY", sp.outputs["Z"], sp.outputs["Z"])))
        fo = N.new("ShaderNodeMapRange"); fo.interpolation_type = "SMOOTHSTEP"
        fo.inputs["From Min"].default_value = torus_minor; fo.inputs["From Max"].default_value = torus_minor * 0.25
        L(dt, fo.inputs["Value"])
        dens = _math(N, L, "MULTIPLY", dens, fo.outputs["Result"])
    L(dens, pv.inputs["Density"])
    L(pv.outputs[0], N["Material Output"].inputs["Volume"])
    return m


# ---------------------------------------------------------------- geometry
def _sphere_mesh(name, seg=16, rings=8):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=seg, v_segments=rings, radius=1.0)
    bm.to_mesh(me); bm.free(); me.shade_smooth()
    return me


def _torus(name, minor=0.06, major_segs=128, minor_segs=12):
    bpy.ops.mesh.primitive_torus_add(major_radius=1.0, minor_radius=minor, major_segments=major_segs,
                                     minor_segments=minor_segs)
    o = bpy.context.active_object; o.name = name; o.data.shade_smooth()
    return o


def _cone_shell(name, apex_z, half_angle_deg, zp_max=0.165, segs=96, rings=18):
    """Closed bell-shaped shell bounding the vapour sheet incl. its billow + warp (tight bounds = cheap volume)."""
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    prof = []                                    # (zp, r_in, r_out)
    for j in range(rings + 1):
        zp = -0.012 + (zp_max + 0.012) * (j / rings) ** 1.3
        zc = max(zp, 0.0)
        half = 2.4 * (CONE_TH0 + CONE_TH1 * zc) + 0.42 * (CONE_BIL0 + CONE_BIL1 * zc) + CONE_WARP + 0.002
        rc = cone_rc(zc, half_angle_deg)
        prof.append((zp, max(0.0005, rc - half), rc + half))
    outer, inner = [], []
    for zp, ri, ro in prof:
        z = apex_z - zp
        outer.append([bm.verts.new((ro * math.cos(2 * math.pi * i / segs), ro * math.sin(2 * math.pi * i / segs), z))
                      for i in range(segs)])
        inner.append([bm.verts.new((ri * math.cos(2 * math.pi * i / segs), ri * math.sin(2 * math.pi * i / segs), z))
                      for i in range(segs)])
    for j in range(rings):
        for i in range(segs):
            i2 = (i + 1) % segs
            bm.faces.new((outer[j][i], outer[j][i2], outer[j + 1][i2], outer[j + 1][i]))
            bm.faces.new((inner[j][i], inner[j + 1][i], inner[j + 1][i2], inner[j][i2]))
    for ring_o, ring_i, flip in ((outer[0], inner[0], False), (outer[-1], inner[-1], True)):
        for i in range(segs):
            i2 = (i + 1) % segs
            f = (ring_o[i], ring_i[i], ring_i[i2], ring_o[i2])
            bm.faces.new(f[::-1] if flip else f)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    return me


# ---------------------------------------------------------------- droplets
G_EFF = 0.00045          # gravity in the shot's stylised sim clock (m / sim-frame^2), as Phase 2
P4_S5 = dict(key=dict(dist=0.62, side=0.85, front=0.55, up=0.40, size=(0.55, 0.70), gain=2.5),
             rims=dict(dist=0.42, spread=0.55, up=0.10, gain=1.0),     # 4b: spread 0.75 -> 0.55, up 0.35 -> 0.10
             # 4b: was side 0.9 front 0.35 gain 3 (broad pale sheen); r1 side 1.0 front 0.1 put the mirror image at the
             # grazing edge (soft lighter column only); r2: side 0.9 front 0.3, 4 cm wide -> one crisp line on the face
             strip=dict(dist=0.34, side=0.9, front=0.3, width=0.04, gain=4.5))
# phase 4b: f380-458 read pale / low-contrast (render tests: the big key's reflection filled the whole can; at 0.3x
# the metal shows its grey reflected tones). The key keeps lighting the set / floor / vapour as before, the can
# (body, tab, beads, frost) gets a 0.45x share of it (light-linked twin on the same keyed transform).
P4B_S5 = dict(rim=dict(keep="LGT_Rim_Orange_R", off="LGT_Rim_Orange_L", shape="RECTANGLE", size=(0.035, 0.26),
                       radiance=16.0),          # r2: 12 -> 16, the edge faded out after f400
              can_key=0.45,
              # r2 (f360-366): the shake / roll / lens punch started inside f360's shutter (linear from the f360 key),
              # so the last frame before the boom was smeared; rest keys at BOOM - 0.3 hold the frame still until the
              # hit. Slow-motion hang: a shorter shutter (high-speed camera), back to 180 deg by f380.
              rest_at=BOOM - 0.3,
              shutter=[(BOOM, 0.5), (BOOM + 1, 0.25), (BOOM + 8, 0.25), (BOOM + 19, 0.5)])


# phase 4c (f360-362): no bloom round the charged print (the emission-pass bloom drew a soft peach halo over the logo
# at f360); the can holds still through f360's shutter; the impact shake / roll / lens punch keep their amplitudes
# but are eased (Bezier, auto-clamped: zero velocity at each extreme). Keyed LINEAR, the camera moved fastest exactly
# at the sampled frames, so f362 (shutter 361.875-362.125) caught ~3 mm of aim travel + 0.3 deg of roll and the
# whole frame smeared; eased, the shake reverses AT f361 / f362 / f363 (a real damped jolt) and only the can's own
# launch speed blurs it (can-point path inside f362's shutter: ~11 px -> ~4 px at 960).
# strip (f420 tests, 960 px): the 'broad band' right of the logo was the strip's DIFFUSE light on the pearl paint
# (base metallic 0.2, so the print is mostly a light dielectric): a ~40 px clipped plateau. Specular only and 4 -> 1.2 cm
# wide (same power), it is one ~10 px bright line with grey metal either side, like a real strip in a pearl can.
P4C_S5 = dict(bloom=False, can_rest=True, shake_ease=True, strip=dict(width=0.012), strip_spec_only=True)


def p4c_ease_shake(ids, f0, f1):
    for idb in ids:
        ad = idb.animation_data
        if not ad or not ad.action:
            continue
        for fc in lib._fcurves(ad.action):
            for kp in fc.keyframe_points:
                if f0 - 1e-3 <= kp.co.x <= f1 + 1e-3:
                    if kp.co.x < f1 - 1e-3:              # segment after f1 stays LINEAR
                        kp.interpolation = "BEZIER"
                    if kp.co.x > f0 + 1e-3:
                        kp.handle_left_type = "AUTO_CLAMPED"
                    if kp.co.x < f1 - 1e-3:
                        kp.handle_right_type = "AUTO_CLAMPED"
            fc.update()


def p4b_can_key(ctx):
    key = bpy.data.objects.get("LGT_Key_Softbox")
    if key is None:
        return None
    can = [o for o in bpy.data.objects if o.type == "MESH" and o.name.startswith(
        ("CAN_", "FX_Condensation", "FX_FrostShell", "FX_Opening"))]
    rc = key.light_linking.receiver_collection
    if rc is None:
        rc = bpy.data.collections.new("S5_KeyNoCan"); key.light_linking.receiver_collection = rc
    for o in can:
        if rc.objects.get(o.name) is None:
            rc.objects.link(o)
        rc.collection_objects[list(rc.objects).index(o)].light_linking.link_state = "EXCLUDE"
    d2 = key.data.copy(); d2.energy = key.data.energy * P4B_S5["can_key"]
    tw = bpy.data.objects.new("LGT_Key_Softbox_Can", d2); ctx.sc.collection.objects.link(tw)
    tw.visible_camera = False
    c = tw.constraints.new("COPY_TRANSFORMS"); c.target = key
    cc = bpy.data.collections.new("S5_KeyCanOnly")
    for o in can:
        cc.objects.link(o)
    tw.light_linking.receiver_collection = cc
    return tw


FX_KEY_W = 18.0          # FX key (light-linked to the vapour / shock / drops only), W
DROP_GLINT_W = 300.0     # drop catch light (light-linked to the droplets only), W


def _drag_tau(r):
    """Velocity relaxation time (sim frames) of a drop of radius r: small drops stall fast, drops over
    1 mm carry their momentum (drag ~ r^2, mass ~ r^3)."""
    rm = r / 0.001
    return 4.0 * rm + 1.0 if rm <= 1.0 else 8.0 * rm - 3.0


def _traj(p0, v0, r, t):
    """Closed-form position / velocity with linear drag + gravity, t sim frames after emission."""
    k = _drag_tau(r)
    vt = Vector((0.0, 0.0, -G_EFF * k))                  # terminal velocity
    e = math.exp(-t / k)
    p = p0 + vt * t + (v0 - vt) * (k * (1.0 - e))
    v = vt + (v0 - vt) * e
    return p, v


def _lognorm(rnd, mu_mm, sigma, lo, hi):
    return min(hi, max(lo, math.exp(rnd.gauss(math.log(mu_mm), sigma)))) * 0.001


def _spawn_drops(tau, s, e):
    """Droplet population: (p0, v0, r, t_emit (sim), kind, phase) with kind in
    'prim' (torn-off primary: ligament stretch then wobble), 'sat' (satellite), 'mist', 'floor'."""
    rnd = random.Random(31)
    t_boom = tau[BOOM]
    out = []
    # A) condensation torn off the can wall during the kick: primaries + satellites
    for k in range(110):
        te = t_boom + rnd.uniform(0.0, 2.0)
        # 2/3 on the camera-facing half, thrown out obliquely (not straight down the lens axis) so
        # they sweep across frame instead of stacking over the label
        a = (rnd.uniform(0, 2 * math.pi) if k % 3 == 0
             else -math.pi / 2 + rnd.choice((-1, 1)) * rnd.uniform(0.45, 1.35))
        z0 = rnd.uniform(0.012, 0.128)
        dirr = Vector((math.cos(a), math.sin(a), 0.0))
        hc = can_height(te)
        vcan = can_height(te + 0.5) - can_height(te - 0.5)
        r = _lognorm(rnd, 1.7, 0.55, 0.6, 5.0)
        p0 = dirr * (lib.CAN_R + r) + Vector((0, 0, hc + z0))
        vr = min(0.08, 0.028 * (0.0015 / r) ** 0.35 * rnd.uniform(0.7, 1.4))   # small = faster
        vz = vcan * rnd.uniform(0.55, 1.15) + rnd.uniform(-0.002, 0.003)
        v0 = dirr * vr + Vector((0, 0, vz))
        out.append((p0, v0, r, te, "prim", rnd.uniform(0, 6.28)))
        if r >= 0.0009:                                    # Rayleigh-Plateau satellites trail the primary
            for j in range(rnd.choice((1, 1, 2, 2, 3))):
                rs = max(0.0003, r * rnd.uniform(0.2, 0.42))
                lag = (j + 1) * rnd.uniform(0.40, 0.65)       # pinched off later, from the ligament tail
                pp, _ = _traj(p0, v0, r, lag)
                ps = p0 + (pp - p0) * rnd.uniform(0.45, 0.7)   # born behind the primary, on its path
                vs = v0 * rnd.uniform(0.80, 0.92) + Vector((rnd.gauss(0, 0.0012), rnd.gauss(0, 0.0012),
                                                            rnd.gauss(0, 0.0008)))
                out.append((ps, vs, rs, te + lag, "sat", 0.0))
    # A2) hero drops: a couple of dozen big (4-6.5 mm) drops shed toward the lens side at moderate speed,
    #     big enough on screen (10-20 px) that their glint and refraction survive the real-time motion
    #     blur and the denoiser, each trailing 1-2 satellites
    rh = random.Random(57)
    for k in range(26):
        te = t_boom + rh.uniform(0.0, 1.2)
        a = -math.pi / 2 + rh.choice((-1, 1)) * rh.uniform(0.35, 1.45)
        z0 = rh.uniform(0.02, 0.125)
        dirr = Vector((math.cos(a), math.sin(a), 0.0))
        r = rh.uniform(0.0020, 0.0033)
        p0 = dirr * (lib.CAN_R + r) + Vector((0, 0, can_height(te) + z0))
        vcan = can_height(te + 0.5) - can_height(te - 0.5)
        vr = rh.uniform(0.015, 0.026)
        v0 = dirr * vr + Vector((0, 0, vcan * rh.uniform(0.35, 0.8) + rh.uniform(-0.002, 0.004)))
        out.append((p0, v0, r, te, "prim", rh.uniform(0, 6.28)))
        for j in range(rh.choice((1, 1, 2))):
            lag = (j + 1) * rh.uniform(0.45, 0.7)
            pp, _ = _traj(p0, v0, r, lag)
            out.append((p0 + (pp - p0) * rh.uniform(0.45, 0.65), v0 * rh.uniform(0.78, 0.9),
                        r * rh.uniform(0.22, 0.38), te + lag, "sat", 0.0))
    # B) fine spray / mist: very small, very fast, stalls within a couple of sim frames
    for k in range(70):
        te = t_boom + rnd.uniform(0.0, 1.4)
        a = rnd.uniform(0, 2 * math.pi)
        dirr = Vector((math.cos(a), math.sin(a), rnd.uniform(-0.15, 0.35))).normalized()
        z0 = rnd.uniform(0.01, 0.13)
        r = _lognorm(rnd, 0.45, 0.3, 0.32, 0.8)
        p0 = Vector((dirr.x, dirr.y, 0)).normalized() * (lib.CAN_R + 0.001) + Vector((0, 0, can_height(te) + z0))
        v0 = dirr * rnd.uniform(0.02, 0.045) + Vector((0, 0, (can_height(te + 0.5) - can_height(te - 0.5)) * 0.5))
        out.append((p0, v0, r, te, "mist", 0.0))
    # C) floor run-off: a low crown of mixed drops thrown out at the launch spot
    for k in range(48):
        a = rnd.uniform(0, 2 * math.pi)
        dirr = Vector((math.cos(a), math.sin(a), 0.0))
        r = _lognorm(rnd, 1.1, 0.5, 0.4, 3.0)
        p0 = dirr * (lib.CAN_R + rnd.uniform(0.002, 0.018)) + Vector((0, 0, r))
        el = math.radians(rnd.uniform(10, 55)); sp = rnd.uniform(0.010, 0.026) * (0.001 / r) ** 0.3
        out.append((p0, dirr * sp * math.cos(el) + Vector((0, 0, sp * math.sin(el))), r,
                    t_boom + rnd.uniform(0.0, 0.8), "floor", rnd.uniform(0, 6.28)))
    return out


def _drop_track(p0, v0, r, te, kind, ph, tau, frames):
    """Per frame (location, rotation_euler, scale) of one drop; scale 0 = not yet born / gone."""
    locs, rots, scls = [], [], []
    landed = None
    prev = Euler((0, 0, 0))
    wob_T = 1.6 * (r / 0.002) ** 1.5 + 0.4             # oscillation period (sim frames), big drops slower
    for f in frames:
        t = tau[f] - te
        if t < 0:
            locs.append(tuple(p0)); rots.append(tuple(prev)); scls.append((0.0, 0.0, 0.0))
            continue
        p, v = _traj(p0, v0, r, t)
        if landed is not None or p.z < r * 0.5:
            if landed is None:
                landed = Vector((p.x, p.y, r * 0.38))
            locs.append(tuple(landed)); rots.append(tuple(Euler((0, 0, 0))))
            scls.append((r * 1.45, r * 1.45, r * 0.42))
            continue
        # orientation: long axis along the velocity (euler kept continuous for motion blur)
        q = Vector((0, 0, 1)).rotation_difference(v.normalized() if v.length > 1e-7 else Vector((0, 0, 1)))
        eu = q.to_euler("XYZ", prev)
        prev = eu
        if kind == "prim":
            lig = max(0.0, 1.0 - t / 0.9)                 # ligament -> pinch-off -> wobbling drop
            wob = 0.22 * math.exp(-t / 7.0) * math.sin(2 * math.pi * t / wob_T + ph)
            ax = 1.0 + 2.2 * lig * lig + wob
        elif kind == "floor":
            lig = max(0.0, 1.0 - t / 0.6)
            ax = 1.0 + 1.4 * lig + 0.15 * math.exp(-t / 5.0) * math.sin(2 * math.pi * t / wob_T + ph)
        else:
            ax = 1.0
        rr = r / math.sqrt(ax)
        sc = (rr, rr, r * ax)
        if math.hypot(p.x, p.y) > 0.42:                  # left the set / too close to the lens: gone
            sc = (0.0, 0.0, 0.0)
        locs.append(tuple(p)); rots.append(tuple(eu)); scls.append(sc)
    return locs, rots, scls


# ---------------------------------------------------------------- camera path helpers
def _sstep(x0, x1, x):
    t = min(1.0, max(0.0, (x - x0) / (x1 - x0)))
    return t * t * (3 - 2 * t)


def _cam_az(f):
    """Camera azimuth around the can (rad): a slow real-time ~32 deg arc through the slow motion."""
    return math.radians(-16.0 + 32.0 * _sstep(364, 462, f))


# ---------------------------------------------------------------- shot 5
def build(ctx):
    s, e, _ = lib.SHOT_TABLE[5]           # 360, 480
    sc = ctx.sc
    tau = make_tau(s, e)
    sc.cycles.volume_biased = True               # ray-marched volumes: ~3x faster than null scattering here

    # continuity with shot 4: same opened, sweating can; cone lines white-hot at f360
    s04.cold_can(ctx, density=0.6)                 # (part of it was shaken off by the boom)
    s04.open_can(ctx)
    # r2: boom peak 30 -> 18 and the f362 tail 4 -> 1.5: the charged print bloomed into a peach halo over the can
    s04.charge_label(sweeps=[], base_keys=[(s, 12.0), (BOOM, 18.0), (BOOM + 1, 1.5), (BOOM + 2, 0.8), (BOOM + 10, 0.3), (BOOM + 20, 0.0)],
                     gain=12.0)
    if P4C_S5["bloom"]:                            # 4c: off (s04 keeps its bloom; the option is shot-local)
        s04.add_bloom(sc, **s04.P4B_S4["bloom"])  # 4b: only the white-hot cone lines bloom, no halo round the can

    # ---- the can: launch on the shared clock, slight spin + tilt building into shot 6's spiral
    can = ctx.can
    for f in range(s, e):
        t = tau[f]
        h = can_height(t)
        can.location = (0.0, 0.0, h)
        spin = CAN_ROT_Z + math.radians(1.6 * t)
        tilt = math.radians(min(7.0, 0.6 * t))
        can.rotation_euler = (tilt * 0.6, -tilt, spin)
        if f == s:                                      # last instant of the rattle
            can.location = (0.0, 0.0, 0.00048)
            can.rotation_euler = (math.radians(0.9), math.radians(-0.6), CAN_ROT_Z)
        can.keyframe_insert("location", frame=f); can.keyframe_insert("rotation_euler", frame=f)
    if P4C_S5["can_rest"]:
        # phase 4c: the launch was keyed LINEAR from the f360 rest pose to f361 (12 mm up), so f360's shutter
        # (359.75-360.25) already saw the can rising ~3 mm: a soft, ghosted can on the held-breath frame. The rest
        # pose is held until rest_at (just before the hit), like the camera: f360 is a still frame.
        can.location = (0.0, 0.0, 0.00048)
        can.rotation_euler = (math.radians(0.9), math.radians(-0.6), CAN_ROT_Z)
        can.keyframe_insert("location", frame=P4B_S5["rest_at"]); can.keyframe_insert("rotation_euler", frame=P4B_S5["rest_at"])
    lib.set_interp(can, "LINEAR")
    # phase 4 lighting (item 23), shot-local, placed for the camera's mean position (az 0, low) before the rig
    # starts following the can: big key softbox upper-left of the lens, peach rims behind the can, ONE long strip
    c_ref = Vector((0.0, -0.55, 0.10)); t_ref = Vector((0.0, 0.0, 0.07))
    s01.p4_key(c_ref, t_ref, **P4_S5["key"])
    s01.p4_rims(c_ref, t_ref, **P4_S5["rims"])
    s01.p4b_rim(**P4B_S5["rim"])                   # phase 4b: one small hard specular rim (camera-right)
    st = s01.p4_strip(c_ref, t_ref, off=("LGT_Strip_L",), **dict(P4_S5["strip"], **P4C_S5["strip"]))
    if st is not None and P4C_S5["strip_spec_only"]:
        st.visible_diffuse = False                 # 4c: the strip's diffuse wash on the pearl paint WAS the broad band
    lib.lights_follow(ctx)
    p4b_can_key(ctx)                               # phase 4b: darker reflected tones on the metal (can-only key share)

    # ---- boom flash (bloom does the rest): one frame of light, decaying over three
    fd = bpy.data.lights.new("LGT_S5_Flash", "POINT"); fd.color = (1.0, 0.78, 0.60); fd.shadow_soft_size = 0.05
    fl = bpy.data.objects.new("LGT_S5_Flash", fd); sc.collection.objects.link(fl)
    fl.visible_camera = False; fl.visible_glossy = False; fl.visible_transmission = False   # light, not a glowing ball
    fl.location = (0.0, -0.03, 0.03)
    for f, w in [(s, 0.0), (BOOM, 14.0), (BOOM + 1, 1.2), (BOOM + 3, 0.3), (BOOM + 6, 0.0)]:   # r2: f362 2.5 -> 1.2 W
        fd.energy = w; fd.keyframe_insert("energy", frame=f)

    # ---- FX key: a big soft source from upper front-left, light-linked to the vapour / rings / drops
    #      only (the approved can lighting and the pre-lit set are untouched). Vapour is lit like a
    #      real cloud in a studio: bright where it faces the source, self-shadowed underneath.
    fxc = bpy.data.collections.new("FX_S5"); sc.collection.children.link(fxc)
    kd = bpy.data.lights.new("LGT_S5_FXKey", "AREA"); kd.shape = "DISK"; kd.size = 0.45
    kd.energy = FX_KEY_W; kd.color = (1.0, 0.965, 0.93)
    kl = bpy.data.objects.new("LGT_S5_FXKey", kd); sc.collection.objects.link(kl)
    kl.parent = ctx.rig
    kl.location = (-0.50, -0.20, 0.36)
    kl.rotation_euler = (Vector((0, 0, 0.09)) - Vector(kl.location)).to_track_quat("-Z", "Y").to_euler()
    kl.light_linking.receiver_collection = fxc
    # drop catch light: a small hard source front-right, linked to the droplets only, so every drop
    # carries a specular glint and the real-time frames' motion blur reads as bright streaks
    fxd = bpy.data.collections.new("FX_S5_Drops"); sc.collection.children.link(fxd)
    gd = bpy.data.lights.new("LGT_S5_DropGlint", "AREA"); gd.shape = "DISK"; gd.size = 0.22
    gd.energy = DROP_GLINT_W; gd.color = (1.0, 0.97, 0.94)
    gl = bpy.data.objects.new("LGT_S5_DropGlint", gd); sc.collection.objects.link(gl)
    gl.parent = ctx.rig
    gl.location = (0.34, -0.46, 0.30)
    gl.rotation_euler = (Vector((0, 0, 0.08)) - Vector(gl.location)).to_track_quat("-Z", "Y").to_euler()
    gl.light_linking.receiver_collection = fxd
    gl.visible_camera = False

    # ---- Prandtl-Glauert vapour cone (rides with the can, left behind when it rockets off)
    apex = 0.127                                         # just under the rim: the lid noses out of the cloud
    cone_o = bpy.data.objects.new("FX_S5_PGCone", _cone_shell("FX_S5_PGCone", apex, CONE_ANG))
    sc.collection.objects.link(cone_o); fxc.objects.link(cone_o)
    # condenses out of the pressure drop over ~4 frames, growing back from the shoulder (Open), peaks as
    # the kick ends, thins through the hang
    dens_keys = [(s, 0.0), (BOOM, 0.0), (BOOM + 1, 250.0), (BOOM + 2, 500.0), (BOOM + 4, 760.0), (BOOM + 7, 700.0),
                 (378, 470.0), (410, 300.0),
                 (450, 225.0), (455, 140.0), (459, 55.0), (463, 14.0), (467, 0.0), (e - 1, 0.0)]
    open_keys = [(BOOM, 0.05), (BOOM + 1, 0.20), (BOOM + 2, 0.38), (BOOM + 4, 0.60), (BOOM + 7, 0.80), (378, 0.95),
                 (450, 1.06), (e - 1, 1.35)]
    w_keys = [(f, 0.03 * tau[f]) for f in range(s, e, 2)]
    cam_keys = [(f, (math.sin(_cam_az(f)), -math.cos(_cam_az(f)))) for f in range(s, e, 4)]
    lib.link(cone_o, mat_pg_cone("MAT_S5_PGCone", apex, CONE_ANG, dens_keys, w_keys, open_keys, cam_keys))
    cone_o.active_material.cycles.volume_step_rate = 2.0
    cone_o.visible_shadow = True                         # self-shadowing: reads as density, not a card
    rel = 454                                            # after this the cone stops following
    last = Vector((0, 0, 0))
    for f in range(s, e):
        if f <= rel:
            loc = Vector((0, 0, can_height(tau[f])))
            last = loc
        else:
            dt = tau[f] - tau[rel]
            v_rel = can_height(tau[rel] + 0.5) - can_height(tau[rel] - 0.5)
            loc = last + Vector((0, 0, v_rel * 6.0 * (1 - math.exp(-dt / 6.0))))
        cone_o.location = loc
        k = 1.0 if f <= rel else 1.0 + 0.045 * (tau[f] - tau[rel])          # left behind: spreads as it evaporates
        cone_o.scale = (k, k, 1.0 + 0.5 * (k - 1.0))
        tl = math.radians(min(7.0, 0.6 * tau[min(f, rel)]))
        cone_o.rotation_euler = (tl * 0.6, -tl, CAN_ROT_Z + math.radians(1.6 * tau[f]))
        cone_o.keyframe_insert("location", frame=f); cone_o.keyframe_insert("scale", frame=f)
        cone_o.keyframe_insert("rotation_euler", frame=f)
    lib.set_interp(cone_o, "LINEAR")
    lib.show_between(cone_o, BOOM, e + 1)

    # ---- shockwaves. The bow and tail shocks of the N-wave are expanding spherical fronts centred on
    #      the can's path; a shock front only bends light where the ray grazes it, so each reads as a
    #      RING (its limb) from any camera height, with the travertine / can visibly bent inside the
    #      band and a faint Wilson-cloud bloom along it. Where the bow front meets the floor, a
    #      refractive ground ring (Mach stem) races out over the glossy floor.
    shells = [  # (emit frame, centre z above the can base at emission, R0, growth, lifetime, ior, haze)
        (BOOM, 0.072, 0.040, 0.034, 17.0, 1.025, 0.45),
        (BOOM + 1, 0.072, 0.030, 0.029, 14.5, 1.020, 0.45),
    ]
    smesh = _sphere_mesh("FX_S5_ShockSph", 64, 32)
    for i, (f0, zc, R0, g, life, ior, haze) in enumerate(shells):
        o = bpy.data.objects.new(f"FX_S5_Shock{i + 1}", smesh.copy())
        sc.collection.objects.link(o); fxc.objects.link(o)
        o.visible_shadow = False
        t0 = tau[f0]
        cz = can_height(t0) + zc
        frames = list(range(f0, e))
        locs, scls, fade = [], [], []
        for f in frames:
            tt = tau[f] - t0
            R = SHOCK_R(R0, g, tt)
            locs.append((0.0, 0.0, cz)); scls.append((R, R, R))
            fade.append((f, max(0.0, 1.0 - tt / life) ** 0.8))
        _bake(o, "location", frames, locs); _bake(o, "scale", frames, scls)
        lib.link(o, mat_shock_front(f"MAT_S5_Shock{i + 1}", [(f0 - 1, 0.0)] + fade[::2], ior=ior, haze=haze))
        lib.show_between(o, f0, e + 1)
    # ground ring: follows the bow front's footprint on the floor
    f0, zc, R0, g, life = shells[0][:5]
    cz = can_height(tau[f0]) + zc
    TUBE = 0.028                                 # torus minor radius in mesh space (major = 1)
    o = _torus("FX_S5_Shock0", minor=TUBE, major_segs=192, minor_segs=16); fxc.objects.link(o)
    o.visible_shadow = False
    frames = list(range(f0, e))
    locs, scls, fade = [], [], []
    for f in frames:
        tt = tau[f] - tau[f0]
        R = SHOCK_R(R0, g, tt)
        Rg = math.sqrt(max(R * R - cz * cz, 0.0)) + 0.03 * math.exp(-tt / 2.0)
        th = 0.0030 * (1.0 + 0.05 * tt)
        locs.append((0, 0, th * 0.9)); scls.append((max(Rg, 0.03), max(Rg, 0.03), th / TUBE))
        fade.append((f, max(0.0, 1.0 - tt / life) ** 0.8))
    _bake(o, "location", frames, locs); _bake(o, "scale", frames, scls)
    lib.link(o, mat_shock("MAT_S5_Shock0", [(f0 - 1, 0.0)] + fade[::2], ior=1.08, haze=200.0))
    lib.show_between(o, f0, e + 1)

    # ---- vapour skirt rolling out over the floor
    sk = _torus("FX_S5_Skirt", minor=0.42, major_segs=64, minor_segs=12)        # (not FX-key lit: stays a low mist)
    sk.visible_shadow = False
    lib.link(sk, mat_mist("MAT_S5_Skirt", scale=9.0, aniso=0.3, contrast=3.0, torus_minor=0.42,
                          drift=[(f, (0.0, 0.0, -0.03 * tau[f])) for f in range(s, e, 3)],
                          dens_keys=[(s, 0.0), (BOOM, 0.0), (BOOM + 1, 10.0), (BOOM + 3, 30.0), (BOOM + 6, 42.0), (420, 34.0),
                                     (458, 18.0), (466, 5.0), (472, 0.0)]))
    sk.active_material.cycles.volume_step_rate = 4.0
    for f in range(BOOM, e):
        tt = min(tau[f], 16.0)                    # stop growing once the can rockets off (never reaches camera)
        R = 0.03 + 0.050 * tt ** 0.62
        hz = 0.035 + 0.005 * tt                   # tube height = 0.42 * hz
        sk.location = (0, 0, hz * 0.42 * 0.45)
        sk.scale = (R, R, hz)
        sk.keyframe_insert("location", frame=f); sk.keyframe_insert("scale", frame=f)
    lib.set_interp(sk, "LINEAR")
    lib.show_between(sk, BOOM, e + 1)

    # ---- droplets: ligaments -> primaries + satellites, mixed sizes, drag, wobble, real motion blur
    water = s01.mat_water_drop("MAT_S5_Drops")
    dmesh = _sphere_mesh("FX_S5_Drop", 16, 8)
    dmesh_s = _sphere_mesh("FX_S5_DropS", 8, 5)           # tiny ones: cheaper sphere, same look
    frames = list(range(s, e))
    for k, (p0, v0, r, te, kind, ph) in enumerate(_spawn_drops(tau, s, e)):
        o = bpy.data.objects.new(f"FX_S5_Drop{k:03d}", dmesh if r > 0.0008 else dmesh_s)
        sc.collection.objects.link(o); fxc.objects.link(o); fxd.objects.link(o)
        lib.link(o, water)
        o.visible_shadow = r > 0.0012                        # mist does not need to cast shadows
        locs, rots, scls = _drop_track(p0, v0, r, te, kind, ph, tau, frames)
        _bake(o, "location", frames, locs); _bake(o, "rotation_euler", frames, rots)
        _bake(o, "scale", frames, scls)
        f_on = next((f for f in frames if tau[f] >= te), e)
        lib.show_between(o, max(s, f_on - 1), e + 1)

    # ---- camera: 35 mm, low and wide; 3-frame impact shake at the boom (translation + roll + lens
    #      punch, decaying). Cranes with the can; during the slow motion it keeps moving in REAL time
    #      (a slow ~30 deg bullet-time arc + gentle push-in) so the hang never feels frozen; then
    #      whip-tilts after the can as it rockets up.
    cam, aim = lib.camera_rig(ctx, lens=35.0, fstop=4.0)
    cam.data.clip_start = 0.01
    shake = {BOOM: (0.0075, -0.006, 0.015, -0.012), BOOM + 1: (-0.0055, 0.0045, -0.011, 0.010),
             BOOM + 2: (0.0026, -0.002, 0.005, -0.004)}               # (cam dx, cam dz, aim dx, aim dz)
    roll = {BOOM: 1.3, BOOM + 1: -0.9, BOOM + 2: 0.35}                 # degrees
    punch = {BOOM: 33.6, BOOM + 1: 34.4, BOOM + 2: 34.85}             # lens (mm): the hit pushes the frame

    hold = 458                                   # camera crane stops following here
    base = {}
    for f in range(s, e):
        h = can_height(tau[min(f, hold)])
        hf = h if f <= hold else h + 0.10 * (1 - math.exp(-(f - hold) / 7.0))
        arc = _sstep(364, 462, f)                # real-time arc through the slow motion
        az_f = _cam_az(f)
        dist = 0.57 - 0.07 * arc + 0.03 * _sstep(458, 476, f)
        cz = 0.055 + 0.55 * hf
        cam.location = Vector((math.sin(az_f) * dist, -math.cos(az_f) * dist, cz))
        aim.location = Vector((0.0, 0.0, 0.062 + 0.92 * hf))
        if f > hold:                             # whip-tilt up after the can as it rockets off
            k = _sstep(hold, 474, f) * 0.80
            target = can_height(tau[f]) + lib.CAN_H * 0.3
            aim.location.z += (target - aim.location.z) * k
        base[f] = (cam.location.copy(), aim.location.copy())
        if f in shake:
            cdx, cdz, adx, adz = shake[f]
            cam.location += Vector((cdx, 0.0, cdz)); aim.location += Vector((adx, 0.0, adz))
        cam.keyframe_insert("location", frame=f); aim.keyframe_insert("location", frame=f)
    fr = P4B_S5["rest_at"]; k = fr - (BOOM - 1)          # r2: un-shaken path until just before the hit
    if P4C_S5["can_rest"]:
        k = 0.0          # 4c: the crane holds with the can (it rose 1.8 mm / tilted 0.12 deg inside f360's shutter)
    for o, i in ((cam, 0), (aim, 1)):
        o.location = base[BOOM - 1][i].lerp(base[BOOM][i], k)
        o.keyframe_insert("location", frame=fr)
    lib.set_interp(cam, "LINEAR"); lib.set_interp(aim, "LINEAR")
    # roll: an empty's Z rotation multiplied AFTER the track-to result (camera-space roll)
    rl = bpy.data.objects.new("CAM_S5_Roll", None); sc.collection.objects.link(rl)
    for f in (s, BOOM - 1, P4B_S5["rest_at"], BOOM, BOOM + 1, BOOM + 2, BOOM + 3, e - 1):
        rl.rotation_euler = (0.0, 0.0, math.radians(roll.get(f, 0.0)))
        rl.keyframe_insert("rotation_euler", frame=f)
    lib.set_interp(rl, "LINEAR")
    cr = cam.constraints.new("COPY_ROTATION"); cr.target = rl
    cr.mix_mode = "AFTER"; cr.owner_space = "WORLD"; cr.target_space = "WORLD"     # = roll about the view axis
    for f in (s, BOOM - 1, P4B_S5["rest_at"], BOOM, BOOM + 1, BOOM + 2, BOOM + 3, e - 1):
        cam.data.lens = punch.get(f, 35.0)
        cam.data.keyframe_insert("lens", frame=f)
    lib.set_interp(cam.data, "LINEAR")
    if P4C_S5["shake_ease"]:
        p4c_ease_shake([cam, aim, rl, cam.data], P4B_S5["rest_at"], BOOM + 3)
    # r2: shutter keyed on the scene (lib.setup_render's static 0.5 is overridden by the fcurve on frame change)
    for f, v in P4B_S5["shutter"]:
        sc.render.motion_blur_shutter = v
        sc.keyframe_insert('render.motion_blur_shutter', frame=f)
    lib.set_interp(sc, "LINEAR", path="render.motion_blur_shutter")
    # focus follows the can (not the aim) so the can stays sharp while the frame leads it
    # phase 4 (item 24): on the can's FRONT (label) face, not its axis 26.5 mm behind it (at f/4 and ~0.5 m the
    # axis focus put the print right at the edge of the depth of field)
    foc = bpy.data.objects.new("CAM_S5_Focus", None); sc.collection.objects.link(foc)
    # phase 4 refix: the key softbox rides with the camera's ~30 deg bullet-time arc (the rig only copies the
    # can's LOCATION, so a world-fixed key drifted from upper-left-front at f361 to a left back-light by f440+).
    # Keyed in the rig's local space (= offset from the can origin): same distance / energy every frame.
    key = bpy.data.objects.get("LGT_Key_Softbox")
    kp = P4_S5["key"]; k_t = Vector((0.0, 0.0, 0.07))
    # phase 4b: the strip and the kept rim ride with the arc as well (world-fixed, the strip line slid off the
    # visible face and the rim swung round to the side through f380-458): same camera-relative place every frame
    strip = bpy.data.objects.get("LGT_Strip_R"); sp = P4_S5["strip"]
    rim = bpy.data.objects.get(P4B_S5["rim"]["keep"]); rp = P4_S5["rims"]
    for f in range(s, e):
        sc.frame_set(f)
        c = can.matrix_world @ Vector((0.0, 0.0, lib.CAN_H / 2))
        toward = cam.matrix_world.translation - c; toward.z = 0.0
        foc.location = c + toward.normalized() * (lib.CAN_R + 0.0005)
        foc.keyframe_insert("location", frame=f)
        if key is not None:
            org = can.matrix_world.translation
            fwd, right, upv = s01.cam_basis(cam.matrix_world.translation - org, k_t)
            v = (-right * kp["side"] - fwd * kp["front"] + upv * kp["up"]).normalized()
            s01.aim_light(key, k_t + v * kp["dist"], k_t)
            key.keyframe_insert("location", frame=f); key.keyframe_insert("rotation_euler", frame=f)
            if strip is not None:
                vs = (right * sp["side"] - fwd * sp["front"]).normalized()
                strip.location = k_t + vs * sp["dist"]
                look = k_t - strip.location; look.z = 0.0
                strip.rotation_euler = look.to_track_quat("-Z", "Y").to_euler()
                strip.keyframe_insert("location", frame=f); strip.keyframe_insert("rotation_euler", frame=f)
            if rim is not None:
                vr = (fwd + right * rp["spread"] + upv * rp["up"]).normalized()
                s01.aim_light(rim, k_t + vr * rp["dist"], k_t)
                rim.keyframe_insert("location", frame=f); rim.keyframe_insert("rotation_euler", frame=f)
    lib.set_interp(foc, "LINEAR")
    for o in (key, strip, rim):
        if o is not None:
            lib.set_interp(o, "LINEAR")
    cam.data.dof.focus_object = foc
