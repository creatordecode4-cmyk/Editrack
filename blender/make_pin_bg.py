"""Headless bpy: Pinterest-trend inspired backgrounds in the rose/peach palette, seamless loops.
Usage: python3 make_pin_bg.py <mood> <out_dir> [frames=90] [w=640] [h=360] [samples=10]
Moods:
  silk    - 3D satin fabric waves (soft key light, cream/rose)
  reeded  - fluted / reeded glass panel over moving colour blobs
  aura    - grainy aura gradient: soft glowing blobs drifting (grain added in ffmpeg)
"""
import sys, math, os
import bpy

mood, out = sys.argv[1], sys.argv[2]
N = int(sys.argv[3]) if len(sys.argv) > 3 else 90
W = int(sys.argv[4]) if len(sys.argv) > 4 else 640
H = int(sys.argv[5]) if len(sys.argv) > 5 else 360
SPP = int(sys.argv[6]) if len(sys.argv) > 6 else 10


def lin(h, a=1.0):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple([x / 12.92 if x <= 0.04045 else ((x + 0.055) / 1.055) ** 2.4 for x in c] + [a])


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
sc.view_settings.view_transform = "AgX" if mood == "silk" else "Standard"
world = bpy.data.worlds.new("w"); sc.world = world; world.use_nodes = True
bgn = world.node_tree.nodes["Background"]


def emission_mat(name, color_fn):
    m = bpy.data.materials.new(name); m.use_nodes = True
    nt = m.node_tree; nt.nodes.clear()
    em = nt.nodes.new("ShaderNodeEmission"); o = nt.nodes.new("ShaderNodeOutputMaterial")
    color_fn(nt, em)
    nt.links.new(em.outputs[0], o.inputs[0])
    return m


def ramp(nt, stops):
    r = nt.nodes.new("ShaderNodeValToRGB")
    els = r.color_ramp.elements
    els[0].position, els[0].color = stops[0][0], lin(stops[0][1])
    els[1].position, els[1].color = stops[-1][0], lin(stops[-1][1])
    for p, c in stops[1:-1]:
        e = els.new(p); e.color = lin(c)
    r.color_ramp.interpolation = "EASE"
    return r


def blob_plane(z=-2.0, scale=(10, 6, 1), stops=None, nscale=0.7):
    """Emissive plane whose colour is a looping noise field (moving colour blobs)."""
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0, 0, z))
    pl = bpy.context.object; pl.scale = scale
    holder = {}

    def fn(nt, em):
        tc = nt.nodes.new("ShaderNodeTexCoord")
        nz = nt.nodes.new("ShaderNodeTexNoise"); nz.noise_dimensions = "4D"
        nz.inputs["Scale"].default_value = nscale; nz.inputs["Detail"].default_value = 0
        mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.3; mr.inputs[2].default_value = 0.7
        r = ramp(nt, stops)
        nt.links.new(tc.outputs["Object"], nz.inputs["Vector"])
        nt.links.new(nz.outputs["Fac"], mr.inputs[0]); nt.links.new(mr.outputs[0], r.inputs[0])
        nt.links.new(r.outputs[0], em.inputs[0])
        holder["noise"] = nz

    pl.data.materials.append(emission_mat("blobs", fn))
    nz = holder["noise"]
    for f in range(1, N + 2):
        t = 2 * math.pi * (f - 1) / N
        nz.inputs["W"].default_value = 0.8 * (1 - math.cos(t))
        nz.inputs["W"].keyframe_insert("default_value", frame=f)
    return pl


cam_data = bpy.data.cameras.new("cam")
cam = bpy.data.objects.new("cam", cam_data); sc.collection.objects.link(cam); sc.camera = cam

if mood == "silk":
    bgn.inputs["Color"].default_value = lin("#F6E6D7"); bgn.inputs["Strength"].default_value = 0.35
    bpy.ops.mesh.primitive_plane_add(size=2)
    cloth = bpy.context.object; cloth.scale = (6, 4, 1)
    sub = cloth.modifiers.new("s", "SUBSURF"); sub.levels = 0; sub.render_levels = 0
    bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.subdivide(number_cuts=120); bpy.ops.object.mode_set(mode="OBJECT")
    # looping silk waves: vertex heights = sum of sines, t loops 0..2pi (integer frequencies => seamless)
    mesh = cloth.data
    base = [(v.co.x * 9, v.co.y * 7) for v in mesh.vertices]
    cloth.scale = (1, 1, 1)
    for v, (x, y) in zip(mesh.vertices, base):
        v.co.x, v.co.y = x, y

    def height(x, y, t):
        return (0.22 * math.sin(2.2 * x + 1.0 * y + t)
                + 0.14 * math.sin(1.3 * x - 2.4 * y + 2 * t + 1.0)
                + 0.07 * math.sin(3.4 * x + 0.6 * y - t + 2.0)
                + 0.05 * math.sin(0.8 * x + 3.9 * y + 3 * t))

    def on_frame(scene, *_):
        t = 2 * math.pi * (scene.frame_current - 1) / N
        for v, (x, y) in zip(mesh.vertices, base):
            v.co.z = height(x, y, t)
        mesh.update()

    bpy.app.handlers.frame_change_pre.append(on_frame)
    on_frame(sc)
    bpy.ops.object.shade_smooth()
    m = bpy.data.materials.new("satin"); m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    # colour varies across the cloth: rose -> peach -> cream
    nt = m.node_tree
    tc = nt.nodes.new("ShaderNodeTexCoord"); gr = nt.nodes.new("ShaderNodeTexGradient")
    mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Rotation"].default_value = (0, 0, math.radians(30)); mp.inputs["Scale"].default_value = (0.09, 0.09, 1)
    mp.inputs["Location"].default_value = (0.5, 0, 0)
    r = ramp(nt, [(0.0, "#B5615E"), (0.35, "#D9A39A"), (0.65, "#F2C8B7"), (1.0, "#FBEDE4")])
    nt.links.new(tc.outputs["Object"], mp.inputs[0]); nt.links.new(mp.outputs[0], gr.inputs[0])
    nt.links.new(gr.outputs["Fac"], r.inputs[0]); nt.links.new(r.outputs[0], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.38
    b.inputs["Sheen Weight"].default_value = 0.8
    b.inputs["Sheen Tint"].default_value = lin("#FFE9DC")
    b.inputs["Specular IOR Level"].default_value = 0.6
    cloth.data.materials.append(m)
    bpy.ops.object.light_add(type="AREA", location=(-3, -3, 4)); L = bpy.context.object
    L.data.energy = 900; L.data.size = 5; L.rotation_euler = (math.radians(40), math.radians(-30), 0)
    bpy.ops.object.light_add(type="AREA", location=(4, 3, 2)); L2 = bpy.context.object
    L2.data.energy = 300; L2.data.size = 4; L2.data.color = lin("#FFB89A")[:3]; L2.rotation_euler = (math.radians(-60), math.radians(40), 0)
    cam.location = (0, -4.2, 3.4); cam.rotation_euler = (math.radians(52), 0, math.radians(10)); cam_data.lens = 35
    cam_data.dof.use_dof = True; cam_data.dof.focus_distance = 5.4; cam_data.dof.aperture_fstop = 5.6

elif mood == "reeded":
    bgn.inputs["Color"].default_value = lin("#F4D4C5"); bgn.inputs["Strength"].default_value = 1.0
    blob_plane(z=-1.5, scale=(9, 5.5, 1), stops=[(0.15, "#B5615E"), (0.4, "#E7A58E"), (0.62, "#FCD1BA"), (0.85, "#FFF6F0")], nscale=0.9)
    # array of vertical glass cylinders = reeded glass
    bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=0.16, depth=7, location=(-6.0, 0, 0), rotation=(math.radians(90), 0, 0))
    rod = bpy.context.object
    rod.scale = (1, 0.45, 1)  # flattened flutes
    bpy.ops.object.shade_smooth()
    arr = rod.modifiers.new("a", "ARRAY"); arr.count = 40; arr.relative_offset_displace = (0.92, 0, 0); arr.use_relative_offset = True
    g = bpy.data.materials.new("reed"); g.use_nodes = True
    gb = g.node_tree.nodes["Principled BSDF"]
    gb.inputs["Transmission Weight"].default_value = 1.0; gb.inputs["Roughness"].default_value = 0.12; gb.inputs["IOR"].default_value = 1.5
    gb.inputs["Base Color"].default_value = lin("#FFF4EE")
    rod.data.materials.append(g)
    sc.cycles.transmission_bounces = 12; sc.cycles.max_bounces = 12; sc.cycles.transparent_max_bounces = 12
    cam.location = (0, 0, 6); cam.rotation_euler = (0, 0, 0); cam_data.type = "ORTHO"; cam_data.ortho_scale = 11.5

elif mood == "aura":
    bgn.inputs["Strength"].default_value = 0.0
    sc.cycles.samples = 1; sc.cycles.use_denoising = False
    bpy.ops.mesh.primitive_plane_add(size=2); base = bpy.context.object; base.scale = (W / H, 1, 1)

    def fn(nt, em):
        # sum of 3 soft radial glows on a cream base, each moving on a closed loop
        tc = nt.nodes.new("ShaderNodeTexCoord")
        col_prev = None
        cols = [("#E8875F", 1.15), ("#B5615E", 1.0), ("#FFB9A0", 1.3), ("#F7D9C9", 1.4)]
        base_rgb = nt.nodes.new("ShaderNodeRGB"); base_rgb.outputs[0].default_value = lin("#FFF4EC")
        col_prev = base_rgb.outputs[0]
        holder["glows"] = []
        for i, (hexc, rad) in enumerate(cols):
            sub = nt.nodes.new("ShaderNodeVectorMath"); sub.operation = "SUBTRACT"
            ln = nt.nodes.new("ShaderNodeVectorMath"); ln.operation = "LENGTH"
            mr = nt.nodes.new("ShaderNodeMapRange"); mr.inputs[1].default_value = 0.0; mr.inputs[2].default_value = rad
            mr.inputs[3].default_value = 1.0; mr.inputs[4].default_value = 0.0; mr.interpolation_type = "SMOOTHSTEP"
            mix = nt.nodes.new("ShaderNodeMix"); mix.data_type = "RGBA"; mix.blend_type = "MIX"
            mix.inputs["B"].default_value = lin(hexc)
            nt.links.new(tc.outputs["Object"], sub.inputs[0])
            nt.links.new(sub.outputs[0], ln.inputs[0]); nt.links.new(ln.outputs["Value"], mr.inputs[0])
            nt.links.new(mr.outputs[0], mix.inputs["Factor"])
            nt.links.new(col_prev, mix.inputs["A"])
            col_prev = mix.outputs["Result"]
            holder["glows"].append(sub)
        nt.links.new(col_prev, em.inputs[0])

    holder = {}
    base.data.materials.append(emission_mat("aura", fn))
    paths = [((-1.0, 0.3), 0.55, 0), ((0.9, -0.2), 0.5, 2.1), ((0.2, 0.6), 0.6, 4.0), ((-0.3, -0.6), 0.45, 1.0)]
    for f in range(1, N + 2):
        t = 2 * math.pi * (f - 1) / N
        for sub, ((cx, cy), r, ph) in zip(holder["glows"], paths):
            sub.inputs[1].default_value = (cx + r * math.cos(t + ph), cy + 0.6 * r * math.sin(t + ph), 0)
            sub.inputs[1].keyframe_insert("default_value", frame=f)
    cam.location = (0, 0, 3); cam_data.type = "ORTHO"; cam_data.ortho_scale = 2 * W / H

# linear keys => seamless loop
for a in bpy.data.actions:
    try:
        for fc in a.fcurves:
            for k in fc.keyframe_points:
                k.interpolation = "LINEAR"
    except AttributeError:
        pass

os.makedirs(out, exist_ok=True)
sc.render.filepath = os.path.join(out, "f_")
bpy.ops.render.render(animation=True)
print("RENDERED", mood)
