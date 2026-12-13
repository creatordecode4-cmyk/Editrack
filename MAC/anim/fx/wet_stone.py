"""Wet polished-stone podium for the closing shots 10-13 (fix item 19, light look).

The podium is ONE physical object across shots 10-13 (s10.build_podium); everything here is called from
there, so the look carries into 11-13. Pieces:

1. wet_layout(): one seeded, deterministic 'where is the water' story shared by geometry and shaders:
   an irregular puddle edge on the top (dry polished margin 1-9 mm wide), a few SPILL points where the
   puddle reaches the edge and runs over, each spill = beads pooled on the bevel lip + a wet run down the
   side ending (most of them) in a hanging drop.
2. mat_polished_stone(): pale warm pearl marble (never dark): cloudy cream ground, soft grey-taupe and
   honey veins (iso-lines of a warped fBm), mm calcite grain, a touch of subsurface for depth, honed base
   under a mirror clear coat. Wet / dry from two baked masks (top + side, numpy -> packed images):
   wet stone darker + a bit more saturated + mirror sharp; dry polished stone has a satin coat with faint
   smudges. Under the puddle the stone's own coat is cut (the water surface takes over the reflection;
   water-on-stone barely reflects). Two analytic 'softbox' reflections (print_lens._window_reflection,
   evaluated from the reflected view vector -> noise-free at 8 spp) draw the classic polished-cylinder
   strip highlights on the side; they move correctly when the podium turns (shot 11).
3. mat_wet_film(): the puddle surface. Fresnel(1.333) mirror skin over a STRAIGHT pass-through to the stone
   (no thin refractive slab: the old 0.6 mm transmissive slab trapped grazing rays by total internal
   reflection at its air-side bottom face -> the wet top rendered as a dark metal plate). Backfaces are
   fully transparent so the solidify shell of add_film_solidify() is harmless.
4. shape_film(): bends the polar film disc to the puddle outline with a rounded meniscus edge (the edge
   catches a highlight line like real standing water).
5. add_beads(): water beads on the bevel lip, small satellites on the dry margin, hanging drops at the end
   of the side runs (print_lens.mat_water_bead with an analytic softbox glint so they sparkle at 8 spp).
6. add_meniscus(): the water fillet where the can stands in the puddle (contact line).
"""
import math
import random

import bpy
import numpy as np
from mathutils import Vector

import lib
from fx.print_lens import _window_reflection, mat_water_bead

# stone palette (linear): warm pearl cream, a hair lighter than the old pearl lacquer (0.47, 0.385, 0.325)
STONE = (0.50, 0.415, 0.350)
VEIN_GREY = (0.27, 0.228, 0.205)        # soft warm-grey vein
VEIN_HONEY = (0.47, 0.355, 0.255)       # faint honey vein (crema)
SIDE_W, SIDE_H, TOP_N = 2048, 160, 512


# ---------------------------------------------------------------- 1. layout
def wet_layout(pod_r, pod_h, film_r, bevel, seed=19):
    """Deterministic water layout. Angles: theta = atan2(y, x) in podium object space (camera at -Y is
    theta = -90 deg). Returns dict(spills=[...], edge(theta)->puddle radius, dry_beads=[(x, y, r)])."""
    rnd = random.Random(seed)
    # spill points: three in the camera half (off the centre line under the logo), four behind
    spill_deg = [-128.0, -71.0, -38.0, 12.0, 74.0, 141.0, 178.0]
    spills = []
    for k, d in enumerate(spill_deg):
        th = math.radians(d + rnd.uniform(-4, 4))
        spills.append(dict(theta=th,
                           width=rnd.uniform(0.0030, 0.0055),               # wet run width on the side (m)
                           length=rnd.uniform(0.010, 0.036) if k != 1 else 0.031,
                           drop=rnd.uniform(0.0012, 0.0019) if k not in (2, 5) else 0.0,
                           wander=rnd.uniform(-0.0012, 0.0012)))
    harm = [(rnd.uniform(0.0008, 0.0022), n, rnd.uniform(0, 2 * math.pi)) for n in (2, 3, 5, 7, 11)]

    def edge(theta):
        """Puddle radius at theta: dry margin 1.5-9 mm, pulled out to the lip at each spill."""
        m = 0.0050 + sum(a * math.sin(n * theta + p) for a, n, p in harm)
        m = min(max(m, 0.0015), 0.0095)
        for sp in spills:
            dth = math.atan2(math.sin(theta - sp["theta"]), math.cos(theta - sp["theta"]))
            w = (sp["width"] * 1.6) / pod_r                                  # angular half-width of the tongue
            m *= 1.0 - math.exp(-(dth / w) ** 2)
        return film_r - m

    dry_beads = []
    for i in range(70):                                                      # satellites on the dry margin
        th = rnd.uniform(-math.pi, math.pi)
        e = edge(th)
        if film_r - e < 0.0018:
            continue
        rr = rnd.uniform(e + 0.0008, film_r - 0.0004)
        dry_beads.append((rr * math.cos(th), rr * math.sin(th), rnd.uniform(0.00025, 0.0007)))
    return dict(spills=spills, edge=edge, dry_beads=dry_beads, pod_r=pod_r, pod_h=pod_h, film_r=film_r,
                bevel=bevel)


def _img(name, w, h, rgb):
    """float image from an (h, w, 3) array, packed so a --save .blend keeps it."""
    im = bpy.data.images.new(name, w, h, alpha=False, float_buffer=True)
    im.colorspace_settings.name = "Non-Color"            # BEFORE the pixels: changing it regenerates the buffer
    px = np.ones((h, w, 4), np.float32); px[..., :3] = rgb
    im.pixels.foreach_set(px.ravel())
    im.update()
    try:
        im.pack()
    except Exception:
        pass
    return im


def bake_masks(lay, name):
    """Top mask (planar x, y in [-R, R]) and side mask (u = theta, v = z over the podium height).
    R = wet (0..1), G = fresh water on the surface (mirror), B = dried water-spot residue (dry areas)."""
    R, H = lay["pod_r"], lay["pod_h"]
    # ---- top
    xs = (np.arange(TOP_N) + 0.5) / TOP_N * 2 * R - R
    X, Y = np.meshgrid(xs, xs)
    rr = np.hypot(X, Y); th = np.arctan2(Y, X)
    edge_tab = np.array([lay["edge"](t) for t in np.linspace(-math.pi, math.pi, 1441)])
    e = np.interp(th, np.linspace(-math.pi, math.pi, 1441), edge_tab)
    wet = np.clip((e - rr) / 0.0005 + 0.5, 0, 1)                            # 0.5 mm soft contact line
    # water spills over the bevel at the spill points: wet the lip there
    lip = np.zeros_like(rr)
    for sp in lay["spills"]:
        d = np.angle(np.exp(1j * (th - sp["theta"])))
        lip = np.maximum(lip, np.exp(-(d * R / (sp["width"] * 0.9)) ** 2))
    wet = np.maximum(wet, lip * (rr > lay["film_r"] - 0.0008))
    rng = np.random.default_rng(7)
    spots = np.zeros_like(rr)                                               # faint dried rings on the dry margin
    for _ in range(90):
        a = rng.uniform(-math.pi, math.pi); r0 = rng.uniform(0.05, R)
        cx, cy, s = r0 * math.cos(a), r0 * math.sin(a), rng.uniform(0.0006, 0.0018)
        d = np.hypot(X - cx, Y - cy)
        spots = np.maximum(spots, np.exp(-((d - s) / 0.00018) ** 2) * 0.8 + np.exp(-(d / s) ** 2) * 0.2)
    spots *= (1 - wet)
    top = np.stack([wet, wet, spots], -1)
    # ---- side (v = 0 bottom .. 1 top)
    us = (np.arange(SIDE_W) + 0.5) / SIDE_W * 2 * math.pi - math.pi
    zs = (np.arange(SIDE_H) + 0.5) / SIDE_H * H
    TH, Z = np.meshgrid(us, zs)
    D = H - Z                                                               # depth below the top edge
    swet = np.zeros_like(TH); fresh = np.zeros_like(TH)
    for sp in lay["spills"]:
        L = sp["length"]
        c = sp["theta"] + (sp["wander"] * np.sin(D / max(L, 1e-3) * 2.4)) / R
        d = np.angle(np.exp(1j * (TH - c))) * R                              # arc distance (m)
        hw = sp["width"] * 0.5 * (1.0 - 0.45 * np.clip(D / L, 0, 1))         # narrows as it runs down
        if sp["drop"]:
            hw = np.maximum(hw, sp["drop"] * 0.9 * np.exp(-((D - L) / (sp["drop"] * 1.1)) ** 2))
        prof = np.clip(1 - (d / np.maximum(hw, 1e-5)) ** 2, 0, 1) ** 0.5
        along = np.clip((L - D) / 0.0012 + 0.5, 0, 1)                        # rounded end of the run
        run = prof * along
        swet = np.maximum(swet, run)
        fresh = np.maximum(fresh, run * (0.65 + 0.35 * np.exp(-D / 0.012)))
        # older dried run below a few spills (residue only, no water)
    lipband = np.clip(1 - D / 0.0016, 0, 1) * 0.55                          # damp lip all round (splash)
    swet = np.maximum(swet, lipband * (0.6 + 0.4 * np.sin(TH * 9.0 + 1.3) ** 2))
    side = np.stack([swet, fresh, np.zeros_like(swet)], -1)
    return _img(name + "_TopMask", TOP_N, TOP_N, top), _img(name + "_SideMask", SIDE_W, SIDE_H, side)


# ---------------------------------------------------------------- node helpers
def _m(N, L, op, a, b=None, clamp=False):
    n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
    for i, v in enumerate((a, b)):
        if v is None:
            continue
        if isinstance(v, (int, float)):
            n.inputs[i].default_value = v
        else:
            L(v, n.inputs[i])
    return n.outputs[0]


def _mr(N, L, v, a, b, c=0.0, d=1.0, smooth=True):
    n = N.new("ShaderNodeMapRange")
    if smooth:
        n.interpolation_type = "SMOOTHSTEP"
    n.inputs["From Min"].default_value = a; n.inputs["From Max"].default_value = b
    n.inputs["To Min"].default_value = c; n.inputs["To Max"].default_value = d
    L(v, n.inputs["Value"])
    return n.outputs["Result"]


def _mixc(N, L, fac, a, b):
    n = N.new("ShaderNodeMix"); n.data_type = "RGBA"
    if isinstance(fac, (int, float)):
        n.inputs["Factor"].default_value = fac
    else:
        L(fac, n.inputs["Factor"])
    ins = {sk.identifier: sk for sk in n.inputs}
    for sock, v in ((ins["A_Color"], a), (ins["B_Color"], b)):
        if isinstance(v, tuple):
            sock.default_value = (*v[:3], 1)
        else:
            L(v, sock)
    return {sk.identifier: sk for sk in n.outputs}["Result_Color"]


# ---------------------------------------------------------------- 2. stone
def mat_polished_stone(name, lay, top_img, side_img, sss=0.10, boxes=None, contact=(0.0207, 0.0315, 0.80)):
    """contact = (r0, r1, k): occlusion of the stone round a can standing at the podium centre: the ring
    under the can's tapered base (r < r0 + ~6 mm) sees almost none of the overhead softboxes. Gain node
    'ContactAO' (1 = can standing, 0 = no can / airborne): shot 10 keys it with the can height."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = N["Principled BSDF"]
    R, H = lay["pod_r"], lay["pod_h"]
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    nsep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Normal"], nsep.inputs[0])
    X, Y, Z = sep.outputs[0], sep.outputs[1], sep.outputs[2]

    # ---- marble body: warped fBm -> cloudy ground + vein iso-lines (soft, low contrast)
    warp = N.new("ShaderNodeTexNoise"); warp.inputs["Scale"].default_value = 9.0
    warp.inputs["Detail"].default_value = 4.0; L(tc.outputs["Object"], warp.inputs["Vector"])
    wv = N.new("ShaderNodeVectorMath"); wv.operation = "MULTIPLY_ADD"
    L(warp.outputs["Color"], wv.inputs[0]); wv.inputs[1].default_value = (0.022, 0.022, 0.022)
    L(tc.outputs["Object"], wv.inputs[2])
    sk = N.new("ShaderNodeMapping"); sk.inputs["Rotation"].default_value = (0.5, 0.3, 0.9)   # veins run on a diagonal
    sk.inputs["Scale"].default_value = (1.0, 2.6, 1.0); L(wv.outputs[0], sk.inputs["Vector"])
    vn = N.new("ShaderNodeTexNoise"); vn.inputs["Scale"].default_value = 11.0
    vn.inputs["Detail"].default_value = 7.0; vn.inputs["Roughness"].default_value = 0.58
    L(sk.outputs["Vector"], vn.inputs["Vector"])
    dv = _m(N, L, "ABSOLUTE", _m(N, L, "SUBTRACT", vn.outputs["Fac"], 0.5))
    vein_a = _mr(N, L, dv, 0.0, 0.016, 1.0, 0.0)                            # thin primary veins
    halo = _m(N, L, "MULTIPLY", _mr(N, L, dv, 0.0, 0.07, 1.0, 0.0), 0.30)  # soft bleed round each vein
    vein_b = _mr(N, L, dv, 0.035, 0.065, 0.0, 1.0)                          # faint parallel ghost veins
    vein_b = _m(N, L, "MULTIPLY", _m(N, L, "SUBTRACT", 1.0, vein_b), 0.22)
    gate = N.new("ShaderNodeTexNoise"); gate.inputs["Scale"].default_value = 4.0   # veins fade in / out
    L(tc.outputs["Object"], gate.inputs["Vector"])
    gate_f = _mr(N, L, gate.outputs["Fac"], 0.38, 0.62, 0.15, 1.0)
    vein = _m(N, L, "MULTIPLY", _m(N, L, "MAXIMUM", _m(N, L, "MAXIMUM", vein_a, vein_b), halo), gate_f)
    vein = _m(N, L, "MULTIPLY", vein, 0.78)
    cloud = N.new("ShaderNodeTexNoise"); cloud.inputs["Scale"].default_value = 5.0
    cloud.inputs["Detail"].default_value = 3.0; L(wv.outputs[0], cloud.inputs["Vector"])
    cl = _mr(N, L, cloud.outputs["Fac"], 0.3, 0.7, 0.93, 1.05)
    # mm calcite grain: Voronoi cells, each a hair lighter / darker
    gr = N.new("ShaderNodeTexVoronoi"); gr.inputs["Scale"].default_value = 520.0
    L(tc.outputs["Object"], gr.inputs["Vector"])
    gcol = N.new("ShaderNodeSeparateColor"); L(gr.outputs["Color"], gcol.inputs[0])
    grain = _mr(N, L, gcol.outputs[0], 0.0, 1.0, 0.965, 1.035, smooth=False)
    base = N.new("ShaderNodeCombineColor"); base.inputs[0].default_value = STONE[0]
    base.inputs[1].default_value = STONE[1]; base.inputs[2].default_value = STONE[2]
    bscale = _m(N, L, "MULTIPLY", cl, grain)
    bcol = N.new("ShaderNodeVectorMath"); bcol.operation = "SCALE"
    L(base.outputs[0], bcol.inputs[0]); L(bscale, bcol.inputs["Scale"])
    honey = _mr(N, L, gate.outputs["Fac"], 0.45, 0.6, 0.0, 1.0)              # vein colour drifts grey <-> honey
    vcol = _mixc(N, L, honey, VEIN_GREY, VEIN_HONEY)
    col = _mixc(N, L, vein, bcol.outputs[0], vcol)

    # ---- wet masks: top map on the top / upper bevel, side map on the wall
    def img_node(im):
        n = N.new("ShaderNodeTexImage"); n.image = im; n.interpolation = "Linear"; n.extension = "EXTEND"
        return n
    tu = N.new("ShaderNodeCombineXYZ")
    L(_m(N, L, "ADD", _m(N, L, "DIVIDE", X, 2 * R), 0.5), tu.inputs[0])
    L(_m(N, L, "ADD", _m(N, L, "DIVIDE", Y, 2 * R), 0.5), tu.inputs[1])
    ti = img_node(top_img); L(tu.outputs[0], ti.inputs["Vector"])
    su = N.new("ShaderNodeCombineXYZ")
    ang = _m(N, L, "ARCTAN2", Y, X)
    L(_m(N, L, "ADD", _m(N, L, "DIVIDE", ang, 2 * math.pi), 0.5), su.inputs[0])
    L(_m(N, L, "ADD", _m(N, L, "DIVIDE", Z, H), 0.5), su.inputs[1])
    si = img_node(side_img); si.extension = "REPEAT"; L(su.outputs[0], si.inputs["Vector"])
    topw = _mr(N, L, nsep.outputs[2], 0.35, 0.8)
    mixm = _mixc(N, L, topw, si.outputs["Color"], ti.outputs["Color"])
    ms = N.new("ShaderNodeSeparateColor"); L(mixm, ms.inputs[0])
    W, FR, SP = ms.outputs[0], ms.outputs[1], ms.outputs[2]
    under = _m(N, L, "MULTIPLY", W, _mr(N, L, nsep.outputs[2], 0.9, 0.99))  # under the puddle (flat top only)

    # wet stone: darker, a bit richer (water fills the micro-pores)
    wetc = N.new("ShaderNodeHueSaturation"); wetc.inputs["Saturation"].default_value = 1.12
    wetc.inputs["Value"].default_value = 0.87; L(col, wetc.inputs["Color"])
    # polished (sealed) stone barely darkens where water only runs over it: the side runs read mostly through
    # their mirror skin, not as dark stripes (at 480 px dark runs read as panel seams / facets)
    colw = _mixc(N, L, _m(N, L, "MULTIPLY", W, _m(N, L, "ADD", 0.3, _m(N, L, "MULTIPLY", topw, 0.7))), col,
                 wetc.outputs["Color"])
    colw = _mixc(N, L, _m(N, L, "MULTIPLY", under, 0.18), colw, (0.0, 0.0, 0.0))  # under standing water: deeper tone
    if contact:
        r0, r1, k = contact
        rad = _m(N, L, "SQRT", _m(N, L, "ADD", _m(N, L, "MULTIPLY", X, X), _m(N, L, "MULTIPLY", Y, Y)))
        occ = _mr(N, L, rad, r0 + 0.0008, r1, k, 0.0)                     # k at the stand ring -> 0 at r1
        cv = N.new("ShaderNodeValue"); cv.name = cv.label = "ContactAO"; cv.outputs[0].default_value = 1.0
        occ = _m(N, L, "MULTIPLY", _m(N, L, "MULTIPLY", occ, cv.outputs[0]), topw)
        colw = _mixc(N, L, occ, colw, (0.0, 0.0, 0.0))
    L(colw, b.inputs["Base Color"])

    # roughness: honed base under the coat; dry coat satin with faint smudges + spot residue; wet = mirror
    smud = N.new("ShaderNodeTexNoise"); smud.inputs["Scale"].default_value = 30.0
    smud.inputs["Detail"].default_value = 2.0; L(tc.outputs["Object"], smud.inputs["Vector"])
    dry_r = _mr(N, L, smud.outputs["Fac"], 0.35, 0.7, 0.028, 0.075)
    dry_r = _m(N, L, "ADD", dry_r, _m(N, L, "MULTIPLY", SP, 0.10))
    coat_r = _m(N, L, "ADD", _m(N, L, "MULTIPLY", dry_r, _m(N, L, "SUBTRACT", 1.0, FR, clamp=True)),
                _m(N, L, "MULTIPLY", FR, 0.004))
    L(coat_r, b.inputs["Coat Roughness"])
    L(_mr(N, L, gcol.outputs[1], 0.0, 1.0, 0.20, 0.30, smooth=False), b.inputs["Roughness"])
    coat_w = _m(N, L, "SUBTRACT", 1.0, _m(N, L, "MULTIPLY", under, 0.88), clamp=True)
    L(coat_w, b.inputs["Coat Weight"])
    b.inputs["Coat IOR"].default_value = 1.5
    b.inputs["Coat Tint"].default_value = (1.0, 0.985, 0.965, 1)            # faint warm depth in the polish
    b.inputs["Specular IOR Level"].default_value = 0.5
    if sss > 0:
        b.inputs["Subsurface Weight"].default_value = sss
        b.inputs["Subsurface Radius"].default_value = (1.0, 0.72, 0.5)
        b.inputs["Subsurface Scale"].default_value = 0.004
    # micro relief of the polish (grain boundaries), coat stays flat = depth under a clear skin
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.05
    bp.inputs["Distance"].default_value = 0.00005; L(gr.outputs["Distance"], bp.inputs["Height"])
    L(bp.outputs["Normal"], b.inputs["Normal"])

    out = b.outputs[0]
    if boxes:                                   # analytic softbox strip reflections in the polish
        geo = N.new("ShaderNodeNewGeometry")
        fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.5
        k = N.new("ShaderNodeMath"); k.operation = "MULTIPLY"
        L(fr.outputs[0], k.inputs[0]); L(coat_w, k.inputs[1])
        for bx in boxes:
            bx = dict(bx)
            if bx.pop("kind", "window") == "strip":
                out = _strip_reflection(N, L, geo, k, out, **bx)
            else:
                out = _window_reflection(N, L, geo, k, out, **bx)
        m.cycles.emission_sampling = "NONE"
    L(out, N["Material Output"].inputs["Surface"])
    return m


def _strip_reflection(N, L, geo, fresnel, shader, direction, width=0.30, radiance=1.5, color=(1.0, 0.95, 0.9),
                      vfade=(-0.17, -0.055, 0.15)):
    """Reflection of a tall gradient strip-softbox in the polish, evaluated analytically (noise-free at 8 spp).
    Unlike the flat window of print_lens there is no plateau and no hard edge: the horizontal profile is a
    Gaussian of the tangent offset (a diffused strip whose falloff is soft all the way), and the box has a
    feathered lower edge: radiance fades with the reflected ray's elevation over vfade = (z_lo, z_hi, floor).
    The shot 10-13 cameras sit 4-9 deg above the podium wall, so the reflected rays leaving the wall descend
    at tan -0.07 (top of the wall) .. -0.16 (foot): the strip reads brighter at the top of the column and
    fades toward its foot, as a real gradient softbox does in a polished cylinder."""
    from mathutils import Vector
    d = Vector(direction).normalized()
    u = d.cross(Vector((0, 0, 1))).normalized()
    ng = N.new("ShaderNodeVectorMath"); ng.operation = "SCALE"; ng.inputs["Scale"].default_value = -1.0
    L(geo.outputs["Incoming"], ng.inputs[0])
    rv = N.new("ShaderNodeVectorMath"); rv.operation = "REFLECT"
    L(ng.outputs[0], rv.inputs[0]); L(geo.outputs["Normal"], rv.inputs[1])

    def dot(vec):
        n = N.new("ShaderNodeVectorMath"); n.operation = "DOT_PRODUCT"; n.inputs[1].default_value = tuple(vec)
        L(rv.outputs[0], n.inputs[0]); return n.outputs["Value"]
    rd = dot(d)
    t = _m(N, L, "DIVIDE", dot(u), _m(N, L, "MAXIMUM", rd, 1e-3))
    q = _m(N, L, "DIVIDE", t, width)
    prof = _m(N, L, "EXPONENT", _m(N, L, "MULTIPLY", _m(N, L, "MULTIPLY", q, q), -1.0))
    front = _mr(N, L, rd, 0.02, 0.15)
    rz = N.new("ShaderNodeSeparateXYZ"); L(rv.outputs[0], rz.inputs[0])
    grad = _mr(N, L, rz.outputs[2], vfade[0], vfade[1], vfade[2], 1.0)
    w = _m(N, L, "MULTIPLY", _m(N, L, "MULTIPLY", _m(N, L, "MULTIPLY", prof, front), grad), fresnel.outputs[0]
           if hasattr(fresnel, "outputs") else fresnel)
    em_s = _m(N, L, "MULTIPLY", w, radiance)
    em_s.node.name = em_s.node.label = "StripRadiance"
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    L(em_s, em.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); L(shader, ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    return ad.outputs[0]


# ---------------------------------------------------------------- 3. water surface
def mat_wet_film(name, rough=0.0, contact=(0.0207, 0.0030, 0.60), near=(0.026, 0.050, 0.55, 0.22), sky=None):
    """Puddle surface: Fresnel(1.333) mirror skin, the rest passes straight to the stone; backfaces clear.

    contact = (r_ring, band, k): contact darkening of the mirror where the can stands. Within ~band of the
    can's stand ring the water reflects the underside of the can's domed base and the shadowed gap under it,
    not the bright set: the mirror term is scaled by (1 - k * ContactAO) there -> a dark contact line in the
    reflection that reads at grazing angles (where Fresnel hides the stone's own contact occlusion).
    Value node 'ContactAO' (1 = can standing, 0 = airborne / no can) is keyed by shot 10 with the can height.
    near = (r0, r1, boost_in, boost_out): the mirror term is lifted toward 1 by boost_in inside r0, easing to
    boost_out from r1 on. Honest note: a look choice, not optics: the thin film's grazing Fresnel (~0.6) over
    pale stone gave a washed-out, low-contrast contact reflection; the lift brings back a crisp reflection of
    the can base (strongest right under the can) while the top stays pale stone, not a dark mirror. Attribute 'spec_gain' (shape_film) tones down
    and breaks up the highlight on the rounded puddle edge.
    sky = (z_c, z_w, radiance, color): analytic reflection of a high soft overhead panel behind the set,
    a Gaussian band in the reflected ray's elevation (rv.z ~ z_c +- z_w) fading toward the camera side.
    The flat puddle (rv.z 0.08-0.15 from the 4-9 deg cameras of shots 10-13) never sees it; only water
    slopes tilted ~10-20 deg toward the camera do: the faces of the ripple crests. Evaluated from the
    reflected view vector -> noise-free at 8 spp (no white blotches), soft (no neon line)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ"); L(tc.outputs["Object"], sep.inputs[0])
    X, Y = sep.outputs[0], sep.outputs[1]
    rad = _m(N, L, "SQRT", _m(N, L, "ADD", _m(N, L, "MULTIPLY", X, X), _m(N, L, "MULTIPLY", Y, Y)))
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.333
    fac = fr.outputs[0]
    if near:
        nb = _mr(N, L, rad, near[0], near[1], near[2], near[3])
        fac = _m(N, L, "ADD", fac, _m(N, L, "MULTIPLY", _m(N, L, "SUBTRACT", 1.0, fac), nb), clamp=True)
    gain = None
    if contact:
        r0, band, k = contact
        cv = N.new("ShaderNodeValue"); cv.name = cv.label = "ContactAO"; cv.outputs[0].default_value = 1.0
        bd = _mr(N, L, rad, r0 + band * 0.45, r0 + band, 1.0, 0.0)
        gain = _m(N, L, "SUBTRACT", 1.0, _m(N, L, "MULTIPLY", _m(N, L, "MULTIPLY", bd, cv.outputs[0]), k))
    at = N.new("ShaderNodeAttribute"); at.attribute_name = "spec_gain"; at.attribute_type = "GEOMETRY"
    # attribute missing (other meshes using this material, e.g. the contact meniscus) reads 0 -> treat as 1
    sg = _m(N, L, "ADD", at.outputs["Fac"], _m(N, L, "LESS_THAN", at.outputs["Fac"], 1e-4))
    gain = sg if gain is None else _m(N, L, "MULTIPLY", gain, sg)
    tr = N.new("ShaderNodeBsdfTransparent")
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = rough
    try:
        gl.distribution = "SHARP"
    except Exception:
        pass
    gc = N.new("ShaderNodeCombineColor"); [L(gain, gc.inputs[i]) for i in range(3)]
    L(gc.outputs[0], gl.inputs["Color"])
    mx = N.new("ShaderNodeMixShader"); L(fac, mx.inputs[0]); L(tr.outputs[0], mx.inputs[1])
    L(gl.outputs[0], mx.inputs[2])
    geo = N.new("ShaderNodeNewGeometry")
    bf = N.new("ShaderNodeMixShader"); L(geo.outputs["Backfacing"], bf.inputs[0])
    tr2 = N.new("ShaderNodeBsdfTransparent")
    L(mx.outputs[0], bf.inputs[1]); L(tr2.outputs[0], bf.inputs[2])
    surf = bf.outputs[0]
    if sky:
        zc, zw, rad_, col = sky
        geo2 = N.new("ShaderNodeNewGeometry")
        ng = N.new("ShaderNodeVectorMath"); ng.operation = "SCALE"; ng.inputs["Scale"].default_value = -1.0
        L(geo2.outputs["Incoming"], ng.inputs[0])
        rv = N.new("ShaderNodeVectorMath"); rv.operation = "REFLECT"
        L(ng.outputs[0], rv.inputs[0]); L(geo2.outputs["Normal"], rv.inputs[1])
        rs = N.new("ShaderNodeSeparateXYZ"); L(rv.outputs[0], rs.inputs[0])
        qz = _m(N, L, "DIVIDE", _m(N, L, "SUBTRACT", rs.outputs[2], zc), zw)
        band = _m(N, L, "EXPONENT", _m(N, L, "MULTIPLY", _m(N, L, "MULTIPLY", qz, qz), -1.0))
        back = _mr(N, L, rs.outputs[1], -0.3, 0.6)                          # panel hangs behind the set (+Y)
        k_ = _m(N, L, "MULTIPLY", _m(N, L, "MULTIPLY", band, back), fr.outputs[0])
        k_ = _m(N, L, "MULTIPLY", _m(N, L, "MULTIPLY", k_, sg), rad_)
        k_ = _m(N, L, "MULTIPLY", k_, _m(N, L, "SUBTRACT", 1.0, geo2.outputs["Backfacing"]))
        k_.node.name = k_.node.label = "SkyRadiance"
        em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*col, 1); L(k_, em.inputs["Strength"])
        ad = N.new("ShaderNodeAddShader"); L(surf, ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
        surf = ad.outputs[0]
        m.cycles.emission_sampling = "NONE"
    L(surf, N["Material Output"].inputs["Surface"])
    return m


# ---------------------------------------------------------------- 4. puddle shape
def shape_film(film_obj, lay, film_t, meniscus_w=0.0010, seed=31):
    """Pull the polar film disc to the puddle outline and round its edge down to the stone
    (local z 0 = top of the puddle, -film_t = stone level).

    Real puddle edges on polished stone are not one even rim: where the contact line is pinned the edge is
    a steep little wall (catches a bright line), where it has crept the water feathers out thin (no line).
    The edge profile therefore varies along theta: width 0.6-2.6 x meniscus_w and a blend between a quarter
    round (steep) and a feathered taper. The radial rings are packed toward the edge (enough vertices for a
    ~1 mm meniscus). 'spec_gain' (point attribute, read by mat_wet_film) = 1 inside, 0.45-0.9 on the edge."""
    rnd = random.Random(seed)
    me = film_obj.data
    n = len(me.vertices)
    co = np.empty(n * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype(np.float64)
    r = np.hypot(co[:, 0], co[:, 1]); th = np.arctan2(co[:, 1], co[:, 0])
    tab_t = np.linspace(-math.pi, math.pi, 1441)
    tab_e = np.array([lay["edge"](t) for t in tab_t])
    e = np.interp(th, tab_t, tab_e)

    def noise(k):
        v = sum(rnd.uniform(0.5, 1.0) / f * np.sin(f * th + rnd.uniform(0, 2 * math.pi)) for f in (3, 5, 8, 13, 21)[:k])
        v = (v - v.min()) / max(v.max() - v.min(), 1e-6)
        return v
    steep = np.clip((noise(5) - 0.35) / 0.3, 0, 1)                         # 1 = pinned steep edge, 0 = feathered
    tone = noise(5)
    w = meniscus_w * (0.6 + 2.0 * (1 - steep))
    x = np.clip(r / lay["film_r"], 0, 1)
    x = 1.0 - (1.0 - x) ** 1.6                                              # pack rings toward the edge
    rn = x * e
    s = np.clip((e - rn) / w, 0, 1)
    co[:, 0] = rn * np.cos(th); co[:, 1] = rn * np.sin(th)
    quarter = 1.0 - np.sqrt(np.clip(1.0 - (1.0 - s) ** 2, 0, 1))
    taper = (1.0 - s) ** 2
    co[:, 2] = -film_t * (steep * quarter + (1 - steep) * taper)
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    edge = np.clip(1.0 - s, 0, 1) ** 0.5
    g = 1.0 - edge * (1.0 - (0.45 + 0.45 * tone))
    at = me.attributes.get("spec_gain") or me.attributes.new("spec_gain", "FLOAT", "POINT")
    at.data.foreach_set("value", g.astype(np.float32))
    me.update()


# ---------------------------------------------------------------- 5. beads
def _cap(verts, faces, c, nrm, r, flat=0.55, sag=1.25, segs=10, rings=4):
    """Spherical cap bead at c on a surface with normal nrm (sagged toward -Z)."""
    nrm = Vector(nrm).normalized()
    t1 = Vector((0, 0, 1)).cross(nrm)
    if t1.length < 1e-4:
        t1 = Vector((1, 0, 0))
    t1.normalize(); t2 = nrm.cross(t1).normalized()
    base = len(verts)
    verts.append(tuple(Vector(c) + nrm * r * flat))
    for i in range(1, rings + 1):
        a = (math.pi / 2) * i / rings
        for j in range(segs):
            p = 2 * math.pi * j / segs
            u, v = math.cos(p) * math.sin(a), math.sin(p) * math.sin(a)
            h = math.cos(a)
            off = t1 * (u * r) + t2 * (v * r) + nrm * (h * r * flat - r * 0.12)
            dz = off.dot(Vector((0, 0, 1)))
            if dz < 0:
                off = off + Vector((0, 0, dz * (sag - 1)))
            verts.append(tuple(Vector(c) + off))
    for j in range(segs):
        faces.append((base, base + 1 + j, base + 1 + (j + 1) % segs))
    for i in range(rings - 1):
        a0 = base + 1 + i * segs; a1 = a0 + segs
        for j in range(segs):
            j1 = (j + 1) % segs
            faces.append((a0 + j, a1 + j, a1 + j1, a0 + j1))


def add_beads(ctx, pod, lay, name, mat=None, seed=5):
    """Beads at the edge: pooled on the bevel lip at each spill, sparse along the rest of the lip, small
    satellites on the dry margin, a hanging drop at the end of each side run. One mesh, parented to pod."""
    rnd = random.Random(seed)
    R, H, bev = lay["pod_r"], lay["pod_h"], lay["bevel"]
    verts, faces = [], []
    ztop = H / 2                                                            # podium object space (origin mid-height)

    def lip(th, alpha, r):
        cx = R - bev + bev * math.cos(alpha); cz = ztop - bev + bev * math.sin(alpha)
        nrm = (math.cos(alpha) * math.cos(th), math.cos(alpha) * math.sin(th), math.sin(alpha))
        _cap(verts, faces, (cx * math.cos(th), cx * math.sin(th), cz), nrm, r)

    for sp in lay["spills"]:
        for k in range(rnd.randint(2, 4)):
            th = sp["theta"] + rnd.uniform(-1, 1) * sp["width"] * 0.8 / R
            lip(th, math.radians(rnd.uniform(15, 70)), rnd.uniform(0.0005, 0.0010))   # small: no white blobs
        if sp["drop"]:
            th = sp["theta"] + sp["wander"] * math.sin(2.4) / R
            z = ztop - sp["length"]
            _cap(verts, faces, (R * math.cos(th), R * math.sin(th), z),
                 (math.cos(th), math.sin(th), 0.0), sp["drop"], flat=0.62, sag=1.45, segs=14, rings=6)
    for i in range(46):                                                     # sparse beading along the whole lip
        th = rnd.uniform(-math.pi, math.pi)
        lip(th, math.radians(rnd.uniform(10, 80)), rnd.uniform(0.0003, 0.0007))
    for x, y, r in lay["dry_beads"]:
        _cap(verts, faces, (x, y, ztop), (0, 0, 1), r, flat=0.5, sag=1.0, segs=8, rings=3)
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update(); me.shade_smooth()
    o = bpy.data.objects.new(name, me); ctx.sc.collection.objects.link(o)
    o.parent = pod; o.matrix_parent_inverse.identity()
    lib.link(o, mat or mat_bead(name + "_MAT"))
    o.visible_shadow = False
    return o


def mat_bead(name):
    """Continuity with shot 2: print_lens water lens + analytic softbox glint (reads at 8 spp)."""
    return mat_water_bead(name, rim_amt=0.55,
                          window=dict(direction=(-0.25, -0.35, 1.0), half=(0.55, 0.40), soft=0.5, radiance=55.0))


# ---------------------------------------------------------------- 6. contact meniscus
def add_meniscus(ctx, z, r_can, mat, name="FX_ContactMeniscus", tube=0.0011):
    """Water fillet hugging the can's base where it stands in the puddle (torus, half sunk in the film)."""
    bpy.ops.mesh.primitive_torus_add(major_radius=r_can + tube * 0.35, minor_radius=tube,
                                     major_segments=96, minor_segments=10, location=(0, 0, z))
    o = bpy.context.active_object; o.name = name; o.data.shade_smooth()
    o.scale = (1, 1, 0.75)
    lib.link(o, mat); o.visible_shadow = False
    return o
