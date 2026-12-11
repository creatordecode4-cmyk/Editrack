"""Headless Blender (bpy 5.x) renders for the Gemini sales ad.

One shared rig for every asset (same camera, key light top-left, rim light back-right,
navy-tinted world), so all 3D elements match.

Usage:
  python3 blender/build_assets.py sparkle_spin  <start> <end>   # turntable frames (240 = 360 deg)
  python3 blender/build_assets.py sparkle_flat                  # 24-frame flatten into the 2D logo
  python3 blender/build_assets.py cursor
  python3 blender/build_assets.py tiles
  python3 blender/build_assets.py test                          # one sparkle frame, timing check
"""
import json
import math
import os
import sys
import time

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(ROOT, "public", "3d")
PROFILE = json.load(open(os.path.join(HERE, "sparkle_profile.json")))
TEX = os.path.join(HERE, "tex", "sparkle_color.png")

SPIN_FRAMES = 240          # one full turn = 240 renders (8 s at 30 fps)
TILT_DEG = 14.0            # constant tilt toward camera so the thickness reads
R_TIP = 2.0                # sparkle tip radius in scene units
EXTRUDE = 0.15             # half thickness of the sparkle
BEVEL = 0.045


# ---------------------------------------------------------------- shared rig
def base_scene(res_x, res_y, samples=24):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_adaptive_sampling = True
    sc.cycles.use_denoising = True
    sc.render.threads_mode = "FIXED"
    sc.render.threads = os.cpu_count() or 4
    sc.render.film_transparent = True
    sc.render.resolution_x, sc.render.resolution_y = res_x, res_y
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGBA"
    sc.render.image_settings.color_depth = "8"
    sc.view_settings.view_transform = "Standard"   # keep brand colours exact (AgX desaturates)
    sc.view_settings.look = "None"

    world = bpy.data.worlds.new("World")
    sc.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (0.035, 0.045, 0.08, 1.0)   # navy ambient fill
    bg.inputs["Strength"].default_value = 1.0

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 85
    cam = bpy.data.objects.new("Cam", cam_data)
    sc.collection.objects.link(cam)
    cam.location = (0, -12, 0)
    cam.rotation_euler = (math.radians(90), 0, 0)
    sc.camera = cam

    def area(name, loc, power, size, color=(1, 1, 1)):
        ld = bpy.data.lights.new(name, "AREA")
        ld.energy = power
        ld.size = size
        ld.color = color
        ob = bpy.data.objects.new(name, ld)
        sc.collection.objects.link(ob)
        ob.location = loc
        d = Vector((0, 0, 0)) - Vector(loc)
        ob.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
        return ob

    area("Key", (-6.0, -7.0, 6.5), 2600, 5.0)                    # top-left key
    area("Rim", (5.5, 6.0, 3.5), 2200, 3.0, (0.85, 0.9, 1.0))     # soft cool rim from behind
    area("Fill", (6.0, -8.0, -2.0), 350, 6.0, (0.8, 0.85, 1.0))   # low fill so shadows stay soft
    return sc, cam


def curve_from_points(name, pts, extrude, bevel, bevel_res=6):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "2D"
    cu.fill_mode = "BOTH"
    cu.extrude = extrude
    cu.bevel_depth = bevel
    cu.bevel_resolution = bevel_res
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p, (x, y) in zip(sp.points, pts):
        p.co = (x, y, 0, 1)
    sp.use_cyclic_u = True
    ob = bpy.data.objects.new(name, cu)
    bpy.context.scene.collection.objects.link(ob)
    return ob


def principled(name):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    return m, m.node_tree.nodes["Principled BSDF"], m.node_tree


# ---------------------------------------------------------------- sparkle
def build_sparkle():
    n = PROFILE["n"]
    shrink = (R_TIP - BEVEL) / R_TIP          # bevel grows outward; keep silhouette = logo
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        r = PROFILE["r"][i] * R_TIP * shrink
        pts.append((r * math.cos(t), r * math.sin(t)))
    star = curve_from_points("Sparkle", pts, EXTRUDE, BEVEL)
    star.rotation_euler = (math.radians(90), 0, 0)     # face the camera (-Y)

    m, p, nt = principled("SparkleMat")
    tc = nt.nodes.new("ShaderNodeTexCoord")
    half = PROFILE["texture_half_extent"] * R_TIP
    mul = nt.nodes.new("ShaderNodeVectorMath"); mul.operation = "MULTIPLY"
    mul.inputs[1].default_value = (1 / (2 * half), 1 / (2 * half), 1)
    add = nt.nodes.new("ShaderNodeVectorMath"); add.operation = "ADD"
    add.inputs[1].default_value = (0.5, 0.5, 0)
    img = nt.nodes.new("ShaderNodeTexImage")
    img.image = bpy.data.images.load(TEX)
    img.extension = "EXTEND"
    img.interpolation = "Cubic"
    nt.links.new(tc.outputs["Object"], mul.inputs[0])
    nt.links.new(mul.outputs[0], add.inputs[0])
    nt.links.new(add.outputs[0], img.inputs["Vector"])
    nt.links.new(img.outputs["Color"], p.inputs["Base Color"])
    nt.links.new(img.outputs["Color"], p.inputs["Emission Color"])
    p.inputs["Emission Strength"].default_value = 0.42
    p.inputs["Roughness"].default_value = 0.2
    p.inputs["Coat Weight"].default_value = 1.0
    p.inputs["Coat Roughness"].default_value = 0.03
    p.inputs["Specular IOR Level"].default_value = 0.6
    star.data.materials.append(m)

    spin = bpy.data.objects.new("Spin", None)
    tilt = bpy.data.objects.new("Tilt", None)
    for o in (spin, tilt):
        bpy.context.scene.collection.objects.link(o)
    spin.parent = tilt
    star.parent = spin
    tilt.rotation_euler = (math.radians(-TILT_DEG), 0, 0)
    return star, spin, tilt


def render_to(path):
    bpy.context.scene.render.filepath = path
    bpy.ops.render.render(write_still=True)


def sparkle_spin(start, end):
    base_scene(640, 640, samples=24)
    star, spin, tilt = build_sparkle()
    os.makedirs(os.path.join(OUT, "sparkle"), exist_ok=True)
    for f in range(start, end + 1):
        path = os.path.join(OUT, "sparkle", f"spin_{f:03d}.png")
        if os.path.exists(path):
            continue
        spin.rotation_euler = (0, 0, 2 * math.pi * f / SPIN_FRAMES)
        t0 = time.time()
        render_to(path)
        print(f"spin {f} {time.time() - t0:.1f}s", flush=True)


def sparkle_flat():
    """24 frames: tilt 14 deg -> 0, thickness -> ~0, ending as a flat front-facing logo."""
    base_scene(640, 640, samples=24)
    star, spin, tilt = build_sparkle()
    os.makedirs(os.path.join(OUT, "sparkle"), exist_ok=True)
    N = 24
    for f in range(N):
        u = f / (N - 1)
        s = u * u * u * (u * (u * 6 - 15) + 10)          # smootherstep
        tilt.rotation_euler = (math.radians(-TILT_DEG * (1 - s)), 0, 0)
        star.data.extrude = max(EXTRUDE * (1 - s), 0.0005)
        star.data.bevel_depth = max(BEVEL * (1 - s), 0.0)
        render_to(os.path.join(OUT, "sparkle", f"flat_{f:02d}.png"))
        print("flat", f, flush=True)


# ---------------------------------------------------------------- cursor
def cursor():
    sc, cam = base_scene(480, 480, samples=48)
    # original arrow pointer outline (tip at origin), units
    pts = [(0, 0), (0, -1.72), (0.42, -1.33), (0.71, -2.02), (0.99, -1.9),
           (0.7, -1.23), (1.24, -1.23)]
    ob = curve_from_points("Cursor", pts, 0.09, 0.05, bevel_res=5)
    m, p, nt = principled("CursorMat")
    p.inputs["Base Color"].default_value = (0.93, 0.945, 0.97, 1)
    p.inputs["Roughness"].default_value = 0.28
    p.inputs["Coat Weight"].default_value = 1.0
    p.inputs["Coat Roughness"].default_value = 0.05
    ob.data.materials.append(m)
    piv = bpy.data.objects.new("CursorPivot", None)
    sc.collection.objects.link(piv)
    ob.parent = piv
    ob.location = (-0.55, 1.0, 0)          # roughly centre the arrow body on the pivot
    ob.rotation_euler = (0, 0, math.radians(8))
    piv.rotation_euler = (math.radians(90 - 18), math.radians(-14), 0)   # tilt to show thickness
    piv.scale = (1.15, 1.15, 1.15)
    bpy.context.view_layer.update()
    os.makedirs(OUT, exist_ok=True)
    render_to(os.path.join(OUT, "cursor.png"))
    tip = ob.matrix_world @ Vector((0, 0, 0.09))
    uv = world_to_camera_view(sc, cam, tip)
    json.dump({"tip_x": uv.x, "tip_y": 1 - uv.y, "w": 480, "h": 480},
              open(os.path.join(OUT, "cursor.json"), "w"))
    print("cursor tip", uv.x, 1 - uv.y)


# ---------------------------------------------------------------- glass tiles
def rounded_rect(w, h, r, seg=10):
    pts = []
    corners = [(w / 2 - r, h / 2 - r, 0), (-w / 2 + r, h / 2 - r, 90),
               (-w / 2 + r, -h / 2 + r, 180), (w / 2 - r, -h / 2 + r, 270)]
    for cx, cy, a0 in corners:
        for k in range(seg + 1):
            a = math.radians(a0 + 90 * k / seg)
            pts.append((cx + r * math.cos(a), cy + r * math.sin(a)))
    return pts


def tiles():
    sc, cam = base_scene(960, 700, samples=64)
    sc.cycles.film_transparent_glass = True
    ob = curve_from_points("Tile", rounded_rect(3.7, 2.55, 0.34), 0.035, 0.03, bevel_res=4)
    m, p, nt = principled("Frost")
    p.inputs["Base Color"].default_value = (0.95, 0.97, 1.0, 1)
    p.inputs["Transmission Weight"].default_value = 1.0
    p.inputs["Roughness"].default_value = 0.42
    p.inputs["IOR"].default_value = 1.45
    p.inputs["Coat Weight"].default_value = 0.6
    p.inputs["Coat Roughness"].default_value = 0.08
    ob.data.materials.append(m)
    os.makedirs(os.path.join(OUT, "tiles"), exist_ok=True)
    poses = [(-7, 11, -2), (5, -9, 1.5), (-4, 6, 2.5)]   # small, different orientations per tile
    for i, (rx, ry, rz) in enumerate(poses, 1):
        ob.rotation_euler = (math.radians(90 + rx), math.radians(rz), math.radians(ry))
        render_to(os.path.join(OUT, "tiles", f"tile_{i}.png"))
        print("tile", i, flush=True)


if __name__ == "__main__":
    mode = sys.argv[1]
    if mode == "sparkle_spin":
        sparkle_spin(int(sys.argv[2]), int(sys.argv[3]))
    elif mode == "sparkle_flat":
        sparkle_flat()
    elif mode == "cursor":
        cursor()
    elif mode == "tiles":
        tiles()
    elif mode == "tile_front":
        sc, cam = base_scene(960, 700, samples=64)
        sc.cycles.film_transparent_glass = True
        ob = curve_from_points("Tile", rounded_rect(3.7, 2.55, 0.34), 0.035, 0.03, bevel_res=4)
        m, p, nt = principled("Frost")
        p.inputs["Base Color"].default_value = (0.95, 0.97, 1.0, 1)
        p.inputs["Transmission Weight"].default_value = 1.0
        p.inputs["Roughness"].default_value = 0.42
        p.inputs["IOR"].default_value = 1.45
        p.inputs["Coat Weight"].default_value = 0.6
        p.inputs["Coat Roughness"].default_value = 0.08
        ob.data.materials.append(m)
        ob.rotation_euler = (math.radians(90), 0, 0)
        os.makedirs(os.path.join(OUT, "tiles"), exist_ok=True)
        render_to(os.path.join(OUT, "tiles", "tile_front.png"))
    elif mode == "test":
        base_scene(640, 640, samples=24)
        star, spin, tilt = build_sparkle()
        spin.rotation_euler = (0, 0, math.radians(35))
        t0 = time.time()
        render_to(os.path.join(HERE, "renders", "test_sparkle.png"))
        print("TEST render seconds", time.time() - t0)
