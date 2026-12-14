"""Shot 12 (f1590-1710, 0:53-0:57) "Packshot".

Locked 85 mm hero on the same pearl podium. Behind the can: giant 3D extruded "MAC" (Orbitron,
italic shear) built as FACE-LIT CHANNEL LETTERS (opal acrylic faces glowing an even #FAA488 -> #FFDCBA
gradient, satin pearl-metal returns), standing on the glossy warm floor 1.9 m behind the can. Fix item 21:
the lens is stopped down (f/22, focus a hair behind the can front) so the letters read crisply while the
can stays tack-sharp; the glow is the letters' own clean, even face light (no halo shells / bloom).
Between can and letters: the triple Mach-cone chevron as a REAL freestanding LED-neon sculpture
(fx/neon_tube.py): 5 mm milky tubes with filleted bends whose legs run down to two anodised-peach foot rails on
the floor. The tube emission is the light source: it lights the floor, the podium's wet top and glints on
the can's rim / chime. The light runs down the tubes from the apex, then holds. Letters rise into place
with a stagger and switch on after landing. Lower third (podium front + floor) stays clean for the MG
tagline "Break the Barrier.".
"""
import math
import os

import bpy
from mathutils import Vector

import lib
from fx import neon_tube
from shots.s10 import POD_H, add_film_solidify, build_podium, can_condensation, closing_look, p4_rig, wet_read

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
    b.inputs["Base Color"].default_value = (0.47, 0.41, 0.37, 1)     # darker returns: the lit faces read as the light
    b.inputs["Roughness"].default_value = 0.22
    b.inputs["Coat Weight"].default_value = 1.0; b.inputs["Coat Roughness"].default_value = 0.05
    if "Thin Film Thickness" in b.inputs:
        b.inputs["Thin Film Thickness"].default_value = 260.0
    return m


def make_letters(ctx, text="MAC", height=0.26, depth=0.05, y=0.95, shear=0.22, name="SET_S12_MAC", face_fn=None):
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
    face = face_fn(cap_h) if face_fn else mat_letter_face()
    side = mat_letter_side()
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


FACE_BOTTOM = (0.955, 0.373, 0.246)     # #FAA488 (linear)
FACE_TOP = (1.0, 0.716, 0.491)          # #FFDCBA (linear)
NEON_COL = (1.0, 0.42, 0.24)            # saturated peach LED-neon: body reads #FAA488, only the thin core clips cream


def _env(name, default):
    v = os.environ.get(name)
    return type(default)(v) if v is not None else default


def make_neon_chevron(ctx, apex_z, y, half_deg, foot_z=0.011, radius=0.0024, dy=0.009,
                      strength=8.0, name="FX_S12_Neon"):
    """Triple Mach-cone fan as a freestanding LED-neon sculpture. Each tube k is a filleted chevron with its
    apex apex_z[k] HIDDEN BEHIND THE CAN (the can is the cone's nose), legs at half-angle half_deg[k] running
    straight down to the floor. Tubes sit dy apart in depth so the legs pass behind one another without
    touching where they cross (also behind the can). Two low anodised-peach foot rails take the legs.
    Returns (tubes, [(run, gain)])."""
    coll = ctx.sc.collection
    n = len(apex_z)
    tubes, socks, feet_x = [], [], []
    for k in range(n):
        az, h, yk = apex_z[k], math.radians(half_deg[k]), y + dy * k
        dx = (az - foot_z) * math.tan(h)
        pts = neon_tube.neon_path([(-dx, yk, foot_z), (0.0, yk, az), (dx, yk, foot_z)], fillet=0.010)
        m, run, gain = neon_tube.mat_neon(f"MAT_{name}{k}", NEON_COL, strength * (1.0 - 0.10 * k), az,
                                          floor_front=(-0.20, -0.04, _env("MAC_S12_NKEEP", 0.08)),
                                          core=_env("MAC_S12_NCORE", 0.30))
        o = neon_tube.build_tube(coll, f"{name}{k}", pts, radius * (1.0 - 0.06 * k), m)
        tubes.append(o); socks.append((run, gain)); feet_x.append(dx)
    # two low foot rails (electrode housings) the legs plug into
    fm = lib.mat_simple("MAT_S12_NeonFoot", lib.TAB_TINT, rough=0.30, metallic=1.0)   # anodised peach, like the tab
    x0, x1 = min(feet_x) - 0.012, max(feet_x) + 0.012
    yc, dpt = y + dy * (n - 1) / 2, dy * (n - 1) + 0.016
    for sgn in (-1, 1):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sgn * (x0 + x1) / 2, yc, foot_z * 0.5))
        b = bpy.context.active_object; b.name = f"{name}_Foot{'L' if sgn < 0 else 'R'}"
        b.scale = (x1 - x0, dpt, foot_z)
        bpy.ops.object.transform_apply(scale=True)
        bv = b.modifiers.new("bevel", "BEVEL"); bv.width = 0.0035; bv.segments = 4
        b.data.shade_smooth()
        lib.link(b, fm)
    return tubes, socks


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
    face_gain = []

    def face_fn(cap_h):
        m, g = neon_tube.mat_channel_face("MAT_S12_LetterFace", FACE_BOTTOM, FACE_TOP, 0.0, cap_h,
                                          _env("MAC_S12_FACE", 1.1))
        face_gain.append(g)
        return m
    letters = make_letters(ctx, height=LH, depth=0.08, y=1.90, face_fn=face_fn)
    # Critique fix: NO rise through the solid floor. The letters stand on the floor from the first frame
    # (an unlit sign) and are revealed by their face LEDs switching on (below). A slow 4 cm push-in over
    # the whole shot keeps the end of the shot alive and lands on the old resting position (BG alignment).
    for ob in letters:
        x, y0 = ob.location.x, ob.location.y
        lib.key(ob, "location", s, (x, y0 - 0.005, 0.0))
        lib.key(ob, "location", e - 1, (x, y0 - 0.045, 0.0))
        for fc in lib._fcurves(ob.animation_data.action):
            for kp in fc.keyframe_points:
                kp.interpolation = "BEZIER"
                kp.handle_left_type = kp.handle_right_type = "VECTOR"   # near-linear drift, no settle stop
    for m in {sl.material for ob in letters for sl in ob.material_slots}:
        dim_in_reflections(m, keep=0.35)
    # soft wash for the letters only (light-linked so the can keeps its approved lighting)
    ld = bpy.data.lights.new("LGT_S12_LetterWash", "AREA"); ld.size = 0.9; ld.size_y = 0.5
    ld.shape = "RECTANGLE"; ld.energy = _env("MAC_S12_WASH", 6.0); ld.color = (1.0, 0.90, 0.82)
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

    # letters switch on (face LEDs) one after another, stagger 5 f, a smooth 12 f ramp, then steady.
    # Starts on beat 88 (f1598.5), with the BG portal reveals (f1592 -> f1618).
    for i, ob in enumerate(letters):
        fl = s + 9 + i * 5
        for f, v in ((fl, 0.0), (fl + 12, 1.0)):
            ob["glow"] = v; ob.keyframe_insert('["glow"]', frame=f)

    # ---- the Mach-cone as a real LED-neon sculpture between can and letters. Critique fix: every apex
    # is HIDDEN BEHIND THE CAN (<= POD_H + 0.125 at y 0.14 projects >= ~20 px below the chime at 960), so
    # the three shock lines fan out from behind the can's shoulders (the can is the cone's nose) and no
    # tube touches the tab / lid / chime. Light is already running down from behind the can on the cut,
    # staggered 3 f per tube, then holds steady.
    NEON_Y = _env("MAC_S12_NY", 0.14)
    APEX = (POD_H + _env("MAC_S12_APEX", 0.122),) * 3
    HALF = (34.0, 42.0, 50.0)
    tubes, socks = make_neon_chevron(ctx, apex_z=APEX, y=NEON_Y, half_deg=HALF,
                                     strength=_env("MAC_S12_NEON", 8.0))
    for k, (run, gain) in enumerate(socks):
        f0 = s - 12 + k * 3
        neon_tube.key_socket(run, ((f0, APEX[k] + 0.03), (f0 + 20, -0.04)))
        neon_tube.key_socket(gain, ((f0, 1.0), (f0 + 20, 1.10), (f0 + 34, 1.0)))

    # ---- locked 85 mm at the can's upper third, aimed low: can + podium fill v 0.24-0.88, the
    # letters tower over the can (top ~0.96), the bottom ~24% (floor in front of the podium,
    # only dim/soft reflections) stays clean for the tagline "Break the Barrier.".
    # Fix item 21: stopped down to f/22 and focused a hair behind the can's front face (1.40 m;
    # the label at 1.27 m stays < 1 px soft at 960) so the giant letters 3.2 m away resolve crisply
    # (blur circle ~3 px at 960 instead of ~34 px at f/2.8) while still sitting just behind the focus.
    cam, aim = lib.camera_rig(ctx, lens=85.0, fstop=_env("MAC_S12_FSTOP", 22.0))
    cam.data.clip_start = 0.05
    cam.location = (0.0, -1.30, POD_H + 0.070)
    # a slow packshot creep (3 cm over the shot, constant speed) so the hold after f1640 is not frozen
    lib.key(cam, "location", s, (0.0, -1.315, POD_H + 0.070), interp="LINEAR")
    lib.key(cam, "location", e - 1, (0.0, -1.285, POD_H + 0.070), interp="LINEAR")
    aim.location = (0.0, 0.0, POD_H + 0.025)
    cam.data.shift_y = 0.0
    cam.data.dof.focus_object = None
    cam.data.dof.focus_distance = _env("MAC_S12_FOCUS", 1.40)
    # Phase 4 item 25 (client: remove the background blur): the remaining softness was the lens itself. At 85 mm,
    # f/22 focused at 1.40 m the far limit of acceptable sharpness is ~1.6 m, so the letters (3.2 m) still blurred
    # ~4 px at 960 and the cove wall (~4 m) ~6 px; no f-stop holds the can front (1.27 m) AND the wall to 1 px
    # (f/32 would still leave the wall ~5 px, and diffraction would soften the can). Nothing else blurs the
    # plate: no volume / haze, no compositor, the letters / reveals / world glow are sharp-edged or smooth by
    # design. So the packshot is rendered the way a real one is delivered: FOCUS-STACKED, i.e. no lens blur,
    # everything from the can to the wall in focus (MAC_S12_DOF=1 restores the single-focus f/22 lens).
    cam.data.dof.use_dof = bool(_env("MAC_S12_DOF", 0))

    # ---- phase 4 (item 23): big soft key upper-left, peach rims behind (and in the water on the can), one long
    # strip camera-right; the wet top reads deeper (shared with shot 10)
    p4_rig(ctx, (0.0, -1.30, POD_H + 0.070), (0.0, 0.0, POD_H + 0.067), **P4_S12,
           rim_extra=[o for o in bpy.data.objects if o.name.startswith("FX_S12_Cond")])
    wet_read()


P4_S12 = dict(key=dict(gain=1.0, can_gain=1.0), rims=dict(), strip=dict(side=0.9, front=0.6))
