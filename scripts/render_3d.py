"""Render the 3D background objects for the video with Blender (bpy).

Each object is rendered on a transparent background as a looping PNG
sequence, so Remotion can float it behind the liquid-glass UI.

Usage: python3 scripts/render_3d.py [object_name ...]
"""

import math
import os
import sys

import bpy

OUT = os.path.join(os.path.dirname(__file__), "..", "public", "3d")
FRAMES = int(os.environ.get("FRAMES", "72"))
RES = 560


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 28
    scene.cycles.use_denoising = True
    scene.render.film_transparent = True
    scene.render.resolution_x = RES
    scene.render.resolution_y = RES
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGBA"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"
    scene.frame_start = 1
    scene.frame_end = FRAMES

    world = bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs[0].default_value = (1.0, 0.86, 0.80, 1)
    bg.inputs[1].default_value = 0.6

    cam_data = bpy.data.cameras.new("Cam")
    cam_data.lens = 70
    cam = bpy.data.objects.new("Cam", cam_data)
    scene.collection.objects.link(cam)
    cam.location = (0, -7.2, 0)
    cam.rotation_euler = (math.radians(90), 0, 0)
    scene.camera = cam

    def area(name, loc, energy, color, size):
        light = bpy.data.lights.new(name, "AREA")
        light.energy = energy
        light.color = color
        light.size = size
        obj = bpy.data.objects.new(name, light)
        scene.collection.objects.link(obj)
        obj.location = loc
        direction = -obj.location.normalized()
        obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()

    area("Key", (-3.5, -4.0, 4.0), 900, (1.0, 0.93, 0.88), 4)
    area("Rim", (4.0, 3.0, 2.5), 700, (1.0, 0.75, 0.70), 3)
    area("Fill", (3.5, -4.0, -2.0), 250, (1.0, 0.95, 0.95), 5)
    return scene


def material(name, base, rough, coat=0.0, sheen=0.0, metallic=0.0, iridescent=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes["Principled BSDF"]
    bsdf.inputs["Base Color"].default_value = (*base, 1)
    bsdf.inputs["Roughness"].default_value = rough
    bsdf.inputs["Metallic"].default_value = metallic
    bsdf.inputs["Coat Weight"].default_value = coat
    bsdf.inputs["Coat Roughness"].default_value = 0.05
    bsdf.inputs["Sheen Weight"].default_value = sheen
    if "Thin Film Thickness" in bsdf.inputs and iridescent:
        bsdf.inputs["Thin Film Thickness"].default_value = iridescent
    return mat


def animate_spin(obj, axis_tilt=(20, 0, 0), turns=(0, 0, 1)):
    obj.rotation_mode = "XYZ"
    base = [math.radians(a) for a in axis_tilt]
    obj.rotation_euler = base
    obj.keyframe_insert("rotation_euler", frame=1)
    obj.rotation_euler = [b + t * 2 * math.pi for b, t in zip(base, turns)]
    obj.keyframe_insert("rotation_euler", frame=FRAMES + 1)
    for fc in obj.animation_data.action.fcurves if hasattr(obj.animation_data.action, "fcurves") else []:
        for kp in fc.keyframe_points:
            kp.interpolation = "LINEAR"
    # Blender 4.4+ layered actions: set linear on every channelbag.
    action = obj.animation_data.action
    for layer in getattr(action, "layers", []):
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    for kp in fc.keyframe_points:
                        kp.interpolation = "LINEAR"


def smooth(obj, levels=2):
    mod = obj.modifiers.new("Sub", "SUBSURF")
    mod.levels = levels
    mod.render_levels = levels
    for poly in obj.data.polygons:
        poly.use_smooth = True


def build_torus():
    bpy.ops.mesh.primitive_torus_add(major_radius=1.25, minor_radius=0.48, major_segments=96, minor_segments=48)
    obj = bpy.context.active_object
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.materials.append(material("Satin", (0.62, 0.12, 0.17), 0.30, coat=1.0, sheen=0.4))
    animate_spin(obj, axis_tilt=(62, 18, 0), turns=(0, 0, 1))


def build_pearl():
    bpy.ops.mesh.primitive_uv_sphere_add(radius=1.45, segments=96, ring_count=48)
    obj = bpy.context.active_object
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.materials.append(material("Pearl", (1.0, 0.86, 0.82), 0.14, coat=1.0, sheen=0.6, iridescent=420))
    animate_spin(obj, axis_tilt=(10, 0, 0), turns=(0, 0, 1))


def build_blob():
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=1.35)
    obj = bpy.context.active_object
    tex = bpy.data.textures.new("Noise", "CLOUDS")
    tex.noise_scale = 1.8
    disp = obj.modifiers.new("Disp", "DISPLACE")
    disp.texture = tex
    disp.strength = 0.42
    for poly in obj.data.polygons:
        poly.use_smooth = True
    obj.data.materials.append(material("Peach", (0.95, 0.38, 0.22), 0.20, coat=1.0, sheen=0.3, iridescent=300))
    animate_spin(obj, axis_tilt=(0, 0, 0), turns=(1, 0, 1))


def build_capsule():
    bpy.ops.mesh.primitive_cylinder_add(radius=0.6, depth=1.8, vertices=64)
    obj = bpy.context.active_object
    smooth(obj, 3)
    bev = obj.modifiers.new("Bevel", "BEVEL")
    bev.width = 0.55
    bev.segments = 12
    obj.modifiers.move(1, 0)
    obj.data.materials.append(material("Gloss", (0.97, 0.55, 0.50), 0.14, coat=1.0, sheen=0.3))
    animate_spin(obj, axis_tilt=(35, 40, 0), turns=(0, 0, 1))


BUILDERS = {
    "torus": build_torus,
    "pearl": build_pearl,
    "blob": build_blob,
    "capsule": build_capsule,
}


def main():
    names = [a for a in sys.argv[1:] if a in BUILDERS] or list(BUILDERS)
    for name in names:
        scene = reset_scene()
        BUILDERS[name]()
        folder = os.path.abspath(os.path.join(OUT, name))
        os.makedirs(folder, exist_ok=True)
        scene.render.filepath = os.path.join(folder, "f")
        bpy.ops.render.render(animation=True)
        print("done", name, flush=True)


if __name__ == "__main__":
    main()
