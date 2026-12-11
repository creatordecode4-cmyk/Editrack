"""Big-wave drink liquid toolkit (shot 9 fix item 18; reusable by any shot with a shape-key liquid body).

1. carry_point_data(): per-vertex, per-frame data (foam, wake, surface coordinate ...) for a mesh that is
   animated as a shape-key flipbook (shots.s08.animated_mesh). Shape keys only move positions, so the data
   rides on a face-less helper mesh whose shape-key POSITIONS are the data vectors (same frames, same
   linear interpolation -> no popping, sub-frame exact). A geometry-nodes modifier on the target samples
   the helper by index and stores it as a point attribute the shader reads.

2. mat_drink_wave(): a real viscous orange drink seen at metre scale instead of a clear glass body:
   - dense: transmission + volume absorption (thin lip / spray glow amber, the thick body deep orange)
     + a light volume scatter (the drink's turbidity: the subsurface glow) that also stops the empty
     world refracting through the 1 m body as streaks;
   - small-scale surface detail in the bump: capillary chop + "draw lines" parallel to the crest,
     anchored to the liquid's own surface coordinates (x along the crest, s along the profile, time as
     a third axis) so it flows with the wave instead of swimming in world space;
   - foam / aeration from the carried data: lacy membrane foam (two Voronoi scales + clumping noise,
     slowly evolving) over a milky aerated layer (less transmission, paler, rougher);
   - cost control: deep transmission bounces / glossy bounces / shadow rays get a plain clone;
   - optional aerial haze by camera-ray length (the far sea melts into the taupe sky).

3. shard_drops(): ballistic drops like shots.s08.ballistic_drops, plus a per-drop flatness and roll, so
   the crest can shed torn SHEET FRAGMENTS / ligaments (flattened, stretched along the velocity) as well
   as round droplets.

4. mat_drop(): clear, lightly tinted drink drops (colour from path length through an amber absorbing
   volume, glowing core, Fresnel rim) instead of dense emissive discs; mat_film(): the drink wrapping a
   solid up to a broken, foamy water line (the surfing can's lower third).

All fake-glow materials have emission light sampling off (they are looks, not lights).
"""
import math

import bpy
import numpy as np

import lib


# ---------------------------------------------------------------- carried per-vertex data
def carry_point_data(target, name, frames, fn, attr="fx"):
    """fn(frame) -> (N, 3) float array, N = len(target.data.vertices). Stored on target as point
    attribute `attr` (FLOAT_VECTOR), linearly interpolated between the sample frames."""
    n = len(target.data.vertices)
    D0 = np.asarray(fn(frames[0]), np.float32).reshape(n, 3)
    me = bpy.data.meshes.new(name)
    me.vertices.add(n)
    me.vertices.foreach_set("co", D0.ravel())
    o = bpy.data.objects.new(name, me)
    bpy.context.scene.collection.objects.link(o)
    o.hide_viewport = False
    o.visible_camera = o.visible_shadow = o.visible_diffuse = o.visible_glossy = False
    o.visible_transmission = o.visible_volume_scatter = False
    o.shape_key_add(name="Basis", from_mix=False)
    keys = []
    for f in frames:
        kb = o.shape_key_add(name=f"F{f:07.1f}", from_mix=False)
        kb.data.foreach_set("co", np.asarray(fn(f), np.float32).ravel())
        kb.slider_min = 0.0; kb.slider_max = 1.0
        keys.append(kb)
    for i, kb in enumerate(keys):
        pts = []
        if i > 0:
            pts.append((frames[i - 1], 0.0))
        pts.append((frames[i], 1.0))
        if i < len(keys) - 1:
            pts.append((frames[i + 1], 0.0))
        for f, v in pts:
            kb.value = v; kb.keyframe_insert("value", frame=f)
    for fc in lib._fcurves(me.shape_keys.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.extrapolation = "CONSTANT"
    # basis = zeros so the relative keys add exactly the data
    me.shape_keys.key_blocks["Basis"].data.foreach_set("co", np.zeros(3 * n, np.float32))
    me.vertices.foreach_set("co", np.zeros(3 * n, np.float32))   # relative keys on a zero basis: value == data

    ng = bpy.data.node_groups.new(name + "_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links.new
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")
    oi = N.new("GeometryNodeObjectInfo"); oi.inputs["Object"].default_value = o
    oi.transform_space = "ORIGINAL"
    pos = N.new("GeometryNodeInputPosition")
    idx = N.new("GeometryNodeInputIndex")
    si = N.new("GeometryNodeSampleIndex"); si.data_type = "FLOAT_VECTOR"; si.domain = "POINT"
    L(oi.outputs["Geometry"], si.inputs["Geometry"]); L(pos.outputs[0], si.inputs["Value"])
    L(idx.outputs[0], si.inputs["Index"])
    st = N.new("GeometryNodeStoreNamedAttribute"); st.data_type = "FLOAT_VECTOR"; st.domain = "POINT"
    st.inputs["Name"].default_value = attr
    L(gi.outputs[0], st.inputs["Geometry"]); L(si.outputs[0], st.inputs["Value"])
    L(st.outputs[0], go.inputs[0])
    md = target.modifiers.new(name, "NODES"); md.node_group = ng
    return o


# ---------------------------------------------------------------- material
def _time_value(nt, frame0, frame1, rate):
    """Value node = (frame - frame0) * rate, keyed linear (shaders have no time input)."""
    v = nt.nodes.new("ShaderNodeValue")
    for f in (frame0, frame1):
        v.outputs[0].default_value = (f - frame0) * rate
        v.outputs[0].keyframe_insert("default_value", frame=f)
    for fc in lib._fcurves(nt.animation_data.action):
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
        fc.extrapolation = "LINEAR"
    return v.outputs[0]


def mat_drink_wave(name, frames=(990, 1200), attr="fx",
                   tint=(1.0, 0.85, 0.60), pale=(1.0, 0.70, 0.38), foam_col=(1.0, 0.88, 0.72),
                   absorb=(1.0, 0.66, 0.10), absorb_density=8.0, scatter=(1.0, 0.76, 0.18), scatter_density=1.0,
                   emit=(1.0, 0.55, 0.10), emit_strength=0.05, emit_keys=None, bump=1.0,
                   haze=((0.30, 0.19, 0.145), 3.0, 11.0), rough=0.03, bump_strength=0.45, bump_dist=0.003,
                   lace=False, micro=0.0, micro_scale=260.0):
    """attr: point attribute (foam coverage, aeration, s). Object position x = coordinate along the crest.
    emit_keys: optional [(frame, strength)] for the inner-glow emission (linear).

    Look: a clear-but-dense orange drink. Transmission + volume absorption give the thickness-dependent
    colour (thin lip / spray glow pale amber, thick body deep saturated orange), a light volume SCATTER
    (the drink's turbidity) is the subsurface glow and stops the empty world refracting through the 1 m
    body as streaks. Aerated areas trade transmission for a milky, paler, rougher diffuse-scatter
    surface; foam on top is lacy membrane foam. Cost control: only camera / first-glossy / first-
    transmission hits evaluate the textured surface; deeper bounces and shadow rays get a plain clone
    (Cycles skips the unused branch of a Mix Shader)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    # the inner glow is a look, not a light: keep the 100k-face wave out of the light tree (-3 s/frame)
    m.cycles.emission_sampling = "NONE"
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N):
        N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")

    def math_(op, a, b=None, clamp=False):
        n = N.new("ShaderNodeMath"); n.operation = op; n.use_clamp = clamp
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def maprange(v, a, b, c=0.0, d=1.0, smooth=True):
        n = N.new("ShaderNodeMapRange"); n.clamp = True
        if smooth:
            n.interpolation_type = "SMOOTHSTEP"
        L(v, n.inputs["Value"])
        for k, val in (("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            if isinstance(val, (int, float)):
                n.inputs[k].default_value = val
            else:
                L(val, n.inputs[k])
        return n.outputs["Result"]

    def mixcol(fac, a, b):
        n = N.new("ShaderNodeMix"); n.data_type = "RGBA"; n.clamp_factor = True
        L(fac, n.inputs["Factor"])
        n.inputs["A"].default_value = (*a, 1); n.inputs["B"].default_value = (*b, 1)
        return n.outputs["Result"]

    def coords(sx, ss, st):
        """(x*sx, s*ss, T*st): surface coordinate, time as the 3rd axis (the pattern evolves)."""
        c = N.new("ShaderNodeCombineXYZ")
        L(math_("MULTIPLY", gp.outputs[0], sx), c.inputs[0]); L(math_("MULTIPLY", S, ss), c.inputs[1])
        L(math_("MULTIPLY", T, st), c.inputs[2])
        return c.outputs[0]

    def noise(vec, scale, detail, rough=0.5):
        n = N.new("ShaderNodeTexNoise"); n.noise_dimensions = "3D"
        n.inputs["Scale"].default_value = scale; n.inputs["Detail"].default_value = detail
        n.inputs["Roughness"].default_value = rough
        L(vec, n.inputs["Vector"])
        return n

    at = N.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = attr
    sp = N.new("ShaderNodeSeparateXYZ"); L(at.outputs["Vector"], sp.inputs[0])
    F, A, S = sp.outputs[0], sp.outputs[1], sp.outputs[2]
    geo = N.new("ShaderNodeNewGeometry")
    gp = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Position"], gp.inputs[0])
    T = _time_value(nt, frames[0], frames[1], 0.01)

    # ---- foam: coverage F -> lacy membrane foam (clumps x lace cells x fine bubbles)
    cl = noise(coords(1, 1, 1.0), 11.0, 3.0, 0.6).outputs["Fac"]
    wv = noise(coords(1, 1, 0.5), 24.0, 1.0)
    ws = N.new("ShaderNodeVectorMath"); ws.operation = "MULTIPLY_ADD"
    L(wv.outputs["Color"], ws.inputs[0]); ws.inputs[1].default_value = (0.022, 0.022, 0.0)
    L(coords(1, 1, 1.6), ws.inputs[2])
    v1 = N.new("ShaderNodeTexVoronoi"); v1.voronoi_dimensions = "3D"; v1.feature = "DISTANCE_TO_EDGE"
    v1.inputs["Scale"].default_value = 68.0; L(ws.outputs[0], v1.inputs["Vector"])
    v2 = N.new("ShaderNodeTexVoronoi"); v2.voronoi_dimensions = "3D"; v2.feature = "DISTANCE_TO_EDGE"
    v2.inputs["Scale"].default_value = 210.0; L(coords(1, 1, 2.4), v2.inputs["Vector"])
    memb1 = maprange(v1.outputs["Distance"], 0.0, 0.22, 1.0, 0.0)
    memb2 = maprange(v2.outputs["Distance"], 0.0, 0.14, 1.0, 0.0)
    if lace:
        # lace-dominated: bubble-wall networks (two Voronoi edge scales) carry the pattern, the clumping
        # noise only modulates it -> partial coverage reads as lacy froth, never as a flat white chip;
        # solid white only where F > ~0.5
        pat = math_("ADD", math_("MULTIPLY", cl, 0.28),
                    math_("ADD", math_("MULTIPLY", memb1, 0.44), math_("MULTIPLY", memb2, 0.28)))
        thr = math_("SUBTRACT", 1.06, math_("MULTIPLY", F, 0.92))
        foam = maprange(pat, math_("SUBTRACT", thr, 0.05), math_("ADD", thr, 0.05))
        foam = math_("MULTIPLY", foam, maprange(F, 0.06, 0.25))
        aer = math_("MAXIMUM", A, math_("MULTIPLY", maprange(F, 0.10, 0.70), 0.5))
    else:
        pat = math_("ADD", math_("MULTIPLY", cl, 0.50),
                    math_("ADD", math_("MULTIPLY", memb1, 0.30), math_("MULTIPLY", memb2, 0.20)))
        thr = math_("SUBTRACT", 0.98, math_("MULTIPLY", F, 0.80))
        foam = maprange(pat, math_("SUBTRACT", thr, 0.06), math_("ADD", thr, 0.06))
        foam = math_("MULTIPLY", foam, maprange(F, 0.03, 0.18))
        aer = math_("MAXIMUM", A, math_("MULTIPLY", maprange(F, 0.0, 0.6), 0.8))     # milky layer under foam

    # ---- small-scale surface detail (bump): capillary chop + draw lines parallel to the crest
    chop = noise(coords(1, 1, 3.0), 55.0, 2.0, 0.55).outputs["Fac"]
    lines = noise(coords(0.12, 1, 1.2), 70.0, 1.0).outputs["Fac"]
    h = math_("ADD", math_("MULTIPLY", chop, 0.55), math_("MULTIPLY", lines, 0.45))
    if micro > 0:
        # capillary ripples (mm scale): break a small key's reflection into glitter instead of one
        # smooth mirrored patch (which reads as a flat white chip)
        mc = noise(coords(1, 1, 5.0), micro_scale, 2.0, 0.6).outputs["Fac"]
        h = math_("ADD", h, math_("MULTIPLY", mc, micro))
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump_strength * bump
    bp.inputs["Distance"].default_value = bump_dist
    L(h, bp.inputs["Height"])

    if emit_keys:
        gv = N.new("ShaderNodeValue")
        for f, v in emit_keys:
            gv.outputs[0].default_value = v; gv.outputs[0].keyframe_insert("default_value", frame=f)
        for fc in lib._fcurves(nt.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"
        glow = gv.outputs[0]

    def liquid(normal=None, aer_=None):
        b = N.new("ShaderNodeBsdfPrincipled")
        if aer_ is None:
            b.inputs["Base Color"].default_value = (*tint, 1)
            b.inputs["Transmission Weight"].default_value = 1.0
            b.inputs["Roughness"].default_value = rough
        else:
            L(mixcol(aer_, tint, pale), b.inputs["Base Color"])
            L(math_("SUBTRACT", 1.0, math_("MULTIPLY", aer_, 0.8)), b.inputs["Transmission Weight"])
            L(math_("ADD", rough, math_("MULTIPLY", aer_, 0.20)), b.inputs["Roughness"])
        b.inputs["IOR"].default_value = 1.345
        b.inputs["Emission Color"].default_value = (*emit, 1); b.inputs["Emission Strength"].default_value = emit_strength
        if emit_keys:
            L(glow, b.inputs["Emission Strength"])
        if normal is not None:
            L(normal, b.inputs["Normal"])
        return b.outputs[0]

    fb = N.new("ShaderNodeBsdfPrincipled"); fb.subsurface_method = "BURLEY"
    fb.inputs["Base Color"].default_value = (*foam_col, 1)
    fb.inputs["Subsurface Weight"].default_value = 0.8
    fb.inputs["Subsurface Radius"].default_value = (1.0, 0.6, 0.35)
    fb.inputs["Subsurface Scale"].default_value = 0.004
    fb.inputs["Roughness"].default_value = 0.38
    fb.inputs["Transmission Weight"].default_value = 0.3        # aerated froth: light passes through (backlit glow)
    fb.inputs["IOR"].default_value = 1.345
    fb.inputs["Coat Weight"].default_value = 0.3; fb.inputs["Coat Roughness"].default_value = 0.06
    L(bp.outputs[0], fb.inputs["Normal"])
    mx = N.new("ShaderNodeMixShader")
    L(foam, mx.inputs[0]); L(liquid(bp.outputs[0], aer), mx.inputs[1]); L(fb.outputs[0], mx.inputs[2])
    # cheap clone for deep bounces / shadow rays
    lp = N.new("ShaderNodeLightPath")
    deep = math_("MAXIMUM", math_("GREATER_THAN", lp.outputs["Transmission Depth"], 1.5),
                 math_("MAXIMUM", lp.outputs["Is Shadow Ray"], math_("GREATER_THAN", lp.outputs["Glossy Depth"], 0.5)))
    md = N.new("ShaderNodeMixShader")
    L(deep, md.inputs[0]); L(mx.outputs[0], md.inputs[1]); L(liquid(), md.inputs[2])
    surf = md.outputs[0]
    if haze:
        col, d0, d1 = haze
        cr = math_("MULTIPLY", maprange(lp.outputs["Ray Length"], d0, d1), lp.outputs["Is Camera Ray"])
        he = N.new("ShaderNodeEmission"); he.inputs["Color"].default_value = (*col, 1)
        mh = N.new("ShaderNodeMixShader")
        L(cr, mh.inputs[0]); L(surf, mh.inputs[1]); L(he.outputs[0], mh.inputs[2])
        surf = mh.outputs[0]
    L(surf, out.inputs["Surface"])
    va = N.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (*absorb, 1); va.inputs["Density"].default_value = absorb_density
    vol = va.outputs[0]
    if scatter_density > 0:
        vs = N.new("ShaderNodeVolumeScatter")
        vs.inputs["Color"].default_value = (*scatter, 1); vs.inputs["Density"].default_value = scatter_density
        vs.inputs["Anisotropy"].default_value = 0.3
        ad = N.new("ShaderNodeAddShader"); L(vol, ad.inputs[0]); L(vs.outputs[0], ad.inputs[1])
        vol = ad.outputs[0]
    L(vol, out.inputs["Volume"])
    return m


def mat_drop(name, tint=(1.0, 0.90, 0.70), absorb=(1.0, 0.52, 0.10), density=40.0, emit=(1.0, 0.58, 0.14),
             emit_strength=0.16, rough=0.0):
    """Clear, lightly tinted drink droplet (fix item 18): water-drop optics (IOR 1.34 transmission, sharp
    highlight + refraction) with a strong amber VOLUME absorption, so the colour comes from the path length
    through the liquid: 1-3 mm drops stay pale gold and see-through, 1 cm sheet fragments / the torn tail
    go saturated orange. Replaces the dense emissive orange discs (the toy / confetti cue). A whisper of
    emission keeps the backlit glow at 8 spp (no caustics in the animatic)."""
    m, b = lib._principled(name)
    m.cycles.emission_sampling = "NONE"        # thousands of glowing beads must not enter the light tree
    nt = m.node_tree
    b.inputs["Base Color"].default_value = (*tint, 1)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.34
    b.inputs["Emission Color"].default_value = (*emit, 1)
    # backlit-bead glow: strongest through the drop's core (facing the camera), none at the Fresnel rim,
    # which keeps its reflection -> a lit liquid bead, not a flat coin
    lw = nt.nodes.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.35
    gm = nt.nodes.new("ShaderNodeMapRange"); gm.clamp = True
    gm.inputs["From Min"].default_value = 0.15; gm.inputs["From Max"].default_value = 0.85
    gm.inputs["To Min"].default_value = emit_strength; gm.inputs["To Max"].default_value = 0.0
    nt.links.new(lw.outputs["Facing"], gm.inputs["Value"]); nt.links.new(gm.outputs["Result"], b.inputs["Emission Strength"])
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (*absorb, 1); va.inputs["Density"].default_value = density
    out = nt.nodes["Material Output"]
    nt.links.new(va.outputs[0], out.inputs["Volume"])
    # small drops / flattened sheet fragments seen in front of the bright wave: a full double refraction
    # (inverted lens image + total internal reflection in the flat fragments, 6 bounces in the animatic)
    # turns them into dark specks / dirt. One refracting interface + Fresnel skin, then the drop passes
    # the light straight on, tinted: they read as clear glossy drink beads.
    lp = nt.nodes.new("ShaderNodeLightPath")
    gt = nt.nodes.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = 0.5
    nt.links.new(lp.outputs["Transmission Depth"], gt.inputs[0])
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 0.80, 0.52, 1)
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(gt.outputs[0], mx.inputs[0]); nt.links.new(b.outputs[0], mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def mat_film(name, attr="fu", tint=(1.0, 0.16, 0.02), glow=0.8, foam_col=(1.0, 0.90, 0.78), frames=(990, 1070)):
    """Drink wrapping a solid up to a water line (the can's lower third while it surfs): below the line
    the can is seen through ~1 cm of drink (an opaque glossy orange sleeve with the drink's glow), just
    under the line a see-through wash, on the line a broken lacy foam band; Fresnel-glossy skin over all.
    attr (FLOAT_VECTOR) = (u arc length m, v 0..1 up the film, edge weight): static per vertex, so the
    lace stays glued to the film while its edge moves."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    m.cycles.emission_sampling = "NONE"
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    for n in list(N):
        N.remove(n)
    out = N.new("ShaderNodeOutputMaterial")
    at = N.new("ShaderNodeAttribute"); at.attribute_type = "GEOMETRY"; at.attribute_name = attr
    sp = N.new("ShaderNodeSeparateXYZ"); L(at.outputs["Vector"], sp.inputs[0])
    T = _time_value(nt, frames[0], frames[1], 0.05)
    cmb = N.new("ShaderNodeCombineXYZ"); L(sp.outputs[0], cmb.inputs[0])
    mz = N.new("ShaderNodeMath"); mz.operation = "MULTIPLY"; L(sp.outputs[1], mz.inputs[0]); mz.inputs[1].default_value = 0.04
    L(mz.outputs[0], cmb.inputs[1]); L(T, cmb.inputs[2])
    vo = N.new("ShaderNodeTexVoronoi"); vo.voronoi_dimensions = "3D"; vo.feature = "DISTANCE_TO_EDGE"
    vo.inputs["Scale"].default_value = 420.0; L(cmb.outputs[0], vo.inputs["Vector"])
    nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 160.0; nz.inputs["Detail"].default_value = 3.0
    L(cmb.outputs[0], nz.inputs["Vector"])

    def mr(v, a, b, c=0.0, d=1.0):
        n = N.new("ShaderNodeMapRange"); n.clamp = True; n.interpolation_type = "SMOOTHSTEP"
        L(v, n.inputs["Value"])
        for k, val in (("From Min", a), ("From Max", b), ("To Min", c), ("To Max", d)):
            n.inputs[k].default_value = val
        return n.outputs["Result"]

    def mul(a, b):
        n = N.new("ShaderNodeMath"); n.operation = "MULTIPLY"; L(a, n.inputs[0])
        if isinstance(b, (int, float)):
            n.inputs[1].default_value = b
        else:
            L(b, n.inputs[1])
        return n.outputs[0]

    edge = sp.outputs[2]                                      # 1 along the water line, 0 below
    lace = mr(vo.outputs["Distance"], 0.0, 0.16, 1.0, 0.0)    # bubble walls
    foam = mul(mul(mr(edge, 0.72, 0.96), lace), mr(nz.outputs["Fac"], 0.36, 0.60))
    # below the water line the can is IN the drink: an opaque glossy orange sleeve (what is seen through
    # ~1 cm of the drink), thinning to a see-through wash just under the line
    dep = mr(edge, 0.62, 0.92, 0.9, 0.0)
    gs = N.new("ShaderNodeBsdfGlossy"); gs.inputs["Roughness"].default_value = 0.015
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.34
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs["Color"].default_value = (1.0, 0.62, 0.30, 1)
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*tint, 1)   # linear: = the wave's orange on screen
    em.inputs["Strength"].default_value = glow
    body = N.new("ShaderNodeMixShader"); L(dep, body.inputs[0]); L(tr.outputs[0], body.inputs[1]); L(em.outputs[0], body.inputs[2])
    skin = N.new("ShaderNodeMixShader"); L(fr.outputs[0], skin.inputs[0])
    L(body.outputs[0], skin.inputs[1]); L(gs.outputs[0], skin.inputs[2])
    fb = N.new("ShaderNodeBsdfDiffuse"); fb.inputs["Color"].default_value = (*foam_col, 1)
    mx = N.new("ShaderNodeMixShader"); L(foam, mx.inputs[0]); L(skin.outputs[0], mx.inputs[1]); L(fb.outputs[0], mx.inputs[2])
    L(mx.outputs[0], out.inputs["Surface"])
    return m


# ---------------------------------------------------------------- sheet fragments / ligaments
def shard_drops(name, drops, mat, gravity=-0.00020, stretch=1.2, max_stretch=5.0, subdiv=2, drag=0.0):
    """drops: dict(p, v [m/frame], t0, life, r, fl=flatness (1 round .. 0.2 flat sheet), roll=rad).
    p(t) = p0 + v*(1-exp(-k dt))/k + 0.5 g dt^2 (k = drag; k=0 -> v*dt). Dead drops scale 0."""
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(d["p"]) for d in drops], [], [])

    def attr(nm, dtype, data):
        a = me.attributes.new(nm, dtype, "POINT")
        a.data.foreach_set("vector" if dtype == "FLOAT_VECTOR" else "value", np.asarray(data, np.float32).ravel())

    attr("vel", "FLOAT_VECTOR", [d["v"] for d in drops])
    attr("t0", "FLOAT", [d["t0"] for d in drops])
    attr("life", "FLOAT", [d.get("life", 999.0) for d in drops])
    attr("rad", "FLOAT", [d["r"] for d in drops])
    attr("fl", "FLOAT", [d.get("fl", 1.0) for d in drops])
    attr("roll", "FLOAT", [d.get("roll", 0.0) for d in drops])
    o = bpy.data.objects.new(name, me); bpy.context.scene.collection.objects.link(o)
    ng = bpy.data.node_groups.new(name + "_GN", "GeometryNodeTree")
    ng.interface.new_socket("Geometry", in_out="INPUT", socket_type="NodeSocketGeometry")
    ng.interface.new_socket("Geometry", in_out="OUTPUT", socket_type="NodeSocketGeometry")
    N = ng.nodes; L = ng.links.new
    gi = N.new("NodeGroupInput"); go = N.new("NodeGroupOutput")

    def na(nm, typ):
        n = N.new("GeometryNodeInputNamedAttribute"); n.data_type = typ; n.inputs["Name"].default_value = nm
        return n.outputs["Attribute"]

    def m(op, a, b=None):
        n = N.new("ShaderNodeMath"); n.operation = op
        for i, v in enumerate((a, b)):
            if v is None:
                continue
            if isinstance(v, (int, float)):
                n.inputs[i].default_value = v
            else:
                L(v, n.inputs[i])
        return n.outputs[0]

    def vscale(v, s):
        n = N.new("ShaderNodeVectorMath"); n.operation = "SCALE"; L(v, n.inputs[0])
        if isinstance(s, (int, float)):
            n.inputs["Scale"].default_value = s
        else:
            L(s, n.inputs["Scale"])
        return n.outputs["Vector"]

    def vadd(a, b):
        n = N.new("ShaderNodeVectorMath"); n.operation = "ADD"; L(a, n.inputs[0]); L(b, n.inputs[1])
        return n.outputs["Vector"]

    tm = N.new("GeometryNodeInputSceneTime")
    dt = m("SUBTRACT", tm.outputs["Frame"], na("t0", "FLOAT"))
    alive = m("MULTIPLY", m("GREATER_THAN", dt, -0.001), m("LESS_THAN", dt, na("life", "FLOAT")))
    dtc = m("MAXIMUM", dt, 0.0)
    vel = na("vel", "FLOAT_VECTOR")
    if drag > 0:
        fac = m("DIVIDE", m("SUBTRACT", 1.0, m("EXPONENT", m("MULTIPLY", dtc, -drag))), drag)
        vfac = m("EXPONENT", m("MULTIPLY", dtc, -drag))
    else:
        fac, vfac = dtc, 1.0
    g2 = N.new("ShaderNodeCombineXYZ"); L(m("MULTIPLY", m("MULTIPLY", dtc, dtc), 0.5 * gravity), g2.inputs["Z"])
    sp = N.new("GeometryNodeSetPosition"); L(gi.outputs[0], sp.inputs["Geometry"])
    L(vadd(vscale(vel, fac), g2.outputs[0]), sp.inputs["Offset"])
    gz = N.new("ShaderNodeCombineXYZ"); L(m("MULTIPLY", dtc, gravity), gz.inputs["Z"])
    vnow = vadd(vscale(vel, vfac), gz.outputs[0])
    ln = N.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; L(vnow, ln.inputs[0])
    rad = na("rad", "FLOAT")
    st = m("MINIMUM", m("ADD", 1.0, m("DIVIDE", m("MULTIPLY", ln.outputs["Value"], stretch), m("MAXIMUM", rad, 1e-5))),
           max_stretch)
    rs = m("MULTIPLY", rad, alive)
    sx = m("DIVIDE", rs, m("POWER", st, 0.5))
    scl = N.new("ShaderNodeCombineXYZ")
    L(m("MULTIPLY", sx, na("fl", "FLOAT")), scl.inputs["X"])
    L(m("DIVIDE", sx, m("POWER", na("fl", "FLOAT"), 0.5)), scl.inputs["Y"])
    L(m("MULTIPLY", rs, st), scl.inputs["Z"])
    al = N.new("FunctionNodeAlignRotationToVector"); al.axis = "Z"; L(vnow, al.inputs["Vector"])
    rl = N.new("FunctionNodeAxisAngleToRotation"); rl.inputs["Axis"].default_value = (0, 0, 1)
    L(na("roll", "FLOAT"), rl.inputs["Angle"])
    rr = N.new("FunctionNodeRotateRotation"); rr.rotation_space = "LOCAL"
    L(al.outputs["Rotation"], rr.inputs["Rotation"]); L(rl.outputs["Rotation"], rr.inputs["Rotate By"])
    ico = N.new("GeometryNodeMeshIcoSphere"); ico.inputs["Radius"].default_value = 1.0
    ico.inputs["Subdivisions"].default_value = subdiv
    iop = N.new("GeometryNodeInstanceOnPoints")
    L(sp.outputs[0], iop.inputs["Points"]); L(ico.outputs["Mesh"], iop.inputs["Instance"])
    L(rr.outputs["Rotation"], iop.inputs["Rotation"]); L(scl.outputs[0], iop.inputs["Scale"])
    ri = N.new("GeometryNodeRealizeInstances"); L(iop.outputs[0], ri.inputs[0])
    ss = N.new("GeometryNodeSetShadeSmooth"); L(ri.outputs[0], ss.inputs["Geometry"])
    sm = N.new("GeometryNodeSetMaterial"); sm.inputs["Material"].default_value = mat
    L(ss.outputs[0], sm.inputs["Geometry"]); L(sm.outputs[0], go.inputs[0])
    md = o.modifiers.new("Shards", "NODES"); md.node_group = ng
    o.visible_shadow = False
    return o
