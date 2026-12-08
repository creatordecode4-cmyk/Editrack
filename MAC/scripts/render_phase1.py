"""Phase 1 renders: hero packshot (beauty + clay) and turnaround views.

python3 scripts/render_phase1.py --mode hero  --res 1080 1350 --samples 128 --out renders/phase1/hero.png
python3 scripts/render_phase1.py --mode clay  ...
python3 scripts/render_phase1.py --mode turn  --view front|q34|side|back|top --res 640 800 --samples 64
Also saves blend/can_phase1.blend (when --save).
"""
import argparse, math, os, sys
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
    bg = nt.nodes.new("ShaderNodeBackground"); bg.inputs["Strength"].default_value = 0.10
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


def studio():
    world()
    c = (0, 0, CAN_H * 0.5)
    area("LGT_Key_Softbox", (-0.50, -0.16, 0.42), c, (0.55, 0.35), 3.2, (1.0, 0.97, 0.93))
    area("LGT_Rim_Orange_R", (0.30, 0.34, 0.16), c, (0.18, 0.60), 9.0, (1.0, 0.33, 0.07))
    area("LGT_Rim_Orange_L", (-0.32, 0.30, 0.10), c, (0.12, 0.45), 3.5, (1.0, 0.42, 0.10))
    area("LGT_Strip_R", (0.26, -0.20, 0.07), (0, 0, 0.07), (0.02, 0.90), 7.0, (1.0, 1.0, 1.0))
    area("LGT_Strip_L", (-0.30, -0.10, 0.07), (0, 0, 0.07), (0.015, 0.90), 3.5, (0.92, 0.96, 1.0))
    area("LGT_Top_Softbox", (0.02, -0.06, 0.62), (0, 0, CAN_H), (0.45, 0.45), 2.2, (1.0, 0.98, 0.95))
    area("LGT_Fill_Cool", (0.55, -0.45, 0.20), c, (0.60, 0.60), 0.7, (0.72, 0.84, 1.0))
    # floor: black glossy (wet-obsidian look, imperfect)
    bpy.ops.mesh.primitive_plane_add(size=4.0, location=(0, 0, 0))
    fl = bpy.context.active_object; fl.name = "SET_Floor"
    m = bpy.data.materials.new("MAT_Floor_Obsidian"); m.use_nodes = True
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.006, 0.006, 0.007, 1)
    b.inputs["Specular IOR Level"].default_value = 0.6
    co = nt.nodes.new("ShaderNodeTexCoord")
    nz = nt.nodes.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 18.0; nz.inputs["Detail"].default_value = 8
    nt.links.new(co.outputs["Object"], nz.inputs["Vector"])
    mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = 0.06; mr.inputs["To Max"].default_value = 0.22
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
    mb = bpy.data.materials.new("MAT_Backdrop"); mb.use_nodes = True
    mb.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (0.012, 0.012, 0.013, 1)
    mb.node_tree.nodes["Principled BSDF"].inputs["Roughness"].default_value = 0.9
    bd.data.materials.append(mb)
    area("LGT_Backdrop_Glow", (0.0, 0.7, 0.05), (0, 1.2, 0.35), (0.6, 0.2), 1.2, (1.0, 0.35, 0.08))


def camera(loc, target, lens, fstop, focus_obj_dist=None):
    cd = bpy.data.cameras.new("CAM_Main"); cd.lens = lens
    cd.sensor_fit = "HORIZONTAL"; cd.sensor_width = 36.0
    cam = bpy.data.objects.new("CAM_Main", cd); sc.collection.objects.link(cam); sc.camera = cam
    cam.location = loc
    d = Vector(target) - Vector(loc)
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    cd.dof.use_dof = True; cd.dof.aperture_fstop = fstop
    cd.dof.aperture_blades = 7; cd.dof.aperture_rotation = math.radians(12)
    cd.dof.focus_distance = focus_obj_dist or (d.length - 26.5 * MM)
    return cam


def clay_override():
    m = bpy.data.materials.new("MAT_Clay"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0.42, 0.42, 0.42, 1); b.inputs["Roughness"].default_value = 0.55
    sc.view_layers[0].material_override = m


studio()
res_x, res_y = a.res
if a.mode in ("hero", "clay"):
    # 85 mm low hero, can fills ~72% of frame height (4:5)
    camera((0.08, -0.43, 0.042), (0.0, 0.0, 0.069), 85.0, 5.6)
    objs["root"].rotation_euler = (0, 0, math.radians(-14))   # slight turn: logo + strip highlight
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
    camera(loc, tgt, {"top": 85.0, "lid": 100.0}.get(a.view, 100.0), 8.0,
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
sc.cycles.blur_glossy = 0.5
r.resolution_x, r.resolution_y = res_x, res_y; r.resolution_percentage = 100
r.film_transparent = False
sc.view_settings.view_transform = "AgX"
for look in ("AgX - Punchy", "AgX - Medium High Contrast"):
    try:
        sc.view_settings.look = look; break
    except TypeError:
        pass
sc.view_settings.exposure = 0.25
r.image_settings.file_format = "PNG"; r.image_settings.color_depth = "16"
r.filepath = os.path.abspath(a.out)
r.threads_mode = "AUTO"
if a.save:
    os.makedirs(os.path.join(ROOT, "blend"), exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT, "blend", "can_phase1.blend"))
    bpy.ops.file.make_paths_relative()          # textures resolve from any checkout location
    bpy.ops.wm.save_mainfile()
bpy.ops.render.render(write_still=True)
print("RENDERED", r.filepath)
