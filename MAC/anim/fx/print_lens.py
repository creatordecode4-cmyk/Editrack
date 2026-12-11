"""Macro condensation that belongs to the PRINTED can (shot 2 fix item 12, reusable by shots 1/3).

1. varnish_label(): pearl/metallic basecoat -> translucent coloured inks -> clear over-varnish. The flake
   shows through the coloured ink, so studio highlight bands run continuously across letters, cone lines and
   ground (the base blend's opaque matte ink stopped them dead at the letter edge -> flat sticker).
2. mat_water_bead(): condensation beads as real water lenses (delta IOR-1.333 refraction + Fresnel skin +
   contact-line rim). Each bead magnifies / bends the print under it. Optional analytic softbox 'window'
   reflection (noise-free at 8 spp) and a re-misting haze for trail films.
3. clear_frost_under_water(): rays refracted through water skip the frost shell (water dissolves the rime).
4. split_trails(): slid-drop trails -> short, stadium-ended, tapered thin water films floating just above
   the frost shell: a clean swept path, no lens edge.
5. frost_rime_fine(): shot-local look of the shared frost material: whiter, mm-scale crystalline rime.
"""
import bpy


def _principled(mat):
    return [n for n in mat.node_tree.nodes if n.bl_idname == "ShaderNodeBsdfPrincipled"][0]


def varnish_label(coat=1.0, coat_rough=0.13, ink_step=0.35, ink_metal=0.2, ink_spec=0.5, ink_albedo=0.86):
    """Printed can finish for macro (shot-local material edit of MAT_Label_Print).

    Real decorated cans: pearl/metallic basecoat -> TRANSLUCENT process inks -> one clear over-varnish.
    The base blend has the inks as opaque matte paint (metal 0, spec 0.32) on a 20 % metal-flake ground,
    so the studio highlight bands ran over the ground and stopped dead at the letters (flat sticker).
    Here the flake reads through the ink (ink metallic = ground flake, tinted by the ink), the ink film
    gets a normal dielectric spec, and one full clear coat covers ink and ground alike -> the same
    highlight bands run continuously across letters and cone lines. Ink albedo x ink_albedo keeps the
    lit ink off the tone-map shoulder (hero colour stays inside the approved peach range)."""
    m = bpy.data.materials["MAT_Label_Print"]
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    b = _principled(m)
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = coat_rough
    b.inputs["Coat IOR"].default_value = 1.5
    b.inputs["Coat Tint"].default_value = (1, 1, 1, 1)
    old = b.inputs["Normal"].links[0].from_node if b.inputs["Normal"].is_linked else None
    if old is not None:                      # the varnish sees the same soft-touch / handling micro texture
        L(old.outputs["Normal"], b.inputs["Coat Normal"])
    # ink mask from the metal map: pearl ground carries ~0.2 metal flake, every ink is 0
    met = [n for n in N if n.bl_idname == "ShaderNodeTexImage" and n.image and n.image.name.startswith("label_metal")][0]
    col = [n for n in N if n.bl_idname == "ShaderNodeTexImage" and n.image and n.image.name.startswith("label_color")][0]
    ink = N.new("ShaderNodeMapRange"); ink.inputs["From Min"].default_value = 0.16
    ink.inputs["From Max"].default_value = 0.02
    L(met.outputs["Color"], ink.inputs["Value"])
    ik = ink.outputs["Result"]
    # coloured (translucent process) inks only: the white ENERGY / small-print ink is an opaque white that
    # hides the flake; giving it flake made it mirror the studio strip and vanish into the highlight band
    sep = N.new("ShaderNodeSeparateColor"); L(col.outputs["Color"], sep.inputs["Color"])
    chroma = N.new("ShaderNodeMath"); chroma.operation = "SUBTRACT"
    L(sep.outputs[0], chroma.inputs[0]); L(sep.outputs[2], chroma.inputs[1])
    cm = N.new("ShaderNodeMapRange"); cm.inputs["From Min"].default_value = 0.12; cm.inputs["From Max"].default_value = 0.3
    L(chroma.outputs[0], cm.inputs["Value"])
    ck = N.new("ShaderNodeMath"); ck.operation = "MULTIPLY"; L(ik, ck.inputs[0]); L(cm.outputs["Result"], ck.inputs[1])

    def lerp(a, b_, name):
        mr = N.new("ShaderNodeMapRange"); mr.label = name
        mr.inputs["To Min"].default_value = a; mr.inputs["To Max"].default_value = b_
        L(ck.outputs[0], mr.inputs["Value"]); return mr.outputs["Result"]
    # flake under the translucent ink: metallic = max(ground flake, ink_metal * ink)
    mx = N.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
    L(met.outputs["Color"], mx.inputs[0]); L(lerp(0.0, ink_metal, "InkFlake"), mx.inputs[1])
    L(mx.outputs[0], b.inputs["Metallic"])
    sp = N.new("ShaderNodeMath"); sp.operation = "MAXIMUM"; sp.inputs[0].default_value = b.inputs["Specular IOR Level"].default_value
    L(lerp(0.0, ink_spec, "InkSpec"), sp.inputs[1]); L(sp.outputs[0], b.inputs["Specular IOR Level"])
    if ink_albedo != 1.0:
        mu = N.new("ShaderNodeVectorMath"); mu.operation = "SCALE"
        L(col.outputs["Color"], mu.inputs[0]); L(lerp(1.0, ink_albedo, "InkAlbedo"), mu.inputs["Scale"])
        L(mu.outputs[0], b.inputs["Base Color"])
    if ink_step <= 0:
        return m
    bp = N.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = ink_step
    bp.inputs["Distance"].default_value = 0.000004            # ~4 um ink film
    L(ik, bp.inputs["Height"])
    if old is not None:
        L(old.outputs["Normal"], bp.inputs["Normal"])
    L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_water_bead(name="MAT_WaterBead", rim_col=(0.06, 0.053, 0.05), rim_amt=0.7, rim_lo=0.55, rim_hi=0.95,
                   skin_rough=0.02, shade_top=0.62, caustic_bot=1.55, window=None, haze=0.0):
    """Water lens bead: Fresnel(1.33) mix of a delta Refraction lobe and a near-mirror skin, dark contact rim.

    Beads are invisible to shadow rays (clean 8 spp), which also removes what makes real drops read in a
    photo: the drop throws the top light into a bright caustic crescent low in its footprint and leaves the
    upper part of the footprint in its own shade. That light redistribution is put back as a tint on the
    refracted lobe from the bead's world normal (upper flank x shade_top, lower flank x caustic_bot)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; N = nt.nodes; L = nt.links.new
    N.remove(N["Principled BSDF"])
    fr = N.new("ShaderNodeFresnel"); fr.inputs["IOR"].default_value = 1.333
    rf = N.new("ShaderNodeBsdfRefraction"); rf.inputs["IOR"].default_value = 1.333
    rf.inputs["Roughness"].default_value = 0.0
    geo = N.new("ShaderNodeNewGeometry")
    sz = N.new("ShaderNodeSeparateXYZ"); L(geo.outputs["Normal"], sz.inputs[0])
    tint = N.new("ShaderNodeMapRange"); tint.interpolation_type = "SMOOTHSTEP"
    tint.inputs["From Min"].default_value = -0.65; tint.inputs["From Max"].default_value = 0.55
    tint.inputs["To Min"].default_value = caustic_bot; tint.inputs["To Max"].default_value = shade_top
    L(sz.outputs["Z"], tint.inputs["Value"])
    tc = N.new("ShaderNodeCombineXYZ")
    for k, w in (("X", 0.985), ("Y", 0.99), ("Z", 0.99)):
        mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; mm.inputs[1].default_value = w
        L(tint.outputs["Result"], mm.inputs[0]); L(mm.outputs[0], tc.inputs[k])
    L(tc.outputs[0], rf.inputs["Color"])
    gl = N.new("ShaderNodeBsdfGlossy"); gl.inputs["Roughness"].default_value = skin_rough
    core = N.new("ShaderNodeMixShader"); L(fr.outputs[0], core.inputs[0])
    L(rf.outputs[0], core.inputs[1]); L(gl.outputs[0], core.inputs[2])
    # contact line: the meniscus edge bends view rays to grazing / TIR -> thin dark ring with a glossy lip
    lw = N.new("ShaderNodeLayerWeight"); lw.inputs["Blend"].default_value = 0.5
    ed = N.new("ShaderNodeMapRange"); ed.interpolation_type = "SMOOTHSTEP"
    ed.inputs["From Min"].default_value = rim_lo; ed.inputs["From Max"].default_value = rim_hi
    ed.inputs["To Max"].default_value = rim_amt
    L(lw.outputs["Facing"], ed.inputs["Value"])
    dk = N.new("ShaderNodeBsdfDiffuse"); dk.inputs["Color"].default_value = (*rim_col, 1)
    eg = N.new("ShaderNodeMixShader"); eg.inputs[0].default_value = 0.4
    L(dk.outputs[0], eg.inputs[1]); L(gl.outputs[0], eg.inputs[2])
    mx = N.new("ShaderNodeMixShader"); L(ed.outputs["Result"], mx.inputs[0])
    L(core.outputs[0], mx.inputs[1]); L(eg.outputs[0], mx.inputs[2])
    out = mx.outputs[0]
    if haze > 0:                  # re-fogging film (a trail re-mists within seconds on a cold can)
        hd = N.new("ShaderNodeBsdfDiffuse"); hd.inputs["Color"].default_value = (0.88, 0.89, 0.91, 1)
        hm = N.new("ShaderNodeMixShader"); hm.inputs[0].default_value = haze
        L(out, hm.inputs[1]); L(hd.outputs[0], hm.inputs[2]); out = hm.outputs[0]
    if window:
        out = _window_reflection(N, L, geo, fr, out, **window)
        m.cycles.emission_sampling = "NONE"        # a reflection, not a light source: never NEE-sampled
    L(out, N["Material Output"].inputs["Surface"])
    return m


def _window_reflection(N, L, geo, fresnel, shader, direction, half=(0.36, 0.26), soft=0.45, radiance=260.0,
                       color=(1.0, 0.97, 0.93)):
    """Mirror reflection of a rectangular softbox ('window') hung over the lens, evaluated analytically.

    The same thing a near-mirror water skin shows of a big card, but computed from the reflected view vector
    instead of path-traced: a 4 %-Fresnel mirror lobe is picked by < 1 of 8 samples, so at the 8 spp preview
    the highlight came out as sparse noise that OIDN wiped (beads then read as craters). Analytic = no noise.
    direction: world vector bead -> card centre; half: tan of the card's half extents (u horizontal, v up);
    soft: fraction of the edge that rolls off; radiance x Fresnel(1.333) = what a real card of that
    radiance would give in the mirror lobe."""
    from mathutils import Vector
    d = Vector(direction).normalized()
    u = d.cross(Vector((0, 0, 1))).normalized(); v = u.cross(d).normalized()
    ng = N.new("ShaderNodeVectorMath"); ng.operation = "SCALE"; ng.inputs["Scale"].default_value = -1.0
    L(geo.outputs["Incoming"], ng.inputs[0])
    rv = N.new("ShaderNodeVectorMath"); rv.operation = "REFLECT"
    L(ng.outputs[0], rv.inputs[0]); L(geo.outputs["Normal"], rv.inputs[1])

    def dot(vec):
        n = N.new("ShaderNodeVectorMath"); n.operation = "DOT_PRODUCT"; n.inputs[1].default_value = tuple(vec)
        L(rv.outputs[0], n.inputs[0]); return n.outputs["Value"]
    rd = dot(d)
    pos = N.new("ShaderNodeMath"); pos.operation = "MAXIMUM"; pos.inputs[1].default_value = 1e-3; L(rd, pos.inputs[0])
    win = None
    for ax, h in ((u, half[0]), (v, half[1])):
        t = N.new("ShaderNodeMath"); t.operation = "DIVIDE"; L(dot(ax), t.inputs[0]); L(pos.outputs[0], t.inputs[1])
        a = N.new("ShaderNodeMath"); a.operation = "ABSOLUTE"; L(t.outputs[0], a.inputs[0])
        e = N.new("ShaderNodeMapRange"); e.interpolation_type = "SMOOTHSTEP"
        e.inputs["From Min"].default_value = h; e.inputs["From Max"].default_value = h * (1 - soft)
        L(a.outputs[0], e.inputs["Value"])
        if win is None:
            win = e.outputs["Result"]
        else:
            mm = N.new("ShaderNodeMath"); mm.operation = "MULTIPLY"; L(win, mm.inputs[0]); L(e.outputs["Result"], mm.inputs[1])
            win = mm.outputs[0]
    front = N.new("ShaderNodeMath"); front.operation = "GREATER_THAN"; front.inputs[1].default_value = 0.05
    L(rd, front.inputs[0])
    w2 = N.new("ShaderNodeMath"); w2.operation = "MULTIPLY"; L(win, w2.inputs[0]); L(front.outputs[0], w2.inputs[1])
    w3 = N.new("ShaderNodeMath"); w3.operation = "MULTIPLY"; L(w2.outputs[0], w3.inputs[0]); L(fresnel.outputs[0], w3.inputs[1])
    w4 = N.new("ShaderNodeMath"); w4.operation = "MULTIPLY"; w4.inputs[1].default_value = radiance
    w4.name = w4.label = "WindowRadiance"
    L(w3.outputs[0], w4.inputs[0])
    em = N.new("ShaderNodeEmission"); em.inputs["Color"].default_value = (*color, 1)
    L(w4.outputs[0], em.inputs["Strength"])
    ad = N.new("ShaderNodeAddShader"); L(shader, ad.inputs[0]); L(em.outputs[0], ad.inputs[1])
    return ad.outputs[0]


def specular_card(light_obj, size, radiance, receivers=None):
    """Turn a small glint light into a specular-only soft card (photographers' 'kicker card'): seen by
    glossy bounces only, not adding diffuse exposure to the print. `receivers` (objects) = light linking:
    only those objects see the card, so it cannot show up in the locked background set or the can body."""
    if receivers:
        coll = bpy.data.collections.new(light_obj.name + "_Receivers")
        for o in receivers:
            coll.objects.link(o)
        light_obj.light_linking.receiver_collection = coll
    ld = light_obj.data
    ld.size = size
    ld.energy = radiance * 3.14159 * size * size
    light_obj.visible_diffuse = False
    light_obj.visible_transmission = False
    light_obj.visible_volume_scatter = False
    return light_obj


def clear_frost_under_water(frost_obj):
    """Rays refracted through a bead skip the frost shell (water has dissolved the rime under it)."""
    frost_obj.visible_transmission = False
    return frost_obj


def split_trails(obj, verts_per_drop, film_mat, min_aspect=2.2, meander=0.22, seed=5, taper_top=0.5,
                 max_len=0.008, film_lift=0.00013, film_thick=0.00004):
    """Turn the slid-drop wet trails (long, flat drops in a merged bead mesh) into clear water films.

    A trail is where a drop slid down and swept up the frost / micro-fog: a clear, flat, glossy path, no
    beaded meniscus, narrow at the top, ending in the drop that made it. add_condensation builds it as a
    0.15-0.3 mm tall half-ellipsoid 6-20 mm long, which lenses like a glass rod (dark grazing edges ->
    reads as a blade / crack in a 100 mm macro). Here each trail is
      * reshaped along the can tangent: tapers to `taper_top` of its width at the top, one slow meander;
      * capped to `max_len` (kept anchored at its bottom end = the drop that slid);
      * flattened into a thin film slab (`film_thick` thick) floating `film_lift` off the label, i.e. just
        above the frost shell (0.12 mm): rays through the film skip the shell (clear_frost_under_water), so
        the trail is a clean swept path through the frost with no lens edge and no outline.
    Drops are contiguous `verts_per_drop` chunks (add_condensation). Returns the number of trails found."""
    import numpy as np
    me = obj.data
    nv = len(me.vertices)
    co = np.empty(nv * 3, np.float32); me.vertices.foreach_get("co", co); co = co.reshape(-1, 3).astype(np.float64)
    nd = nv // verts_per_drop
    ch = co[: nd * verts_per_drop].reshape(nd, verts_per_drop, 3)
    ext = ch.max(1) - ch.min(1)
    horiz = np.maximum(np.hypot(ext[:, 0], ext[:, 1]), 1e-7)
    trail = (ext[:, 2] / horiz) > min_aspect
    rng = np.random.default_rng(seed)
    for d in np.nonzero(trail)[0]:
        v = ch[d].copy()
        # length cap first, anchored at the bottom (the drop that slid)
        zb = v[:, 2].min(); ln = v[:, 2].max() - zb
        if ln > max_len:
            v[:, 2] = zb + (v[:, 2] - zb) * (max_len / ln)
        c = (v.max(0) + v.min(0)) * 0.5
        r = np.hypot(c[0], c[1])
        t = np.array([-c[1] / r, c[0] / r, 0.0])
        half_len = max((v[:, 2].max() - zb) * 0.5, 1e-6)
        sz = np.clip((v[:, 2] - c[2]) / half_len, -1, 1)          # -1 bottom .. +1 top
        across = (v - c) @ t
        hw = np.abs(across).max()
        # ellipse footprint -> stadium (round ends one half-width long): no blade / spindle tips
        rho_f = np.maximum(np.hypot(across / hw, sz), 1e-6)
        p = np.clip(sz / rho_f, -1, 1)
        e = min(0.9, hw / half_len)
        ap = np.abs(p); g = np.where(ap < 1 - e, 1.0, np.sqrt(np.clip(1 - ((ap - (1 - e)) / e) ** 2, 0, 1)))
        ell = np.sqrt(np.clip(1 - p * p, 0, 1))
        across = across * np.minimum(g / np.maximum(ell, 1e-3), 4.0)
        w = 1.0 - (1.0 - taper_top) * ((sz + 1) * 0.5) ** 1.3     # full width at the drop -> taper_top at the top
        v = v + np.outer(across - (v - c) @ t, t)
        ph, fq = rng.uniform(0, 6.283), rng.uniform(0.7, 1.2)   # one slow bend: 7 rings, no kinks
        wob = meander * hw * np.sin(sz * fq * 3.1416 + ph)
        v = v + np.outer(across * (w - 1.0) + wob, t)
        # radial flatten: rho in [rho_min, rho_max] -> thin slab just above the frost shell
        rho = np.hypot(v[:, 0], v[:, 1])
        lo, hi = rho.min(), rho.max()
        r0 = 0.5 * (lo + hi) + (hi - lo) / 16.0                   # label radius (template: sink = h / 8)
        u = (rho - lo) / max(hi - lo, 1e-9)
        rho_n = r0 + film_lift + film_thick * (u - 0.5)
        v[:, 0] *= rho_n / rho; v[:, 1] *= rho_n / rho
        ch[d] = v
    co[: nd * verts_per_drop] = ch.reshape(-1, 3)
    me.vertices.foreach_set("co", co.astype(np.float32).ravel())
    lv = np.empty(len(me.loops), np.int32); me.loops.foreach_get("vertex_index", lv)
    ls = np.empty(len(me.polygons), np.int32); me.polygons.foreach_get("loop_start", ls)
    drop = np.minimum(lv[ls] // verts_per_drop, nd - 1)
    if len(me.materials) == 0:
        raise ValueError("assign the bead material first")
    me.materials.append(film_mat)
    idx = np.where(trail[drop], len(me.materials) - 1, 0).astype(np.int32)
    me.polygons.foreach_set("material_index", idx)
    me.update()
    return int(trail.sum())


def frost_rime_fine(frost_obj, white=(0.97, 0.98, 1.0), patch_scale=320.0, grain=0.2, sparkle=0.1):
    """Shot-local look of s01.mat_frost on this object (melt keys untouched): whiter, finer rime.

    The shared frost reads, in a 100 mm macro, as low-frequency grey/white blotches (grime / patchy paint).
    Real rime is white crystalline breakup at the mm scale with tiny facet sparkle. Patches get ~2.5x finer
    with more octaves, the 0.2 mm crystal grain is weighted up so the patch edges fray into crystals, the
    crystal edge band is narrowed, the rime and veil go whiter, and the facet glints are stronger/sharper."""
    m = frost_obj.active_material
    N = m.node_tree.nodes
    noises = [n for n in N if n.bl_idname == "ShaderNodeTexNoise"]
    patch = min(noises, key=lambda n: n.inputs["Scale"].default_value)
    patch.inputs["Scale"].default_value = patch_scale; patch.inputs["Detail"].default_value = 8.0
    patch.inputs["Roughness"].default_value = 0.66
    g = [n for n in N if n.bl_idname == "ShaderNodeMath" and n.operation == "MULTIPLY_ADD"
         and abs(n.inputs[1].default_value - 0.10) < 1e-6][0]
    g.inputs[1].default_value = grain
    mask = [n for n in N if n.bl_idname == "ShaderNodeMapRange" and abs(n.inputs["From Min"].default_value - 0.66) < 1e-6][0]
    # patch field mean shifts up by (grain - 0.10) * 0.5 with the heavier grain: keep the coverage/melt timing
    off = (grain - 0.10) * 0.5
    mask.inputs["From Min"].default_value = 0.675 + off; mask.inputs["From Max"].default_value = 0.71 + off
    veil = [n for n in N if n.bl_idname == "ShaderNodeMapRange" and abs(n.inputs["From Min"].default_value - 0.30) < 1e-6][0]
    veil.inputs["From Min"].default_value = 0.30 + off; veil.inputs["From Max"].default_value = 0.66 + off
    fb = _principled(m)
    fb.inputs["Base Color"].default_value = (*white, 1); fb.inputs["Roughness"].default_value = 0.5
    for n in N:
        if n.bl_idname == "ShaderNodeBsdfGlossy" and abs(n.inputs["Roughness"].default_value - 0.12) < 1e-6:
            n.inputs["Roughness"].default_value = 0.05                    # crystal facets: small sharp sparkle
        elif n.bl_idname == "ShaderNodeMixShader" and not n.inputs[0].is_linked and abs(n.inputs[0].default_value - 0.04) < 1e-6:
            n.inputs[0].default_value = sparkle
    return m
