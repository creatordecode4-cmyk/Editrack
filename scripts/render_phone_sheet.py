"""Render the phone views. Usage: render_phone_sheet.py OUTDIR SCALE SAMPLES [view ...]
Cells at SCALE 1: top row 900x1000 (front, back, side), bottom row 1350x1000 (quarter, flat)."""
import bpy, sys, math, os, time
from mathutils import Vector, Matrix, Euler
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
out, scale, spp = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]); views = sys.argv[4:] or ["front", "back", "side_l", "side_r", "quarter", "flat"]
bpy.ops.wm.open_mainfile(filepath=ROOT + "/models/phone.blend")
s = bpy.context.scene; phone = bpy.data.collections["PHONE"]; s.collection.children.unlink(phone)
s.render.engine = "CYCLES"; c = s.cycles; c.device = "CPU"; c.samples = spp; c.use_adaptive_sampling = True; c.adaptive_threshold = .02
c.use_denoising = True; c.denoising_prefilter = "ACCURATE"; c.sampling_pattern = "TABULATED_SOBOL"; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 8; c.transmission_bounces = 8; c.glossy_bounces = 4; c.diffuse_bounces = 3
c.caustics_refractive = False; c.caustics_reflective = False; c.sample_clamp_indirect = 4
s.render.use_persistent_data = True; s.view_settings.view_transform = "Standard"; s.render.image_settings.file_format = "PNG"
w = bpy.data.worlds.new("W"); s.world = w; w.use_nodes = True
nt = w.node_tree; bg = nt.nodes["Background"]; tc = nt.nodes.new("ShaderNodeTexCoord"); sx = nt.nodes.new("ShaderNodeSeparateXYZ"); rm = nt.nodes.new("ShaderNodeMapRange")
# overhead softbox dome: bright above, dark at the horizon, so metal and glass get contrast
nt.links.new(tc.outputs["Generated"], sx.inputs[0]); nt.links.new(sx.outputs[2], rm.inputs[0]); nt.links.new(rm.outputs[0], bg.inputs[1])
rm.interpolation_type = "SMOOTHSTEP"; rm.inputs[1].default_value = .05; rm.inputs[2].default_value = .95; rm.inputs[3].default_value = .10; rm.inputs[4].default_value = 1.15
bg.inputs[0].default_value = (.96, .98, 1, 1)
def mat(n, v):
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (v, v, v * 1.005, 1); b.inputs["Roughness"].default_value = .9; b.inputs["Specular IOR Level"].default_value = .1
    # the camera sees an even grey; reflections see it fade to dark away from the phone
    n = m.node_tree; g = n.nodes.new("ShaderNodeNewGeometry"); ln = n.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"; r = n.nodes.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.name = "REFLECT"
    r.inputs[1].default_value = .05; r.inputs[2].default_value = .60; r.inputs[3].default_value = v; r.inputs[4].default_value = .05
    lp = n.nodes.new("ShaderNodeLightPath"); mx = n.nodes.new("ShaderNodeMix"); mx.inputs[3].default_value = v
    n.links.new(g.outputs["Position"], ln.inputs[0]); n.links.new(ln.outputs["Value"], r.inputs[0]); n.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    n.links.new(r.outputs[0], mx.inputs[2]); n.links.new(mx.outputs[0], b.inputs["Base Color"]); return m
# seamless cyclorama
import bmesh
bm = bmesh.new(); prof = [(-3, 0), (.6, 0)] + [(.6 + .5 * math.sin(a), .5 - .5 * math.cos(a)) for a in [i * math.pi / 2 / 16 for i in range(1, 17)]] + [(1.1, 3)]
rows = [[bm.verts.new((x, y, z)) for x in (-4, 4)] for y, z in prof]
for a, b in zip(rows, rows[1:]): bm.faces.new((a[0], a[1], b[1], b[0]))
me = bpy.data.meshes.new("cyc"); bm.to_mesh(me); me.shade_smooth(); cyc = bpy.data.objects.new("STUDIO_Cyc", me); me.materials.append(mat("MAT_Cyc", .66)); s.collection.objects.link(cyc)
def area(n, loc, aim, size, power, color=(1, 1, 1)):
    l = bpy.data.lights.new(n, "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = size; l.energy = power; l.color = color
    o = bpy.data.objects.new(n, l); o.location = loc; o.rotation_euler = (Vector(aim) - Vector(loc)).to_track_quat("-Z", "Y").to_euler(); s.collection.objects.link(o); return o
area("LGT_Key", (-.75, -.55, .85), (0, 0, .07), (.55, .55), 11.5, (1, .985, .96))
area("LGT_Fill", (.9, -.9, .5), (0, 0, .07), (.5, .8), 3.5, (.96, .98, 1))
area("LGT_Back", (0, .5, 1.1), (0, .9, .3), (1.6, .3), 7.5)
insts = []
def put(loc, rot):
    o = bpy.data.objects.new("P", None); o.instance_type = "COLLECTION"; o.instance_collection = phone; o.location = loc; o.rotation_euler = Euler(rot, "XYZ"); s.collection.objects.link(o); insts.append(o)
cam = bpy.data.objects.new("CAM", bpy.data.cameras.new("CAM")); s.collection.objects.link(cam); s.camera = cam; cam.data.sensor_width = 36; cam.data.sensor_fit = "HORIZONTAL"
def shoot(aim, az, el, width, px, lens=110):
    """az 0 = from the front (-Y). width = metres visible across the frame at the target."""
    a, e = math.radians(az), math.radians(el); d = Vector((math.sin(a) * math.cos(e), -math.cos(a) * math.cos(e), math.sin(e)))
    cam.data.lens = lens; cam.location = Vector(aim) + d * (width * lens / 36); cam.rotation_euler = (-d).to_track_quat("-Z", "Y").to_euler(); cam.data.clip_start = .01
    s.render.resolution_x, s.render.resolution_y = px; s.render.resolution_percentage = int(100 * scale)
glint = area("LGT_Glint", (-.42, .38, .60), (0, 0, 0), (.22, .22), .9)   # just off the mirror angle: smudges catch it, clean glass does not
H2 = .0736; R = math.radians
for v in views:
    for o in insts: bpy.data.objects.remove(o)
    insts.clear()
    if v == "front": put((0, 0, H2), (0, 0, 0)); shoot((0, 0, .072), 0, 4, .158, (900, 1000))
    if v == "back": put((0, 0, H2), (0, 0, R(180))); shoot((0, 0, .072), 0, 4, .158, (900, 1000))
    if v == "side_l": put((0, 0, H2), (0, 0, R(90))); shoot((0, 0, .072), 0, 4, .079, (450, 1000), 220)
    if v == "side_r": put((0, 0, H2), (0, 0, R(-90))); shoot((0, 0, .072), 0, 4, .079, (450, 1000), 220)
    if v == "quarter": put((0, 0, H2), (0, 0, R(-38))); shoot((0, 0, .071), 0, 12, .222, (1350, 1000))
    if v == "flat": put((0, 0, .0060), (R(-90 + 1.85), 0, 0)); shoot((.0, .0, .0), 48, 30, .200, (1350, 1000))
    if os.environ.get("CROP"):   # test crops: x0,y0,x1,y1 as fractions from bottom left
        s.render.use_border = s.render.use_crop_to_border = True
        s.render.border_min_x, s.render.border_min_y, s.render.border_max_x, s.render.border_max_y = map(float, os.environ["CROP"].split(","))
    bpy.data.materials["MAT_Cyc"].node_tree.nodes["REFLECT"].inputs[3].default_value = .16 if v in ("front", "quarter") else .66   # keeps floor haze off the screen
    glint.hide_render = v != "flat"; bpy.data.lights["LGT_Key"].energy = 9.0 if v == "flat" else 11.5
    s.render.filepath = os.path.join(out, v + ".png"); t = time.time(); bpy.ops.render.render(write_still=True); print(f"VIEW {v} {time.time()-t:.1f}s", flush=True)
