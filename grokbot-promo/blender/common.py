"""Shared helpers for the Grok Bot promo Blender renders (headless bpy, CPU only).

Every hero asset renders two layers:
  beauty  : neutral lighting (key + strip highlight), accent light and accent emission OFF
  accent  : ONLY the accent rim light + accent emission, saved as a white RGBA mask
            (alpha = light amount). Remotion tints it with theme.ACCENT, so the official
            brand colour can be swapped in one line without re-rendering.
"""
import bpy
import json
import math
import os
import sys

import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
PUBLIC_3D = os.path.join(ROOT, 'public', '3d')


def arg(name, default=None):
    """Read --name value from argv (after '--' or anywhere)."""
    argv = sys.argv
    if f'--{name}' in argv:
        i = argv.index(f'--{name}')
        if i + 1 < len(argv) and not argv[i + 1].startswith('--'):
            return argv[i + 1]
        return True
    return default


def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def setup_cycles(w, h, samples=24, transparent=True, view='AgX'):
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.use_denoising = True
    s.cycles.max_bounces = 8
    s.cycles.transmission_bounces = 8
    s.render.resolution_x = w
    s.render.resolution_y = h
    s.render.resolution_percentage = 100
    s.render.film_transparent = transparent
    s.cycles.film_transparent_glass = True
    s.render.image_settings.file_format = 'PNG'
    s.render.image_settings.color_mode = 'RGBA'
    s.render.image_settings.color_depth = '8'
    s.view_settings.view_transform = view
    s.view_settings.look = 'None'
    s.render.fps = 60
    return s


def world(color=(0.01, 0.011, 0.014), strength=1.0):
    w = bpy.data.worlds.new('World')
    bpy.context.scene.world = w
    w.use_nodes = True
    bg = w.node_tree.nodes['Background']
    bg.inputs['Color'].default_value = (*color, 1)
    bg.inputs['Strength'].default_value = strength
    return w


def mat(name, color=(0.8, 0.8, 0.8), rough=0.4, metal=0.0, transmission=0.0, ior=1.45,
        emission=None, em_strength=0.0, coat=0.0, accent=False, sheen=0.0, alpha=1.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes['Principled BSDF']
    p.inputs['Base Color'].default_value = (*color, 1)
    p.inputs['Roughness'].default_value = rough
    p.inputs['Metallic'].default_value = metal
    p.inputs['Transmission Weight'].default_value = transmission
    p.inputs['IOR'].default_value = ior
    p.inputs['Coat Weight'].default_value = coat
    p.inputs['Sheen Weight'].default_value = sheen
    p.inputs['Alpha'].default_value = alpha
    if emission is not None:
        p.inputs['Emission Color'].default_value = (*emission, 1)
        p.inputs['Emission Strength'].default_value = em_strength
    m['em'] = em_strength          # stored so passes can switch emission on/off
    m['accent'] = bool(accent)
    return m


def assign(ob, m):
    ob.data.materials.clear()
    ob.data.materials.append(m)


def area_light(name, loc, rot, size, energy, color=(1, 1, 1), size_y=None, accent=False):
    ld = bpy.data.lights.new(name, 'AREA')
    ld.energy = energy
    ld.color = color
    if size_y is None:
        ld.shape = 'DISK'
        ld.size = size
    else:
        ld.shape = 'RECTANGLE'
        ld.size = size
        ld.size_y = size_y
    ob = bpy.data.objects.new(name, ld)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    ob.rotation_euler = [math.radians(a) for a in rot]
    ob['accent'] = accent
    ob['energy'] = energy
    return ob


def look_at(ob, target):
    from mathutils import Vector
    d = Vector(target) - ob.location
    ob.rotation_euler = d.to_track_quat('-Z', 'Y').to_euler()


def camera(loc, target, ortho_scale=None, lens=50, dof_target=None, fstop=None):
    cd = bpy.data.cameras.new('Cam')
    ob = bpy.data.objects.new('Cam', cd)
    bpy.context.scene.collection.objects.link(ob)
    ob.location = loc
    look_at(ob, target)
    if ortho_scale:
        cd.type = 'ORTHO'
        cd.ortho_scale = ortho_scale
    else:
        cd.lens = lens
    if dof_target is not None:
        cd.dof.use_dof = True
        cd.dof.focus_distance = dof_target
        cd.dof.aperture_fstop = fstop or 2.8
    bpy.context.scene.camera = ob
    return ob


def set_pass(kind):
    """kind = 'beauty' or 'accent'. Switches lights, emission and world for the pass."""
    s = bpy.context.scene
    for ob in s.objects:
        if ob.type == 'LIGHT':
            is_acc = bool(ob.get('accent', False))
            if kind == 'beauty':
                ob.data.energy = 0.0 if is_acc else ob['energy']
            else:
                ob.data.energy = ob['energy'] if is_acc else 0.0
    for m in bpy.data.materials:
        if not m.use_nodes or 'Principled BSDF' not in m.node_tree.nodes:
            continue
        p = m.node_tree.nodes['Principled BSDF']
        em = float(m.get('em', 0.0))
        acc = bool(m.get('accent', False))
        if kind == 'beauty':
            p.inputs['Emission Strength'].default_value = 0.0 if acc else em
        else:
            p.inputs['Emission Strength'].default_value = em if acc else 0.0
    if s.world:
        bg = s.world.node_tree.nodes['Background']
        if 'str' not in s.world:
            s.world['str'] = bg.inputs['Strength'].default_value
        bg.inputs['Strength'].default_value = s.world['str'] if kind == 'beauty' else 0.0
    if kind == 'accent':
        s.render.film_transparent = False
        s.view_settings.view_transform = 'Standard'
    return s


def to_mask(path, gain=1.0):
    """Turn a black-background light-only render into a white RGBA mask (alpha = light)."""
    im = np.asarray(Image.open(path).convert('RGB')).astype(np.float32) / 255.0
    lum = np.clip(im.max(axis=2) * gain, 0, 1)
    out = np.zeros((*lum.shape, 4), dtype=np.uint8)
    out[..., :3] = 255
    out[..., 3] = (lum * 255).astype(np.uint8)
    Image.fromarray(out, 'RGBA').save(path)


def render_to(path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    s = bpy.context.scene
    s.render.filepath = path
    bpy.ops.render.render(write_still=True)


def render_frames(outdir, frames, passes=('beauty', 'accent'), mask_gain=1.0, state=None):
    """Render the given frames for each pass into outdir/<pass>/0000.png.
    state(): optional callback restoring per-pass settings (film transparency etc.)."""
    import time
    s = bpy.context.scene
    base_transparent = s.render.film_transparent
    base_view = s.view_settings.view_transform
    for kind in passes:
        s.render.film_transparent = base_transparent
        s.view_settings.view_transform = base_view
        set_pass(kind)
        for f in frames:
            s.frame_set(f)
            p = os.path.join(outdir, kind, f'{f:04d}.png')
            t = time.time()
            render_to(p)
            if kind == 'accent':
                to_mask(p, mask_gain)
            print(f'[render] {kind} {f} {time.time() - t:.1f}s -> {p}', flush=True)
    s.render.film_transparent = base_transparent
    s.view_settings.view_transform = base_view
    set_pass('beauty')


def write_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f:
        json.dump(data, f, indent=2)


def smooth_by_angle(ob, deg=40):
    bpy.context.view_layer.objects.active = ob
    ob.select_set(True)
    try:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(deg))
    except Exception:
        bpy.ops.object.shade_smooth()
    ob.select_set(False)
