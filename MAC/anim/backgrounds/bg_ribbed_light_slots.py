"""MAC ATELIER, shots 4-5: ribbed travertine colonnade with charging peach light slots.

A curved wall of tall honed-travertine fins (flat monolithic faces, 9 mm chamfered arrises, every 6 deg) wraps the floor
2.3 m behind the can. Slim vertical peach light slots sit recessed in wider bays (one fin is left
out per slot, so each slot is centred in its bay). During the charge (shot 4) the slots brighten
with the cone streak, the outer pair leading by 2 frames so the charge converges on the can. On the
boom (s05.BOOM = 361) the slots flash for one frame, centre-out, then drop back so a hot band of
light is seen running up every slot from the floor, throwing a travelling glow on the stone beside
it. The band rides the shot's own speed-ramp clock (s05.make_tau): it races up in real time
(f361-366), hangs high on the slots in the 0.1x slow motion, then climbs on ahead of the can in the
1.6x ramp / crane-up. The shock rings and vapour cone refract the fins and slots.

Light hygiene / cost: by default the travertine is PRE-LIT: an emission shader evaluates the same
LGT_BG2_Wash softbox analytically (position, aim, 27 W, the f361 bounce keys, P cos_l cos_s /
(pi^2 d^2) softened by the box extent) plus the calibrated world/rig fill (0.22 per unit albedo),
soft fin shadows and contact AO. Wall, fins and slots are seen by camera / glossy / transmission
rays only (no diffuse / shadow visibility, emission_sampling NONE): no noise, no path continues
from them, the can rig is untouched (can luminance change < 0.3 %), and the set costs ~0.2-0.3 s
per animatic frame instead of ~1.3 s for the path-traced version. MAC_BG2_LIT=bsdf builds the
Principled + real receiver-linked wash light version instead (same look within a few sRGB levels;
for finals A/B). The floor is left exactly as the shot set it (its reflection of the fins and
slots is half the design).

Review pass 2 (art director must-fixes): fin relief halved (lit:shaded faces ~1.25:1, half-strength fin
shadows / corner AO) and finer stone texture so the vapour cone reads (set-only texture std behind the
cone 4-5 sRGB levels); per-fin stone tint (+/-3 % value, +/-2 % hue); vertical falloff (-18 % at z 5.8 m);
aerial haze toward the world centre colour with camera distance; shot 5 field settles to ~sRGB 110 after
the boom (Expo 1.0 -> 0.82, f366-380); soft knee on the analytic wash (no hot patch next to the box at
f479); slot strength capped outside the flash frames; shot 5 outer slots moved 48 -> 42 deg (off the frame
edge at f362); slots 0.038 m wide; shot 5 steady slots -10 % after the pulse; shot 4 gain 0.74 -> 0.68.
Review pass 3 (shot 5 crane-up f450-479, where the 35 mm camera tilts up and the wall fills the frame as
converging fin verticals): the slots fade with the boom (GAIN[5] 0.59 -> 0.40 -> 0.38, f450-470-479) and the
fin relief is keyed (Value "Relief", LINEAR: 0.5 until f450, 0.22 at f470-479). Relief drives the fin cosine,
fin shadows, corner AO, the per-fin tint and the fin-vs-bay albedo step. At f470 the slot lines sit about +7
to +14 sRGB over the ~112 field (was +35 to +44) and the fin stripes behind the can measure ~5-6 levels
peak-to-peak (the stone texture included). Shot 4 and shot 5 before f450 are unchanged.
In MAC_BG2_LIT=bsdf only the albedo/tint part of the relief key applies (the real light shades the fins).
FINALS: render shot 5 with MAC_BG2_LIT=bsdf (at least f355-380) so the walls take LGT_S5_Flash and the
cone glow physically; it matches the pre-lit animatic within ~4 sRGB levels (median abs diff).

World-fixed layout, phi measured from +Y toward +X: point(r, phi) = (r sin phi, r cos phi).
"""
import math
import os

import bmesh
import bpy
from mathutils import Matrix, Vector

import lib
from shots import s05

SHOTS = [4, 5]
ID = "bg_ribbed_light_slots"
PFX = f"SET_BG_{ID}_"

BOOM = s05.BOOM                          # 361
R_WALL, R_FIN, R_SLOT = 2.30, 2.25, 2.29
WALL_H = 7.5                             # the f479 crane-up reaches z 6.2 m on the wall
PHI_WALL = 75.0
FIN_STEP, FIN_PHI0 = 6.0, -72.0          # fins every 6 deg on R 2.25, phi -72..+72
FIN_T, FIN_R = 0.075, 0.10               # tangential x radial (m); the front is rounded (fluted)
SLOT_W, SLOT_Z0, SLOT_Z1 = 0.038, 0.02, 7.42
# Per-shot slot bearings (a slot replaces one fin, so they sit on the 6 deg fin grid). Shot 5's camera
# arc sweeps the can's wall projection from phi +16 to -16 deg: its slots stay outside +/-22.
# Shot 5 outer pair at +/-42 (not 48): at f362 +48 sat tangent to the right frame edge (x 0.97); +42 sits
# clearly inside (x 0.86) and -42 enters from the left with the arc (x 0.10-0.24 at f458).
SLOTS = {4: [-30.0, -6.0, 18.0, 42.0], 5: [-42.0, -24.0, 24.0, 42.0]}
SLOT_COLOR = (1.0, 0.70, 0.50)
# Display gain per shot, measured so steady slots display at sRGB <= 215 (shot 4's push blurs them ~4x)
GAIN = {4: [(300, 0.62), (330, 0.62), (345, 0.60), (359, 0.68)],
        5: [(360, 0.66), (366, 0.66), (376, 0.59), (450, 0.59), (470, 0.40), (479, 0.38)]}
# shot 5: -10 % once the pulse has gone up, then the slots fade with the boom as the can exits (f450-479)
# Slot strength cap (before the gain): only the flash frames may exceed the steady level (no blown smears)
CAP_KEYS = [(300, 1.9), (BOOM - 1, 9.0), (BOOM + 4, 1.25)]
WASH_E = 27.0
WASH_LOC, WASH_AIM = (-1.6, 0.4, 2.6), (0.3, 2.2, 0.9)
WASH_KEYS = [(300, WASH_E), (BOOM - 1, WASH_E), (BOOM, WASH_E * 45 / 27), (BOOM + 3, WASH_E)]
WASH_RGB = (1.0, 0.91, 0.82)
WASH_A2, WASH_K = 0.8, 1.09                # softbox extent (m^2) and the matching re-normalisation
# PRE-LIT (default): analytic, calibrated shading in an emission shader (see mat_travertine).
# MAC_BG2_LIT=bsdf builds the same set as Principled surfaces lit by the real wash light (finals A/B).
PRELIT = os.environ.get("MAC_BG2_LIT", "prelit") != "bsdf"
FILL, FILL_RGB = 0.22, (1.0, 0.95, 0.90)  # calibrated world + rig fill on a wall at 2.3 m (0.11 at albedo 0.5)
SHADOW_FLOOR = 0.25                      # soft-box penumbra: fin shadows never go fully dark
SLOTS_ACTIVE = []                        # set per shot in apply()
SPILL_COLOR = (1.0, 0.80, 0.64)          # softer than the slot itself: no saturated orange on the stone
SPILL_STEADY, SPILL_PULSE = 0.07, 0.40
PULSE_W = 0.14                           # pulse band half-width (m): the wall shows only ~0.8 m at f362
RELIEF = 0.5                             # fin relief contrast (cos / fin shadow / AO) vs a flat wall: lit:shaded ~1.25:1
# Relief is keyed per shot (Value node "Relief", LINEAR): in shot 5's crane-up / tilt the wall fills the frame and
# its converging fin verticals would compete with the exiting can, so the relief flattens f450-470 (texture, not pattern)
RELIEF_KEYS = {4: [(300, RELIEF)],
               5: [(360, RELIEF), (450, RELIEF), (470, 0.22), (479, 0.22)]}
WALL_RGB, FIN_RGB = (0.62, 0.47, 0.37), (0.66, 0.51, 0.40)   # bay wall / fin face albedo
HAZE_RGB = (0.33, 0.20, 0.15)            # world centre colour: aerial haze with camera distance
HAZE_D = (2.0, 6.0, 0.08, 0.24)          # distance (m) -> haze fraction
VFALL = (1.8, 5.8, 1.0, 0.82)            # height (m) -> brightness: the upper wall falls off ~18 %
WASH_KNEE = 0.35                         # soft knee on the wash term: no hot spot on the wall next to the box
TINT_V, TINT_H = 0.03, 0.02              # per-fin / per-bay stone variation (value, hue drift)
EXPO = {4: [(300, 1.0)],                # per-shot field exposure: after the boom the shot 5 room settles
        5: [(360, 1.0), (366, 1.0), (380, 0.82), (479, 0.82)]}   # ~sRGB 110 behind the vapour cone


def point(r, phi_deg, z=0.0):
    p = math.radians(phi_deg)
    return Vector((r * math.sin(p), r * math.cos(p), z))


# ---------------------------------------------------------------- small helpers (module-local)
def _coll(name):
    c = bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(c)
    return c


def _obj(coll, name, me):
    o = bpy.data.objects.new(name, me)
    coll.objects.link(o)
    return o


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


def _vm(N, L, op, a, b=None, scale=None, out=0):
    n = N.new("ShaderNodeVectorMath"); n.operation = op
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (tuple, list, Vector)):
            n.inputs[i].default_value = tuple(v)
        else:
            L(v, n.inputs[i])
    if scale is not None:
        if isinstance(scale, (int, float)):
            n.inputs["Scale"].default_value = scale
        else:
            L(scale, n.inputs["Scale"])
    return n.outputs[out]


def _mix(N, L, fac, a, b):
    """Float mix: a + fac * (b - a)."""
    n = N.new("ShaderNodeMix"); n.data_type = "FLOAT"; n.clamp_factor = True
    for sock, v in ((n.inputs["Factor"], fac), (n.inputs["A"], a), (n.inputs["B"], b)):
        if isinstance(v, (int, float)):
            sock.default_value = v
        else:
            L(v, sock)
    return n.outputs["Result"]


def _value(N, name, keys, interp=None):
    v = N.new("ShaderNodeValue"); v.name = v.label = name
    for f, x in keys:
        v.outputs[0].default_value = x
        v.outputs[0].keyframe_insert("default_value", frame=f)
    return v


def _set_interp(nt, node_name, interp, frames=None):
    """Interpolation for the keys of one Value node (all keys, or only those at `frames`)."""
    ad = nt.animation_data
    if not ad or not ad.action:
        return
    for fc in lib._fcurves(ad.action):
        if f'nodes["{node_name}"]' in fc.data_path:
            for kp in fc.keyframe_points:
                if frames is None or int(round(kp.co.x)) in frames:
                    kp.interpolation = interp


def _emitter_vis(o):
    o.visible_camera = True; o.visible_glossy = True; o.visible_transmission = True
    o.visible_diffuse = False; o.visible_shadow = False; o.visible_volume_scatter = False
    for m in o.data.materials:
        try:
            m.emission_sampling = "NONE"
        except (AttributeError, TypeError):
            m.cycles.emission_sampling = "NONE"


def _area(coll, name, loc, target, size, size_y, energy, color, receivers=None, glossy=True):
    ld = bpy.data.lights.new(name, "AREA")
    ld.shape = "RECTANGLE"; ld.size = size; ld.size_y = size_y
    ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); coll.objects.link(o)
    o.location = Vector(loc)
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    o.visible_camera = False; o.visible_glossy = glossy
    if receivers is not None:
        o.light_linking.receiver_collection = receivers
    return o


# ---------------------------------------------------------------- materials
def _stone_mods(N, L, sep, is_wall, rel=None):
    """Per-fin / per-bay stone variation (value +/-TINT_V, hue drift +/-TINT_H) and travertine pores
    (small horizontally elongated pits, just visible on the fin faces at 35 mm). Returns an RGB factor.
    rel (socket, relief / RELIEF) scales the per-fin variation with the keyed relief: it is fin-periodic too."""
    phi = _math(N, L, "ARCTAN2", sep.outputs["X"], sep.outputs["Y"])
    w = _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", phi, math.radians(FIN_PHI0)), math.radians(FIN_STEP))
    idx = _math(N, L, "FLOOR", w) if is_wall else _math(N, L, "ROUND", w)
    wn = N.new("ShaderNodeTexWhiteNoise"); wn.noise_dimensions = "1D"
    L(_math(N, L, "ADD", idx, 17.0 if is_wall else 0.0), wn.inputs["W"])
    v = _math(N, L, "MULTIPLY_ADD", wn.outputs["Value"], 2 * TINT_V, -TINT_V)
    sc = N.new("ShaderNodeSeparateColor"); L(wn.outputs["Color"], sc.inputs[0])
    h = _math(N, L, "MULTIPLY_ADD", sc.outputs[0], 2 * TINT_H, -TINT_H)
    if rel is not None:
        v, h = _math(N, L, "MULTIPLY", v, rel), _math(N, L, "MULTIPLY", h, rel)
    v = _math(N, L, "ADD", v, 1.0)
    cmb = N.new("ShaderNodeCombineXYZ")
    L(_math(N, L, "MULTIPLY", v, _math(N, L, "ADD", h, 1.0)), cmb.inputs[0])
    L(v, cmb.inputs[1])
    L(_math(N, L, "MULTIPLY", v, _math(N, L, "SUBTRACT", 1.0, h)), cmb.inputs[2])
    tc = N.new("ShaderNodeTexCoord")
    mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (18.0, 18.0, 45.0)
    L(tc.outputs["Object"], mp.inputs["Vector"])
    vo = N.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 1.0
    L(mp.outputs["Vector"], vo.inputs["Vector"])
    pit = N.new("ShaderNodeMapRange"); pit.clamp = True
    pit.inputs["From Min"].default_value = 0.06; pit.inputs["From Max"].default_value = 0.20
    pit.inputs["To Min"].default_value = 0.88; pit.inputs["To Max"].default_value = 1.0
    L(vo.outputs["Distance"], pit.inputs["Value"])
    return _vm(N, L, "SCALE", cmb.outputs[0], scale=pit.outputs["Result"])


def _look_post(N, L, nt, z, col, expo_keys):
    """Vertical falloff (upper wall ~18 % down at z 5.8 m), aerial haze toward the world centre colour
    with camera distance, per-shot field exposure, and a safety clamp (no background pixel blows out)."""
    vf = N.new("ShaderNodeMapRange"); vf.clamp = True; vf.interpolation_type = "SMOOTHSTEP"
    vf.inputs["From Min"].default_value, vf.inputs["From Max"].default_value = VFALL[0], VFALL[1]
    vf.inputs["To Min"].default_value, vf.inputs["To Max"].default_value = VFALL[2], VFALL[3]
    L(z, vf.inputs["Value"])
    col = _vm(N, L, "SCALE", col, scale=vf.outputs["Result"])
    tc = N.new("ShaderNodeTexCoord")
    dist = _vm(N, L, "LENGTH", tc.outputs["Camera"], out="Value")
    hz = N.new("ShaderNodeMapRange"); hz.clamp = True
    hz.inputs["From Min"].default_value, hz.inputs["From Max"].default_value = HAZE_D[0], HAZE_D[1]
    hz.inputs["To Min"].default_value, hz.inputs["To Max"].default_value = HAZE_D[2], HAZE_D[3]
    L(dist, hz.inputs["Value"])
    mx = N.new("ShaderNodeMix"); mx.data_type = "VECTOR"; mx.clamp_factor = True
    L(hz.outputs["Result"], mx.inputs["Factor"]); L(col, mx.inputs[4])
    mx.inputs[5].default_value = HAZE_RGB
    E = _value(N, "Expo", expo_keys); _set_interp(nt, "Expo", "LINEAR")
    col = _vm(N, L, "SCALE", mx.outputs[1], scale=E.outputs[0])
    return _vm(N, L, "MINIMUM", col, (0.78, 0.78, 0.78)), hz.outputs["Result"], vf.outputs["Result"], E.outputs[0]


def mat_travertine(name, base, spill=None, is_wall=True, expo_keys=((300, 1.0),), relief_keys=((300, RELIEF),),
                   base_flat=None):
    """Honed travertine: horizontal strata (period 0.11 m, noise-wobbled), low sheen, plus a
    height ramp of self-lift so the upper wall stays at field value in the crane-up frames.
    Keyed relief (Value "Relief"): drives the fin cosine, fin shadows, corner AO, the per-fin tint and (fins,
    via base_flat = the wall colour) the fin-vs-bay albedo step, so at low relief the ribs flatten to texture."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    Rl = _value(N, "Relief", relief_keys); _set_interp(nt, "Relief", "LINEAR")
    relief = Rl.outputs[0]
    rel = _math(N, L, "DIVIDE", relief, RELIEF)                      # 1 at the designed relief
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.55
    b.inputs["Specular IOR Level"].default_value = 0.40
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    z = sep.outputs["Z"]
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 2.0
    L(tc.outputs["Object"], nz.inputs["Vector"])
    ph = _math(N, L, "MULTIPLY_ADD", z, 2 * math.pi / 0.11, _math(N, L, "MULTIPLY", nz.outputs["Fac"], 7.0))
    cs = _math(N, L, "COSINE", ph)
    # bedding veins: noise stretched along the strata (long in x/y, thin in z), so the banding reads
    # as stone, not as a tile grid against the fin rhythm
    mpv = N.new("ShaderNodeMapping"); mpv.inputs["Scale"].default_value = (0.6, 0.6, 9.0)
    L(tc.outputs["Object"], mpv.inputs["Vector"])
    nzv = N.new("ShaderNodeTexNoise"); nzv.inputs["Scale"].default_value = 1.6; nzv.inputs["Detail"].default_value = 3.0
    L(mpv.outputs["Vector"], nzv.inputs["Vector"])
    cs = _math(N, L, "MULTIPLY_ADD", nzv.outputs["Fac"], 3.0, _math(N, L, "MULTIPLY", cs, 0.35))
    cs = _math(N, L, "SUBTRACT", cs, 1.5)
    # fine cloudiness so big faces are not flat CG grey (kept low: the cone must read against it)
    nz2 = N.new("ShaderNodeTexNoise"); nz2.inputs["Scale"].default_value = 9.0; nz2.inputs["Detail"].default_value = 4.0
    L(tc.outputs["Object"], nz2.inputs["Vector"])
    cl = _math(N, L, "MULTIPLY_ADD", nz2.outputs["Fac"], 0.05, 0.975)     # 0.975..1.025
    mr = N.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = -1.0; mr.inputs["From Max"].default_value = 1.0
    mr.inputs["To Min"].default_value = 0.955; mr.inputs["To Max"].default_value = 1.025
    L(cs, mr.inputs["Value"])
    k = _math(N, L, "MULTIPLY", mr.outputs["Result"], cl)
    base_rgb = N.new("ShaderNodeRGB"); base_rgb.outputs[0].default_value = (*base, 1.0)
    mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MULTIPLY"
    mix.inputs["Factor"].default_value = 1.0
    if base_flat is not None:          # fin face colour eases toward the bay colour as the relief drops
        bm_ = N.new("ShaderNodeMix"); bm_.data_type = "RGBA"; bm_.clamp_factor = True
        bm_.inputs["A"].default_value = (*base_flat, 1.0); L(base_rgb.outputs[0], bm_.inputs["B"])
        L(rel, bm_.inputs["Factor"])
        L(bm_.outputs["Result"], mix.inputs["A"])
    else:
        L(base_rgb.outputs[0], mix.inputs["A"])
    cmb = N.new("ShaderNodeCombineXYZ")
    for i in range(3):
        L(k, cmb.inputs[i])
    L(_vm(N, L, "MULTIPLY", cmb.outputs[0], _stone_mods(N, L, sep, is_wall, rel)), mix.inputs["B"])
    albedo = mix.outputs["Result"]
    lift = N.new("ShaderNodeMapRange"); lift.clamp = True
    lift.inputs["From Min"].default_value = 1.5; lift.inputs["From Max"].default_value = 6.0
    lift.inputs["To Min"].default_value = 0.10; lift.inputs["To Max"].default_value = 0.30
    L(z, lift.inputs["Value"])
    if not PRELIT:
        # BSDF (finals) mode: the real wash lights the Principled surface; falloff / exposure go into the
        # albedo and the self-lift, the aerial haze is a mix toward an emission of the world centre colour
        _, hzf, vff, ex = _look_post(N, L, nt, z, (0.0, 0.0, 0.0), expo_keys)
        alb = _vm(N, L, "SCALE", _vm(N, L, "SCALE", albedo, scale=vff), scale=ex)
        L(alb, b.inputs["Base Color"])
        vlift = _vm(N, L, "SCALE", alb, scale=lift.outputs["Result"])
        if spill is not None:
            sp = _spill(N, L, nt, sep, z, spill)
            vlift = _vm(N, L, "ADD", vlift, _vm(N, L, "SCALE", SPILL_COLOR, scale=sp))
        L(vlift, b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1.0
        hem = N.new("ShaderNodeEmission"); hem.inputs["Color"].default_value = (*HAZE_RGB, 1.0)
        L(ex, hem.inputs["Strength"])
        ms = N.new("ShaderNodeMixShader"); L(hzf, ms.inputs[0]); L(b.outputs[0], ms.inputs[1]); L(hem.outputs[0], ms.inputs[2])
        L(ms.outputs[0], N["Material Output"].inputs["Surface"])
        return m
    # ---- PRE-LIT: the travertine is shaded analytically (calibrated irradiance from the world/rig fill
    #      and the LGT_BG2_Wash softbox, P cos_l cos_s / (pi^2 d^2), soft fin shadows, contact AO) and
    #      emitted. Camera / glossy / transmission rays see it; no path continues from it, so the set
    #      costs ~0.3 s/frame instead of ~1.3 s and is noise-free at 8 spp.
    geo = N.new("ShaderNodeNewGeometry")
    P, Nrm = geo.outputs["Position"], geo.outputs["Normal"]
    dL = _vm(N, L, "SUBTRACT", WASH_LOC, P)
    dist2 = _vm(N, L, "DOT_PRODUCT", dL, dL, out="Value")
    dh = _vm(N, L, "NORMALIZE", dL)
    ldir = (Vector(WASH_AIM) - Vector(WASH_LOC)).normalized()
    # relief: the true facet cosine is blended toward that of a flat wall (radial normal) so the lit-left /
    # shaded-right fin faces sit at ~1.25:1 and the ribs stay quiet behind the vapour cone
    nr = _vm(N, L, "NORMALIZE", _vm(N, L, "MULTIPLY", P, (-1.0, -1.0, 0.0)))
    c_true = _math(N, L, "MAXIMUM", _vm(N, L, "DOT_PRODUCT", Nrm, dh, out="Value"), 0.0)
    c_flat = _math(N, L, "MAXIMUM", _vm(N, L, "DOT_PRODUCT", nr, dh, out="Value"), 0.0)
    cos_s = _mix(N, L, relief, c_flat, c_true)
    cos_l = _math(N, L, "MAXIMUM", _vm(N, L, "DOT_PRODUCT", tuple(-ldir), dh, out="Value"), 0.0)
    W = _value(N, "WashE", WASH_KEYS); _set_interp(nt, "WashE", "CONSTANT", {BOOM - 1}); _set_interp(nt, "WashE", "LINEAR", {BOOM})
    # point-source law, softened by the softbox's extent (a^2 = WASH_A2) so the upper wall near the
    # light does not blow up the way a point light would; WASH_K re-normalises at the 3 m calibration point
    wash = _math(N, L, "DIVIDE", _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", cos_s, cos_l), W.outputs[0]),
                 _math(N, L, "MULTIPLY", _math(N, L, "ADD", dist2, WASH_A2), math.pi ** 2 / WASH_K))
    # soft knee (w / sqrt(1 + (w/k)^2)): the field (w ~0.18) moves ~6 %, the patch next to the box is tamed
    wash = _math(N, L, "DIVIDE", wash, _math(N, L, "SQRT", _math(N, L, "MULTIPLY_ADD",
                 _math(N, L, "POWER", _math(N, L, "DIVIDE", wash, WASH_KNEE), 2.0), 1.0, 1.0)))
    # bay coordinate u (0 at a fin centre, growing toward +phi) and the light's tangential slant
    phi = _math(N, L, "ARCTAN2", sep.outputs["X"], sep.outputs["Y"])
    step = math.radians(FIN_STEP)
    w = _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", phi, math.radians(FIN_PHI0)), step)
    u = _math(N, L, "SUBTRACT", w, _math(N, L, "FLOOR", w))
    sx, cx = _math(N, L, "SINE", phi), _math(N, L, "COSINE", phi)
    dsep = N.new("ShaderNodeSeparateXYZ"); L(dh, dsep.inputs[0])
    t = _math(N, L, "SUBTRACT", _math(N, L, "MULTIPLY", dsep.outputs["X"], cx), _math(N, L, "MULTIPLY", dsep.outputs["Y"], sx))
    n_in = _math(N, L, "MAXIMUM", _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY_ADD", dsep.outputs["X"], sx,
                                                             _math(N, L, "MULTIPLY", dsep.outputs["Y"], cx)), -1.0), 0.15)
    hw = (FIN_T / 2) / (step * R_FIN)
    s_u = _math(N, L, "DIVIDE", _math(N, L, "MULTIPLY", _math(N, L, "ABSOLUTE", t), FIN_R / (step * R_WALL)), n_in)
    pos = _math(N, L, "GREATER_THAN", t, 0.0)                         # light from +phi: shadow on the bay's far side
    a = _math(N, L, "SUBTRACT", _mix(N, L, pos, u, _math(N, L, "SUBTRACT", 1.0, u)), hw)
    sh = N.new("ShaderNodeMapRange"); sh.interpolation_type = "SMOOTHSTEP"
    L(a, sh.inputs["Value"])
    L(_math(N, L, "MULTIPLY", s_u, 0.45), sh.inputs["From Min"]); L(_math(N, L, "MULTIPLY", s_u, 1.35), sh.inputs["From Max"])
    L(_math(N, L, "MULTIPLY_ADD", relief, -(1.0 - SHADOW_FLOOR), 1.0), sh.inputs["To Min"])
    # the casting fin is missing where a slot replaced it: no shadow there
    phi_f = _math(N, L, "SUBTRACT", phi, _math(N, L, "MULTIPLY", _mix(N, L, pos, u, _math(N, L, "SUBTRACT", u, 1.0)), step))
    dmin = None
    for sd in SLOTS_ACTIVE:
        d = _math(N, L, "ABSOLUTE", _math(N, L, "SUBTRACT", phi_f, math.radians(sd)))
        dmin = d if dmin is None else _math(N, L, "MINIMUM", dmin, d)
    has_fin = _math(N, L, "GREATER_THAN", dmin, math.radians(1.0))
    shadow = _mix(N, L, has_fin, 1.0, sh.outputs["Result"])
    if not is_wall:
        shadow = 1.0
    # contact AO: fin / wall corners (halved with the relief) and the floor line
    edge = _math(N, L, "MAXIMUM", _math(N, L, "SUBTRACT", _math(N, L, "MINIMUM", u, _math(N, L, "SUBTRACT", 1.0, u)), hw), 0.0)
    ao = (_math(N, L, "MULTIPLY_ADD", _math(N, L, "EXPONENT", _math(N, L, "DIVIDE", edge, -0.05)),
                _math(N, L, "MULTIPLY", relief, -0.22), 1.0)
          if is_wall else 1.0)
    ao = _math(N, L, "MULTIPLY", ao, _math(N, L, "MULTIPLY_ADD", _math(N, L, "EXPONENT", _math(N, L, "DIVIDE", z, -0.12)), -0.18, 1.0))
    fill = _math(N, L, "MULTIPLY", ao, FILL)
    lit = _vm(N, L, "ADD", _vm(N, L, "SCALE", FILL_RGB, scale=fill),
              _vm(N, L, "SCALE", WASH_RGB, scale=_math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", wash, shadow), ao)))
    col = _vm(N, L, "MULTIPLY", albedo, lit)
    col = _vm(N, L, "ADD", col, _vm(N, L, "SCALE", albedo, scale=lift.outputs["Result"]))
    if spill is not None:
        col = _vm(N, L, "ADD", col, _vm(N, L, "SCALE", SPILL_COLOR, scale=_spill(N, L, nt, sep, z, spill)))
    col = _look_post(N, L, nt, z, col, expo_keys)[0]
    N.remove(b)
    em = N.new("ShaderNodeEmission"); L(col, em.inputs["Color"]); em.inputs["Strength"].default_value = 1.0
    L(em.outputs[0], N["Material Output"].inputs["Surface"])
    return m


def _spill(N, L, nt, sep, z, spill):
    """Slot spill as shader emission (zero noise): the recessed LED lights its own bay, and the
    pulse band throws a travelling glow onto the travertine beside every slot."""
    slots, s_keys, zk, gk, gain_keys, const_frames = spill
    phi = _math(N, L, "ARCTAN2", sep.outputs["X"], sep.outputs["Y"])           # bearing from +Y toward +X
    dmin = None
    for sd in slots:
        d = _math(N, L, "ABSOLUTE", _math(N, L, "SUBTRACT", phi, math.radians(sd)))
        dmin = d if dmin is None else _math(N, L, "MINIMUM", dmin, d)
    arc = _math(N, L, "MULTIPLY", dmin, R_WALL)                                 # metres along the wall
    near = _math(N, L, "EXPONENT", _math(N, L, "DIVIDE", arc, -0.07))
    wide = _math(N, L, "EXPONENT", _math(N, L, "DIVIDE", arc, -0.16))
    S = _value(N, "S", s_keys); G = _value(N, "G", gain_keys)
    Pz = _value(N, "PulseZ", zk); Pg = _value(N, "PulseGain", gk)
    _set_interp(nt, "S", "BEZIER"); _set_interp(nt, "S", "CONSTANT", const_frames)
    for nm in ("G", "PulseZ", "PulseGain"):
        _set_interp(nt, nm, "LINEAR")
    dz = _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", z, Pz.outputs[0]), PULSE_W * 1.6)
    band = _math(N, L, "EXPONENT", _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", dz, dz), -1.0))
    steady = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", S.outputs[0], near), SPILL_STEADY)
    pulse = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", band, wide), Pg.outputs[0])
    return _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY_ADD", pulse, SPILL_PULSE, steady), G.outputs[0])


def mat_slot(name, s_keys, gain_keys, pulse_z_keys, pulse_gain_keys, const_frames):
    """Emission-only light slot. Strength = G * (S * (1 - 0.35 z/7.4) + Pg * exp(-((z - Pz)/PULSE_W)^2)),
    z = Object Z (every slot has its origin at its base, so Object Z = height)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    z = sep.outputs["Z"]
    S = _value(N, "S", s_keys)
    G = _value(N, "G", gain_keys)
    Pz = _value(N, "PulseZ", pulse_z_keys)
    Pg = _value(N, "PulseGain", pulse_gain_keys)
    fall = _math(N, L, "MULTIPLY_ADD", z, -0.35 / 7.4, 1.0)
    steady = _math(N, L, "MULTIPLY", S.outputs[0], fall)
    d = _math(N, L, "DIVIDE", _math(N, L, "SUBTRACT", z, Pz.outputs[0]), PULSE_W)
    band = _math(N, L, "EXPONENT", _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", d, d), -1.0))
    tot = _math(N, L, "MULTIPLY_ADD", band, Pg.outputs[0], steady)
    Cap = _value(N, "Cap", CAP_KEYS)            # only the flash frames may exceed the steady level
    tot = _math(N, L, "MINIMUM", tot, Cap.outputs[0])
    # soft ends so the slot reads as a recessed LED channel, not a cut quad
    u = sep.outputs["X"]
    edge = N.new("ShaderNodeMapRange"); edge.interpolation_type = "SMOOTHSTEP"
    edge.inputs["From Min"].default_value = SLOT_W * 0.5; edge.inputs["From Max"].default_value = SLOT_W * 0.18
    L(_math(N, L, "ABSOLUTE", u), edge.inputs["Value"])
    core = _math(N, L, "MULTIPLY_ADD", edge.outputs["Result"], 0.55, 0.45)    # 0.45 at the lip, 1 in the core
    tot = _math(N, L, "MULTIPLY", _math(N, L, "MULTIPLY", tot, core), G.outputs[0])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*SLOT_COLOR, 1.0)
    L(tot, em.inputs["Strength"])
    L(em.outputs[0], N["Material Output"].inputs["Surface"])
    _set_interp(nt, "S", "BEZIER")
    _set_interp(nt, "S", "CONSTANT", const_frames)
    _set_interp(nt, "G", "LINEAR")
    _set_interp(nt, "PulseZ", "LINEAR")
    _set_interp(nt, "PulseGain", "LINEAR")
    _set_interp(nt, "Cap", "CONSTANT")
    return m


# ---------------------------------------------------------------- geometry
def _wall_mesh(name):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    segs = 96
    lo, hi = [], []
    for i in range(segs + 1):
        phi = -PHI_WALL + 2 * PHI_WALL * i / segs
        lo.append(bm.verts.new(point(R_WALL, phi, 0.0)))
        hi.append(bm.verts.new(point(R_WALL, phi, WALL_H)))
    for i in range(segs):
        bm.faces.new((lo[i], hi[i], hi[i + 1], lo[i + 1]))
    bm.normal_update(); bm.faces.ensure_lookup_table()
    f0 = bm.faces[0]
    c = f0.calc_center_median()
    if f0.normal.dot(-Vector((c.x, c.y, 0.0))) < 0:         # normals toward the origin
        bmesh.ops.reverse_faces(bm, faces=bm.faces[:])
    bm.to_mesh(me); bm.free()
    return me


def _fins_mesh(name, slots):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    n = int(round((-2 * FIN_PHI0) / FIN_STEP))
    for k in range(n + 1):
        phi = FIN_PHI0 + FIN_STEP * k
        if any(abs(phi - s) < 2.3 for s in slots):
            continue
        tmp = bmesh.new()
        bmesh.ops.create_cube(tmp, size=1.0)
        tmp.normal_update()
        bmesh.ops.scale(tmp, verts=tmp.verts, vec=(FIN_T, FIN_R, WALL_H))
        # caps are never seen (floor / above 6.2 m): drop them
        bmesh.ops.delete(tmp, geom=[f for f in tmp.faces if abs(f.normal.z) > 0.5], context="FACES_ONLY")
        front = [e for e in tmp.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1.0
                 and e.verts[0].co.y < 0]                      # local -Y = the face toward the can
        # monolithic stone: flat faces, crisp arrises (a 9 mm chamfer catches a hairline of light)
        bmesh.ops.bevel(tmp, geom=front, offset=0.009, segments=2, affect="EDGES", profile=0.5)
        back = [e for e in tmp.edges if abs(e.verts[0].co.z - e.verts[1].co.z) > 1.0 and e.verts[0].co.y > 0.04]
        bmesh.ops.bevel(tmp, geom=back, offset=0.006, segments=1, affect="EDGES", profile=0.5)
        M = Matrix.Translation(point(R_FIN, phi, WALL_H / 2)) @ Matrix.Rotation(-math.radians(phi), 4, "Z")
        bmesh.ops.transform(tmp, matrix=M, verts=tmp.verts)
        tme = bpy.data.meshes.new("tmp"); tmp.to_mesh(tme); tmp.free()
        bm.from_mesh(tme); bpy.data.meshes.remove(tme)
    bm.to_mesh(me); bm.free()
    me.shade_flat()
    return me


def _slot_mesh(name):
    """Quad in local XZ (x across, z up), origin at its base, facing local -Y."""
    me = bpy.data.meshes.new(name)
    h = SLOT_Z1 - SLOT_Z0
    w = SLOT_W / 2
    me.from_pydata([(-w, 0, 0), (w, 0, 0), (w, 0, h), (-w, 0, h)], [], [(0, 1, 2, 3)])
    me.update()
    return me


# ---------------------------------------------------------------- animation
def _slot_keys(outer):
    """S keys. Outer slots lead the charge by 2 frames (converging) and flash 1 frame later (centre-out)."""
    lead = 2 if outer else 0
    flash = BOOM + (1 if outer else 0)
    keys = [(300, 1.0), (330 - lead, 1.0), (358 - lead, 1.6), (360 - lead, 1.8)]
    if outer:
        keys.append((BOOM, 1.8))
    # one-frame flash, then the slot drops back at once so the pulse band (PulseGain) reads as a hot
    # segment running up a calm slot instead of being lost in a fully saturated one
    keys += [(flash, 2.2), (flash + 1, 1.0), (380, 0.95), (479, 0.95)]
    const = {flash - 1, flash}
    return keys, const


def _pulse_keys():
    """The pulse rides the shot's speed-ramp clock: it races up in real time (f361-367), hangs in the
    0.1x slow motion (f378-450) high on the slots, and climbs on ahead of the can in the 1.6x ramp."""
    s, e, _ = lib.SHOT_TABLE[5]
    tau = s05.make_tau(s, e)
    t0 = tau[BOOM]
    zk = [(BOOM - 1, 0.0), (BOOM, 0.0)]
    gk = [(BOOM - 1, 0.0), (BOOM, 1.9)]
    for f in range(BOOM + 1, e):
        t = tau[f] - t0
        if t < 5.0:
            z = 0.20 * t                              # real time: the band leaps off the floor
        elif t < 20.0:
            z = 1.0 + 0.035 * (t - 5.0)               # 0.1x: it hangs, glowing, high on the slots
        else:
            z = 1.525 + 0.12 * (t - 20.0)             # 1.6x: it runs on up, ahead of the can
        zk.append((f, z))
        gk.append((f, 0.22 + 1.70 * math.exp(-t / 4.0)))
    return zk, gk


# ---------------------------------------------------------------- apply
def apply(ctx, shot):
    sc = ctx.sc
    f_keep = sc.frame_current
    coll = _coll("BG2")
    slots = SLOTS[shot]
    SLOTS_ACTIVE[:] = slots

    zk, gk = _pulse_keys()
    inner_s, inner_c = _slot_keys(False)
    outer_s, outer_c = _slot_keys(True)
    spill = (slots, inner_s, zk, gk, GAIN[shot], inner_c)

    wall = _obj(coll, PFX + "Wall", _wall_mesh(PFX + "Wall"))
    lib.link(wall, mat_travertine("MAT_BG2_Travertine", WALL_RGB, spill, expo_keys=EXPO[shot],
                                  relief_keys=RELIEF_KEYS[shot]))
    fins = _obj(coll, PFX + "Fins", _fins_mesh(PFX + "Fins", slots))
    lib.link(fins, mat_travertine("MAT_BG2_Fin", FIN_RGB, spill, is_wall=False, expo_keys=EXPO[shot],
                                  relief_keys=RELIEF_KEYS[shot], base_flat=WALL_RGB))
    if PRELIT:                     # seen (camera, floor reflection, chrome, refraction), never sampled or bounced
        for o in (wall, fins):
            _emitter_vis(o)
    m_in = mat_slot("MAT_BG2_Slot", inner_s, GAIN[shot], zk, gk, inner_c)
    m_out = mat_slot("MAT_BG2_SlotOuter", outer_s, GAIN[shot], zk, gk, outer_c)
    order = sorted(slots, key=abs)
    sme = _slot_mesh(PFX + "Slot")
    for i, phi in enumerate(slots):
        o = _obj(coll, PFX + f"Slot_{i}", sme.copy())
        o.location = point(R_SLOT, phi, SLOT_Z0)
        o.rotation_euler = (0.0, 0.0, -math.radians(phi))     # local -Y faces the origin
        lib.link(o, m_out if phi in order[2:] else m_in)
        n = o.matrix_world.to_3x3() @ Vector((0, -1, 0))
        assert n.dot(-o.location.normalized()) > 0
        _emitter_vis(o)

    if PRELIT:                     # the wash is baked into the travertine shader (same position, energy, keys)
        sc.frame_set(f_keep)
        return
    wash = _area(coll, "LGT_BG2_Wash", WASH_LOC, WASH_AIM, 2.4, 0.8, WASH_E,
                 WASH_RGB, receivers=coll, glossy=False)
    wash.name = PFX + "Wash"
    wash.visible_transmission = False
    ld = wash.data
    for f, e_ in WASH_KEYS:
        ld.energy = e_; ld.keyframe_insert("energy", frame=f)
    if ld.animation_data and ld.animation_data.action:
        for fc in lib._fcurves(ld.animation_data.action):
            for kp in fc.keyframe_points:
                if int(round(kp.co.x)) == BOOM - 1:
                    kp.interpolation = "CONSTANT"
    sc.frame_set(f_keep)
