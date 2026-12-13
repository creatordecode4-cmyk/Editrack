"""Shared toolkit for the Phase 2 animatic (and later the final shots).

Every shot lives in anim/shots/sNN.py and exposes:
    SHOT = dict(id=N, start=<global start frame>, end=<global end frame, exclusive>, name="...")
    def build(ctx): ...   # animate the scene with keyframes in GLOBAL frame numbers [start, end)
Run:  python3 anim/run_shot.py --shot 5 --stills 365 400 470     (test stills)
      python3 anim/run_shot.py --shot 5 --render                 (all frames, resumable)

Look = the client-approved LIGHT look (pearl-grey can, peach logo, warm taupe studio, glossy warm floor).
Units: metres. Can: origin at the base centre, height 0.134, radius 0.0265, axis +Z. 30 fps.
"""
import math
import os

import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE_BLEND = os.path.join(ROOT, "blend", "studio_light_base.blend")
FRAMES_DIR = os.path.join(ROOT, "renders", "animatic", "frames")
STILLS_DIR = os.path.join(ROOT, "renders", "animatic", "stills")
FPS = 30
CAN_H = 0.134
CAN_R = 0.0265

# global shot table (frames, 30 fps): matches the brief's timing
SHOT_TABLE = {
    1: (0, 90, "Droplet tink"),         2: (90, 210, "Macro glide + mist"),
    3: (210, 300, "Tab opens, pssht"),  4: (300, 360, "Charge"),
    5: (360, 480, "SONIC BOOM launch"), 6: (480, 660, "Spiral + liquid helix"),
    7: (660, 810, "Ice shatter"),       8: (810, 990, "Beat cuts"),
    9: (990, 1200, "Liquid wave surf"), 10: (1200, 1410, "Landing on podium"),
    11: (1410, 1590, "Turntable"),      12: (1590, 1710, "Packshot"),
    13: (1710, 1800, "End card plate"),
}

# Light-look palette (linear RGB) for anything a shot adds
TAUPE_CENTER = (0.33, 0.20, 0.15)
TAUPE_EDGE = (0.085, 0.075, 0.072)
PEACH = (1.0, 0.48, 0.30)
VOLT = (1.0, 0.102, 0.014)       # #FF5A1F
AMBER = (1.0, 0.434, 0.015)      # #FFB020


class Ctx:
    """Handles a shot needs. Everything is already in the scene after open_base()."""

    def __init__(self):
        self.sc = bpy.context.scene
        self.can = bpy.data.objects["CAN_Root"]          # animate THIS (children: body, tab, rivet)
        self.body = bpy.data.objects["CAN_Body"]
        self.tab = bpy.data.objects["CAN_Tab"]
        self.cam = bpy.data.objects["CAM_Main"]
        self.floor = bpy.data.objects["SET_Floor"]
        self.lights = [o for o in bpy.data.objects if o.name.startswith("LGT_")]
        self.rig = None


def open_base():
    """Open the approved light-look studio and convert it into an animation-ready set."""
    bpy.ops.wm.open_mainfile(filepath=BASE_BLEND)
    sc = bpy.context.scene
    sc.render.fps = FPS
    # The close emissive backdrop plane only works for the locked hero angle: hide it and
    # paint the same taupe falloff into the WORLD for camera rays (screen-space radial glow),
    # so orbits / fly-throughs keep the look from any angle.
    bd = bpy.data.objects.get("SET_Backdrop")
    if bd:
        bd.hide_render = True; bd.hide_viewport = True
    _world_light_look(sc)
    _tab_geometry()                                        # real 202-end stay-on tab (shape/size/rivet)
    _tab_metal()                                           # ring-pull = brushed anodised aluminium
    fl = bpy.data.objects["SET_Floor"]
    fl.scale = (12, 12, 1)                                 # 48 m glossy table, horizon falls into world
    ctx = Ctx()
    return ctx


def _world_light_look(sc):
    nt = sc.world.node_tree
    out = [n for n in nt.nodes if n.bl_idname == "ShaderNodeOutputWorld"][0]
    mix = out.inputs["Surface"].links[0].from_node            # existing camera-ray mix (black for camera)
    black = [n for n in nt.nodes if n.bl_idname == "ShaderNodeBackground"
             and tuple(n.inputs["Color"].default_value)[:3] == (0, 0, 0)][0]
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (-0.62, -0.55, 0)   # glow centre slightly right of frame centre
    mp.inputs["Scale"].default_value = (1.1, 1.6, 1)
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*TAUPE_EDGE, 1)
    rp.color_ramp.elements[1].position = 1.0; rp.color_ramp.elements[1].color = (*TAUPE_CENTER, 1)
    nt.links.new(tc.outputs["Window"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
    nt.links.new(gr.outputs["Color"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], black.inputs["Color"])
    black.inputs["Strength"].default_value = 1.0
    # camera AND glossy rays see the taupe set (floor reflections stay warm); diffuse keeps the soft HDRI
    lp = [n for n in nt.nodes if n.bl_idname == "ShaderNodeLightPath"][0]
    mx = nt.nodes.new("ShaderNodeMath"); mx.operation = "MAXIMUM"
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0]); nt.links.new(lp.outputs["Is Glossy Ray"], mx.inputs[1])
    nt.links.new(mx.outputs[0], mix.inputs["Fac"])


# Ring-pull tab look (fix): the base blend's MAT_Tab_Orange (saturated volt orange + orange-tinted coat)
# read as pink plastic under PBR Neutral. Real tabs are stamped aluminium sheet: fully metallic, linear
# grain along the tab's long axis, a thin clear anodic layer that tints the reflection a soft peach.
TAB_TINT = (0.70, 0.40, 0.27)      # linear F0 ~ sRGB (218,170,143): #F2A27F hue, sat ~0.35, a touch darker so it reads metal


def _tab_geometry():
    """Rebuild the ring-pull as a real 202-end stay-on tab (phase 3, shot 1 fix item 11).

    Only the curve/mesh DATA changes: CAN_Tab / CAN_Tab_Hem / CAN_Rivet keep their names, pivots, locations,
    rotations, parents and material slots (the tab still levers about its origin; shots 3-13 animate it
    unchanged). Tab-local metres, rivet centre (0, 0.001), nose toward -Y (over the score), finger end +Y.
      * 20.2 mm long x 12.0 mm wide (rivet 5.4 mm from the nose), nose 8.2 mm wide: 202-end SOT proportion
      * 0.30 mm sheet (was 0.44) with a 0.44 mm round curl rolled under the outer edge and the finger hole
      * wide D-shaped finger hole 8.8 x 7.2 mm (was an 8.8 mm circle), flat web toward the rivet
      * U-shaped hinge lance around the rivet island, open toward the finger hole (what lets a real tab lever)
      * low embossed stiffening bead around the nose half
      * rivet = staked button 3.0 mm with a rolled lip and a coined dimple (was a squashed sphere)."""
    import numpy as np
    tab = bpy.data.objects.get("CAN_Tab")
    hem = bpy.data.objects.get("CAN_Tab_Hem")
    if tab is None or tab.type != "CURVE":
        return

    def smooth(t):
        return t * t * (3 - 2 * t)

    def outline(n_arc=56, n_side=24):
        pts = []
        cy0, a0 = -0.0003, 0.0041                        # nose arc (tip y -0.0044)
        cy1, a1 = 0.0098, 0.0060                         # finger-end arc (end y +0.0158)
        for i in range(n_arc):                           # nose: left -> tip -> right
            ph = math.pi + math.pi * i / n_arc
            pts.append((a0 * math.cos(ph), cy0 + a0 * math.sin(ph)))
        for i in range(n_side):                          # right flank, flaring
            t = i / n_side
            pts.append((a0 + (a1 - a0) * smooth(t), cy0 + (cy1 - cy0) * t))
        for i in range(n_arc):                           # finger end: right -> top -> left
            ph = math.pi * i / n_arc
            pts.append((a1 * math.cos(ph), cy1 + a1 * math.sin(ph)))
        for i in range(n_side):                          # left flank
            t = i / n_side
            pts.append((-(a1 + (a0 - a1) * smooth(t)), cy1 + (cy0 - cy1) * t))
        return pts

    def finger_hole(n=96, cx=0.0, cy=0.0098, ax=0.0044, ay=0.0038, y_web=0.0063, k=0.00035):
        pts = []
        for i in range(n):
            th = 2 * math.pi * i / n
            c, s = math.cos(th), math.sin(th)
            re = 1.0 / math.sqrt((c / ax) ** 2 + (s / ay) ** 2)
            d = (cy - y_web) / -s if s < -1e-6 else 1.0
            r = -k * math.log(math.exp(-re / k) + math.exp(-d / k))     # soft-min: rounded D corners
            pts.append((cx + r * c, cy + r * s))
        return pts

    def circle(cx, cy, r, n):
        return [(cx + r * math.cos(2 * math.pi * i / n), cy + r * math.sin(2 * math.pi * i / n)) for i in range(n)]

    def offset(pts, d):
        """Offset a closed CCW polyline by d (+ = outward)."""
        P = np.array(pts); n = len(P)
        T = np.roll(P, -1, 0) - np.roll(P, 1, 0)
        T /= np.linalg.norm(T, axis=1)[:, None]
        Nn = np.stack([T[:, 1], -T[:, 0]], 1)
        return [tuple(p) for p in P + Nn * d]

    def slit(cx=0.0, cy=0.001, R=0.0023, w=0.00022, a0=160.0, a1=380.0, leg=0.0008, n=44):
        """Closed thin loop around a U-shaped centre line (round caps)."""
        cl = [(cx + R * math.cos(math.radians(a0 + (a1 - a0) * i / n)),
               cy + R * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)]
        e0, e1 = cl[0], cl[-1]
        cl = [(e0[0], e0[1] + leg * (1 - j / 4)) for j in range(4)] + cl + [(e1[0], e1[1] + leg * j / 4) for j in range(1, 5)]
        P = np.array(cl)
        T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None]
        Nn = np.stack([T[:, 1], -T[:, 0]], 1)
        h = w / 2
        right = P + Nn * h; left = P - Nn * h
        loop = [tuple(p) for p in right]
        t_end = T[-1]; n_end = Nn[-1]
        for j in range(1, 8):                                    # cap at the end
            a = math.pi * j / 8
            v = n_end * math.cos(a) + t_end * math.sin(a)
            loop.append(tuple(P[-1] + v * h))
        loop += [tuple(p) for p in left[::-1]]
        t0 = -T[0]; n0 = -Nn[0]
        for j in range(1, 8):
            a = math.pi * j / 8
            v = n0 * math.cos(a) + t0 * math.sin(a)
            loop.append(tuple(P[0] + v * h))
        return loop

    def set_splines(cu, loops, z=0.0, radii=None, cyclic=None):
        cu.splines.clear()
        for k, lp in enumerate(loops):
            sp = cu.splines.new("POLY")
            sp.points.add(len(lp) - 1)
            for i, p in enumerate(lp):
                sp.points[i].co = (p[0], p[1], p[2] if len(p) > 2 else z, 1.0)
                if radii and radii[k] is not None:
                    sp.points[i].radius = radii[k][i]
            sp.use_cyclic_u = True if cyclic is None else cyclic[k]

    out = outline()
    fh = finger_hole()
    cu = tab.data
    set_splines(cu, [out, fh, circle(0.0, 0.001, 0.0012, 40), slit()])
    cu.extrude = 0.00011                  # 0.22 mm + bevel -> 0.30 mm sheet
    cu.bevel_depth = 0.00004; cu.bevel_resolution = 2
    if hem is not None and hem.type == "CURVE":
        hem.scale = (1.0, 1.0, 1.0)                      # round curl (was squashed to 0.65)
        hc = hem.data
        hc.bevel_depth = 0.00022; hc.bevel_resolution = 3
        hc.use_fill_caps = True
        # emboss bead: around the nose only, ~1 mm inside the edge, tapering into the sheet at its ends
        rib = []
        n = 40
        for i in range(n + 1):
            ph = math.radians(205 + 130 * i / n)         # 205 -> 335 deg about the nose arc centre (nose half)
            rib.append((0.0031 * math.cos(ph), -0.0003 + 0.0031 * math.sin(ph) * 1.02, 0.0001))
        rr = [0.75 * min(1.0, 4 * min(i, n - i) / n) for i in range(n + 1)]
        # the curl is rolled UNDER the sheet edge: its top flush with the sheet top (r 0.22 mm, centre 0.07 mm
        # below mid-plane, 0.17 mm inside the edge) -> the flat top rolls over into one rounded edge with one
        # highlight; the sheet's own bevelled edge is swallowed (no stacked contour lines)
        set_splines(hc, [offset(out, -0.00017), offset(fh, 0.00017), rib], z=-0.00007,
                    radii=[None, None, rr], cyclic=[True, True, False])
    # staked rivet button (object keeps loc/rot/scale; mesh z divided by its 0.38 z-scale)
    rv = bpy.data.objects.get("CAN_Rivet")
    if rv is not None and rv.type == "MESH":
        import bmesh
        sz = rv.scale.z or 1.0
        prof = [(0.0, 0.00047), (0.00025, 0.000485), (0.00045, 0.00052), (0.0008, 0.00053), (0.00112, 0.00051),
                (0.00132, 0.00046), (0.00144, 0.00038), (0.0015, 0.0003), (0.00147, 0.00024), (0.00135, 0.00021),
                (0.00115, 0.0002), (0.00112, -0.00035), (0.0, -0.00035)]
        bm = bmesh.new()
        seg = 48
        rings = []
        for (r, z) in prof:
            ring = []
            for i in range(seg):
                a = 2 * math.pi * i / seg
                ring.append(bm.verts.new((r * math.cos(a), r * math.sin(a), z / sz)) if r > 0 else None)
            rings.append(ring)
        top = bm.verts.new((0, 0, prof[0][1] / sz)); bot = bm.verts.new((0, 0, prof[-1][1] / sz))
        rings[0] = [top] * seg; rings[-1] = [bot] * seg
        for j in range(len(rings) - 1):
            for i in range(seg):
                a, b = rings[j][i], rings[j][(i + 1) % seg]
                c, d = rings[j + 1][(i + 1) % seg], rings[j + 1][i]
                vs = [a, d, c, b]
                uniq = []
                for v in vs:
                    if v not in uniq:
                        uniq.append(v)
                if len(uniq) >= 3:
                    bm.faces.new(uniq)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces[:])
        me = rv.data
        bm.to_mesh(me); bm.free()
        me.shade_smooth()
        me.update()


def _tab_metal(ctx=None):
    tab = bpy.data.objects.get("CAN_Tab")
    if tab is None:
        return None
    m = bpy.data.materials.new("MAT_Tab_AnodisedAlu"); m.use_nodes = True
    nt = m.node_tree; L = nt.links.new
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (*TAB_TINT, 1)          # metal F0 = the anodised tint
    b.inputs["Metallic"].default_value = 1.0
    b.inputs["Specular Tint"].default_value = (1, 1, 1, 1)
    b.inputs["Anisotropic"].default_value = 0.6
    b.inputs["Coat Weight"].default_value = 0.12                    # clear oxide layer, NOT tinted
    b.inputs["Coat Roughness"].default_value = 0.18
    b.inputs["Coat Tint"].default_value = (1, 1, 1, 1)
    # brushing direction = tab's local +Y (long axis), carried to world space so it follows the animation
    ax = nt.nodes.new("ShaderNodeCombineXYZ"); ax.inputs["Y"].default_value = 1.0
    vt = nt.nodes.new("ShaderNodeVectorTransform")
    vt.vector_type = "VECTOR"; vt.convert_from = "OBJECT"; vt.convert_to = "WORLD"
    L(ax.outputs["Vector"], vt.inputs["Vector"]); L(vt.outputs["Vector"], b.inputs["Tangent"])
    # fine brush streaks: noise squashed across the grain (~0.2 mm lines), long along it
    co = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (5000.0, 60.0, 5000.0)
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.0
    nz.inputs["Detail"].default_value = 4.0; nz.inputs["Roughness"].default_value = 0.6
    L(co.outputs["Object"], mp.inputs["Vector"]); L(mp.outputs["Vector"], nz.inputs["Vector"])
    rr = nt.nodes.new("ShaderNodeMapRange")
    rr.inputs["To Min"].default_value = 0.26; rr.inputs["To Max"].default_value = 0.36
    L(nz.outputs["Fac"], rr.inputs["Value"]); L(rr.outputs["Result"], b.inputs["Roughness"])
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.06
    bp.inputs["Distance"].default_value = 0.00002
    L(nz.outputs["Fac"], bp.inputs["Height"]); L(bp.outputs["Normal"], b.inputs["Normal"])
    for name in ("CAN_Tab", "CAN_Tab_Hem"):                         # hem/curl keeps its geometry
        o = bpy.data.objects.get(name)
        if o is not None:
            o.data.materials.clear(); o.data.materials.append(m)
    return m


# ------------------------------------------------------------------ rig / camera helpers
def lights_follow(ctx, target=None):
    """Parent the whole light rig (+ overhead card) to an empty that copies the can's location,
    so the can stays lit when it flies. Call once if the can leaves the origin."""
    target = target or ctx.can
    rig = bpy.data.objects.new("RIG_Lights", None); ctx.sc.collection.objects.link(rig)
    for o in ctx.lights + [bpy.data.objects["SET_Card_Overhead"]]:
        mw = o.matrix_world.copy(); o.parent = rig; o.matrix_world = mw
    c = rig.constraints.new("COPY_LOCATION"); c.target = target
    ctx.rig = rig
    return rig


def camera_rig(ctx, lens=85.0, fstop=4.0, track=None):
    """Return (camera, aim_empty). Camera tracks the aim empty; keyframe both. DOF focuses on the aim."""
    cam = ctx.cam
    cam.constraints.clear()
    aim = bpy.data.objects.new("CAM_Aim", None); ctx.sc.collection.objects.link(aim)
    aim.location = (0, 0, CAN_H / 2)
    if track is not None:
        aim.parent = track
    c = cam.constraints.new("TRACK_TO"); c.target = aim; c.track_axis = "TRACK_NEGATIVE_Z"; c.up_axis = "UP_Y"
    cam.data.lens = lens
    cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = fstop
    cam.data.dof.focus_object = aim
    return cam, aim


def key(obj, path, frame, value, interp=None):
    """Keyframe obj.<path> = value at a GLOBAL frame. interp: 'LINEAR', 'CONSTANT', 'BEZIER' (default)."""
    setattr(obj, path, value)
    obj.keyframe_insert(path, frame=frame)
    if interp:
        set_interp(obj, interp, path)


def set_interp(obj_or_id, interp, path=None):
    ad = obj_or_id.animation_data
    if not ad or not ad.action:
        return
    for fc in _fcurves(ad.action):
        if path is None or fc.data_path == path:
            for kp in fc.keyframe_points:
                kp.interpolation = interp


def _fcurves(action):
    """Blender 5.x slotted actions: walk layers/strips/channelbags; fall back to action.fcurves."""
    try:
        out = []
        for layer in action.layers:
            for strip in layer.strips:
                for cb in strip.channelbags:
                    out.extend(cb.fcurves)
        return out
    except AttributeError:
        return list(action.fcurves)


def shake(obj, start, end, amp=0.004, freq=1.0, seed=0):
    """Add handheld/impact shake via an F-curve noise modifier on location (keys at start/end)."""
    for f in (start, end):
        obj.keyframe_insert("location", frame=f)
    for fc in _fcurves(obj.animation_data.action):
        if fc.data_path == "location":
            m = fc.modifiers.new("NOISE"); m.strength = amp * 2; m.scale = max(1.0, 10.0 / freq)
            m.phase = seed * 7 + fc.array_index * 13
            m.use_restricted_range = True; m.frame_start = start; m.frame_end = end
            m.blend_in = 1; m.blend_out = 2


# ------------------------------------------------------------------ materials
def _principled(name):
    m = bpy.data.materials.new(name); m.use_nodes = True
    return m, m.node_tree.nodes["Principled BSDF"]


def mat_water(name="MAT_Water"):
    m, b = _principled(name)
    b.inputs["Base Color"].default_value = (1, 1, 1, 1); b.inputs["Roughness"].default_value = 0.02
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.33
    return m


def mat_liquid(name="MAT_Liquid"):
    """Orange-amber citrus drink: transmissive with volume absorption (reads amber when thick)."""
    m, b = _principled(name)
    b.inputs["Base Color"].default_value = (1.0, 0.45, 0.12, 1); b.inputs["Roughness"].default_value = 0.03
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.34
    nt = m.node_tree
    va = nt.nodes.new("ShaderNodeVolumeAbsorption")
    va.inputs["Color"].default_value = (1.0, 0.42, 0.10, 1); va.inputs["Density"].default_value = 18.0
    nt.links.new(va.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    return m


def mat_ice(name="MAT_Ice"):
    m, b = _principled(name)
    b.inputs["Base Color"].default_value = (0.95, 0.98, 1.0, 1); b.inputs["Roughness"].default_value = 0.08
    b.inputs["Transmission Weight"].default_value = 1.0; b.inputs["IOR"].default_value = 1.31
    nt = m.node_tree
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 60; nz.inputs["Detail"].default_value = 6
    bump = nt.nodes.new("ShaderNodeBump"); bump.inputs["Strength"].default_value = 0.25
    nt.links.new(nz.outputs["Fac"], bump.inputs["Height"]); nt.links.new(bump.outputs["Normal"], b.inputs["Normal"])
    return m


def mat_vapor(name="MAT_Vapor", density=2.0, color=(1, 1, 1)):
    """White vapour / mist volume (use on a closed mesh: cone, sphere, cube)."""
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    pv = nt.nodes.new("ShaderNodePrincipledVolume")
    pv.inputs["Color"].default_value = (*color, 1); pv.inputs["Density"].default_value = density
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 8; nz.inputs["Detail"].default_value = 4
    mul = nt.nodes.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.inputs[1].default_value = density
    nt.links.new(nz.outputs["Fac"], mul.inputs[0]); nt.links.new(mul.outputs[0], pv.inputs["Density"])
    nt.links.new(pv.outputs[0], nt.nodes["Material Output"].inputs["Volume"])
    return m


def mat_glass_refract(name="MAT_Shock"):
    """Thin refractive shell for shockwave rings (distorts what is behind)."""
    m, b = _principled(name)
    b.inputs["Roughness"].default_value = 0.0; b.inputs["Transmission Weight"].default_value = 1.0
    b.inputs["IOR"].default_value = 1.08
    return m


def mat_emit(name, color, strength):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.remove(nt.nodes["Principled BSDF"])
    e = nt.nodes.new("ShaderNodeEmission"); e.inputs["Color"].default_value = (*color, 1)
    e.inputs["Strength"].default_value = strength
    nt.links.new(e.outputs[0], nt.nodes["Material Output"].inputs["Surface"])
    return m


def mat_simple(name, color, rough=0.5, metallic=0.0, sss=0.0):
    m, b = _principled(name)
    b.inputs["Base Color"].default_value = (*color, 1); b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metallic
    if sss:
        b.inputs["Subsurface Weight"].default_value = sss
    return m


def link(obj, mat):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    return obj


def add_mesh(kind, name, **kw):
    """kind: 'uv_sphere', 'ico_sphere', 'cube', 'cylinder', 'cone', 'torus', 'plane'. Returns the object."""
    op = {"uv_sphere": bpy.ops.mesh.primitive_uv_sphere_add, "ico_sphere": bpy.ops.mesh.primitive_ico_sphere_add,
          "cube": bpy.ops.mesh.primitive_cube_add, "cylinder": bpy.ops.mesh.primitive_cylinder_add,
          "cone": bpy.ops.mesh.primitive_cone_add, "torus": bpy.ops.mesh.primitive_torus_add,
          "plane": bpy.ops.mesh.primitive_plane_add}[kind]
    op(**kw)
    o = bpy.context.active_object; o.name = name
    return o


def show_between(obj, start, end):
    """Object renders only in GLOBAL frames [start, end)."""
    for f, v in ((0, True), (start, False), (end, True)):
        obj.hide_render = v; obj.keyframe_insert("hide_render", frame=f)
    set_interp(obj, "CONSTANT", "hide_render")


# ------------------------------------------------------------------ render
def setup_render(res=(480, 270), samples=8, motion_blur=True):
    sc = bpy.context.scene; r = sc.render
    r.engine = "CYCLES"; sc.cycles.device = "CPU"
    sc.cycles.samples = samples; sc.cycles.use_adaptive_sampling = False
    sc.cycles.use_denoising = True; sc.cycles.denoiser = "OPENIMAGEDENOISE"
    sc.cycles.max_bounces = 6; sc.cycles.glossy_bounces = 3; sc.cycles.transmission_bounces = 6
    sc.cycles.volume_bounces = 1; sc.cycles.caustics_reflective = False; sc.cycles.caustics_refractive = False
    r.resolution_x, r.resolution_y = res; r.resolution_percentage = 100
    r.use_motion_blur = motion_blur; r.motion_blur_shutter = 0.5
    r.image_settings.file_format = "PNG"; r.image_settings.color_depth = "8"
    r.use_overwrite = False; r.use_placeholder = True                 # resumable
    sc.view_settings.view_transform = "Khronos PBR Neutral"
