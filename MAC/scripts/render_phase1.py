"""Phase 1 renders: hero packshot (beauty + clay) and turnaround views.

python3 scripts/render_phase1.py --mode hero  --res 1080 1350 --samples 128 --out renders/phase1/hero.png
python3 scripts/render_phase1.py --mode clay  ...
python3 scripts/render_phase1.py --mode turn  --view front|q34|side|back|top --res 640 800 --samples 64
Also saves blend/can_phase1.blend (when --save).
"""
import argparse, json, math, os, sys
import bpy
from mathutils import Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import build_can  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("--mode", default="hero")
ap.add_argument("--view", default="front")
ap.add_argument("--res", nargs=2, type=int, default=[1080, 1350])
ap.add_argument("--samples", type=int, default=128)
ap.add_argument("--out", required=True)
ap.add_argument("--save", action="store_true")
ap.add_argument("--save_path", default="")   # save scene to this .blend (e.g. base for animation)
ap.add_argument("--no_render", action="store_true")
a = ap.parse_args(sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else sys.argv[1:])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
MM = 0.001
CAN_H = 134 * MM
objs = build_can.build()


# ------------------------------------------------------------------ world (black, HDRI 0.1 for reflections only)
def world():
    w = bpy.data.worlds.new("WLD_Studio"); sc.world = w
    w.use_nodes = True; nt = w.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputWorld")
    env = nt.nodes.new("ShaderNodeTexEnvironment")
    hdr = os.path.join(bpy.utils.system_resource("DATAFILES"), "studiolights", "world", "studio.exr")
    env.image = bpy.data.images.load(hdr)
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = 0.25
    nt.links.new(env.outputs["Color"], bg.inputs["Color"])
    black = nt.nodes.new("ShaderNodeBackground"); black.inputs["Color"].default_value = (0, 0, 0, 1)
    lp = nt.nodes.new("ShaderNodeLightPath")
    mix = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mix.inputs["Fac"])
    nt.links.new(bg.outputs[0], mix.inputs[1]); nt.links.new(black.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])


def area(name, loc, target, size, energy, color=(1, 1, 1), shape="RECTANGLE"):
    ld = bpy.data.lights.new(name, "AREA"); ld.shape = shape
    ld.size, ld.size_y = size
    ld.energy = energy; ld.color = color
    o = bpy.data.objects.new(name, ld); sc.collection.objects.link(o)
    o.visible_camera = False          # light sources never appear as blobs in frame
    o.location = loc
    d = Vector(target) - Vector(loc)
    o.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return o


HIGHKEY = os.environ.get("MAC_LOOK") == "highkey"


def highkey_overrides():
    """Light, airy studio: warm light-grey seamless sweep + satin floor; same light rig, more fill."""
    bd = bpy.data.objects["SET_Backdrop"]; m = bpy.data.materials.new("MAT_Backdrop_HighKey"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.0, 0.7, 0); mp.inputs["Scale"].default_value = (0.9, 1.4, 1)
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (0.16, 0.15, 0.14, 1)          # edges fall off (natural sweep)
    rp.color_ramp.elements[1].position = 0.8; rp.color_ramp.elements[1].color = (0.62, 0.58, 0.53, 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
    nt.links.new(gr.outputs["Color"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], o.inputs[0])
    bd.data.materials.clear(); bd.data.materials.append(m)
    fl = bpy.data.materials["MAT_Floor_Obsidian"].node_tree
    b = fl.nodes["Principled BSDF"]
    for l in list(b.inputs["Base Color"].links):
        fl.links.remove(l)
    b.inputs["Base Color"].default_value = (0.20, 0.19, 0.18, 1)        # warm light-grey satin
    mr = [n for n in fl.nodes if n.bl_idname == "ShaderNodeMapRange"][0]
    mr.inputs["To Min"].default_value = 0.22; mr.inputs["To Max"].default_value = 0.30
    for n, k in (("LGT_Key_Softbox", 2.2), ("LGT_Fill_Cool", 6.0), ("LGT_Top_Softbox", 1.8)):
        bpy.data.lights[n].energy *= k
    bpy.data.lights["LGT_Fill_Cool"].color = (0.95, 0.97, 1.0)
    for n in ("LGT_Rim_Orange_R", "LGT_Rim_Orange_L"):   # on a light floor the orange rims tint everything pink
        bpy.data.lights[n].energy *= 0.3


LIGHT = os.environ.get("MAC_LOOK") == "light"
# Reference-match look ("client light ref", references/target/REF_light_look.jpg). Tunables live in
# scripts/look_light.json so each match pass is a data edit, not a code edit.
LP = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "look_light.json"))) if LIGHT else {}


def light_overrides():
    """Warm taupe seamless wall + glossy taupe tabletop, bright soft key: matches the client's light reference."""
    bd = bpy.data.objects["SET_Backdrop"]
    bd.location = (0, LP["backdrop_y"], 0.6)
    m = bpy.data.materials.new("MAT_Backdrop_Light"); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    o = nt.nodes.new("ShaderNodeOutputMaterial"); em = nt.nodes.new("ShaderNodeEmission")
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping")
    # spherical falloff: hotspot just right of / behind the can, ~0.33 m radius (critic pass 1)
    mp.inputs["Location"].default_value = (LP["bd_glow_x"], LP["bd_glow_z"], 0)
    mp.inputs["Scale"].default_value = (LP["bd_scale"], LP["bd_scale"], 1)
    gr = nt.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].color = (*LP["bd_edge"], 1)
    rp.color_ramp.elements[1].position = 1.0; rp.color_ramp.elements[1].color = (*LP["bd_center"], 1)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
    nt.links.new(gr.outputs["Color"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs[0], o.inputs[0])
    bd.data.materials.clear(); bd.data.materials.append(m)
    bd.visible_shadow = False
    # glossy warm tabletop: blurred mirror reflection of the can, tiny dust/roughness variation
    fl = bpy.data.materials["MAT_Floor_Obsidian"].node_tree
    b = fl.nodes["Principled BSDF"]
    for l in list(b.inputs["Base Color"].links):
        fl.links.remove(l)
    b.inputs["Base Color"].default_value = (*LP["floor_base"], 1)
    b.inputs["Specular IOR Level"].default_value = LP["floor_spec"]
    b.inputs["IOR"].default_value = LP.get("floor_ior", 1.5)
    mr = [n for n in fl.nodes if n.bl_idname == "ShaderNodeMapRange"][0]
    mr.inputs["To Min"].default_value = LP["floor_rough"][0]; mr.inputs["To Max"].default_value = LP["floor_rough"][1]
    for n, k in LP["light_mult"].items():
        bpy.data.lights[n].energy *= k
    for n, c in LP.get("light_color", {}).items():
        bpy.data.lights[n].color = c
    for n, g in LP.get("light_geo", {}).items():          # wider rims that wrap, not edge lines
        lo = bpy.data.objects[n]
        bpy.data.lights[n].size, bpy.data.lights[n].size_y = g["size"]
        lo.location = g["loc"]
        dd = Vector((0, 0, 0.067)) - Vector(g["loc"])
        lo.rotation_euler = dd.to_track_quat("-Z", "Y").to_euler()
    # light linking: rims/strips light only the can (no orange floor wash, no hard floor wedge)
    ll = bpy.data.collections.new("LL_Can_Only")
    for ob in objs["root"].children_recursive + [objs["root"]]:
        if ob.type in ("MESH", "CURVE"):
            ll.objects.link(ob)
    for n in LP.get("can_only_lights", []):
        bpy.data.objects[n].light_linking.receiver_collection = ll
    # satin (not mirror) can ends; neutral, dimmer studio HDRI so the lid curl has no cyan cast
    bpy.data.materials["MAT_Alu_Bottom"].node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = LP["alu_end_rough"]
    wt = sc.world.node_tree
    bgn = [n for n in wt.nodes if n.bl_idname == "ShaderNodeBackground" and n.inputs["Strength"].default_value > 0.2][0]
    bgn.inputs["Strength"].default_value = LP["hdri_strength"]
    hs = wt.nodes.new("ShaderNodeHueSaturation"); hs.inputs["Saturation"].default_value = 0.0
    env = [n for n in wt.nodes if n.bl_idname == "ShaderNodeTexEnvironment"][0]
    wt.links.new(env.outputs["Color"], hs.inputs["Color"]); wt.links.new(hs.outputs["Color"], bgn.inputs["Color"])
    bpy.data.materials["MAT_Card_Emit"].node_tree.nodes["Emission"].inputs["Strength"].default_value = LP["card_strength"]
    sc.view_settings.exposure = LP.get("exposure", 0.0)


def studio():
    world()
    c = (0, 0, CAN_H * 0.5)
    area("LGT_Key_Softbox", (-0.42, 0.02, 0.32), c, (0.28, 0.40), 2.2, (1.0, 0.99, 0.97))   # side key: one sheen band, front rolls off
    area("LGT_Rim_Orange_R", (0.30, 0.40, 0.32), c, (0.04, 0.60), 9.0, (1.0, 0.16, 0.02))   # edge line only
    area("LGT_Rim_Orange_L", (-0.30, 0.40, 0.25), c, (0.03, 0.45), 3.5, (1.0, 0.20, 0.03))
    area("LGT_Strip_R", (0.26, -0.20, 0.07), (0, 0, 0.07), (0.02, 0.90), 7.0, (1.0, 1.0, 1.0))
    area("LGT_Strip_L", (-0.30, -0.10, 0.07), (0, 0, 0.07), (0.015, 0.90), 3.5, (0.92, 0.96, 1.0))
    area("LGT_Top_Softbox", (0.02, -0.06, 0.62), (0, 0, CAN_H), (0.45, 0.45), 0.8, (1.0, 0.98, 0.95))
    area("LGT_Fill_Cool", (0.55, -0.45, 0.20), c, (0.60, 0.60), 0.2, (0.72, 0.84, 1.0))
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0, 0.20, 0.50), rotation=(math.radians(25), 0, 0))
    card = bpy.context.active_object; card.name = "SET_Card_Overhead"; card.scale = (1.0, 0.9, 1)
    mc = bpy.data.materials.new("MAT_Card_Emit"); mc.use_nodes = True
    ntc = mc.node_tree; ntc.nodes.clear()
    em = ntc.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
    oc = ntc.nodes.new("ShaderNodeOutputMaterial"); ntc.links.new(em.outputs[0], oc.inputs[0])
    card.data.materials.append(mc); card.visible_camera = False; card.visible_shadow = False
    # floor: black glossy (wet-obsidian look, imperfect)
    bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0, 0))
    fl = bpy.context.active_object; fl.name = "SET_Floor"
    m = bpy.data.materials.new("MAT_Floor_Obsidian"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.006, 0.006, 0.007, 1)
    b.inputs["Specular IOR Level"].default_value = 0.4
    co = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 120.0; nz.inputs["Detail"].default_value = 4
    nt.links.new(co.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.10; mr.inputs["To Max"].default_value = 0.16
    nt.links.new(nz.outputs["Fac"], mr.inputs["Value"]); nt.links.new(mr.outputs["Result"], b.inputs["Roughness"])
    # tiny dust specks
    vo = nt.nodes.new("ShaderNodeTexVoronoi"); vo.inputs["Scale"].default_value = 900.0
    nt.links.new(co.outputs["Object"], vo.inputs["Vector"])
    rp = nt.nodes.new("ShaderNodeValToRGB")
    rp.color_ramp.elements[0].position = 0.0; rp.color_ramp.elements[0].color = (0.25, 0.25, 0.25, 1)
    rp.color_ramp.elements[1].position = 0.03; rp.color_ramp.elements[1].color = (0.006, 0.006, 0.007, 1)
    nt.links.new(vo.outputs["Distance"], rp.inputs["Fac"]); nt.links.new(rp.outputs["Color"], b.inputs["Base Color"])
    fl.data.materials.append(m)
    # backdrop far behind: catches a little orange rim spill for depth
    bpy.ops.mesh.primitive_plane_add(size=3.0, location=(0, 1.2, 0.6), rotation=(math.radians(90), 0, 0))
    bd = bpy.context.active_object; bd.name = "SET_Backdrop"
    # lit-sweep look: a dim warm radial glow low behind the can (emission, so no light sits on the floor)
    mb = bpy.data.materials.new("MAT_Backdrop"); mb.use_nodes = True
    nb = mb.node_tree; nb.nodes.clear()
    ob_ = nb.nodes.new("ShaderNodeOutputMaterial"); em = nb.nodes.new("ShaderNodeEmission")
    tc = nb.nodes.new("ShaderNodeTexCoord"); mp = nb.nodes.new("ShaderNodeMapping")
    mp.inputs["Location"].default_value = (0.0, 0.9, 0); mp.inputs["Scale"].default_value = (1.2, 2.0, 1)
    gr = nb.nodes.new("ShaderNodeTexGradient"); gr.gradient_type = "SPHERICAL"
    nb.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nb.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
    ramp = nb.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].color = (0, 0, 0, 1)
    ramp.color_ramp.elements[1].position = 0.75; ramp.color_ramp.elements[1].color = (0.018, 0.0035, 0.0006, 1)
    nb.links.new(gr.outputs["Color"], ramp.inputs["Fac"]); nb.links.new(ramp.outputs["Color"], em.inputs["Color"])
    em.inputs["Strength"].default_value = 1.0
    nb.links.new(em.outputs[0], ob_.inputs[0])
    bd.data.materials.append(mb)



def camera(loc, target, lens, fstop, focus_obj_dist=None):
    cd = bpy.data.cameras.new("CAM_Main"); cd.lens = lens
    cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
    cam = bpy.data.objects.new("CAM_Main", cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
    cd.dof.aperture_blades = 7; cd.dof.aperture_rotation = math.radians(12)
    cd.dof.focus_distance = focus_obj_dist or (d.length - 18 * MM)   # a third into the can
    return cam


def clay_override():
    m = bpy.data.materials.new("MAT_Clay"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1); b.inputs["Roughness"].default_value = 0.55
    sc.view_layers[0].material_override = m


studio()
if HIGHKEY:
    highkey_overrides()
if LIGHT:
    light_overrides()
res_x, res_y = a.res
if a.mode in ("hero", "clay"):
    # 85 mm low hero, can fills ~72% of frame height (4:5)
    camera((0.08, -0.43, 0.042), (0.0, 0.0, 0.069), 85.0, 11.0, focus_obj_dist=0.437 - 0.018)
    objs["root"].rotation_euler = (0, 0, math.radians(-6))    # slight turn: lockup near camera axis
    if LIGHT:   # reference framing: can ~48% of frame height, centred, eye just above the can middle
        bpy.data.objects.remove(sc.camera)
        camera(tuple(LP["cam_loc"]), tuple(LP["cam_target"]), LP["lens"], LP["fstop"])
        objs["root"].rotation_euler = (0, 0, math.radians(LP["can_rot"]))
    if a.mode == "clay":
        clay_override()
else:
    views = {
        "front": ((0, -0.62, 0.067), 0),
        "q34":   ((0, -0.62, 0.067), -45),
        "side":  ((0, -0.62, 0.067), -90),
        "back":  ((0, -0.62, 0.067), 180),
        "top":   ((0, -0.30, 0.44), -10),
        "lid":   ((0, -0.16, 0.30), 0),
    }
    loc, rot = views[a.view]
    tgt = {"top": (0, 0, 0.10), "lid": (0, 0, 0.129)}.get(a.view, (0, 0, 0.067))
    camera(loc, tgt, {"top": 85.0, "lid": 100.0}.get(a.view, 100.0), 16.0,
           focus_obj_dist=(Vector(tgt) - Vector(loc)).length if a.view == "lid" else None)
    objs["root"].rotation_euler = (0, 0, math.radians(rot))

# ------------------------------------------------------------------ render settings
r = sc.render
r.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = a.samples
sc.cycles.use_adaptive_sampling = True
sc.cycles.adaptive_threshold = 0.015
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
sc.cycles.max_bounces = 10; sc.cycles.glossy_bounces = 6; sc.cycles.transmission_bounces = 8
sc.cycles.caustics_reflective = True; sc.cycles.caustics_refractive = True
sc.cycles.blur_glossy = 0.0
r.resolution_x, r.resolution_y = res_x, res_y; r.resolution_percentage = 100
r.film_transparent = False
# Khronos PBR Neutral keeps base-colour hue/saturation true (brand hex), unlike AgX which desaturates
sc.view_settings.view_transform = "Khronos PBR Neutral"
sc.view_settings.look = "None"
sc.view_settings.exposure = LP.get("exposure", 0.0) if LIGHT else 0.0
r.image_settings.file_format = "PNG"; r.image_settings.color_depth = "16"
r.filepath = os.path.abspath(a.out)
r.threads_mode = "AUTO"
if a.save_path:
    os.makedirs(os.path.dirname(os.path.abspath(a.save_path)), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(a.save_path))
    bpy.ops.file.make_paths_relative(); bpy.ops.wm.save_mainfile()
if a.no_render:
    sys.exit(0)
if a.save:
    os.makedirs(os.path.join(ROOT, "blend"), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blend", "can_phase1.blend"))
    bpy.ops.file.make_paths_relative()          # textures resolve from any checkout location
    bpy.ops.wm.save_mainfile()
bpy.ops.render.render(write_still=True)
print("RENDERED", r.filepath)
