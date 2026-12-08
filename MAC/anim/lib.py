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
