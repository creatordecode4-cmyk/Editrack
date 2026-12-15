"""Headless bpy: renders loopable 3D gradient backgrounds (PNG sequences).
Usage: python3 make_bg.py <name> <out_dir> [frames] [width] [height] [samples]
Moods: dawn (blobs), cards (floating rounded cards), code (cool glass ribbon/torus), dusk (navy + orange rim)
"""
import sys, math, os, random
import bpy

name = sys.argv[1]
out = sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 96
W = int(sys.argv[4]) if len(sys.argv) > 4 else 360
H = int(sys.argv[5]) if len(sys.argv) > 5 else 640
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 12
LAND = W > H
def rx(a, b):
    return random.uniform(a, b) * (1.9 if LAND else 1)
def rz(a, b):
    return random.uniform(a, b) * (0.55 if LAND else 1)
random.seed({"dawn": 1, "cards": 2, "code": 3, "dusk": 4}[name])

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = SPP
sc.cycles.use_denoising = True
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.fps = 30
sc.frame_start, sc.frame_end = 1, N
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
sc.cycles.max_bounces = 4
sc.cycles.transmission_bounces = 4


def hexc(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    c = [x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c]
    return (*c, a)


PAL = {
    "dawn": ["#2F5BFF", "#7CC4FF", "#FFD3B8", "#FF8A3D"],
    "cards": ["#5B7CFF", "#A9D8FF", "#FFE2CF", "#FFA866"],
    "code": ["#1E3FD9", "#4F8DFF", "#9ED3FF", "#FFC7A3"],
    "dusk": ["#0B1026", "#1C2A6B", "#C8502A", "#FF8A3D"],
}[name]

# --- gradient backdrop: big emissive plane with a diagonal 4-stop ramp
bpy.ops.mesh.primitive_plane_add(size=1, location=(0, 6, 0), rotation=(math.pi / 2, 0, 0))
bg = bpy.context.object
bg.scale = ((26, 15, 1) if LAND else (14, 24, 1))
m = bpy.data.materials.new("bg"); m.use_nodes = True
nt = m.node_tree; nt.nodes.clear()
tc = nt.nodes.new("ShaderNodeTexCoord")
mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(-55))
gr = nt.nodes.new("ShaderNodeTexGradient")
cr = nt.nodes.new("ShaderNodeValToRGB")
els = cr.color_ramp.elements
els[0].position, els[0].color = 0.15, hexc(PAL[0])
els[1].position, els[1].color = 0.85, hexc(PAL[3])
e = els.new(0.4); e.color = hexc(PAL[1])
e = els.new(0.62); e.color = hexc(PAL[2])
em = nt.nodes.new("ShaderNodeEmission"); em.inputs["Strength"].default_value = 1.0
o = nt.nodes.new("ShaderNodeOutputMaterial")
mp.inputs["Location"].default_value = (0.5, 0.5, 0)
nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
# center rotation around 0.5,0.5: pre-offset
mp2 = nt.nodes.new("ShaderNodeMapping"); mp2.inputs["Location"].default_value = (-0.5, -0.5, 0)
nt.links.new(tc.outputs["UV"], mp2.inputs["Vector"])
nt.links.new(mp2.outputs["Vector"], mp.inputs["Vector"])
nt.links.new(mp.outputs["Vector"], gr.inputs["Vector"])
nt.links.new(gr.outputs["Fac"], cr.inputs["Fac"])
nt.links.new(cr.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs["Emission"], o.inputs["Surface"])
bg.data.materials.append(m)

# world: soft fill
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
world.node_tree.nodes["Background"].inputs["Color"].default_value = hexc(PAL[1])
world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.6 if name != "dusk" else 0.15

# key light + rim
bpy.ops.object.light_add(type="AREA", location=(-3, -4, 5)); L = bpy.context.object
L.data.energy = 900 if name != "dusk" else 400; L.data.size = 6
L.data.color = hexc("#FFFFFF")[:3]
bpy.ops.object.light_add(type="AREA", location=(4, 2, -3)); R = bpy.context.object
R.data.energy = 600; R.data.size = 4; R.data.color = hexc(PAL[3])[:3]
R.rotation_euler = (math.radians(120), 0, math.radians(40))


def glass_mat(col, rough=0.08, trans=0.85, emit=0.0):
    mm = bpy.data.materials.new("g"); mm.use_nodes = True
    b = mm.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = hexc(col)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Transmission Weight"].default_value = trans
    b.inputs["IOR"].default_value = 1.35
    b.inputs["Coat Weight"].default_value = 0.6
    if emit:
        b.inputs["Emission Color"].default_value = hexc(col)
        b.inputs["Emission Strength"].default_value = emit
    return mm


def add_motion(obj, amp, phase, rot=0.0):
    """Seamless loop: positions keyed every frame on closed sin/cos paths."""
    base = obj.location.copy(); r0 = obj.rotation_euler.copy()
    for f in range(1, N + 2):
        t = 2 * math.pi * (f - 1) / N
        obj.location = (base.x + amp[0] * math.sin(t + phase),
                        base.y + amp[1] * math.sin(t + phase * 1.7),
                        base.z + amp[2] * math.cos(t + phase))
        obj.rotation_euler = (r0.x + rot * math.sin(t + phase), r0.y, r0.z + rot * t / (2 * math.pi) * (1 if rot else 0) * 0 + rot * math.cos(t))
        obj.keyframe_insert("location", frame=f)
        obj.keyframe_insert("rotation_euler", frame=f)


if name in ("dawn", "dusk"):
    cols = ["#CFE6FF", "#FFE4D2", "#FFC29A", "#A8CBFF"] if name == "dawn" else ["#3A4DB8", "#FF8A3D", "#FFB27A"]
    for i in range(7):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=random.uniform(0.7, 1.6),
                                             location=(rx(-3, 3), random.uniform(-1, 3.5), rz(-5, 5)))
        s = bpy.context.object; bpy.ops.object.shade_smooth()
        s.scale = (1, 1, random.uniform(0.8, 1.25))
        s.data.materials.append(glass_mat(random.choice(cols), 0.05, 0.95, 0.15 if name == "dusk" else 0))
        add_motion(s, (0.35, 0.3, 0.45), random.uniform(0, 6.28))
elif name == "cards":
    for i in range(9):
        bpy.ops.mesh.primitive_cube_add(location=(rx(-3, 3), random.uniform(-1, 4), rz(-5.5, 5.5)))
        c = bpy.context.object
        c.scale = (random.uniform(0.9, 1.5), 0.04, random.uniform(0.6, 1.0))
        c.rotation_euler = (random.uniform(-0.4, 0.4), random.uniform(-0.3, 0.3), random.uniform(-0.6, 0.6))
        bev = c.modifiers.new("b", "BEVEL"); bev.width = 0.22; bev.segments = 8; bev.affect = "EDGES"
        bpy.ops.object.shade_smooth()
        c.data.materials.append(glass_mat(random.choice(["#FFFFFF", PAL[1], PAL[2]]), 0.18, 0.7))
        add_motion(c, (0.25, 0.25, 0.35), random.uniform(0, 6.28), rot=0.12)
elif name == "code":
    for i in range(3):
        bpy.ops.mesh.primitive_torus_add(major_radius=random.uniform(1.4, 2.4), minor_radius=random.uniform(0.25, 0.5),
                                         major_segments=96, minor_segments=32,
                                         location=(rx(-2, 2), random.uniform(0, 3), rz(-4, 4)),
                                         rotation=(random.uniform(0, 3), random.uniform(0, 3), 0))
        t = bpy.context.object; bpy.ops.object.shade_smooth()
        t.data.materials.append(glass_mat(random.choice(PAL[1:]), 0.04, 0.95))
        add_motion(t, (0.3, 0.2, 0.3), random.uniform(0, 6.28), rot=0.25)
    for i in range(5):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=random.uniform(0.3, 0.7), location=(rx(-3, 3), random.uniform(-1, 3), rz(-5, 5)))
        s = bpy.context.object; bpy.ops.object.shade_smooth()
        s.data.materials.append(glass_mat(random.choice(PAL), 0.05, 0.9))
        add_motion(s, (0.3, 0.3, 0.4), random.uniform(0, 6.28))

# linear interpolation so the loop is seamless
for ob in bpy.data.objects:
    if ob.animation_data and ob.animation_data.action:
        try:
            for fc in ob.animation_data.action.fcurves:
                for k in fc.keyframe_points:
                    k.interpolation = "LINEAR"
        except AttributeError:
            pass

# camera with DoF
bpy.ops.object.camera_add(location=(0, -12, 0), rotation=(math.pi / 2, 0, 0))
cam = bpy.context.object; sc.camera = cam
cam.data.lens = 40
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = 12.5
cam.data.dof.aperture_fstop = 1.4

os.makedirs(out, exist_ok=True)
sc.render.filepath = os.path.join(out, "f_")
bpy.ops.render.render(animation=True)
print("RENDERED", name)
