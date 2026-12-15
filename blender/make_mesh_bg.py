"""Headless bpy: soft blurred mesh-gradient backgrounds (rose / peach / cream), seamless loops.
Emission-only plane + looping 4D noise -> colour ramp. Rendered small, blurred + upscaled in ffmpeg.
Usage: python3 make_mesh_bg.py <mood> <out_dir> [frames=150] [w=480] [h=270]
Moods (from the user's reference images): rose, peach, blush, dusk
"""
import sys, math, os
import bpy

mood, out = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 150
W = int(sys.argv[4]) if len(sys.argv) > 4 else 480
H = int(sys.argv[5]) if len(sys.argv) > 5 else 270

MOODS = {
    # stops: (position, hex)  sampled from the reference images
    "rose": dict(stops=[(0.18, "#B5615E"), (0.38, "#C4827E"), (0.55, "#D9AAA3"), (0.72, "#EDD3C7"), (0.88, "#F6E6D7")], scale=0.75, detail=0.0, warp=0.0),
    "peach": dict(stops=[(0.2, "#FCD1BA"), (0.45, "#FEE3D5"), (0.65, "#FEEDE3"), (0.85, "#FFFBF8")], scale=0.6, detail=0.0, warp=0.0, vignette=True),
    "blush": dict(stops=[(0.25, "#EEBFAB"), (0.45, "#F2C8B7"), (0.62, "#F4D4C5"), (0.78, "#F8E2D8"), (0.92, "#FFFAF7")], scale=0.65, detail=0.0, warp=0.0),
    "dusk": dict(stops=[(0.15, "#3A1518"), (0.4, "#6E2A2C"), (0.62, "#A4504D"), (0.85, "#D08A7E")], scale=0.75, detail=0.0, warp=0.0),
}[mood]


def lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [1.0])


bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.engine = "CYCLES"
sc.cycles.device = "CPU"
sc.cycles.samples = 1
sc.cycles.use_denoising = False
sc.cycles.max_bounces = 0
sc.render.resolution_x, sc.render.resolution_y = W, H
sc.render.fps = 30
sc.frame_start, sc.frame_end = 1, N
sc.render.image_settings.file_format = "PNG"
sc.view_settings.view_transform = "Standard"
sc.render.filter_size = 1.5

bpy.ops.mesh.primitive_plane_add(size=2)
pl = bpy.context.object
pl.scale = (W / H, 1, 1)

m = bpy.data.materials.new("mesh"); m.use_nodes = True
nt = m.node_tree; nt.nodes.clear()
N_ = nt.nodes.new
tc = N_("ShaderNodeTexCoord")
# loop: offset the noise coordinates around a circle in 'w' (4D) -> seamless
noise = N_("ShaderNodeTexNoise"); noise.noise_dimensions = "4D"
noise.inputs["Scale"].default_value = MOODS["scale"]
noise.inputs["Detail"].default_value = MOODS["detail"]
noise.inputs["Roughness"].default_value = 0.3
noise.inputs["Distortion"].default_value = MOODS["warp"]
# second, larger noise used as domain warp
warpn = N_("ShaderNodeTexNoise"); warpn.noise_dimensions = "4D"
warpn.inputs["Scale"].default_value = MOODS["scale"] * 0.6
warpn.inputs["Detail"].default_value = 0.0
mix = N_("ShaderNodeVectorMath"); mix.operation = "MULTIPLY_ADD"
mix.inputs[1].default_value = (0.35, 0.35, 0.35)
nt.links.new(tc.outputs["Object"], warpn.inputs["Vector"])
nt.links.new(warpn.outputs["Color"], mix.inputs[0])
nt.links.new(tc.outputs["Object"], mix.inputs[2])
nt.links.new(mix.outputs["Vector"], noise.inputs["Vector"])

ramp = N_("ShaderNodeValToRGB")
els = ramp.color_ramp.elements
st = MOODS["stops"]
els[0].position, els[0].color = st[0][0], lin(st[0][1])
els[1].position, els[1].color = st[-1][0], lin(st[-1][1])
for pos, col in st[1:-1]:
    e = els.new(pos); e.color = lin(col)
ramp.color_ramp.interpolation = "EASE"

# contrast stretch so the ramp is used fully
mr = N_("ShaderNodeMapRange")
mr.inputs["From Min"].default_value = 0.28
mr.inputs["From Max"].default_value = 0.72
nt.links.new(noise.outputs["Fac"], mr.inputs["Value"])

src = mr.outputs["Result"]
if MOODS.get("vignette"):
    # radial: centre bright, edges peach (reference 2)
    sep = N_("ShaderNodeVectorMath"); sep.operation = "LENGTH"
    sc2 = N_("ShaderNodeVectorMath"); sc2.operation = "MULTIPLY"; sc2.inputs[1].default_value = (0.55, 0.95, 1)
    nt.links.new(tc.outputs["Object"], sc2.inputs[0])
    nt.links.new(sc2.outputs["Vector"], sep.inputs[0])
    inv = N_("ShaderNodeMapRange")
    inv.inputs["From Min"].default_value = 0.0
    inv.inputs["From Max"].default_value = 1.15
    inv.inputs["To Min"].default_value = 1.0
    inv.inputs["To Max"].default_value = 0.0
    nt.links.new(sep.outputs["Value"], inv.inputs["Value"])
    mixv = N_("ShaderNodeMath"); mixv.operation = "MULTIPLY_ADD"
    mixv.inputs[1].default_value = 0.75
    sm = N_("ShaderNodeMath"); sm.operation = "MULTIPLY"; sm.inputs[1].default_value = 0.35
    nt.links.new(src, sm.inputs[0])
    nt.links.new(inv.outputs["Result"], mixv.inputs[0])
    nt.links.new(sm.outputs["Value"], mixv.inputs[2])
    src = mixv.outputs["Value"]
nt.links.new(src, ramp.inputs["Fac"])
em = N_("ShaderNodeEmission")
outn = N_("ShaderNodeOutputMaterial")
nt.links.new(ramp.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs["Emission"], outn.inputs["Surface"])
pl.data.materials.append(m)

# animate W on both noises: w = R*sin(t) path isn't seamless for 1D w, so we key W with a triangle
# that is smoothed: w(t) = A * (1 - cos(t)) -> goes out and comes back = seamless, plus slow drift of mapping
for f in range(1, N + 2):
    t = 2 * math.pi * (f - 1) / N
    noise.inputs["W"].default_value = 0.9 * (1 - math.cos(t))
    warpn.inputs["W"].default_value = 0.6 * math.sin(t) + 3.0
    noise.inputs["W"].keyframe_insert("default_value", frame=f)
    warpn.inputs["W"].keyframe_insert("default_value", frame=f)

bpy.ops.object.camera_add(location=(0, 0, 3))
cam = bpy.context.object; sc.camera = cam
cam.data.type = "ORTHO"; cam.data.ortho_scale = 2 * W / H

os.makedirs(out, exist_ok=True)
sc.render.filepath = os.path.join(out, "f_")
bpy.ops.render.render(animation=True)
print("RENDERED", mood)
