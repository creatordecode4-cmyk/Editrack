"""MAC Energy can: model + materials (Blender 5.x, bpy). Real units (metres).

import build_can; objs = build_can.build()   -> dict(can=..., tab=..., rivet=...)

Can: slim 250 ml, 53 mm x 134 mm. Lathe (revolved) profile with standing ring,
dome bottom, straight wall, neck taper, double-seam rim, countersink and lid panel.
UVs: printed band (z 2..127 mm) -> label (u = angle, front = u 0.5 facing -Y);
lid and bottom -> planar top-down UVs.
"""
import math, os
import bpy, bmesh

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LABEL = os.path.join(ROOT, "assets", "label")
MM = 0.001
SEG = 256

# (radius mm, z mm) from dome centre, round the standing ring, up the wall, over the
# double seam, down the chuck wall into the countersink, across the lid panel.
PROFILE = [
    (0.0, 9.6), (5.0, 9.3), (10.0, 8.2), (14.0, 6.6), (17.0, 4.6), (18.8, 2.8),
    (19.6, 1.2), (20.1, 0.25), (20.7, 0.0), (21.3, 0.2), (22.1, 0.9),
    (23.6, 2.4), (25.0, 4.4), (26.05, 6.4), (26.45, 8.2), (26.5, 10.0),
    (26.5, 60.0), (26.5, 115.0), (26.45, 117.6), (26.2, 120.0), (25.6, 122.6),
    (24.9, 125.0), (24.45, 127.0), (24.35, 128.2),
    (24.6, 129.2), (25.0, 130.2), (25.12, 131.6), (25.05, 133.1), (24.75, 133.85),
    (24.25, 134.0), (23.8, 133.7), (23.55, 132.8), (23.2, 130.6), (22.7, 128.6),
    (22.25, 127.75), (21.85, 127.6), (21.5, 128.1), (21.2, 128.75), (20.4, 129.0),
    (12.0, 129.15), (0.0, 129.25),
]
PRINT_Z = (10.5, 127.0)         # printed band; base taper + standing ring stay bare alu


def catmull_rom(pts, per_seg=10, alpha=0.5):
    """Centripetal Catmull-Rom through all points (no overshoot on tight turns)."""
    P = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(P) - 2):
        p0, p1, p2, p3 = P[i - 1], P[i], P[i + 1], P[i + 2]
        def tj(ti, a, b):
            return ti + max(1e-6, math.dist(a, b)) ** alpha
        t0 = 0.0; t1 = tj(t0, p0, p1); t2 = tj(t1, p1, p2); t3 = tj(t2, p2, p3)
        seg_len = math.dist(p1, p2)
        n = max(2, min(per_seg * 6, int(per_seg * seg_len / 1.5) + 2)) if seg_len > 4 else per_seg
        for k in range(n):
            t = t1 + (t2 - t1) * k / n
            def lerp(a, b, ta, tb):
                if tb - ta < 1e-9:
                    return a
                return tuple(((tb - t) * a[j] + (t - ta) * b[j]) / (tb - ta) for j in range(2))
            A1 = lerp(p0, p1, t0, t1); A2 = lerp(p1, p2, t1, t2); A3 = lerp(p2, p3, t2, t3)
            B1 = lerp(A1, A2, t0, t2); B2 = lerp(A2, A3, t1, t3)
            out.append(lerp(B1, B2, t1, t2))
    out.append(pts[-1])
    return out


def _img(name, colorspace):
    path = os.path.join(LABEL, name)
    img = bpy.data.images.load(path, check_existing=True)
    img.colorspace_settings.name = colorspace
    return img


def _bsdf(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    b = nt.nodes.new("ShaderNodeBsdfPrincipled")
    nt.links.new(b.outputs[0], out.inputs[0])
    return nt, b


def mat_label():
    m = bpy.data.materials.new("MAT_Label_Print")
    nt, b = _bsdf(m)
    L = nt.links.new
    uv = nt.nodes.new("ShaderNodeTexCoord")
    tex = {}
    suf = {"silver": "_silver", "pearl": "_pearl"}.get(os.environ.get("MAC_BODY", ""), "")
    for key, fn, cs in [("col", f"label_color{suf}.png", "sRGB"), ("met", f"label_metal{suf}.png", "Non-Color"),
                        ("rgh", f"label_rough{suf}.png", "Non-Color")]:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = _img(fn, cs); t.interpolation = "Cubic"
        L(uv.outputs["UV"], t.inputs["Vector"]); tex[key] = t
    L(tex["col"].outputs["Color"], b.inputs["Base Color"])
    L(tex["met"].outputs["Color"], b.inputs["Metallic"])
    b.inputs["Specular IOR Level"].default_value = 0.32     # soft-touch matte ink: weak sheen
    # roughness: map x fine noise (soft-touch micro variation)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 15000.0
    nz.inputs["Detail"].default_value = 2.0
    L(uv.outputs["Object"], nz.inputs["Vector"])
    rmix = nt.nodes.new("ShaderNodeMath"); rmix.operation = "MULTIPLY_ADD"
    L(nz.outputs["Fac"], rmix.inputs[0]); rmix.inputs[1].default_value = 0.05; rmix.inputs[2].default_value = 0.975
    rmul = nt.nodes.new("ShaderNodeMath"); rmul.operation = "MULTIPLY"
    L(tex["rgh"].outputs["Color"], rmul.inputs[0]); L(rmix.outputs[0], rmul.inputs[1])
    L(rmul.outputs[0], b.inputs["Roughness"])
    # micro-scratches: very elongated noise (handling marks round the can) + soft-touch grain
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2500.0, 2500.0, 40.0)
    L(uv.outputs["Object"], mp.inputs["Vector"])
    sc = nt.nodes.new("ShaderNodeTexNoise"); sc.inputs["Scale"].default_value = 1.0
    sc.inputs["Detail"].default_value = 2.0
    L(mp.outputs["Vector"], sc.inputs["Vector"])
    ramp = nt.nodes.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.62
    ramp.color_ramp.elements[1].position = 0.70
    L(sc.outputs["Fac"], ramp.inputs["Fac"])
    add = nt.nodes.new("ShaderNodeMath"); add.operation = "ADD"
    L(ramp.outputs["Color"], add.inputs[0]); L(nz.outputs["Fac"], add.inputs[1])
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.008
    bump.inputs["Distance"].default_value = 0.00002
    L(add.outputs[0], bump.inputs["Height"]); L(bump.outputs["Normal"], b.inputs["Normal"])
    # Cone-line emission mask, off for stills (animated in shot 4)
    cone = nt.nodes.new("ShaderNodeTexImage"); cone.image = _img("label_cone.png", "Non-Color")
    L(uv.outputs["UV"], cone.inputs["Vector"])
    em = nt.nodes.new("ShaderNodeMath"); em.operation = "MULTIPLY"; em.name = "ConeGlow"
    em.inputs[1].default_value = 0.0
    L(cone.outputs["Color"], em.inputs[0]); L(em.outputs[0], b.inputs["Emission Strength"])
    b.inputs["Emission Color"].default_value = (1.0, 0.102, 0.014, 1.0)   # #FF5A1F linear
    return m


def _aniso_alu(name, base, rough, aniso, height_img=None, bump_strength=0.0, linear=False):
    m = bpy.data.materials.new(name)
    nt, b = _bsdf(m)
    L = nt.links.new
    b.inputs["Base Color"].default_value = (*base, 1.0)
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Anisotropic"].default_value = aniso
    tg = nt.nodes.new("ShaderNodeTangent")
    if linear:          # can ends are rolled sheet: straight grain, not spun
        tg.direction_type = "UV_MAP"
    else:
        tg.direction_type = "RADIAL"; tg.axis = "Z"
    L(tg.outputs["Tangent"], b.inputs["Tangent"])
    co = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 4000.0
    nz.inputs["Detail"].default_value = 3.0
    L(co.outputs["Object"], nz.inputs["Vector"])
    r = nt.nodes.new("ShaderNodeMapRange")          # fine, narrow roughness variation (no blotches)
    r.inputs["To Min"].default_value = rough * 0.92; r.inputs["To Max"].default_value = rough * 1.08
    L(nz.outputs["Fac"], r.inputs["Value"]); L(r.outputs["Result"], b.inputs["Roughness"])
    if height_img:
        t = nt.nodes.new("ShaderNodeTexImage"); t.image = _img(height_img, "Non-Color")
        L(co.outputs["UV"], t.inputs["Vector"])
        bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = bump_strength
        bp.inputs["Distance"].default_value = 0.0004
        L(t.outputs["Color"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    return m


def build_can_mesh():
    prof = catmull_rom(PROFILE)
    # classify each profile segment: 0 = bottom alu, 1 = print, 2 = lid alu
    top_idx = max(i for i, (r, z) in enumerate(prof) if z <= PRINT_Z[1] and r > 24.0)
    cls = []
    for i in range(len(prof) - 1):
        (r0, z0), (r1, z1) = prof[i], prof[i + 1]
        zm, rm = (z0 + z1) / 2, (r0 + r1) / 2
        if i >= top_idx:
            cls.append(2)
        elif zm >= PRINT_Z[0] and rm > 21.5 and z1 >= z0 - 1e-6:
            cls.append(1)
        else:
            cls.append(0)
    bm = bmesh.new()
    uvl = bm.loops.layers.uv.new("UVMap")
    rings = []
    for (r, z) in prof:
        ring = []
        for s in range(SEG):
            th = 2 * math.pi * s / SEG
            ring.append(bm.verts.new((r * MM * math.cos(th), r * MM * math.sin(th), z * MM)))
        rings.append(ring)
    bm.verts.ensure_lookup_table()
    for i in range(len(prof) - 1):
        for s in range(SEG):
            s2 = (s + 1) % SEG
            vs = [rings[i][s], rings[i][s2], rings[i + 1][s2], rings[i + 1][s]]
            if len(set(vs)) < 4 or prof[i][0] < 1e-6 and prof[i + 1][0] < 1e-6:
                continue
            # skip degenerate quads at the axis (r = 0): make triangles
            if prof[i][0] < 1e-6:
                vs = [rings[i][0], rings[i + 1][s2], rings[i + 1][s]] if False else [rings[i][s], rings[i + 1][s2], rings[i + 1][s]]
            elif prof[i + 1][0] < 1e-6:
                vs = [rings[i][s], rings[i][s2], rings[i + 1][s]]
            try:
                f = bm.faces.new(vs)
            except ValueError:
                continue
            f.material_index = cls[i]
            f.smooth = True
            for lp in f.loops:
                x, y, zc = lp.vert.co
                if cls[i] == 1:
                    th = math.atan2(y, x)                       # -pi..pi ; front (-Y) = -pi/2
                    u = ((th + math.pi / 2) / (2 * math.pi) + 0.5) % 1.0
                    # seam handling: keep each face's u range continuous
                    lp[uvl].uv = (u, (zc / MM - PRINT_Z[0]) / (PRINT_Z[1] - PRINT_Z[0]))
                else:
                    lp[uvl].uv = (0.5 + x / (50 * MM), 0.5 + y / (50 * MM))
            if cls[i] == 1:
                us = [lp[uvl].uv.x for lp in f.loops]
                if max(us) - min(us) > 0.5:
                    for lp in f.loops:
                        if lp[uvl].uv.x < 0.5:
                            lp[uvl].uv.x += 1.0
    # merge the axis rings (r = 0) to single verts
    axis_verts = [v for v in bm.verts if (v.co.x ** 2 + v.co.y ** 2) < 1e-14]
    bmesh.ops.remove_doubles(bm, verts=axis_verts, dist=1e-7)
    me = bpy.data.meshes.new("CAN_Body")
    bm.to_mesh(me); bm.free()
    ob = bpy.data.objects.new("CAN_Body", me)
    return ob


def build_tab():
    """Ring-pull tab: 2D curve (outline + finger hole + rivet hole), extruded 0.3 mm."""
    cu = bpy.data.curves.new("CAN_Tab", "CURVE"); cu.dimensions = "2D"; cu.fill_mode = "BOTH"
    cu.extrude = 0.15 * MM; cu.bevel_depth = 0.07 * MM; cu.bevel_resolution = 2
    def add_loop(pts):
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for p, (x, y) in zip(sp.points, pts):
            p.co = (x * MM, y * MM, 0, 1)
        sp.use_cyclic_u = True
    # outline: nose (y=-5) round to finger-ring end (y=+16.5)
    out = []
    for k in range(64):                      # rounded nose
        t = math.pi + math.pi * k / 63
        out.append((4.2 * math.cos(t), -1.0 + 3.6 * math.sin(t)))
    for k in range(96):                      # wide ring end
        t = math.pi * k / 95
        out.append((6.3 * math.cos(t), 10.2 + 6.4 * math.sin(t)))
    out.reverse()
    add_loop(out)
    add_loop([(4.4 * math.cos(2 * math.pi * k / 72), 10.8 + 4.0 * math.sin(2 * math.pi * k / 72)) for k in range(72)])
    add_loop([(1.35 * math.cos(2 * math.pi * k / 40), 1.0 + 1.35 * math.sin(2 * math.pi * k / 40)) for k in range(40)])
    ob = bpy.data.objects.new("CAN_Tab", cu)
    return ob


def build_tab_hem():
    """Rolled hem round the tab outline and finger hole (real tabs are curled, not cut flat)."""
    cu = bpy.data.curves.new("CAN_Tab_Hem", "CURVE"); cu.dimensions = "3D"
    cu.bevel_depth = 0.32 * MM; cu.bevel_resolution = 3; cu.fill_mode = "FULL"
    def add_loop(pts):
        sp = cu.splines.new("POLY"); sp.points.add(len(pts) - 1)
        for p, (x, y) in zip(sp.points, pts):
            p.co = (x * MM, y * MM, 0.05 * MM, 1)
        sp.use_cyclic_u = True
    out = []
    for k in range(64):
        t = math.pi + math.pi * k / 63
        out.append((3.9 * math.cos(t), -1.0 + 3.3 * math.sin(t)))
    for k in range(96):
        t = math.pi * k / 95
        out.append((6.0 * math.cos(t), 10.2 + 6.1 * math.sin(t)))
    add_loop(out)
    add_loop([(4.7 * math.cos(2 * math.pi * k / 72), 10.8 + 4.3 * math.sin(2 * math.pi * k / 72)) for k in range(72)])
    ob = bpy.data.objects.new("CAN_Tab_Hem", cu)
    ob.scale = (1, 1, 0.65)
    return ob


def build():
    col = bpy.data.collections.get("CAN") or bpy.data.collections.new("CAN")
    if col.name not in bpy.context.scene.collection.children:
        bpy.context.scene.collection.children.link(col)
    can = build_can_mesh(); col.objects.link(can)
    can.data.materials.append(_aniso_alu("MAT_Alu_Bottom", (0.91, 0.92, 0.93), 0.14, 0.3))
    can.data.materials.append(mat_label())
    can.data.materials.append(_aniso_alu("MAT_Alu_Lid", (0.88, 0.89, 0.90), 0.26, 0.3, "lid_height.png", 0.6, linear=True))
    # weighted normals keep the rim/seam crisp under smooth shading
    can.modifiers.new("WeightedNormal", "WEIGHTED_NORMAL")

    tab = build_tab(); col.objects.link(tab)
    tab.location = (0, 0, 129.33 * MM)
    tab.rotation_euler = (math.radians(3.0), 0, 0)      # ring end lifted off the panel, nose down
    tab_m = _aniso_alu("MAT_Tab_Orange", (0.95, 0.16, 0.03), 0.30, 0.3)     # anodised volt orange (linear)
    tb = tab_m.node_tree.nodes["Principled BSDF"]
    tb.inputs["Coat Weight"].default_value = 0.3; tb.inputs["Coat Roughness"].default_value = 0.08
    tb.inputs["Coat Tint"].default_value = (1.0, 0.25, 0.05, 1.0)
    tab.data.materials.append(tab_m)
    hem = build_tab_hem(); col.objects.link(hem); hem.parent = tab
    hem.data.materials.append(tab_m)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=12, radius=1.55 * MM,
                                         location=(0, 1.0 * MM, 129.25 * MM))
    rivet = bpy.context.active_object; rivet.name = "CAN_Rivet"
    rivet.scale = (1, 1, 0.38); rivet.data.materials.append(bpy.data.materials["MAT_Alu_Lid"])
    bpy.ops.object.shade_smooth()
    for o in (rivet,):
        for c in o.users_collection:
            c.objects.unlink(o)
        col.objects.link(o)
    # parent everything to an empty at the can's base centre (for animation later)
    root = bpy.data.objects.new("CAN_Root", None); col.objects.link(root)
    for o in (can, tab, rivet):
        o.parent = root
    return dict(root=root, can=can, tab=tab, rivet=rivet)
