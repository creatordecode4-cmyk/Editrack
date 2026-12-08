"""Shot 12 (f1590-1710, 0:53-0:57) "Packshot".

Locked 85 mm hero on the same pearl podium. Behind the can: giant 3D extruded "MAC" (Orbitron,
italic shear, peach faces / pearl returns), standing on the glossy warm floor ~0.9 m back, softly
lit and thrown out of focus (f/2.8 on the can). Between them: the glowing triple Mach-cone chevron
(the label's graphic, as emissive tubes) draws itself on, then breathes. Letters rise into place
with a stagger. Lower third (podium front + floor) stays clean for the MG tagline
"Break the Barrier.".
"""
import math
import os

import bpy
from mathutils import Vector

import lib
from shots.s10 import POD_H, add_film_solidify, build_podium, can_condensation, closing_look

SHOT = dict(id=12)

FONT = os.path.join(lib.ROOT, "assets", "fonts", "Orbitron-VF.ttf")


def mat_letter_face(name="MAT_S12_LetterFace"):
    m, b = lib._principled(name)
    b.inputs["Base Color"].default_value = (0.86, 0.52, 0.38, 1)     # pearl-peach, softer than the logo
    b.inputs["Roughness"].default_value = 0.32
    b.inputs["Coat Weight"].default_value = 0.6; b.inputs["Coat Roughness"].default_value = 0.08
    b.inputs["Emission Color"].default_value = (1.0, 0.46, 0.28, 1)
    b.inputs["Emission Strength"].default_value = 0.0
    return m


def mat_letter_side(name="MAT_S12_LetterSide"):
    m, b = lib._principled(name)
    b.inputs["Base Color"].default_value = (0.62, 0.55, 0.50, 1)
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.05
    if "Thin Film Thickness" in b.inputs:
        b.inputs["Thin Film Thickness"].default_value = 260.0
    return m


def make_letters(ctx, text="MAC", height=0.26, depth=0.05, y=0.95, shear=0.22, name="SET_S12_MAC"):
    """Extruded Orbitron text standing on the floor, facing the camera (-Y). Converted to a mesh so
    front faces (peach) and returns/bevels (pearl) get separate materials. Returns per-letter objects."""
    font = bpy.data.fonts.load(FONT, check_existing=True)
    letters = []
    # build each letter separately so they can animate with a stagger; measure the full word first
    cu = bpy.data.curves.new(name + "_tmp", "FONT"); cu.body = text; cu.font = font
    cu.size = 1.0; cu.shear = shear; cu.offset = 0.012; cu.align_x = "LEFT"
    tmp = bpy.data.objects.new(name + "_tmp", cu); ctx.sc.collection.objects.link(tmp)
    dg = bpy.context.evaluated_depsgraph_get()
    me = bpy.data.meshes.new_from_object(tmp.evaluated_get(dg))
    xs = [v.co.x for v in me.vertices]; ys = [v.co.y for v in me.vertices]
    word_w, cap_h = max(xs) - min(xs), max(ys) - min(ys)
    bpy.data.meshes.remove(me)
    bpy.data.objects.remove(tmp); bpy.data.curves.remove(cu)
    s = height / cap_h
    face, side = mat_letter_face(), mat_letter_side()
    # per-letter x advance from the font itself (render prefix widths)
    x_cursor = 0.0
    for i, ch in enumerate(text):
        cu = bpy.data.curves.new(f"{name}_{ch}{i}", "FONT"); cu.body = text[: i + 1]; cu.font = font
        cu.size = 1.0; cu.shear = shear; cu.offset = 0.012; cu.align_x = "LEFT"
        cu.extrude = depth / s / 2; cu.bevel_depth = 0.006; cu.bevel_resolution = 2
        o = bpy.data.objects.new(f"{name}_{ch}{i}_tmp", cu); ctx.sc.collection.objects.link(o)
        dg = bpy.context.evaluated_depsgraph_get()
        mesh = bpy.data.meshes.new_from_object(o.evaluated_get(dg))
        bpy.data.objects.remove(o); bpy.data.curves.remove(cu)
        # keep only the last glyph of the prefix (vertices right of the previous prefix's extent)
        import bmesh
        bm = bmesh.new(); bm.from_mesh(mesh)
        if i > 0:
            # islands: delete those whose centre lies left of the cursor
            bm.verts.ensure_lookup_table()
            islands = _islands(bm)
            kill = []
            for isl in islands:
                cx = sum(v.co.x for v in isl) / len(isl)
                if cx < x_cursor:
                    kill.extend(isl)
            bmesh.ops.delete(bm, geom=list(set(kill)), context="VERTS")
        xmax = max(v.co.x for v in bm.verts)
        # material by normal: local +Z = front (faces the camera once stood up)
        bm.normal_update()
        for f in bm.faces:
            f.material_index = 0 if f.normal.z > 0.7 else 1
        bm.to_mesh(mesh); bm.free()
        mesh.materials.append(face); mesh.materials.append(side)
        for p in mesh.polygons:
            p.use_smooth = False
        ob = bpy.data.objects.new(f"{name}_{ch}", mesh); ctx.sc.collection.objects.link(ob)
        # stand up: local Z -> world -Y (front to camera), local Y -> world +Z
        ob.rotation_euler = (math.radians(90), 0, 0)
        ob.scale = (s, s, s)
        ob.location = (-word_w * s / 2, y, 0.0)
        letters.append(ob)
        x_cursor = xmax
    return letters


def _islands(bm):
    seen = set(); out = []
    for v in bm.verts:
        if v.index in seen:
            continue
        stack = [v]; isl = []
        seen.add(v.index)
        while stack:
            a = stack.pop(); isl.append(a)
            for e in a.link_edges:
                b = e.other_vert(a)
                if b.index not in seen:
                    seen.add(b.index); stack.append(b)
        out.append(isl)
    return out


def make_chevrons(ctx, apex=(0.0, 0.33, 0.30), spread=0.62, legs=0.42, n=3, gap=0.022, end_z=0.002, name="FX_S12_Cone"):
    """Triple Mach-cone chevron (Λ) as emissive tubes, nested like the label art. Returns curve data."""
    curves = []
    for k in range(n):
        cu = bpy.data.curves.new(f"{name}{k}", "CURVE"); cu.dimensions = "3D"
        sp = cu.splines.new("POLY"); sp.points.add(2)
        ax, ay, az = apex
        dz = k * gap
        half = math.atan(spread)
        L = (az - dz - end_z) / math.cos(half) if legs is None else legs     # legs end at height end_z
        sp.points[0].co = (ax - L * math.sin(half), ay, az - dz - L * math.cos(half), 1)
        sp.points[1].co = (ax, ay, az - dz, 1)
        sp.points[2].co = (ax + L * math.sin(half), ay, az - dz - L * math.cos(half), 1)
        cu.bevel_depth = 0.0011 * (1.0 - 0.2 * k); cu.bevel_resolution = 2
        o = bpy.data.objects.new(f"{name}{k}", cu); ctx.sc.collection.objects.link(o)
        col = lib.PEACH if k == 0 else (1.0, 0.56, 0.38)
        lib.link(o, lib.mat_emit(f"MAT_{name}{k}", col, 14.0 * (1.0 - 0.30 * k)))
        o.visible_shadow = False
        curves.append(o)
    return curves


def dim_in_reflections(mat, keep=0.35):
    """Glossy rays see the material only `keep` opaque: the giant letters still ground themselves
    with a floor reflection, but the lower third stays calm for the tagline."""
    nt = mat.node_tree
    out = nt.nodes["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    lp = nt.nodes.new("ShaderNodeLightPath")
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = 1.0 - keep
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Glossy Ray"], mul.inputs[0]); nt.links.new(mul.outputs[0], mx.inputs["Fac"])
    nt.links.new(src, mx.inputs[1]); nt.links.new(tr.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])


def mat_glow(name, color, strength, alpha):
    """Soft halo shell around an emissive tube (cheap bloom stand-in: no compositor glare)."""
    m = lib.mat_emit(name, color, strength)
    nt = m.node_tree; out = nt.nodes["Material Output"]
    em = [n for n in nt.nodes if n.bl_idname == "ShaderNodeEmission"][0]
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    mx.inputs["Fac"].default_value = alpha
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(em.outputs[0], mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])
    return m


def _fade_down(mat, z0, z1, power=1.4):
    """Make an emissive material fade to transparent below z1 -> z0 (world z, object at origin):
    the chevron legs dissolve into the air instead of ending in hard floating stubs."""
    nt = mat.node_tree; out = nt.nodes["Material Output"]
    src = out.inputs["Surface"].links[0].from_socket
    tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ")
    mr = nt.nodes.new("ShaderNodeMapRange")
    mr.inputs["From Min"].default_value = z0; mr.inputs["From Max"].default_value = z1
    pw = nt.nodes.new("ShaderNodeMath"); pw.operation = "POWER"; pw.inputs[1].default_value = power
    tr = nt.nodes.new("ShaderNodeBsdfTransparent"); mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(tc.outputs["Object"], sx.inputs[0]); nt.links.new(sx.outputs["Z"], mr.inputs["Value"])
    nt.links.new(mr.outputs["Result"], pw.inputs[0]); nt.links.new(pw.outputs[0], mx.inputs["Fac"])
    nt.links.new(tr.outputs[0], mx.inputs[1]); nt.links.new(src, mx.inputs[2])
    nt.links.new(mx.outputs[0], out.inputs["Surface"])


def make_cone_graphic(ctx, apex_z, y, half_deg, leg_z, n=3, gap=0.016, name="FX_S12_Cone"):
    """Triple Mach-cone chevron (the label art, as glowing peach tubes) floating behind the can:
    apex just above the lid/tab, legs fading out toward `leg_z` (no hard floating ends).
    Each line gets a faint halo tube (bloom stand-in). Returns [(core, halo), ...]."""
    out = []
    h = math.radians(half_deg)
    for k in range(n):
        az = apex_z - k * gap
        L = (az - leg_z) / math.cos(h)
        pts = [(-L * math.sin(h), y, leg_z), (0.0, y, az), (L * math.sin(h), y, leg_z)]
        pair = []
        for kind, bev in (("core", 0.0012 * (1.0 - 0.2 * k)), ("halo", 0.0050 * (1.0 - 0.2 * k))):
            cu = bpy.data.curves.new(f"{name}{k}_{kind}", "CURVE"); cu.dimensions = "3D"
            sp = cu.splines.new("POLY"); sp.points.add(2)
            for i, p in enumerate(pts):
                sp.points[i].co = (*p, 1)
            cu.bevel_depth = bev; cu.bevel_resolution = 2 if kind == "core" else 3
            o = bpy.data.objects.new(f"{name}{k}_{kind}", cu); ctx.sc.collection.objects.link(o)
            col = lib.PEACH if k == 0 else (1.0, 0.56, 0.38)
            if kind == "core":
                m = lib.mat_emit(f"MAT_{name}{k}", col, 14.0 * (1.0 - 0.30 * k))
            else:
                m = mat_glow(f"MAT_{name}{k}_halo", col, 6.0, 0.10)
                o.visible_glossy = False
            _fade_down(m, leg_z, leg_z + 0.45 * (az - leg_z))
            lib.link(o, m)
            o.visible_shadow = False
            pair.append(o)
        out.append(tuple(pair))
    return out


def build(ctx):
    s, e, _ = lib.SHOT_TABLE[12]
    sc = ctx.sc
    closing_look(ctx)
    set_ = build_podium(ctx)
    add_film_solidify(set_["film"])
    can = ctx.can
    can.location = (0, 0, POD_H)
    can_condensation(ctx, seed=41, density=0.7, trails=12, name="FX_S12_Cond")

    # ---- giant MAC behind, standing on the floor, letters rise into place with a stagger.
    # Far enough back (1.9 m) that the can stands INSIDE the A's legs: M-A-C still reads.
    LH = 0.33
    letters = make_letters(ctx, height=LH, depth=0.08, y=1.90)
    for i, ob in enumerate(letters):
        z1 = 0.0
        f0 = s + 2 + i * 5
        lib.key(ob, "location", f0, (ob.location.x, ob.location.y + 0.04, -(LH + 0.08)))   # fully below the floor
        lib.key(ob, "location", f0 + 26, (ob.location.x, ob.location.y - 0.04, z1))
        lib.key(ob, "location", e - 1, (ob.location.x, ob.location.y - 0.045, z1))
    for ob in letters:
        for fc in lib._fcurves(ob.animation_data.action):
            if fc.data_path == "location" and fc.array_index == 2:
                k0 = fc.keyframe_points[0]
                k0.handle_right_type = "FREE"; k0.handle_right = (k0.co[0] + 4, k0.co[1] + 0.14)
    for m in {sl.material for ob in letters for sl in ob.material_slots}:
        dim_in_reflections(m, keep=0.35)
    # soft wash for the letters only (light-linked so the can keeps its approved lighting)
    ld = bpy.data.lights.new("LGT_S12_LetterWash", "AREA"); ld.size = 0.9; ld.size_y = 0.5
    ld.shape = "RECTANGLE"; ld.energy = 26.0; ld.color = (1.0, 0.90, 0.82)
    wash = bpy.data.objects.new("LGT_S12_LetterWash", ld); sc.collection.objects.link(wash)
    wash.location = (-0.40, 1.00, 0.80)
    wash.rotation_euler = (Vector((0, 1.9, 0.14)) - wash.location).to_track_quat("-Z", "Y").to_euler()
    wash.visible_camera = False
    col = bpy.data.collections.new("LGT_S12_LetterWash_Receivers")
    for ob in letters:
        col.objects.link(ob)
    wash.light_linking.receiver_collection = col
    # peach kicker from behind-right: rims on the letter returns
    lk = bpy.data.lights.new("LGT_S12_LetterRim", "AREA"); lk.size = 0.4; lk.energy = 24.0; lk.color = lib.PEACH
    rim = bpy.data.objects.new("LGT_S12_LetterRim", lk); sc.collection.objects.link(rim)
    rim.location = (0.80, 2.25, 0.45)
    rim.rotation_euler = (Vector((0, 1.9, 0.14)) - rim.location).to_track_quat("-Z", "Y").to_euler()
    rim.visible_camera = False
    rim.light_linking.receiver_collection = col

    # ---- glowing Mach-cone graphic between can and letters: draws on from the apex, flashes,
    # then breathes. Apex just above the lid/tab, legs dissolve toward the podium top.
    cones = make_cone_graphic(ctx, apex_z=POD_H + 0.172, y=0.30, half_deg=32.0, leg_z=POD_H - 0.01)
    for k, pair in enumerate(cones):
        f0 = s + 6 + k * 4
        for o in pair:
            cu = o.data
            cu.bevel_factor_start = 0.5; cu.bevel_factor_end = 0.5     # grow out from the apex both ways
            cu.keyframe_insert("bevel_factor_start", frame=f0); cu.keyframe_insert("bevel_factor_end", frame=f0)
            cu.bevel_factor_start = 0.0; cu.bevel_factor_end = 1.0
            cu.keyframe_insert("bevel_factor_start", frame=f0 + 22); cu.keyframe_insert("bevel_factor_end", frame=f0 + 22)
            em = [n for n in o.active_material.node_tree.nodes if n.bl_idname == "ShaderNodeEmission"][0].inputs["Strength"]
            base = em.default_value
            for f, kk in ((f0, 2.2), (f0 + 10, 1.4), (f0 + 26, 1.0), (s + 70, 1.15), (e - 1, 1.0)):
                em.default_value = base * kk; em.keyframe_insert("default_value", frame=f)

    # ---- locked 85 mm at the can's upper third, aimed low: can + podium fill v 0.24-0.88, the
    # letters tower over the can (top ~0.96), the bottom ~24% (floor in front of the podium,
    # only dim/soft reflections) stays clean for the tagline "Break the Barrier.".
    cam, aim = lib.camera_rig(ctx, lens=85.0, fstop=2.8)
    cam.data.clip_start = 0.05
    cam.location = (0.0, -1.30, POD_H + 0.070)
    aim.location = (0.0, 0.0, POD_H + 0.025)
    cam.data.shift_y = 0.0
